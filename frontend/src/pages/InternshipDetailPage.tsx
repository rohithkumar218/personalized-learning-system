import { useEffect, useState } from "react";
import { ArrowLeft, Bookmark, ExternalLink, LoaderCircle, MapPin } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import {
  createApplication,
  fetchOpportunity,
  saveOpportunity,
  unsaveOpportunity,
  type InternshipOpportunity,
} from "../lib/career";

export function InternshipDetailPage() {
  const { opportunityId = "" } = useParams();
  const [opportunity, setOpportunity] = useState<InternshipOpportunity | null>(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    void (async () => {
      setLoading(true);
      setError("");
      try {
        setOpportunity(await fetchOpportunity(Number(opportunityId)));
      } catch (requestError) {
        setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not load this opportunity.");
      } finally {
        setLoading(false);
      }
    })();
  }, [opportunityId]);

  async function toggleSaved() {
    if (!opportunity) return;
    setWorking(true);
    setError("");
    try {
      setOpportunity(opportunity.is_saved
        ? await unsaveOpportunity(opportunity.id).then(() => ({ ...opportunity, is_saved: false }))
        : await saveOpportunity(opportunity.id));
    } catch (requestError) {
      setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not update bookmark.");
    } finally {
      setWorking(false);
    }
  }

  async function recordInterest() {
    if (!opportunity) return;
    setWorking(true);
    setError("");
    setSuccess("");
    try {
      await createApplication({
        opportunity_id: opportunity.id,
        status: "Interested",
        external_application_url: opportunity.application_url,
      });
      setSuccess("Added to your application tracker as Interested.");
    } catch (requestError) {
      setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not update the tracker.");
    } finally {
      setWorking(false);
    }
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center">
        <LoaderCircle className="size-6 animate-spin text-primary" aria-label="Loading opportunity" />
      </main>
    );
  }
  if (error || !opportunity) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-10">
        <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-5 text-red-800">{error || "Opportunity not found."}</p>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
      <Link to="/internships" className="inline-flex min-h-11 items-center gap-2 rounded-lg pr-3 text-sm font-bold text-primary">
        <ArrowLeft className="size-4" aria-hidden="true" />
        All opportunities
      </Link>
      {opportunity.is_sample && (
        <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm font-bold text-amber-900">
          Development sample opportunity — not a real confirmed vacancy.
        </p>
      )}
      {success && <p role="status" className="mt-4 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-900">{success}</p>}
      {error && <p role="alert" className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</p>}

      <header className="mt-4 rounded-3xl border border-indigo-100 bg-white p-6 shadow-card sm:p-8">
        <div className="flex flex-col justify-between gap-5 md:flex-row">
          <div>
            <p className="text-sm font-bold text-primary">{opportunity.company_name}</p>
            <h1 className="mt-2 font-heading text-3xl font-bold">{opportunity.title}</h1>
            <div className="mt-4 flex flex-wrap gap-2 text-sm text-slate-600">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1"><MapPin className="size-4" aria-hidden="true" />{opportunity.location}</span>
              <span className="rounded-full bg-slate-100 px-3 py-1">{opportunity.work_mode}</span>
              <span className="rounded-full bg-slate-100 px-3 py-1">{opportunity.duration}</span>
            </div>
          </div>
          {opportunity.match_score !== null && (
            <span className="grid size-24 shrink-0 place-items-center rounded-2xl bg-indigo-50 text-center">
              <span><span className="block font-heading text-3xl font-bold text-primary">{opportunity.match_score}</span><span className="text-xs font-bold text-slate-500">match score</span></span>
            </span>
          )}
        </div>
        {opportunity.match_reason && <p className="mt-5 rounded-xl bg-indigo-50 p-4 text-sm leading-6 text-slate-700">{opportunity.match_reason}</p>}
        <div className="mt-6 flex flex-wrap gap-3">
          <a href={opportunity.application_url} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-2 rounded-lg bg-primary px-5 text-sm font-bold text-white">
            Open application
            <ExternalLink className="size-4" aria-hidden="true" />
          </a>
          <Button variant="secondary" type="button" onClick={() => void toggleSaved()} disabled={working}>
            <Bookmark className="size-4" fill={opportunity.is_saved ? "currentColor" : "none"} aria-hidden="true" />
            {opportunity.is_saved ? "Remove bookmark" : "Save opportunity"}
          </Button>
          <Button variant="secondary" type="button" onClick={() => void recordInterest()} disabled={working}>
            Add to tracker
          </Button>
        </div>
      </header>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_340px]">
        <section className="rounded-2xl border border-indigo-100 bg-white p-6">
          <h2 className="font-heading text-xl font-bold">About this opportunity</h2>
          <p className="mt-3 whitespace-pre-line leading-7 text-slate-700">{opportunity.description}</p>
          <h3 className="mt-6 font-heading text-lg font-bold">Eligibility</h3>
          <p className="mt-2 leading-7 text-slate-700">{opportunity.eligibility_criteria}</p>
        </section>
        <aside className="grid content-start gap-4">
          <article className="rounded-2xl border border-indigo-100 bg-white p-5">
            <h2 className="font-heading text-lg font-bold">Skills you have</h2>
            <p className="mt-3 text-sm leading-6 text-slate-700">{opportunity.skills_have.length ? opportunity.skills_have.join(", ") : "No matching learned skills identified yet."}</p>
          </article>
          <article className="rounded-2xl border border-orange-200 bg-orange-50 p-5">
            <h2 className="font-heading text-lg font-bold">Skills to improve</h2>
            <p className="mt-3 text-sm leading-6 text-slate-700">{opportunity.skills_missing.length ? opportunity.skills_missing.join(", ") : "No required skill gaps identified."}</p>
            {opportunity.suggested_lessons.length > 0 && (
              <div className="mt-4">
                <p className="text-sm font-bold">Suggested lessons</p>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-6">
                  {opportunity.suggested_lessons.map((lesson) => <li key={lesson}>{lesson}</li>)}
                </ul>
              </div>
            )}
          </article>
        </aside>
      </div>
    </main>
  );
}
