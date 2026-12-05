import { getAuthToken } from '@/utils/api';
import type {
  CognitiveProfile,
  ConceptMasteryItem,
  MisconceptionReport,
  NextBestActionReport,
  PlannerRecommendationsReport,
  RetentionReport,
} from '@/types/cognitive';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api/v1';

async function fetchCognitiveJson<T>(endpoint: string): Promise<T> {
  const token = getAuthToken();
  const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
  const response = await fetch(`${API_BASE_URL}${endpoint}`, { headers });
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const cognitiveApi = {
  fetchCognitiveProfile(studentId: number): Promise<CognitiveProfile> {
    return fetchCognitiveJson<CognitiveProfile>(`/cognitive/profile/${studentId}`);
  },

  fetchConceptMastery(studentId: number): Promise<ConceptMasteryItem[]> {
    return fetchCognitiveJson<ConceptMasteryItem[]>(`/cognitive/mastery/${studentId}`);
  },

  fetchMisconceptions(studentId: number): Promise<MisconceptionReport> {
    return fetchCognitiveJson<MisconceptionReport>(`/cognitive/misconceptions/${studentId}`);
  },

  fetchRetentionForecast(studentId: number): Promise<RetentionReport> {
    return fetchCognitiveJson<RetentionReport>(`/cognitive/retention/${studentId}`);
  },

  fetchNextBestAction(studentId: number): Promise<NextBestActionReport> {
    return fetchCognitiveJson<NextBestActionReport>(`/cognitive/next-action/${studentId}`);
  },

  fetchPlannerRecommendations(studentId: number): Promise<PlannerRecommendationsReport> {
    return fetchCognitiveJson<PlannerRecommendationsReport>(`/planner/recommendations/${studentId}`);
  },

  async fetchAllCognitiveData(studentId: number): Promise<{
    profile: CognitiveProfile;
    misconceptions: MisconceptionReport;
    retention: RetentionReport;
    nextAction: NextBestActionReport;
  }> {
    const [profile, misconceptions, retention, nextAction] = await Promise.all([
      this.fetchCognitiveProfile(studentId),
      this.fetchMisconceptions(studentId),
      this.fetchRetentionForecast(studentId),
      this.fetchNextBestAction(studentId),
    ]);
    return { profile, misconceptions, retention, nextAction };
  },
};
