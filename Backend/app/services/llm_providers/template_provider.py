"""
Template-based Provider (No LLM - Rule-based)
"""
from typing import List, Dict, Optional
import re
from app.services.llm_providers.base import BaseLLMProvider
from app.services.vector_store import VectorStore


class TemplateProvider(BaseLLMProvider):
    """Template-based provider - no LLM, just rule-based responses"""
    
    def __init__(self):
        self.vector_store = VectorStore()
    
    def _parse_kb_chunks(self, kb_section: str) -> List[Dict]:
        """Parse KB chunks from system prompt section"""
        chunks = []
        current_chunk = None
        
        lines = kb_section.split("\n")
        for line in lines:
            # Start of new chunk
            if line.startswith("--- KB Document"):
                if current_chunk:
                    chunks.append(current_chunk)
                # Extract ID and score from line like "--- KB Document 1 (ID: kb-auth-policy-2024_chunk_0, Score: 0.523) ---"
                id_match = re.search(r'ID: ([^,)]+)', line)
                score_match = re.search(r'Score: ([0-9.]+)', line)
                chunk_id = id_match.group(1) if id_match else ""
                score = float(score_match.group(1)) if score_match else 0.0
                current_chunk = {
                    "id": chunk_id,
                    "title": "",
                    "content": [],
                    "score": score
                }
            elif current_chunk:
                if line.startswith("Title:"):
                    current_chunk["title"] = line.replace("Title:", "").strip()
                elif line.startswith("Content:"):
                    continue  # Skip content header
                elif line.strip():
                    current_chunk["content"].append(line)
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
    
    def _prioritize_chunks(self, chunks: List[Dict]) -> List[Dict]:
        """Prioritize chunks - prefer newer documents, filter deprecated"""
        # Sort by: 1) Not deprecated, 2) Newer year in title/ID, 3) Higher score
        def chunk_priority(chunk):
            title = chunk.get("title", "").lower()
            chunk_id = chunk.get("id", "").lower()
            
            # Check for deprecated markers
            content_text = " ".join(chunk.get("content", [])).lower()
            is_deprecated = "deprecated" in content_text or "obsolete" in content_text or "no longer valid" in content_text
            
            # Extract year (prefer 2024 over 2023)
            year = 0
            if "2024" in title or "2024" in chunk_id:
                year = 2024
            elif "2023" in title or "2023" in chunk_id:
                year = 2023
            elif "2022" in title or "2022" in chunk_id:
                year = 2022
            
            # Priority: not deprecated (True=1) > year > score
            return (not is_deprecated, year, chunk.get("score", 0))
        
        # Sort by priority (highest first)
        sorted_chunks = sorted(chunks, key=chunk_priority, reverse=True)
        
        # Filter out deprecated chunks if we have non-deprecated ones
        non_deprecated = [c for c in sorted_chunks if not any(
            word in " ".join(c.get("content", [])).lower() 
            for word in ["deprecated", "obsolete", "no longer valid", "retained for historical"]
        )]
        
        if non_deprecated:
            return non_deprecated[:3]  # Return top 3 non-deprecated
        else:
            return sorted_chunks[:3]  # Return top 3 if all are deprecated
    
    def _calculate_section_relevance(self, section_text: str, query: str) -> float:
        """
        Calculate relevance score between a section and user query using word overlap
        This is semantic matching based on actual words, not hardcoded keywords
        """
        query_words = set(word.lower() for word in query.split() if len(word) > 2)
        section_words = set(word.lower() for word in section_text.split() if len(word) > 2)
        
        # Remove common stop words
        stop_words = {"the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "a", "an"}
        query_words = query_words - stop_words
        section_words = section_words - stop_words
        
        if not query_words:
            return 0.0
        
        # Calculate Jaccard similarity (intersection over union)
        intersection = query_words & section_words
        union = query_words | section_words
        
        if not union:
            return 0.0
        
        similarity = len(intersection) / len(union)
        
        # Boost score if query words appear in section header/title
        section_lower = section_text.lower()
        header_matches = sum(1 for word in query_words if word in section_lower[:200])  # First 200 chars likely contain header
        if header_matches > 0:
            similarity += header_matches * 0.2  # Boost for header matches
        
        return min(similarity, 1.0)
    
    def _extract_relevant_section(self, content_lines: List[str], user_query: str) -> List[str]:
        """
        Extract the most relevant section from content using semantic matching
        Parses sections and finds the one most similar to user query
        Includes all subsections within the matched section
        """
        # Parse content into sections (## headers are major sections)
        sections = []
        current_section = {"header": "", "header_level": 0, "lines": [], "start_idx": 0}
        skip_deprecated = False
        in_frontmatter = False
        
        for i, line in enumerate(content_lines):
            line_stripped = line.strip()
            line_lower = line.lower()
            
            # Skip frontmatter markers
            if line_stripped == "---":
                in_frontmatter = not in_frontmatter
                continue
            
            if in_frontmatter:
                # Skip frontmatter metadata
                if any(line_stripped.startswith(prefix) for prefix in 
                      ["id:", "title:", "version:", "last_updated:", "tags:"]):
                    continue
            
            # Check for deprecated markers
            if any(word in line_lower for word in ["deprecated", "obsolete", "no longer valid", 
                                                   "retained for historical", "old reset process"]):
                skip_deprecated = True
                continue
            
            # Check if this is a major section header (## - level 2, not ###)
            # We need to detect "## " (with space) to distinguish from "###"
            is_major_section = line.startswith("##") and not line.startswith("###")
            
            if is_major_section:
                # Save previous section if it has content
                if current_section["lines"] and len([l for l in current_section["lines"] if l.strip()]) > 0:
                    sections.append(current_section)
                
                # Start new major section
                skip_deprecated = False
                header_level = len(line) - len(line.lstrip("#"))
                current_section = {
                    "header": line,
                    "header_level": header_level,
                    "lines": [line],
                    "start_idx": i
                }
            elif line.startswith("#"):
                # Subsection (### or deeper) - add to current section
                if not skip_deprecated:
                    current_section["lines"].append(line)
            else:
                # Regular content line - add to current section if not deprecated
                if not skip_deprecated:
                    current_section["lines"].append(line)
        
        # Add last section
        if current_section["lines"] and len([l for l in current_section["lines"] if l.strip()]) > 0:
            sections.append(current_section)
        
        # If no sections found, return cleaned content
        if not sections:
            return self._extract_relevant_content(content_lines)
        
        # Find most relevant section using semantic matching
        best_section = None
        best_score = 0.0
        
        for section in sections:
            # Use header + first 15 lines for relevance calculation
            section_text = " ".join(section["lines"][:15])
            score = self._calculate_section_relevance(section_text, user_query)
            
            if score > best_score:
                best_score = score
                best_section = section
        
        # If we found a good match, return that section (with all its subsections)
        if best_section and best_score > 0.05:  # Lower threshold to catch more matches
            return best_section["lines"]
        
        # Fallback: return first section with substantial content (excluding metadata)
        for section in sections:
            # Count non-metadata content lines
            content_count = len([l for l in section["lines"] if l.strip() and 
                               not l.startswith("#") and 
                               not any(l.strip().startswith(p) for p in ["id:", "title:", "version:", "last_updated:", "tags:", "Version:", "Last Updated:"]) and
                               not l.strip().lower().startswith("this document")])
            if content_count >= 5:  # At least 5 non-header, non-metadata content lines
                return section["lines"]
        
        # Last fallback: return first section with any content (excluding metadata)
        for section in sections:
            # Check if section has actual content, not just metadata
            has_actual_content = any(l.strip() and 
                                   not l.startswith("#") and 
                                   not any(l.strip().startswith(p) for p in ["id:", "title:", "version:", "last_updated:", "tags:", "Version:", "Last Updated:"]) and
                                   not l.strip().lower().startswith("this document")
                                   for l in section["lines"])
            if has_actual_content:
                return section["lines"]
        
        # Final fallback: return all content (metadata will be filtered later)
        return content_lines
    
    def _extract_relevant_content(self, content_lines: List[str]) -> List[str]:
        """
        Extract relevant content from chunk - basic cleaning
        Used as fallback when section parsing doesn't work
        """
        relevant_lines = []
        skip_deprecated_section = False
        
        for line in content_lines:
            line_lower = line.lower()
            
            # Skip deprecated markers and sections
            if any(word in line_lower for word in ["deprecated", "obsolete", "no longer valid", 
                                                   "retained for historical", "old reset process"]):
                skip_deprecated_section = True
                continue
            
            # If we hit a new major section (## or #), reset skip flag
            if line.startswith("#") and line.count("#") <= 2:
                skip_deprecated_section = False
            
            # Skip lines in deprecated sections
            if skip_deprecated_section:
                continue
            
            # Skip frontmatter and metadata
            if line.strip() == "---" or any(line.strip().startswith(prefix) for prefix in 
                                          ["id:", "title:", "version:", "last_updated:", "tags:"]):
                continue
            
            relevant_lines.append(line)
            
            # Limit content length
            if len(relevant_lines) >= 30:
                break
        
        return relevant_lines
    
    def _clean_content_lines(self, lines: List[str]) -> List[str]:
        """Clean and format content lines for better readability"""
        cleaned = []
        skip_empty_count = 0
        
        for line in lines:
            # Skip excessive empty lines
            if not line.strip():
                skip_empty_count += 1
                if skip_empty_count <= 2:  # Allow max 2 consecutive empty lines
                    cleaned.append("")
                continue
            else:
                skip_empty_count = 0
            
            # Skip frontmatter markers
            if line.strip() == "---":
                continue
            
            # Skip metadata lines (case-insensitive and handle variations)
            line_lower = line.strip().lower()
            if any(line_lower.startswith(prefix) for prefix in [
                "id:", "title:", "version:", "last_updated:", "tags:",
                "version", "last updated", "this document describes"
            ]) or line.strip().startswith("Version:") or line.strip().startswith("Last Updated:"):
                continue
            
            # Keep the line
            cleaned.append(line)
        
        # Remove leading/trailing empty lines
        while cleaned and not cleaned[0].strip():
            cleaned.pop(0)
        while cleaned and not cleaned[-1].strip():
            cleaned.pop()
        
        return cleaned
    
    def _extract_clarifying_questions(self, content_lines: List[str]) -> Optional[str]:
        """Extract clarifying questions from KB content if present"""
        questions = []
        in_questions_section = False
        found_before_asking = False
        
        for i, line in enumerate(content_lines):
            line_lower = line.lower()
            line_stripped = line.strip()
            
            # Look for "### 1.1 Required Clarifying Questions" or similar subsection
            if "1.1" in line_stripped and "clarifying" in line_lower and "question" in line_lower:
                in_questions_section = True
                continue
            
            # Look for "Before suggesting steps, ask:" marker
            if "before suggesting steps" in line_lower and "ask" in line_lower:
                found_before_asking = True
                in_questions_section = True
                continue
            
            # Look for numbered questions (1., 2., 3., etc.) - must be after "Before suggesting steps"
            if in_questions_section and found_before_asking:
                # Match patterns like "1. Which browser" - must start with number and question word
                question_match = re.match(r'^\s*(\d+)\.\s+(.+)', line_stripped)
                if question_match:
                    question_num = int(question_match.group(1))
                    question_text = question_match.group(2).strip()
                    # Validate it's actually a question (contains question words or ends with ?)
                    if (len(question_text) > 10 and 
                        (any(word in question_text.lower() for word in ["which", "what", "are you", "how", "when", "where"]) or
                         question_text.endswith("?"))):
                        questions.append(question_text)
                elif line_stripped and not line.startswith("#") and questions:
                    # Continue collecting if it's part of the last question (multi-line)
                    if not re.match(r'^\d+\.', line_stripped):  # Not a new numbered item
                        questions[-1] += " " + line_stripped
            
            # Stop if we hit the next subsection (1.2) or major section
            if (line_stripped.startswith("### 1.2") or 
                (line_stripped.startswith("##") and not line_stripped.startswith("###"))):
                if in_questions_section:
                    break
        
        if questions and len(questions) >= 2:  # Need at least 2 questions to be valid
            # Format questions nicely
            formatted = "Before suggesting steps, please answer:\n\n"
            for i, q in enumerate(questions[:3], 1):  # Limit to 3 questions
                formatted += f"{i}. {q}\n"
            return formatted
        
        return None
    
    async def _format_response(self, chunks: List[Dict], user_message: str) -> str:
        """
        Format response from KB chunks - trust vector search results
        Chunks are already sorted by similarity score from vector search
        """
        if not chunks:
            return "This is not covered in the knowledge base. Please escalate this issue to a support engineer."
        
        # Use the top chunk (highest similarity score from vector search)
        # Vector search already found the most relevant content using embeddings
        best_chunk = chunks[0]
        content_lines = best_chunk.get("content", [])
        
        # Check if chunk is deprecated (vector search might return it if it's the only match)
        content_text = " ".join(content_lines).lower()
        is_deprecated = any(word in content_text for word in [
            "deprecated", "obsolete", "no longer valid", 
            "retained for historical reference only"
        ])
        
        # If deprecated and we have other chunks, try next one
        if is_deprecated and len(chunks) > 1:
            best_chunk = chunks[1]
            content_lines = best_chunk.get("content", [])
        
        # CRITICAL: Check if chunk only contains metadata/description (not actual content)
        # If so, skip it and try next chunk or get all chunks from document
        content_text = " ".join(content_lines).lower()
        is_metadata_only = (
            ("version:" in content_text or "last updated:" in content_text) and
            ("##" not in " ".join(content_lines[:20])) and  # No sections in first 20 lines
            len([l for l in content_lines if l.strip() and not l.startswith("#") and 
                 not any(l.strip().startswith(p) for p in ["id:", "title:", "version:", "last_updated:", "tags:"])]) < 5
        )
        
        # If this chunk is metadata-only, try to get actual content chunks from the same document
        if is_metadata_only and best_chunk.get("id", ""):
            chunk_id_base = best_chunk.get("id", "").split("_chunk_")[0] if "_chunk_" in best_chunk.get("id", "") else ""
            if chunk_id_base:
                # Get all chunks from this document to find ones with actual content
                all_doc_chunks = await self.vector_store.get_all_chunks_from_document(chunk_id_base)
                if all_doc_chunks:
                    # Find chunks with actual sections (not just metadata)
                    for doc_chunk in all_doc_chunks:
                        doc_content = doc_chunk.get("content", "")
                        if doc_content and "##" in doc_content and len(doc_content) > 200:
                            # This chunk has sections and substantial content - use it
                            best_chunk = doc_chunk
                            content_lines = doc_content.split("\n") if isinstance(doc_content, str) else doc_content
                            break
        
        # Extract relevant section using semantic matching (not hardcoded keywords)
        # Vector search found the right chunk, now find the right section within it
        relevant_lines = self._extract_relevant_section(content_lines, user_message)
        cleaned_lines = self._clean_content_lines(relevant_lines)
        
        # CRITICAL: Combine ALL chunks from the same document that contain the same section
        # This ensures we get the complete section even if it's split across multiple chunks
        best_chunk_id_base = best_chunk.get("id", "").split("_chunk_")[0] if "_chunk_" in best_chunk.get("id", "") else ""
        
        if best_chunk_id_base:
            # Find the section number we're working with (e.g., "## 1. Login Redirection Loop")
            section_header = None
            section_num = None
            for line in cleaned_lines:
                if line.startswith("##") and not line.startswith("###"):
                    section_header = line.strip()
                    section_match = re.search(r'^##\s+(\d+)\.', section_header)
                    if section_match:
                        section_num = section_match.group(1)
                    break
            
            if section_num:
                # CRITICAL: Get ALL chunks from the same document from database
                # This ensures we get chunk_3 even if it wasn't in vector search results
                try:
                    # Get all chunks from the document (not just from vector search)
                    all_doc_chunks = await self.vector_store.get_all_chunks_from_document(best_chunk_id_base)
                    
                    if all_doc_chunks:
                        # Find the chunk that contains the actual section N header (## N.)
                        # Skip chunks that only have summaries or "Common Symptoms"
                        section_chunk_idx = None
                        for i, chunk in enumerate(all_doc_chunks):
                            chunk_content = chunk.get("content", "")
                            # Look for the actual section header, not just mentions
                            # Must have "## N." as a major header, not in a summary list
                            if re.search(rf'^##\s+{section_num}\.', chunk_content, re.MULTILINE):
                                # Make sure it's not just a summary list item
                                if "Common Symptoms" not in chunk_content[:200]:
                                    section_chunk_idx = i
                                    break
                        
                        if section_chunk_idx is not None:
                            # Start fresh with content from the section chunk
                            # Don't use cleaned_lines from best_chunk - rebuild from section chunk
                            section_chunk = all_doc_chunks[section_chunk_idx]
                            section_content = section_chunk.get("content", "")
                            section_lines = section_content.split("\n") if isinstance(section_content, str) else section_content
                            
                            # Extract section N from this chunk
                            section_lines_cleaned = self._clean_content_lines(section_lines)
                            section_start_idx = None
                            for i, line in enumerate(section_lines_cleaned):
                                if re.search(rf'^##\s+{section_num}\.', line.strip()):
                                    section_start_idx = i
                                    break
                            
                            if section_start_idx is not None:
                                # Start from section header - rebuild clean content
                                combined_content = []
                                seen_content_hashes = set()  # Use hash to avoid duplicates better
                                
                                # Add section header and content from section chunk
                                for line in section_lines_cleaned[section_start_idx:]:
                                    line_stripped = line.strip()
                                    # Stop if we hit next major section in same chunk
                                    if line_stripped.startswith("##") and not line_stripped.startswith("###"):
                                        next_section_match = re.search(r'^##\s+(\d+)\.', line_stripped)
                                        if next_section_match and int(next_section_match.group(1)) > int(section_num):
                                            break
                                    
                                    if line_stripped:
                                        line_hash = hash(line_stripped)
                                        if line_hash not in seen_content_hashes:
                                            combined_content.append(line)
                                            seen_content_hashes.add(line_hash)
                                
                                # Now add content from subsequent chunks until section N+1
                                for i in range(section_chunk_idx + 1, len(all_doc_chunks)):
                                    chunk = all_doc_chunks[i]
                                    other_content = chunk.get("content", "")
                                    if not other_content:
                                        continue
                                    
                                    # Skip chunks that are summaries (have "Common Symptoms" or numbered list summaries)
                                    if "Common Symptoms" in other_content[:300]:
                                        continue
                                    
                                    # Convert to lines
                                    other_lines = other_content.split("\n") if isinstance(other_content, str) else other_content
                                    other_cleaned = self._clean_content_lines(other_lines)
                                    
                                    # Check if this chunk has section N+1 (if so, stop)
                                    # Also stop at internal/system documentation sections (not for users)
                                    # Dynamically determine if we need more content (minimal content = include policy/behavior)
                                    current_content_text = " ".join(combined_content).lower()
                                    has_minimal_content = len([l for l in combined_content 
                                                              if l.strip() and not l.startswith("#")]) < 5
                                    has_solution_steps = any(
                                        "self-service steps" in l.lower() or "instruct the user" in l.lower() or
                                        "solution" in l.lower() or re.search(r'^\d+\.\s+', l.strip())
                                        for l in combined_content
                                    )
                                    
                                    has_next_section = False
                                    next_section_start = None
                                    for j, line in enumerate(other_cleaned):
                                        line_stripped = line.strip()
                                        
                                        # Dynamically detect internal documentation sections
                                        # Look for patterns that indicate system/internal documentation
                                        if line_stripped.startswith("###"):
                                            # Truly internal sections (always stop)
                                            internal_keywords = [
                                                "escalation criteria",
                                                "escalation rules",
                                                "when escalating",
                                                "capture:"
                                            ]
                                            # Conditionally internal sections (stop only if we have solutions)
                                            conditional_internal = [
                                                "ai help desk behavior",
                                                "system behavior"
                                            ]
                                            # Policy sections - check if user-facing
                                            policy_keywords = ["policy"]
                                            
                                            line_lower = line_stripped.lower()
                                            # Always stop at truly internal sections
                                            if any(keyword in line_lower for keyword in internal_keywords):
                                                has_next_section = True
                                                next_section_start = j
                                                break
                                            # For conditional internal, only stop if we have solution content
                                            elif any(keyword in line_lower for keyword in conditional_internal):
                                                if has_solution_steps:
                                                    # We have solutions - stop at internal behavior sections
                                                    has_next_section = True
                                                    next_section_start = j
                                                    break
                                                # No solutions - continue to include behavior sections
                                            # For policy sections, check if user-facing
                                            elif any(keyword in line_lower for keyword in policy_keywords):
                                                # Check if policy contains user restrictions
                                                policy_content = " ".join(other_cleaned[j:min(j+10, len(other_cleaned))]).lower()
                                                has_user_restrictions = any(phrase in policy_content for phrase in [
                                                    "not allowed", "restricted", "cannot", "may not", "prohibited"
                                                ])
                                                # Stop only if policy is system-level AND we have solutions
                                                if not has_user_restrictions and has_solution_steps:
                                                    has_next_section = True
                                                    next_section_start = j
                                                    break
                                                # Otherwise continue (user-facing policy or no solutions)
                                        
                                        # Stop at next major section (## N+1)
                                        if line_stripped.startswith("##") and not line_stripped.startswith("###"):
                                            next_section_match = re.search(r'^##\s+(\d+)\.', line_stripped)
                                            if next_section_match:
                                                next_section_num = next_section_match.group(1)
                                                if int(next_section_num) > int(section_num):
                                                    has_next_section = True
                                                    next_section_start = j
                                                    break
                                    
                                    if has_next_section and next_section_start is not None:
                                        # We've hit the next section - add content up to that point
                                        for line in other_cleaned[:next_section_start]:
                                            line_stripped = line.strip()
                                            if line_stripped:
                                                line_hash = hash(line_stripped)
                                                if line_hash not in seen_content_hashes:
                                                    combined_content.append(line)
                                                    seen_content_hashes.add(line_hash)
                                        break  # Stop processing more chunks
                                    
                                    # Add all content from this chunk (it's part of section N)
                                    for line in other_cleaned:
                                        line_stripped = line.strip()
                                        if line_stripped:
                                            line_hash = hash(line_stripped)
                                            if line_hash not in seen_content_hashes:
                                                combined_content.append(line)
                                                seen_content_hashes.add(line_hash)
                                
                                cleaned_lines = combined_content
                except Exception as e:
                    # Fallback to original logic if database query fails
                    print(f"Warning: Could not get all chunks from document: {str(e)}")
                    pass
        
        # Count non-empty, non-header, non-metadata content lines
        # Exclude metadata lines like "Version:", "Last Updated:", etc.
        content_lines_count = len([l for l in cleaned_lines if l.strip() and 
                                   not l.startswith("#") and 
                                   not any(l.strip().startswith(p) for p in ["id:", "title:", "version:", "last_updated:", "tags:", "Version:", "Last Updated:", "This document describes"])])
        
        # Extract clarifying questions from KB content (before formatting response)
        # NOTE: We'll only use these if confidence is low - high confidence means skip questions
        clarifying_questions = self._extract_clarifying_questions(cleaned_lines)
        
        # Calculate confidence from chunk scores to decide if we should show questions
        # Use top chunk score (best match) rather than average for better accuracy
        if chunks:
            top_score = max(chunk.get("score", 0) for chunk in chunks)
            # If top score is very high (>0.8), boost confidence significantly
            # If top score is moderate (0.5-0.8), use moderate confidence
            # If top score is low (<0.5), use low confidence
            if top_score >= 0.8:
                confidence = min(top_score * 1.1, 0.95)  # High confidence for very good matches
            elif top_score >= 0.5:
                confidence = min(top_score * 1.0, 0.85)  # Moderate confidence
            else:
                confidence = min(top_score * 1.2, 0.70)  # Lower confidence, but still boosted
            avg_score = sum(chunk.get("score", 0) for chunk in chunks) / len(chunks)
            # Use weighted average: 70% top score, 30% average (top score is more important)
            confidence = min((top_score * 0.7 + avg_score * 0.3) * 1.15, 0.95)
        else:
            confidence = 0.3
        
        # CRITICAL: Check for "not in KB" BEFORE any formatting
        # If confidence is very low (< 0.25), be very strict about what counts as "actual content"
        # Only count lines that have actionable content (instructions, steps, solutions), not just headers
        # This handles cases where vector search returns irrelevant chunks due to low similarity
        if confidence < 0.25:
            # Count only lines with actual actionable content (not just headers or keywords)
            actionable_content_lines = [
                line for line in cleaned_lines
                if line.strip() and not line.startswith("#") and
                not line.strip().startswith("**Reference:**") and
                not line.strip().startswith("*Additional") and
                (re.search(r'^\d+\.\s+', line.strip()) or  # Numbered steps
                 "instruct" in line.lower() or "step" in line.lower() or "procedure" in line.lower() or
                 "solution" in line.lower() or "troubleshoot" in line.lower() or
                 "workaround" in line.lower() or "how to" in line.lower() or
                 len(line.strip()) > 50)  # Substantial content (not just "Symptom:" header)
            ]
            
            # Check if content is just headers/references (not actual KB content)
            # Be very strict - if most lines are headers/references/short, it's not real content
            non_empty_lines = [line for line in cleaned_lines if line.strip()]
            if non_empty_lines:
                headers_refs_count = sum(
                    1 for line in non_empty_lines
                    if (line.strip().startswith("#") or  # Headers
                        line.strip().startswith("**Reference:**") or
                        line.strip().startswith("*Additional") or
                        "reference" in line.lower() or "additional relevant" in line.lower() or
                        len(line.strip()) < 20)  # Very short lines (like "Symptom:")
                )
                # If 80% or more of lines are headers/references/short, it's not real content
                is_only_headers_references = (headers_refs_count / len(non_empty_lines)) >= 0.8
            else:
                is_only_headers_references = True
            
            # If we have very few actionable content lines OR only headers/references, say not in KB
            if len(actionable_content_lines) < 2 or is_only_headers_references:
                # CRITICAL: Return early - don't format response
                return "This is not covered in the knowledge base. Please escalate this issue to a support engineer."
        
        # If we have good content, format it
        # BUT: Double-check that we have actual content, not just headers/references
        # This is a safety check in case the earlier check didn't catch it
        if cleaned_lines and content_lines_count >= 3:
            # Final safety check: if confidence is very low, verify we have actual content
            if confidence < 0.25:
                # Re-check if we have actionable content (safety net)
                actionable_check = [
                    line for line in cleaned_lines
                    if line.strip() and not line.startswith("#") and
                    not line.strip().startswith("**Reference:**") and
                    not line.strip().startswith("*Additional") and
                    (re.search(r'^\d+\.\s+', line.strip()) or
                     "instruct" in line.lower() or "step" in line.lower() or "procedure" in line.lower() or
                     "solution" in line.lower() or "troubleshoot" in line.lower() or
                     "workaround" in line.lower() or "how to" in line.lower() or
                     len(line.strip()) > 50)
                ]
                non_empty = [line for line in cleaned_lines if line.strip()]
                if non_empty:
                    headers_refs = sum(
                        1 for line in non_empty
                        if (line.strip().startswith("#") or
                            line.strip().startswith("**Reference:**") or
                            line.strip().startswith("*Additional") or
                            "reference" in line.lower() or "additional relevant" in line.lower() or
                            len(line.strip()) < 20)
                    )
                    is_only_refs = (headers_refs / len(non_empty)) >= 0.8
                else:
                    is_only_refs = True
                
                # If we don't have actionable content, return "not in KB"
                if len(actionable_check) < 2 or is_only_refs:
                    return "This is not covered in the knowledge base. Please escalate this issue to a support engineer."
            
            response = "Based on the knowledge base:\n\n"
            
            # Build the main content
            # CRITICAL: If we have solution steps (1.2), always show them directly
            # Only show clarifying questions if confidence is VERY LOW (< 0.5) and no solution steps
            main_content_lines = []
            skip_questions_section = False
            
            # Check if we have solution steps in the content
            has_solution_steps = any("1.2" in line or "Self-Service Steps" in line or "Instruct the user to" in line for line in cleaned_lines)
            
            # If we have solution steps OR confidence is high, skip questions and show solution
            if has_solution_steps or confidence >= 0.90:
                # We have solution - skip all clarifying questions, go straight to solution
                skip_questions_section = True
                clarifying_questions = None  # Don't show questions at all
            elif confidence < 0.5:
                # Very low confidence - might need questions, but only if no solution steps
                if not has_solution_steps:
                    # Keep clarifying questions for very low confidence cases
                    pass
                else:
                    # Even with low confidence, if we have solution steps, show them
                    skip_questions_section = True
                    clarifying_questions = None
            
            skip_internal_section = False  # Track if we're in internal/system documentation section
            
            for line_idx, line in enumerate(cleaned_lines):
                line_stripped = line.strip()
                
                # CRITICAL: Skip metadata lines (Version, Last Updated, document description)
                # These should not appear in user-facing responses
                if any(line_stripped.startswith(prefix) for prefix in [
                    "Version:", "Last Updated:", "This document describes", 
                    "version:", "last_updated:", "id:", "title:", "tags:"
                ]) or line_stripped.lower().startswith("this document"):
                    continue
                
                # Skip the "### 1.1 Required Clarifying Questions" header and "Before suggesting steps" line
                # if we're skipping questions (high confidence) or extracted them separately
                if skip_questions_section or clarifying_questions:
                    if "1.1" in line_stripped and "clarifying" in line_stripped.lower():
                        skip_questions_section = True
                        continue
                    if skip_questions_section and "before suggesting steps" in line_stripped.lower():
                        continue
                    if skip_questions_section and re.match(r'^\d+\.\s+', line_stripped):
                        # Skip numbered questions if we're skipping the section
                        if any(word in line_stripped.lower() for word in ["which", "what", "are you", "how", "when"]):
                            continue
                    if skip_questions_section and line_stripped.startswith("### 1.2"):
                        skip_questions_section = False

                is_internal_section_header = False
                
                content_before_current = [l for l in cleaned_lines[:line_idx] 
                                         if l.strip() and not l.startswith("#") and
                                         not any(l.strip().startswith(p) for p in 
                                                ["id:", "title:", "version:", "last_updated:", "tags:", 
                                                 "Version:", "Last Updated:", "This document"])]
                has_minimal_content = len(content_before_current) < 5  # Just symptom, no solution steps
                
                # Check if we have solution steps or instructions elsewhere
                has_solution_content = any(
                    "self-service steps" in l.lower() or "instruct the user" in l.lower() or
                    "solution" in l.lower() or "steps" in l.lower() or "procedure" in l.lower() or
                    re.search(r'^\d+\.\s+', l.strip())  # Numbered steps
                    for l in cleaned_lines[:line_idx+30]
                )
                
                if line_stripped.startswith("###"):
                    # Check if this subsection header indicates internal documentation
                    # Truly internal sections (always skip)
                    internal_keywords = [
                        "escalation criteria",
                        "escalation rules",
                        "when escalating",
                        "capture:",
                    ]
                    # Conditionally internal sections (show if minimal content, skip if we have solutions)
                    conditional_internal_keywords = [
                        "ai help desk behavior",
                        "system behavior",
                        "internal",
                    ]
                    # Policy sections - check if they're user-facing (restrictions) vs system-level
                    policy_keywords = ["policy"]
                    
                    line_lower = line_stripped.lower()
                    # Always skip truly internal sections
                    if any(keyword in line_lower for keyword in internal_keywords):
                        is_internal_section_header = True
                    # Conditionally skip based on content availability
                    elif any(keyword in line_lower for keyword in conditional_internal_keywords):
                        # Show if we have minimal content (no solutions), skip if we have solutions
                        if has_minimal_content and not has_solution_content:
                            is_internal_section_header = False  # Show it - it's the only content
                        else:
                            is_internal_section_header = True  # Skip it - we have better content
                    # Policy sections - show if they contain user-facing restrictions
                    elif any(keyword in line_lower for keyword in policy_keywords):
                        # Check if policy contains user restrictions (user-facing) vs system rules (internal)
                        # Look ahead to see if policy mentions "not allowed", "restricted", etc. (user-facing)
                        # or "system must", "when escalating" (internal)
                        policy_content = " ".join(cleaned_lines[line_idx:min(line_idx+10, len(cleaned_lines))]).lower()
                        has_user_restrictions = any(phrase in policy_content for phrase in [
                            "not allowed", "restricted", "cannot", "may not", "prohibited"
                        ])
                        has_system_rules = any(phrase in policy_content for phrase in [
                            "system must", "when escalating", "capture", "ai help desk must"
                        ])
                        
                        if has_user_restrictions and not has_system_rules:
                            # User-facing policy - show it
                            is_internal_section_header = False
                        elif has_minimal_content and not has_solution_content:
                            # Show policy if it's the only content available
                            is_internal_section_header = False
                        else:
                            # System-level policy - skip if we have other content
                            is_internal_section_header = has_solution_content
                
                # Check if line content indicates internal/system documentation
                if not is_internal_section_header and line_stripped:
                    # Look for patterns that indicate this is system documentation
                    internal_content_patterns = [
                        r"escalate to tier \d+",
                        r"when escalating",
                        r"capture:",
                        r"system must",
                        r"ai help desk must",
                        r"internal",
                        r"not for users",
                        r"system-level"
                    ]
                    line_lower = line_stripped.lower()
                    for pattern in internal_content_patterns:
                        if re.search(pattern, line_lower):
                            is_internal_section_header = True
                            break
                
                if is_internal_section_header:
                    skip_internal_section = True
                    continue
                
                if skip_internal_section:
                    # Skip all content until we hit the next major section (## 2. or end)
                    if line_stripped.startswith("##") and not line_stripped.startswith("###"):
                        # Hit next major section - stop skipping
                        skip_internal_section = False
                        # Don't include this line either (it's the next section)
                        continue
                    
                    # CRITICAL: Dynamically convert AI instructions to user-facing messages
                    # This works for any section, not just hardcoded ones
                    line_lower = line_stripped.lower()
                    
                    # Pattern 1: "Inform the user that..." -> Extract the message
                    if "inform the user that" in line_lower:
                        user_message = line_stripped.split("inform the user that", 1)[-1].strip()
                        if user_message:
                            skip_internal_section = False
                            main_content_lines.append(user_message)
                            continue
                    
                    # Pattern 2: "Escalate to Tier X..." -> Convert to user-facing escalation message
                    elif "escalate to tier" in line_lower:
                        tier_match = re.search(r'tier (\d+)', line_lower)
                        if tier_match:
                            tier_num = tier_match.group(1)
                            skip_internal_section = False
                            main_content_lines.append(f"This issue will be escalated to Tier {tier_num} (Support Engineer).")
                            continue
                    
                    # Pattern 3: Informational content that should be shown (not AI instructions)
                    # Look for content that explains the issue or provides context
                    elif not any(phrase in line_lower for phrase in [
                        "do not provide", "must never", "ai help desk must", "system must",
                        "when escalating", "capture:", "internal"
                    ]):
                        # Check if line contains informational content (not just instructions)
                        informational_patterns = [
                            r"platform-level",
                            r"not allowed",
                            r"restricted",
                            r"cannot",
                            r"may not",
                            r"prohibited"
                        ]
                        if any(re.search(pattern, line_lower) for pattern in informational_patterns):
                            skip_internal_section = False
                            main_content_lines.append(line)
                            continue
                    
                    # Pattern 4: Policy header - convert to user-friendly format
                    if line_stripped.startswith("###") and "policy" in line_lower:
                        skip_internal_section = False
                        # Extract policy number if present (e.g., "### 3.1 Policy" -> "### Policy")
                        policy_match = re.search(r'###\s*[\d\.]+\s*(.+)', line_stripped)
                        if policy_match:
                            main_content_lines.append(f"### {policy_match.group(1).strip()}")
                        else:
                            main_content_lines.append("### Policy")
                        continue
                    
                    # Pattern 5: AI Help Desk Behavior header - skip header but process content
                    if line_stripped.startswith("###") and ("ai help desk behavior" in line_lower or "system behavior" in line_lower):
                        skip_internal_section = False
                        # Skip the header, but process content below
                        continue
                    
                    # Skip this line (it's part of internal documentation)
                    if skip_internal_section:
                        continue
                
                if not skip_questions_section or (skip_questions_section and line_stripped.startswith("### 1.2")):
                    main_content_lines.append(line)
            
            # Add clarifying questions at the top ONLY if confidence is low and we have questions
            if clarifying_questions and confidence < 0.90:
                response += clarifying_questions + "\n\n"
            
            response += "\n".join(main_content_lines)
            response += f"\n\n**Reference:** {best_chunk.get('title', 'KB Document')}"
            
            # If multiple relevant chunks, mention them briefly
            if len(chunks) > 1:
                other_titles = [c.get("title", "") for c in chunks[1:3] if c.get("title")]
                if other_titles:
                    response += f"\n\n*Additional relevant documents: {', '.join(other_titles)}*"
            
            return response
        
        # If we only got headers, try to get more content from the chunk
        if cleaned_lines and content_lines_count < 3:
            # Try to get more lines from the original content
            all_cleaned = self._clean_content_lines(content_lines)
            if len(all_cleaned) > len(cleaned_lines):
                # Use more content
                response = "Based on the knowledge base:\n\n"
                response += "\n".join(all_cleaned[:50])  # Increased limit to 50 lines
                response += f"\n\n**Reference:** {best_chunk.get('title', 'KB Document')}"
                return response
        
        # Fallback: if content is too short or empty, and confidence is very low
        # Explicitly state it's not covered in KB
        if confidence < 0.25:
            return "This is not covered in the knowledge base. Please escalate this issue to a support engineer."
        
        # If confidence is higher but content is minimal, provide a more helpful message
        return f"This issue is mentioned in the knowledge base, but the content may need more context. Please provide additional details, or this will be escalated to a support engineer.\n\n**Reference:** {best_chunk.get('title', 'KB Document')}"
    
    async def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 1000
    ) -> str:
        """Generate response using templates (no LLM)"""
        # Extract KB chunks from system prompt
        if "Knowledge Base Chunks:" not in system_prompt:
            return "I cannot provide an answer as no relevant knowledge base content was found. Please escalate this issue."
        
        kb_section = system_prompt.split("Knowledge Base Chunks:")[1]
        
        if not kb_section.strip() or "--- KB Document" not in kb_section:
            return "This is not covered in the knowledge base. Please escalate this issue to a support engineer."
        
        # Parse all KB chunks
        chunks = self._parse_kb_chunks(kb_section)
        
        if not chunks:
            return "This is not covered in the knowledge base. Please escalate this issue to a support engineer."
        
        # Get user message for context
        user_message = ""
        if messages:
            user_message = messages[-1].get("content", "")
        
        # Prioritize chunks (prefer newer, non-deprecated)
        prioritized_chunks = self._prioritize_chunks(chunks)
        
        # Format response
        return await self._format_response(prioritized_chunks, user_message)

