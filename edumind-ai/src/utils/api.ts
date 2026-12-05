/**
 * EduMind AI - Unified API Utilities
 * Communicates directly with the FastAPI backend using JWT Bearer authentication.
 * Never fabricates silent mock success responses on backend failure.
 */

const RAW_API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api/v1';
const API_BASE_URL = RAW_API_BASE_URL.replace(/\/+$/, '');
export const WS_BASE_URL = (process.env.NEXT_PUBLIC_WS_BASE_URL || 'ws://localhost:8000/ws/tutor').replace(/\/+$/, '');
const BACKEND_ROOT_URL = API_BASE_URL.replace(/\/api\/v1$/, '');

const TOKEN_STORAGE_KEY = 'edumind_auth_token';

export function getAuthToken(): string | null {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setAuthToken(token: string | null): void {
  if (typeof window === 'undefined') return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const token = getAuthToken();
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function parseError(response: Response): Promise<never> {
  let detail = '';
  try {
    const body = await response.json();
    if (body?.detail) {
      detail = Array.isArray(body.detail)
        ? body.detail.map((d: any) => d?.msg || String(d)).join(', ')
        : String(body.detail);
    }
  } catch {
    // Non-JSON response body
  }

  if (detail) {
    throw new Error(detail);
  }

  switch (response.status) {
    case 400:
      throw new Error('Please check the information entered.');
    case 401:
      throw new Error('Incorrect email or password.');
    case 403:
      throw new Error('You do not have permission to perform this action.');
    case 404:
      throw new Error('Requested service endpoint was not found.');
    case 422:
      throw new Error('Please check the information entered.');
    case 429:
      throw new Error('Too many requests. Please wait a moment and try again.');
    default:
      if (response.status >= 500) {
        throw new Error('EduMind AI server encountered an error. Please try again shortly.');
      }
      throw new Error(`Request failed (status ${response.status}).`);
  }
}

async function safeFetch(url: string, init: RequestInit): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 15000);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (err: any) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out. Please check your connection and try again.');
    }
    throw new Error('Unable to connect to EduMind AI servers. Please try again shortly.');
  } finally {
    clearTimeout(timeoutId);
  }
}

export async function checkBackendHealth(): Promise<{ ok: boolean; status: string }> {
  try {
    const response = await safeFetch(`${BACKEND_ROOT_URL}/health`, { method: 'GET' });
    if (!response.ok) return { ok: false, status: `unhealthy (${response.status})` };
    const data = await response.json();
    return { ok: data?.status === 'ok', status: String(data?.status || 'ok') };
  } catch {
    return { ok: false, status: 'unreachable' };
  }
}

async function postForm(endpoint: string, formData: Record<string, string | Blob>) {
  const data = new FormData();
  for (const [key, value] of Object.entries(formData)) {
    data.append(key, value);
  }
  const response = await safeFetch(`${API_BASE_URL}${endpoint}`, {
    method: 'POST',
    headers: authHeaders(),
    body: data,
  });
  if (!response.ok) await parseError(response);
  return response.json();
}

async function postJson(endpoint: string, body: Record<string, any>) {
  const response = await safeFetch(`${API_BASE_URL}${endpoint}`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(body),
  });
  if (!response.ok) await parseError(response);
  return response.json();
}

async function getJson(endpoint: string) {
  const response = await safeFetch(`${API_BASE_URL}${endpoint}`, {
    headers: authHeaders(),
  });
  if (!response.ok) await parseError(response);
  return response.json();
}

