import { FormEvent, useEffect, useState } from "react";
import { LoaderCircle } from "lucide-react";

import { Button } from "../components/ui/button";
import { ApiError } from "../lib/api";
import { fetchCareerProfile, updateCareerProfile, type CareerProfile } from "../lib/career";

export function CareerProfilePage() {
  const [profile, setProfile] = useState<CareerProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [interests, setInterests] = useState("");
  const [skills, setSkills] = useState("");
  const [location, setLocation] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [projectExperience, setProjectExperience] = useState("");

  useEffect(() => {
    void (async () => {
      try {
        const data = await fetchCareerProfile();
        setProfile(data);
        setInterests(data.career_interests.join(", "));
        setSkills(data.demonstrated_skills.join(", "));
        setLocation(data.preferred_location ?? "");
        setWorkMode(data.preferred_work_mode ?? "");
        setProjectExperience(data.project_experience ?? "");
      } catch (requestError) {
        setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not load your career profile.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    setWorking(true);
    setError("");
    setSuccess("");
    try {
      const payload = {
        preferred_location: location || null,
        preferred_work_mode: workMode ? workMode as "Remote" | "Hybrid" | "On-site" : null,
        career_interests: interests.split(",").map((item) => item.trim()).filter(Boolean),
        demonstrated_skills: skills.split(",").map((item) => item.trim()).filter(Boolean),
        project_experience: projectExperience || null,
      };
      setProfile(await updateCareerProfile(payload));
      setSuccess("Career preferences saved.");
    } catch (requestError) {
      setError(requestError instanceof ApiError || requestError instanceof Error ? requestError.message : "Could not save your career profile.");
    } finally {
      setWorking(false);
    }
  }

  if (loading) return <main className="grid min-h-[calc(100vh-64px)] place-items-center"><LoaderCircle className="size-6 animate-spin text-primary" aria-label="Loading career profile" /></main>;

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
      <header>
        <p className="text-sm font-bold text-primary">Career profile</p>
        <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">Your learning-to-career profile</h1>
      </header>
      {error && <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</p>}
      {success && <p role="status" className="mt-5 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-900">{success}</p>}
      {profile && (
        <section className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ["Completed topics", String(profile.completed_topics.length)],
            ["Demonstrated topic skills", String(profile.demonstrated_topic_skills.length)],
            ["Completed lessons", String(profile.completed_lessons.length)],
            ["Assessment average", profile.assessment_average === null ? "Not yet" : `${profile.assessment_average.toFixed(1)}%`],
          ].map(([label, value]) => (
            <article key={label} className="rounded-2xl border border-indigo-100 bg-white p-5">
              <p className="text-sm font-semibold text-slate-500">{label}</p>
              <p className="mt-2 font-heading text-2xl font-bold">{value}</p>
            </article>
          ))}
        </section>
      )}
      <form onSubmit={(event) => void save(event)} className="mt-6 grid gap-5 rounded-2xl border border-indigo-100 bg-white p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <label><span className="text-sm font-bold">Preferred location</span><input value={location} onChange={(event) => setLocation(event.target.value)} className="mt-2 min-h-11 w-full rounded-lg border border-indigo-200 px-3" /></label>
          <label><span className="text-sm font-bold">Preferred work mode</span><select value={workMode} onChange={(event) => setWorkMode(event.target.value)} className="mt-2 min-h-11 w-full rounded-lg border border-indigo-200 px-3"><option value="">No preference</option><option>Remote</option><option>Hybrid</option><option>On-site</option></select></label>
        </div>
        <label><span className="text-sm font-bold">Career interests</span><input value={interests} onChange={(event) => setInterests(event.target.value)} placeholder="Python, data, software development" className="mt-2 min-h-11 w-full rounded-lg border border-indigo-200 px-3" /></label>
        <label><span className="text-sm font-bold">Demonstrated skills you supplied</span><input value={skills} onChange={(event) => setSkills(event.target.value)} placeholder="Python, Git, problem solving" className="mt-2 min-h-11 w-full rounded-lg border border-indigo-200 px-3" /><span className="mt-1 block text-xs leading-5 text-slate-500">Completed lessons prove learning activity, not professional work experience. Add only skills you can verify.</span></label>
        <label><span className="text-sm font-bold">Relevant project experience</span><textarea value={projectExperience} onChange={(event) => setProjectExperience(event.target.value)} maxLength={3000} rows={5} className="mt-2 w-full resize-y rounded-lg border border-indigo-200 px-3 py-3" /></label>
        <Button type="submit" disabled={working} className="justify-self-start">
          {working && <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />}
          Save career profile
        </Button>
      </form>
    </main>
  );
}
