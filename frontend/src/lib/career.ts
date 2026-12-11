import { apiRequest } from "./api";

export type WorkMode = "Remote" | "Hybrid" | "On-site";

export interface InternshipOpportunity {
  id: number;
  title: string;
  company_name: string;
  description: string;
  required_skills: string[];
  preferred_skills: string[];
  eligibility_criteria: string;
  location: string;
  work_mode: WorkMode;
  duration: string;
  stipend: string | null;
  application_deadline: string;
  application_url: string;
  status: "active" | "expired" | "closed";
  is_sample: boolean;
  is_saved: boolean;
  match_score: number | null;
  match_reason: string | null;
  skills_have: string[];
  skills_missing: string[];
  suggested_lessons: string[];
}

export interface CareerProfile {
  preferred_location: string | null;
  preferred_work_mode: WorkMode | null;
  career_interests: string[];
  demonstrated_skills: string[];
  project_experience: string | null;
  completed_topics: string[];
  topic_proficiency: Record<string, number>;
  demonstrated_topic_skills: string[];
  completed_courses: string[];
  completed_lessons: string[];
  assessment_average: number | null;
}

export interface InternshipApplication {
  id: number;
  opportunity_id: number;
  opportunity_title: string;
  company_name: string;
  status: "Interested" | "Applied" | "Assessment" | "Interview" | "Selected" | "Rejected" | "Withdrawn";
  application_date: string;
  external_application_url: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export function fetchCareerProfile(): Promise<CareerProfile> {
  return apiRequest<CareerProfile>("/career/profile");
}

export function updateCareerProfile(payload: Partial<CareerProfile>): Promise<CareerProfile> {
  return apiRequest<CareerProfile>("/career/profile", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function fetchOpportunities(params: Record<string, string> = {}): Promise<InternshipOpportunity[]> {
  const query = new URLSearchParams(params).toString();
  return apiRequest<InternshipOpportunity[]>(`/career/opportunities${query ? `?${query}` : ""}`);
}

export function fetchOpportunity(id: number): Promise<InternshipOpportunity> {
  return apiRequest<InternshipOpportunity>(`/career/opportunities/${id}`);
}

export function saveOpportunity(id: number): Promise<InternshipOpportunity> {
  return apiRequest<InternshipOpportunity>(`/career/opportunities/${id}/save`, { method: "PUT" });
}

export function unsaveOpportunity(id: number): Promise<void> {
  return apiRequest<void>(`/career/opportunities/${id}/save`, { method: "DELETE" });
}

export function fetchSavedOpportunities(): Promise<InternshipOpportunity[]> {
  return apiRequest<InternshipOpportunity[]>("/career/saved");
}

export function fetchApplications(): Promise<InternshipApplication[]> {
  return apiRequest<InternshipApplication[]>("/career/applications");
}

export function createApplication(payload: {
  opportunity_id: number;
  status: InternshipApplication["status"];
  application_date?: string;
  external_application_url?: string;
  notes?: string;
}): Promise<InternshipApplication> {
  return apiRequest<InternshipApplication>("/career/applications", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateApplication(applicationId: number, payload: {
  status: InternshipApplication["status"];
  notes?: string;
  external_application_url?: string;
}): Promise<InternshipApplication> {
  return apiRequest<InternshipApplication>(`/career/applications/${applicationId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
