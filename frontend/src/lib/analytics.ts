import { apiRequest } from "./api";

export interface AnalyticsSummary {
  overall_progress_percent: number;
  lessons_completed: number;
  lessons_total: number;
  topic_assessments_completed: number;
  average_assessment_score: number | null;
  total_xp: number;
  current_streak: number;
  longest_streak: number;
  time_spent_minutes: number | null;
  topics_completed: number;
  topics_in_progress: number;
  topics_total: number;
}

export interface TopicAnalytics {
  topic_slug: string;
  topic_name: string;
  current_proficiency: "Needs Improvement" | "Developing" | "Proficient" | "Strong";
  recommended_difficulty: "beginner" | "intermediate" | "advanced";
  latest_assessment_score: number | null;
  status: string;
  trend: "improving" | "declining" | "steady" | "insufficient_data";
  explanation: string;
  completed_lessons: number;
  total_lessons: number;
  in_progress_lessons: number;
  assessment_attempts: number[];
}

export interface AssessmentHistory {
  id: string;
  kind: "initial" | "topic";
  title: string;
  topic_name: string | null;
  score_percent: number;
  submitted_at: string;
}

export interface WeeklyActivity {
  date: string;
  lessons_completed: number;
  assessments_completed: number;
  xp_earned: number;
  activity_count: number;
}

export interface XPHistory {
  date: string;
  xp_earned: number;
  description: string;
}

export interface InsightRecommendation {
  code: string;
  title: string;
  description: string;
  lesson_slug: string | null;
  topic_slug: string | null;
}

export interface PersonalInsights {
  strong_topics: string[];
  weak_topics: string[];
  improving_topics: string[];
  declining_topics: string[];
  incomplete_lessons: string[];
  recommendations: InsightRecommendation[];
}

export interface ActivityTimeline {
  event_id: string;
  event_type: string;
  title: string;
  description: string;
  occurred_at: string;
}

export function fetchAnalyticsSummary(): Promise<AnalyticsSummary> {
  return apiRequest<AnalyticsSummary>("/analytics/summary");
}

export function fetchTopicAnalytics(): Promise<TopicAnalytics[]> {
  return apiRequest<TopicAnalytics[]>("/analytics/topics");
}

export function fetchAssessmentHistory(): Promise<AssessmentHistory[]> {
  return apiRequest<AssessmentHistory[]>("/analytics/assessments?limit=20");
}

export function fetchWeeklyActivity(days = 56): Promise<WeeklyActivity[]> {
  return apiRequest<WeeklyActivity[]>(`/analytics/weekly?days=${days}`);
}

export function fetchXPHistory(): Promise<XPHistory[]> {
  return apiRequest<XPHistory[]>("/analytics/xp?limit=30");
}

export function fetchActivityTimeline(): Promise<ActivityTimeline[]> {
  return apiRequest<ActivityTimeline[]>("/analytics/timeline?limit=30");
}

export function fetchPersonalInsights(): Promise<PersonalInsights> {
  return apiRequest<PersonalInsights>("/analytics/insights");
}
