"""
LLM service - handles language model interactions
"""
from typing import List, Dict, Optional
from app.core.config import settings
from app.services.llm_providers.factory import get_llm_provider


class LLMService:
    """Service for LLM interactions with strict grounding"""
    
    def __init__(self):
        # Use provider factory to get appropriate LLM provider
        # This allows easy swapping between OpenAI, local models, or templates
        self.provider = get_llm_provider()
    
    async def generate_response(
        self,
        user_message: str,
        kb_chunks: List[Dict],
        conversation_history: List[Dict],
        user_role: str,
        context: Dict
    ) -> Dict:
        """
        Generate response using LLM, strictly grounded in KB chunks
        
        Must never hallucinate or invent information not in KB
        Uses provider abstraction to support OpenAI, local models, or templates
        """
        # Build prompt with strict grounding instructions
        system_prompt = f"""You are an AI Help Desk assistant for CyberLab. You must follow these strict rules:

1. ONLY use information from the provided Knowledge Base (KB) chunks
2. NEVER invent, guess, or fabricate information
3. If information is not in the KB, explicitly state: "This is not covered in the knowledge base."
4. Always cite KB references when providing answers
5. Never provide commands, URLs, or procedures not explicitly documented in the KB
6. If asked about something not in the KB, say so and suggest escalation

User Role: {user_role}
Context: {context}

Knowledge Base Chunks:
"""
        
        # Add KB chunks to prompt (include score for prioritization)
        kb_context = ""
        kb_references = []
        conflict_explanation = None
        
        for i, chunk in enumerate(kb_chunks):
            score = chunk.get("score", 0)
            kb_context += f"\n--- KB Document {i+1} (ID: {chunk['id']}, Score: {score:.3f}) ---\n"
            kb_context += f"Title: {chunk['title']}\n"
            
            # Add version info if available
            metadata = chunk.get("metadata", {})
            if metadata.get("version"):
                kb_context += f"Version: {metadata['version']}\n"
            if metadata.get("last_updated"):
                kb_context += f"Last Updated: {metadata['last_updated']}\n"
            
            kb_context += f"Content: {chunk['content']}\n"
            kb_references.append({
                "id": chunk["id"],
                "title": chunk["title"]
            })
            
            # Capture conflict explanation from first chunk
            if i == 0 and chunk.get("conflict_explanation"):
                conflict_explanation = chunk["conflict_explanation"]
        
        system_prompt += kb_context
        
        # Add conflict resolution note to system prompt if conflicts were resolved
        if conflict_explanation:
            system_prompt += f"\n\nNote: {conflict_explanation} When multiple KB documents cover the same topic, only the most current and authoritative version is shown above."
        
        # Build conversation context
        messages = []
        
        # Add conversation history (last few messages)
        for msg in conversation_history[-5:]:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            # Use provider abstraction - can be OpenAI, local, or template
            answer = await self.provider.generate_response(
                system_prompt=system_prompt,
                messages=messages,
                temperature=0.1,  # Low temperature for consistency
                max_tokens=1000
            )
            
            # Calculate confidence based on KB match scores
            # Use top chunk score (best match) for more accurate confidence
            if kb_chunks:
                top_score = max(chunk.get("score", 0) for chunk in kb_chunks)
                avg_score = sum(chunk.get("score", 0) for chunk in kb_chunks) / len(kb_chunks)
                # Weighted average: 70% top score (best match), 30% average (consistency)
                # This gives better confidence when we have a very good top match
                weighted_score = (top_score * 0.7 + avg_score * 0.3)
                confidence = min(weighted_score * 1.15, 0.95)  # Cap at 0.95
                print(f"[DEBUG LLM] Top score: {top_score:.3f}, Avg score: {avg_score:.3f}, Confidence: {confidence:.3f}")
            else:
                confidence = 0.3  # Low confidence if no KB matches
            
            # Include conflict explanation in answer if present
            # Only prepend if it's a meaningful conflict (not just version info)
            final_answer = answer
            if conflict_explanation:
                # Only prepend if it's a real conflict explanation, not just version info
                if "conflict" in conflict_explanation.lower() or "different" in conflict_explanation.lower():
                    final_answer = f"{conflict_explanation}\n\n{answer}"
                # Otherwise, just pass it through in conflict_explanation field (don't prepend)
            
            return {
                "answer": final_answer,
                "confidence": confidence,
                "kb_references": kb_references,
                "conflict_explanation": conflict_explanation
            }
            
        except Exception as e:
            # Fallback on error
            return {
                "answer": f"I encountered an error processing your request. Please try again or contact support. Error: {str(e)}",
                "confidence": 0.0,
                "kb_references": []
            }

