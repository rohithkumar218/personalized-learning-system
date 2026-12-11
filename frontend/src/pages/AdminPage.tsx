import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  BriefcaseBusiness,
  CircleGauge,
  Eye,
  LoaderCircle,
  MessageSquareText,
  Pencil,
  Plus,
  ScrollText,
  ShieldCheck,
  Trophy,
  Users,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ApiError, apiRequest } from "../lib/api";
type Tab =
  | "overview"
  | "students"
  | "courses"
  | "assessments"
  | "feedback"
  | "internships"
  | "gamification"
  | "ai"
  | "audit";

interface ChartPoint {
  [key: string]: string | number;
}

interface Overview {
  total_students: number;
  active_students_30d: number;
  total_courses: number;
  total_lessons: number;
  total_assessment_attempts: number;
  average_assessment_score: number | null;
  total_xp_awarded: number;
  achievements_unlocked: number;
  feedback_submissions: number;
  average_feedback_rating: number | null;
  active_internships: number;
  total_applications: number;
  topic_performance_chart: ChartPoint[];
  assessment_attempts_chart: ChartPoint[];
  application_status_chart: ChartPoint[];
  feedback_moderation_chart: ChartPoint[];
}

interface Student {
  id: number;
  full_name: string;
  email: string;
  is_active: boolean;
  role: string;
  created_at: string;
  overall_level: string | null;
  total_xp: number;
  current_streak: number;
  completed_lessons: number;
}

interface StudentDetail {
  student: Student;
  educational_qualification: string | null;
  learning_interests: string[];
  learning_goals: string | null;
  longest_streak: number;
  in_progress_lessons: number;
  achievements_count: number;
  topic_proficiencies: Array<Record<string, unknown>>;
}

interface StudentAssessments {
  diagnostic_results: Array<Record<string, unknown>>;
  topic_attempts: Array<Record<string, unknown>>;
  topic_performance: Array<Record<string, unknown>>;
}
interface Course {
  id: number;
  slug: string;
  title: string;
  summary: string;
  level_range: string;
  estimated_minutes: number;
  is_active: boolean;
  topic_slugs: string[];
}

interface Lesson {
  id: number;
  slug: string;
  title: string;
  summary: string;
  content: string;
  topic_slug: string;
  difficulty: "beginner" | "intermediate" | "advanced";
  sequence: number;
  estimated_minutes: number;
  learning_objectives: string[];
  practice_exercises: string[];
  assessment_recommendation: string;
  is_active: boolean;
  prerequisite_ids: number[];
}

interface Question {
  id: number;
  assessment_id: number;
  question_key: string;
  topic_slug: string;
  topic_name: string;
  question_text: string;
  options: string[];
  correct_option_index: number;
  difficulty: "easy" | "medium" | "difficult";
  marks: number;
  explanation: string;
  is_active: boolean;
}

interface FeedbackItem {
  id: number;
  category: "lesson" | "course" | "assessment" | "platform";
  rating: number | null;
  comments: string | null;
  moderation_status: "visible" | "pending" | "hidden";
  created_at: string;
  updated_at: string;
}

