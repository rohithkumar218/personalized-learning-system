import { useEffect, useState } from "react";
import { ArrowRight, BadgeCheck, CircleAlert, LoaderCircle, Target, Trophy } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { apiRequest, ApiError } from "../lib/api";
import type { AssessmentResult, Proficiency, TopicPerformance } from "../lib/assessments";

const proficiencyDescriptions: Record<Proficiency, string> = {
  Beginner: "You are building your programming foundation. Start with the core concepts and practise one step at a time.",
  Moderate: "You understand many core ideas. Review developing topics and strengthen them with regular practice.",
  Advanced: "You showed a strong grasp of the fundamentals. Keep stretching your skills with more challenging problems.",
};

function performanceLabel(topic: TopicPerformance): string {
  if (topic.performance === "strong") return "Strong";
  if (topic.performance === "needs_practice") return "Needs practice";
  return "Developing";
}

export function AssessmentResultsPage() {
  const { resultId } = useParams<{ resultId: string }>();
  const [result, setResult] = useState<AssessmentResult | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!resultId) {
      setError("Assessment result not found.");
      setLoading(false);
      return;
    }

    let active = true;
    void apiRequest<AssessmentResult>(`/assessments/results/${resultId}`)
      .then((response) => {
        if (active) setResult(response);
      })
      .catch((requestError) => {
        if (active) {
          setError(
            requestError instanceof ApiError
              ? requestError.message
              : "We could not load your assessment result.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [resultId]);

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading your results…
        </p>
      </main>
    );
  }

  if (error || !result) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="flex items-start gap-2 text-red-800">
            <CircleAlert className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
            {error || "Assessment result not found."}
          </p>
          <Button asChild variant="secondary" className="mt-5">
            <Link to="/dashboard">Return to dashboard</Link>
          </Button>
        </section>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="max-w-3xl">
        <p className="text-sm font-bold text-primary">Your diagnostic results</p>
        <h1 className="mt-2 font-heading text-3xl font-bold sm:text-4xl">A clear starting point for your learning</h1>
        <p className="mt-3 leading-7 text-slate-600">
          This assessment reflects the answers you submitted. Use the topic breakdown to decide what to practise next.
        </p>
      </header>

      <section className="mt-7 grid gap-4 md:grid-cols-[1.2fr_.8fr]">
        <article className="rounded-2xl border border-indigo-100 bg-white p-6 shadow-card sm:p-8">
          <div className="flex items-start gap-4">
            <span className="grid size-12 shrink-0 place-items-center rounded-xl bg-indigo-50 text-primary">
              <Trophy className="size-6" aria-hidden="true" />
            </span>
            <div>
              <p className="text-sm font-bold text-slate-500">Your programming fundamentals level</p>
              <h2 className="mt-1 font-heading text-3xl font-bold">{result.proficiency_level}</h2>
              <p className="mt-2 max-w-xl leading-6 text-slate-600">{proficiencyDescriptions[result.proficiency_level]}</p>
            </div>
          </div>
          <div className="mt-7 flex items-end justify-between gap-4">
            <p className="font-heading text-5xl font-bold tabular-nums text-primary">
              {Number(result.score_percent).toFixed(1)}<span className="text-2xl">%</span>
            </p>
            <p className="pb-1 text-right text-sm text-slate-600">
              {result.earned_marks} of {result.total_marks} marks
            </p>
          </div>
          <div
            className="mt-3 h-3 overflow-hidden rounded-full bg-slate-100"
            role="progressbar"
            aria-label="Overall assessment score"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Number(result.score_percent)}
          >
            <div className="h-full rounded-full bg-primary" style={{ width: `${result.score_percent}%` }} />
          </div>
          <p className="mt-4 leading-7 text-slate-600">{result.recommendation}</p>
        </article>

        <article className="rounded-2xl border border-indigo-100 bg-white p-6">
          <h2 className="font-heading text-xl font-bold">Assessment summary</h2>
          <dl className="mt-5 grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-slate-50 p-4">
              <dt className="text-xs font-semibold text-slate-500">Correct</dt>
              <dd className="mt-1 font-heading text-2xl font-bold text-green-800">{result.correct_answers}</dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-4">
              <dt className="text-xs font-semibold text-slate-500">Incorrect</dt>
              <dd className="mt-1 font-heading text-2xl font-bold text-red-800">{result.incorrect_answers}</dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-4">
              <dt className="text-xs font-semibold text-slate-500">Attempted</dt>
              <dd className="mt-1 font-heading text-2xl font-bold">{result.attempted_questions} / {result.total_questions}</dd>
            </div>
            <div className="rounded-xl bg-slate-50 p-4">
              <dt className="text-xs font-semibold text-slate-500">Unanswered</dt>
              <dd className="mt-1 font-heading text-2xl font-bold">{result.unanswered_questions}</dd>
            </div>
          </dl>
        </article>
      </section>

      <section className="mt-6 rounded-2xl border border-indigo-100 bg-white p-6 sm:p-8">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <p className="flex items-center gap-2 text-sm font-bold text-primary">
              <Target className="size-4" aria-hidden="true" />
              Topic analysis
            </p>
            <h2 className="mt-2 font-heading text-2xl font-bold">What you know and what to practise</h2>
          </div>
          <p className="text-sm text-slate-500">Performance is calculated independently for each topic.</p>
        </div>
        <div className="mt-6 space-y-5">
          {result.topic_performance.map((topic) => {
            const score = Number(topic.score_percent);
            const isStrong = topic.performance === "strong";
            const needsPractice = topic.performance === "needs_practice";
            const barColor = isStrong ? "bg-green-600" : needsPractice ? "bg-orange-500" : "bg-primary";
            return (
              <article key={topic.topic_slug} className="rounded-xl border border-slate-100 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-bold">{topic.topic_name}</h3>
                  <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${
                    isStrong
                      ? "bg-green-50 text-green-800"
                      : needsPractice
                        ? "bg-orange-50 text-orange-900"
                        : "bg-indigo-50 text-indigo-800"
                  }`}>
                    {isStrong && <BadgeCheck className="size-3.5" aria-hidden="true" />}
                    {performanceLabel(topic)}
                  </span>
                </div>
                <div className="mt-3 flex items-center gap-3">
                  <div
                    className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-100"
                    role="progressbar"
                    aria-label={`${topic.topic_name} score`}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={score}
                  >
                    <div className={`h-full rounded-full ${barColor}`} style={{ width: `${score}%` }} />
                  </div>
                  <span className="w-14 text-right text-sm font-bold tabular-nums">{score.toFixed(0)}%</span>
                </div>
                <p className="mt-2 text-xs text-slate-500">
                  {topic.correct_answers} correct of {topic.total_questions} questions
                </p>
              </article>
            );
          })}
        </div>
      </section>

      <section className="mt-6 grid gap-4 sm:grid-cols-2">
        <article className="rounded-2xl border border-green-200 bg-green-50 p-6">
          <h2 className="font-heading text-xl font-bold text-green-950">Strong topics</h2>
          {result.strong_topics.length > 0
            ? <p className="mt-3 leading-7 text-green-900">{result.strong_topics.join(", ")}</p>
            : <p className="mt-3 leading-7 text-green-900">Keep practising to build confidence across all topics.</p>}
        </article>
        <article className="rounded-2xl border border-orange-200 bg-orange-50 p-6">
          <h2 className="font-heading text-xl font-bold text-orange-950">Topics to practise</h2>
          {result.weak_topics.length > 0
            ? <p className="mt-3 leading-7 text-orange-950">{result.weak_topics.join(", ")}</p>
            : <p className="mt-3 leading-7 text-orange-950">No topics are currently below the practice threshold.</p>}
        </article>
      </section>

      <div className="mt-7 flex flex-wrap gap-3">
        <Button asChild>
          <Link to="/dashboard">
            Go to dashboard
            <ArrowRight className="size-4" aria-hidden="true" />
          </Link>
        </Button>
        <Button asChild variant="secondary">
          <Link to="/courses">Explore learning resources</Link>
        </Button>
      </div>
    </main>
  );
}
