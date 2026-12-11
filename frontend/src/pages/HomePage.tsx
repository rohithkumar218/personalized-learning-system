import { ArrowRight, BarChart3, Brain, MessageCircleMore, Route } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "../components/ui/button";

const features = [
  {
    icon: Brain,
    title: "Know where you stand",
    description: "A diagnostic assessment identifies strengths and improvement areas from evidence.",
  },
  {
    icon: Route,
    title: "Follow a personal path",
    description: "Your next lesson and practice questions adapt to measured topic performance.",
  },
  {
    icon: MessageCircleMore,
    title: "Learn with an AI buddy",
    description: "Get explanations and hints grounded in your current lesson and learning level.",
  },
  {
    icon: BarChart3,
    title: "See meaningful progress",
    description: "Track real completion, quiz attempts, streaks, and topic proficiency over time.",
  },
];

export function HomePage() {
  return (
    <main>
      <section className="relative overflow-hidden">
        <div className="mx-auto grid min-h-[620px] max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-[1.05fr_.95fr] lg:py-20">
          <div className="max-w-2xl">
            <p className="mb-5 inline-flex rounded-full border border-indigo-200 bg-white px-4 py-2 text-sm font-bold text-primary">
              Adaptive learning for every learner
            </p>
            <h1 className="font-heading text-5xl leading-[1.05] tracking-tight sm:text-6xl lg:text-7xl">
              Learn at the pace that fits <span className="text-primary">you.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-slate-600">
              Pathwise turns assessment and learning activity into an individualized route—without guesswork or generic recommendations.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Button asChild>
                <Link to="/dashboard">
                  Explore your dashboard
                  <ArrowRight className="size-4" aria-hidden="true" />
                </Link>
              </Button>
              <Button asChild variant="secondary">
                <Link to="/courses">Browse the Python course</Link>
              </Button>
            </div>
          </div>

          <div className="relative mx-auto w-full max-w-xl">
            <div className="rounded-[28px] border border-indigo-100 bg-white p-5 shadow-card sm:p-7">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-bold text-slate-500">Today&apos;s learning</p>
                  <p className="mt-1 font-heading text-2xl font-bold">Python Foundations</p>
                </div>
                <div className="grid size-14 place-items-center rounded-2xl bg-indigo-50 font-heading text-lg font-bold text-primary">
                  68%
                </div>
              </div>
              <div className="mt-7 grid grid-cols-2 gap-3">
                <div className="rounded-2xl bg-canvas p-4">
                  <p className="text-sm text-slate-500">Current level</p>
                  <p className="mt-1 font-heading text-xl font-bold text-primary">Moderate</p>
                </div>
                <div className="rounded-2xl bg-orange-50 p-4">
                  <p className="text-sm text-slate-500">Daily streak</p>
                  <p className="mt-1 font-heading text-xl font-bold text-accent">Start today</p>
                </div>
              </div>
              <div className="mt-3 rounded-2xl border border-indigo-100 p-4">
                <p className="text-sm font-bold text-slate-500">Recommended next</p>
                <p className="mt-2 font-heading text-lg font-bold">Practice Python Loops</p>
                <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-100">
                  <div className="h-full w-2/3 rounded-full bg-primary" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="border-y border-indigo-100 bg-white py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="max-w-2xl">
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-primary">A complete learning loop</p>
            <h2 className="mt-3 font-heading text-4xl font-bold">From assessment to achievement</h2>
          </div>
          <div className="mt-10 grid gap-5 md:grid-cols-2">
            {features.map((feature) => {
              const Icon = feature.icon;
              return (
                <article key={feature.title} className="rounded-2xl border border-indigo-100 p-6 transition-all duration-200 hover:-translate-y-1 hover:shadow-card">
                  <span className="grid size-12 place-items-center rounded-xl bg-indigo-50 text-primary">
                    <Icon className="size-6" aria-hidden="true" />
                  </span>
                  <h3 className="mt-5 font-heading text-2xl font-bold">{feature.title}</h3>
                  <p className="mt-2 leading-7 text-slate-600">{feature.description}</p>
                </article>
              );
            })}
          </div>
        </div>
      </section>
    </main>
  );
}
