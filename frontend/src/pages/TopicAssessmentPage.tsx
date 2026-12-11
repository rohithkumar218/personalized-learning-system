import { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Clock3,
  LoaderCircle,
  Send,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError, apiRequest } from "../lib/api";
import {
  fetchTopicAssessmentAttempt,
  type TopicAssessmentAttemptState,
} from "../lib/learning";

function messageFrom(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not load this topic check.";
}

function timeRemaining(expiresAt: string): number {
  return Math.max(0, Math.ceil((new Date(expiresAt).getTime() - Date.now()) / 1000));
}

function formatTime(seconds: number): string {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const remaining = (seconds % 60).toString().padStart(2, "0");
  return `${minutes}:${remaining}`;
}

export function TopicAssessmentPage() {
  const { attemptId = "" } = useParams();
  const navigate = useNavigate();
  const [attempt, setAttempt] = useState<TopicAssessmentAttemptState | null>(null);
  const [answers, setAnswers] = useState<Record<number, number | null>>({});
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [loading, setLoading] = useState(true);
  const [savingQuestion, setSavingQuestion] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [saveMessage, setSaveMessage] = useState("");
  const submittingRef = useRef(false);

  const loadAttempt = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const state = await fetchTopicAssessmentAttempt(attemptId);
      if (state.status !== "in_progress") {
        navigate(`/learning/assessment-results/${encodeURIComponent(attemptId)}`, { replace: true });
        return;
      }
      setAttempt(state);
      setAnswers(state.saved_answers);
      setSecondsLeft(timeRemaining(state.expires_at));
    } catch (requestError) {
      setError(messageFrom(requestError));
    } finally {
      setLoading(false);
    }
  }, [attemptId, navigate]);

  const submitAssessment = useCallback(async (automatic: boolean) => {
    if (submittingRef.current) return;
    submittingRef.current = true;
    setSubmitting(true);
    setError("");
    try {
      await apiRequest(`/learning/assessment-attempts/${encodeURIComponent(attemptId)}/submit`, {
        method: "POST",
      });
      navigate(`/learning/assessment-results/${encodeURIComponent(attemptId)}`, { replace: true });
    } catch (requestError) {
      setError(
        automatic
          ? `Time is up, but your answers could not be submitted. ${messageFrom(requestError)}`
          : messageFrom(requestError),
      );
      submittingRef.current = false;
      setSubmitting(false);
    }
  }, [attemptId, navigate]);

  useEffect(() => {
    void loadAttempt();
  }, [loadAttempt]);

  useEffect(() => {
    if (!attempt || attempt.status !== "in_progress") return;
    const timer = window.setInterval(() => {
      const remaining = timeRemaining(attempt.expires_at);
      setSecondsLeft(remaining);
      if (remaining === 0) {
        window.clearInterval(timer);
        void submitAssessment(true);
      }
    }, 1000);
    return () => window.clearInterval(timer);
  }, [attempt, submitAssessment]);

  async function saveAnswer(questionId: number, optionIndex: number) {
    const previousAnswer = answers[questionId] ?? null;
    setAnswers((current) => ({ ...current, [questionId]: optionIndex }));
    setSavingQuestion(questionId);
    setSaveMessage("Saving your answer…");
    setError("");
    try {
      await apiRequest(
        `/learning/assessment-attempts/${encodeURIComponent(attemptId)}/answers/${questionId}`,
        {
          method: "PUT",
          body: JSON.stringify({ selected_option_index: optionIndex }),
        },
      );
      setSaveMessage("Answers saved automatically.");
    } catch (requestError) {
      setAnswers((current) => ({ ...current, [questionId]: previousAnswer }));
      setError(messageFrom(requestError));
      setSaveMessage("");
    } finally {
      setSavingQuestion(null);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Restoring your assessment…
        </p>
      </main>
    );
  }

  if (error && !attempt) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="flex gap-2 text-red-800">
            <AlertCircle className="mt-1 size-5 shrink-0" aria-hidden="true" />
            {error}
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => void loadAttempt()}>Try again</Button>
            <Button asChild><Link to="/learning">Back to learning</Link></Button>
          </div>
        </section>
      </main>
    );
  }

  if (!attempt) return null;

  const answeredCount = Object.values(answers).filter((value) => value !== null).length;
  const remainingPercent = Math.min(100, (secondsLeft / attempt.duration_seconds) * 100);

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-4xl px-4 py-7 sm:px-6 sm:py-10">
      <Link to="/learning" className="inline-flex min-h-11 items-center gap-2 rounded-lg pr-3 text-sm font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200">
        <ArrowLeft className="size-4" aria-hidden="true" />
        Learning roadmap
      </Link>

      <header className="mt-4 rounded-3xl border border-indigo-100 bg-white p-6 shadow-card sm:p-8">
        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-start">
          <div>
            <p className="text-sm font-bold text-primary">{attempt.topic_name} · {attempt.difficulty}</p>
            <h1 className="mt-2 font-heading text-3xl font-bold">{attempt.title}</h1>
            <p className="mt-2 leading-7 text-slate-600">
              Your answer key and explanations will appear after you submit.
            </p>
          </div>
          <div
            className={`min-w-32 rounded-2xl p-4 text-center ${
              secondsLeft <= 60 ? "bg-red-50 text-red-800" : "bg-indigo-50 text-primary"
            }`}
            aria-live="polite"
          >
            <span className="flex items-center justify-center gap-2 text-sm font-bold">
              <Clock3 className="size-4" aria-hidden="true" />
              Time left
            </span>
            <span className="mt-1 block font-mono text-2xl font-bold">{formatTime(secondsLeft)}</span>
          </div>
        </div>
        <div className="mt-5">
          <div className="mb-2 flex justify-between text-sm font-semibold text-slate-600">
            <span>Questions answered</span>
            <span>{answeredCount} of {attempt.questions.length}</span>
          </div>
          <div
            className="h-2 overflow-hidden rounded-full bg-indigo-100"
            role="progressbar"
            aria-label="Assessment time remaining"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(remainingPercent)}
          >
            <div className="h-full rounded-full bg-primary transition-[width] duration-300" style={{ width: `${remainingPercent}%` }} />
          </div>
        </div>
      </header>

      {error && (
        <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </p>
      )}
      <p role="status" aria-live="polite" className="mt-3 min-h-6 text-sm font-semibold text-slate-600">
        {saveMessage}
      </p>

      <form
        className="mt-3 grid gap-5"
        onSubmit={(event) => {
          event.preventDefault();
          void submitAssessment(false);
        }}
      >
        {attempt.questions.map((question, index) => (
          <fieldset key={question.id} className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7">
            <legend className="w-full">
              <span className="text-xs font-bold uppercase tracking-wide text-primary">
                Question {index + 1} of {attempt.questions.length}
              </span>
              <span className="mt-2 block text-lg font-semibold leading-7 text-ink">
                {question.question_text}
              </span>
            </legend>
            <div className="mt-4 grid gap-3">
              {question.options.map((option, optionIndex) => (
                <label
                  key={`${question.id}-${optionIndex}`}
                  className={`flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border p-4 transition-colors ${
                    answers[question.id] === optionIndex
                      ? "border-primary bg-indigo-50"
                      : "border-indigo-100 hover:bg-slate-50"
                  }`}
                >
                  <input
                    type="radio"
                    name={`question-${question.id}`}
                    value={optionIndex}
                    checked={answers[question.id] === optionIndex}
                    onChange={() => void saveAnswer(question.id, optionIndex)}
                    disabled={submitting || secondsLeft === 0}
                    className="mt-1 size-4 accent-indigo-600"
                  />
                  <span className="leading-6 text-slate-800">{option}</span>
                  {savingQuestion === question.id && answers[question.id] === optionIndex && (
                    <LoaderCircle className="ml-auto mt-1 size-4 animate-spin text-primary" aria-label="Saving" />
                  )}
                </label>
              ))}
            </div>
          </fieldset>
        ))}

        <div className="sticky bottom-4 flex flex-col justify-between gap-3 rounded-2xl border border-indigo-100 bg-white/95 p-4 shadow-card backdrop-blur sm:flex-row sm:items-center">
          <p className="flex items-center gap-2 text-sm font-semibold text-slate-600">
            <CheckCircle2 className="size-4 text-emerald-700" aria-hidden="true" />
            Answers save automatically. You can submit with unanswered questions.
          </p>
          <Button type="submit" disabled={submitting || savingQuestion !== null}>
            {submitting
              ? <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
              : <Send className="size-4" aria-hidden="true" />}
            {submitting ? "Submitting…" : "Submit topic check"}
          </Button>
        </div>
      </form>
    </main>
  );
}
