import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";

export function PlayerAnalyticsPage() {
  const [search, setSearch] = useState("");
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["players", search],
    queryFn: () => apiClient.getPlayers(search, 50),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Player Analytics</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Career batting average, strike rate, bowling economy, and wicket totals.
        </p>
      </div>

      <input
        type="search"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search player name (e.g. Kohli, Bumrah)..."
        aria-label="Search player"
        className="w-full max-w-md rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
      />

      {isLoading && <LoadingSkeleton rows={4} />}
      {isError && <ErrorBanner error={error} />}
      {data && data.players.length === 0 && (
        <EmptyState
          title="No Player Data Loaded"
          description="Export analytics from Colab (06_export.ipynb) into ml/artifacts/analytics/ to explore player batting and bowling metrics."
        />
      )}
      {data && data.players.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                <th className="p-3">Player</th>
                <th className="p-3">Matches</th>
                <th className="p-3">Runs</th>
                <th className="p-3">Avg</th>
                <th className="p-3">SR</th>
                <th className="p-3">Wickets</th>
                <th className="p-3">Econ</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {data.players.map((p) => (
                <tr key={p.player} className="border-b border-slate-100 dark:border-slate-800/60">
                  <td className="p-3 font-medium">{p.player}</td>
                  <td className="p-3">{p.matches}</td>
                  <td className="p-3">{p.runs}</td>
                  <td className="p-3">{p.batting_average}</td>
                  <td className="p-3">{p.strike_rate}</td>
                  <td className="p-3">{p.wickets}</td>
                  <td className="p-3">{p.economy}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
