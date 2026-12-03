import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiClient } from "../api/client";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";

export function TeamAnalyticsPage() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["teams"],
    queryFn: apiClient.getTeams,
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (isError) return <ErrorBanner error={error} />;

  const teams = (data?.teams ?? []).filter((t) => t.matches > 0);
  if (teams.length === 0) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold tracking-tight">Team Analytics</h1>
        <EmptyState
          title="Precomputed Team Analytics Not Loaded"
          description="Export analytics from Colab (06_export.ipynb) into ml/artifacts/analytics/ to inspect franchise win rates and Elo ratings."
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Team Analytics</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Historical franchise win rates and latest point-in-time Elo ratings.
        </p>
      </div>

      <div className="h-72 w-full rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={teams} margin={{ bottom: 48 }}>
            <XAxis
              dataKey="team"
              angle={-25}
              textAnchor="end"
              interval={0}
              tick={{ fontSize: 10 }}
            />
            <YAxis domain={[0, 1]} />
            <Tooltip />
            <Bar dataKey="win_rate" fill="#3B82F6" radius={[4, 4, 0, 0]} name="Win Rate" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-800">
              <th className="p-3">Franchise</th>
              <th className="p-3">Matches</th>
              <th className="p-3">Wins</th>
              <th className="p-3">Win Rate</th>
              <th className="p-3">Latest Elo</th>
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {teams.map((t) => (
              <tr key={t.team} className="border-b border-slate-100 dark:border-slate-800/60">
                <td className="p-3 font-medium">{t.team}</td>
                <td className="p-3">{t.matches}</td>
                <td className="p-3">{t.wins}</td>
                <td className="p-3">{(t.win_rate * 100).toFixed(1)}%</td>
                <td className="p-3">{t.latest_elo ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
