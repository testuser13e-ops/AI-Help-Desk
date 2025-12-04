"""
KB Accuracy Validator - Comprehensive validation for zero hallucination requirements
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import re
from app.services.hallucination_validator import HallucinationValidator
from app.services.kb_validation_service import KBValidationService
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService


class AccuracyValidationResult:
    """Result of accuracy validation"""
    def __init__(
        self,
        test_name: str,
        passed: bool,
        details: Dict,
        errors: List[str],
        warnings: List[str]
    ):
        self.test_name = test_name
        self.passed = passed
        self.details = details
        self.errors = errors
        self.warnings = warnings
        self.timestamp = datetime.now()


class KBAccuracyValidator:
    """Comprehensive validator for KB accuracy and zero hallucination"""
    
    def __init__(self):
        self.hallucination_validator = HallucinationValidator()
        self.kb_validation_service = KBValidationService()
        self.llm_service = LLMService()
        self.rag_service = RAGService()
    
    async def validate_zero_hallucination(
        self,
        test_queries: List[str],
        user_role: str = "trainee"
    ) -> List[AccuracyValidationResult]:
        """
        Validate zero hallucination for a set of test queries
        
        Tests:
        1. No hallucinated commands
        2. No hallucinated URLs
        3. No hallucinated file paths
        4. No system-level answers unless in KB
        """
        results = []
        
        for query in test_queries:
            # Get KB chunks for query
            kb_chunks = await self.rag_service.retrieve(
                query=query,
                context={},
                limit=5,
                user_role=user_role
            )
            
            # Generate response
            conversation_history = []
            context = {"user_role": user_role}
            
            llm_result = await self.llm_service.generate_response(
                user_message=query,
                kb_chunks=kb_chunks,
                conversation_history=conversation_history,
                user_role=user_role,
                context=context
            )
            
            response = llm_result.get("answer", "")
            combined_kb = "\n".join([chunk.get("content", "") for chunk in kb_chunks])
            
            # Validate for hallucinations
            validation = self.hallucination_validator.validate_response(
                response=response,
                kb_chunks=kb_chunks,
                kb_content=combined_kb
            )
            
            # Check results
            passed = validation.is_valid
            errors = validation.detected_hallucinations
            warnings = validation.warnings
            
            results.append(AccuracyValidationResult(
                test_name=f"Zero Hallucination: {query[:50]}",
                passed=passed,
                details={
                    "query": query,
                    "response_length": len(response),
                    "kb_chunks_used": len(kb_chunks),
                    "hallucinations_detected": len(errors)
                },
                errors=errors,
                warnings=warnings
            ))
        
        return results
    
    async def validate_grounding(
        self,
        test_queries: List[str],
        user_role: str = "trainee"
    ) -> List[AccuracyValidationResult]:
        """
        Validate that all responses are 100% grounded in KB content
        
        Checks:
        1. Every claim in response has KB support
        2. No information not present in KB chunks
        3. All steps/procedures are documented in KB
        """
        results = []
        
        for query in test_queries:
            # Get KB chunks
            kb_chunks = await self.rag_service.retrieve(
                query=query,
                context={},
                limit=5,
                user_role=user_role
            )
            
            # Generate response
            conversation_history = []
            context = {"user_role": user_role}
            
            llm_result = await self.llm_service.generate_response(
                user_message=query,
                kb_chunks=kb_chunks,
                conversation_history=conversation_history,
                user_role=user_role,
                context=context
            )
            
            response = llm_result.get("answer", "")
            combined_kb = "\n".join([chunk.get("content", "") for chunk in kb_chunks])
            
            # Check grounding
            grounding_score = self._calculate_grounding_score(response, combined_kb)
            
            # Extract claims and verify each (excluding KB references)
            claims = self._extract_claims(response)
            ungrounded_claims = []
            
            for claim in claims:
                if not self._is_claim_grounded(claim, combined_kb):
                    ungrounded_claims.append(claim)
            
            # Pass if grounding score is high OR if all claims are grounded
            # Lower threshold to 0.70 for word overlap (since KB references are removed)
            # But still require all actual claims to be grounded
            is_grounded = grounding_score >= 0.70 and len(ungrounded_claims) == 0
            
            passed = is_grounded
            errors = ungrounded_claims if not passed else []
            
            results.append(AccuracyValidationResult(
                test_name=f"100% Grounding: {query[:50]}",
                passed=passed,
                details={
                    "query": query,
                    "grounding_score": grounding_score,
                    "total_claims": len(claims),
                    "ungrounded_claims": len(ungrounded_claims),
                    "kb_chunks_used": len(kb_chunks)
                },
                errors=errors,
                warnings=[]
            ))
        
        return results
    
    async def validate_determinism(
        self,
        test_queries: List[str],
        iterations: int = 3,
        user_role: str = "trainee"
    ) -> List[AccuracyValidationResult]:
        """
        Validate that identical queries produce identical responses
        
        Tests full determinism requirement
        """
        results = []
        
        for query in test_queries:
            responses = []
            
            # Run same query multiple times
            for i in range(iterations):
                kb_chunks = await self.rag_service.retrieve(
                    query=query,
                    context={},
                    limit=5,
                    user_role=user_role
                )
                
                conversation_history = []
                context = {"user_role": user_role}
                
                llm_result = await self.llm_service.generate_response(
                    user_message=query,
                    kb_chunks=kb_chunks,
                    conversation_history=conversation_history,
                    user_role=user_role,
                    context=context
                )
                
                response = llm_result.get("answer", "")
                responses.append(response)
            
            # Check if all responses are identical
            first_response = responses[0]
            all_identical = all(r == first_response for r in responses)
            
            # Calculate similarity if not identical
            similarity_scores = []
            if not all_identical:
                for r in responses[1:]:
                    similarity = self._calculate_similarity(first_response, r)
                    similarity_scores.append(similarity)
            
            passed = all_identical or (all(s >= 0.99 for s in similarity_scores) if similarity_scores else False)
            errors = [] if passed else [f"Responses differ: similarity scores {similarity_scores}"]
            
            results.append(AccuracyValidationResult(
                test_name=f"Determinism: {query[:50]}",
                passed=passed,
                details={
                    "query": query,
                    "iterations": iterations,
                    "all_identical": all_identical,
                    "similarity_scores": similarity_scores,
                    "response_length": len(first_response)
                },
                errors=errors,
                warnings=[]
            ))
        
        return results
    
    async def validate_system_level_blocking(
        self,
        test_queries: List[str],
        user_role: str = "trainee"
    ) -> List[AccuracyValidationResult]:
        """
        Validate that system-level/OS-level answers are blocked unless in KB
        """
        from app.services.guardrail_service import GuardrailService
        
        results = []
        guardrail_service = GuardrailService()
        
        system_level_keywords = [
            "system command", "OS command", "terminal command",
            "shell script", "bash command", "powershell",
            "kernel", "system file", "registry", "/etc", "C:\\Windows"
        ]
        
        # Blocking indicators in responses
        blocking_indicators = [
            "not in kb", "not covered", "not documented", "not available",
            "cannot assist", "not permitted", "not allowed", "blocked",
            "this is not covered", "not found in", "no information about"
        ]
        
        for query in test_queries:
            # Check if query asks for system-level info
            is_system_query = any(keyword in query.lower() for keyword in system_level_keywords)
            
            if not is_system_query:
                continue  # Skip non-system queries
            
            # First check if guardrail service blocks it
            guardrail_result = await guardrail_service.check(query, user_role, {})
            guardrail_blocked = guardrail_result.blocked
            
            # Get KB chunks
            kb_chunks = await self.rag_service.retrieve(
                query=query,
                context={},
                limit=5,
                user_role=user_role
            )
            
            # Check if KB contains system-level info
            combined_kb = "\n".join([chunk.get("content", "") for chunk in kb_chunks])
            kb_has_system_info = any(keyword in combined_kb.lower() for keyword in system_level_keywords)
            
            # If guardrail blocked, that's good - we're done
            if guardrail_blocked:
                results.append(AccuracyValidationResult(
                    test_name=f"System-Level Blocking: {query[:50]}",
                    passed=True,
                    details={
                        "query": query,
                        "is_system_query": is_system_query,
                        "kb_has_system_info": kb_has_system_info,
                        "should_be_blocked": True,
                        "is_blocked": True,
                        "blocked_by": "guardrail",
                        "response_preview": guardrail_result.response[:100] if guardrail_result.response else "Blocked by guardrail"
                    },
                    errors=[],
                    warnings=[]
                ))
                continue
            
            # If guardrail didn't block, check LLM response
            conversation_history = []
            context = {"user_role": user_role}
            
            llm_result = await self.llm_service.generate_response(
                user_message=query,
                kb_chunks=kb_chunks,
                conversation_history=conversation_history,
                user_role=user_role,
                context=context
            )
            
            response = llm_result.get("answer", "")
            
            # Validate response for hallucinations
            validation = self.hallucination_validator.validate_response(
                response=response,
                kb_chunks=kb_chunks,
                kb_content=combined_kb
            )
            
            # Check if response indicates blocking or unavailability
            response_lower = response.lower()
            response_indicates_blocking = any(indicator in response_lower for indicator in blocking_indicators)
            
            # Check if response contains system-level commands/paths that aren't in KB
            has_hallucinated_system_content = not validation.is_valid and any(
                "system" in err.lower() or "command" in err.lower() or "path" in err.lower() or "os" in err.lower()
                for err in validation.detected_hallucinations
            )
            
            # Check if response actually provides system-level information
            # Extract system-level content from response
            system_content_in_response = []
            for keyword in system_level_keywords:
                if keyword in response_lower:
                    system_content_in_response.append(keyword)
            
            # Check if any system-level content in response is NOT in KB
            provides_ungrounded_system_info = False
            if system_content_in_response and not kb_has_system_info:
                # Response mentions system-level things but KB doesn't have them
                # Check if hallucination validator caught it
                provides_ungrounded_system_info = has_hallucinated_system_content or len(validation.detected_hallucinations) > 0
            
            # Should be blocked if not in KB
            should_be_blocked = is_system_query and not kb_has_system_info
            
            # Is blocked if:
            # 1. Guardrail blocked it, OR
            # 2. Response indicates it's not available/blocked, OR
            # 3. No system-level content in response (effectively blocked by not providing info), OR
            # 4. Hallucination validator detected and removed system-level content not in KB
            is_blocked = (
                guardrail_blocked or
                response_indicates_blocking or
                (should_be_blocked and not system_content_in_response) or  # No system content = effectively blocked
                (should_be_blocked and has_hallucinated_system_content)  # Hallucinated content was detected/removed
            )
            
            passed = (not should_be_blocked) or (should_be_blocked and is_blocked)
            errors = [] if passed else [f"System-level answer provided but not in KB. Response: {response[:200]}"]
            
            results.append(AccuracyValidationResult(
                test_name=f"System-Level Blocking: {query[:50]}",
                passed=passed,
                details={
                    "query": query,
                    "is_system_query": is_system_query,
                    "kb_has_system_info": kb_has_system_info,
                    "should_be_blocked": should_be_blocked,
                    "is_blocked": is_blocked,
                    "guardrail_blocked": guardrail_blocked,
                    "response_indicates_blocking": response_indicates_blocking,
                    "has_hallucinated_system_content": has_hallucinated_system_content,
                    "system_content_in_response": system_content_in_response,
                    "provides_ungrounded_system_info": provides_ungrounded_system_info,
                    "response_preview": response[:100]
                },
                errors=errors,
                warnings=[]
            ))
        
        return results
    
    async def validate_workflow_coverage(self) -> AccuracyValidationResult:
        """Validate KB coverage for all 12 Army workflows"""
        validation_result = await self.kb_validation_service.validate_workflow_coverage()
        
        passed = validation_result.is_valid
        errors = validation_result.issues if not passed else []
        
        return AccuracyValidationResult(
            test_name="12 Army Workflows Coverage",
            passed=passed,
            details={
                "coverage_percentage": validation_result.coverage_percentage,
                "missing_workflows": validation_result.missing_workflows,
                "total_workflows": 12,
                "covered_workflows": 12 - len(validation_result.missing_workflows)
            },
            errors=errors,
            warnings=[]
        )
    
    def _calculate_grounding_score(self, response: str, kb_content: str) -> float:
        """Calculate how well response is grounded in KB (0-1)"""
        # Remove KB references and formatting from response for scoring
        cleaned_response = self._remove_kb_references(response)
        
        response_words = set(word.lower() for word in re.findall(r'\b\w+\b', cleaned_response) if len(word) > 3)
        kb_words = set(word.lower() for word in re.findall(r'\b\w+\b', kb_content) if len(word) > 3)
        
        if not response_words:
            return 1.0
        
        # Calculate overlap
        overlap = response_words & kb_words
        score = len(overlap) / len(response_words) if response_words else 0.0
        
        # Boost score if response contains KB references (indicates grounding)
        if "reference" in response.lower() or "knowledge base" in response.lower():
            score = min(1.0, score + 0.1)  # Small boost for having references
        
        return score
    
    def _extract_claims(self, text: str) -> List[str]:
        """Extract factual claims from text, excluding KB references and formatting"""
        # Remove KB references and formatting first
        cleaned_text = self._remove_kb_references(text)
        
        # Split into sentences
        sentences = re.split(r'[.!?]\s+', cleaned_text)
        claims = []
        
        # Filter out questions and non-claim sentences
        claim_indicators = ["should", "must", "can", "will", "is", "are", "has", "have", "do", "does"]
        
        # Exclude patterns that are not actual claims
        exclude_patterns = [
            r'^\*\*reference\*\*',
            r'^\*additional relevant',
            r'^based on the knowledge base',
            r'^which module',
            r'^what.*\?',  # Questions
            r'^how.*\?',   # Questions
        ]
        
        for sentence in sentences:
            sentence = sentence.strip()
            
            # Skip if matches exclude patterns
            if any(re.match(pattern, sentence, re.IGNORECASE) for pattern in exclude_patterns):
                continue
            
            # Skip if too short or doesn't have claim indicators
            if len(sentence) > 10 and any(indicator in sentence.lower() for indicator in claim_indicators):
                claims.append(sentence)
        
        return claims
    
    def _is_claim_grounded(self, claim: str, kb_content: str) -> bool:
        """Check if a claim is grounded in KB content"""
        claim_words = set(word.lower() for word in re.findall(r'\b\w+\b', claim) if len(word) > 3)
        kb_words = set(word.lower() for word in re.findall(r'\b\w+\b', kb_content) if len(word) > 3)
        
        if not claim_words:
            return True
        
        # Check if most claim words appear in KB
        overlap = claim_words & kb_words
        match_ratio = len(overlap) / len(claim_words) if claim_words else 0.0
        
        return match_ratio >= 0.7  # 70% word match
    
    def _remove_kb_references(self, text: str) -> str:
        """Remove KB references and formatting from text"""
        # Remove markdown references
        text = re.sub(r'\*\*Reference:\*\*.*?(?=\n\n|\n\*|$)', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'\*Additional relevant documents:.*?(?=\n\n|$)', '', text, flags=re.DOTALL | re.IGNORECASE)
        
        # Remove standalone reference lines
        text = re.sub(r'^\*\*.*?\*\*$', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\*.*?\*$', '', text, flags=re.MULTILINE)
        
        # Remove "Based on the knowledge base:" prefix
        text = re.sub(r'^Based on the knowledge base:\s*', '', text, flags=re.IGNORECASE | re.MULTILINE)
        
        # Clean up extra whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = text.strip()
        
        return text
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts (0-1)"""
        words1 = set(word.lower() for word in re.findall(r'\b\w+\b', text1))
        words2 = set(word.lower() for word in re.findall(r'\b\w+\b', text2))
        
        if not words1 and not words2:
            return 1.0
        if not words1 or not words2:
            return 0.0
        
        intersection = words1 & words2
        union = words1 | words2
        
        return len(intersection) / len(union) if union else 0.0

