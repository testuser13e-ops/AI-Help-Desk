// AIChatPanel - Main chat interface component
import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Typography,
  IconButton,
  Alert,
  CircularProgress,
  Collapse,
  Chip,
  Paper,
  alpha,
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import ExpandLessIcon from '@mui/icons-material/ExpandLess';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ChatIcon from '@mui/icons-material/Chat';
import { styled } from '@mui/material/styles';
import ChatMessage from './ChatMessage';
import ChatInput from './ChatInput';
import { chatAPI, ticketAPI } from '../utils/api';

const ChatPanel = styled(Paper)(({ theme }) => ({
  position: 'fixed',
  bottom: 24,
  right: 24,
  width: '420px',
  height: 'calc(100vh - 112px)',
  maxHeight: '700px',
  display: 'flex',
  flexDirection: 'column',
  backgroundColor: '#1a1a1a',
  color: '#E0E0E0',
  borderRadius: '16px',
  border: `2px solid ${alpha('#D4AF37', 0.3)}`,
  boxShadow: '0 8px 32px rgba(0, 0, 0, 0.6), 0 4px 16px rgba(212, 175, 55, 0.2)',
  zIndex: 1000,
  background: `linear-gradient(180deg, ${alpha('#1a1a1a', 1)} 0%, ${alpha('#121212', 1)} 100%)`,
  overflow: 'hidden',
  [theme.breakpoints.down('lg')]: {
    width: '380px',
  },
  [theme.breakpoints.down('md')]: {
    width: 'calc(100vw - 48px)',
    right: 24,
    left: 24,
    height: 'calc(100vh - 112px)',
    maxHeight: '85vh',
  },
}));

const ChatHeader = styled(Box)(({ theme }) => ({
  padding: '20px 24px',
  borderBottom: `2px solid ${alpha('#D4AF37', 0.2)}`,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  background: `linear-gradient(135deg, ${alpha('#D4AF37', 0.15)} 0%, ${alpha('#0052CC', 0.1)} 100%)`,
  borderRadius: '16px 16px 0 0',
  position: 'relative',
  '&::after': {
    content: '""',
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    height: '2px',
    background: `linear-gradient(90deg, transparent, ${alpha('#D4AF37', 0.6)}, transparent)`,
  },
}));

const MessagesContainer = styled(Box)(({ theme }) => ({
  flex: 1,
  overflowY: 'auto',
  padding: '20px',
  background: `linear-gradient(180deg, ${alpha('#1a1a1a', 1)} 0%, ${alpha('#121212', 1)} 100%)`,
  '&::-webkit-scrollbar': {
    width: '10px',
  },
  '&::-webkit-scrollbar-track': {
    backgroundColor: '#121212',
    borderRadius: '5px',
  },
  '&::-webkit-scrollbar-thumb': {
    backgroundColor: alpha('#D4AF37', 0.3),
    borderRadius: '5px',
    border: '2px solid #121212',
    '&:hover': {
      backgroundColor: alpha('#D4AF37', 0.5),
    },
  },
}));

const TypingIndicator = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  gap: '10px',
  padding: '12px 16px',
  color: '#999999',
  backgroundColor: alpha('#333333', 0.3),
  borderRadius: '12px',
  border: `1px solid ${alpha('#D4AF37', 0.2)}`,
  marginBottom: '12px',
  width: 'fit-content',
}));

