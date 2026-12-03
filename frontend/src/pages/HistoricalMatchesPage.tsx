import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";
import { CANONICAL_TEAMS } from "../theme/teams";

export function HistoricalMatchesPage() {
  const [season, setSeason] = useState<string>("");
  const [team, setTeam] = useState<string>("");

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["matches", season, team],
    queryFn: () =>
      apiClient.getMatches({
        season: season ? Number(season) : undefined,
        team: team || undefined,
        limit: 40,
      }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Historical Matches</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Canonical IPL matches with DLS and Super Over indicators.
        </p>
      </div>

      <div className="flex flex-wrap gap-3">
        <select
          value={season}
          onChange={(e) => setSeason(e.target.value)}
          aria-label="Filter by season"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Seasons</option>
          {Array.from({ length: 19 }, (_, i) => 2026 - i).map((yr) => (
            <option key={yr} value={yr}>
              {yr}
            </option>
          ))}
        </select>

        <select
          value={team}
          onChange={(e) => setTeam(e.target.value)}
          aria-label="Filter by franchise"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Franchises</option>
          {CANONICAL_TEAMS.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      {isLoading && <LoadingSkeleton rows={4} />}
      {isError && <ErrorBanner error={error} />}
      {data && data.items.length === 0 && (
        <EmptyState
          title="No Historical Matches Loaded"
          description="Export analytics from Colab (06_export.ipynb) into ml/artifacts/analytics/ to browse canonical match records."
        />
      )}
      {data && data.items.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                <th className="p-3">Date</th>
                <th className="p-3">Match</th>
                <th className="p-3">Venue</th>
                <th className="p-3">Winner</th>
                <th className="p-3">Flags</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((m) => (
                <tr key={m.match_id} className="border-b border-slate-100 dark:border-slate-800/60">
                  <td className="p-3 tabular-nums whitespace-nowrap">{m.match_date}</td>
                  <td className="p-3 font-medium">
                    {m.team1} vs {m.team2}
                  </td>
                  <td className="p-3 text-slate-500 dark:text-slate-400">{m.venue}</td>
                  <td className="p-3 font-semibold text-emerald-600 dark:text-emerald-400">
                    {m.winner}
                  </td>
                  <td className="p-3 space-x-1">
                    {m.is_dls && (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-xs text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                        DLS
                      </span>
                    )}
                    {m.is_super_over_match && (
                      <span className="rounded bg-purple-100 px-1.5 py-0.5 text-xs text-purple-800 dark:bg-purple-950 dark:text-purple-300">
                        Super Over
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
