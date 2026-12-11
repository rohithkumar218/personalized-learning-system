import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Bookmark,
  BookmarkCheck,
  Check,
  CheckCircle2,
  Circle,
  Clipboard,
  LoaderCircle,
  MessageCircle,
} from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError, apiRequest } from "../lib/api";
import { fetchLearningLesson, type ExerciseAttempt, type LearningLesson } from "../lib/learning";
import { FeedbackRatings } from "../components/FeedbackRatings";
import {
  fetchLessonFeedback,
  submitLessonFeedback,
  updateLessonFeedback,
  type LessonFeedback,
} from "../lib/feedback";

type PythonTokenKind = "keyword" | "string" | "number" | "comment" | "builtin" | "plain";

const pythonKeywords = new Set([
  "and", "as", "assert", "async", "await", "break", "class", "continue", "def", "del",
  "elif", "else", "except", "False", "finally", "for", "from", "global", "if", "import",
  "in", "is", "lambda", "None", "nonlocal", "not", "or", "pass", "raise", "return",
  "True", "try", "while", "with", "yield",
]);
const pythonBuiltins = new Set(["int", "float", "str", "bool", "list", "dict", "set", "len", "range", "sum", "print", "ValueError"]);
const tokenPattern = /(#.*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:False|True|None|and|as|assert|async|await|break|class|continue|def|del|elif|else|except|finally|for|from|global|if|import|in|is|lambda|nonlocal|not|or|pass|raise|return|try|while|with|yield)\b|\b\d+(?:\.\d+)?\b|\b(?:int|float|str|bool|list|dict|set|len|range|sum|print|ValueError)\b)/g;

function tokenKind(value: string): PythonTokenKind {
  if (value.startsWith("#")) return "comment";
  if (value.startsWith('"') || value.startsWith("'")) return "string";
  if (/^\d/.test(value)) return "number";
  if (pythonKeywords.has(value)) return "keyword";
  if (pythonBuiltins.has(value)) return "builtin";
  return "plain";
}

function PythonCodeBlock({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState("");
  const tokens: Array<{ value: string; kind: PythonTokenKind }> = [];
  let cursor = 0;
  for (const match of code.matchAll(tokenPattern)) {
    const index = match.index ?? 0;
    if (index > cursor) tokens.push({ value: code.slice(cursor, index), kind: "plain" });
    tokens.push({ value: match[0], kind: tokenKind(match[0]) });
    cursor = index + match[0].length;
  }
  if (cursor < code.length) tokens.push({ value: code.slice(cursor), kind: "plain" });

  async function copyCode() {
    setCopied(false);
    setCopyError("");
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
    } catch {
      setCopyError("Copy was unavailable. Select the code and copy it manually.");
    }
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 text-slate-100">
      <div className="flex items-center justify-between border-b border-slate-700 px-4 py-2">
        <span className="text-xs font-bold uppercase tracking-wide text-slate-300">Python</span>
        <button
          type="button"
          onClick={() => void copyCode()}
          className="flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-slate-200 hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
          aria-label="Copy Python example"
        >
          {copied ? <Check className="size-4" aria-hidden="true" /> : <Clipboard className="size-4" aria-hidden="true" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto p-5 text-sm leading-7">
        <code>
          {tokens.map((token, index) => (
            <span className={`python-${token.kind}`} key={`${index}-${token.value.slice(0, 6)}`}>
              {token.value}
            </span>
          ))}
        </code>
      </pre>
      <p className="sr-only" aria-live="polite">
        {copied ? "Code copied to clipboard." : copyError}
      </p>
      {copyError && <p role="status" className="border-t border-slate-700 px-4 py-2 text-sm text-slate-200">{copyError}</p>}
    </div>
  );
}

function errorText(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not save your learning progress.";
}

export function LessonPage() {
  const { lessonSlug = "" } = useParams();
  const [lesson, setLesson] = useState<LearningLesson | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [working, setWorking] = useState(false);
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [exerciseAttempt, setExerciseAttempt] = useState<ExerciseAttempt | null>(null);
  const [readingPercent, setReadingPercent] = useState(0);
  const [activeSection, setActiveSection] = useState<string | null>(null);
  const lastReading = useRef<{ lessonSlug: string; sectionSlug: string; percent: number } | null>(null);
  const readingSaveQueue = useRef<Promise<void>>(Promise.resolve());
  const [lessonFeedback, setLessonFeedback] = useState<LessonFeedback | null>(null);
  const [feedbackFormOpen, setFeedbackFormOpen] = useState(false);
  const [lessonRating, setLessonRating] = useState({
    rating: 0,
    clarity_rating: 0,
    difficulty_rating: 0,
    helpful: true,
    comments: "",
  });

  const loadLesson = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchLearningLesson(lessonSlug);
      setLesson(data);
      setReadingPercent(data.reading_progress_percent);
      setActiveSection(data.last_section_slug ?? data.sections[0]?.slug ?? null);
      lastReading.current = data.last_section_slug
        ? {
            lessonSlug: data.slug,
            sectionSlug: data.last_section_slug,
            percent: data.reading_progress_percent,
          }
        : null;
      setExerciseAttempt(data.exercise.latest_attempt);
      setSelectedOption(data.exercise.latest_attempt?.selected_option_index ?? null);
      const existingFeedback = await fetchLessonFeedback(data.slug);
      setLessonFeedback(existingFeedback);
      if (existingFeedback) {
        setLessonRating({
          rating: existingFeedback.rating,
          clarity_rating: existingFeedback.clarity_rating,
          difficulty_rating: existingFeedback.difficulty_rating,
          helpful: existingFeedback.helpful,
          comments: existingFeedback.comments ?? "",
        });
      }
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setLoading(false);
    }
  }, [lessonSlug]);

  useEffect(() => {
    void loadLesson();
  }, [loadLesson]);

  useEffect(() => {
    if (!lesson || !lesson.last_section_slug) return;
    const section = document.getElementById(`lesson-section-${lesson.last_section_slug}`);
    section?.scrollIntoView({ block: "start" });
  }, [lesson?.slug]);

  const persistReadingProgress = useCallback(
    (sectionSlug: string, percent: number) => {
      setActiveSection(sectionSlug);
      setReadingPercent(percent);
      if (
        lastReading.current?.lessonSlug === lessonSlug
        && lastReading.current.sectionSlug === sectionSlug
        && lastReading.current.percent === percent
      ) {
        return;
      }
      lastReading.current = { lessonSlug, sectionSlug, percent };
      readingSaveQueue.current = readingSaveQueue.current.then(async () => {
        try {
          await apiRequest(`/learning/lessons/${encodeURIComponent(lessonSlug)}/reading-progress`, {
            method: "PATCH",
            body: JSON.stringify({
              last_section_slug: sectionSlug,
              progress_percent: percent,
            }),
            keepalive: true,
          });
        } catch (requestError) {
          setActionError(errorText(requestError));
        }
      });
    },
    [lessonSlug],
  );

  useEffect(() => {
    if (!lesson || !("IntersectionObserver" in window)) return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((left, right) => left.boundingClientRect.top - right.boundingClientRect.top)[0];
        const sectionSlug = visible?.target.getAttribute("data-section-slug");
        if (!sectionSlug) return;
        const sectionIndex = lesson.sections.findIndex((section) => section.slug === sectionSlug);
        if (sectionIndex >= 0) {
          persistReadingProgress(
            sectionSlug,
            Math.round(((sectionIndex + 1) / lesson.sections.length) * 100),
          );
        }
      },
      { rootMargin: "-18% 0px -64% 0px", threshold: 0 },
    );
    lesson.sections.forEach((section) => {
      const element = document.getElementById(`lesson-section-${section.slug}`);
      if (element) observer.observe(element);
    });
    return () => observer.disconnect();
  }, [lesson, persistReadingProgress]);

  async function toggleBookmark() {
    if (!lesson) return;
    setWorking(true);
    setActionError("");
    try {
      await apiRequest<void>(
        `/learning/lessons/${encodeURIComponent(lesson.slug)}/bookmark`,
        { method: lesson.is_bookmarked ? "DELETE" : "PUT" },
      );
      setLesson({ ...lesson, is_bookmarked: !lesson.is_bookmarked });
    } catch (requestError) {
      setActionError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  async function submitExercise(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!lesson || selectedOption === null) return;
    setWorking(true);
    setActionError("");
    try {
      const attempt = await apiRequest<ExerciseAttempt>(
        `/learning/exercises/${encodeURIComponent(lesson.exercise.slug)}/attempts`,
        {
          method: "POST",
          body: JSON.stringify({ selected_option_index: selectedOption }),
        },
      );
      setExerciseAttempt(attempt);
    } catch (requestError) {
      setActionError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  async function saveLessonFeedback(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!lesson || lessonRating.rating === 0 || lessonRating.clarity_rating === 0 || lessonRating.difficulty_rating === 0) {
      setActionError("Complete all three lesson ratings before submitting.");
      return;
    }
    setWorking(true);
    setActionError("");
    try {
      const payload = {
        ...lessonRating,
        comments: lessonRating.comments || null,
      };
      const saved = lessonFeedback
        ? await updateLessonFeedback(lessonFeedback.id, payload)
        : await submitLessonFeedback(lesson.slug, payload);
      setLessonFeedback(saved);
      setFeedbackFormOpen(false);
    } catch (requestError) {
      setActionError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  async function updateCompletion(status: "in_progress" | "completed") {
    if (!lesson) return;
    setWorking(true);
    setActionError("");
    try {
      await apiRequest(`/learning/lessons/${encodeURIComponent(lesson.slug)}/progress`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setLesson((current) => current ? { ...current, learning_status: status } : current);
    } catch (requestError) {
      setActionError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading your lesson…
        </p>
      </main>
    );
  }

  if (error || !lesson) {
    return (
      <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-2xl content-center px-4 py-10">
        <section className="rounded-2xl border border-red-200 bg-white p-7">
          <p role="alert" className="text-red-800">{error || "This lesson is unavailable."}</p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => void loadLesson()}>Try again</Button>
            <Button asChild><Link to="/learning">Back to learning</Link></Button>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-7 sm:px-6 sm:py-9">
      <nav aria-label="Breadcrumb" className="mb-5">
        <Link to="/learning" className="inline-flex min-h-11 items-center gap-2 rounded-lg pr-3 text-sm font-semibold text-primary hover:underline focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200">
          <ArrowLeft className="size-4" aria-hidden="true" />
          Learning roadmap
        </Link>
      </nav>

      <header className="rounded-3xl border border-indigo-100 bg-white p-6 shadow-card sm:p-8">
        <div className="flex flex-col justify-between gap-5 md:flex-row md:items-start">
          <div>
            <p className="text-sm font-bold text-primary">{lesson.topic_name}</p>
            <h1 className="mt-2 font-heading text-3xl font-bold sm:text-4xl">{lesson.title}</h1>
            <p className="mt-3 max-w-3xl text-base leading-7 text-slate-600">{lesson.summary}</p>
            <div className="mt-4 flex flex-wrap gap-2 text-sm font-semibold text-slate-600">
              <span className="rounded-full bg-indigo-50 px-3 py-1">{lesson.difficulty}</span>
              <span className="rounded-full bg-indigo-50 px-3 py-1">{lesson.estimated_minutes} min</span>
              <span className="rounded-full bg-indigo-50 px-3 py-1">{lesson.sections.length} sections</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-3">
            <Button asChild variant="secondary">
              <Link to={`/chat?lesson=${encodeURIComponent(lesson.slug)}`}>
                <MessageCircle className="size-4" aria-hidden="true" />
                Ask AI
              </Link>
            </Button>
            <Button
              variant="secondary"
              onClick={() => void toggleBookmark()}
              disabled={working}
              aria-pressed={lesson.is_bookmarked}
            >
              {lesson.is_bookmarked
                ? <BookmarkCheck className="size-4" aria-hidden="true" />
                : <Bookmark className="size-4" aria-hidden="true" />}
              {lesson.is_bookmarked ? "Saved" : "Save lesson"}
            </Button>
          </div>
        </div>
        <div className="mt-6">
          <div className="mb-2 flex justify-between text-sm font-semibold text-slate-600">
            <span>Reading progress</span>
            <span>{readingPercent}%</span>
          </div>
          <div
            className="h-2.5 overflow-hidden rounded-full bg-indigo-100"
            role="progressbar"
            aria-label="Lesson reading progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={readingPercent}
          >
            <div className="h-full rounded-full bg-primary transition-[width] duration-300" style={{ width: `${readingPercent}%` }} />
          </div>
        </div>
      </header>

      {actionError && (
        <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {actionError}
        </p>
      )}

      <div className="mt-7 grid gap-7 lg:grid-cols-[230px_minmax(0,1fr)]">
        <aside className="self-start rounded-2xl border border-indigo-100 bg-white p-4 lg:sticky lg:top-20">
          <h2 className="px-2 font-heading text-lg font-bold">In this lesson</h2>
          <nav aria-label="Lesson table of contents" className="mt-3">
            <ol className="grid gap-1">
              {lesson.sections.map((section, index) => (
                <li key={section.slug}>
                  <a
                    href={`#lesson-section-${section.slug}`}
                    onClick={() =>
                      persistReadingProgress(
                        section.slug,
                        Math.round(((index + 1) / lesson.sections.length) * 100),
                      )
                    }
                    aria-current={activeSection === section.slug ? "location" : undefined}
                    className={`flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-semibold focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200 ${
                      activeSection === section.slug
                        ? "bg-indigo-50 text-primary"
                        : "text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    {index < Math.ceil((readingPercent / 100) * lesson.sections.length)
                      ? <CheckCircle2 className="size-4 shrink-0" aria-hidden="true" />
                      : <Circle className="size-4 shrink-0" aria-hidden="true" />}
                    {section.title}
                  </a>
                </li>
              ))}
              <li>
                <a
                  href="#lesson-practice"
                  className="flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200"
                >
                  <Circle className="size-4 shrink-0" aria-hidden="true" />
                  Practice and recap
                </a>
              </li>
            </ol>
          </nav>
          <p className="mt-4 border-t border-indigo-50 px-2 pt-4 text-xs leading-5 text-slate-600">
            Your place is saved as you read and will be restored when you return.
          </p>
        </aside>

        <div className="min-w-0">
          <div className="grid gap-5">
            {lesson.sections.map((section) => (
              <section
                id={`lesson-section-${section.slug}`}
                data-section-slug={section.slug}
                key={section.slug}
                className="scroll-mt-24 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7"
                aria-labelledby={`heading-${section.slug}`}
              >
                <h2 id={`heading-${section.slug}`} className="font-heading text-2xl font-bold">
                  {section.title}
                </h2>
                <p className="mt-4 whitespace-pre-line text-base leading-8 text-slate-700">
                  {section.body}
                </p>
                {section.code && <div className="mt-5"><PythonCodeBlock code={section.code} /></div>}
              </section>
            ))}

            <section id="lesson-practice" className="scroll-mt-24 rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7">
              <h2 className="font-heading text-2xl font-bold">Practice and recap</h2>
              <ul className="mt-4 grid gap-2">
                {lesson.practice_exercises.map((exercise) => (
                  <li key={exercise} className="flex gap-3 text-base leading-7 text-slate-700">
                    <CheckCircle2 className="mt-1 size-4 shrink-0 text-primary" aria-hidden="true" />
                    {exercise}
                  </li>
                ))}
              </ul>
              <p className="mt-5 rounded-xl bg-indigo-50 p-4 text-sm leading-6 text-slate-700">
                <span className="font-bold">Assessment tip: </span>
                {lesson.assessment_recommendation}
              </p>
            </section>

            <section className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7" aria-labelledby="knowledge-check-title">
              <p className="text-sm font-bold text-primary">Knowledge check</p>
              <h2 id="knowledge-check-title" className="mt-1 font-heading text-2xl font-bold">
                Check your understanding
              </h2>
              <form className="mt-5" onSubmit={(event) => void submitExercise(event)}>
                <fieldset>
                  <legend className="text-base font-semibold leading-7 text-slate-800">
                    {lesson.exercise.prompt}
                  </legend>
                  <div className="mt-4 grid gap-3">
                    {lesson.exercise.options.map((option, index) => (
                      <label
                        key={option}
                        className={`flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border p-4 transition-colors ${
                          selectedOption === index
                            ? "border-primary bg-indigo-50"
                            : "border-indigo-100 hover:bg-slate-50"
                        }`}
                      >
                        <input
                          type="radio"
                          name="lesson-exercise"
                          value={index}
                          checked={selectedOption === index}
                          onChange={() => setSelectedOption(index)}
                          className="mt-1 size-4 accent-indigo-600"
                        />
                        <span className="leading-6 text-slate-800">{option}</span>
                      </label>
                    ))}
                  </div>
                </fieldset>
                <Button className="mt-5" type="submit" disabled={selectedOption === null || working}>
                  {working && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
                  Submit answer
                </Button>
              </form>
              {exerciseAttempt && (
                <div
                  role={exerciseAttempt.is_correct ? "status" : "alert"}
                  className={`mt-5 rounded-xl border p-4 leading-6 ${
                    exerciseAttempt.is_correct
                      ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                      : "border-amber-200 bg-amber-50 text-amber-950"
                  }`}
                >
                  <p className="font-bold">
                    {exerciseAttempt.is_correct ? "Correct" : "Not quite"}
                  </p>
                  <p className="mt-1">{exerciseAttempt.feedback}</p>
                </div>
              )}
            </section>

            <section className="rounded-2xl border border-indigo-100 bg-white p-5 sm:p-7">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <p className="text-sm font-bold text-primary">Lesson feedback</p>
                  <h2 className="mt-1 font-heading text-xl font-bold">How useful was this lesson?</h2>
                </div>
                <Button
                  variant="secondary"
                  type="button"
                  onClick={() => setFeedbackFormOpen((open) => !open)}
                >
                  {lessonFeedback ? "Edit feedback" : "Give feedback"}
                </Button>
              </div>
              {feedbackFormOpen && (
                <form onSubmit={(event) => void saveLessonFeedback(event)} className="mt-5 border-t border-indigo-100 pt-5">
                  <div className="grid gap-4 sm:grid-cols-3">
                    <FeedbackRatings label="Overall rating" value={lessonRating.rating} onChange={(value) => setLessonRating((current) => ({ ...current, rating: value }))} />
                    <FeedbackRatings label="Lesson clarity" value={lessonRating.clarity_rating} onChange={(value) => setLessonRating((current) => ({ ...current, clarity_rating: value }))} />
                    <FeedbackRatings label="Content difficulty" value={lessonRating.difficulty_rating} onChange={(value) => setLessonRating((current) => ({ ...current, difficulty_rating: value }))} />
                  </div>
                  <fieldset className="mt-5">
                    <legend className="text-sm font-bold text-slate-700">Was this lesson helpful?</legend>
                    <div className="mt-2 flex gap-3">
                      {[true, false].map((helpful) => (
                        <label key={String(helpful)} className="flex min-h-11 items-center gap-2 rounded-lg border border-indigo-100 px-4">
                          <input
                            type="radio"
                            name="lesson-helpful"
                            checked={lessonRating.helpful === helpful}
                            onChange={() => setLessonRating((current) => ({ ...current, helpful }))}
                          />
                          {helpful ? "Helpful" : "Not Helpful"}
                        </label>
                      ))}
                    </div>
                  </fieldset>
                  <label className="mt-5 block">
                    <span className="text-sm font-bold text-slate-700">Comments (optional)</span>
                    <textarea
                      value={lessonRating.comments}
                      onChange={(event) => setLessonRating((current) => ({ ...current, comments: event.target.value }))}
                      maxLength={2000}
                      rows={4}
                      className="mt-2 w-full resize-y rounded-xl border border-indigo-200 px-4 py-3 outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100"
                    />
                  </label>
                  <Button type="submit" className="mt-5" disabled={working}>
                    {working && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
                    {lessonFeedback ? "Update feedback" : "Submit feedback"}
                  </Button>
                </form>
              )}
            </section>

            <section className="flex flex-col justify-between gap-4 rounded-2xl border border-indigo-100 bg-white p-5 sm:flex-row sm:items-center sm:p-6">
              <div>
                <h2 className="font-heading text-xl font-bold">Ready to save this lesson as complete?</h2>
                <p className="mt-1 text-sm leading-6 text-slate-600">
                  Read through each section first. Your assessment results remain separate from lesson completion.
                </p>
              </div>
              <div className="flex flex-wrap gap-3">
                {lesson.learning_status !== "completed" && (
                  <>
                    {lesson.learning_status === "not_started" && (
                      <Button
                        variant="secondary"
                        disabled={working}
                        onClick={() => void updateCompletion("in_progress")}
                      >
                        Start lesson
                      </Button>
                    )}
                    <Button
                      disabled={working || readingPercent < 100}
                      onClick={() => void updateCompletion("completed")}
                      title={readingPercent < 100 ? "Finish reading all sections first." : undefined}
                    >
                      {working && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
                      Mark complete
                    </Button>
                  </>
                )}
                {lesson.learning_status === "completed" && (
                  <span className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-emerald-50 px-4 font-bold text-emerald-900">
                    <Check className="size-4" aria-hidden="true" />
                    Lesson complete
                  </span>
                )}
                <Button asChild variant="secondary">
                  <Link to="/learning">
                    Roadmap
                    <ArrowRight className="size-4" aria-hidden="true" />
                  </Link>
                </Button>
              </div>
            </section>
          </div>
        </div>
      </div>
      {lesson.prerequisites.length > 0 && (
        <p className="sr-only">
          Prerequisites: {lesson.prerequisites.join(", ")}
        </p>
      )}
    </main>
  );
}
