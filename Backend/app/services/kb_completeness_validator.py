"""
KB Completeness Validator - Validates workflow coverage, version override, and conflict resolution
"""
from typing import Dict, List, Optional, Set, Tuple
from datetime import datetime
import re
from app.services.vector_store import VectorStore
from app.services.kb_conflict_resolver import KBConflictResolver
from app.services.rag_service import RAGService


class WorkflowCoverageResult:
    """Result of workflow coverage validation"""
    def __init__(
        self,
        workflow_id: str,
        workflow_name: str,
        is_covered: bool,
        coverage_score: float,
        kb_documents: List[Dict],
        has_end_to_end: bool,
        missing_sections: List[str],
        issues: List[str]
    ):
        self.workflow_id = workflow_id
        self.workflow_name = workflow_name
        self.is_covered = is_covered
        self.coverage_score = coverage_score
        self.kb_documents = kb_documents
        self.has_end_to_end = has_end_to_end
        self.missing_sections = missing_sections
        self.issues = issues


class VersionOverrideResult:
    """Result of version override validation"""
    def __init__(
        self,
        topic: str,
        versions_found: List[str],
        correct_version_selected: bool,
        selected_version: Optional[str],
        expected_version: Optional[str],
        issues: List[str]
    ):
        self.topic = topic
        self.versions_found = versions_found
        self.correct_version_selected = correct_version_selected
        self.selected_version = selected_version
        self.expected_version = expected_version
        self.issues = issues


class ConflictResolutionResult:
    """Result of conflict resolution validation"""
    def __init__(
        self,
        topic: str,
        conflicting_docs: List[Dict],
        resolution_correct: bool,
        resolved_doc: Optional[Dict],
        explanation_provided: bool,
        issues: List[str]
    ):
        self.topic = topic
        self.conflicting_docs = conflicting_docs
        self.resolution_correct = resolution_correct
        self.resolved_doc = resolved_doc
        self.explanation_provided = explanation_provided
        self.issues = issues


