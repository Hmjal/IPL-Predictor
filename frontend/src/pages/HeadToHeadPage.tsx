import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";
import { CANONICAL_TEAMS } from "../theme/teams";

export function HeadToHeadPage() {
  const [teamA, setTeamA] = useState<string>("Mumbai Indians");
  const [teamB, setTeamB] = useState<string>("Chennai Super Kings");

  const sameTeam = teamA === teamB;
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["h2h", teamA, teamB],
    queryFn: () => apiClient.getHeadToHead(teamA, teamB),
    enabled: !sameTeam,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Head-to-Head Comparison</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Canonical franchise-vs-franchise historical record.
        </p>
      </div>

      <div className="grid gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-2 dark:border-slate-800 dark:bg-slate-900">
        <label className="space-y-1 text-sm">
          <span className="font-medium">Franchise A</span>
          <select
            value={teamA}
            onChange={(e) => setTeamA(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          >
            {CANONICAL_TEAMS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1 text-sm">
          <span className="font-medium">Franchise B</span>
          <select
            value={teamB}
            onChange={(e) => setTeamB(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          >
            {CANONICAL_TEAMS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>
      </div>

      {sameTeam && (
        <EmptyState
          title="Select Two Different Franchises"
          description="Choose two distinct IPL franchises to view their head-to-head record."
        />
      )}
      {!sameTeam && isLoading && <LoadingSkeleton rows={1} />}
      {!sameTeam && isError && <ErrorBanner error={error} />}
      {!sameTeam && data && (
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5 text-center dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500 dark:text-slate-400">{data.team_a} Wins</p>
            <p className="mt-1 tabular-nums text-3xl font-bold text-blue-600">{data.team_a_wins}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 text-center dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500 dark:text-slate-400">Total Matches</p>
            <p className="mt-1 tabular-nums text-3xl font-bold">{data.matches}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 text-center dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500 dark:text-slate-400">{data.team_b} Wins</p>
            <p className="mt-1 tabular-nums text-3xl font-bold text-amber-500">
              {data.team_b_wins}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
