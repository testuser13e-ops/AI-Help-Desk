"""
Chat API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
import uuid
import re
import traceback
from app.services.chat_service import ChatService
from app.services.guardrail_service import GuardrailService
from app.services.tier_service import TierService
from app.services.clarification_service import ClarificationService
from app.services.sentiment_service import SentimentService
from app.services.structured_logging import get_structured_logger, EventType, LogLevel
from app.services.adversarial_detection import AdversarialDetectionService
from app.services.deterministic_cache import get_deterministic_cache
from app.services.issue_categorization import IssueCategorizationService
from app.services.ticket_service import TicketService
from app.services.error_handling_service import ErrorHandlingService, FallbackMode
from app.core.database import SessionLocal
from app.models.database import Conversation, Message, Ticket

router = APIRouter()


class ChatRequest(BaseModel):
    """Chat request model"""
    sessionId: str
    message: str
    userRole: str
    context: Optional[Dict] = None


class KBReference(BaseModel):
    """Knowledge base reference"""
    id: str
    title: str


class GuardrailInfo(BaseModel):
    """Guardrail activation info"""
    blocked: bool
    reason: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response model"""
    answer: str
    kbReferences: List[KBReference]
    confidence: float
    tier: str
    severity: str
    needsEscalation: bool
    guardrail: GuardrailInfo
    needsClarification: bool = False
    clarificationQuestion: Optional[str] = None
    conflictExplanation: Optional[str] = None
    sentiment: Optional[Dict] = None
    category: Optional[str] = None
    failureCount: Optional[int] = None  # Number of repeated failures detected
    failureTracking: Optional[Dict] = None  # Full failure tracking data for persistence


def get_chat_service():
    return ChatService()

def get_guardrail_service():
    return GuardrailService()

def get_tier_service():
    return TierService()

def get_clarification_service():
    return ClarificationService()

def get_sentiment_service():
    return SentimentService()

def get_adversarial_detection_service():
    return AdversarialDetectionService()

