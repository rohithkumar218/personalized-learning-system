import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  Clock3,
  LoaderCircle,
  Send,
} from "lucide-react";
import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { apiRequest, ApiError } from "../lib/api";
import type { AssessmentResult, AssessmentSession } from "../lib/assessments";

function formatTime(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`;
}

const OPTION_LABELS = ["A", "B", "C", "D"];

export function AssessmentSessionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [session, setSession] = useState<AssessmentSession | null>(null);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [remainingSeconds, setRemainingSeconds] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [pendingSaves, setPendingSaves] = useState(0);
  const [failedAnswers, setFailedAnswers] = useState<Record<number, { optionIndex: number; message: string }>>({});
  const [error, setError] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const saveQueue = useRef<Promise<void>>(Promise.resolve());
  const submitStarted = useRef(false);
  const autoSubmitTriggered = useRef(false);
  const dialogCancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!sessionId) {
      setError("Assessment session not found.");
      setLoading(false);
      return;
    }
    let active = true;
    void apiRequest<AssessmentSession>(`/assessments/sessions/${sessionId}`)
      .then((state) => {
        if (!active) return;
        if (state.status === "completed" && state.result_id) {
          navigate(`/assessment/results/${state.result_id}`, { replace: true });
          return;
        }
        setSession(state);
        const restoredAnswers: Record<number, number> = {};
        for (const [questionId, optionIndex] of Object.entries(state.saved_answers)) {
          if (optionIndex !== null) restoredAnswers[Number(questionId)] = optionIndex;
        }
        setAnswers(restoredAnswers);
      })
      .catch((requestError) => {
        if (active) {
          setError(requestError instanceof Error ? requestError.message : "Could not load your assessment.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [navigate, sessionId]);

  const submitAssessment = useCallback(async () => {
    if (!sessionId || submitStarted.current) return;
    submitStarted.current = true;
    setSubmitting(true);
    setError("");
    try {
      const result = await apiRequest<AssessmentResult>(
        `/assessments/sessions/${sessionId}/submit`,
        { method: "POST" },
      );
      navigate(`/assessment/results/${result.id}`, { replace: true });
    } catch (submitError) {
      submitStarted.current = false;
      setError(
        submitError instanceof ApiError
          ? submitError.message
          : "We could not submit your assessment. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  }, [navigate, sessionId]);

  useEffect(() => {
    if (!session) return;
    const updateTime = () => {
      const remaining = Math.max(
        0,
        Math.ceil((Date.parse(session.expires_at) - Date.now()) / 1000),
      );
      setRemainingSeconds(remaining);
    };
    updateTime();
    const timerId = window.setInterval(updateTime, 1000);
    return () => window.clearInterval(timerId);
  }, [session]);

  useEffect(() => {
    if (
      remainingSeconds === 0
      && session
      && !loading
      && !autoSubmitTriggered.current
    ) {
      autoSubmitTriggered.current = true;
      void submitAssessment();
    }
  }, [loading, remainingSeconds, session, submitAssessment]);

  useEffect(() => {
    if (confirmOpen) dialogCancelRef.current?.focus();
  }, [confirmOpen]);

  const questions = session?.questions ?? [];
  const currentQuestion = questions[currentIndex];
  const answeredCount = Object.keys(answers).length;
  const progressPercent = questions.length > 0
    ? Math.round((answeredCount / questions.length) * 100)
    : 0;
  const unansweredCount = questions.length - answeredCount;
  const questionNumber = currentIndex + 1;
  const isLowTime = remainingSeconds !== null && remainingSeconds <= 5 * 60;

  async function selectAnswer(questionId: number, optionIndex: number) {
    setAnswers((previous) => ({ ...previous, [questionId]: optionIndex }));
    setPendingSaves((pending) => pending + 1);
    const queuedSave = saveQueue.current
      .catch(() => undefined)
      .then(async () => {
        await apiRequest(`/assessments/sessions/${sessionId}/answers/${questionId}`, {
          method: "PUT",
          body: JSON.stringify({ selected_option_index: optionIndex }),
        });
      });
    saveQueue.current = queuedSave;
      let saved = false;
    try {
      await queuedSave;
        saved = true;
    } catch (saveRequestError) {
        const message = saveRequestError instanceof ApiError
          ? saveRequestError.message
          : "This answer could not be saved. Check your connection and try again.";
        setFailedAnswers((previous) => ({
          ...previous,
          [questionId]: { optionIndex, message },
        }));
    } finally {
      setPendingSaves((pending) => Math.max(0, pending - 1));
    }
      if (saved) {
        setFailedAnswers((previous) => {
          const remaining = { ...previous };
          delete remaining[questionId];
          return remaining;
        });
      }
  }

  function retryFailedAnswers() {
      for (const [questionId, failed] of Object.entries(failedAnswers)) {
        void selectAnswer(Number(questionId), failed.optionIndex);
      }
  }

  function showSubmitConfirmation() {
    setConfirmOpen(true);
  }

  function confirmSubmission() {
    setConfirmOpen(false);
    void submitAssessment();
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading your saved assessment…
        </p>
      </main>
    );
  }

  if (error && !session) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="flex items-start gap-2 text-red-800">
            <AlertCircle className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
            {error}
          </p>
          <Button asChild variant="secondary" className="mt-5">
            <Link to="/assessment/initial">Return to assessment</Link>
          </Button>
        </section>
      </main>
    );
  }

  if (!session || !currentQuestion) return null;

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-6xl px-4 py-6 sm:px-6 sm:py-9">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <p className="text-sm font-bold text-primary">Python fundamentals diagnostic</p>
          <h1 className="mt-1 font-heading text-2xl font-bold sm:text-3xl">Question {questionNumber} of {questions.length}</h1>
        </div>
        <div
          className={`flex min-h-12 items-center gap-2 self-start rounded-xl border px-4 font-mono text-lg font-bold tabular-nums sm:self-auto ${
            isLowTime ? "border-red-200 bg-red-50 text-red-800" : "border-indigo-100 bg-white text-ink"
          }`}
          role="timer"
          aria-label={`Time remaining: ${formatTime(remainingSeconds ?? 0)}`}
          aria-live="off"
        >
          <Clock3 className="size-5" aria-hidden="true" />
          {formatTime(remainingSeconds ?? 0)}
        </div>
      </header>

      <section className="mt-6 rounded-xl border border-indigo-100 bg-white p-4 sm:p-5" aria-label="Assessment progress">
        <div className="flex items-center justify-between gap-4 text-sm">
          <span className="font-bold">Answered {answeredCount} of {questions.length}</span>
          <span className="text-slate-600">{unansweredCount} remaining</span>
        </div>
        <div
          className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-100"
          role="progressbar"
          aria-label="Assessment completion"
          aria-valuemin={0}
          aria-valuemax={questions.length}
          aria-valuenow={answeredCount}
        >
          <div
            className="h-full rounded-full bg-primary transition-[width] duration-300"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </section>

      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_260px]">
        <section className="rounded-2xl border border-indigo-100 bg-white p-5 shadow-card sm:p-8">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-primary">
              {currentQuestion.topic_name}
            </span>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize text-slate-600">
              {currentQuestion.difficulty}
            </span>
            <span className="ml-auto text-xs font-semibold text-slate-500">{currentQuestion.marks} {currentQuestion.marks === 1 ? "mark" : "marks"}</span>
          </div>
          <h2 className="mt-6 whitespace-pre-wrap font-heading text-2xl font-bold leading-snug sm:text-3xl">
            {currentQuestion.question_text}
          </h2>
          <fieldset className="mt-7 space-y-3">
            <legend className="sr-only">Choose one answer</legend>
            {currentQuestion.options.map((option, optionIndex) => {
              const selected = answers[currentQuestion.id] === optionIndex;
              return (
                <label
                  key={`${currentQuestion.id}-${optionIndex}`}
                  className={`flex min-h-14 cursor-pointer items-start gap-3 rounded-xl border p-4 transition-colors focus-within:ring-4 focus-within:ring-indigo-100 ${
                    selected
                      ? "border-primary bg-indigo-50"
                      : "border-slate-200 bg-white hover:border-indigo-300 hover:bg-slate-50"
                  }`}
                >
                  <input
                    type="radio"
                    name={`question-${currentQuestion.id}`}
                    value={optionIndex}
                    checked={selected}
                    onChange={() => void selectAnswer(currentQuestion.id, optionIndex)}
                    className="mt-1 size-4 shrink-0 accent-primary"
                  />
                  <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-slate-100 text-xs font-bold text-slate-600">
                    {OPTION_LABELS[optionIndex]}
                  </span>
                  <span className="min-w-0 flex-1 whitespace-pre-wrap break-words leading-6">{option}</span>
                </label>
              );
            })}
          </fieldset>

          {(Object.keys(failedAnswers).length > 0 || error) && (
            <p role="alert" className="mt-5 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
              <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              {error || Object.values(failedAnswers)[0]?.message || `${Object.keys(failedAnswers).length} answer${Object.keys(failedAnswers).length === 1 ? " was" : "s were"} not saved. Retry before submitting.`}
              {Object.keys(failedAnswers).length > 0 && (
                <button type="button" className="ml-auto shrink-0 font-bold underline" onClick={retryFailedAnswers}>
                  Retry
                </button>
              )}
            </p>
          )}
          {pendingSaves > 0 && (
            <p className="mt-4 flex items-center gap-2 text-sm text-slate-500" aria-live="polite">
              <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
              Saving your answer…
            </p>
          )}

          <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-5">
            <Button
              variant="secondary"
              onClick={() => setCurrentIndex((index) => Math.max(0, index - 1))}
              disabled={currentIndex === 0 || submitting}
            >
              <ArrowLeft className="size-4" aria-hidden="true" />
              Previous
            </Button>
            {currentIndex < questions.length - 1 ? (
              <Button onClick={() => setCurrentIndex((index) => Math.min(questions.length - 1, index + 1))} disabled={submitting}>
                Next question
                <ArrowRight className="size-4" aria-hidden="true" />
              </Button>
            ) : (
              <Button onClick={showSubmitConfirmation} disabled={submitting || pendingSaves > 0 || Object.keys(failedAnswers).length > 0}>
                <Send className="size-4" aria-hidden="true" />
                Review and submit
              </Button>
            )}
          </div>
        </section>

        <aside className="rounded-2xl border border-indigo-100 bg-white p-5">
          <h2 className="font-heading text-xl font-bold">Question navigator</h2>
          <div className="mt-4 grid grid-cols-7 gap-2 sm:grid-cols-10 lg:grid-cols-5" aria-label="Choose a question">
            {questions.map((question, index) => {
              const answered = answers[question.id] !== undefined;
              const current = index === currentIndex;
              return (
                <button
                  key={question.id}
                  type="button"
                  onClick={() => setCurrentIndex(index)}
                  aria-label={`Question ${index + 1}, ${answered ? "answered" : "unanswered"}${current ? ", current question" : ""}`}
                  aria-current={current ? "step" : undefined}
                  className={`relative grid size-10 place-items-center rounded-lg border text-sm font-bold transition-colors focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200 ${
                    current
                      ? "border-primary bg-primary text-white"
                      : answered
                        ? "border-green-200 bg-green-50 text-green-900"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {index + 1}
                  {answered && !current && <Check className="absolute -right-1 -top-1 size-3.5 rounded-full bg-white text-green-700" aria-hidden="true" />}
                </button>
              );
            })}
          </div>
          <div className="mt-5 space-y-2 text-xs text-slate-600">
            <p className="flex items-center gap-2"><span className="size-3 rounded-sm border border-green-300 bg-green-50" aria-hidden="true" /> Answer saved</p>
            <p className="flex items-center gap-2"><span className="size-3 rounded-sm border border-slate-300 bg-white" aria-hidden="true" /> Not answered</p>
          </div>
          <Button
            className="mt-6 w-full"
            onClick={showSubmitConfirmation}
            disabled={submitting || pendingSaves > 0 || Object.keys(failedAnswers).length > 0}
          >
            Submit assessment
          </Button>
          <p className="mt-3 text-center text-xs text-slate-500">Your saved answers are private until you submit.</p>
        </aside>
      </div>

      {confirmOpen && (
        <div
          className="fixed inset-0 z-50 grid place-items-center bg-slate-950/50 p-4"
          onKeyDown={(event) => {
            if (event.key === "Escape") setConfirmOpen(false);
          }}
        >
          <section
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="submit-title"
            aria-describedby="submit-description"
            className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl"
          >
            <h2 id="submit-title" className="font-heading text-2xl font-bold">Submit your assessment?</h2>
            <p id="submit-description" className="mt-3 leading-6 text-slate-600">
              {unansweredCount > 0
                ? `${unansweredCount} question${unansweredCount === 1 ? " is" : "s are"} still unanswered. You can submit now or go back to review them.`
                : "You have answered every question. Your result will be calculated when you submit."}
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <Button
                ref={dialogCancelRef}
                variant="secondary"
                onClick={() => setConfirmOpen(false)}
                disabled={submitting}
              >
                Keep reviewing
              </Button>
              <Button onClick={confirmSubmission} disabled={submitting}>
                {submitting && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
                Submit now
              </Button>
            </div>
          </section>
        </div>
      )}
    </main>
  );
}
