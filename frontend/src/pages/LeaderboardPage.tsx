import { useEffect, useState } from "react";
import { ArrowLeft, Crown, LoaderCircle, Medal, Trophy } from "lucide-react";
import { Link } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError, apiRequest } from "../lib/api";
import { fetchLeaderboard, type Leaderboard } from "../lib/gamification";

function errorText(error: unknown): string {
  return error instanceof ApiError || error instanceof Error
    ? error.message
    : "We could not load the leaderboard.";
}

export function LeaderboardPage() {
  const [period, setPeriod] = useState<"weekly" | "all_time">("weekly");
  const [leaderboard, setLeaderboard] = useState<Leaderboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load(nextPeriod: "weekly" | "all_time" = period) {
    setLoading(true);
    setError("");
    try {
      setLeaderboard(await fetchLeaderboard(nextPeriod));
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load(period);
  }, [period]);

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-5xl px-4 py-8 sm:px-6 sm:py-10">
      <Link
        to="/dashboard"
        className="inline-flex min-h-11 items-center gap-2 rounded-lg pr-3 text-sm font-bold text-primary hover:underline focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Dashboard
      </Link>
      <header className="mt-4 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-bold text-primary">Community progress</p>
          <h1 className="mt-1 font-heading text-3xl font-bold sm:text-4xl">Leaderboard</h1>
        </div>
        <div className="flex rounded-xl border border-indigo-100 bg-white p-1" aria-label="Leaderboard period">
          {([
            ["weekly", "This week"],
            ["all_time", "All time"],
          ] as const).map(([value, label]) => (
            <button
              key={value}
              type="button"
              onClick={() => setPeriod(value)}
              className={`min-h-11 rounded-lg px-4 text-sm font-bold ${
                period === value ? "bg-primary text-white" : "text-slate-600 hover:bg-indigo-50"
              }`}
              aria-pressed={period === value}
            >
              {label}
            </button>
          ))}
        </div>
      </header>

      {error && (
        <p role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </p>
      )}
      {loading ? (
        <div className="mt-6 flex min-h-72 items-center justify-center rounded-2xl border border-indigo-100 bg-white">
          <p className="flex items-center gap-3 font-semibold text-slate-600">
            <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
            Loading rankings…
          </p>
        </div>
      ) : leaderboard ? (
        <section className="mt-6">
          {leaderboard.own_rank !== null && (
            <article className="mb-5 flex items-center justify-between rounded-2xl border border-indigo-200 bg-indigo-50 p-5">
              <div>
                <p className="text-sm font-bold text-primary">Your rank</p>
                <p className="mt-1 font-heading text-3xl font-bold">#{leaderboard.own_rank}</p>
              </div>
              <p className="text-right font-heading text-2xl font-bold">{leaderboard.own_xp} XP</p>
            </article>
          )}
          <div className="overflow-hidden rounded-2xl border border-indigo-100 bg-white">
            {leaderboard.entries.length === 0 ? (
              <p className="p-8 text-center leading-7 text-slate-600">
                No ranked students yet. Complete a lesson to earn your first XP.
              </p>
            ) : (
              <ol>
                {leaderboard.entries.map((entry) => (
                  <li
                    key={entry.user_id}
                    className={`flex items-center gap-4 border-b border-indigo-50 px-4 py-4 last:border-b-0 sm:px-6 ${
                      entry.is_current_user ? "bg-indigo-50/70" : ""
                    }`}
                  >
                    <span className={`grid size-11 shrink-0 place-items-center rounded-xl ${
                      entry.rank === 1
                        ? "bg-amber-100 text-amber-700"
                        : entry.rank === 2
                          ? "bg-slate-100 text-slate-600"
                          : entry.rank === 3
                            ? "bg-orange-100 text-orange-700"
                            : "bg-indigo-50 text-primary"
                    }`}>
                      {entry.rank === 1
                        ? <Crown className="size-5" aria-hidden="true" />
                        : entry.rank <= 3
                          ? <Medal className="size-5" aria-hidden="true" />
                          : <Trophy className="size-5" aria-hidden="true" />}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-heading text-base font-bold">
                        #{entry.rank} {entry.display_name}
                        {entry.is_current_user && <span className="ml-2 text-xs font-bold text-primary">You</span>}
                      </p>
                    </div>
                    <p className="shrink-0 font-heading text-lg font-bold tabular-nums">{entry.total_xp} XP</p>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </section>
      ) : null}
    </main>
  );
}
