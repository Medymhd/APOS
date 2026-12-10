/**
 * APOS API Client
 * TypeScript client for interacting with the APOS backend
 */

const API_BASE_URL = 'http://localhost:8000';
const ACCESS_TOKEN_STORAGE_KEY = 'apos_access_token';
const REFRESH_TOKEN_STORAGE_KEY = 'apos_refresh_token';

interface FetchOptions extends RequestInit {
  skipAuth?: boolean;
  retryAuth?: boolean;
}

export class APOSClient {
  private baseUrl: string;
  private accessToken: string | null = null;
  private refreshTokenValue: string | null = null;
  private refreshPromise: Promise<boolean> | null = null;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
    this.hydrateTokens();
  }

  setAccessToken(token: string | null) {
    this.setTokens(token, this.refreshTokenValue);
  }

  setTokens(accessToken: string | null, refreshToken: string | null) {
    this.accessToken = accessToken;
    this.refreshTokenValue = refreshToken;
    this.persistTokens(accessToken, refreshToken);
  }

  private hydrateTokens() {
    if (typeof window === 'undefined') return;
    const accessToken = window.localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
    const refreshToken = window.localStorage.getItem(REFRESH_TOKEN_STORAGE_KEY);
    if (accessToken) this.accessToken = accessToken;
    if (refreshToken) this.refreshTokenValue = refreshToken;
  }

  private persistTokens(accessToken: string | null, refreshToken: string | null) {
    if (typeof window === 'undefined') return;
    if (accessToken) {
      window.localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, accessToken);
    } else {
      window.localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
    }
    if (refreshToken) {
      window.localStorage.setItem(REFRESH_TOKEN_STORAGE_KEY, refreshToken);
    } else {
      window.localStorage.removeItem(REFRESH_TOKEN_STORAGE_KEY);
    }
  }

  private async tryRefreshToken() {
    if (this.refreshPromise) return this.refreshPromise;
    if (!this.refreshTokenValue) return false;
    this.refreshPromise = this.refreshToken(this.refreshTokenValue)
      .then(() => true)
      .catch(() => false)
      .finally(() => {
        this.refreshPromise = null;
      });
    return this.refreshPromise;
  }

  private async fetch<T>(
    endpoint: string,
    options: FetchOptions = {}
  ): Promise<T> {
    const { skipAuth = false, retryAuth = true, ...fetchOptions } = options;
    if (!skipAuth && !this.accessToken) {
      this.hydrateTokens();
    }

    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    };

    if (!skipAuth && this.accessToken) {
      (headers as Record<string, string>)['Authorization'] = `Bearer ${this.accessToken}`;
    }

    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...fetchOptions,
      headers,
    });

    if (response.status === 401 && !skipAuth && retryAuth && this.refreshTokenValue) {
      const refreshed = await this.tryRefreshToken();
      if (refreshed) {
        return this.fetch<T>(endpoint, { ...options, retryAuth: false });
      }
      this.setTokens(null, null);
    }

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return response.json();
  }

  // Auth endpoints
  async register(data: { email: string; password: string; username: string }) {
    return this.fetch<{ user_id: string; email: string }>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
      skipAuth: true,
    });
  }

  async login(email: string, password: string) {
    const response = await this.fetch<{
      access_token: string;
      refresh_token: string;
      token_type: string;
      expires_in: number;
    }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
      skipAuth: true,
    });

    this.setTokens(response.access_token, response.refresh_token);
    return response;
  }

  async refreshToken(refreshToken: string) {
    const response = await this.fetch<{
      access_token: string;
      refresh_token: string;
      expires_in: number;
    }>('/api/v1/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
      skipAuth: true,
    });

    this.setTokens(response.access_token, response.refresh_token);
    return response;
  }

  async logout() {
    this.setTokens(null, null);
  }

  // Persona endpoints
  async getPersonas() {
    return this.fetch<{ personas: any[]; total: number }>('/api/v1/personas');
  }

  async getPersona(id: string) {
    return this.fetch<any>(`/api/v1/personas/${id}`);
  }

  async createPersona(data: {
    name: string;
    description: string;
    personality_traits: string[];
    conversation_style: string;
    lora_model?: string;
    voice_clone_id?: string;
  }) {
    return this.fetch<any>('/api/v1/personas', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getPersonaPerformance(id: string) {
    return this.fetch<any>(`/api/v1/personas/${id}/performance`);
  }

  // Swarm endpoints
  async initiateDebate(decision: string, context?: any, threshold?: number) {
    return this.fetch<any>('/api/v1/swarm/debate', {
      method: 'POST',
      body: JSON.stringify({ decision, context, threshold }),
    });
  }

  // A2A endpoints
  async discoverAgents(skill: string, priority?: string, budget?: number) {
    return this.fetch<any>('/api/v1/a2a/discover', {
      method: 'POST',
      body: JSON.stringify({ skill, priority, budget }),
    });
  }

  async hireAgent(agentId: string, taskDescription: string, budget: number) {
    return this.fetch<any>('/api/v1/a2a/hire', {
      method: 'POST',
      body: JSON.stringify({
        agent_id: agentId,
        task_description: taskDescription,
        budget,
      }),
    });
  }

  // Media endpoints
  async generateMedia(data: {
    prompt: string;
    persona_id: string;
    style?: string;
    lora_model?: string;
    width?: number;
    height?: number;
  }) {
    return this.fetch<any>('/api/v1/media/generate', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getMediaStatus(mediaId: string) {
    return this.fetch<any>(`/api/v1/media/generate/${mediaId}`);
  }

  // Monetization endpoints
  async getRevenue(startDate?: string, endDate?: string) {
    const params = new URLSearchParams();
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    
    return this.fetch<any>(`/api/v1/monetization/revenue?${params}`);
  }

  async getWhales() {
    return this.fetch<any>('/api/v1/monetization/whales');
  }

  // Platform endpoints
  async getPlatformStatus() {
    return this.fetch<any>('/api/v1/platforms/status');
  }

  async getTrendingTopics(platform: string = 'tiktok') {
    return this.fetch<any>(`/api/v1/platforms/trends?platform=${platform}`);
  }
}

// Export singleton instance
export const api = new APOSClient();

