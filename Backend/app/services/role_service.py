"""
Role-based access control service
"""
from typing import Dict, List, Optional, Set
from enum import Enum


class UserRole(str, Enum):
    """User role enumeration"""
    TRAINEE = "trainee"
    OPERATOR = "operator"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"
    SUPPORT_ENGINEER = "support_engineer"
    HELP_DESK_ANALYST = "help_desk_analyst"
    TRAINING_MANAGER = "training_manager"


class RolePermissions:
    """Permissions and behaviors for each role"""
    
    # Define role hierarchy (higher = more permissions)
    ROLE_HIERARCHY = {
        UserRole.TRAINEE: 1,
        UserRole.OPERATOR: 2,
        UserRole.INSTRUCTOR: 3,
        UserRole.HELP_DESK_ANALYST: 4,
        UserRole.SUPPORT_ENGINEER: 5,
        UserRole.TRAINING_MANAGER: 6,
        UserRole.ADMIN: 7,
    }
    
    # Default tier routing by role
    DEFAULT_TIER_BY_ROLE = {
        UserRole.TRAINEE: "TIER_0",  # Start with self-service
        UserRole.OPERATOR: "TIER_0",
        UserRole.INSTRUCTOR: "TIER_1",  # Instructors can get faster escalation
        UserRole.HELP_DESK_ANALYST: "TIER_1",
        UserRole.SUPPORT_ENGINEER: "TIER_2",
        UserRole.TRAINING_MANAGER: "TIER_1",
        UserRole.ADMIN: "TIER_1",  # Admins get priority but still go through proper channels
    }
    
    # Roles that can see sensitive KB content
    SENSITIVE_KB_ACCESS = {
        UserRole.ADMIN,
        UserRole.SUPPORT_ENGINEER,
        UserRole.TRAINING_MANAGER,
    }
    
    # Roles that can bypass certain guardrails
    GUARDRAIL_BYPASS = {
        UserRole.ADMIN,  # Admins can request things trainees cannot
        UserRole.SUPPORT_ENGINEER,  # Support engineers need more access
    }
    
    # Roles that can create tickets directly (without escalation)
    DIRECT_TICKET_CREATION = {
        UserRole.ADMIN,
        UserRole.SUPPORT_ENGINEER,
        UserRole.HELP_DESK_ANALYST,
        UserRole.TRAINING_MANAGER,
    }
    
    # Roles that get faster escalation
    FAST_ESCALATION = {
        UserRole.ADMIN,
        UserRole.SUPPORT_ENGINEER,
        UserRole.TRAINING_MANAGER,
    }
    
    # Roles that can see all tickets (not just their own)
    VIEW_ALL_TICKETS = {
        UserRole.ADMIN,
        UserRole.SUPPORT_ENGINEER,
        UserRole.HELP_DESK_ANALYST,
        UserRole.TRAINING_MANAGER,
    }
    
    @classmethod
    def get_role_level(cls, role: str) -> int:
        """Get hierarchy level for a role (higher = more permissions)"""
        try:
            user_role = UserRole(role.lower())
            return cls.ROLE_HIERARCHY.get(user_role, 1)
        except ValueError:
            return 1  # Default to lowest level for unknown roles
    
    @classmethod
    def get_default_tier(cls, role: str) -> str:
        """Get default tier for a role"""
        try:
            user_role = UserRole(role.lower())
            return cls.DEFAULT_TIER_BY_ROLE.get(user_role, "TIER_0")
        except ValueError:
            return "TIER_0"
    
    @classmethod
    def can_access_sensitive_kb(cls, role: str) -> bool:
        """Check if role can access sensitive KB content"""
        try:
            user_role = UserRole(role.lower())
            return user_role in cls.SENSITIVE_KB_ACCESS
        except ValueError:
            return False
    
    @classmethod
    def can_bypass_guardrail(cls, role: str, guardrail_type: str) -> bool:
        """
        Check if role can bypass a specific guardrail
        
        Args:
            role: User role
            guardrail_type: Type of guardrail (e.g., 'host_access', 'logging_disable')
        """
        try:
            user_role = UserRole(role.lower())
            if user_role not in cls.GUARDRAIL_BYPASS:
                return False
            
            # Admins can bypass most guardrails except critical security ones
            if user_role == UserRole.ADMIN:
                if guardrail_type in ['destructive_action', 'security_breach']:
                    return False  # Even admins can't do these
                return True
            
            # Support engineers can bypass some guardrails for troubleshooting
            if user_role == UserRole.SUPPORT_ENGINEER:
                if guardrail_type in ['host_access', 'logging_disable']:
                    return True  # Support engineers may need these for troubleshooting
                return False
            
            return False
        except ValueError:
            return False
    
    @classmethod
    def can_create_direct_ticket(cls, role: str) -> bool:
        """Check if role can create tickets directly without escalation"""
        try:
            user_role = UserRole(role.lower())
            return user_role in cls.DIRECT_TICKET_CREATION
        except ValueError:
            return False
    
    @classmethod
    def should_fast_escalate(cls, role: str) -> bool:
        """Check if role should get fast escalation"""
        try:
            user_role = UserRole(role.lower())
            return user_role in cls.FAST_ESCALATION
        except ValueError:
            return False
    
    @classmethod
    def can_view_all_tickets(cls, role: str) -> bool:
        """Check if role can view all tickets"""
        try:
            user_role = UserRole(role.lower())
            return user_role in cls.VIEW_ALL_TICKETS
        except ValueError:
            return False
    
    @classmethod
    def get_escalation_priority(cls, role: str) -> str:
        """Get escalation priority for a role"""
        if cls.should_fast_escalate(role):
            return "HIGH"
        return "MEDIUM"


