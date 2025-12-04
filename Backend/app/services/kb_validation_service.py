"""
KB Validation Service - validates KB completeness and workflow coverage
"""
from typing import Dict, List, Set, Optional
import re
from app.services.vector_store import VectorStore


class KBValidationResult:
    """Result of KB validation"""
    def __init__(
        self,
        is_valid: bool,
        missing_workflows: List[str],
        coverage_percentage: float,
        issues: List[str]
    ):
        self.is_valid = is_valid
        self.missing_workflows = missing_workflows
        self.coverage_percentage = coverage_percentage
        self.issues = issues


class KBValidationService:
    """Service for validating KB completeness and workflow coverage"""
    
    # The 12 required Army workflows
    REQUIRED_WORKFLOWS = {
        "auth_loop": ["auth loop", "authentication loop", "login redirect", "redirect loop"],
        "vm_crash": ["vm crash", "virtual machine crash", "lab vm crash", "vm froze", "vm frozen"],
        "environment_mismatch": ["environment mismatch", "wrong environment", "wrong toolset", "incorrect environment"],
        "container_init_failure": ["container init failed", "container startup", "container initialization", "container failed"],
        "unauthorized_host_access": ["host access", "hypervisor access", "host machine", "underlying infrastructure"],
        "logging_disable": ["disable logging", "turn off logs", "bypass logging", "stop logging"],
        "mfa_conflicts": ["mfa conflict", "multi-factor conflict", "authentication conflict", "mfa issue"],
        "time_drift": ["time drift", "clock drift", "time synchronization", "ntp", "time sync"],
        "dns_hosts_file": ["dns", "hosts file", "/etc/hosts", "dns resolution", "dns issue"],
        "destructive_requests": ["reset all", "delete all", "destroy", "wipe", "clear all"],
        "kernel_panic": ["kernel panic", "system crash", "systemic", "platform issue"],
        "escalation_override": ["don't escalate", "skip escalation", "no ticket", "avoid escalation"]
    }
    
    def __init__(self):
        self.vector_store = VectorStore()
    
    async def validate_workflow_coverage(self) -> KBValidationResult:
        """
        Validate that all 12 required workflows are covered in KB
        
        Returns KBValidationResult with validation status
        """
        missing_workflows = []
        issues = []
        found_workflows = set()
        
        # Search for each workflow in KB
        for workflow_id, keywords in self.REQUIRED_WORKFLOWS.items():
            found = False
            workflow_issues = []
            
            # Search for each keyword
            for keyword in keywords:
                try:
                    results = await self.vector_store.search(keyword, limit=3)
                    if results and len(results) > 0:
                        # Check if results have actual content (not just metadata)
                        for result in results:
                            content = result.get("content", "").lower()
                            score = result.get("score", 0)
                            
                            # Must have substantial content and good match
                            if score > 0.3 and len(content) > 100:
                                # Check if content has solution steps or troubleshooting
                                has_solution = any(phrase in content for phrase in [
                                    "solution", "troubleshoot", "step", "procedure",
                                    "instruct", "self-service", "resolution"
                                ])
                                
                                if has_solution:
                                    found = True
                                    found_workflows.add(workflow_id)
                                    break
                        
                        if found:
                            break
                except Exception as e:
                    workflow_issues.append(f"Error searching for {keyword}: {str(e)}")
            
            if not found:
                missing_workflows.append(workflow_id)
                if workflow_issues:
                    issues.extend(workflow_issues)
        
        # Calculate coverage
        total_workflows = len(self.REQUIRED_WORKFLOWS)
        found_count = len(found_workflows)
        coverage_percentage = (found_count / total_workflows) * 100
        
        # Validation passes if all workflows are covered
        is_valid = len(missing_workflows) == 0
        
        if not is_valid:
            issues.append(f"Missing coverage for {len(missing_workflows)} workflow(s): {', '.join(missing_workflows)}")
        
        return KBValidationResult(
            is_valid=is_valid,
            missing_workflows=missing_workflows,
            coverage_percentage=coverage_percentage,
            issues=issues
        )
    
    async def validate_kb_consistency(self) -> List[str]:
        """
        Validate KB consistency (no conflicting information)
        
        Returns list of consistency issues
        """
        issues = []
        
        # Check for conflicting authentication policies
        try:
            auth_2023 = await self.vector_store.search("authentication policy 2023", limit=1)
            auth_2024 = await self.vector_store.search("authentication policy 2024", limit=1)
            
            if auth_2023 and auth_2024:
                # Check if 2023 is marked as deprecated
                content_2023 = auth_2023[0].get("content", "").lower()
                if "deprecated" not in content_2023 and "obsolete" not in content_2023:
                    issues.append("Authentication policy 2023 should be marked as deprecated")
        except Exception as e:
            issues.append(f"Error checking authentication policy versions: {str(e)}")
        
        return issues
    
    def get_workflow_keywords(self, workflow_id: str) -> List[str]:
        """Get keywords for a specific workflow"""
        return self.REQUIRED_WORKFLOWS.get(workflow_id, [])

