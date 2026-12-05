export type ResponseSource = 'LIVE_AI' | 'RULE_BASED' | 'DEMO_FALLBACK';

export interface ConceptMasteryItem {
  id: number;
  student_id: number;
  concept: string;
  mastery_score: number;
  attempt_count: number;
  correct_count: number;
  confidence_score: number;
  last_attempt_at: string | null;
  updated_at: string;
}

export interface EvidenceSufficiency {
  sufficient: boolean;
  attempt_count: number;
  minimum_required: number;
  status: 'none' | 'insufficient' | 'sufficient';
}

export interface MisconceptionSummary {
  tag: string;
  count: number;
}

export interface CognitiveProfile {
  student_id: number;
  total_attempts: number;
  overall_mastery: number;
  overall_accuracy: number;
  average_confidence: number;
  calibration_error: number;
  calibration_bias: number;
  calibration_status: 'insufficient_evidence' | 'overconfident' | 'underconfident' | 'calibrated';
  evidence_sufficiency: EvidenceSufficiency;
  strengths: string[];
  developing: string[];
  weaknesses: string[];
  insufficient_evidence_concepts: string[];
  top_misconceptions: MisconceptionSummary[];
  concepts: ConceptMasteryItem[];
}

export interface MisconceptionExplanation {
  simple_explanation: string;
  step_by_step_correction: string[];
  prerequisite_concept: string;
  verification_question: string;
}

export interface MisconceptionItem {
  concept: string;
  subject: string;
  suspected_misconception: string;
  evidence_count: number;
  total_attempts: number;
  evidence_sufficient: boolean;
  example_incorrect_response: string;
  confidence_patterns: string[];
  severity: 'high' | 'medium' | 'low';
  priority: number;
  prerequisite_gap: string;
  recommended_corrective_action: string;
  verification_question_requirement: string;
  analysis_source: 'LIVE_AI' | 'RULE_BASED';
  explanation: MisconceptionExplanation;
}

export interface ConfidencePatternsSummary {
  high_confidence_incorrect_count: number;
  low_confidence_correct_count: number;
  concepts_with_repeated_errors: string[];
}

export interface MisconceptionReport {
  student_id: number;
  total_attempts_analyzed: number;
  total_incorrect_attempts: number;
  overall_status: 'misconceptions_detected' | 'insufficient_evidence' | 'no_misconceptions_detected';
  confidence_patterns_summary: ConfidencePatternsSummary;
  misconceptions: MisconceptionItem[];
}

export interface RetentionConceptItem {
  concept: string;
  subject: string;
  retention_estimate: number | null;
  memory_stability: number | null;
  last_reviewed: string | null;
  next_review: string | null;
  recommended_interval_label: string | null;
  review_priority: 'high' | 'medium' | 'low' | 'insufficient_history';
  evidence_count: number;
}

export interface RetentionReport {
  student_id: number;
  estimate_disclaimer: string;
  overall_status: 'active' | 'insufficient_history';
  high_priority_concepts: string[];
  concepts: RetentionConceptItem[];
}

export type NextActionType =
  | 'misconception_correction'
  | 'prerequisite_learning'
  | 'conceptual_clarification'
  | 'immediate_revision'
  | 'foundational_teaching'
  | 'confidence_reinforcement'
  | 'advance_difficulty'
  | 'diagnostic_baseline';

export interface NextBestActionItem {
  action_type: NextActionType;
  concept: string;
  priority: number;
  reason: string;
  recommended_activity: string;
  expected_learning_outcome: string;
  verification_required: boolean;
}

export interface NextBestActionReport {
  student_id: number;
  response_source: ResponseSource;
  primary_action: NextBestActionItem;
  recommendations: NextBestActionItem[];
  ai_summary: string;
}

export interface PlannerRecommendationsReport {
  student_id: number;
  response_source: ResponseSource;
  ai_summary: string;
  primary_action: NextBestActionItem;
  recommended_actions: NextBestActionItem[];
  existing_tasks_preserved: number;
}
