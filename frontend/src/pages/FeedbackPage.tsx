import { FormEvent, useEffect, useState } from "react";
import { LoaderCircle, MessageSquareText, Trash2 } from "lucide-react";

import { FeedbackRatings } from "../components/FeedbackRatings";
import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import {
  deleteFeedback,
  fetchCourseFeedback,
  fetchFeedbackHistory,
  fetchPlatformFeedback,
  submitCourseFeedback,
  submitPlatformFeedback,
  updateCourseFeedback,
  updatePlatformFeedback,
  type CourseFeedback,
  type FeedbackHistory,
  type PlatformFeedback,
} from "../lib/feedback";

function errorText(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not save your feedback.";
}

export function FeedbackPage() {
  const [platform, setPlatform] = useState<PlatformFeedback | null>(null);
  const [course, setCourse] = useState<CourseFeedback | null>(null);
  const [history, setHistory] = useState<FeedbackHistory[]>([]);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [platformRating, setPlatformRating] = useState({
    overall_satisfaction: 0,
    interface_usability: 0,
    chat_experience: 0,
    personalized_learning: 0,
    gamification_experience: 0,
    suggestions: "",
  });
  const [courseRating, setCourseRating] = useState({
    overall_rating: 0,
    content_quality: 0,
    learning_experience: 0,
    difficulty_level: 0,
    suggestions: "",
    comments: "",
  });

  useEffect(() => {
    void (async () => {
      setLoading(true);
      setError("");
      try {
        const [platformData, courseData, historyData] = await Promise.all([
          fetchPlatformFeedback(),
          fetchCourseFeedback("python-foundations"),
          fetchFeedbackHistory(),
        ]);
        setPlatform(platformData);
        setCourse(courseData);
        setHistory(historyData);
        if (platformData) {
          setPlatformRating({
            overall_satisfaction: platformData.overall_satisfaction,
            interface_usability: platformData.interface_usability,
            chat_experience: platformData.chat_experience,
            personalized_learning: platformData.personalized_learning,
            gamification_experience: platformData.gamification_experience,
            suggestions: platformData.suggestions ?? "",
          });
        }
        if (courseData) {
          setCourseRating({
            overall_rating: courseData.overall_rating,
            content_quality: courseData.content_quality,
            learning_experience: courseData.learning_experience,
            difficulty_level: courseData.difficulty_level,
            suggestions: courseData.suggestions ?? "",
            comments: courseData.comments ?? "",
          });
        }
      } catch (requestError) {
        setError(errorText(requestError));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function savePlatform(event: FormEvent) {
    event.preventDefault();
    if (Object.values(platformRating).slice(0, 5).some((value) => value === 0)) {
      setError("Please rate all platform experience areas.");
      return;
    }
    setWorking(true);
    setError("");
    setSuccess("");
    try {
      const payload = { ...platformRating, suggestions: platformRating.suggestions || null };
      const saved = platform
        ? await updatePlatformFeedback(platform.id, payload)
        : await submitPlatformFeedback(payload);
      setPlatform(saved);
      setSuccess("Your platform feedback was saved.");
      setHistory(await fetchFeedbackHistory());
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  async function saveCourse(event: FormEvent) {
    event.preventDefault();
    if (Object.values(courseRating).slice(0, 4).some((value) => value === 0)) {
      setError("Please complete all course ratings.");
      return;
    }
    setWorking(true);
    setError("");
    setSuccess("");
    try {
      const payload = {
        ...courseRating,
        suggestions: courseRating.suggestions || null,
        comments: courseRating.comments || null,
      };
      const saved = course
        ? await updateCourseFeedback(course.id, payload)
        : await submitCourseFeedback("python-foundations", payload);
      setCourse(saved);
      setSuccess("Your course feedback was saved.");
      setHistory(await fetchFeedbackHistory());
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  async function removeFeedback(item: FeedbackHistory) {
    setWorking(true);
    setError("");
    setSuccess("");
    try {
      await deleteFeedback(item.category, item.id);
      setHistory(await fetchFeedbackHistory());
      if (item.category === "platform") setPlatform(null);
      if (item.category === "course") setCourse(null);
      setSuccess("Feedback deleted.");
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(false);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading feedback…
        </p>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      <header>
        <p className="text-sm font-bold text-primary">Student feedback</p>
        <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">Help improve your learning experience</h1>
        <p className="mt-3 max-w-3xl leading-7 text-slate-600">
          Feedback is optional. Your previous submissions can be edited or deleted.
        </p>
      </header>

      {error && <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</p>}
      {success && <p role="status" className="mt-5 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-900">{success}</p>}

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <form onSubmit={(event) => void savePlatform(event)} className="rounded-2xl border border-indigo-100 bg-white p-6">
          <div className="flex items-center gap-3">
            <span className="grid size-10 place-items-center rounded-xl bg-indigo-50 text-primary">
              <MessageSquareText className="size-5" aria-hidden="true" />
            </span>
            <h2 className="font-heading text-xl font-bold">Platform experience</h2>
          </div>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <FeedbackRatings label="Overall satisfaction" value={platformRating.overall_satisfaction} onChange={(value) => setPlatformRating((current) => ({ ...current, overall_satisfaction: value }))} />
            <FeedbackRatings label="Interface usability" value={platformRating.interface_usability} onChange={(value) => setPlatformRating((current) => ({ ...current, interface_usability: value }))} />
            <FeedbackRatings label="AI Chat Buddy" value={platformRating.chat_experience} onChange={(value) => setPlatformRating((current) => ({ ...current, chat_experience: value }))} />
            <FeedbackRatings label="Personalized learning" value={platformRating.personalized_learning} onChange={(value) => setPlatformRating((current) => ({ ...current, personalized_learning: value }))} />
            <FeedbackRatings label="Gamification" value={platformRating.gamification_experience} onChange={(value) => setPlatformRating((current) => ({ ...current, gamification_experience: value }))} />
          </div>
          <label className="mt-5 block">
            <span className="text-sm font-bold text-slate-700">Suggestions</span>
            <textarea value={platformRating.suggestions} onChange={(event) => setPlatformRating((current) => ({ ...current, suggestions: event.target.value }))} maxLength={3000} rows={4} className="mt-2 w-full resize-y rounded-xl border border-indigo-200 px-4 py-3 outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100" />
          </label>
          <Button className="mt-5" type="submit" disabled={working}>
            {working && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
            {platform ? "Update platform feedback" : "Submit platform feedback"}
          </Button>
        </form>

        <form onSubmit={(event) => void saveCourse(event)} className="rounded-2xl border border-indigo-100 bg-white p-6">
          <h2 className="font-heading text-xl font-bold">Python Foundations course</h2>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            <FeedbackRatings label="Overall course" value={courseRating.overall_rating} onChange={(value) => setCourseRating((current) => ({ ...current, overall_rating: value }))} />
            <FeedbackRatings label="Content quality" value={courseRating.content_quality} onChange={(value) => setCourseRating((current) => ({ ...current, content_quality: value }))} />
            <FeedbackRatings label="Learning experience" value={courseRating.learning_experience} onChange={(value) => setCourseRating((current) => ({ ...current, learning_experience: value }))} />
            <FeedbackRatings label="Difficulty level" value={courseRating.difficulty_level} onChange={(value) => setCourseRating((current) => ({ ...current, difficulty_level: value }))} />
          </div>
          <label className="mt-5 block">
            <span className="text-sm font-bold text-slate-700">Suggestions</span>
            <textarea value={courseRating.suggestions} onChange={(event) => setCourseRating((current) => ({ ...current, suggestions: event.target.value }))} maxLength={2000} rows={3} className="mt-2 w-full resize-y rounded-xl border border-indigo-200 px-4 py-3 outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100" />
          </label>
          <label className="mt-4 block">
            <span className="text-sm font-bold text-slate-700">Comments</span>
            <textarea value={courseRating.comments} onChange={(event) => setCourseRating((current) => ({ ...current, comments: event.target.value }))} maxLength={2000} rows={3} className="mt-2 w-full resize-y rounded-xl border border-indigo-200 px-4 py-3 outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100" />
          </label>
          <Button className="mt-5" type="submit" disabled={working}>
            {working && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
            {course ? "Update course feedback" : "Submit course feedback"}
          </Button>
        </form>
      </div>

      <section className="mt-6 rounded-2xl border border-indigo-100 bg-white p-6">
        <h2 className="font-heading text-xl font-bold">Your feedback history</h2>
        {history.length === 0 ? (
          <p className="mt-4 rounded-xl bg-slate-50 p-5 text-sm text-slate-600">No feedback submitted yet.</p>
        ) : (
          <ul className="mt-4 grid gap-3">
            {history.map((item) => (
              <li key={`${item.category}-${item.id}`} className="flex flex-col justify-between gap-3 rounded-xl border border-indigo-100 p-4 sm:flex-row sm:items-center">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wide text-primary">{item.category}</p>
                  <p className="mt-1 font-heading font-bold">{item.resource}</p>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{item.summary}</p>
                  <p className="mt-1 text-xs text-slate-500">Updated {new Date(item.updated_at).toLocaleString()} · {item.moderation_status}</p>
                </div>
                <button type="button" onClick={() => void removeFeedback(item)} disabled={working} className="flex min-h-11 items-center justify-center gap-2 rounded-lg px-3 text-sm font-bold text-red-700 hover:bg-red-50" aria-label={`Delete ${item.category} feedback`}>
                  <Trash2 className="size-4" aria-hidden="true" />
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
