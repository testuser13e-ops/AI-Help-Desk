"""
LLM Provider Factory
"""
from app.core.config import settings
from app.services.llm_providers.local_provider import LocalLLMProvider
from app.services.llm_providers.template_provider import TemplateProvider
from app.services.llm_providers.base import BaseLLMProvider


def get_llm_provider() -> BaseLLMProvider:
    """
    Factory function to get the appropriate LLM provider
    
    Determines provider based on configuration:
    - If LOCAL_LLM_ENABLED is True or LLM_PROVIDER is 'local': Use Local LLM
    - Otherwise: Use Template-based (no LLM)
    """
    llm_type = getattr(settings, 'LLM_PROVIDER', 'template').lower()
    
    if llm_type == 'local' or getattr(settings, 'LOCAL_LLM_ENABLED', False):
        return LocalLLMProvider()
    else:
        # Default to template-based (no LLM)
        return TemplateProvider()

