"""
Local LLM Provider (Ollama, etc.)
"""
from typing import List, Dict
from app.core.config import settings
from app.services.llm_providers.base import BaseLLMProvider

try:
    import httpx
except ImportError as e:
    raise ImportError(
        "httpx is required for LocalLLMProvider. "
        "Install with: pip install httpx"
    ) from e


class LocalLLMProvider(BaseLLMProvider):
    """Local LLM implementation (Ollama, Llama, etc.)"""
    
    def __init__(self):
        # Can use Ollama, llama.cpp, or other local models
        self.model = settings.LLM_MODEL  # e.g., "llama2", "mistral", etc.
        self.base_url = getattr(settings, 'LOCAL_LLM_URL', 'http://localhost:11434')
    
    async def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 1000
    ) -> str:
        """Generate response using local LLM (e.g., Ollama)"""
        try:
            # Combine system prompt and messages
            prompt = system_prompt + "\n\n"
            for msg in messages:
                prompt += f"{msg['role']}: {msg['content']}\n"
            prompt += "assistant: "
            
            # Call local LLM API (Ollama example)
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": temperature,
                            "num_predict": max_tokens
                        }
                    },
                    timeout=60.0
                )
                response.raise_for_status()
                result = response.json()
                return result.get("response", "")
        except Exception as e:
            raise Exception(f"Error calling local LLM: {str(e)}")

