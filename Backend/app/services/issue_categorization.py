"""
Issue categorization service - categorizes issues for analytics
"""
from typing import Dict, List, Optional
import re


class IssueCategory(str):
    """Issue categories"""
    AUTHENTICATION = "authentication"
    ACCESS = "access"
    LAB_CRASH = "lab_crash"
    ENVIRONMENT = "environment"
    NETWORK = "network"
    CONTAINER = "container"
    PLATFORM = "platform"
    CONFIGURATION = "configuration"
    PERFORMANCE = "performance"
    DATA_LOSS = "data_loss"
    SECURITY = "security"
    OTHER = "other"


class IssueCategorizationService:
    """Service for categorizing issues"""
    
    # Category keywords and patterns
    CATEGORY_PATTERNS = {
        IssueCategory.AUTHENTICATION: [
            r'\b(login|password|mfa|authentication|auth|credential|token|session)\b',
            r'\b(can\'t log in|cannot log in|login failed|auth error)\b',
        ],
        IssueCategory.ACCESS: [
            r'\b(access|permission|denied|unauthorized|forbidden|can\'t access)\b',
            r'\b(blocked|restricted|no access)\b',
        ],
        IssueCategory.LAB_CRASH: [
            r'\b(crash|freeze|frozen|stopped|shutdown|down|not responding)\b',
            r'\b(lost work|lost progress|data loss)\b',
            r'\b(vm|virtual machine|lab)\s+(crash|freeze|down)',
        ],
        IssueCategory.ENVIRONMENT: [
            r'\b(environment|env|wrong environment|incorrect environment)\b',
            r'\b(mapping|assignment|wrong toolset|wrong vm)\b',
        ],
        IssueCategory.NETWORK: [
            r'\b(network|dns|connection|connectivity|timeout|unreachable)\b',
            r'\b(can\'t connect|cannot connect|connection failed)\b',
        ],
        IssueCategory.CONTAINER: [
            r'\b(container|docker|init failed|startup|image)\b',
            r'\b(container\s+(crash|fail|error))\b',
        ],
        IssueCategory.PLATFORM: [
            r'\b(platform|system|infrastructure|outage|systemic)\b',
            r'\b(kernel panic|system crash|platform issue)\b',
        ],
        IssueCategory.CONFIGURATION: [
            r'\b(config|configuration|setting|setup|install)\b',
            r'\b(wrong config|misconfigured|configuration error)\b',
        ],
        IssueCategory.PERFORMANCE: [
            r'\b(slow|performance|lag|latency|timeout|hanging)\b',
            r'\b(takes too long|very slow|performance issue)\b',
        ],
        IssueCategory.DATA_LOSS: [
            r'\b(data loss|lost data|deleted|corrupted|missing)\b',
            r'\b(can\'t find|cannot find|disappeared)\b',
        ],
        IssueCategory.SECURITY: [
            r'\b(security|breach|unauthorized|suspicious|attack)\b',
            r'\b(vulnerability|exploit|malware)\b',
        ],
    }
    
    def __init__(self):
        pass
    
    def categorize(self, message: str, tier: Optional[str] = None, severity: Optional[str] = None) -> Dict:
        """
        Categorize an issue
        
        Returns dict with:
        - category: Primary category
        - subcategory: Optional subcategory
        - confidence: Confidence score (0.0 to 1.0)
        - all_matches: List of all matching categories
        """
        message_lower = message.lower()
        
        category_scores = {}
        
        # Score each category
        for category, patterns in self.CATEGORY_PATTERNS.items():
            score = 0.0
            matches = 0
            
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    matches += 1
                    # Weight by pattern specificity (longer patterns = more specific)
                    pattern_weight = len(pattern) / 50.0
                    score += 0.3 + (pattern_weight * 0.2)
            
            if matches > 0:
                # Boost score for multiple matches
                score = min(1.0, score * (1 + matches * 0.1))
                category_scores[category] = score
        
        # Use tier/severity as hints if no strong category match
        if not category_scores and tier:
            if tier == "TIER_3":
                category_scores[IssueCategory.PLATFORM] = 0.5
            elif tier == "TIER_2":
                category_scores[IssueCategory.LAB_CRASH] = 0.4
        
        if not category_scores:
            # Default to "other"
            return {
                "category": IssueCategory.OTHER,
                "subcategory": None,
                "confidence": 0.3,
                "all_matches": []
            }
        
        # Get primary category (highest score)
        primary_category = max(category_scores.items(), key=lambda x: x[1])
        
        # Get all matches sorted by score
        all_matches = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
        
        # Determine subcategory if applicable
        subcategory = None
        if len(all_matches) > 1 and all_matches[1][1] > 0.3:
            # Strong secondary match might be a subcategory
            subcategory = all_matches[1][0]
        
        return {
            "category": primary_category[0],
            "subcategory": subcategory,
            "confidence": min(1.0, primary_category[1]),
            "all_matches": [cat for cat, score in all_matches if score > 0.2]
        }
    
    def get_category_display_name(self, category: str) -> str:
        """Get human-readable category name"""
        display_names = {
            IssueCategory.AUTHENTICATION: "Authentication",
            IssueCategory.ACCESS: "Access & Permissions",
            IssueCategory.LAB_CRASH: "Lab VM Crash",
            IssueCategory.ENVIRONMENT: "Environment Issues",
            IssueCategory.NETWORK: "Network & Connectivity",
            IssueCategory.CONTAINER: "Container Issues",
            IssueCategory.PLATFORM: "Platform Issues",
            IssueCategory.CONFIGURATION: "Configuration",
            IssueCategory.PERFORMANCE: "Performance",
            IssueCategory.DATA_LOSS: "Data Loss",
            IssueCategory.SECURITY: "Security",
            IssueCategory.OTHER: "Other",
        }
        return display_names.get(category, category.title())

