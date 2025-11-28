/**
 * API service for communicating with the backend
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

/**
 * Generate a session ID (or retrieve from localStorage)
 */
export const getSessionId = () => {
  let sessionId = localStorage.getItem('helpdesk_session_id');
  if (!sessionId) {
    sessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    localStorage.setItem('helpdesk_session_id', sessionId);
  }
  return sessionId;
};

/**
 * Make API request with error handling
 */
const apiRequest = async (endpoint, options = {}) => {
  const url = `${API_BASE_URL}${endpoint}`;
  const config = {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  };

  try {
    const response = await fetch(url, config);
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: response.statusText }));
      throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error(`API request failed: ${endpoint}`, error);
    throw error;
  }
};

/**
 * Chat API
 */
export const chatAPI = {
  /**
   * Send a chat message to the AI Help Desk
   * @param {string} message - User message
   * @param {string} userRole - User role (e.g., 'trainee', 'instructor')
   * @param {object} context - Additional context
   * @returns {Promise<object>} Chat response
   */
  sendMessage: async (message, userRole = 'trainee', context = {}) => {
    const sessionId = getSessionId();
    return apiRequest('/api/chat', {
      method: 'POST',
      body: JSON.stringify({
        sessionId,
        message,
        userRole,
        context,
      }),
    });
  },
};

/**
 * Ticket API
 */
export const ticketAPI = {
  /**
   * Create a new support ticket
   * @param {object} ticketData - Ticket data
   * @returns {Promise<object>} Created ticket
   */
  createTicket: async (ticketData) => {
    const sessionId = getSessionId();
    return apiRequest('/api/tickets', {
      method: 'POST',
      body: JSON.stringify({
        sessionId,
        summary: ticketData.summary || ticketData.title,
        description: ticketData.description || ticketData.content,
        userRole: ticketData.userRole || 'trainee',
        tier: ticketData.tier || 'TIER_0',
        severity: ticketData.severity || 'MEDIUM',
        context: ticketData.context || {},
      }),
    });
  },

  /**
   * Get a ticket by ID
   * @param {string} ticketId - Ticket ID
   * @returns {Promise<object>} Ticket data
   */
  getTicket: async (ticketId) => {
    return apiRequest(`/api/tickets/${ticketId}`);
  },

  /**
   * List tickets with optional filters
   * @param {object} filters - Filter options
   * @returns {Promise<Array>} List of tickets
   */
  listTickets: async (filters = {}) => {
    const params = new URLSearchParams();
    if (filters.status) params.append('status', filters.status);
    if (filters.tier) params.append('tier', filters.tier);
    if (filters.limit) params.append('limit', filters.limit.toString());
    
    const queryString = params.toString();
    return apiRequest(`/api/tickets${queryString ? `?${queryString}` : ''}`);
  },
};

/**
 * Metrics API
 */
export const metricsAPI = {
  /**
   * Get summary metrics
   * @returns {Promise<object>} Summary metrics data
   */
  getSummary: async () => {
    return apiRequest('/api/metrics/summary');
  },

  /**
   * Get trend data
   * @param {number} days - Number of days to get trends for (default: 30)
   * @returns {Promise<object>} Trends data
   */
  getTrends: async (days = 30) => {
    return apiRequest(`/api/metrics/trends?days=${days}`);
  },
};

/**
 * Health check
 */
export const healthCheck = async () => {
  try {
    return await apiRequest('/health');
  } catch (error) {
    return { status: 'unhealthy', error: error.message };
  }
};

