import { apiRequest } from "./api";

export interface LessonFeedback {
  id: number;
  lesson_id: number;
  lesson_slug: string;
  lesson_title: string;
  rating: number;
  clarity_rating: number;
  difficulty_rating: number;
  helpful: boolean;
  comments: string | null;
  moderation_status: "visible" | "pending" | "hidden";
  created_at: string;
  updated_at: string;
}

export interface CourseFeedback {
  id: number;
  course_id: number;
  course_slug: string;
  course_title: string;
  overall_rating: number;
  content_quality: number;
  learning_experience: number;
  difficulty_level: number;
  suggestions: string | null;
  comments: string | null;
  moderation_status: "visible" | "pending" | "hidden";
  created_at: string;
  updated_at: string;
}

export interface AssessmentFeedback {
  id: number;
  attempt_id: string;
  topic_slug: string;
  topic_name: string;
  difficulty_rating: number;
  question_clarity: number;
  time_limit_suitability: number;
  experience_rating: number;
  comments: string | null;
  moderation_status: "visible" | "pending" | "hidden";
  created_at: string;
  updated_at: string;
}

export interface PlatformFeedback {
  id: number;
  overall_satisfaction: number;
  interface_usability: number;
  chat_experience: number;
  personalized_learning: number;
  gamification_experience: number;
  suggestions: string | null;
  moderation_status: "visible" | "pending" | "hidden";
  created_at: string;
  updated_at: string;
}

export interface FeedbackHistory {
  category: "lesson" | "course" | "assessment" | "platform";
  id: number;
  resource: string;
  summary: string;
  moderation_status: "visible" | "pending" | "hidden";
  created_at: string;
  updated_at: string;
}

export interface FeedbackAggregates {
  total_submissions: number;
  lesson_feedback_count: number;
  course_feedback_count: number;
  assessment_feedback_count: number;
  platform_feedback_count: number;
  average_lesson_rating: number | null;
  average_course_rating: number | null;
  average_assessment_rating: number | null;
}

export function fetchLessonFeedback(lessonSlug: string): Promise<LessonFeedback | null> {
  return apiRequest<LessonFeedback | null>(`/feedback/lesson/${encodeURIComponent(lessonSlug)}`);
}

export function submitLessonFeedback(lessonSlug: string, payload: Omit<LessonFeedback, "id" | "lesson_id" | "lesson_slug" | "lesson_title" | "moderation_status" | "created_at" | "updated_at">): Promise<LessonFeedback> {
  return apiRequest<LessonFeedback>(`/feedback/lesson/${encodeURIComponent(lessonSlug)}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateLessonFeedback(feedbackId: number, payload: Omit<LessonFeedback, "id" | "lesson_id" | "lesson_slug" | "lesson_title" | "moderation_status" | "created_at" | "updated_at">): Promise<LessonFeedback> {
  return apiRequest<LessonFeedback>(`/feedback/lesson/${feedbackId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function fetchCourseFeedback(courseSlug: string): Promise<CourseFeedback | null> {
  return apiRequest<CourseFeedback | null>(`/feedback/course/${encodeURIComponent(courseSlug)}`);
}

export function submitCourseFeedback(courseSlug: string, payload: Omit<CourseFeedback, "id" | "course_id" | "course_slug" | "course_title" | "moderation_status" | "created_at" | "updated_at">): Promise<CourseFeedback> {
  return apiRequest<CourseFeedback>(`/feedback/course/${encodeURIComponent(courseSlug)}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateCourseFeedback(feedbackId: number, payload: Omit<CourseFeedback, "id" | "course_id" | "course_slug" | "course_title" | "moderation_status" | "created_at" | "updated_at">): Promise<CourseFeedback> {
  return apiRequest<CourseFeedback>(`/feedback/course/${feedbackId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function fetchPlatformFeedback(): Promise<PlatformFeedback | null> {
  return apiRequest<PlatformFeedback | null>("/feedback/platform");
}

export function submitPlatformFeedback(payload: Omit<PlatformFeedback, "id" | "moderation_status" | "created_at" | "updated_at">): Promise<PlatformFeedback> {
  return apiRequest<PlatformFeedback>("/feedback/platform", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updatePlatformFeedback(feedbackId: number, payload: Omit<PlatformFeedback, "id" | "moderation_status" | "created_at" | "updated_at">): Promise<PlatformFeedback> {
  return apiRequest<PlatformFeedback>(`/feedback/platform/${feedbackId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function submitAssessmentFeedback(attemptId: string, payload: Omit<AssessmentFeedback, "id" | "attempt_id" | "topic_slug" | "topic_name" | "moderation_status" | "created_at" | "updated_at">): Promise<AssessmentFeedback> {
  return apiRequest<AssessmentFeedback>(`/feedback/assessment/${encodeURIComponent(attemptId)}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchFeedbackHistory(): Promise<FeedbackHistory[]> {
  return apiRequest<FeedbackHistory[]>("/feedback/history");
}

export function deleteFeedback(category: FeedbackHistory["category"], feedbackId: number): Promise<void> {
  return apiRequest<void>(`/feedback/${category}/${feedbackId}`, { method: "DELETE" });
}