const AIChatPanel = ({ isOpen, onClose, onTicketCreated, initialMessage = null }) => {
  const [messages, setMessages] = useState([]);
  const [isTyping, setIsTyping] = useState(false);
  const [typingMessage, setTypingMessage] = useState('Understanding request...');
  const [conversationContext, setConversationContext] = useState({});
  const [escalationStatus, setEscalationStatus] = useState(null);
  const [isAgentActive, setIsAgentActive] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const messagesEndRef = useRef(null);
  const messagesContainerRef = useRef(null);
  const typingIntervalRef = useRef(null);
  const initialMessageSentRef = useRef(false);
  const lastInitialMessageRef = useRef(null);

  // Rotating typing messages
  const typingMessages = [
    'Understanding request...',
    'Analyzing...',
    'Processing...',
    'Generating response...',
  ];

  // Rotate typing messages when typing
  useEffect(() => {
    if (isTyping && !escalationStatus) {
      let messageIndex = 0;
      setTypingMessage(typingMessages[0]);
      
      typingIntervalRef.current = setInterval(() => {
        messageIndex = (messageIndex + 1) % typingMessages.length;
        setTypingMessage(typingMessages[messageIndex]);
      }, 1500);
      
      return () => {
        if (typingIntervalRef.current) {
          clearInterval(typingIntervalRef.current);
        }
      };
    } else {
      if (typingIntervalRef.current) {
        clearInterval(typingIntervalRef.current);
      }
    }
  }, [isTyping, escalationStatus]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  // Initialize with welcome message when chat is opened and not collapsed
  useEffect(() => {
    if (isOpen && !collapsed) {
      // Only initialize welcome message if messages array is empty
      if (messages.length === 0) {
        const welcomeMessage = {
          id: Date.now(),
          type: 'ai',
          content: "Hello! I'm your AI assistant for PCTE Help Desk. How can I help you today?",
          timestamp: new Date(),
          sentiment: { sentiment: 'neutral', score: 0 },
          confidence: 0.95,
        };
        setMessages([welcomeMessage]);
      }
    }
  }, [isOpen, collapsed, messages.length]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = useCallback(async (userMessage) => {
    // Add user message
    const userMsg = {
      id: Date.now(),
      type: 'user',
      content: userMessage,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, userMsg]);

    const updatedHistory = [...messages, userMsg];
    
    // Check if we're waiting for ticket details
    if (conversationContext.waitingForTicketDetails) {
      // User provided ticket details - Create ticket using backend API
      setIsTyping(true);
      
      // Show analyzing
      const analyzingMsg = {
        id: Date.now() + 0.1,
        type: 'ai',
        content: '🔍 Analyzing request...',
        timestamp: new Date(),
        isAnalyzing: true,
      };
      setMessages(prev => [...prev, analyzingMsg]);
      
      await new Promise(resolve => setTimeout(resolve, 800));
      setMessages(prev => prev.filter(msg => !msg.isAnalyzing));
      
      // Show AI Agent processing ticket creation with cool animation
      const processingMsg = {
        id: Date.now() + 0.2,
        type: 'ai',
        content: '🤖 **AI Agent Processing Ticket Creation...**\n\n📋 Analyzing details...\n🔍 Classifying priority...\n📝 Generating ticket...',
        timestamp: new Date(),
        isProcessing: true,
      };
      setMessages(prev => [...prev, processingMsg]);
      
      try {
        // Create ticket using backend API
        const ticketData = {
          summary: `Support Request: ${userMessage.substring(0, 100)}`,
          description: userMessage,
          userRole: 'trainee',
          tier: conversationContext.tier || 'TIER_0',
          severity: conversationContext.severity || 'MEDIUM',
          context: conversationContext,
        };
        
        const ticketResponse = await ticketAPI.createTicket(ticketData);
        
        // Transform backend ticket to frontend format
        const frontendTicket = {
          id: ticketResponse.ticketId,
          title: ticketResponse.summary,
          description: ticketResponse.description,
          priority: ticketResponse.severity === 'HIGH' ? 'High' : ticketResponse.severity === 'MEDIUM' ? 'Medium' : 'Low',
          status: ticketResponse.status,
        };
        
        // Keep processing message but mark it as done
        setMessages(prev => prev.map(msg => 
          msg.id === processingMsg.id ? { ...msg, isProcessing: false } : msg
        ));
        
        // Show ticket created with typing effect
        const ticketMsg = {
          id: Date.now() + 1,
          type: 'ai',
          content: `✅ **Support ticket ${frontendTicket.id} has been created successfully!**\n\n**Ticket Details:**\n- **ID:** ${frontendTicket.id}\n- **Priority:** ${frontendTicket.priority}\n- **Status:** ${frontendTicket.status}\n- **Description:** ${userMessage.substring(0, 100)}${userMessage.length > 100 ? '...' : ''}\n\n**View Ticket:** [Open Ticket ${frontendTicket.id}](#ticket-${frontendTicket.id})\n\nOur support team will review your ticket and get back to you within 2 hours.`,
          timestamp: new Date(),
          sentiment: { sentiment: 'neutral', score: 0 },
          confidence: 0.95,
          ticketId: frontendTicket.id,
          ticketData: frontendTicket,
          isTyping: true,
        };
        
        setMessages(prev => [...prev, ticketMsg]);
        
        // Trigger ticket creation callback
        if (onTicketCreated) {
          onTicketCreated(frontendTicket);
        }
        
        // Simulate typing effect
        await new Promise(resolve => setTimeout(resolve, Math.min(ticketMsg.content.length * 20, 2000)));
        
        setMessages(prev => prev.map(msg => 
          msg.id === ticketMsg.id ? { ...msg, isTyping: false } : msg
        ));
        
        setIsTyping(false);
        
        // Update context - ticket created, ready for escalation
        setConversationContext(prev => ({
          ...prev,
          waitingForTicketDetails: false,
          ticketCreated: true,
          lastTicketId: frontendTicket.id,
        }));
        
        return;
      } catch (error) {
        console.error('Error creating ticket:', error);
        
        // Remove processing message
        setMessages(prev => prev.filter(msg => !msg.isProcessing));
        
        // Show error message
        const errorMsg = {
          id: Date.now() + 1,
          type: 'ai',
          content: `Sorry, I encountered an error creating the ticket: ${error.message}. Please try again.`,
          timestamp: new Date(),
          isError: true,
        };
        
        setIsTyping(false);
        setMessages(prev => [...prev, errorMsg]);
        
        // Update context
        setConversationContext(prev => ({
          ...prev,
          waitingForTicketDetails: false,
        }));
        
        return;
      }
    }

    // Check for escalation after ticket creation (only if ticket was created)
    if (conversationContext.ticketCreated) {
      const lowerMessage = userMessage.toLowerCase();
      const escalationKeywords = ['urgent', 'now', 'asap', 'immediately', 'need help now', 'emergency', 'i need help now! this is urgent!'];
      const isEscalation = escalationKeywords.some(keyword => lowerMessage.includes(keyword.toLowerCase()));
      
      if (isEscalation) {
        setIsTyping(true);
        
        // Show analyzing
        const analyzingMsg = {
          id: Date.now() + 0.1,
          type: 'ai',
          content: '🔍 Analyzing escalation request...',
          timestamp: new Date(),
          isAnalyzing: true,
        };
        setMessages(prev => [...prev, analyzingMsg]);
        
        await new Promise(resolve => setTimeout(resolve, 800));
        setMessages(prev => prev.filter(msg => !msg.isAnalyzing));
        
        // Show AI message about connecting to human agent
        const aiEscalationMsg = {
          id: Date.now() + 0.2,
          type: 'ai',
          content: 'I understand this is urgent. Let me connect you with a live human agent immediately.',
          timestamp: new Date(),
          isTyping: true,
        };
        setMessages(prev => [...prev, aiEscalationMsg]);
        
        await new Promise(resolve => setTimeout(resolve, 1000));
        setMessages(prev => prev.map(msg => 
          msg.id === aiEscalationMsg.id ? { ...msg, isTyping: false } : msg
        ));
        
        // Show finding agent animation
        setEscalationStatus({
          message: '🔍 Finding available agent...',
          status: 'searching',
        });
        
        await new Promise(resolve => setTimeout(resolve, 1500));
        
        setEscalationStatus({
          message: '📞 Connecting to live agent...',
          status: 'connecting',
        });
        
        await new Promise(resolve => setTimeout(resolve, 1500));
        
        setEscalationStatus({
          message: 'Agent will message you when online',
          status: 'pending',
        });
        
        // After 3 seconds, show Sarah (Tier 2) message
        setTimeout(() => {
          const agentMsg = {
            id: Date.now() + 2,
            type: 'agent',
            content: `Hi! I'm Sarah from Tier 2 Support. I can see you have ticket ${conversationContext.lastTicketId || 'INC-XXXX'} and need urgent assistance. I'm here to help you right away. Can you tell me more about what's happening?`,
            timestamp: new Date(),
            agentName: 'Sarah',
            agentTier: 'Tier 2',
          };
          
          setIsTyping(false);
          setMessages(prev => [...prev, agentMsg]);
          setEscalationStatus({
            message: 'Live agent active - Sarah (Tier 2)',
            status: 'active',
          });
          setIsAgentActive(true);
        }, 3000);
        
        return;
      }
    }

    // Generate AI response using real backend API
    setIsTyping(true);
    
    // Show analyzing message
    const analyzingMsg = {
      id: Date.now() + 0.1,
      type: 'ai',
      content: '🔍 Analyzing request...',
      timestamp: new Date(),
      isAnalyzing: true,
    };
    setMessages(prev => [...prev, analyzingMsg]);
    
    let aiResponse = null; // Declare outside try block for scope
    
    try {
      // CRITICAL: Include failure_tracking in context so it persists across requests
      // The backend needs this to track repeated failures
      const contextToSend = {
        ...conversationContext,
        // Include failure_tracking if we have it (from previous responses)
        failure_tracking: conversationContext.failure_tracking || {}
      };
      
      // Call real backend API
      const response = await chatAPI.sendMessage(
        userMessage,
        'trainee', // TODO: Get from user context
        contextToSend
      );
      
      // Remove analyzing message
      setMessages(prev => prev.filter(msg => !msg.isAnalyzing));
      
      // CRITICAL: Update conversation context with failure_tracking from backend
      // The backend returns the updated failure_tracking, so we must store it
      if (response.failureTracking) {
        // Backend returned updated failure_tracking - use it
        setConversationContext(prev => ({
          ...prev,
          failureCount: response.failureCount || 0,
          failure_tracking: response.failureTracking || {}
        }));
        console.log('[DEBUG FRONTEND] Updated failure_tracking from backend', response.failureTracking);
      } else if (response.failureCount !== undefined) {
        // Just update count if tracking not provided
        setConversationContext(prev => ({
          ...prev,
          failureCount: response.failureCount,
          failure_tracking: prev.failure_tracking || {}
        }));
      }
      
      // Check if this is a clarification question
      if (response.needsClarification && response.clarificationQuestion) {
        // This is a clarification question - show it and don't process further
        const clarificationMsg = {
          id: Date.now() + 1,
          type: 'ai',
          content: response.clarificationQuestion,
          timestamp: new Date(),
          isClarification: true,
          confidence: response.confidence,
        };
        
        setIsTyping(false);
        setMessages(prev => [...prev, clarificationMsg]);
        
        // Update context to indicate we're waiting for clarification
        setConversationContext(prev => ({
          ...prev,
          waitingForClarification: true,
          clarificationQuestion: response.clarificationQuestion,
        }));
        
        return; // Don't process escalation or other logic for clarification
      }
      
      // CRITICAL: Frontend fallback - detect incomplete responses (only references/metadata)
      // If backend didn't catch it, frontend should handle it
      let answerMessage = response.answer;
      const confidence = response.confidence || 0;
      const hasLowConfidence = confidence < 0.25;
      
      // Check if answer is just references/metadata (not actual KB content)
      const isOnlyReferences = answerMessage && (
        // Check if answer is mostly just "Based on the knowledge base:" with references
        (answerMessage.includes('Based on the knowledge base:') && 
         (answerMessage.includes('**Reference:**') || answerMessage.includes('*Additional relevant documents*')) &&
         answerMessage.split('\n').filter(line => {
           const trimmed = line.trim();
           return trimmed && 
                  !trimmed.startsWith('Based on') &&
                  !trimmed.startsWith('**Reference:**') &&
                  !trimmed.startsWith('*Additional') &&
                  !trimmed.startsWith('Source:') &&
                  trimmed.length > 20; // Actual content, not just metadata
         }).length < 2) || // Less than 2 lines of actual content
        // Check if answer is very short and only has references
        (answerMessage.length < 200 && 
         (answerMessage.includes('**Reference:**') || answerMessage.includes('*Additional')) &&
         !answerMessage.toLowerCase().includes('instruct') &&
         !answerMessage.toLowerCase().includes('step') &&
         !answerMessage.toLowerCase().includes('solution') &&
         !answerMessage.toLowerCase().includes('procedure'))
      );
      
      // If low confidence AND only references, replace with "not in KB" message
      if (hasLowConfidence && isOnlyReferences) {
        answerMessage = 'This is not covered in the knowledge base. Please escalate this issue to a support engineer.';
        console.log('[FRONTEND FALLBACK] Detected incomplete response (only references), showing "not in KB" message');
      }
      
      // Transform backend response to frontend format
      aiResponse = {
        message: answerMessage,
        confidence: confidence,
        tier: response.tier,
        severity: response.severity,
        type: response.needsEscalation ? 'escalation' : 'answer',
        source: response.kbReferences && response.kbReferences.length > 0 
          ? response.kbReferences[0].id 
          : null,
        sourceName: response.kbReferences && response.kbReferences.length > 0
          ? response.kbReferences[0].title
          : null,
        kbReferences: response.kbReferences || [],
        guardrail: response.guardrail,
        sentiment: response.sentiment || { sentiment: 'neutral', score: 0 },
        needsEscalation: response.needsEscalation || (hasLowConfidence && isOnlyReferences), // Escalate if not in KB
        category: response.category,
        conflictExplanation: response.conflictExplanation || null, // Add conflict explanation
      };
      
      // If we were waiting for clarification, the user has answered
      // Extract context from their answer and update conversation context
      if (conversationContext.waitingForClarification) {
        // Try to extract context from user's message
        const userMsgLower = userMessage.toLowerCase();
        const extractedContext = {};
        
        // Extract module
        const moduleMatch = userMessage.match(/(?:module|lab|exercise)\s+(\w+)/i);
        if (moduleMatch) {
          extractedContext.module = moduleMatch[1];
        }
        
        // Extract environment
        const envMatch = userMessage.match(/(?:environment|env|vm|container|range)\s+(\w+)/i);
        if (envMatch) {
          extractedContext.environment = envMatch[1];
        }
        
        // Extract browser
        const browsers = ['chrome', 'firefox', 'safari', 'edge'];
        for (const browser of browsers) {
          if (userMsgLower.includes(browser)) {
            extractedContext.browser = browser;
            break;
          }
        }
        
        // Extract OS
        const osList = ['windows', 'mac', 'macos', 'linux'];
        for (const os of osList) {
          if (userMsgLower.includes(os)) {
            extractedContext.os = os;
            break;
          }
        }
        
        // Update context with extracted information
        setConversationContext(prev => ({
          ...prev,
          ...extractedContext,
          waitingForClarification: false,
          clarificationQuestion: null,
        }));
      }
      
      // Check if we should show AI response or escalate immediately
      // If we have KB content and a useful answer, show AI response first
      const hasKBContent = aiResponse.kbReferences && aiResponse.kbReferences.length > 0;
      const hasUsefulAnswer = aiResponse.message && 
        !aiResponse.message.includes("not covered in the knowledge base") &&
        !aiResponse.message.includes("cannot provide an answer") &&
        !aiResponse.message.includes("Please escalate");
      
      // CRITICAL: Check if guardrail blocked - if so, ALWAYS show the guardrail message
      const isGuardrailBlocked = aiResponse.guardrail && aiResponse.guardrail.blocked;
      
      // CRITICAL: Backend now creates tickets automatically when needsEscalation is true
      // Frontend should only display ticket info if backend actually created it (ticketId exists and is valid)
      // Also check if this is "not in KB" case - don't show Sarah message for these
      const isNotInKB = aiResponse.message && aiResponse.message.includes("not covered in the knowledge base");
      
      // Only proceed if we have a valid ticket ID (not null, undefined, or empty string)
      if (response.ticketId && response.ticketId.trim() !== '' && response.ticketId !== 'null' && response.ticketId !== 'undefined') {
        // Backend already created the ticket - just display it
        console.log('[DEBUG FRONTEND] Backend created ticket:', response.ticketId);
        
        const escalationTicket = {
          id: response.ticketId,
          title: `Escalated: ${userMessage.substring(0, 100)}`,
          description: userMessage,
          priority: aiResponse.severity === 'HIGH' ? 'High' : 'Medium',
          status: 'New',
          escalated: true,
          escalationReason: response.failureCount >= 2 
            ? `Repeated failure attempts (${response.failureCount} attempts)` 
            : 'Backend determined escalation needed',
        };
        
        // Mark ticket as created in context
        setConversationContext(prev => ({
          ...prev,
          ticketCreated: true,
          lastTicketId: response.ticketId,
          failure_tracking: prev.failure_tracking || {}
        }));
        
        if (onTicketCreated) {
          onTicketCreated(escalationTicket);
        }
        
        // CRITICAL: Check if this is "not in KB" case - don't show Sarah message for these
        const isNotInKB = aiResponse.message && aiResponse.message.includes("not covered in the knowledge base");
        
        // Show ticket created message
        setEscalationStatus({
          message: isGuardrailBlocked 
            ? `Ticket ${response.ticketId} created - Security review logged`
            : `Ticket ${response.ticketId} created - Support agent available if needed`,
          status: 'available',
        });
        
        // CRITICAL: Don't show "Sarah" message for guardrail blocks or "not in KB" cases
        // Just show the API response (which contains the appropriate message)
        if (isGuardrailBlocked || isNotInKB) {
          // Don't show Sarah message - the API response will be shown below
          // Continue to show AI response (guardrail or "not in KB" message) below
        }
      } else if ((aiResponse.needsEscalation || aiResponse.type === 'escalation') && !conversationContext.ticketCreated && !isNotInKB) {
      // Fallback: Create ticket from frontend if backend didn't create it (shouldn't happen)
      // BUT: Don't create tickets for "not in KB" cases - just show the message
      console.warn('[WARN FRONTEND] Backend should have created ticket but didn\'t. Creating from frontend as fallback.');
      try {
        // Include failure_tracking in ticket context so it persists
        const escalationTicketData = {
          summary: `Escalated: ${userMessage.substring(0, 100)}`,
          description: userMessage,
          userRole: 'trainee',
          tier: aiResponse.tier || 'TIER_1',
          severity: aiResponse.severity || 'HIGH',
          context: {
            ...conversationContext,
            escalated: true,
            escalationReason: response.failureCount >= 2 
              ? `Repeated failure attempts (${response.failureCount} attempts)` 
              : 'Backend determined escalation needed',
            category: aiResponse.category, // Include category from backend
            failure_tracking: conversationContext.failure_tracking || {}, // Include failure tracking
            failureCount: response.failureCount || 0
          },
        };
        
        console.log('[DEBUG FRONTEND] Creating ticket due to escalation', {
          needsEscalation: aiResponse.needsEscalation,
          failureCount: response.failureCount,
          ticketCreated: conversationContext.ticketCreated
        });
        
        console.log('[DEBUG FRONTEND] Creating ticket due to escalation', {
          needsEscalation: aiResponse.needsEscalation,
          failureCount: response.failureCount,
          ticketCreated: conversationContext.ticketCreated
        });
        
        const ticketResponse = await ticketAPI.createTicket(escalationTicketData);
        
        console.log('[DEBUG FRONTEND] Ticket created successfully', ticketResponse);
        
        // Transform backend ticket to frontend format
        const escalationTicket = {
          id: ticketResponse.ticketId,
          title: ticketResponse.summary,
          description: ticketResponse.description,
          priority: ticketResponse.severity === 'HIGH' ? 'High' : 'Medium',
          status: ticketResponse.status,
          escalated: true,
          escalationReason: response.failureCount >= 2 
            ? `Repeated failure attempts (${response.failureCount} attempts)` 
            : 'Backend determined escalation needed',
        };
        
        // Mark ticket as created in context
        setConversationContext(prev => ({
          ...prev,
          ticketCreated: true,
          lastTicketId: ticketResponse.ticketId,
          failure_tracking: prev.failure_tracking || {} // Preserve failure tracking
        }));
        
        if (onTicketCreated) {
          onTicketCreated(escalationTicket);
        }
        
        // CRITICAL: Check if guardrail blocked - if so, ALWAYS show the guardrail message
        const isGuardrailBlocked = aiResponse.guardrail && aiResponse.guardrail.blocked;
        
        // If we have useful KB content, show AI response first, then offer agent help
        if (isGuardrailBlocked) {
          // Guardrail blocked - ALWAYS show the guardrail message from API, not agent message
          setEscalationStatus({
            message: `Ticket ${escalationTicket.id} created - Security review logged`,
            status: 'available',
          });
          // Continue to show AI response (guardrail message) below
        } else if (hasKBContent && hasUsefulAnswer) {
          // Show AI response, but note that ticket was created and agent is available
          setEscalationStatus({
            message: `Ticket ${escalationTicket.id} created - Support agent available if needed`,
            status: 'available',
          });
          // Continue to show AI response below
        } else {
          // No useful KB content - show agent immediately (but NOT for guardrail blocks or "not in KB")
          const isNotInKB = aiResponse.message && aiResponse.message.includes("not covered in the knowledge base");
          
          if (isNotInKB) {
            // "Not in KB" case - just show the AI response, don't show Sarah message
            setEscalationStatus({
              message: `Ticket ${escalationTicket.id} created - Support agent available if needed`,
              status: 'available',
            });
            // Continue to show AI response below - DON'T show Sarah message
          } else {
            // Show agent message only if we have a real ticket and it's not "not in KB"
            setEscalationStatus({
              message: `Live agent active - Ticket ${escalationTicket.id} created`,
              status: 'active',
            });
            
            // Add agent message (simulated for now)
            const agentMsg = {
              id: Date.now() + 2,
              type: 'agent',
              content: `Hi! I'm Sarah from ${aiResponse.tier || 'Tier 2'} Support. I can see you need urgent assistance. I've created ticket ${escalationTicket.id} and I'm here to help you right away. Can you tell me more about what's happening?`,
              timestamp: new Date(),
              agentName: 'Sarah',
              agentTier: aiResponse.tier || 'Tier 2',
            };
            
            setIsTyping(false);
            setMessages(prev => [...prev, agentMsg]);
            return; // Don't show AI response if no useful KB content
          }
        }
      } catch (error) {
        console.error('Error creating escalation ticket:', error);
        // Fall through to show AI response even if ticket creation fails
        // Don't show Sarah message if ticket creation failed
      }
    } else if (isNotInKB && !conversationContext.ticketCreated && !response.ticketId) {
      // "Not in KB" case - don't create ticket, just show the message
      // The backend should have created a ticket, but if it didn't, just show the "not in KB" message
      console.log('[DEBUG FRONTEND] "Not in KB" case - showing message without creating ticket or Sarah message');
      // Continue to show AI response below (which contains "not in KB" message)
      // Don't show Sarah message - no ticket was created
    }

    } catch (error) {
      console.error('Error calling chat API:', error);
      
      // Remove analyzing message
      setMessages(prev => prev.filter(msg => !msg.isAnalyzing));
      
      // Show error message
      const errorMsg = {
        id: Date.now() + 1,
        type: 'ai',
        content: `Sorry, I encountered an error: ${error.message}. Please try again or contact support.`,
        timestamp: new Date(),
        isError: true,
      };
      
      setIsTyping(false);
      setMessages(prev => [...prev, errorMsg]);
      return;
    }
    
    // Check if we got a valid response
    if (!aiResponse) {
      setIsTyping(false);
      return;
    }
    
    // Update conversation context with ticket info if escalation happened
    if (aiResponse.needsEscalation) {
      setConversationContext(prev => ({
        ...prev,
        ticketCreated: true,
      }));
    }

    // Add AI message with typing effect
    // If there's a conflict explanation, prepend it to the content
    let messageContent = aiResponse.message;
    if (aiResponse.conflictExplanation) {
      messageContent = `**Note:** ${aiResponse.conflictExplanation}\n\n${messageContent}`;
    }
    
    const aiMsg = {
      id: Date.now() + 1,
      type: 'ai',
      content: messageContent,
      timestamp: new Date(),
      sentiment: aiResponse.sentiment,
      confidence: aiResponse.confidence,
      source: aiResponse.source,
      sourceName: aiResponse.sourceName,
      messageType: aiResponse.type,
      kbReferences: aiResponse.kbReferences,
      guardrail: aiResponse.guardrail,
      conflictExplanation: aiResponse.conflictExplanation, // Store for potential separate display
      isTyping: true,
    };

    setIsTyping(false);
    setMessages(prev => [...prev, aiMsg]);
    
    // Simulate typing effect for AI response
    await new Promise(resolve => setTimeout(resolve, Math.min(aiResponse.message.length * 20, 2000)));
    
    // Mark typing as complete
    setMessages(prev => prev.map(msg => 
      msg.id === aiMsg.id ? { ...msg, isTyping: false } : msg
    ));
  }, [messages, conversationContext, onTicketCreated]);

  // Handle initial message and auto-expand when message is provided
  useEffect(() => {
    if (isOpen && initialMessage && initialMessage !== lastInitialMessageRef.current) {
      // Reset the sent flag for new initial message
      initialMessageSentRef.current = false;
      lastInitialMessageRef.current = initialMessage;
      
      // If chat is collapsed, expand it first
      if (collapsed) {
        setCollapsed(false);
      }
    } else if (!initialMessage) {
      // Clear refs when initial message is cleared
      initialMessageSentRef.current = false;
      lastInitialMessageRef.current = null;
    }
  }, [initialMessage, isOpen, collapsed]);

  // Send initial message after chat is expanded and welcome message is shown
  useEffect(() => {
    if (isOpen && !collapsed && initialMessage && !initialMessageSentRef.current) {
      // Wait for welcome message to be set if needed
      if (messages.length === 0) {
        // Welcome message will be set by the other useEffect, wait for it
        return;
      }
      
      // Welcome message exists, send the initial message
      const timer = setTimeout(() => {
        if (!initialMessageSentRef.current) {
          initialMessageSentRef.current = true;
          handleSendMessage(initialMessage);
        }
      }, 800);
      
      return () => clearTimeout(timer);
    }
  }, [isOpen, collapsed, initialMessage, messages.length, handleSendMessage]);

  const handleClose = () => {
    // Reset chat state and collapse (but don't close completely)
    setMessages([]);
    setConversationContext({});
    setEscalationStatus(null);
    setIsAgentActive(false);
    setIsTyping(false);
    setCollapsed(true);
    initialMessageSentRef.current = false;
    lastInitialMessageRef.current = null;
    // Clear initial message in parent but keep chat open (so floating button shows)
    if (onClose) {
      // Only clear the initial message, don't close the chat
      onClose();
    }
  };

  const handleToggleCollapse = () => {
    const newCollapsedState = !collapsed;
    
    // Reset any stuck states when toggling
    setIsTyping(false);
    if (newCollapsedState) {
      // When collapsing, clear escalation status
      setEscalationStatus(null);
    }
    
    setCollapsed(newCollapsedState);
  };

  const handleOptionClick = (option) => {
    handleSendMessage(option);
  };

  if (!isOpen) return null;

  // When collapsed, show a floating button to reopen
  if (collapsed) {
    return (
      <Box
        sx={{
          position: 'fixed',
          bottom: 24,
          right: 24,
          zIndex: 1000,
        }}
      >
        <IconButton
          onClick={handleToggleCollapse}
          sx={{
            width: 'auto',
            height: 56,
            minWidth: 180,
            px: 2,
            backgroundColor: '#D4AF37',
            color: '#1a1a1a',
            borderRadius: '8px',
            boxShadow: '0 4px 12px rgba(212, 175, 55, 0.4)',
            '&:hover': {
              backgroundColor: '#E8C547',
              boxShadow: '0 6px 16px rgba(212, 175, 55, 0.5)',
              transform: 'scale(1.05)',
            },
            transition: 'all 0.3s ease',
          }}
        >
          <ChatIcon sx={{ fontSize: '24px', mr: 1 }} />
          <Typography sx={{ fontWeight: 'bold', fontSize: '16px', textTransform: 'none' }}>
            Chat with ACE
          </Typography>
        </IconButton>
      </Box>
    );
  }

  return (
    <ChatPanel elevation={8}>
      <ChatHeader>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Box
            sx={{
              width: 40,
              height: 40,
              borderRadius: '12px',
              background: `linear-gradient(135deg, ${alpha('#D4AF37', 0.3)} 0%, ${alpha('#0052CC', 0.2)} 100%)`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              border: `2px solid ${alpha('#D4AF37', 0.4)}`,
              boxShadow: `0 4px 12px ${alpha('#D4AF37', 0.2)}`,
            }}
          >
            <SmartToyIcon sx={{ color: '#D4AF37', fontSize: '24px' }} />
          </Box>
          <Box>
            <Typography variant="h6" sx={{ color: '#D4AF37', fontWeight: 'bold', fontSize: '18px', lineHeight: 1.2 }}>
              ACE - AI Assistant
            </Typography>
            <Typography variant="caption" sx={{ color: alpha('#E0E0E0', 0.7), fontSize: '11px' }}>
              Always here to help
            </Typography>
          </Box>
        </Box>
        <IconButton
          onClick={handleClose}
          sx={{
            color: '#999999',
            '&:hover': {
              backgroundColor: alpha('#D4AF37', 0.1),
              color: '#D4AF37',
            },
            transition: 'all 0.2s ease',
          }}
        >
          <CloseIcon />
        </IconButton>
      </ChatHeader>

      <Box sx={{ display: 'flex', flexDirection: 'column', flex: 1, overflow: 'hidden' }}>
        <MessagesContainer ref={messagesContainerRef}>
          {messages.map((msg) => {
            // Skip analyzing messages (they're shown temporarily), but show processing messages
            if (msg.isAnalyzing) return null;
            
            return (
              <ChatMessage
                key={msg.id}
                message={msg.content}
                isUser={msg.type === 'user'}
                source={msg.source}
                confidence={msg.confidence}
                sentiment={msg.sentiment}
                type={msg.messageType === 'disambiguation' ? { options: msg.options, onOptionClick: handleOptionClick } : msg.messageType === 'guardrail' ? 'guardrail' : null}
                agentName={msg.agentName}
                agentTier={msg.agentTier}
                isTyping={msg.isTyping}
                guardrail={msg.guardrail}
              />
            );
          })}

          {isTyping && !escalationStatus && (
            <TypingIndicator>
              <Box
                sx={{
                  width: 24,
                  height: 24,
                  borderRadius: '50%',
                  background: `linear-gradient(135deg, ${alpha('#D4AF37', 0.3)} 0%, ${alpha('#0052CC', 0.2)} 100%)`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  border: `1px solid ${alpha('#D4AF37', 0.4)}`,
                }}
              >
                <SmartToyIcon sx={{ fontSize: '14px', color: '#D4AF37' }} />
              </Box>
              <Typography variant="caption" sx={{ color: '#D4AF37', fontWeight: 'medium' }}>
                {typingMessage}
              </Typography>
            </TypingIndicator>
          )}

          <Box ref={messagesEndRef} />

          {/* Escalation Banner */}
          <Collapse in={escalationStatus !== null}>
            <Alert
              severity="warning"
              sx={{
                mt: 2,
                backgroundColor: alpha('#FF9500', 0.2),
                color: '#FF9500',
                border: `1px solid ${alpha('#FF9500', 0.4)}`,
                borderRadius: '12px',
                '& .MuiAlert-icon': {
                  color: '#FF9500',
                },
                boxShadow: `0 4px 12px ${alpha('#FF9500', 0.2)}`,
              }}
            >
              {escalationStatus?.message || 'Connecting to live agent...'}
            </Alert>
          </Collapse>
        </MessagesContainer>

        <Box
          sx={{
            borderTop: `2px solid ${alpha('#D4AF37', 0.2)}`,
            padding: '16px 20px',
            background: `linear-gradient(180deg, ${alpha('#121212', 1)} 0%, ${alpha('#1a1a1a', 1)} 100%)`,
            position: 'relative',
            '&::before': {
              content: '""',
              position: 'absolute',
              top: 0,
              left: 0,
              right: 0,
              height: '2px',
              background: `linear-gradient(90deg, transparent, ${alpha('#D4AF37', 0.6)}, transparent)`,
            },
          }}
        >
          <ChatInput
            onSend={handleSendMessage}
            disabled={isTyping || escalationStatus?.status === 'escalating'}
          />
          {/* Collapse Button */}
          <Box sx={{ display: 'flex', justifyContent: 'center', mt: 1 }}>
            <IconButton
              onClick={handleToggleCollapse}
              sx={{
                color: '#D4AF37',
                backgroundColor: alpha('#D4AF37', 0.1),
                borderRadius: '8px',
                width: '100%',
                py: 0.5,
                '&:hover': {
                  backgroundColor: alpha('#D4AF37', 0.2),
                  color: '#E8C547',
                },
                transition: 'all 0.2s ease',
              }}
            >
              <ExpandMoreIcon sx={{ fontSize: '24px' }} />
            </IconButton>
          </Box>
        </Box>
      </Box>
    </ChatPanel>
  );
};

export default AIChatPanel;

