import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ArrowLeft,
  BadgeCheck,
  CheckCircle2,
  CircleX,
  LoaderCircle,
  RotateCw,
  Trophy,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import { fetchTopicAssessmentResult, type TopicAssessmentResult } from "../lib/learning";
import { FeedbackRatings } from "../components/FeedbackRatings";
import { submitAssessmentFeedback } from "../lib/feedback";

function messageFrom(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not load your assessment result.";
}

export function TopicAssessmentResultPage() {
  const { attemptId = "" } = useParams();
  const [result, setResult] = useState<TopicAssessmentResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [assessmentFeedbackOpen, setAssessmentFeedbackOpen] = useState(false);
  const [assessmentFeedbackSaved, setAssessmentFeedbackSaved] = useState(false);
  const [assessmentFeedbackWorking, setAssessmentFeedbackWorking] = useState(false);
  const [assessmentFeedback, setAssessmentFeedback] = useState({
    difficulty_rating: 0,
    question_clarity: 0,
    time_limit_suitability: 0,
    experience_rating: 0,
    comments: "",
  });

  const loadResult = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setResult(await fetchTopicAssessmentResult(attemptId));
    } catch (requestError) {
      setError(messageFrom(requestError));
    } finally {
      setLoading(false);
    }
  }, [attemptId]);

  useEffect(() => {
    void loadResult();
  }, [loadResult]);

  async function saveAssessmentFeedback(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!result) return;
    if (Object.values(assessmentFeedback).slice(0, 4).some((value) => value === 0)) {
      setError("Complete all assessment feedback ratings.");
      return;
    }
    setAssessmentFeedbackWorking(true);
    setError("");
    try {
      await submitAssessmentFeedback(result.attempt_id, {
        ...assessmentFeedback,
        comments: assessmentFeedback.comments || null,
      });
      setAssessmentFeedbackSaved(true);
      setAssessmentFeedbackOpen(false);
    } catch (requestError) {
      setError(messageFrom(requestError));
    } finally {
      setAssessmentFeedbackWorking(false);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Scoring your topic check…
        </p>
      </main>
    );
  }

  if (error || !result) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="text-red-800">{error || "No submitted result was found."}</p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => void loadResult()}>Try again</Button>
            <Button asChild><Link to="/learning">Back to learning</Link></Button>
          </div>
        </section>
      </main>
    );
  }

  const percent = Number(result.score_percent);

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-4xl px-4 py-8 sm:px-6 sm:py-10">
      <Link to="/learning" className="inline-flex min-h-11 items-center gap-2 rounded-lg pr-3 text-sm font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200">
        <ArrowLeft className="size-4" aria-hidden="true" />
        Learning roadmap
      </Link>

      <header className="mt-4 rounded-3xl border border-indigo-100 bg-white p-6 text-center shadow-card sm:p-9">
        <span className={`mx-auto grid size-14 place-items-center rounded-2xl ${result.passed ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-800"}`}>
          {result.passed
            ? <Trophy className="size-7" aria-hidden="true" />
            : <RotateCw className="size-7" aria-hidden="true" />}
        </span>
        <p className="mt-4 text-sm font-bold text-primary">{result.topic_name} · {result.difficulty}</p>
        <h1 className="mt-2 font-heading text-3xl font-bold sm:text-4xl">
          {result.passed ? "Topic check complete" : "Keep building your understanding"}
        </h1>
        <p className="mt-3 text-slate-600">
          {result.auto_submitted
            ? "The time limit ended, so your saved answers were submitted automatically."
            : "Your score updates this topic's proficiency and refreshes your learning path."}
        </p>
        <div className="mx-auto mt-6 grid max-w-md grid-cols-2 gap-3">
          <div className="rounded-2xl bg-indigo-50 p-4">
            <p className="text-sm font-semibold text-slate-600">Score</p>
            <p className="mt-1 font-heading text-3xl font-bold text-ink">{percent.toFixed(0)}%</p>
          </div>
          <div className="rounded-2xl bg-indigo-50 p-4">
            <p className="text-sm font-semibold text-slate-600">Correct answers</p>
            <p className="mt-1 font-heading text-3xl font-bold text-ink">
              {result.correct_answers} / {result.total_questions}
            </p>
          </div>
        </div>
        <p className="mt-5 inline-flex items-center gap-2 rounded-full bg-indigo-50 px-4 py-2 text-sm font-semibold text-slate-700">
          <BadgeCheck className="size-4 text-primary" aria-hidden="true" />
          Current topic proficiency: {result.updated_proficiency.replace(/_/g, " ")}
        </p>
      </header>

      <section className="mt-7" aria-labelledby="review-title">
        <div>
          <p className="text-sm font-bold text-primary">Answer review</p>
          <h2 id="review-title" className="mt-1 font-heading text-2xl font-bold">
            Questions and explanations
          </h2>
        </div>
        <ol className="mt-4 grid gap-4">
          {result.questions.map((question, index) => {
            const correct = question.selected_option_index === question.correct_option_index;
            return (
              <li key={question.id} className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7">
                <div className="flex items-start gap-3">
                  {correct
                    ? <CheckCircle2 className="mt-1 size-5 shrink-0 text-emerald-700" aria-hidden="true" />
                    : <CircleX className="mt-1 size-5 shrink-0 text-amber-800" aria-hidden="true" />}
                  <div className="min-w-0">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                      Question {index + 1} · {question.difficulty}
                    </p>
                    <h3 className="mt-2 text-lg font-semibold leading-7">{question.question_text}</h3>
                  </div>
                </div>
                <ul className="mt-4 grid gap-2">
                  {question.options.map((option, optionIndex) => {
                    const isCorrectAnswer = optionIndex === question.correct_option_index;
                    const wasSelected = optionIndex === question.selected_option_index;
                    return (
                      <li
                        key={`${question.id}-${optionIndex}`}
                        className={`rounded-xl border px-4 py-3 text-sm leading-6 ${
                          isCorrectAnswer
                            ? "border-emerald-200 bg-emerald-50 text-emerald-950"
                            : wasSelected
                              ? "border-amber-200 bg-amber-50 text-amber-950"
                              : "border-slate-100 bg-slate-50 text-slate-700"
                        }`}
                      >
                        <span>{option}</span>
                        {isCorrectAnswer && <span className="ml-2 font-bold">Correct answer</span>}
                        {wasSelected && !isCorrectAnswer && <span className="ml-2 font-bold">Your answer</span>}
                      </li>
                    );
                  })}
                </ul>
                <p className="mt-4 rounded-xl bg-indigo-50 p-4 text-sm leading-6 text-slate-700">
                  <span className="font-bold">Why: </span>
                  {question.explanation}
                </p>
              </li>
            );
          })}
        </ol>
      </section>

      <section className="mt-7 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-bold text-primary">Assessment feedback</p>
            <h2 className="mt-1 font-heading text-xl font-bold">
              {assessmentFeedbackSaved ? "Thank you for your feedback" : "How did this topic check feel?"}
            </h2>
          </div>
          {!assessmentFeedbackSaved && (
            <Button
              variant="secondary"
              type="button"
              onClick={() => setAssessmentFeedbackOpen((open) => !open)}
            >
              {assessmentFeedbackOpen ? "Close" : "Add feedback"}
            </Button>
          )}
        </div>
        {assessmentFeedbackOpen && (
          <form onSubmit={(event) => void saveAssessmentFeedback(event)} className="mt-5 border-t border-indigo-100 pt-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <FeedbackRatings label="Assessment difficulty" value={assessmentFeedback.difficulty_rating} onChange={(value) => setAssessmentFeedback((current) => ({ ...current, difficulty_rating: value }))} />
              <FeedbackRatings label="Question clarity" value={assessmentFeedback.question_clarity} onChange={(value) => setAssessmentFeedback((current) => ({ ...current, question_clarity: value }))} />
              <FeedbackRatings label="Time limit suitability" value={assessmentFeedback.time_limit_suitability} onChange={(value) => setAssessmentFeedback((current) => ({ ...current, time_limit_suitability: value }))} />
              <FeedbackRatings label="Overall experience" value={assessmentFeedback.experience_rating} onChange={(value) => setAssessmentFeedback((current) => ({ ...current, experience_rating: value }))} />
            </div>
            <label className="mt-5 block">
              <span className="text-sm font-bold text-slate-700">Comments (optional)</span>
              <textarea
                value={assessmentFeedback.comments}
                onChange={(event) => setAssessmentFeedback((current) => ({ ...current, comments: event.target.value }))}
                maxLength={2000}
                rows={4}
                className="mt-2 w-full resize-y rounded-xl border border-indigo-200 px-4 py-3 outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100"
              />
            </label>
            <Button type="submit" className="mt-5" disabled={assessmentFeedbackWorking}>
              {assessmentFeedbackWorking && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
              Submit assessment feedback
            </Button>
          </form>
        )}
      </section>

      <div className="mt-7 flex flex-wrap gap-3">
        <Button asChild>
          <Link to="/learning">See your updated roadmap</Link>
        </Button>
        <Button asChild variant="secondary">
          <Link to="/courses">Browse course catalog</Link>
        </Button>
      </div>
    </main>
  );
}