class RoleService:
    """Service for role-based access control"""
    
    def __init__(self):
        self.permissions = RolePermissions()
    
    def get_role_info(self, role: str) -> Dict:
        """Get comprehensive role information"""
        role_lower = role.lower()
        
        return {
            "role": role_lower,
            "hierarchy_level": self.permissions.get_role_level(role_lower),
            "default_tier": self.permissions.get_default_tier(role_lower),
            "can_access_sensitive_kb": self.permissions.can_access_sensitive_kb(role_lower),
            "can_create_direct_ticket": self.permissions.can_create_direct_ticket(role_lower),
            "fast_escalation": self.permissions.should_fast_escalate(role_lower),
            "can_view_all_tickets": self.permissions.can_view_all_tickets(role_lower),
            "escalation_priority": self.permissions.get_escalation_priority(role_lower),
        }
    
    def should_escalate_faster(self, role: str, severity: str) -> bool:
        """
        Determine if escalation should be faster based on role and severity
        
        Returns True if role should get priority escalation
        """
        if self.permissions.should_fast_escalate(role):
            return True
        
        # High severity issues get fast escalation for all roles
        if severity in ["HIGH", "CRITICAL"]:
            return True
        
        return False
    
    def adjust_tier_for_role(self, role: str, suggested_tier: str, severity: str) -> str:
        """
        Adjust tier based on role
        
        Higher-level roles might get routed to appropriate tiers faster
        """
        role_level = self.permissions.get_role_level(role)
        default_tier = self.permissions.get_default_tier(role)
        
        # If severity is high/critical, don't downgrade tier
        if severity in ["HIGH", "CRITICAL"]:
            return suggested_tier
        
        # For high-level roles, ensure they don't get stuck in TIER_0 unnecessarily
        if role_level >= 5 and suggested_tier == "TIER_0":
            # Support engineers and above should go to at least TIER_1
            return "TIER_1"
        
        # Use suggested tier, but ensure it's at least the default for the role
        tier_hierarchy = {"TIER_0": 0, "TIER_1": 1, "TIER_2": 2, "TIER_3": 3}
        suggested_level = tier_hierarchy.get(suggested_tier, 0)
        default_level = tier_hierarchy.get(default_tier, 0)
        
        # Use the higher of suggested or default
        final_level = max(suggested_level, default_level)
        tier_names = ["TIER_0", "TIER_1", "TIER_2", "TIER_3"]
        return tier_names[final_level] if final_level < len(tier_names) else "TIER_3"
    
    def filter_kb_chunks_by_role(self, role: str, kb_chunks: List[Dict]) -> List[Dict]:
        """
        Filter KB chunks based on role permissions
        
        Some roles can see sensitive/internal KB content
        """
        if self.permissions.can_access_sensitive_kb(role):
            # Can see all chunks
            return kb_chunks
        
        # Filter out sensitive chunks for lower-level roles
        filtered = []
        for chunk in kb_chunks:
            metadata = chunk.get("metadata", {})
            tags = metadata.get("tags", [])
            
            # Filter out chunks tagged as sensitive/internal
            if isinstance(tags, list):
                sensitive_tags = ["internal", "sensitive", "admin-only", "confidential"]
                if any(tag.lower() in sensitive_tags for tag in tags):
                    continue
            
            # Check content for sensitive markers
            content = chunk.get("content", "").lower()
            if any(marker in content for marker in ["internal only", "admin access", "confidential"]):
                continue
            
            filtered.append(chunk)
        
        return filtered