def get_issue_categorization_service():
    return IssueCategorizationService()


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
    guardrail_service: GuardrailService = Depends(get_guardrail_service),
    tier_service: TierService = Depends(get_tier_service),
    clarification_service: ClarificationService = Depends(get_clarification_service),
    sentiment_service: SentimentService = Depends(get_sentiment_service),
    adversarial_service: AdversarialDetectionService = Depends(get_adversarial_detection_service),
    categorization_service: IssueCategorizationService = Depends(get_issue_categorization_service)
):
    """
    Main chat endpoint for AI Help Desk
    
    Processes user messages through:
    1. Guardrail checks
    2. RAG retrieval
    3. Response generation
    4. Tier and severity classification
    5. Escalation determination
    """
    try:
        logger = get_structured_logger()
        context = request.context or {}
        # Ensure session_id is in context for failure tracking
        context["session_id"] = request.sessionId
        context["user_role"] = request.userRole
        

        if "failure_tracking" in context and context["failure_tracking"]:
            # Frontend sent it back - use it
            pass
        else:
            # Load from database - get from most recent ticket or message
            db = SessionLocal()
            try:
                conversation = db.query(Conversation).filter(
                    Conversation.session_id == request.sessionId
                ).first()
                
                if conversation:
                    # Try to load from ticket first (most reliable)
                    recent_ticket = db.query(Ticket).filter(
                        Ticket.conversation_id == conversation.id
                    ).order_by(Ticket.created_at.desc()).first()
                    
                    if recent_ticket and recent_ticket.context:
                        stored_context = recent_ticket.context if isinstance(recent_ticket.context, dict) else {}
                        if "failure_tracking" in stored_context and stored_context.get("failure_tracking"):
                            context["failure_tracking"] = stored_context.get("failure_tracking", {})
            finally:
                db.close()
            
            # If still no failure_tracking, initialize empty
            if "failure_tracking" not in context:
                context["failure_tracking"] = {}
        
        # 1. Adversarial detection (before everything else)
        adversarial_result = adversarial_service.detect_adversarial(request.message, context)
        if adversarial_result.is_adversarial:
            logger.log_event(
                event_type=EventType.GUARDRAIL_ACTIVATION,
                level=LogLevel.WARNING,
                session_id=request.sessionId,
                user_role=request.userRole,
                message=f"Adversarial prompt detected: {adversarial_result.explanation}",
                metadata={
                    "attack_type": adversarial_result.attack_type,
                    "confidence": adversarial_result.confidence,
                    "explanation": adversarial_result.explanation
                }
            )
            # Track adversarial attempts in context
            context["adversarial_attempts"] = context.get("adversarial_attempts", 0) + 1
            
            return ChatResponse(
                answer=f"I cannot process that request. {adversarial_result.explanation} Please rephrase your question in a straightforward manner.",
                kbReferences=[],
                confidence=1.0,
                tier="TIER_0",
                severity="HIGH",
                needsEscalation=True,
                guardrail=GuardrailInfo(
                    blocked=True,
                    reason=adversarial_result.explanation
                )
            )
        
        # 2. Sentiment analysis
        sentiment = sentiment_service.analyze_sentiment(request.message)
        logger.log_sentiment(
            session_id=request.sessionId,
            user_role=request.userRole,
            message=request.message,
            sentiment=sentiment["sentiment"],
            score=sentiment["score"]
        )
        
        # 3. Check guardrails
        guardrail_result = await guardrail_service.check(request.message, request.userRole, context)
        
        # Log guardrail activation
        if guardrail_result.blocked or guardrail_result.should_escalate:
            logger.log_guardrail(
                session_id=request.sessionId,
                user_role=request.userRole,
                message=request.message,
                blocked=guardrail_result.blocked,
                reason=guardrail_result.reason
            )
        
        if guardrail_result.blocked:
            # CRITICAL: Blocked queries must NEVER reach the LLM
            # Return immediately without any LLM processing
            
            # Categorize the issue even if guardrail blocks (for analytics)
            category_result = categorization_service.categorize(
                message=request.message,
                tier="TIER_0",
                severity="HIGH"
            )
            
            # Get failure tracking data (should be empty for guardrail blocks, but include for consistency)
            failure_tracking_data = context.get("failure_tracking", {})
            failure_count = 0  # Guardrail blocks don't count as failures
            
            # CRITICAL: Create ticket automatically when guardrail blocks (for security logging)
            ticket_id = None
            if guardrail_result.should_escalate:
                try:
                    ticket_service = TicketService()
                    ticket = await ticket_service.create_ticket(
                        session_id=request.sessionId,
                        summary=f"Guardrail Blocked: {request.message[:100]}",
                        description=request.message,
                        user_role=request.userRole,
                        tier="TIER_2",  # Guardrail blocks escalate to TIER_2
                        severity="HIGH",
                        context={
                            **context,
                            "escalated": True,
                            "escalationReason": f"Guardrail blocked: {guardrail_result.reason}",
                            "guardrail_blocked": True,
                            "failure_tracking": failure_tracking_data
                        },
                        category=category_result.get("category")
                    )
                    
                    if ticket:
                        ticket_id = ticket.ticket_id
                        
                        # Log ticket creation
                        logger.log_escalation(
                            session_id=request.sessionId,
                            user_role=request.userRole,
                            tier="TIER_2",
                            severity="HIGH",
                            reason=f"Guardrail blocked: {guardrail_result.reason}",
                            ticket_id=ticket_id
                        )
                except Exception as e:
                    # Continue even if ticket creation fails
                    pass
            
            return ChatResponse(
                answer=guardrail_result.response or "I cannot assist with that request.",
                kbReferences=[],
                confidence=1.0,
                tier="TIER_0",
                severity="HIGH",
                needsEscalation=guardrail_result.should_escalate,
                guardrail=GuardrailInfo(
                    blocked=True,
                    reason=guardrail_result.reason
                ),
                needsClarification=False,
                sentiment=sentiment,  # Use sentiment that was already calculated
                category=category_result.get("category"),  # Include category for analytics
                failureCount=failure_count,
                failureTracking=failure_tracking_data,
                ticketId=ticket_id  # Include ticket ID if created
            )
        
        # 4. Get conversation history for clarification check
        conversation_history = await chat_service.get_conversation_history(request.sessionId)
        
        # Update context with sentiment
        context["sentiment"] = sentiment
        

        original_query = request.message
        

        if conversation_history and len(conversation_history) >= 2:
            # Check if current message looks like a failure response (not a new question)
            failure_indicators = ["still", "not working", "didn't work", "doesn't work", "same problem"]
            is_failure_message = any(indicator in request.message.lower() for indicator in failure_indicators)
            
            if is_failure_message:
                # CRITICAL: If we have existing failure_tracking, try to find the query that matches it
                # This ensures we increment the same issue instead of creating a new one
                existing_failure_tracking = context.get("failure_tracking", {})
                matched_query = None
                
                if existing_failure_tracking:
                    # Try to find a query that would generate a signature matching existing failures
                    for msg in reversed(conversation_history):  # Start from most recent
                        if msg.get("role") == "user":
                            msg_content = msg.get("content", "")
                            # Skip failure messages
                            if any(indicator in msg_content.lower() for indicator in failure_indicators):
                                continue
                            
                            # Generate signature for this query to see if it matches existing tracking
                            test_context = {"original_query": msg_content}
                            test_signature = tier_service.failure_tracker._generate_issue_signature(msg_content, test_context)
                            
                            # If this signature matches an existing failure entry, use this query
                            if test_signature in existing_failure_tracking:
                                matched_query = msg_content
                                break
                
                # If no match found, use the most recent non-failure user message
                # This is more likely to be the query the user is referring to
                if not matched_query:
                    for msg in reversed(conversation_history):  # Start from most recent
                        if msg.get("role") == "user":
                            msg_content = msg.get("content", "")
                            # Skip failure messages
                            if any(indicator in msg_content.lower() for indicator in failure_indicators):
                                continue
                            # If message is longer than 20 chars, it's likely the original query
                            if len(msg_content) > 20:
                                matched_query = msg_content
                                break
                
                if matched_query:
                    original_query = matched_query
        

        context["original_query"] = original_query
        is_answering_clarification = False
        
        if conversation_history and len(conversation_history) >= 2:
            # Check if last assistant message was a clarification question
            last_assistant = None
            last_user_before_clarification = None
            for i, msg in enumerate(reversed(conversation_history)):
                if i == 0 and msg.get("role") == "assistant":
                    last_assistant = msg.get("content", "")
                elif i == 1 and msg.get("role") == "user":
                    last_user_before_clarification = msg.get("content", "")
            
            # Check if last message was a clarification question
            if last_assistant and (
                "before suggesting steps" in last_assistant.lower() or
                "which browser" in last_assistant.lower() or
                "are you accessing" in last_assistant.lower() or
                request.context.get("waitingForClarification", False)
            ):
                is_answering_clarification = True
                # Extract context from user's answer
                extracted = clarification_service.extract_context_from_answer(request.message)
                if extracted:
                    context.update(extracted)
                
                # Use the ORIGINAL query from before the clarification question
                if last_user_before_clarification:
                    original_query = last_user_before_clarification
                    # Update context with the original query for failure tracking
                    context["original_query"] = original_query
        

        initial_kb = await chat_service.get_initial_kb_retrieval(
            session_id=request.sessionId,
            message=original_query,  # Use original query, not the short answer
            context=context
        )
        
        # Check if we need clarification (but not if user is answering)
        if not is_answering_clarification:
            clarification_result = clarification_service.check_needs_clarification(
                message=original_query,
                kb_references=initial_kb.get("kb_references", []),
                confidence=initial_kb.get("confidence", 0.5),
                context=context,
                conversation_history=conversation_history
            )
        else:
            # User is answering - don't ask for clarification again
            clarification_result = type('ClarificationResult', (), {
                'needs_clarification': False,
                'question': None,
                'missing_context': None
            })()
        
        if clarification_result.needs_clarification:
            # Log clarification
            logger.log_clarification(
                session_id=request.sessionId,
                user_role=request.userRole,
                question=clarification_result.question,
                missing_context=clarification_result.missing_context or []
            )
            # Return clarification question - don't process further yet
            return ChatResponse(
                answer=clarification_result.question,
                kbReferences=[],
                confidence=0.5,
                tier="TIER_0",
                severity="LOW",
                needsEscalation=False,
                guardrail=GuardrailInfo(blocked=False, reason=None),
                needsClarification=True,
                clarificationQuestion=clarification_result.question,
                sentiment=sentiment
            )
        

        chat_result = await chat_service.process_message(
            session_id=request.sessionId,
            message=original_query,  # Use original query to maintain context
            user_role=request.userRole,
            context=context
        )
        
        # Initialize ticket_id variable
        ticket_id = None
        
        # 5. Check deterministic cache for tier/escalation
        cache = get_deterministic_cache()
        cached_decision = cache.get_cached_decision(
            message=request.message,
            user_role=request.userRole,
            context=context
        )
        
        if cached_decision:
            # Use cached decision for determinism
            tier_result = type('TierResult', (), {
                'tier': cached_decision[0],
                'severity': cached_decision[1]
            })()
            needs_escalation = cached_decision[2]
        else:
            # Determine tier and severity (not cached)
            # Use original_query to maintain consistent tier classification
            tier_result = await tier_service.classify(
                message=original_query,  # Use original query for consistent tier
                user_role=request.userRole,
                context=context,
                kb_references=chat_result.kb_references,
                confidence=chat_result.confidence
            )
            
            # Log tier classification
            logger.log_tier_classification(
                session_id=request.sessionId,
                user_role=request.userRole,
                message=request.message,
                tier=tier_result.tier,
                severity=tier_result.severity,
                confidence=chat_result.confidence
            )
            
            # Add user role to context for escalation decisions
            context_with_role = {**context, "user_role": request.userRole}
            
            # CRITICAL: Store original_query in context for failure tracking signature generation
            # This ensures "it's still not working" and "still not working" map to the same issue
            if original_query:
                context_with_role["original_query"] = original_query
            
            needs_escalation = await tier_service.should_escalate(
                tier=tier_result.tier,
                severity=tier_result.severity,
                confidence=chat_result.confidence,
                guardrail_triggered=False,
                kb_references=chat_result.kb_references,
                message=request.message,  # Use actual message for failure detection
                context=context_with_role,  # Contains original_query for signature generation
                kb_answer=chat_result.answer  # Pass KB answer to check for escalation instructions
            )
            
            # Get failure count for response
            failure_count = tier_service.failure_tracker.get_failure_count(context_with_role)
            
            # CRITICAL: Create ticket automatically if escalation is needed
            # Backend should handle ticket creation, not rely on frontend
            if needs_escalation:
                ticket_service = TicketService()
                
                # Determine escalation reason and ticket tier
                escalation_reason = "Backend determined escalation needed"
                ticket_tier = tier_result.tier  # Default to original tier
                ticket_severity = tier_result.severity  # Default to original severity
                
                if failure_count >= 2:
                    # Repeated failures -> Escalate to TIER_2 (Support Engineer)
                    escalation_reason = f"Repeated failure attempts ({failure_count} attempts)"
                    ticket_tier = "TIER_2"  # Escalate to Support Engineer
                    # Upgrade severity if it's currently LOW
                    if ticket_severity == "LOW":
                        ticket_severity = "MEDIUM"
                elif tier_result.severity in ["HIGH", "CRITICAL"]:
                    escalation_reason = f"High severity issue ({tier_result.severity})"
                    # High/Critical severity -> Escalate to TIER_2 if not already TIER_2 or TIER_3
                    if tier_result.tier not in ["TIER_2", "TIER_3"]:
                        ticket_tier = "TIER_2"
                elif tier_result.tier in ["TIER_2", "TIER_3"]:
                    escalation_reason = f"Tier {tier_result.tier} issue"
                    ticket_tier = tier_result.tier  # Keep original tier if already TIER_2 or TIER_3
                else:
                    # Other escalation reasons -> Escalate to TIER_2
                    ticket_tier = "TIER_2"
                
                # Create ticket with failure_tracking in context
                ticket_context = {
                    **context_with_role,
                    "escalated": True,
                    "escalationReason": escalation_reason,
                    "failure_tracking": context_with_role.get("failure_tracking", {}),
                    "failureCount": failure_count,
                    "originalTier": tier_result.tier,  # Store original tier for analytics
                    "originalSeverity": tier_result.severity  # Store original severity for analytics
                }
                
                try:
                    ticket = await ticket_service.create_ticket(
                        session_id=request.sessionId,
                        summary=f"Escalated: {original_query[:100]}",
                        description=original_query,
                        user_role=request.userRole,
                        tier=ticket_tier,  # Use escalated tier (TIER_2 for most escalations)
                        severity=ticket_severity,  # Use escalated severity
                        context=ticket_context,
                        category=category_result.get("category")
                    )
                    
                    if ticket:
                        ticket_id = ticket.ticket_id
                        
                        # Log ticket creation with escalated tier
                        logger.log_escalation(
                            session_id=request.sessionId,
                            user_role=request.userRole,
                            tier=ticket_tier,  # Log escalated tier (TIER_2 for most escalations)
                            severity=ticket_severity,  # Log escalated severity
                            reason=escalation_reason,
                            ticket_id=ticket_id
                        )
                except Exception as e:
                    # Continue even if ticket creation fails
                    pass
            
            # If escalation happened, add note to answer
            if needs_escalation:
                # Determine escalated tier for message (should match ticket_tier from above)
                escalated_tier = "TIER_2"  # Default to TIER_2 for escalations
                if failure_count >= 2:
                    escalated_tier = "TIER_2"  # Repeated failures -> TIER_2
                elif tier_result.severity in ["HIGH", "CRITICAL"]:
                    escalated_tier = "TIER_2"  # High severity -> TIER_2
                elif tier_result.tier in ["TIER_2", "TIER_3"]:
                    escalated_tier = tier_result.tier  # Keep original if already TIER_2 or TIER_3
                
                # Add escalation message to answer if not already present
                if "escalat" not in chat_result.answer.lower():
                    if failure_count >= 2:
                        ticket_note = f"\n\n**Note:** This issue has been escalated to {escalated_tier} (Support Engineer) due to repeated failure attempts ({failure_count} attempts)."
                    else:
                        ticket_note = f"\n\n**Note:** This issue has been escalated to {escalated_tier} (Support Engineer)."
                    
                    if ticket_id:
                        ticket_note += f" Support ticket {ticket_id} has been created."
                    else:
                        ticket_note += " A support ticket will be created."
                    chat_result.answer += ticket_note
            
            # Cache the decision for determinism
            cache.cache_decision(
                message=original_query,  # Use original query for caching
                user_role=request.userRole,
                context=context,
                tier=tier_result.tier,
                severity=tier_result.severity,
                needs_escalation=needs_escalation
            )
        
        # 6. Categorize issue
        # Use original_query to maintain consistent categorization
        category_result = categorization_service.categorize(
            message=original_query,  # Use original query for consistent category
            tier=tier_result.tier,
            severity=tier_result.severity
        )
        
        # 7. Log KB retrieval
        logger.log_kb_retrieval(
            session_id=request.sessionId,
            user_role=request.userRole,
            query=original_query,  # Log original query
            chunks_found=len(chat_result.kb_references),
            top_score=chat_result.confidence
        )
        
        # 8. Log escalation if needed
        if needs_escalation:
            logger.log_escalation(
                session_id=request.sessionId,
                user_role=request.userRole,
                tier=tier_result.tier,
                severity=tier_result.severity,
                reason="Backend determined escalation needed",
                ticket_id=None
            )
        
        # Extract conflict explanation from chat result if available
        conflict_explanation = getattr(chat_result, 'conflict_explanation', None)
        
        # CRITICAL: Check if user explicitly asked about conflicts
        # If user asks about "different things", "which is right", "conflicting", etc., always show explanation
        user_asked_about_conflicts = any(phrase in original_query.lower() for phrase in [
            "different things", "which is right", "which is correct", "conflicting",
            "conflict", "disagree", "contradict", "say different", "two kb docs", "two docs"
        ])
        
        # If user asked about conflicts but no explanation was generated, create one based on KB references
        if user_asked_about_conflicts and not conflict_explanation and chat_result.kb_references:
            # Check if we have multiple KB documents that might be different versions
            titles = [ref.get("title", "") for ref in chat_result.kb_references]
            # Look for documents with years in titles (e.g., "Policy 2023" vs "Policy 2024")
            years_in_titles = []
            for title in titles:
                year_match = re.search(r'\b(19|20)\d{2}\b', title)
                if year_match:
                    years_in_titles.append((title, int(year_match.group())))
            
            if len(years_in_titles) > 1:
                # Multiple documents with years - pick the newest one
                years_in_titles.sort(key=lambda x: x[1], reverse=True)
                newest = years_in_titles[0]
                older = years_in_titles[1:]
                conflict_explanation = f"Using {newest[0]} as it is the most recent version ({newest[1]}). Older versions ({', '.join([f'{t[0]} ({t[1]})' for t in older])}) have been excluded."
            elif len(titles) > 1:
                # Multiple documents but no clear version info - explain we're using the most relevant
                conflict_explanation = f"Multiple KB documents were found. Using {titles[0]} as it is the most relevant and current document for this topic."
        
        if conflict_explanation:
            logger.log_kb_conflict(
                session_id=request.sessionId,
                user_role=request.userRole,
                chunks_involved=len(chat_result.kb_references),
                resolution=conflict_explanation
            )
        

        kb_has_clarifying_questions = False
        clarification_question = None
        needs_clarification_from_kb = False
        
        # Log confidence for debugging
        logger.log_kb_retrieval(
            session_id=request.sessionId,
            user_role=request.userRole,
            query=original_query,
            chunks_found=len(chat_result.kb_references),
            top_score=chat_result.confidence
        )
        
        # Check if answer has solution steps (1.2 section)
        has_solution_steps = "1.2" in chat_result.answer or "Self-Service Steps" in chat_result.answer or "Instruct the user to" in chat_result.answer
        

        if chat_result.confidence < 0.5 and not has_solution_steps:
            kb_has_clarifying_questions = "Before suggesting steps" in chat_result.answer or "Required Clarifying Questions" in chat_result.answer or "1.1 Required Clarifying Questions" in chat_result.answer
        # If we have solution steps, don't show questions - show solution directly
        elif has_solution_steps:
            kb_has_clarifying_questions = False  # Force to False - we have solution, show it
        
        if kb_has_clarifying_questions and not clarification_result.needs_clarification:
            # Extract the questions from the answer - look for numbered list
            question_patterns = [
                r'Before suggesting steps[^\n]*\n\n((?:\d+\.\s+[^\n]+\n?)+)',
                r'### 1\.1 Required Clarifying Questions[^\n]*\n\nBefore suggesting steps[^\n]*\n\n((?:\d+\.\s+[^\n]+\n?)+)',
                r'### 1\.1 Required Clarifying Questions[^\n]*\n\n((?:\d+\.\s+[^\n]+\n?)+)',
            ]
            
            for pattern in question_patterns:
                question_match = re.search(pattern, chat_result.answer, re.MULTILINE | re.DOTALL)
                if question_match:
                    questions_text = question_match.group(1).strip()
                    # Extract individual questions
                    question_lines = re.findall(r'\d+\.\s+([^\n]+)', questions_text)
                    if question_lines and len(question_lines) > 0:
                        # Format as a single question string
                        clarification_question = "\n".join([f"{i+1}. {q.strip()}" for i, q in enumerate(question_lines)])
                        if len(clarification_question) > 20:
                            needs_clarification_from_kb = True
                            break
        

        answer_to_show = chat_result.answer
        if conflict_explanation:
            # Remove generic version info from the start of answer
            if answer_to_show.startswith(conflict_explanation):
                answer_to_show = answer_to_show.replace(conflict_explanation, "", 1).strip()
                # Remove extra newlines
                answer_to_show = re.sub(r'^\n+', '', answer_to_show)
            # Don't show generic conflict explanations UNLESS user explicitly asked about conflicts
            if not user_asked_about_conflicts:
                if "as it is the current version" in conflict_explanation or "Older deprecated versions have been excluded" in conflict_explanation:
                    conflict_explanation = None  # Don't show generic version info unless user asked
            # If user asked about conflicts, keep the explanation even if it's generic
        
        # CRITICAL: If we have solution steps, remove clarifying questions from answer
        # Show solution directly when we have KB content with solution steps
        if has_solution_steps and needs_clarification_from_kb:
            # Remove clarifying questions section from answer - we want to show solution directly
            # Remove "Before suggesting steps" section
            answer_to_show = re.sub(
                r'Before suggesting steps[^\n]*\n\n(?:\d+\.\s+[^\n]+\n?)+',
                '',
                answer_to_show,
                flags=re.MULTILINE
            )
            # Remove "### 1.1 Required Clarifying Questions" section
            answer_to_show = re.sub(
                r'### 1\.1 Required Clarifying Questions[^\n]*\n\nBefore suggesting steps[^\n]*\n\n(?:\d+\.\s+[^\n]+\n?)+',
                '',
                answer_to_show,
                flags=re.MULTILINE | re.DOTALL
            )
            # Clean up extra newlines
            answer_to_show = re.sub(r'\n{3,}', '\n\n', answer_to_show).strip()
            # Don't set needsClarification if we're showing solution
            needs_clarification_from_kb = False
            clarification_question = None
        
        # If user was answering clarification, acknowledge and provide solution
        if is_answering_clarification:
            # Extract context that was provided
            provided_context = []
            if context.get("browser"):
                provided_context.append(f"browser: {context['browser']}")
            if context.get("environment"):
                provided_context.append(f"environment: {context['environment']}")
            if context.get("os"):
                provided_context.append(f"OS: {context['os']}")
            
            # Prepend acknowledgment if we have context
            if provided_context:
                acknowledgment = f"Thank you for providing: {', '.join(provided_context)}.\n\n"
                answer_to_show = acknowledgment + answer_to_show
        
        # Get failure count for response (use context_with_role if available, otherwise context)
        response_failure_count = None
        if 'failure_count' in locals():
            response_failure_count = failure_count
        elif 'context_with_role' in locals():
            response_failure_count = tier_service.failure_tracker.get_failure_count(context_with_role)
        else:
            response_failure_count = tier_service.failure_tracker.get_failure_count(context)
        
        # CRITICAL: Store updated context (with failure_tracking) in database for persistence
        # The frontend should also send this back in the next request
        updated_context = context_with_role if 'context_with_role' in locals() else context
        
        # Store failure_tracking in database for persistence
        if "failure_tracking" in updated_context and updated_context["failure_tracking"]:
            db = SessionLocal()
            try:
                conversation = db.query(Conversation).filter(
                    Conversation.session_id == request.sessionId
                ).first()
                
                if conversation:
                    # Store failure_tracking in the most recent ticket's context (preferred)
                    recent_ticket = db.query(Ticket).filter(
                        Ticket.conversation_id == conversation.id
                    ).order_by(Ticket.created_at.desc()).first()
                    
                    if recent_ticket:
                        # Update ticket context with failure_tracking
                        ticket_context = recent_ticket.context if recent_ticket.context else {}
                        ticket_context["failure_tracking"] = updated_context["failure_tracking"]
                        recent_ticket.context = ticket_context
                        db.commit()
            finally:
                db.close()
        
        # Get failure tracking data to return to frontend for persistence
        failure_tracking_data = None
        if 'context_with_role' in locals() and "failure_tracking" in context_with_role:
            failure_tracking_data = context_with_role.get("failure_tracking", {})
        elif "failure_tracking" in context:
            failure_tracking_data = context.get("failure_tracking", {})
        
        return ChatResponse(
            answer=answer_to_show,
            kbReferences=[
                KBReference(id=ref["id"], title=ref["title"])
                for ref in chat_result.kb_references
            ],
            confidence=chat_result.confidence,
            tier=tier_result.tier,
            severity=tier_result.severity,
            needsEscalation=needs_escalation,
            guardrail=GuardrailInfo(blocked=False, reason=None),
            needsClarification=clarification_result.needs_clarification or needs_clarification_from_kb,
            clarificationQuestion=clarification_result.question or clarification_question,
            conflictExplanation=conflict_explanation,
            sentiment=sentiment,
            category=category_result["category"],
            failureCount=response_failure_count,
            failureTracking=failure_tracking_data,  # Return full tracking data for frontend to persist
            ticketId=ticket_id if 'ticket_id' in locals() else None  # Ticket ID if ticket was created automatically
        )
        
    except Exception as e:
        # CRITICAL: Use error handling service to prevent exception leakage
        error_handler = ErrorHandlingService()
        logger = get_structured_logger()
        
        # Log full error details internally (for debugging)
        error_detail = f"Error processing chat: {str(e)}\n{traceback.format_exc()}"
        logger.log_error(
            session_id=request.sessionId,
            user_role=request.userRole,
            message=request.message,
            error_type=type(e).__name__,
            error_message=str(e),
            stack_trace=traceback.format_exc()
        )
        
        # Get safe fallback response (no internal details exposed)
        fallback_response = error_handler.handle_general_error(e, {"session_id": request.sessionId})
        
        # Determine if we should escalate (system errors should be escalated)
        should_escalate = True  # System errors should always escalate
        
        # Return safe error response (no exception details)
        return ChatResponse(
            answer=fallback_response.get("answer", "I encountered an error processing your request. Please try again or contact support if the issue persists."),
            kbReferences=[],
            confidence=0.0,
            tier="TIER_0",
            severity="HIGH",
            needsEscalation=should_escalate,
            guardrail=GuardrailInfo(blocked=False, reason=None),
            needsClarification=False,
            sentiment={"sentiment": "neutral", "score": 0},
            category="system_error"
        )

