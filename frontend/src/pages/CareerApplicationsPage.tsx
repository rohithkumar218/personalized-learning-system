import { useEffect, useState } from "react";
import { LoaderCircle } from "lucide-react";

import { ApiError } from "../lib/api";
import {
  fetchApplications,
  fetchSavedOpportunities,
  updateApplication,
  unsaveOpportunity,
  type InternshipApplication,
  type InternshipOpportunity,
} from "../lib/career";

export function CareerApplicationsPage() {
  const [saved, setSaved] = useState<InternshipOpportunity[]>([]);
  const [applications, setApplications] = useState<InternshipApplication[]>([]);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState<number | null>(null);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [savedData, applicationsData] = await Promise.all([
        fetchSavedOpportunities(),
        fetchApplications(),
      ]);
      setSaved(savedData);
      setApplications(applicationsData);
    } catch (requestError) {
      setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not load career applications.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function changeStatus(application: InternshipApplication, status: InternshipApplication["status"]) {
    setWorking(application.id);
    setError("");
    try {
      const updated = await updateApplication(application.id, { status, notes: application.notes ?? undefined });
      setApplications((current) => current.map((item) => item.id === updated.id ? updated : item));
    } catch (requestError) {
      setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not update application.");
    } finally {
      setWorking(null);
    }
  }

  if (loading) return <main className="grid min-h-[calc(100vh-64px)] place-items-center"><LoaderCircle className="size-6 animate-spin text-primary" aria-label="Loading applications" /></main>;

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      <header>
        <p className="text-sm font-bold text-primary">Career tracking</p>
        <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">Saved opportunities and applications</h1>
      </header>
      {error && <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</p>}

      <section className="mt-6">
        <h2 className="font-heading text-xl font-bold">Saved opportunities</h2>
        {saved.length === 0 ? (
          <p className="mt-3 rounded-xl border border-indigo-100 bg-white p-5 text-sm text-slate-600">No saved opportunities yet.</p>
        ) : (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {saved.map((opportunity) => (
              <article key={opportunity.id} className="rounded-xl border border-indigo-100 bg-white p-4">
                <p className="font-heading font-bold">{opportunity.title}</p>
                <p className="mt-1 text-sm text-primary">{opportunity.company_name}</p>
                <div className="mt-3 flex justify-between gap-3 text-xs text-slate-600">
                  <span>{opportunity.status === "active" ? "Currently active" : "Expired or closed"}</span>
                  <button type="button" onClick={async () => { await unsaveOpportunity(opportunity.id); await load(); }} className="font-bold text-red-700">Remove</button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="mt-8">
        <h2 className="font-heading text-xl font-bold">Application tracker</h2>
        {applications.length === 0 ? (
          <p className="mt-3 rounded-xl border border-indigo-100 bg-white p-5 text-sm text-slate-600">No applications recorded yet. External status is not queried automatically.</p>
        ) : (
          <div className="mt-3 grid gap-4">
            {applications.map((application) => (
              <article key={application.id} className="rounded-2xl border border-indigo-100 bg-white p-5">
                <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
                  <div>
                    <p className="font-heading text-lg font-bold">{application.opportunity_title}</p>
                    <p className="mt-1 text-sm font-semibold text-primary">{application.company_name}</p>
                    <p className="mt-2 text-xs text-slate-500">Recorded {new Date(application.application_date).toLocaleDateString()}</p>
                  </div>
                  <label>
                    <span className="sr-only">Application status</span>
                    <select
                      value={application.status}
                      onChange={(event) => void changeStatus(application, event.target.value as InternshipApplication["status"])}
                      disabled={working === application.id}
                      className="min-h-11 rounded-lg border border-indigo-200 px-3 text-sm font-bold"
                    >
                      {["Interested","Applied","Assessment","Interview","Selected","Rejected","Withdrawn"].map((status) => <option key={status}>{status}</option>)}
                    </select>
                  </label>
                </div>
                {application.notes && <p className="mt-3 rounded-xl bg-slate-50 p-3 text-sm text-slate-700">{application.notes}</p>}
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