export const api = {
  async registerStudent(
    name: string,
    goal: string,
    lang: string,
    style: string,
    email = '',
    password = ''
  ): Promise<any> {
    const result = await postJson('/auth/register', {
      name,
      phone_number: email.trim() ? null : `${Math.floor(1000000000 + Math.random() * 9000000000)}`,
      email: email.trim() || null,
      password: password.trim() || null,
      learning_goal: goal,
      preferred_language: lang,
      learning_style: style,
    });
    if (result?.access_token) {
      setAuthToken(result.access_token);
    }
    return result;
  },

  async loginStudent(identifier: string, password = ''): Promise<any> {
    const result = await postJson('/auth/login', {
      identifier,
      password: password.trim() || null,
    });
    if (result?.access_token) {
      setAuthToken(result.access_token);
    }
    return result;
  },

  async getMe(): Promise<any> {
    return await getJson('/auth/me');
  },

  async getProfile(): Promise<any> {
    return await getJson('/auth/profile');
  },

  async updateProfile(payload: Record<string, any>): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/auth/profile`, {
      method: 'PUT',
      headers: authHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(payload),
    });
    if (!response.ok) await parseError(response);
    return response.json();
  },

  async getOnboardingStatus(): Promise<{
    student_id: number;
    onboarding_completed: boolean;
    missing_fields: string[];
  }> {
    return await getJson('/auth/onboarding/status');
  },

  async completeOnboarding(payload: {
    full_name: string;
    profile_picture?: string | null;
    age_range?: string | null;
    education_level: string;
    institution_name?: string | null;
    class_level: string;
    academic_year: string;
    primary_subjects: string[];
    learning_style: string;
    preferred_language: string;
    daily_study_availability: string;
    session_duration: string;
    learning_goals: string[];
  }): Promise<any> {
    return await postJson('/auth/onboarding/complete', payload);
  },

  async askTutor(studentId: number, messageText: string): Promise<any> {
    return await postForm('/tutor/chat', {
      student_id: String(studentId),
      message_text: messageText,
    });
  },

  async uploadNotebook(studentId: number, file: File): Promise<any> {
    return await postForm('/tutor/upload-notebook', {
      student_id: String(studentId),
      notebook_photo: file,
    });
  },

  async getQuizQuestion(chapter: string, difficulty = 'medium', studentId?: number): Promise<any> {
    const params = new URLSearchParams({ chapter, difficulty });
    if (studentId) {
      params.set('student_id', String(studentId));
    }
    return await getJson(`/quiz/generate?${params.toString()}`);
  },

  async recordCognitiveAttempt(payload: {
    student_id: number;
    question_id?: number;
    selected_option?: number;
    subject: string;
    concept: string;
    is_correct: boolean;
    confidence: number;
    response_time_seconds: number;
    difficulty: 'easy' | 'medium' | 'hard';
    misconception_tag?: string;
    question_text?: string;
    expected_answer?: string;
    student_answer?: string;
  }): Promise<any> {
    return await postJson('/cognitive/attempt', payload);
  },

  async submitQuizScore(
    studentId: number,
    subject: string,
    chapter: string,
    score: number
  ): Promise<any> {
    return await postJson(
      `/quiz/submit?student_id=${studentId}&subject=${encodeURIComponent(subject)}&chapter=${encodeURIComponent(chapter)}&score=${score}`,
      {}
    );
  },

  async getSpacedCards(studentId: number): Promise<any[]> {
    return await getJson(`/quiz/spaced-cards/${studentId}`);
  },

  async reviewSpacedCard(cardId: number, knowIt: boolean): Promise<any> {
    return await postJson(`/quiz/spaced-cards/review?card_id=${cardId}&know_it=${knowIt}`, {});
  },

  async getStudyTasks(studentId: number): Promise<any[]> {
    return await getJson(`/planner/tasks/${studentId}`);
  },

  async createStudyTask(
    studentId: number,
    title: string,
    subject: string,
    priority: 'high' | 'medium' | 'low'
  ): Promise<any> {
    return await postJson(`/planner/tasks?student_id=${studentId}`, {
      title,
      subject,
      priority,
    });
  },

  async toggleStudyTask(taskId: number): Promise<any> {
    return await postJson(`/planner/tasks/${taskId}/toggle`, {});
  },

  async getStudentAnalytics(studentId: number): Promise<any> {
    return await getJson(`/analytics/student/${studentId}`);
  },

  async getMotivationNudge(studentId: number): Promise<any> {
    return await getJson(`/analytics/motivation/${studentId}`);
  },

  async getWeaknessHeatmap(studentId: number): Promise<any> {
    return await getJson(`/analytics/heatmap/${studentId}`);
  },

  async getLeaderboard(): Promise<any> {
    return await getJson('/analytics/leaderboard');
  },

  async getStudentMastery(studentId: number): Promise<any> {
    return await getJson(`/cognitive/mastery/${studentId}`);
  },

  async getStudentMisconceptions(studentId: number): Promise<any> {
    return await getJson(`/cognitive/misconceptions/${studentId}`);
  },

  async getNextBestAction(studentId: number): Promise<any> {
    return await getJson(`/cognitive/next-action/${studentId}`);
  },
};
