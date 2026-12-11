import { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  BadgeCheck,
  BookOpen,
  CheckCircle2,
  CircleHelp,
  Clock3,
  LoaderCircle,
  LockKeyhole,
  RotateCw,
  Target,
  Trophy,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError, apiRequest } from "../lib/api";
import type { LearningPath } from "../lib/adaptive";
import {
  fetchCourseCatalog,
  fetchLearningCourse,
  fetchLearningProgress,
  type LearningCourse,
  type LearningProgress,
} from "../lib/learning";

function messageFrom(error: unknown, fallback: string): string {
  return error instanceof ApiError || error instanceof Error ? error.message : fallback;
}

function formatDifficulty(value: string | null): string {
  if (!value) return "Not assessed";
  return value.charAt(0).toUpperCase() + value.slice(1);
}

export function LearningPage() {
  const navigate = useNavigate();
  const [course, setCourse] = useState<LearningCourse | null>(null);
  const [path, setPath] = useState<LearningPath | null>(null);
  const [progress, setProgress] = useState<LearningProgress | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [startingTopic, setStartingTopic] = useState<string | null>(null);

  const loadLearning = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const catalog = await fetchCourseCatalog();
      const firstCourse = catalog[0];
      if (!firstCourse) {
        setError("There are no courses available yet.");
        return;
      }
      const [currentCourse, currentPath, currentProgress] = await Promise.all([
        fetchLearningCourse(firstCourse.slug),
        apiRequest<LearningPath>("/adaptive/paths/current"),
        fetchLearningProgress(),
      ]);
      setCourse(currentCourse);
      setPath(currentPath);
      setProgress(currentProgress);
    } catch (requestError) {
      if (requestError instanceof ApiError && requestError.status === 409) {
        navigate("/assessment/initial", { replace: true });
        return;
      }
      setError(messageFrom(requestError, "We could not load your learning plan."));
    } finally {
      setLoading(false);
    }
  }, [navigate]);

  useEffect(() => {
    void loadLearning();
  }, [loadLearning]);

  async function beginTopicAssessment(topicSlug: string) {
    setStartingTopic(topicSlug);
    setError("");
    try {
      const attempt = await apiRequest<{ attempt_id: string }>(
        `/learning/topics/${encodeURIComponent(topicSlug)}/assessment/start`,
        { method: "POST" },
      );
      navigate(`/learning/assessment-attempts/${encodeURIComponent(attempt.attempt_id)}`);
    } catch (requestError) {
      setError(messageFrom(requestError, "We could not start this topic check."));
    } finally {
      setStartingTopic(null);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Building your learning overview…
        </p>
      </main>
    );
  }

  if (error && (!course || !path || !progress)) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="text-red-800">{error}</p>
          <Button className="mt-5" variant="secondary" onClick={() => void loadLearning()}>
            Try again
          </Button>
        </section>
      </main>
    );
  }

  if (!course || !path || !progress) return null;

  const nextLesson = path.items.find(
    (item) => item.status === "recommended" || item.status === "in_progress",
  );
  const stats = [
    { label: "Course progress", value: `${course.completed_lessons} / ${course.total_lessons}`, icon: BookOpen },
    { label: "Current level", value: path.overall_proficiency_level, icon: Trophy },
    { label: "Topic checks", value: String(progress.summary.completed_topic_assessments), icon: CircleHelp },
    { label: "Saved lessons", value: String(progress.summary.bookmarked_lessons), icon: BadgeCheck },
  ];

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold text-primary">Your learning space</p>
          <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">{course.title}</h1>
          <p className="mt-3 max-w-3xl leading-7 text-slate-600">{course.summary}</p>
        </div>
        <Button
          variant="secondary"
          onClick={() => void loadLearning()}
          disabled={loading}
        >
          <RotateCw className={`size-4 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
          Refresh progress
        </Button>
      </header>

      {error && (
        <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </p>
      )}

      <section className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Course progress">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <article key={stat.label} className="rounded-2xl border border-indigo-100 bg-white p-5 shadow-card">
              <span className="grid size-10 place-items-center rounded-xl bg-indigo-50 text-primary">
                <Icon className="size-5" aria-hidden="true" />
              </span>
              <p className="mt-4 font-heading text-2xl font-bold">{stat.value}</p>
              <p className="mt-1 text-sm font-semibold text-slate-500">{stat.label}</p>
            </article>
          );
        })}
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-[1.25fr_.75fr]">
        <article className="rounded-2xl border border-indigo-100 bg-white p-6 sm:p-7">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-sm font-bold text-slate-500">Recommended next</p>
              <h2 className="mt-2 font-heading text-2xl font-bold">
                {nextLesson?.title ?? "Your course is ready to explore"}
              </h2>
              <p className="mt-2 max-w-xl leading-7 text-slate-600">
                {nextLesson?.recommendation_reason ??
                  "Open the course roadmap to review your topic recommendations."}
              </p>
            </div>
            {nextLesson && (
              <Button asChild>
                <Link to={`/learning/lessons/${encodeURIComponent(nextLesson.lesson_slug)}`}>
                  Continue lesson
                  <ArrowRight className="size-4" aria-hidden="true" />
                </Link>
              </Button>
            )}
          </div>
          <div className="mt-6">
            <div className="mb-2 flex justify-between text-sm font-semibold text-slate-600">
              <span>Overall completion</span>
              <span>{Math.round(Number(course.progress_percent))}%</span>
            </div>
            <div
              className="h-3 overflow-hidden rounded-full bg-indigo-100"
              role="progressbar"
              aria-label="Course completion"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(Number(course.progress_percent))}
            >
              <div
                className="h-full rounded-full bg-primary transition-[width] duration-300"
                style={{ width: `${Math.min(100, Math.max(0, Number(course.progress_percent)))}%` }}
              />
            </div>
          </div>
        </article>
        <article className="rounded-2xl border border-indigo-100 bg-white p-6">
          <div className="flex items-center gap-3">
            <span className="grid size-10 place-items-center rounded-xl bg-orange-50 text-orange-700">
              <Target className="size-5" aria-hidden="true" />
            </span>
            <div>
              <h2 className="font-heading text-xl font-bold">Your strengths and focus areas</h2>
              <p className="text-sm text-slate-600">From your latest scored work</p>
            </div>
          </div>
          <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
            <div>
              <h3 className="text-sm font-bold text-emerald-800">Strong topics</h3>
              <p className="mt-1 text-sm leading-6 text-slate-700">
                {path.strong_topics.length ? path.strong_topics.join(", ") : "No strong topics recorded yet."}
              </p>
            </div>
            <div>
              <h3 className="text-sm font-bold text-amber-800">Topics to revisit</h3>
              <p className="mt-1 text-sm leading-6 text-slate-700">
                {path.weak_topics.length ? path.weak_topics.join(", ") : "No topics currently need revision."}
              </p>
            </div>
          </div>
        </article>
      </section>

      <section className="mt-9" aria-labelledby="roadmap-title">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-sm font-bold text-primary">Personalized roadmap</p>
            <h2 id="roadmap-title" className="mt-1 font-heading text-2xl font-bold">Topics and lessons</h2>
          </div>
          <span className="flex items-center gap-2 text-sm text-slate-600">
            <Clock3 className="size-4" aria-hidden="true" />
            Self-paced course
          </span>
        </div>

        <div className="mt-5 grid gap-5">
          {course.topics.map((topic, topicIndex) => (
            <article key={topic.slug} className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
              <header className="flex flex-col justify-between gap-3 border-b border-indigo-50 pb-4 sm:flex-row sm:items-start">
                <div>
                  <p className="text-xs font-bold text-slate-500">Topic {topicIndex + 1}</p>
                  <h3 className="mt-1 font-heading text-xl font-bold">{topic.name}</h3>
                  <p className="mt-1 max-w-3xl text-sm leading-6 text-slate-600">{topic.description}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-semibold text-primary">
                    {topic.score_percent === null
                      ? "Not assessed"
                      : `${Number(topic.score_percent).toFixed(0)}% · ${topic.classification?.replace(/_/g, " ")}`}
                  </span>
                  <Button
                    variant="secondary"
                    onClick={() => void beginTopicAssessment(topic.slug)}
                    disabled={startingTopic !== null}
                  >
                    {startingTopic === topic.slug ? (
                      <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <CircleHelp className="size-4" aria-hidden="true" />
                    )}
                    {startingTopic === topic.slug ? "Starting…" : "Topic check"}
                  </Button>
                </div>
              </header>
              {topic.recommendation_reason && (
                <p className="mt-4 rounded-xl bg-indigo-50/70 px-4 py-3 text-sm leading-6 text-slate-700">
                  {topic.recommendation_reason}
                </p>
              )}
              <ol className="mt-4 grid gap-3 sm:grid-cols-2">
                {topic.lessons.map((lesson) => {
                  const Icon = lesson.is_locked
                    ? LockKeyhole
                    : lesson.status === "completed"
                      ? CheckCircle2
                      : BookOpen;
                  return (
                    <li key={lesson.slug}>
                      {lesson.is_locked ? (
                        <div className="flex h-full gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
                          <Icon className="mt-0.5 size-5 shrink-0 text-slate-500" aria-hidden="true" />
                          <div>
                            <p className="font-semibold text-slate-700">{lesson.title}</p>
                            <p className="mt-1 text-sm text-slate-600">{lesson.lock_reason}</p>
                          </div>
                        </div>
                      ) : (
                        <Link
                          to={`/learning/lessons/${encodeURIComponent(lesson.slug)}`}
                          className="flex h-full gap-3 rounded-xl border border-indigo-100 p-4 transition-colors hover:border-primary hover:bg-indigo-50/50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200"
                        >
                          <Icon className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
                          <span className="min-w-0">
                            <span className="block font-semibold text-ink">{lesson.title}</span>
                            <span className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-slate-600">
                              <span>{formatDifficulty(lesson.difficulty)}</span>
                              <span>{lesson.estimated_minutes} min</span>
                              {lesson.is_bookmarked && <span>Saved</span>}
                              {lesson.reading_progress_percent > 0 &&
                                lesson.reading_progress_percent < 100 && (
                                  <span>{lesson.reading_progress_percent}% read</span>
                                )}
                              {lesson.status === "recommended" && <span className="font-bold text-primary">Recommended next</span>}
                              {lesson.status === "completed" && <span className="font-bold text-emerald-800">Completed</span>}
                            </span>
                          </span>
                        </Link>
                      )}
                    </li>
                  );
                })}
              </ol>
            </article>
          ))}
        </div>
      </section>

      <section className="mt-9 grid gap-6 lg:grid-cols-2">
        <article className="rounded-2xl border border-indigo-100 bg-white p-6">
          <h2 className="font-heading text-xl font-bold">Saved for later</h2>
          {progress.bookmarks.length ? (
            <ul className="mt-4 divide-y divide-indigo-50">
              {progress.bookmarks.map((bookmark) => (
                <li key={bookmark.lesson_slug} className="py-3 first:pt-0 last:pb-0">
                  <Link
                    to={`/learning/lessons/${encodeURIComponent(bookmark.lesson_slug)}`}
                    className="flex items-center justify-between gap-3 font-semibold text-primary hover:underline"
                  >
                    <span>{bookmark.lesson_title}</span>
                    <ArrowRight className="size-4 shrink-0" aria-hidden="true" />
                  </Link>
                  <p className="mt-1 text-sm text-slate-600">{bookmark.topic_name}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm leading-6 text-slate-600">
              Bookmark a lesson while studying and it will appear here.
            </p>
          )}
        </article>

        <article className="rounded-2xl border border-indigo-100 bg-white p-6">
          <h2 className="font-heading text-xl font-bold">Recent topic checks</h2>
          {progress.recent_topic_assessments.length ? (
            <ul className="mt-4 divide-y divide-indigo-50">
              {progress.recent_topic_assessments.map((result) => (
                <li key={result.attempt_id} className="flex items-center justify-between gap-4 py-3 first:pt-0 last:pb-0">
                  <div>
                    <p className="font-semibold">{result.topic_name}</p>
                    <p className="mt-1 text-sm text-slate-600">
                      {formatDifficulty(result.difficulty)} · {new Date(result.submitted_at).toLocaleDateString()}
                    </p>
                  </div>
                  <Link
                    to={`/learning/assessment-results/${encodeURIComponent(result.attempt_id)}`}
                    className="rounded-lg px-3 py-2 text-sm font-bold text-primary hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200"
                  >
                    {Number(result.score_percent).toFixed(0)}% · Review
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm leading-6 text-slate-600">
              Topic checks and their explanations will appear here after submission.
            </p>
          )}
        </article>
      </section>
    </main>
  );
}
