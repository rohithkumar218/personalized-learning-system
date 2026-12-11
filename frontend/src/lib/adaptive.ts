import { apiRequest } from "./api";

export type TopicClassification =
  | "needs_improvement"
  | "developing"
  | "proficient"
  | "strong";

export type LearningDifficulty = "beginner" | "intermediate" | "advanced";
export type LearningItemStatus =
  | "locked"
  | "recommended"
  | "upcoming"
  | "in_progress"
  | "completed";

export interface TopicRecommendation {
  topic_slug: string;
  topic_name: string;
  score_percent: number | null;
  classification: TopicClassification;
  recommended_difficulty: LearningDifficulty;
  priority: number;
  repeated_poor_attempts: number;
  recommended_lesson_count: number;
  is_recommended: boolean;
  needs_revision: boolean;
  ready_for_advancement: boolean;
  reason: string;
}

export interface LearningPathItem {
  id: number;
  position: number;
  lesson_slug: string;
  title: string;
  topic_slug: string;
  topic_name: string;
  summary: string;
  content: string;
  difficulty: LearningDifficulty;
  estimated_minutes: number;
  learning_objectives: string[];
  practice_exercises: string[];
  assessment_recommendation: string;
  prerequisite_slugs: string[];
  status: LearningItemStatus;
  is_locked: boolean;
  lock_reason: string | null;
  recommendation_reason: string;
}

export interface LearningPath {
  id: number;
  version: number;
  source_result_id: number;
  generated_at: string;
  overall_proficiency_level: "Beginner" | "Moderate" | "Advanced";
  completed_lessons: number;
  total_lessons: number;
  overall_progress_percent: number;
  strong_topics: string[];
  weak_topics: string[];
  topic_recommendations: TopicRecommendation[];
  items: LearningPathItem[];
}

export interface LearnerTopicProficiency {
  topic_slug: string;
  topic_name: string;
  score_percent: number | null;
  classification: TopicClassification;
  recommended_difficulty: LearningDifficulty;
  repeated_poor_attempts: number;
  needs_revision: boolean;
  ready_for_advancement: boolean;
  explanation: string;
}

export interface LearnerProficiency {
  overall_proficiency_level: "Beginner" | "Moderate" | "Advanced";
  latest_result_id: number;
  topics: LearnerTopicProficiency[];
}

export async function fetchCurrentLearningPath(): Promise<LearningPath> {
  return apiRequest<LearningPath>("/adaptive/paths/current");
}
