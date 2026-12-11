import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  BadgeCheck,
  BookOpenCheck,
  Check,
  CircleDot,
  Clock3,
  Flame,
  LoaderCircle,
  LockKeyhole,
  MessageCircle,
  RefreshCw,
  Target,
  Trophy,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/ui/button";
import { apiRequest, ApiError } from "../lib/api";
import type { LearningPath, LearningPathItem } from "../lib/adaptive";
import type { AssessmentResult, InitialAssessmentStatus } from "../lib/assessments";
import { fetchGamificationSummary, type GamificationSummary } from "../lib/gamification";

function getErrorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError || error instanceof Error ? error.message : fallback;
}

function statusLabel(status: LearningPathItem["status"]): string {
  switch (status) {
    case "recommended":
      return "Recommended next";
    case "in_progress":
      return "In progress";
    case "completed":
      return "Completed";
    case "locked":
      return "Locked by prerequisites";
    default:
      return "Up next";
  }
}

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [result, setResult] = useState<AssessmentResult | null>(null);
  const [path, setPath] = useState<LearningPath | null>(null);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState<string | null>(null);
  const [openLesson, setOpenLesson] = useState<string | null>(null);
  const [gamification, setGamification] = useState<GamificationSummary | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const status = await apiRequest<InitialAssessmentStatus>("/assessments/initial/status");
      if (status.status !== "completed") {
        navigate("/assessment/initial", { replace: true });
        return;
      }
      const [latestResult, currentPath, gamificationSummary] = await Promise.all([
        apiRequest<AssessmentResult>("/assessments/results/latest"),
        apiRequest<LearningPath>("/adaptive/paths/current"),
        fetchGamificationSummary(),
      ]);
      setResult(latestResult);
      setPath(currentPath);
      setGamification(gamificationSummary);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "We could not load your learning dashboard."));
    } finally {
      setLoading(false);
    }
  }, [navigate]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  async function refreshRecommendations() {
    setWorking("refresh");
    setActionError("");
    setSuccessMessage("");
    try {
      const refreshedPath = await apiRequest<LearningPath>("/adaptive/paths/refresh", {
        method: "POST",
      });
      setPath(refreshedPath);
      setSuccessMessage("Your roadmap has been refreshed using your latest results and progress.");
    } catch (requestError) {
      setActionError(getErrorMessage(requestError, "We could not refresh your recommendations."));
    } finally {
      setWorking(null);
    }
  }

  async function updateProgress(item: LearningPathItem, status: "in_progress" | "completed") {
    setWorking(item.lesson_slug);
    setActionError("");
    setSuccessMessage("");
    try {
      const updatedPath = await apiRequest<LearningPath>(
        `/adaptive/lessons/${encodeURIComponent(item.lesson_slug)}/progress`,
        {
          method: "PATCH",
          body: JSON.stringify({ status }),
        },
      );
      setPath(updatedPath);
      if (status === "completed") {
        setOpenLesson(null);
        setSuccessMessage("Lesson completed. Your next recommendations have been recalculated.");
      } else {
        setSuccessMessage("Lesson progress saved.");
      }
    } catch (requestError) {
      setActionError(getErrorMessage(requestError, "We could not save this lesson's progress."));
    } finally {
      setWorking(null);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading your personalized learning path…
        </p>
      </main>
    );
  }

  if (error || !result || !path) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="flex items-start gap-2 text-red-800">
            <AlertCircle className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
            {error || "Your personalized learning path is not available yet."}
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => void loadDashboard()}>
              Try again
            </Button>
            <Button asChild>
              <Link to="/assessment/initial">Return to assessment</Link>
            </Button>
          </div>
        </section>
      </main>
    );
  }

  const recommendedTopicCount = path.topic_recommendations.filter((topic) => topic.is_recommended).length;
  const stats = [
    { label: "Current level", value: path.overall_proficiency_level, icon: BookOpenCheck },
    { label: "Diagnostic score", value: `${Number(result.score_percent).toFixed(1)}%`, icon: Trophy },
    {
      label: "Learning progress",
      value: `${path.completed_lessons} / ${path.total_lessons}`,
      icon: Check,
    },
    { label: "Topics with a next step", value: String(recommendedTopicCount), icon: Target },
  ];
  const nextLesson = path.items.find((item) => item.status === "recommended" || item.status === "in_progress");

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-bold text-primary">Your adaptive learning plan</p>
          <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">
            Welcome, {user?.full_name.split(" ")[0]}
          </h1>
          <p className="mt-2 max-w-2xl leading-7 text-slate-600">
            A roadmap shaped by your diagnostic results, topic strengths, prerequisites, and completed lessons.
          </p>
        </div>
        <Button
          variant="secondary"
          onClick={() => void refreshRecommendations()}
          disabled={working !== null}
        >
          {working === "refresh"
            ? <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
            : <RefreshCw className="size-4" aria-hidden="true" />}
          Refresh roadmap
        </Button>
      </header>

      {actionError && (
        <p role="alert" className="mt-5 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          {actionError}
        </p>
      )}
      {successMessage && (
        <p role="status" className="mt-5 flex items-start gap-2 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-900">
          <BadgeCheck className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          {successMessage}
        </p>
      )}

      <section className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Learning overview">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <article key={stat.label} className="rounded-2xl border border-indigo-100 bg-white p-5 shadow-card">
              <span className="grid size-10 place-items-center rounded-xl bg-indigo-50 text-primary">
                <Icon className="size-5" aria-hidden="true" />
              </span>
              <p className="mt-5 font-heading text-2xl font-bold sm:text-3xl">{stat.value}</p>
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
                {nextLesson?.title ?? "Choose a topic to keep exploring"}
              </h2>
              <p className="mt-2 text-sm font-semibold text-primary">
                {nextLesson?.topic_name ?? "Your current roadmap is up to date"}
              </p>
            </div>
            {nextLesson && (
              <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold capitalize text-primary">
                {nextLesson.difficulty}
              </span>
            )}
          </div>
          <p className="mt-4 leading-7 text-slate-600">
            {nextLesson?.recommendation_reason
              ?? "Complete another scored assessment or refresh your roadmap after recording learning progress."}
          </p>
          <div className="mt-6">
            <div className="flex items-center justify-between gap-3 text-sm">
              <span className="font-bold">Course lessons completed</span>
              <span className="tabular-nums text-slate-600">
                {path.completed_lessons} of {path.total_lessons}
              </span>
            </div>
            <div
              className="mt-2 h-2.5 overflow-hidden rounded-full bg-slate-100"
              role="progressbar"
              aria-label="Overall course lesson progress"
              aria-valuemin={0}
              aria-valuemax={path.total_lessons}
              aria-valuenow={path.completed_lessons}
            >
              <div
                className="h-full rounded-full bg-primary transition-[width] duration-300"
                style={{ width: `${path.overall_progress_percent}%` }}
              />
            </div>
          </div>
          {nextLesson && (
            <button
              type="button"
              onClick={() => {
                setOpenLesson(nextLesson.lesson_slug);
                document.getElementById(`lesson-${nextLesson.id}`)?.scrollIntoView({
                  behavior: "smooth",
                  block: "center",
                });
              }}
              className="mt-5 inline-flex min-h-11 items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-bold text-white transition-colors hover:bg-indigo-800 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200"
            >
              Open next lesson
              <ArrowRight className="size-4" aria-hidden="true" />
            </button>
          )}
        </article>

        <article className="rounded-2xl border border-indigo-100 bg-white p-6 sm:p-7">
          <h2 className="font-heading text-xl font-bold">Your topic profile</h2>
          <div className="mt-4 space-y-3">
            {path.topic_recommendations.map((topic) => (
              <div key={topic.topic_slug} className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold">{topic.topic_name}</p>
                  <p className="text-xs capitalize text-slate-500">
                    {topic.classification.replace("_", " ")} · {topic.recommended_difficulty}
                  </p>
                </div>
                <span className="shrink-0 text-sm font-bold tabular-nums">
                  {topic.score_percent === null ? "—" : `${Number(topic.score_percent).toFixed(0)}%`}
                </span>
              </div>
            ))}
          </div>
          <Link
            to={`/assessment/results/${result.id}`}
            className="mt-5 inline-flex min-h-11 items-center gap-2 text-sm font-bold text-primary underline decoration-indigo-200 underline-offset-4 hover:text-indigo-900 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-100"
          >
            View diagnostic breakdown
            <ArrowRight className="size-4" aria-hidden="true" />
          </Link>
        </article>
      </section>

      {gamification && (
        <section className="mt-6 grid gap-4 lg:grid-cols-[.85fr_1.15fr]">
          <article className="rounded-2xl border border-amber-200 bg-amber-50 p-6">
            <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1 xl:grid-cols-3">
              <div>
                <span className="grid size-10 place-items-center rounded-xl bg-white text-amber-700">
                  <Trophy className="size-5" aria-hidden="true" />
                </span>
                <p className="mt-3 font-heading text-2xl font-bold">{gamification.profile.total_xp} XP</p>
                <p className="text-sm font-semibold text-amber-900">Level {gamification.profile.level}</p>
              </div>
              <div>
                <span className="grid size-10 place-items-center rounded-xl bg-white text-orange-700">
                  <Flame className="size-5" aria-hidden="true" />
                </span>
                <p className="mt-3 font-heading text-2xl font-bold">{gamification.profile.current_streak} days</p>
                <p className="text-sm font-semibold text-orange-900">Best: {gamification.profile.longest_streak}</p>
              </div>
              <div>
                <span className="grid size-10 place-items-center rounded-xl bg-white text-primary">
                  <BadgeCheck className="size-5" aria-hidden="true" />
                </span>
                <p className="mt-3 font-heading text-2xl font-bold">
                  {gamification.achievements.filter((item) => item.unlocked).length}/{gamification.achievements.length}
                </p>
                <p className="text-sm font-semibold text-indigo-900">Achievements</p>
              </div>
            </div>
            <Link
              to="/leaderboard"
              className="mt-5 inline-flex min-h-11 items-center gap-2 rounded-lg bg-white px-4 text-sm font-bold text-primary hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-100"
            >
              View leaderboard
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          </article>

          <article className="rounded-2xl border border-indigo-100 bg-white p-6">
            <div className="flex items-center justify-between gap-3">
              <h2 className="font-heading text-xl font-bold">Daily and weekly challenges</h2>
              <Link to="/leaderboard" className="text-sm font-bold text-primary hover:underline">Leaderboard</Link>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {gamification.challenges.map((challenge) => {
                const percent = Math.min(100, Math.round((challenge.progress_count / challenge.target_count) * 100));
                return (
                  <div key={challenge.slug} className="rounded-xl border border-indigo-100 p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-bold capitalize text-primary">{challenge.period}</p>
                        <h3 className="mt-1 font-heading text-base font-bold">{challenge.title}</h3>
                      </div>
                      <span className="shrink-0 rounded-full bg-amber-100 px-2 py-1 text-xs font-bold text-amber-900">
                        +{challenge.xp_reward} XP
                      </span>
                    </div>
                    <p className="mt-2 text-xs leading-5 text-slate-600">{challenge.description}</p>
                    <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100">
                      <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
                    </div>
                    <p className="mt-2 text-xs font-bold text-slate-600">
                      {challenge.progress_count}/{challenge.target_count}
                      {challenge.status === "completed" ? " · Completed" : ""}
                    </p>
                  </div>
                );
              })}
              {gamification.challenges.length === 0 && (
                <p className="text-sm text-slate-600">No challenges are active in this period.</p>
              )}
            </div>
          </article>
        </section>
      )}

      {gamification && (
        <section className="mt-6 grid gap-4 lg:grid-cols-[1.15fr_.85fr]">
          <article className="rounded-2xl border border-indigo-100 bg-white p-6">
            <h2 className="font-heading text-xl font-bold">Achievement collection</h2>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {gamification.achievements.map((achievement) => (
                <div
                  key={achievement.slug}
                  className={`rounded-xl border p-4 ${
                    achievement.unlocked
                      ? "border-amber-200 bg-amber-50"
                      : "border-slate-200 bg-slate-50 opacity-75"
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <span className={`grid size-10 shrink-0 place-items-center rounded-xl ${
                      achievement.unlocked ? "bg-white text-amber-700" : "bg-white text-slate-400"
                    }`}>
                      <BadgeCheck className="size-5" aria-hidden="true" />
                    </span>
                    <div>
                      <p className="font-heading font-bold">{achievement.name}</p>
                      <p className="mt-1 text-xs leading-5 text-slate-600">{achievement.description}</p>
                      {achievement.unlocked && achievement.unlocked_at && (
                        <p className="mt-2 text-xs font-bold text-amber-900">
                          Unlocked {new Date(achievement.unlocked_at).toLocaleDateString()}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </article>
          <article className="rounded-2xl border border-indigo-100 bg-white p-6">
            <h2 className="font-heading text-xl font-bold">Recent XP activity</h2>
            {gamification.recent_xp.length > 0 ? (
              <ul className="mt-4 space-y-3">
                {gamification.recent_xp.slice(0, 5).map((activity) => (
                  <li key={activity.id} className="flex items-center justify-between gap-3 border-b border-indigo-50 pb-3 last:border-b-0">
                    <p className="text-sm leading-5 text-slate-700">{activity.description}</p>
                    <span className="shrink-0 rounded-full bg-green-100 px-2.5 py-1 text-xs font-bold text-green-900">
                      +{activity.xp_delta} XP
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-4 text-sm leading-7 text-slate-600">Complete a lesson or assessment to earn XP.</p>
            )}
          </article>
        </section>
      )}

      <section className="mt-6">
        <article className="flex flex-col justify-between gap-5 rounded-2xl border border-indigo-100 bg-gradient-to-br from-white to-indigo-50 p-6 sm:flex-row sm:items-center">
          <div className="flex items-start gap-4">
            <span className="grid size-12 shrink-0 place-items-center rounded-2xl bg-primary text-white">
              <MessageCircle className="size-6" aria-hidden="true" />
            </span>
            <div>
              <p className="text-sm font-bold text-primary">AI Chat Buddy</p>
              <h2 className="mt-1 font-heading text-xl font-bold">Get a hint or explain a difficult concept</h2>
              <p className="mt-2 max-w-2xl leading-7 text-slate-600">
                Your tutor uses your proficiency, learning path, progress, and current course context.
              </p>
            </div>
          </div>
          <Button asChild>
            <Link to="/chat">
              Open Chat Buddy
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          </Button>
        </article>
      </section>

      <section className="mt-6 grid gap-4 sm:grid-cols-2">
        <article className="rounded-2xl border border-green-200 bg-green-50 p-6">
          <h2 className="font-heading text-xl font-bold text-green-950">High-performing topics</h2>
          {path.strong_topics.length > 0
            ? <p className="mt-3 leading-7 text-green-900">{path.strong_topics.join(", ")}</p>
            : <p className="mt-3 leading-7 text-green-900">Your strengths will appear as you build proficiency.</p>}
        </article>
        <article className="rounded-2xl border border-orange-200 bg-orange-50 p-6">
          <h2 className="font-heading text-xl font-bold text-orange-950">Topics to reinforce</h2>
          {path.weak_topics.length > 0
            ? <p className="mt-3 leading-7 text-orange-950">{path.weak_topics.join(", ")}</p>
            : <p className="mt-3 leading-7 text-orange-950">No topics currently need revision. Explore the advanced recommendations below.</p>}
        </article>
      </section>

      <section id="learning-roadmap" className="mt-8 scroll-mt-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <p className="text-sm font-bold text-primary">Version {path.version}</p>
            <h2 className="mt-1 font-heading text-2xl font-bold sm:text-3xl">Your personalized roadmap</h2>
          </div>
          <p className="text-sm text-slate-500">
            Updated {new Date(path.generated_at).toLocaleDateString()}
          </p>
        </div>

        {path.items.length === 0 ? (
          <article className="mt-5 rounded-2xl border border-indigo-100 bg-white p-6">
            <p className="font-semibold">You have completed the currently recommended lessons.</p>
            <p className="mt-2 leading-7 text-slate-600">
              Your topic proficiency will be recalculated when a new scored assessment is available.
            </p>
          </article>
        ) : (
          <ol className="mt-5 space-y-4">
            {path.items.map((item) => {
              const isOpen = openLesson === item.lesson_slug;
              const isBusy = working === item.lesson_slug;
              const statusIcon = item.status === "completed"
                ? Check
                : item.status === "locked"
                  ? LockKeyhole
                  : item.status === "in_progress"
                    ? LoaderCircle
                    : CircleDot;
              const StatusIcon = statusIcon;
              return (
                <li key={item.id}>
                  <article
                    id={`lesson-${item.id}`}
                    className={`rounded-2xl border bg-white p-5 shadow-card transition-colors sm:p-6 ${
                      item.is_locked ? "border-slate-200" : "border-indigo-100"
                    }`}
                  >
                    <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
                      <span className={`grid size-11 shrink-0 place-items-center rounded-xl ${
                        item.status === "completed"
                          ? "bg-green-50 text-green-800"
                          : item.is_locked
                            ? "bg-slate-100 text-slate-500"
                            : "bg-indigo-50 text-primary"
                      }`}>
                        <StatusIcon
                          className={`size-5 ${item.status === "in_progress" && isBusy ? "animate-spin" : ""}`}
                          aria-hidden="true"
                        />
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-xs font-bold text-slate-500">Step {item.position}</span>
                          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold capitalize text-slate-700">
                            {item.difficulty}
                          </span>
                          <span className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-bold text-primary">
                            {item.topic_name}
                          </span>
                        </div>
                        <h3 className="mt-2 font-heading text-xl font-bold">{item.title}</h3>
                        <p className="mt-2 leading-6 text-slate-600">{item.summary}</p>
                        <p className="mt-3 text-sm leading-6 text-slate-600">{item.recommendation_reason}</p>
                        {item.lock_reason && (
                          <p className="mt-3 flex items-start gap-2 text-sm font-semibold text-slate-600">
                            <LockKeyhole className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                            {item.lock_reason}
                          </p>
                        )}
                        <div className="mt-4 flex flex-wrap items-center gap-3">
                          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                            <Clock3 className="size-3.5" aria-hidden="true" />
                            {item.estimated_minutes} min
                          </span>
                          <span className="text-xs font-bold text-slate-600">{statusLabel(item.status)}</span>
                          {!item.is_locked && item.status !== "completed" && (
                            <button
                              type="button"
                              aria-expanded={isOpen}
                              aria-controls={`lesson-content-${item.id}`}
                              onClick={() => setOpenLesson(isOpen ? null : item.lesson_slug)}
                              className="ml-auto inline-flex min-h-10 items-center rounded-lg border border-indigo-200 px-4 text-sm font-bold text-primary transition-colors hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-100"
                            >
                              {isOpen ? "Close lesson" : "Open lesson"}
                            </button>
                          )}
                          {item.status === "recommended" || item.status === "upcoming" ? (
                            !item.is_locked && (
                              <Button
                                onClick={() => void updateProgress(item, "in_progress")}
                                disabled={working !== null}
                              >
                                {isBusy && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
                                Start lesson
                              </Button>
                            )
                          ) : item.status === "in_progress" ? (
                            <Button
                              onClick={() => void updateProgress(item, "completed")}
                              disabled={working !== null}
                            >
                              {isBusy
                                ? <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
                                : <Check className="size-4" aria-hidden="true" />}
                              Mark complete
                            </Button>
                          ) : null}
                        </div>
                      </div>
                    </div>

                    {isOpen && !item.is_locked && (
                      <div id={`lesson-content-${item.id}`} className="mt-6 border-t border-slate-100 pt-5">
                        <div className="prose max-w-none whitespace-pre-line leading-7 text-slate-700">
                          {item.content}
                        </div>
                        <h4 className="mt-5 font-heading text-lg font-bold">Learning objectives</h4>
                        <ul className="mt-2 list-disc space-y-1 pl-5 leading-6 text-slate-700">
                          {item.learning_objectives.map((objective) => <li key={objective}>{objective}</li>)}
                        </ul>
                        <h4 className="mt-5 font-heading text-lg font-bold">Practice exercises</h4>
                        <ol className="mt-2 list-decimal space-y-2 pl-5 leading-6 text-slate-700">
                          {item.practice_exercises.map((exercise) => <li key={exercise}>{exercise}</li>)}
                        </ol>
                        <p className="mt-5 rounded-xl bg-canvas p-4 text-sm leading-6 text-slate-700">
                          <span className="font-bold">Assessment suggestion: </span>
                          {item.assessment_recommendation}
                        </p>
                      </div>
                    )}
                  </article>
                </li>
              );
            })}
          </ol>
        )}
      </section>
    </main>
  );
}
