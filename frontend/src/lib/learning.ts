import { apiRequest } from "./api";
import type { LearningDifficulty, LearningItemStatus, TopicClassification } from "./adaptive";

export interface LessonCatalogItem {
  slug: string;
  title: string;
  summary: string;
  difficulty: LearningDifficulty;
  estimated_minutes: number;
}

export interface TopicCatalog {
  slug: string;
  name: string;
  description: string;
  lessons: LessonCatalogItem[];
}

export interface CourseCatalog {
  slug: string;
  title: string;
  summary: string;
  level_range: string;
  estimated_minutes: number;
  topics: TopicCatalog[];
}

export interface CourseLesson extends LessonCatalogItem {
  status: LearningItemStatus;
  is_locked: boolean;
  lock_reason: string | null;
  is_bookmarked: boolean;
  reading_progress_percent: number;
}

export interface CourseTopic {
  slug: string;
  name: string;
  description: string;
  score_percent: number | null;
  classification: TopicClassification | null;
  recommended_difficulty: LearningDifficulty | null;
  recommendation_reason: string | null;
  lessons: CourseLesson[];
}

export interface LearningCourse {
  slug: string;
  title: string;
  summary: string;
  level_range: string;
  estimated_minutes: number;
  completed_lessons: number;
  total_lessons: number;
  progress_percent: number;
  topics: CourseTopic[];
}

export interface LessonSection {
  slug: string;
  title: string;
  section_type: "text" | "code";
  body: string;
  code: string | null;
  sort_order: number;
}

export interface ExerciseAttempt {
  id: number;
  selected_option_index: number;
  is_correct: boolean;
  feedback: string;
  attempted_at: string;
}

export interface LessonExercise {
  slug: string;
  prompt: string;
  options: string[];
  exercise_type: "multiple_choice";
  latest_attempt: ExerciseAttempt | null;
}

export interface LearningLesson {
  slug: string;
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
  prerequisites: string[];
  sections: LessonSection[];
  exercise: LessonExercise;
  is_bookmarked: boolean;
  learning_status: "not_started" | "in_progress" | "completed";
  reading_progress_percent: number;
  last_section_slug: string | null;
}

export interface LessonBookmark {
  lesson_slug: string;
  lesson_title: string;
  topic_name: string;
  created_at: string;
}

export interface TopicAssessmentRecommendation {
  topic_slug: string;
  topic_name: string;
  difficulty: LearningDifficulty;
  latest_score_percent: number | null;
  attempt_count: number;
  reason: string;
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

export interface TopicAssessmentStart {
  status: "in_progress";
  attempt_id: string;
  attempt_number: number;
  topic_slug: string;
  topic_name: string;
  title: string;
  difficulty: LearningDifficulty;
  started_at: string;
  expires_at: string;
  duration_seconds: number;
  questions: AssessmentQuestion[];
  saved_answers: Record<number, number | null>;
}

export interface TopicAssessmentReviewQuestion extends AssessmentQuestion {
  selected_option_index: number | null;
  correct_option_index: number;
  is_correct: boolean;
  explanation: string;
}

export interface TopicAssessmentResult {
  attempt_id: string;
  attempt_number: number;
  topic_slug: string;
  topic_name: string;
  difficulty: LearningDifficulty;
  status: "submitted" | "expired";
  total_questions: number;
  attempted_questions: number;
  correct_answers: number;
  score_percent: number;
  passed: boolean;
  auto_submitted: boolean;
  submitted_at: string;
  updated_proficiency: TopicClassification;
  adaptive_path_version: number | null;
  questions: TopicAssessmentReviewQuestion[];
}

export interface TopicAssessmentAttemptState {
  status: "in_progress" | "submitted" | "expired";
  attempt_id: string;
  attempt_number: number;
  topic_slug: string;
  topic_name: string;
  title: string;
  difficulty: LearningDifficulty;
  started_at: string;
  expires_at: string;
  duration_seconds: number;
  questions: AssessmentQuestion[];
  saved_answers: Record<number, number | null>;
  result: TopicAssessmentResult | null;
}

export interface LearningProgress {
  summary: {
    completed_lessons: number;
    total_lessons: number;
    progress_percent: number;
    bookmarked_lessons: number;
    completed_topic_assessments: number;
  };
  bookmarks: LessonBookmark[];
  recent_topic_assessments: TopicAssessmentResult[];
}

export function fetchCourseCatalog(): Promise<CourseCatalog[]> {
  return apiRequest<CourseCatalog[]>("/learning/catalog");
}

export function fetchLearningCourse(courseSlug: string): Promise<LearningCourse> {
  return apiRequest<LearningCourse>(`/learning/courses/${encodeURIComponent(courseSlug)}`);
}

export function fetchLearningLesson(lessonSlug: string): Promise<LearningLesson> {
  return apiRequest<LearningLesson>(`/learning/lessons/${encodeURIComponent(lessonSlug)}`);
}

export function fetchLearningProgress(): Promise<LearningProgress> {
  return apiRequest<LearningProgress>("/learning/progress");
}

export function fetchTopicAssessmentAttempt(attemptId: string): Promise<TopicAssessmentAttemptState> {
  return apiRequest<TopicAssessmentAttemptState>(
    `/learning/assessment-attempts/${encodeURIComponent(attemptId)}`,
  );
}

export function fetchTopicAssessmentResult(attemptId: string): Promise<TopicAssessmentResult> {
  return apiRequest<TopicAssessmentResult>(
    `/learning/assessment-attempts/${encodeURIComponent(attemptId)}/result`,
  );
}
