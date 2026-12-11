import { AlertCircle, ArrowRight, Clock3, ListChecks, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { Button } from "../components/ui/button";
import { apiRequest, ApiError } from "../lib/api";
import type { AssessmentStart, InitialAssessmentStatus } from "../lib/assessments";

export function InitialAssessmentPage() {
  const navigate = useNavigate();
  const [assessment, setAssessment] = useState<InitialAssessmentStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    void apiRequest<InitialAssessmentStatus>("/assessments/initial/status")
      .then((status) => {
        if (!active) return;
        if (status.status === "completed") {
          navigate("/dashboard", { replace: true });
          return;
        }
        setAssessment(status);
      })
      .catch((requestError) => {
        if (active) {
          setError(requestError instanceof Error ? requestError.message : "Could not load the assessment.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [navigate]);

  async function beginAssessment() {
    setStarting(true);
    setError("");
    try {
      const session = await apiRequest<AssessmentStart>("/assessments/initial/start", {
        method: "POST",
      });
      if (session.status === "completed") {
        navigate("/dashboard", { replace: true });
      } else if (session.session_id) {
        navigate(`/assessment/sessions/${session.session_id}`);
      } else {
        setError("We could not open your assessment session. Please try again.");
      }
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "Could not start the assessment.");
    } finally {
      setStarting(false);
    }
  }

  const durationMinutes = assessment ? Math.ceil(assessment.duration_seconds / 60) : 0;

  return (
    <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-5xl content-center px-4 py-10 sm:px-6">
      <section className="overflow-hidden rounded-3xl border border-indigo-100 bg-white shadow-card">
        <div className="grid lg:grid-cols-[1.15fr_.85fr]">
          <div className="p-7 sm:p-10">
            <p className="text-sm font-bold text-primary">Your first learning checkpoint</p>
            <h1 className="mt-3 max-w-xl font-heading text-4xl font-bold leading-tight sm:text-5xl">
              Start with what you already know.
            </h1>
            <p className="mt-5 max-w-xl leading-7 text-slate-600">
              This Python diagnostic helps us understand your current foundation. Your result will shape a learning path around your strengths and topics to practice.
            </p>
            <ul className="mt-7 space-y-4 text-sm font-semibold text-slate-700">
              <li className="flex items-start gap-3">
                <ShieldCheck className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
                <span>It is a starting point, not a pass-or-fail exam. Correct answers stay hidden while you work.</span>
              </li>
              <li className="flex items-start gap-3">
                <ListChecks className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
                <span>Your answers save as you go, so you can resume this one-time assessment later.</span>
              </li>
            </ul>
            {error && (
              <p role="alert" className="mt-6 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                {error}
              </p>
            )}
            <div className="mt-8 flex flex-wrap gap-3">
              <Button onClick={() => void beginAssessment()} disabled={loading || starting || !assessment}>
                {starting ? "Opening assessment…" : assessment?.status === "in_progress" ? "Resume assessment" : "Begin assessment"}
                <ArrowRight className="size-4" aria-hidden="true" />
              </Button>
              <Button asChild variant="secondary">
                <Link to="/dashboard">Back to dashboard</Link>
              </Button>
            </div>
          </div>
          <aside className="flex flex-col justify-center gap-4 bg-canvas p-7 sm:p-10">
            <h2 className="font-heading text-2xl font-bold">Before you begin</h2>
            <div className="rounded-2xl border border-indigo-100 bg-white p-5">
              <div className="flex items-center gap-3">
                <span className="grid size-10 place-items-center rounded-xl bg-indigo-50 text-primary">
                  <ListChecks className="size-5" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-sm text-slate-500">Questions</p>
                  <p className="font-heading text-xl font-bold">{loading ? "…" : assessment?.question_count ?? "—"}</p>
                </div>
              </div>
            </div>
            <div className="rounded-2xl border border-indigo-100 bg-white p-5">
              <div className="flex items-center gap-3">
                <span className="grid size-10 place-items-center rounded-xl bg-orange-50 text-accent">
                  <Clock3 className="size-5" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-sm text-slate-500">Time limit</p>
                  <p className="font-heading text-xl font-bold">{loading ? "…" : `${durationMinutes} minutes`}</p>
                </div>
              </div>
            </div>
            <p className="text-sm leading-6 text-slate-600">
              Covers programming basics, variables, conditions, loops, functions, object-oriented programming, and data structures.
            </p>
          </aside>
        </div>
      </section>
    </main>
  );
}