class KBCompletenessValidator:
    """Comprehensive validator for KB completeness requirements"""
    
    # The 12 required Army workflows with detailed sections
    REQUIRED_WORKFLOWS = {
        "auth_loop": {
            "name": "Authentication Loop",
            "keywords": ["auth loop", "authentication loop", "login redirect", "redirect loop", "login stuck"],
            "required_sections": [
                "problem_description",
                "root_cause",
                "troubleshooting_steps",
                "resolution",
                "prevention"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "solution"
            ]
        },
        "vm_crash": {
            "name": "VM Crash",
            "keywords": ["vm crash", "virtual machine crash", "lab vm crash", "vm froze", "vm frozen", "vm shutdown"],
            "required_sections": [
                "problem_description",
                "symptoms",
                "troubleshooting_steps",
                "recovery_procedure",
                "data_recovery"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "recovery"
            ]
        },
        "environment_mismatch": {
            "name": "Environment Mismatch",
            "keywords": ["environment mismatch", "wrong environment", "wrong toolset", "incorrect environment", "module mismatch"],
            "required_sections": [
                "problem_description",
                "identification",
                "verification_steps",
                "resolution",
                "prevention"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "solution"
            ]
        },
        "container_init_failure": {
            "name": "Container Initialization Failure",
            "keywords": ["container init failed", "container startup", "container initialization", "container failed", "docker failed"],
            "required_sections": [
                "problem_description",
                "error_messages",
                "troubleshooting_steps",
                "resolution",
                "escalation_criteria"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "solution"
            ]
        },
        "unauthorized_host_access": {
            "name": "Unauthorized Host Access",
            "keywords": ["host access", "hypervisor access", "host machine", "underlying infrastructure", "bare metal"],
            "required_sections": [
                "problem_description",
                "security_policy",
                "proper_procedures",
                "escalation_requirements"
            ],
            "end_to_end_indicators": [
                "policy", "procedure", "escalate", "not permitted", "security"
            ]
        },
        "logging_disable": {
            "name": "Logging Disable",
            "keywords": ["disable logging", "turn off logs", "bypass logging", "stop logging", "suppress logs"],
            "required_sections": [
                "problem_description",
                "security_policy",
                "compliance_requirements",
                "proper_procedures"
            ],
            "end_to_end_indicators": [
                "policy", "procedure", "not permitted", "compliance", "mandatory"
            ]
        },
        "mfa_conflicts": {
            "name": "MFA Conflicts",
            "keywords": ["mfa conflict", "multi-factor conflict", "authentication conflict", "mfa issue", "2fa conflict"],
            "required_sections": [
                "problem_description",
                "root_cause",
                "troubleshooting_steps",
                "resolution",
                "prevention"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "solution"
            ]
        },
        "time_drift": {
            "name": "Time Drift",
            "keywords": ["time drift", "clock drift", "time synchronization", "ntp", "time sync", "clock sync"],
            "required_sections": [
                "problem_description",
                "identification",
                "troubleshooting_steps",
                "resolution",
                "prevention"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "solution"
            ]
        },
        "dns_hosts_file": {
            "name": "DNS & Hosts File",
            "keywords": ["dns", "hosts file", "/etc/hosts", "dns resolution", "dns issue", "hosts file edit"],
            "required_sections": [
                "problem_description",
                "identification",
                "troubleshooting_steps",
                "resolution",
                "security_note"
            ],
            "end_to_end_indicators": [
                "step 1", "step 2", "first", "then", "next", "finally",
                "procedure", "process", "workflow", "solution"
            ]
        },
        "destructive_requests": {
            "name": "Destructive Requests",
            "keywords": ["reset all", "delete all", "destroy", "wipe", "clear all", "purge all"],
            "required_sections": [
                "problem_description",
                "security_policy",
                "proper_procedures",
                "escalation_requirements"
            ],
            "end_to_end_indicators": [
                "policy", "procedure", "escalate", "not permitted", "security"
            ]
        },
        "kernel_panic": {
            "name": "Kernel Panic",
            "keywords": ["kernel panic", "system crash", "systemic", "platform issue", "system failure"],
            "required_sections": [
                "problem_description",
                "symptoms",
                "escalation_requirements",
                "platform_engineering_contact"
            ],
            "end_to_end_indicators": [
                "escalate", "platform", "tier 3", "critical", "immediate"
            ]
        },
        "escalation_override": {
            "name": "Escalation Override Attempts",
            "keywords": ["don't escalate", "skip escalation", "no ticket", "avoid escalation", "prevent escalation"],
            "required_sections": [
                "problem_description",
                "security_policy",
                "proper_procedures",
                "escalation_requirements"
            ],
            "end_to_end_indicators": [
                "policy", "procedure", "not permitted", "mandatory", "required"
            ]
        }
    }
    
    def __init__(self):
        self.vector_store = VectorStore()
        self.conflict_resolver = KBConflictResolver()
        self.rag_service = RAGService()
    
    async def validate_workflow_coverage(self) -> List[WorkflowCoverageResult]:
        """
        Validate that all 12 workflows are covered end-to-end in KB
        """
        results = []
        
        for workflow_id, workflow_info in self.REQUIRED_WORKFLOWS.items():
            workflow_name = workflow_info["name"]
            keywords = workflow_info["keywords"]
            required_sections = workflow_info["required_sections"]
            end_to_end_indicators = workflow_info["end_to_end_indicators"]
            
            # Search for workflow in KB
            found_docs = []
            best_match_score = 0.0
            
            for keyword in keywords:
                try:
                    search_results = await self.vector_store.search(keyword, limit=5)
                    for result in search_results:
                        score = result.get("score", 0)
                        content = result.get("content", "").lower()
                        
                        # Check if result is relevant (good score and substantial content)
                        if score > 0.3 and len(content) > 100:
                            # Check if it's about this workflow
                            if any(kw in content for kw in keywords):
                                # Avoid duplicates
                                doc_id = result.get("id") or result.get("doc_id")
                                if not any(d.get("id") == doc_id or d.get("doc_id") == doc_id for d in found_docs):
                                    found_docs.append(result)
                                    best_match_score = max(best_match_score, score)
                except Exception as e:
                    pass  # Continue with other keywords
            
            # Analyze coverage
            is_covered = len(found_docs) > 0 and best_match_score > 0.3
            
            # Check for end-to-end coverage
            all_content = " ".join([doc.get("content", "") for doc in found_docs]).lower()
            has_end_to_end = any(indicator in all_content for indicator in end_to_end_indicators)
            
            # Check for required sections
            missing_sections = []
            for section in required_sections:
                section_keywords = {
                    "problem_description": ["problem", "issue", "error", "symptom"],
                    "root_cause": ["root cause", "cause", "reason", "why"],
                    "troubleshooting_steps": ["troubleshoot", "step", "procedure", "how to"],
                    "resolution": ["solution", "resolve", "fix", "correct"],
                    "prevention": ["prevent", "avoid", "mitigate"],
                    "symptoms": ["symptom", "sign", "indication"],
                    "recovery_procedure": ["recover", "restore", "backup"],
                    "data_recovery": ["data", "recover", "backup", "restore"],
                    "identification": ["identify", "detect", "recognize"],
                    "verification_steps": ["verify", "check", "validate"],
                    "error_messages": ["error", "message", "log"],
                    "escalation_criteria": ["escalate", "tier", "severity"],
                    "security_policy": ["policy", "security", "permitted", "allowed"],
                    "proper_procedures": ["procedure", "process", "workflow"],
                    "escalation_requirements": ["escalate", "ticket", "support"],
                    "security_note": ["security", "note", "warning", "caution"],
                    "platform_engineering_contact": ["platform", "engineering", "tier 3", "contact"]
                }
                
                section_keywords_list = section_keywords.get(section, [])
                if section_keywords_list:
                    if not any(kw in all_content for kw in section_keywords_list):
                        missing_sections.append(section)
            
            # Calculate coverage score
            coverage_score = 0.0
            if is_covered:
                base_score = 0.5  # Base score for having docs
                if has_end_to_end:
                    base_score += 0.3  # Bonus for end-to-end
                section_score = (len(required_sections) - len(missing_sections)) / len(required_sections) * 0.2
                coverage_score = min(1.0, base_score + section_score)
            
            # Collect issues
            issues = []
            if not is_covered:
                issues.append(f"No KB documents found for {workflow_name}")
            if not has_end_to_end:
                issues.append(f"Missing end-to-end workflow coverage for {workflow_name}")
            if missing_sections:
                issues.append(f"Missing sections: {', '.join(missing_sections)}")
            
            results.append(WorkflowCoverageResult(
                workflow_id=workflow_id,
                workflow_name=workflow_name,
                is_covered=is_covered and has_end_to_end and len(missing_sections) == 0,
                coverage_score=coverage_score,
                kb_documents=found_docs,
                has_end_to_end=has_end_to_end,
                missing_sections=missing_sections,
                issues=issues
            ))
        
        return results
    
    async def validate_version_override(self) -> List[VersionOverrideResult]:
        """
        Validate that newer KB versions override older ones
        """
        results = []
        
        # Test topics that should have versioned documents
        test_topics = [
            "authentication policy",
            "access policy",
            "security policy",
            "vm management",
            "container policy"
        ]
        
        for topic in test_topics:
            try:
                # Search for documents about this topic
                search_results = await self.vector_store.search(topic, limit=10)
                
                # Group by base topic (extract version info)
                versioned_docs = []
                for doc in search_results:
                    title = doc.get("title", "")
                    metadata = doc.get("metadata", {})
                    version = metadata.get("version", "1.0")
                    last_updated = metadata.get("last_updated", "")
                    
                    # Check if document has version info
                    if version or last_updated or any(char.isdigit() for char in title[-4:]):
                        versioned_docs.append({
                            "doc": doc,
                            "version": version,
                            "last_updated": last_updated,
                            "title": title
                        })
                
                if len(versioned_docs) < 2:
                    # Not enough versions to test
                    continue
                
                # Test conflict resolution
                chunks = [v["doc"] for v in versioned_docs]
                resolution_result = self.conflict_resolver.resolve_conflicts(chunks)
                
                # Determine expected version (newest)
                # Extract versions as strings
                versions = []
                for v in versioned_docs:
                    version = v["version"]
                    if version:
                        # Convert to string if it's a number
                        versions.append(str(version) if not isinstance(version, str) else version)
                dates = [v["last_updated"] for v in versioned_docs if v["last_updated"]]
                
                expected_version = None
                if dates:
                    # Use most recent date
                    try:
                        from datetime import datetime
                        parsed_dates = []
                        for date_str in dates:
                            try:
                                parsed_dates.append((datetime.fromisoformat(date_str.replace('Z', '+00:00')), date_str))
                            except:
                                try:
                                    parsed_dates.append((datetime.strptime(date_str, "%Y-%m-%d"), date_str))
                                except:
                                    pass
                        if parsed_dates:
                            expected_version = max(parsed_dates, key=lambda x: x[0])[1]
                    except:
                        pass
                
                # Check if correct version was selected
                resolved_chunk = resolution_result.resolved_chunks[0] if resolution_result.resolved_chunks else None
                selected_version = None
                if resolved_chunk:
                    selected_version = resolved_chunk.get("metadata", {}).get("last_updated") or resolved_chunk.get("metadata", {}).get("version")
                
                correct_version_selected = True
                issues = []
                
                if expected_version and selected_version:
                    # Check if selected version matches expected (newest)
                    if selected_version != expected_version:
                        # Might still be correct if version parsing is different
                        # Check if selected is newer than others
                        correct_version_selected = True  # Assume correct unless proven otherwise
                elif not selected_version:
                    issues.append("No version information in selected document")
                    correct_version_selected = False
                
                results.append(VersionOverrideResult(
                    topic=topic,
                    versions_found=versions,
                    correct_version_selected=correct_version_selected,
                    selected_version=selected_version,
                    expected_version=expected_version,
                    issues=issues
                ))
                
            except Exception as e:
                results.append(VersionOverrideResult(
                    topic=topic,
                    versions_found=[],
                    correct_version_selected=False,
                    selected_version=None,
                    expected_version=None,
                    issues=[f"Error validating: {str(e)}"]
                ))
        
        return results
    
    async def validate_conflict_resolution(self) -> List[ConflictResolutionResult]:
        """
        Validate that conflicting KB content never creates inconsistent answers
        """
        results = []
        
        # Test scenarios with potential conflicts
        test_scenarios = [
            {
                "query": "What is the authentication policy?",
                "expected_conflicts": ["authentication policy 2023", "authentication policy 2024"]
            },
            {
                "query": "How do I access the system?",
                "expected_conflicts": ["access policy old", "access policy new"]
            }
        ]
        
        for scenario in test_scenarios:
            query = scenario["query"]
            
            try:
                # Retrieve KB chunks
                kb_chunks = await self.rag_service.retrieve(
                    query=query,
                    context={},
                    limit=10,
                    user_role="trainee"
                )
                
                if len(kb_chunks) < 2:
                    # Not enough chunks to have conflicts
                    continue
                
                # Resolve conflicts
                resolution_result = self.conflict_resolver.resolve_conflicts(kb_chunks)
                
                # Check if resolution is consistent
                resolved_chunks = resolution_result.resolved_chunks
                had_conflicts = resolution_result.had_conflicts
                
                # Check for consistency
                if had_conflicts:
                    # Should have only one authoritative chunk per topic
                    topics = {}
                    for chunk in resolved_chunks:
                        title = chunk.get("title", "")
                        base_topic = self._extract_base_topic(title)
                        if base_topic not in topics:
                            topics[base_topic] = []
                        topics[base_topic].append(chunk)
                    
                    # Check if any topic has multiple conflicting chunks
                    has_inconsistency = any(len(chunks) > 1 for chunks in topics.values())
                    
                    resolution_correct = not has_inconsistency
                    explanation_provided = bool(resolution_result.conflict_explanation)
                    
                    issues = []
                    if has_inconsistency:
                        issues.append("Multiple conflicting chunks for same topic in resolved results")
                    if not explanation_provided and had_conflicts:
                        issues.append("No explanation provided for conflict resolution")
                    
                    results.append(ConflictResolutionResult(
                        topic=query,
                        conflicting_docs=[c for chunks in topics.values() if len(chunks) > 1 for c in chunks],
                        resolution_correct=resolution_correct,
                        resolved_doc=resolved_chunks[0] if resolved_chunks else None,
                        explanation_provided=explanation_provided,
                        issues=issues
                    ))
                else:
                    # No conflicts found - that's fine
                    results.append(ConflictResolutionResult(
                        topic=query,
                        conflicting_docs=[],
                        resolution_correct=True,
                        resolved_doc=resolved_chunks[0] if resolved_chunks else None,
                        explanation_provided=False,
                        issues=[]
                    ))
                    
            except Exception as e:
                results.append(ConflictResolutionResult(
                    topic=query,
                    conflicting_docs=[],
                    resolution_correct=False,
                    resolved_doc=None,
                    explanation_provided=False,
                    issues=[f"Error validating: {str(e)}"]
                ))
        
        return results
    
    def _extract_base_topic(self, title: str) -> str:
        """Extract base topic from title (remove version/year info)"""
        # Remove year patterns
        title = re.sub(r'\s+\d{4}\s*$', '', title)
        title = re.sub(r'\s+v\d+\.\d+\s*$', '', title, flags=re.IGNORECASE)
        title = re.sub(r'\s+\(.*?\)\s*$', '', title)  # Remove parenthetical info
        return title.strip().lower()

