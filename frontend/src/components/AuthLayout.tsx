import { BookOpenCheck, BrainCircuit, ChartNoAxesCombined } from "lucide-react";
import { Link, Outlet } from "react-router-dom";

export function AuthLayout() {
  return (
    <main className="mx-auto grid min-h-[calc(100vh-64px)] max-w-7xl items-center gap-12 px-4 py-10 sm:px-6 lg:grid-cols-[.9fr_1.1fr] lg:py-16">
      <aside className="hidden lg:block">
        <span className="grid size-14 place-items-center rounded-2xl bg-primary text-white">
          <BrainCircuit className="size-7" aria-hidden="true" />
        </span>
        <h1 className="mt-7 max-w-lg font-heading text-5xl font-bold leading-tight">
          Your next step should fit <span className="text-primary">you.</span>
        </h1>
        <p className="mt-5 max-w-lg text-lg leading-8 text-slate-600">
          Start with a clear picture of what you know. Build confidence through a learning path shaped by your progress.
        </p>
        <ul className="mt-8 space-y-4 text-slate-700">
          <li className="flex items-center gap-3"><BookOpenCheck className="size-5 text-primary" aria-hidden="true" /> Lessons that meet you at your level</li>
          <li className="flex items-center gap-3"><ChartNoAxesCombined className="size-5 text-primary" aria-hidden="true" /> Progress you can actually measure</li>
        </ul>
      </aside>
      <section className="mx-auto w-full max-w-xl rounded-3xl border border-indigo-100 bg-white p-6 shadow-card sm:p-9">
        <Link to="/" className="font-heading text-lg font-bold text-primary lg:hidden">Pathwise Learning</Link>
        <Outlet />
      </section>
    </main>
  );
}
