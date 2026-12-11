import { FormEvent, useCallback, useEffect, useState } from "react";
import { Bookmark, BriefcaseBusiness, LoaderCircle, MapPin, Search } from "lucide-react";
import { Link } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import {
  fetchCareerProfile,
  fetchOpportunities,
  fetchSavedOpportunities,
  saveOpportunity,
  unsaveOpportunity,
  type CareerProfile,
  type InternshipOpportunity,
} from "../lib/career";

function errorText(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not load opportunities.";
}

export function InternshipsPage() {
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [opportunities, setOpportunities] = useState<InternshipOpportunity[]>([]);
  const [saved, setSaved] = useState<InternshipOpportunity[]>([]);
  const [search, setSearch] = useState("");
  const [skill, setSkill] = useState("");
  const [location, setLocation] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [sort, setSort] = useState("relevance");
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState<number | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params: Record<string, string> = { sort };
      if (search) params.search = search;
      if (skill) params.skill = skill;
      if (location) params.location = location;
      if (workMode) params.work_mode = workMode;
      const [profileData, listingData, savedData] = await Promise.all([
        fetchCareerProfile(),
        fetchOpportunities(params),
        fetchSavedOpportunities(),
      ]);
      setProfile(profileData);
      setOpportunities(listingData);
      setSaved(savedData);
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setLoading(false);
    }
  }, [search, skill, location, workMode, sort]);

  useEffect(() => {
    void load();
  }, [load]);

  async function toggleSaved(opportunity: InternshipOpportunity) {
    setWorking(opportunity.id);
    setError("");
    try {
      if (opportunity.is_saved) await unsaveOpportunity(opportunity.id);
      else await saveOpportunity(opportunity.id);
      await load();
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setWorking(null);
    }
  }

  function submitSearch(event: FormEvent) {
    event.preventDefault();
    void load();
  }

  if (loading) {
    return (
      <main className="grid min-h-[calc(100vh-64px)] place-items-center px-4" aria-live="polite">
        <p className="flex items-center gap-3 font-semibold text-slate-600">
          <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
          Loading internship opportunities…
        </p>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-8 sm:px-6 sm:py-10">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-bold text-primary">Career opportunities</p>
          <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">Explore internships</h1>
          <p className="mt-2 max-w-3xl leading-7 text-slate-600">
            Recommendations are heuristic matches based on actual course proficiency, preferences, and demonstration records—not hiring probabilities.
          </p>
        </div>
        <Button asChild variant="secondary">
          <Link to="/career/profile">Edit career profile</Link>
        </Button>
      </header>

      {error && <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</p>}

      <form onSubmit={submitSearch} className="mt-6 grid gap-3 rounded-2xl border border-indigo-100 bg-white p-4 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_1fr_auto]">
        <label>
          <span className="sr-only">Search title or company</span>
          <span className="relative block">
            <Search className="absolute left-3 top-3.5 size-4 text-slate-400" aria-hidden="true" />
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Title or company" className="min-h-11 w-full rounded-lg border border-indigo-200 pl-10 pr-3 outline-none focus:ring-4 focus:ring-indigo-100" />
          </span>
        </label>
        <input value={skill} onChange={(event) => setSkill(event.target.value)} placeholder="Skill" className="min-h-11 rounded-lg border border-indigo-200 px-3 outline-none focus:ring-4 focus:ring-indigo-100" />
        <input value={location} onChange={(event) => setLocation(event.target.value)} placeholder="Location" className="min-h-11 rounded-lg border border-indigo-200 px-3 outline-none focus:ring-4 focus:ring-indigo-100" />
        <select value={workMode} onChange={(event) => setWorkMode(event.target.value)} className="min-h-11 rounded-lg border border-indigo-200 px-3 outline-none focus:ring-4 focus:ring-indigo-100">
          <option value="">All work modes</option>
          <option>Remote</option>
          <option>Hybrid</option>
          <option>On-site</option>
        </select>
        <select value={sort} onChange={(event) => setSort(event.target.value)} className="min-h-11 rounded-lg border border-indigo-200 px-3 outline-none focus:ring-4 focus:ring-indigo-100" aria-label="Sort opportunities">
          <option value="relevance">Relevance</option>
          <option value="deadline">Deadline</option>
        </select>
      </form>

      {profile && (
        <section className="mt-6 grid gap-3 sm:grid-cols-3">
          <article className="rounded-xl border border-indigo-100 bg-indigo-50 p-4">
            <p className="text-xs font-bold uppercase text-primary">Your strongest demonstrated skills</p>
            <p className="mt-2 text-sm leading-6 text-slate-700">
              {profile.demonstrated_topic_skills.length ? profile.demonstrated_topic_skills.join(", ") : "Complete scored assessments to demonstrate topic proficiency."}
            </p>
          </article>
          <article className="rounded-xl border border-indigo-100 bg-white p-4">
            <p className="text-xs font-bold uppercase text-slate-500">Completed topics</p>
            <p className="mt-2 text-sm leading-6 text-slate-700">{profile.completed_topics.length ? profile.completed_topics.join(", ") : "No topics completed yet."}</p>
          </article>
          <article className="rounded-xl border border-indigo-100 bg-white p-4">
            <p className="text-xs font-bold uppercase text-slate-500">Saved opportunities</p>
            <p className="mt-2 font-heading text-2xl font-bold">{saved.length}</p>
          </article>
        </section>
      )}

      <section className="mt-7">
        {opportunities.length === 0 ? (
          <div className="rounded-2xl border border-indigo-100 bg-white p-8 text-center text-slate-600">
            No active opportunities match these filters.
          </div>
        ) : (
          <div className="grid gap-5 lg:grid-cols-2">
            {opportunities.map((opportunity) => (
              <article key={opportunity.id} className="rounded-2xl border border-indigo-100 bg-white p-5 shadow-card">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    {opportunity.is_sample && <span className="rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">Development sample</span>}
                    <h2 className="mt-2 font-heading text-xl font-bold">{opportunity.title}</h2>
                    <p className="mt-1 text-sm font-semibold text-primary">{opportunity.company_name}</p>
                  </div>
                  {opportunity.match_score !== null && (
                    <span className="shrink-0 rounded-xl bg-indigo-50 px-3 py-2 text-center">
                      <span className="block font-heading text-xl font-bold text-primary">{opportunity.match_score}</span>
                      <span className="text-xs font-bold text-slate-500">match score</span>
                    </span>
                  )}
                </div>
                <p className="mt-4 line-clamp-3 text-sm leading-6 text-slate-600">{opportunity.description}</p>
                <div className="mt-4 flex flex-wrap gap-2 text-xs font-semibold text-slate-600">
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1"><MapPin className="size-3.5" aria-hidden="true" />{opportunity.location}</span>
                  <span className="rounded-full bg-slate-100 px-3 py-1">{opportunity.work_mode}</span>
                  <span className="rounded-full bg-slate-100 px-3 py-1">Deadline {new Date(`${opportunity.application_deadline}T00:00:00`).toLocaleDateString()}</span>
                </div>
                {opportunity.match_reason && (
                  <p className="mt-4 rounded-xl bg-slate-50 p-3 text-xs leading-5 text-slate-600">{opportunity.match_reason}</p>
                )}
                <div className="mt-5 flex flex-wrap gap-3">
                  <Button asChild>
                    <Link to={`/internships/${opportunity.id}`}>View details</Link>
                  </Button>
                  <Button
                    variant="secondary"
                    type="button"
                    onClick={() => void toggleSaved(opportunity)}
                    disabled={working === opportunity.id}
                    aria-pressed={opportunity.is_saved}
                  >
                    {working === opportunity.id
                      ? <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
                      : <Bookmark className="size-4" fill={opportunity.is_saved ? "currentColor" : "none"} aria-hidden="true" />}
                    {opportunity.is_saved ? "Saved" : "Save"}
                  </Button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
