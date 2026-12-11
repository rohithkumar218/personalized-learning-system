import { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BadgeCheck,
  BookOpenCheck,
  CheckCircle2,
  Flame,
  LoaderCircle,
  Target,
  Trophy,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  fetchActivityTimeline,
  fetchAnalyticsSummary,
  fetchAssessmentHistory,
  fetchPersonalInsights,
  fetchTopicAnalytics,
  fetchWeeklyActivity,
  fetchXPHistory,
  type ActivityTimeline,
  type AnalyticsSummary,
  type AssessmentHistory,
  type PersonalInsights,
  type TopicAnalytics,
  type WeeklyActivity,
  type XPHistory,
} from "../lib/analytics";
import { ApiError } from "../lib/api";

function errorText(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not load your analytics.";
}

function trendLabel(trend: TopicAnalytics["trend"]): string {
  if (trend === "improving") return "Improving";
  if (trend === "declining") return "Declining";
  if (trend === "steady") return "Steady";
  return "Insufficient data";
}

export function AnalyticsPage() {
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [topics, setTopics] = useState<TopicAnalytics[]>([]);
  const [assessments, setAssessments] = useState<AssessmentHistory[]>([]);
  const [weekly, setWeekly] = useState<WeeklyActivity[]>([]);
  const [xpHistory, setXPHistory] = useState<XPHistory[]>([]);
  const [timeline, setTimeline] = useState<ActivityTimeline[]>([]);
  const [insights, setInsights] = useState<PersonalInsights | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    void (async () => {
      setLoading(true);
      setError("");
      try {
        const [
          nextSummary,
          nextTopics,
          nextAssessments,
          nextWeekly,
          nextXP,
          nextTimeline,
          nextInsights,
        ] = await Promise.all([
          fetchAnalyticsSummary(),
          fetchTopicAnalytics(),
          fetchAssessmentHistory(),
          fetchWeeklyActivity(56),
          fetchXPHistory(),
          fetchActivityTimeline(),
          fetchPersonalInsights(),
        ]);
        setSummary(nextSummary);
        setTopics(nextTopics);
        setAssessments(nextAssessments);
        setWeekly(nextWeekly);
        setXPHistory(nextXP);
        setTimeline(nextTimeline);
        setInsights(nextInsights);
      } catch (requestError) {
        setError(errorText(requestError));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading learning insights…
        </p>
      </main>
    );
  }

  if (error || !summary || !insights) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="flex items-start gap-2 text-red-800">
            <AlertCircle className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
            {error || "Analytics are unavailable."}
          </p>
        </section>
      </main>
    );
  }

  const assessmentChart = [...assessments]
    .reverse()
    .map((assessment, index) => ({
      name: `Attempt ${index + 1}`,
      score: assessment.score_percent,
      title: assessment.title,
    }));
  const topicChart = topics.map((topic) => ({
    topic: topic.topic_name,
    score: topic.latest_assessment_score ?? 0,
  }));
  const weeklyChart = weekly.map((day) => ({
    date: new Date(`${day.date}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
    lessons: day.lessons_completed,
    assessments: day.assessments_completed,
  }));
  const xpChart = [...xpHistory]
    .reverse()
    .reduce<Array<{ date: string; xp: number }>>((rows, item) => {
      const date = new Date(`${item.date}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" });
      const previous = rows[rows.length - 1];
      if (previous?.date === date) {
        previous.xp += item.xp_earned;
      } else {
        rows.push({ date, xp: (previous?.xp ?? 0) + item.xp_earned });
      }
      return rows;
    }, []);

  const stats = [
    { label: "Lessons completed", value: `${summary.lessons_completed}/${summary.lessons_total}`, icon: BookOpenCheck },
    { label: "Topic assessments", value: String(summary.topic_assessments_completed), icon: Target },
    { label: "Average assessment", value: summary.average_assessment_score === null ? "Not yet" : `${summary.average_assessment_score.toFixed(1)}%`, icon: Trophy },
    { label: "Current streak", value: `${summary.current_streak} days`, icon: Flame },
  ];

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-bold text-primary">Learning analytics</p>
          <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">Your progress insights</h1>
          <p className="mt-2 max-w-2xl leading-7 text-slate-600">
            Evidence from your assessments, lesson progress, XP, streak, and adaptive learning path.
          </p>
        </div>
        <Link
          to="/learning"
          className="inline-flex min-h-11 items-center gap-2 rounded-lg border border-indigo-200 px-4 text-sm font-bold text-primary hover:bg-indigo-50"
        >
          Open learning roadmap
          <ArrowRight className="size-4" aria-hidden="true" />
        </Link>
      </header>

      <section className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Learning analytics overview">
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

      <section className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          ["Overall progress", `${summary.overall_progress_percent.toFixed(1)}%`],
          ["Total XP", String(summary.total_xp)],
          ["Longest streak", `${summary.longest_streak} days`],
          ["Topics", `${summary.topics_completed}/${summary.topics_total} completed`],
        ].map(([label, value]) => (
          <article key={label} className="rounded-2xl border border-slate-200 bg-white p-5">
            <p className="text-sm font-semibold text-slate-500">{label}</p>
            <p className="mt-2 font-heading text-xl font-bold">{value}</p>
          </article>
        ))}
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-2">
        <article className="min-w-0 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Assessment performance over time</h2>
          {assessmentChart.length === 0 ? (
            <p className="mt-5 rounded-xl bg-slate-50 p-5 text-sm text-slate-600">No scored assessments yet.</p>
          ) : (
            <div className="mt-5 h-72" role="img" aria-label="Line chart of assessment scores over time">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={assessmentChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="score" name="Score %" stroke="#4f46e5" strokeWidth={3} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </article>

        <article className="min-w-0 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Topic proficiency comparison</h2>
          {topics.every((topic) => topic.latest_assessment_score === null) ? (
            <p className="mt-5 rounded-xl bg-slate-50 p-5 text-sm text-slate-600">Topic scores will appear after assessments.</p>
          ) : (
            <div className="mt-5 h-72" role="img" aria-label="Bar chart comparing current topic scores">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topicChart} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12 }} />
                  <YAxis type="category" dataKey="topic" width={120} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="score" name="Latest score %" fill="#0891b2" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </article>
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-2">
        <article className="min-w-0 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Weekly learning activity</h2>
          <div className="mt-5 h-72" role="img" aria-label="Bar chart of lesson and assessment activity">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={weeklyChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="lessons" name="Lessons" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="assessments" name="Assessments" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
        <article className="min-w-0 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">XP earned over time</h2>
          {xpChart.length === 0 ? (
            <p className="mt-5 rounded-xl bg-slate-50 p-5 text-sm text-slate-600">No XP activity yet.</p>
          ) : (
            <div className="mt-5 h-72" role="img" aria-label="Line chart of cumulative XP">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={xpChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="xp" name="Total XP" stroke="#059669" strokeWidth={3} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </article>
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-[1.15fr_.85fr]">
        <article className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Topic performance</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {topics.map((topic) => (
              <div key={topic.topic_slug} className="rounded-xl border border-indigo-100 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-heading font-bold">{topic.topic_name}</p>
                    <p className="mt-1 text-xs font-bold text-primary">{topic.current_proficiency}</p>
                  </div>
                  <span className="shrink-0 font-heading text-lg font-bold">
                    {topic.latest_assessment_score === null ? "—" : `${topic.latest_assessment_score.toFixed(1)}%`}
                  </span>
                </div>
                <p className="mt-3 text-xs leading-5 text-slate-600">{topic.explanation}</p>
                <div className="mt-3 flex flex-wrap gap-2 text-xs">
                  <span className="rounded-full bg-slate-100 px-2 py-1 font-bold">{trendLabel(topic.trend)}</span>
                  <span className="rounded-full bg-indigo-50 px-2 py-1 font-bold capitalize">{topic.recommended_difficulty}</span>
                  <span className="rounded-full bg-slate-100 px-2 py-1">
                    {topic.completed_lessons}/{topic.total_lessons} lessons
                  </span>
                </div>
              </div>
            ))}
          </div>
        </article>

        <article className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Personalized insights</h2>
          <div className="mt-4 space-y-4">
            {[
              ["Strong topics", insights.strong_topics, "text-green-800", "bg-green-50"],
              ["Topics to improve", insights.weak_topics, "text-orange-900", "bg-orange-50"],
              ["Improving", insights.improving_topics, "text-emerald-900", "bg-emerald-50"],
              ["Declining", insights.declining_topics, "text-red-900", "bg-red-50"],
            ].map(([label, values, text, background]) => (
              <div key={label as string} className={`rounded-xl ${background as string} p-4`}>
                <p className={`text-sm font-bold ${text as string}`}>{label as string}</p>
                <p className={`mt-1 text-sm leading-6 ${text as string}`}>
                  {Array.isArray(values) && values.length > 0 ? values.join(", ") : "No evidence in this category."}
                </p>
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-[.85fr_1.15fr]">
        <article className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Recommended next steps</h2>
          <div className="mt-4 space-y-3">
            {insights.recommendations.map((recommendation) => (
              <div key={recommendation.code} className="rounded-xl border border-indigo-100 p-4">
                <p className="font-heading font-bold">{recommendation.title}</p>
                <p className="mt-1 text-sm leading-6 text-slate-600">{recommendation.description}</p>
                {recommendation.lesson_slug && (
                  <Link
                    to={`/learning/lessons/${encodeURIComponent(recommendation.lesson_slug)}`}
                    className="mt-3 inline-flex min-h-11 items-center gap-2 text-sm font-bold text-primary"
                  >
                    Open lesson
                    <ArrowRight className="size-4" aria-hidden="true" />
                  </Link>
                )}
              </div>
            ))}
            {insights.recommendations.length === 0 && (
              <p className="text-sm leading-7 text-slate-600">Continue with the current adaptive learning path.</p>
            )}
          </div>
        </article>

        <article className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-6">
          <h2 className="font-heading text-xl font-bold">Recent learning activity</h2>
          {timeline.length === 0 ? (
            <p className="mt-4 rounded-xl bg-slate-50 p-4 text-sm text-slate-600">Learning activity will appear here.</p>
          ) : (
            <ol className="mt-4 space-y-3">
              {timeline.map((event) => (
                <li key={event.event_id} className="flex gap-3 border-b border-indigo-50 pb-3 last:border-b-0">
                  <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-indigo-50 text-primary">
                    {event.event_type === "lesson_completed"
                      ? <CheckCircle2 className="size-4" aria-hidden="true" />
                      : event.event_type === "xp_earned"
                        ? <BadgeCheck className="size-4" aria-hidden="true" />
                        : <Activity className="size-4" aria-hidden="true" />}
                  </span>
                  <div className="min-w-0">
                    <p className="font-semibold">{event.title}</p>
                    <p className="mt-1 text-xs leading-5 text-slate-600">
                      {event.description} · {new Date(event.occurred_at).toLocaleString()}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          )}
        </article>
      </section>
    </main>
  );
}
