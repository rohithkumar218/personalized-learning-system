import { apiRequest } from "./api";

export type Proficiency = "Beginner" | "Moderate" | "Advanced";
export type TopicState = "strong" | "developing" | "needs_practice";

export interface InitialAssessmentStatus {
  status: "not_started" | "in_progress" | "completed";
  title: string;
  instructions: string;
  question_count: number;
  duration_seconds: number;
  beginner_max_percent: number;
  moderate_max_percent: number;
  session_id: string | null;
  result_id: number | null;
}

export interface AssessmentStart {
  status: "in_progress" | "completed";
  session_id: string | null;
  result_id: number | null;
  started_at: string | null;
  expires_at: string | null;
  question_count: number;
  duration_seconds: number;
}

export interface AssessmentQuestion {
  id: number;
  question_text: string;
  options: string[];
  topic_slug: string;
  topic_name: string;
  difficulty: "easy" | "medium" | "difficult";
  marks: number;
}

export interface AssessmentSession {
  status: "in_progress" | "completed";
  session_id: string;
  started_at: string;
  expires_at: string;
  question_count: number;
  duration_seconds: number;
  questions: AssessmentQuestion[];
  saved_answers: Record<string, number | null>;
  result_id: number | null;
}

export interface TopicPerformance {
  topic_slug: string;
  topic_name: string;
  total_questions: number;
  attempted_questions: number;
  correct_answers: number;
  total_marks: number;
  earned_marks: number;
  score_percent: number;
  performance: TopicState;
}

export interface AssessmentResult {
  id: number;
  session_id: string;
  total_questions: number;
  attempted_questions: number;
  correct_answers: number;
  incorrect_answers: number;
  unanswered_questions: number;
  total_marks: number;
  earned_marks: number;
  score_percent: number;
  proficiency_level: Proficiency;
  recommendation: string;
  auto_submitted: boolean;
  submitted_at: string;
  topic_performance: TopicPerformance[];
  strong_topics: string[];
  weak_topics: string[];
}

export async function getStudentLandingPath(): Promise<string> {
  const assessment = await apiRequest<InitialAssessmentStatus>("/assessments/initial/status");
  return assessment.status === "completed" ? "/dashboard" : "/assessment/initial";
}
