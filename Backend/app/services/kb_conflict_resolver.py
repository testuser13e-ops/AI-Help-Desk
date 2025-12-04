"""
KB Conflict Resolver - resolves conflicts between multiple KB documents
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import re


class ConflictResolutionResult:
    """Result of conflict resolution"""
    def __init__(
        self,
        resolved_chunks: List[Dict],
        conflict_explanation: Optional[str] = None,
        had_conflicts: bool = False
    ):
        self.resolved_chunks = resolved_chunks
        self.conflict_explanation = conflict_explanation
        self.had_conflicts = had_conflicts


class KBConflictResolver:
    """Service for resolving conflicts between KB documents"""
    
    def __init__(self):
        pass
    
    def resolve_conflicts(self, kb_chunks: List[Dict]) -> ConflictResolutionResult:
        """
        Resolve conflicts between KB chunks
        
        Strategy:
        1. Group chunks by topic/parent document
        2. For each group, pick the most authoritative chunk
        3. Filter out deprecated chunks if newer versions exist
        4. Generate explanation if conflicts were resolved
        
        Returns ConflictResolutionResult with:
        - resolved_chunks: List of authoritative chunks
        - conflict_explanation: Explanation of which version was chosen
        - had_conflicts: Whether conflicts were detected and resolved
        """
        if len(kb_chunks) <= 1:
            return ConflictResolutionResult(
                resolved_chunks=kb_chunks,
                had_conflicts=False
            )
        
        # Group chunks by parent document or similar topic
        grouped_chunks = self._group_chunks_by_topic(kb_chunks)
        
        resolved_chunks = []
        conflict_explanations = []
        had_conflicts = False
        
        for group in grouped_chunks:
            if len(group) == 1:
                # No conflict - just add the chunk
                resolved_chunks.append(group[0])
            else:
                # Multiple chunks for same topic - check if there's a real conflict
                # Only consider it a conflict if there are deprecated vs non-deprecated,
                # or different versions of the same document
                has_real_conflict = self._has_real_conflict(group)
                if has_real_conflict:
                    had_conflicts = True
                    authoritative, explanation = self._pick_authoritative_chunk(group)
                    resolved_chunks.append(authoritative)
                    if explanation:
                        conflict_explanations.append(explanation)
                else:
                    # No real conflict - just different related documents, add all
                    resolved_chunks.extend(group)
        
        # Sort resolved chunks by score (best matches first)
        resolved_chunks.sort(key=lambda x: x.get("score", 0), reverse=True)
        
        # Build explanation message
        conflict_explanation = None
        if conflict_explanations:
            conflict_explanation = " ".join(conflict_explanations)
        
        return ConflictResolutionResult(
            resolved_chunks=resolved_chunks,
            conflict_explanation=conflict_explanation,
            had_conflicts=had_conflicts
        )
    
    def _group_chunks_by_topic(self, chunks: List[Dict]) -> List[List[Dict]]:
        """
        Group chunks that refer to the same topic/document
        
        Groups by:
        1. Same parent_id (from same document)
        2. Similar titles (e.g., "Authentication Policy 2023" vs "Authentication Policy 2024")
        3. Same base topic (extracted from title)
        """
        groups = []
        processed = set()
        
        for chunk in chunks:
            if chunk["id"] in processed:
                continue
            
            # Start a new group
            group = [chunk]
            processed.add(chunk["id"])
            
            # Find related chunks
            chunk_metadata = chunk.get("metadata", {})
            parent_id = chunk_metadata.get("parent_id")
            title = chunk.get("title", "")
            base_topic = self._extract_base_topic(title)
            
            for other_chunk in chunks:
                if other_chunk["id"] in processed:
                    continue
                
                other_metadata = other_chunk.get("metadata", {})
                other_parent_id = other_metadata.get("parent_id")
                other_title = other_chunk.get("title", "")
                other_base_topic = self._extract_base_topic(other_title)
                
                # Check if they're related
                is_related = False
                
                # Same parent document
                if parent_id and other_parent_id and parent_id == other_parent_id:
                    is_related = True
                # Similar base topic (e.g., both about "Authentication Policy")
                elif base_topic and other_base_topic and base_topic == other_base_topic:
                    is_related = True
                # Title similarity (fuzzy match)
                elif self._titles_similar(title, other_title):
                    is_related = True
                
                if is_related:
                    group.append(other_chunk)
                    processed.add(other_chunk["id"])
            
            groups.append(group)
        
        return groups
    
    def _extract_base_topic(self, title: str) -> Optional[str]:
        """Extract base topic from title (remove year/version info)"""
        # Remove year patterns (2023, 2024, etc.)
        title_clean = re.sub(r'\s+\d{4}\s*', ' ', title)
        # Remove version patterns (v1.0, v2.0, etc.)
        title_clean = re.sub(r'\s+v?\d+\.\d+\s*', ' ', title_clean)
        # Remove "Deprecated", "Current", etc.
        title_clean = re.sub(r'\s*\(.*?\)\s*', '', title_clean)
        title_clean = re.sub(r'\s*(deprecated|current|obsolete)\s*', '', title_clean, flags=re.IGNORECASE)
        return title_clean.strip().lower()
    
    def _titles_similar(self, title1: str, title2: str) -> bool:
        """Check if two titles refer to the same topic"""
        base1 = self._extract_base_topic(title1)
        base2 = self._extract_base_topic(title2)
        
        if not base1 or not base2:
            return False
        
        # Check if they share significant words
        words1 = set(base1.split())
        words2 = set(base2.split())
        
        # Remove common words
        common_words = {"and", "the", "for", "policy", "guide", "document"}
        words1 = words1 - common_words
        words2 = words2 - common_words
        
        if not words1 or not words2:
            return False
        
        # If they share 2+ significant words, they're similar
        shared = words1 & words2
        return len(shared) >= 2
    
    def _pick_authoritative_chunk(self, chunks: List[Dict]) -> Tuple[Dict, Optional[str]]:
        """
        Pick the most authoritative chunk from a group
        
        Priority order:
        1. Not deprecated > deprecated
        2. Newer version > older version
        3. Newer last_updated date > older date
        4. Higher score > lower score
        
        Returns (authoritative_chunk, explanation)
        """
        if len(chunks) == 1:
            return (chunks[0], None)
        
        # Score each chunk
        scored_chunks = []
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            title = chunk.get("title", "")
            content = chunk.get("content", "")
            
            # Check if deprecated
            is_deprecated = self._is_deprecated(chunk)
            
            # Get version
            version = self._parse_version(metadata.get("version", "1.0"))
            
            # Get last_updated date
            last_updated = self._parse_date(metadata.get("last_updated", ""))
            
            # Get score
            score = chunk.get("score", 0)
            
            # Extract year from title if available
            year = self._extract_year_from_title(title)
            
            # Priority score: (not_deprecated, version, year, last_updated, score)
            priority = (
                not is_deprecated,  # True = 1, False = 0 (prefer not deprecated)
                version,  # Higher version number
                year if year else 0,  # Higher year
                last_updated if last_updated else datetime.min,  # Newer date
                score  # Higher similarity score
            )
            
            scored_chunks.append((priority, chunk))
        
        # Sort by priority (highest first)
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        
        authoritative = scored_chunks[0][1]
        others = [c[1] for c in scored_chunks[1:]]
        
        # Generate explanation
        explanation = self._generate_explanation(authoritative, others)
        
        return (authoritative, explanation)
    
    def _is_deprecated(self, chunk: Dict) -> bool:
        """Check if chunk is deprecated"""
        metadata = chunk.get("metadata", {})
        title = chunk.get("title", "").lower()
        content = chunk.get("content", "").lower()
        tags = metadata.get("tags", [])
        
        # Check tags
        if isinstance(tags, list):
            if "deprecated" in [t.lower() for t in tags]:
                return True
        
        # Check title
        if "deprecated" in title:
            return True
        
        # Check content for deprecated markers
        deprecated_markers = [
            "deprecated", "obsolete", "no longer valid",
            "retained for historical", "superseded"
        ]
        for marker in deprecated_markers:
            if marker in content:
                return True
        
        return False
    
    def _parse_version(self, version_str: str) -> float:
        """Parse version string to float for comparison"""
        try:
            # Remove 'v' prefix if present
            version_str = version_str.replace('v', '').replace('V', '')
            return float(version_str)
        except (ValueError, AttributeError):
            return 1.0
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime"""
        if not date_str:
            return None
        
        try:
            # Try common date formats
            formats = [
                "%Y-%m-%d",
                "%Y-%m-%d %H:%M:%S",
                "%Y/%m/%d",
                "%d-%m-%Y",
                "%d/%m/%Y"
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
            
            return None
        except Exception:
            return None
    
    def _extract_year_from_title(self, title: str) -> Optional[int]:
        """Extract year from title (e.g., "Policy 2024" -> 2024)"""
        match = re.search(r'\b(19|20)\d{2}\b', title)
        if match:
            try:
                return int(match.group())
            except ValueError:
                pass
        return None
    
    def _has_real_conflict(self, chunks: List[Dict]) -> bool:
        """Check if there's a real conflict (deprecated vs current, or different versions, or different dates)"""
        if len(chunks) < 2:
            return False
        
        # Check if there's a mix of deprecated and non-deprecated
        deprecated_count = sum(1 for c in chunks if self._is_deprecated(c))
        if 0 < deprecated_count < len(chunks):
            return True  # Real conflict: some deprecated, some not
        
        # Check if there are different versions of the same document
        base_topics = [self._extract_base_topic(c.get("title", "")) for c in chunks]
        if len(set(base_topics)) == 1 and len(base_topics) > 1:
            # Same base topic but multiple chunks - check for conflicts
            versions = [self._parse_version(c.get("metadata", {}).get("version", "1.0")) for c in chunks]
            if len(set(versions)) > 1:
                return True  # Different versions
            
            # Check for different last_updated dates (same version, different dates = conflict)
            dates = [self._parse_date(c.get("metadata", {}).get("last_updated", "")) for c in chunks]
            valid_dates = [d for d in dates if d is not None]
            if len(valid_dates) > 1 and len(set(valid_dates)) > 1:
                return True  # Different dates with same version = conflict
        
        return False  # No real conflict, just related documents
    
    def _generate_explanation(self, authoritative: Dict, others: List[Dict]) -> Optional[str]:
        """Generate explanation of why this chunk was chosen"""
        if not others:
            return None
        
        auth_metadata = authoritative.get("metadata", {})
        auth_title = authoritative.get("title", "")
        auth_version = auth_metadata.get("version", "")
        auth_year = self._extract_year_from_title(auth_title)
        
        # Check if we filtered out deprecated content
        deprecated_filtered = [c for c in others if self._is_deprecated(c)]
        if deprecated_filtered:
            return f"Using {auth_title} (version {auth_version}) as it is the current version. Older deprecated versions have been excluded."
        
        # Check if we picked newer version
        newer_versions = []
        for other in others:
            other_metadata = other.get("metadata", {})
            other_version = self._parse_version(other_metadata.get("version", "1.0"))
            auth_version_num = self._parse_version(auth_version)
            if other_version < auth_version_num:
                newer_versions.append(other.get("title", ""))
        
        if newer_versions:
            return f"Using {auth_title} (version {auth_version}) as it is the most recent version. Older versions are available but not shown."
        
        # Check if we picked by date
        auth_date = self._parse_date(auth_metadata.get("last_updated", ""))
        if auth_date:
            older_dates = []
            for other in others:
                other_metadata = other.get("metadata", {})
                other_date = self._parse_date(other_metadata.get("last_updated", ""))
                if other_date and other_date < auth_date:
                    older_dates.append(other.get("title", ""))
            
            if older_dates:
                return f"Using {auth_title} (updated {auth_metadata.get('last_updated')}) as it is the most recently updated document."
        
        # Only generate generic explanation if there's a clear reason (deprecated filtered, version difference)
        # Otherwise return None to avoid cluttering responses
        return None