interface InternshipApplicationItem {
  id: number;
  user_id: number;
  student_name: string;
  student_email: string;
  opportunity_id: number;
  opportunity_title: string;
  company_name: string;
  status: string;
  application_date: string;
  external_application_url: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

const tabs: Array<{ id: Tab; label: string; icon: typeof Users }> = [
  { id: "overview", label: "Overview", icon: CircleGauge },
  { id: "students", label: "Students", icon: Users },
  { id: "courses", label: "Courses & Lessons", icon: BookOpen },
  { id: "assessments", label: "Questions", icon: BarChart3 },
  { id: "feedback", label: "Feedback", icon: MessageSquareText },
  { id: "internships", label: "Internships", icon: BriefcaseBusiness },
  { id: "gamification", label: "Gamification", icon: Trophy },
  { id: "ai", label: "AI Monitoring", icon: Activity },
  { id: "audit", label: "Audit Logs", icon: ScrollText },
];

function errorText(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not complete this administrator action.";
}

function parseLines(raw: string): string[] {
  return raw
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}
export function AdminPage() {
  const [tab, setTab] = useState<Tab>("overview");
  const [overview, setOverview] = useState<Overview | null>(null);
  const [students, setStudents] = useState<Student[]>([]);
  const [studentTotal, setStudentTotal] = useState(0);
  const [studentPage, setStudentPage] = useState(1);
  const studentPageSize = 10;
  const [selectedStudent, setSelectedStudent] = useState<StudentDetail | null>(null);
  const [selectedStudentAssessments, setSelectedStudentAssessments] = useState<StudentAssessments | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const [courses, setCourses] = useState<Course[]>([]);
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [lessonTopicFilter, setLessonTopicFilter] = useState("");
  const [editingCourse, setEditingCourse] = useState<Partial<Course> & { isNew?: boolean } | null>(null);
  const [editingLesson, setEditingLesson] = useState<Partial<Lesson> & { isNew?: boolean } | null>(null);

  const [questions, setQuestions] = useState<Question[]>([]);
  const [questionTopicFilter, setQuestionTopicFilter] = useState("");
  const [editingQuestion, setEditingQuestion] = useState<Partial<Question> & { isNew?: boolean } | null>(null);

  const [feedback, setFeedback] = useState<FeedbackItem[]>([]);
  const [internships, setInternships] = useState<Array<Record<string, unknown>>>([]);
  const [activeOpportunityId, setActiveOpportunityId] = useState<number | null>(null);
  const [opportunityApplications, setOpportunityApplications] = useState<InternshipApplicationItem[]>([]);
  const [appTotal, setAppTotal] = useState(0);
  const [appPage, setAppPage] = useState(1);
  const appPageSize = 5;
  const [appSearch, setAppSearch] = useState("");
  const [appStatusFilter, setAppStatusFilter] = useState("");
  const [appLoading, setAppLoading] = useState(false);
  const [appDraftStatuses, setAppDraftStatuses] = useState<Record<number, string>>({});
  const [gamification, setGamification] = useState<Record<string, number>>({});
  const [ai, setAI] = useState<Record<string, unknown>>({});
  const [audit, setAudit] = useState<Array<Record<string, unknown>>>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  async function loadActiveTab(activeTab: Tab = tab, pageOverride = studentPage) {
    setLoading(true);
    setError("");
    try {
      if (activeTab === "overview") {
        setOverview(await apiRequest<Overview>("/admin/overview"));
      } else if (activeTab === "students") {
        const params = new URLSearchParams({
          page: String(pageOverride),
          page_size: String(studentPageSize),
        });
        if (search.trim()) params.set("search", search.trim());
        const data = await apiRequest<{ items: Student[]; total: number }>(
          `/admin/students?${params.toString()}`,
        );
        setStudents(data.items);
        setStudentTotal(data.total);
      } else if (activeTab === "courses") {
        const lessonQuery = lessonTopicFilter
          ? `?topic_slug=${encodeURIComponent(lessonTopicFilter)}`
          : "";
        const [courseData, lessonData] = await Promise.all([
          apiRequest<Course[]>("/admin/courses"),
          apiRequest<Lesson[]>(`/admin/lessons${lessonQuery}`),
        ]);
        setCourses(courseData);
        setLessons(lessonData);
      } else if (activeTab === "assessments") {
        const qQuery = questionTopicFilter
          ? `?topic_slug=${encodeURIComponent(questionTopicFilter)}`
          : "";
        setQuestions(await apiRequest<Question[]>(`/admin/questions${qQuery}`));
      } else if (activeTab === "feedback") {
        setFeedback(await apiRequest<FeedbackItem[]>("/admin/feedback"));
      } else if (activeTab === "internships") {
        setInternships(await apiRequest<Array<Record<string, unknown>>>("/admin/internships"));
      } else if (activeTab === "gamification") {
        setGamification(await apiRequest<Record<string, number>>("/admin/gamification"));
      } else if (activeTab === "ai") {
        setAI(await apiRequest<Record<string, unknown>>("/admin/ai-monitoring"));
      } else if (activeTab === "audit") {
        const data = await apiRequest<{ items: Array<Record<string, unknown>> }>("/admin/audit?page_size=100");
        setAudit(data.items);
      }
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadActiveTab(tab, studentPage);
  }, [tab, studentPage, lessonTopicFilter, questionTopicFilter]);
  async function openStudentDrilldown(studentId: number) {
    setDetailLoading(true);
    setError("");
    try {
      const [detail, assessments] = await Promise.all([
        apiRequest<StudentDetail>(`/admin/students/${studentId}`),
        apiRequest<StudentAssessments>(`/admin/students/${studentId}/assessments`),
      ]);
      setSelectedStudent(detail);
      setSelectedStudentAssessments(assessments);
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setDetailLoading(false);
    }
  }

  async function setStudentStatus(student: Student) {
    setWorking(`student-${student.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/admin/students/${student.id}/active?is_active=${!student.is_active}`, { method: "PATCH" });
      setSuccess(`Student account ${student.is_active ? "deactivated" : "activated"}.`);
      await loadActiveTab("students");
      if (selectedStudent?.student.id === student.id) {
        await openStudentDrilldown(student.id);
      }
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function saveCourseForm() {
    if (!editingCourse) return;
    setWorking("course-save");
    setError("");
    setSuccess("");
    try {
      const payload = {
        title: editingCourse.title ?? "",
        summary: editingCourse.summary ?? "",
        level_range: editingCourse.level_range ?? "Beginner to advanced",
        estimated_minutes: Number(editingCourse.estimated_minutes ?? 60),
        is_active: Boolean(editingCourse.is_active ?? true),
        topic_slugs: editingCourse.topic_slugs ?? [],
      };
      if (editingCourse.isNew) {
        await apiRequest("/admin/courses", {
          method: "POST",
          body: JSON.stringify({ ...payload, slug: editingCourse.slug ?? "" }),
        });
        setSuccess("Course created.");
      } else if (editingCourse.id) {
        await apiRequest(`/admin/courses/${editingCourse.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        setSuccess("Course updated.");
      }
      setEditingCourse(null);
      await loadActiveTab("courses");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function toggleCourse(course: Course) {
    setWorking(`course-${course.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/admin/courses/${course.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !course.is_active }),
      });
      setSuccess(`Course ${course.is_active ? "deactivated" : "activated"}.`);
      await loadActiveTab("courses");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }
  async function saveLessonForm() {
    if (!editingLesson) return;
    setWorking("lesson-save");
    setError("");
    setSuccess("");
    try {
      const basePayload = {
        title: editingLesson.title ?? "",
        summary: editingLesson.summary ?? "",
        content: editingLesson.content ?? "",
        difficulty: editingLesson.difficulty ?? "beginner",
        sequence: Number(editingLesson.sequence ?? 1),
        estimated_minutes: Number(editingLesson.estimated_minutes ?? 15),
        learning_objectives: editingLesson.learning_objectives ?? [],
        practice_exercises: editingLesson.practice_exercises ?? [],
        assessment_recommendation:
          editingLesson.assessment_recommendation ?? "Complete the topic check after practicing.",
        is_active: Boolean(editingLesson.is_active ?? true),
      };
      if (editingLesson.isNew) {
        await apiRequest("/admin/lessons", {
          method: "POST",
          body: JSON.stringify({
            ...basePayload,
            slug: editingLesson.slug ?? "",
            topic_slug: editingLesson.topic_slug ?? "python-basics",
          }),
        });
        setSuccess("Lesson created.");
      } else if (editingLesson.id) {
        await apiRequest(`/admin/lessons/${editingLesson.id}`, {
          method: "PATCH",
          body: JSON.stringify(basePayload),
        });
        setSuccess("Lesson updated.");
      }
      setEditingLesson(null);
      await loadActiveTab("courses");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function toggleLesson(lesson: Lesson) {
    setWorking(`lesson-${lesson.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/admin/lessons/${lesson.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !lesson.is_active }),
      });
      setSuccess(`Lesson ${lesson.is_active ? "archived" : "activated"}.`);
      await loadActiveTab("courses");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }
  async function saveQuestionForm() {
    if (!editingQuestion) return;
    setWorking("question-save");
    setError("");
    setSuccess("");
    try {
      const opts = (editingQuestion.options ?? []).map((item) => item.trim()).filter(Boolean);
      const payload = {
        question_text: editingQuestion.question_text ?? "",
        options: opts,
        correct_option_index: Number(editingQuestion.correct_option_index ?? 0),
        difficulty: editingQuestion.difficulty ?? "medium",
        marks: Number(editingQuestion.marks ?? 1),
        explanation: editingQuestion.explanation ?? "",
        topic_slug: editingQuestion.topic_slug ?? "python-basics",
        topic_name: editingQuestion.topic_name ?? "Python Basics",
        is_active: Boolean(editingQuestion.is_active ?? true),
      };
      if (editingQuestion.isNew) {
        await apiRequest("/admin/questions", {
          method: "POST",
          body: JSON.stringify({
            ...payload,
            assessment_id: editingQuestion.assessment_id ?? null,
            question_key: editingQuestion.question_key?.trim() || undefined,
          }),
        });
        setSuccess("Question created.");
      } else if (editingQuestion.id) {
        await apiRequest(`/admin/questions/${editingQuestion.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        setSuccess("Question updated.");
      }
      setEditingQuestion(null);
      await loadActiveTab("assessments");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function toggleQuestion(question: Question) {
    setWorking(`question-${question.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/admin/questions/${question.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !question.is_active }),
      });
      setSuccess(`Question ${question.is_active ? "deactivated" : "activated"}.`);
      await loadActiveTab("assessments");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function moderate(item: FeedbackItem, moderationStatus: FeedbackItem["moderation_status"]) {
    setWorking(`feedback-${item.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/admin/feedback/${item.category}/${item.id}`, {
        method: "PATCH",
        body: JSON.stringify({ moderation_status: moderationStatus }),
      });
      setSuccess("Feedback moderation status updated.");
      await loadActiveTab("feedback");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function fetchApplicationsPage(
    opportunityId: number,
    pageOverride = appPage,
    searchOverride = appSearch,
    statusOverride = appStatusFilter,
  ) {
    setAppLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({
        opportunity_id: String(opportunityId),
        page: String(pageOverride),
        page_size: String(appPageSize),
      });
      if (searchOverride.trim()) params.set("search", searchOverride.trim());
      if (statusOverride) params.set("status_filter", statusOverride);
      const data = await apiRequest<{
        items: InternshipApplicationItem[];
        total: number;
        page: number;
        page_size: number;
      }>(`/admin/internships/applications?${params.toString()}`);
      setOpportunityApplications(data.items);
      setAppTotal(data.total);
      setAppPage(data.page);
      setAppDraftStatuses(
        Object.fromEntries(data.items.map((item) => [item.id, item.status])),
      );
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setAppLoading(false);
    }
  }

  async function viewOpportunityApplications(opportunityId: number) {
    setWorking(`apps-${opportunityId}`);
    setActiveOpportunityId(opportunityId);
    setAppPage(1);
    setAppSearch("");
    setAppStatusFilter("");
    try {
      await fetchApplicationsPage(opportunityId, 1, "", "");
    } finally {
      setWorking(null);
    }
  }

  async function saveApplicationStatus(item: InternshipApplicationItem) {
    const nextStatus = appDraftStatuses[item.id] ?? item.status;
    setWorking(`app-status-${item.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest<InternshipApplicationItem>(
        `/admin/internships/${item.opportunity_id}/applications/${item.id}`,
        {
          method: "PATCH",
          body: JSON.stringify({ status: nextStatus, notes: item.notes }),
        },
      );
      setSuccess(`Updated ${item.student_name}'s application status to ${nextStatus}.`);
      await fetchApplicationsPage(item.opportunity_id, appPage, appSearch, appStatusFilter);
      await loadActiveTab("internships");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  async function closeInternship(internship: Record<string, unknown>) {
    setWorking(`internship-${internship.id}`);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/admin/internships/${internship.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "closed" }),
      });
      setSuccess("Internship opportunity closed.");
      await loadActiveTab("internships");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }
  const overviewCards = overview
    ? [
        ["Registered students", overview.total_students],
        ["Active in 30 days", overview.active_students_30d],
        ["Courses", overview.total_courses],
        ["Lessons", overview.total_lessons],
        ["Assessment attempts", overview.total_assessment_attempts],
        ["Average assessment", overview.average_assessment_score === null ? "No data" : `${overview.average_assessment_score.toFixed(1)}%`],
        ["XP awarded", overview.total_xp_awarded],
        ["Achievements", overview.achievements_unlocked],
        ["Feedback submissions", overview.feedback_submissions],
        ["Average feedback", overview.average_feedback_rating === null ? "No data" : `${overview.average_feedback_rating.toFixed(1)} / 5`],
        ["Active internships", overview.active_internships],
        ["Applications", overview.total_applications],
      ]
    : [];

  const totalStudentPages = Math.max(1, Math.ceil(studentTotal / studentPageSize));

  return (
    <main className="min-h-[calc(100vh-64px)] bg-slate-950 text-slate-100">
      <div className="mx-auto grid max-w-[1600px] lg:grid-cols-[220px_minmax(0,1fr)]">
        <aside className="border-b border-slate-800 bg-slate-950 p-3 lg:min-h-[calc(100vh-64px)] lg:border-b-0 lg:border-r">
          <div className="mb-3 hidden items-center gap-2 px-3 py-2 lg:flex">
            <span className="grid size-9 place-items-center rounded-lg bg-emerald-500 text-slate-950">
              <ShieldCheck className="size-5" aria-hidden="true" />
            </span>
            <div>
              <p className="text-xs font-bold uppercase tracking-wide text-emerald-400">Administrator</p>
              <p className="text-sm font-bold">Platform control</p>
            </div>
          </div>
          <nav className="flex gap-1 overflow-x-auto lg:grid" aria-label="Administrator navigation">
            {tabs.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  className={`flex min-h-11 shrink-0 items-center gap-2 rounded-lg px-3 text-sm font-bold transition-colors lg:w-full ${
                    tab === item.id
                      ? "bg-slate-800 text-white"
                      : "text-slate-400 hover:bg-slate-900 hover:text-white"
                  }`}
                  aria-current={tab === item.id ? "page" : undefined}
                >
                  <Icon className="size-4" aria-hidden="true" />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </aside>
        <section className="min-w-0 p-4 sm:p-6">
          <header className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <p className="text-sm font-bold text-emerald-400">Administration</p>
              <h1 className="mt-1 font-heading text-2xl font-bold sm:text-3xl">
                {tabs.find((item) => item.id === tab)?.label}
              </h1>
            </div>
            {tab === "students" && (
              <div className="flex gap-2">
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      setStudentPage(1);
                      void loadActiveTab("students", 1);
                    }
                  }}
                  placeholder="Search name or email"
                  className="min-h-11 rounded-lg border border-slate-700 bg-slate-900 px-3 text-sm outline-none focus:border-emerald-400"
                />
                <button
                  type="button"
                  onClick={() => {
                    setStudentPage(1);
                    void loadActiveTab("students", 1);
                  }}
                  className="min-h-11 rounded-lg bg-emerald-500 px-4 text-sm font-bold text-slate-950"
                >
                  Search
                </button>
              </div>
            )}
          </header>

          {error && <p role="alert" className="mt-5 rounded-lg border border-red-900 bg-red-950 p-4 text-sm text-red-100">{error}</p>}
          {success && <p role="status" className="mt-5 rounded-lg border border-emerald-900 bg-emerald-950 p-4 text-sm text-emerald-100">{success}</p>}
          {detailLoading && <p className="mt-4 text-sm text-emerald-300">Loading student drill-down…</p>}
          {loading ? (
            <div className="flex min-h-72 items-center justify-center" aria-live="polite">
              <p className="flex items-center gap-3 font-semibold text-slate-400">
                <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
                Loading administration data…
              </p>
            </div>
          ) : (
            <div className="mt-6">
              {tab === "overview" && overview && (
                <div className="space-y-6">
                  <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                    {overviewCards.map(([label, value]) => (
                      <article key={label as string} className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                        <p className="text-sm font-semibold text-slate-400">{label as string}</p>
                        <p className="mt-2 font-heading text-2xl font-bold text-white">{value}</p>
                      </article>
                    ))}
                  </div>

                  <div className="grid gap-6 lg:grid-cols-2">
                    <article className="min-w-0 rounded-xl border border-slate-800 bg-slate-900 p-5">
                      <h2 className="font-heading text-lg font-bold text-white">Topic average scores (%)</h2>
                      {overview.topic_performance_chart.length === 0 ? (
                        <p className="mt-4 text-sm text-slate-400">No topic assessment data yet.</p>
                      ) : (
                        <div className="mt-4 h-64" role="img" aria-label="Bar chart of average topic scores">
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={overview.topic_performance_chart}>
                              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                              <XAxis dataKey="topic" tick={{ fontSize: 11, fill: "#94a3b8" }} />
                              <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                              <Bar dataKey="average_score" name="Avg Score %" fill="#10b981" radius={[4, 4, 0, 0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      )}
                    </article>

                    <article className="min-w-0 rounded-xl border border-slate-800 bg-slate-900 p-5">
                      <h2 className="font-heading text-lg font-bold text-white">Assessment attempts breakdown</h2>
                      <div className="mt-4 h-64" role="img" aria-label="Bar chart of assessment attempts">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={overview.assessment_attempts_chart}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                            <XAxis dataKey="category" tick={{ fontSize: 12, fill: "#94a3b8" }} />
                            <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#94a3b8" }} />
                            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                            <Bar dataKey="attempts" name="Attempts" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </article>
                  </div>
                </div>
              )}
              {tab === "students" && (
                <div className="space-y-4">
                  <div className="overflow-x-auto rounded-xl border border-slate-800">
                    <table className="w-full min-w-[900px] text-left text-sm">
                      <thead className="bg-slate-900 text-slate-400">
                        <tr>
                          {["Student", "Level", "Progress", "XP", "Streak", "Status", "Actions"].map((heading) => (
                            <th key={heading} className="px-4 py-3 font-semibold">{heading}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {students.map((student) => (
                          <tr key={student.id} className="border-t border-slate-800">
                            <td className="px-4 py-4"><p className="font-bold">{student.full_name}</p><p className="text-xs text-slate-400">{student.email}</p></td>
                            <td className="px-4 py-4">{student.overall_level ?? "Not assessed"}</td>
                            <td className="px-4 py-4">{student.completed_lessons} lessons</td>
                            <td className="px-4 py-4">{student.total_xp} XP</td>
                            <td className="px-4 py-4">{student.current_streak} days</td>
                            <td className="px-4 py-4"><span className={`rounded-full px-2 py-1 text-xs font-bold ${student.is_active ? "bg-emerald-950 text-emerald-300" : "bg-red-950 text-red-300"}`}>{student.is_active ? "Active" : "Inactive"}</span></td>
                            <td className="px-4 py-4">
                              <div className="flex flex-wrap gap-2">
                                <button type="button" onClick={() => void openStudentDrilldown(student.id)} className="inline-flex min-h-11 items-center gap-1 rounded-lg border border-emerald-800 px-3 text-xs font-bold text-emerald-300 hover:bg-emerald-950">
                                  <Eye className="size-3.5" aria-hidden="true" />
                                  Inspect
                                </button>
                                <button type="button" onClick={() => void setStudentStatus(student)} disabled={working === `student-${student.id}`} className="min-h-11 rounded-lg border border-slate-700 px-3 text-xs font-bold hover:bg-slate-800">
                                  {student.is_active ? "Deactivate" : "Activate"}
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}
                        {students.length === 0 && <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">No students match this view.</td></tr>}
                      </tbody>
                    </table>
                  </div>
                  <div className="flex items-center justify-between text-sm text-slate-400">
                    <span>Showing {students.length} of {studentTotal} students (Page {studentPage} of {totalStudentPages})</span>
                    <div className="flex gap-2">
                      <button type="button" disabled={studentPage <= 1} onClick={() => setStudentPage((p) => Math.max(1, p - 1))} className="min-h-10 rounded-lg border border-slate-700 px-3 font-bold disabled:opacity-40">Previous</button>
                      <button type="button" disabled={studentPage >= totalStudentPages} onClick={() => setStudentPage((p) => Math.min(totalStudentPages, p + 1))} className="min-h-10 rounded-lg border border-slate-700 px-3 font-bold disabled:opacity-40">Next</button>
                    </div>
                  </div>
                </div>
              )}
              {tab === "courses" && (
                <div className="grid gap-6 lg:grid-cols-[.85fr_1.15fr]">
                  <section className="rounded-xl border border-slate-800">
                    <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
                      <h2 className="font-heading font-bold">Courses</h2>
                      <button
                        type="button"
                        onClick={() =>
                          setEditingCourse({
                            isNew: true,
                            slug: "",
                            title: "",
                            summary: "",
                            level_range: "Beginner to advanced",
                            estimated_minutes: 60,
                            is_active: true,
                            topic_slugs: [],
                          })
                        }
                        className="inline-flex min-h-9 items-center gap-1 rounded-lg bg-emerald-500 px-3 text-xs font-bold text-slate-950"
                      >
                        <Plus className="size-3.5" aria-hidden="true" />
                        Add course
                      </button>
                    </div>
                    {courses.map((course) => (
                      <div key={course.id} className="flex items-center justify-between gap-3 border-b border-slate-800 px-4 py-4 last:border-b-0">
                        <div>
                          <p className="font-bold">{course.title}</p>
                          <p className="text-xs text-slate-400">{course.slug} · {course.estimated_minutes} min</p>
                        </div>
                        <div className="flex gap-2">
                          <button type="button" onClick={() => setEditingCourse({ ...course })} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-slate-700 px-2.5 text-xs font-bold hover:bg-slate-800">
                            <Pencil className="size-3" aria-hidden="true" />
                            Edit
                          </button>
                          <button type="button" onClick={() => void toggleCourse(course)} className="min-h-10 rounded-lg border border-slate-700 px-3 text-xs font-bold hover:bg-slate-800">
                            {course.is_active ? "Deactivate" : "Activate"}
                          </button>
                        </div>
                      </div>
                    ))}
                  </section>

                  <section className="rounded-xl border border-slate-800">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-3">
                      <h2 className="font-heading font-bold">Lessons</h2>
                      <div className="flex items-center gap-2">
                        <input
                          value={lessonTopicFilter}
                          onChange={(e) => setLessonTopicFilter(e.target.value)}
                          placeholder="Filter topic slug"
                          className="h-9 rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs outline-none focus:border-emerald-400"
                        />
                        <button
                          type="button"
                          onClick={() =>
                            setEditingLesson({
                              isNew: true,
                              slug: "",
                              topic_slug: lessonTopicFilter || "python-basics",
                              title: "",
                              summary: "",
                              content: "",
                              difficulty: "beginner",
                              sequence: lessons.length + 1,
                              estimated_minutes: 15,
                              learning_objectives: [],
                              practice_exercises: [],
                              assessment_recommendation: "Complete the topic check after practicing.",
                              is_active: true,
                            })
                          }
                          className="inline-flex min-h-9 items-center gap-1 rounded-lg bg-emerald-500 px-3 text-xs font-bold text-slate-950"
                        >
                          <Plus className="size-3.5" aria-hidden="true" />
                          Add lesson
                        </button>
                      </div>
                    </div>
                    {lessons.map((lesson) => (
                      <div key={lesson.id} className="flex items-center justify-between gap-3 border-b border-slate-800 px-4 py-3 last:border-b-0">
                        <div>
                          <p className="text-sm font-bold">{lesson.title}</p>
                          <p className="text-xs text-slate-400">#{lesson.sequence} · {lesson.topic_slug} · {lesson.difficulty}</p>
                        </div>
                        <div className="flex gap-2">
                          <button type="button" onClick={() => setEditingLesson({ ...lesson })} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-slate-700 px-2.5 text-xs font-bold hover:bg-slate-800">
                            <Pencil className="size-3" aria-hidden="true" />
                            Edit
                          </button>
                          <button type="button" onClick={() => void toggleLesson(lesson)} className="min-h-10 rounded-lg border border-slate-700 px-3 text-xs font-bold hover:bg-slate-800">
                            {lesson.is_active ? "Archive" : "Activate"}
                          </button>
                        </div>
                      </div>
                    ))}
                  </section>
                </div>
              )}
              {tab === "assessments" && (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <input
                      value={questionTopicFilter}
                      onChange={(e) => setQuestionTopicFilter(e.target.value)}
                      placeholder="Filter by topic slug"
                      className="h-10 rounded-lg border border-slate-700 bg-slate-900 px-3 text-sm outline-none focus:border-emerald-400"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setEditingQuestion({
                          isNew: true,
                          topic_slug: questionTopicFilter || "python-basics",
                          topic_name: "Python Basics",
                          question_text: "",
                          options: ["", "", "", ""],
                          correct_option_index: 0,
                          difficulty: "medium",
                          marks: 1,
                          explanation: "",
                          is_active: true,
                        })
                      }
                      className="inline-flex min-h-10 items-center gap-1 rounded-lg bg-emerald-500 px-3.5 text-xs font-bold text-slate-950"
                    >
                      <Plus className="size-3.5" aria-hidden="true" />
                      Add question
                    </button>
                  </div>
                  <div className="overflow-x-auto rounded-xl border border-slate-800">
                    <table className="w-full min-w-[850px] text-left text-sm">
                      <thead className="bg-slate-900 text-slate-400">
                        <tr>
                          <th className="px-4 py-3">Topic</th>
                          <th className="px-4 py-3">Question</th>
                          <th className="px-4 py-3">Difficulty</th>
                          <th className="px-4 py-3">Status</th>
                          <th className="px-4 py-3">Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {questions.map((question) => (
                          <tr key={question.id} className="border-t border-slate-800">
                            <td className="px-4 py-3">{question.topic_name}</td>
                            <td className="max-w-lg px-4 py-3 text-slate-300">{question.question_text}</td>
                            <td className="px-4 py-3">{question.difficulty}</td>
                            <td className="px-4 py-3">{question.is_active ? "Active" : "Inactive"}</td>
                            <td className="px-4 py-3">
                              <div className="flex gap-2">
                                <button type="button" onClick={() => setEditingQuestion({ ...question })} className="inline-flex min-h-10 items-center gap-1 rounded-lg border border-slate-700 px-2.5 text-xs font-bold hover:bg-slate-800">
                                  <Pencil className="size-3" aria-hidden="true" />
                                  Edit
                                </button>
                                <button type="button" onClick={() => void toggleQuestion(question)} className="min-h-10 rounded-lg border border-slate-700 px-3 text-xs font-bold hover:bg-slate-800">
                                  {question.is_active ? "Deactivate" : "Activate"}
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
              {tab === "feedback" && (
                <div className="grid gap-3">
                  {feedback.map((item) => (
                    <article key={`${item.category}-${item.id}`} className="rounded-xl border border-slate-800 bg-slate-900 p-4">
                      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                        <div>
                          <p className="text-xs font-bold uppercase tracking-wide text-emerald-400">{item.category}</p>
                          <p className="mt-1 text-sm font-bold">{item.rating === null ? "No rating" : `${item.rating}/5 rating`}</p>
                          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-300">{item.comments || "No written comment"}</p>
                        </div>
                        <div className="flex gap-2">
                          {(["visible", "pending", "hidden"] as const).map((status) => (
                            <button key={status} type="button" onClick={() => void moderate(item, status)} className={`min-h-11 rounded-lg border px-3 text-xs font-bold ${item.moderation_status === status ? "border-emerald-500 text-emerald-300" : "border-slate-700 text-slate-300"}`}>{status}</button>
                          ))}
                        </div>
                      </div>
                    </article>
                  ))}
                  {feedback.length === 0 && <p className="rounded-xl border border-slate-800 p-8 text-center text-slate-400">No feedback submissions.</p>}
                </div>
              )}

              {tab === "internships" && (
                <div className="space-y-4">
                  <div className="grid gap-3">
                    {internships.map((internship) => (
                      <article key={String(internship.id)} className="flex flex-col justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900 p-4 sm:flex-row sm:items-center">
                        <div>
                          <p className="font-bold">{String(internship.title)}</p>
                          <p className="text-sm text-slate-400">{String(internship.company_name)} · {String(internship.status)} · {String(internship.saved_count)} saved · {String(internship.application_count ?? 0)} applicants</p>
                          {Boolean(internship.is_sample) && <p className="mt-1 text-xs font-bold text-amber-300">Development sample</p>}
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <button type="button" onClick={() => void viewOpportunityApplications(Number(internship.id))} className="min-h-11 rounded-lg border border-emerald-800 px-3 text-xs font-bold text-emerald-300 hover:bg-emerald-950">
                            View applicants
                          </button>
                          {internship.status === "active" && (
                            <button type="button" onClick={() => void closeInternship(internship)} className="min-h-11 rounded-lg border border-red-800 px-3 text-xs font-bold text-red-300">
                              Close opportunity
                            </button>
                          )}
                        </div>
                      </article>
                    ))}
                    {internships.length === 0 && <p className="rounded-xl border border-slate-800 p-8 text-center text-slate-400">No opportunities.</p>}
                  </div>
                </div>
              )}
              {tab === "gamification" && (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {Object.entries(gamification).map(([key, value]) => (
                    <article key={key} className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                      <p className="text-sm text-slate-400">{key.replace(/_/g, " ")}</p>
                      <p className="mt-2 font-heading text-2xl font-bold">{value}</p>
                    </article>
                  ))}
                </div>
              )}

              {tab === "ai" && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {Object.entries(ai).map(([key, value]) => (
                    <article key={key} className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                      <p className="text-sm text-slate-400">{key.replace(/_/g, " ")}</p>
                      <p className="mt-2 font-heading text-xl font-bold">{String(value)}</p>
                    </article>
                  ))}
                </div>
              )}

              {tab === "audit" && (
                <div className="overflow-x-auto rounded-xl border border-slate-800">
                  <table className="w-full min-w-[800px] text-left text-sm">
                    <thead className="bg-slate-900 text-slate-400">
                      <tr>
                        <th className="px-4 py-3">Administrator</th>
                        <th className="px-4 py-3">Action</th>
                        <th className="px-4 py-3">Resource</th>
                        <th className="px-4 py-3">Result</th>
                        <th className="px-4 py-3">Time</th>
                      </tr>
                    </thead>
                    <tbody>
                      {audit.map((item) => (
                        <tr key={String(item.id)} className="border-t border-slate-800">
                          <td className="px-4 py-3">{String(item.admin_name)}</td>
                          <td className="px-4 py-3">{String(item.action)}</td>
                          <td className="px-4 py-3">{String(item.resource_type)} #{String(item.resource_id)}</td>
                          <td className="px-4 py-3">{String(item.result)}</td>
                          <td className="px-4 py-3 text-slate-400">{new Date(String(item.created_at)).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
      {selectedStudent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="font-heading text-xl font-bold">{selectedStudent.student.full_name}</h2>
                <p className="text-sm text-slate-400">{selectedStudent.student.email} · {selectedStudent.student.overall_level ?? "Not assessed"}</p>
              </div>
              <button type="button" onClick={() => { setSelectedStudent(null); setSelectedStudentAssessments(null); }} className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800">
                <X className="size-4" aria-hidden="true" />
              </button>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-3 text-sm">
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">Qualification: <strong className="text-white">{selectedStudent.educational_qualification ?? "—"}</strong></div>
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">XP / Streak: <strong className="text-white">{selectedStudent.student.total_xp} XP · {selectedStudent.student.current_streak}d (best {selectedStudent.longest_streak}d)</strong></div>
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">Lessons: <strong className="text-white">{selectedStudent.student.completed_lessons} done · {selectedStudent.in_progress_lessons} active</strong></div>
            </div>
            {selectedStudent.learning_goals && (
              <p className="mt-3 text-sm text-slate-300"><span className="font-semibold text-slate-400">Goals:</span> {selectedStudent.learning_goals}</p>
            )}
            <div className="mt-5">
              <h3 className="font-heading text-base font-bold text-emerald-400">Assessment history & topic performance</h3>
              <p className="mt-1 text-xs text-slate-400">
                Diagnostic runs: {selectedStudentAssessments?.diagnostic_results.length ?? 0} · Topic attempts: {selectedStudentAssessments?.topic_attempts.length ?? 0} · Topic rows: {selectedStudentAssessments?.topic_performance.length ?? 0}
              </p>
              <div className="mt-3 space-y-2 text-xs">
                {(selectedStudentAssessments?.diagnostic_results ?? []).map((item, idx) => (
                  <div key={idx} className="rounded-lg border border-slate-800 bg-slate-950 p-3">
                    Diagnostic #{String(item.id)} — Score: <strong>{String(item.score_percent)}%</strong> ({String(item.proficiency_level)})
                  </div>
                ))}
                {(selectedStudentAssessments?.topic_performance ?? []).map((perf, idx) => (
                  <div key={idx} className="rounded-lg border border-slate-800 bg-slate-950 p-3">
                    Topic <strong>{String(perf.topic_name)}</strong>: {String(perf.score_percent)}% ({String(perf.performance)})
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
      {activeOpportunityId !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6">
            <div className="flex items-center justify-between gap-4">
              <h2 className="font-heading text-xl font-bold">Opportunity Applications #{activeOpportunityId}</h2>
              <button
                type="button"
                onClick={() => {
                  setActiveOpportunityId(null);
                  setOpportunityApplications([]);
                  setAppTotal(0);
                  setAppPage(1);
                }}
                className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800"
              >
                <X className="size-4" aria-hidden="true" />
              </button>
            </div>

            <div className="mt-4 flex flex-col gap-2 sm:flex-row">
              <input
                value={appSearch}
                onChange={(e) => setAppSearch(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    void fetchApplicationsPage(activeOpportunityId, 1, appSearch, appStatusFilter);
                  }
                }}
                placeholder="Search student name or email"
                className="min-h-10 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 text-sm outline-none focus:border-emerald-400"
              />
              <select
                value={appStatusFilter}
                onChange={(e) => {
                  const nextFilter = e.target.value;
                  setAppStatusFilter(nextFilter);
                  void fetchApplicationsPage(activeOpportunityId, 1, appSearch, nextFilter);
                }}
                aria-label="Filter applications by status"
                className="min-h-10 rounded-lg border border-slate-700 bg-slate-950 px-3 text-sm outline-none focus:border-emerald-400"
              >
                <option value="">All statuses</option>
                {["Interested", "Applied", "Assessment", "Interview", "Selected", "Rejected", "Withdrawn"].map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => void fetchApplicationsPage(activeOpportunityId, 1, appSearch, appStatusFilter)}
                className="min-h-10 rounded-lg bg-emerald-500 px-4 text-xs font-bold text-slate-950"
              >
                Filter
              </button>
            </div>

            {appLoading ? (
              <p className="mt-4 text-sm text-slate-400">Loading applications…</p>
            ) : (
              <div className="mt-4 space-y-2 text-sm">
                {opportunityApplications.map((app) => {
                  const selectedStatus = appDraftStatuses[app.id] ?? app.status;
                  return (
                    <div key={app.id} className="rounded-xl border border-slate-800 bg-slate-950 p-3.5">
                      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                        <div>
                          <p className="font-bold text-white">
                            {app.student_name}{" "}
                            <span className="text-xs font-normal text-slate-400">({app.student_email})</span>
                          </p>
                          <p className="text-xs text-slate-400">
                            {app.opportunity_title} · Applied: {app.application_date} · Current:{" "}
                            <strong className="text-emerald-300">{app.status}</strong>
                          </p>
                          {app.notes && <p className="mt-1 text-xs text-slate-300">{app.notes}</p>}
                        </div>
                        <div className="flex items-center gap-2">
                          <select
                            aria-label={`Status for ${app.student_name}`}
                            value={selectedStatus}
                            onChange={(e) =>
                              setAppDraftStatuses((prev) => ({ ...prev, [app.id]: e.target.value }))
                            }
                            className="min-h-10 rounded-lg border border-slate-700 bg-slate-900 px-2.5 text-xs font-semibold text-white"
                          >
                            {["Interested", "Applied", "Assessment", "Interview", "Selected", "Rejected", "Withdrawn"].map((st) => (
                              <option key={st} value={st}>{st}</option>
                            ))}
                          </select>
                          <button
                            type="button"
                            disabled={working === `app-status-${app.id}`}
                            onClick={() => void saveApplicationStatus(app)}
                            className="min-h-10 rounded-lg border border-emerald-700 px-3 text-xs font-bold text-emerald-300 hover:bg-emerald-950 disabled:opacity-50"
                          >
                            {working === `app-status-${app.id}` ? "Saving…" : "Update"}
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })}
                {opportunityApplications.length === 0 && (
                  <p className="rounded-xl border border-slate-800 bg-slate-950 p-6 text-center text-slate-400">
                    No applications match this filter.
                  </p>
                )}
              </div>
            )}

            <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
              <span>
                Showing {opportunityApplications.length} of {appTotal} applications (Page {appPage} of{" "}
                {Math.max(1, Math.ceil(appTotal / appPageSize))})
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={appPage <= 1 || appLoading}
                  onClick={() => {
                    const prevPage = Math.max(1, appPage - 1);
                    void fetchApplicationsPage(activeOpportunityId, prevPage, appSearch, appStatusFilter);
                  }}
                  className="min-h-9 rounded-lg border border-slate-700 px-3 font-bold disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={appPage >= Math.max(1, Math.ceil(appTotal / appPageSize)) || appLoading}
                  onClick={() => {
                    const nextPage = Math.min(Math.max(1, Math.ceil(appTotal / appPageSize)), appPage + 1);
                    void fetchApplicationsPage(activeOpportunityId, nextPage, appSearch, appStatusFilter);
                  }}
                  className="min-h-9 rounded-lg border border-slate-700 px-3 font-bold disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
      {editingCourse && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-slate-900 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-lg font-bold">{editingCourse.isNew ? "Create Course" : "Edit Course"}</h2>
              <button type="button" onClick={() => setEditingCourse(null)} className="rounded-lg border border-slate-700 p-1.5"><X className="size-4" /></button>
            </div>
            {editingCourse.isNew && (
              <input value={editingCourse.slug ?? ""} onChange={(e) => setEditingCourse({ ...editingCourse, slug: e.target.value })} placeholder="slug (e.g. python-advanced)" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            )}
            <input value={editingCourse.title ?? ""} onChange={(e) => setEditingCourse({ ...editingCourse, title: e.target.value })} placeholder="Course title" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <textarea rows={3} value={editingCourse.summary ?? ""} onChange={(e) => setEditingCourse({ ...editingCourse, summary: e.target.value })} placeholder="Course summary" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <div className="grid grid-cols-2 gap-2">
              <input value={editingCourse.level_range ?? ""} onChange={(e) => setEditingCourse({ ...editingCourse, level_range: e.target.value })} placeholder="Level range" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              <input type="number" min={1} value={editingCourse.estimated_minutes ?? 60} onChange={(e) => setEditingCourse({ ...editingCourse, estimated_minutes: Number(e.target.value) })} placeholder="Minutes" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditingCourse(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs font-bold">Cancel</button>
              <button type="button" onClick={() => void saveCourseForm()} disabled={working === "course-save"} className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950">Save</button>
            </div>
          </div>
        </div>
      )}
      {editingLesson && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-lg font-bold">{editingLesson.isNew ? "Create Lesson" : "Edit Lesson"}</h2>
              <button type="button" onClick={() => setEditingLesson(null)} className="rounded-lg border border-slate-700 p-1.5"><X className="size-4" /></button>
            </div>
            {editingLesson.isNew && (
              <div className="grid grid-cols-2 gap-2">
                <input value={editingLesson.slug ?? ""} onChange={(e) => setEditingLesson({ ...editingLesson, slug: e.target.value })} placeholder="slug" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
                <input value={editingLesson.topic_slug ?? ""} onChange={(e) => setEditingLesson({ ...editingLesson, topic_slug: e.target.value })} placeholder="topic_slug" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              </div>
            )}
            <input value={editingLesson.title ?? ""} onChange={(e) => setEditingLesson({ ...editingLesson, title: e.target.value })} placeholder="Lesson title" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <input value={editingLesson.summary ?? ""} onChange={(e) => setEditingLesson({ ...editingLesson, summary: e.target.value })} placeholder="Lesson summary" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <textarea rows={4} value={editingLesson.content ?? ""} onChange={(e) => setEditingLesson({ ...editingLesson, content: e.target.value })} placeholder="Lesson content" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <div className="grid grid-cols-3 gap-2">
              <select value={editingLesson.difficulty ?? "beginner"} onChange={(e) => setEditingLesson({ ...editingLesson, difficulty: e.target.value as Lesson["difficulty"] })} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm">
                <option value="beginner">beginner</option>
                <option value="intermediate">intermediate</option>
                <option value="advanced">advanced</option>
              </select>
              <input type="number" min={1} value={editingLesson.sequence ?? 1} onChange={(e) => setEditingLesson({ ...editingLesson, sequence: Number(e.target.value) })} placeholder="Sequence" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              <input type="number" min={1} value={editingLesson.estimated_minutes ?? 15} onChange={(e) => setEditingLesson({ ...editingLesson, estimated_minutes: Number(e.target.value) })} placeholder="Minutes" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditingLesson(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs font-bold">Cancel</button>
              <button type="button" onClick={() => void saveLessonForm()} disabled={working === "lesson-save"} className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950">Save</button>
            </div>
          </div>
        </div>
      )}

      {editingQuestion && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-lg font-bold">{editingQuestion.isNew ? "Create Question" : "Edit Question"}</h2>
              <button type="button" onClick={() => setEditingQuestion(null)} className="rounded-lg border border-slate-700 p-1.5"><X className="size-4" /></button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input value={editingQuestion.topic_slug ?? ""} onChange={(e) => setEditingQuestion({ ...editingQuestion, topic_slug: e.target.value })} placeholder="topic_slug" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              <input value={editingQuestion.topic_name ?? ""} onChange={(e) => setEditingQuestion({ ...editingQuestion, topic_name: e.target.value })} placeholder="topic_name" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            </div>
            <textarea rows={2} value={editingQuestion.question_text ?? ""} onChange={(e) => setEditingQuestion({ ...editingQuestion, question_text: e.target.value })} placeholder="Question text" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <textarea rows={3} value={(editingQuestion.options ?? []).join("\n")} onChange={(e) => setEditingQuestion({ ...editingQuestion, options: parseLines(e.target.value) })} placeholder="One option per line (2 to 4 options)" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <div className="grid grid-cols-3 gap-2">
              <input type="number" min={0} max={3} value={editingQuestion.correct_option_index ?? 0} onChange={(e) => setEditingQuestion({ ...editingQuestion, correct_option_index: Number(e.target.value) })} placeholder="Correct index (0-3)" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
              <select value={editingQuestion.difficulty ?? "medium"} onChange={(e) => setEditingQuestion({ ...editingQuestion, difficulty: e.target.value as Question["difficulty"] })} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm">
                <option value="easy">easy</option>
                <option value="medium">medium</option>
                <option value="difficult">difficult</option>
              </select>
              <input type="number" min={1} max={50} value={editingQuestion.marks ?? 1} onChange={(e) => setEditingQuestion({ ...editingQuestion, marks: Number(e.target.value) })} placeholder="Marks" className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            </div>
            <input value={editingQuestion.explanation ?? ""} onChange={(e) => setEditingQuestion({ ...editingQuestion, explanation: e.target.value })} placeholder="Explanation" className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditingQuestion(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs font-bold">Cancel</button>
              <button type="button" onClick={() => void saveQuestionForm()} disabled={working === "question-save"} className="rounded-lg bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950">Save</button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
