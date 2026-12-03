import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";
import { CANONICAL_TEAMS } from "../theme/teams";

export function PredictionHistoryPage() {
  const [modelFilter, setModelFilter] = useState("");
  const [teamFilter, setTeamFilter] = useState("");
  const queryClient = useQueryClient();

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["history", modelFilter, teamFilter],
    queryFn: () =>
      apiClient.getHistory({
        model_name: modelFilter || undefined,
        team: teamFilter || undefined,
        limit: 50,
      }),
  });

  const recordMutation = useMutation({
    mutationFn: ({ id, winner }: { id: string; winner: string }) =>
      apiClient.recordHistoryResult(id, winner),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["history"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Prediction History</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          MongoDB-backed audit log of predictions, model versions, and recorded outcomes.
        </p>
      </div>

      <div className="flex flex-wrap gap-3">
        <select
          value={modelFilter}
          onChange={(e) => setModelFilter(e.target.value)}
          aria-label="Filter by model"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Models</option>
          <option value="pre_match">Pre-Match</option>
          <option value="post_toss">Post-Toss</option>
          <option value="live_chase">Live Chase</option>
        </select>

        <select
          value={teamFilter}
          onChange={(e) => setTeamFilter(e.target.value)}
          aria-label="Filter by team"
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

      {data?.available && data.recorded_summary && (
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500 dark:text-slate-400">Recorded Outcomes</p>
            <p className="mt-0.5 tabular-nums text-2xl font-bold">
              {data.recorded_summary.total_recorded}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500 dark:text-slate-400">Correct Predictions</p>
            <p className="mt-0.5 tabular-nums text-2xl font-bold text-emerald-600">
              {data.recorded_summary.correct}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Realised Accuracy (Recorded Only)
            </p>
            <p className="mt-0.5 tabular-nums text-2xl font-bold">
              {data.recorded_summary.accuracy !== null
                ? `${(data.recorded_summary.accuracy * 100).toFixed(1)}%`
                : "—"}
            </p>
          </div>
        </div>
      )}

      {isLoading && <LoadingSkeleton rows={3} />}
      {isError && <ErrorBanner error={error} />}
      {data && !data.available && (
        <EmptyState title="Prediction History Unavailable" description={data.message} />
      )}
      {data && data.available && data.items.length === 0 && (
        <EmptyState
          title="No Predictions Recorded Yet"
          description="Make a pre-match or live chase prediction to see it logged here."
        />
      )}
      {data && data.available && data.items.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                <th className="p-3">Time (UTC)</th>
                <th className="p-3">Model</th>
                <th className="p-3">Matchup</th>
                <th className="p-3">Probabilities</th>
                <th className="p-3">Actual Winner</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {data.items.map((item) => (
                <tr
                  key={item.prediction_id}
                  className="border-b border-slate-100 dark:border-slate-800/60"
                >
                  <td className="p-3 whitespace-nowrap text-slate-500 dark:text-slate-400">
                    {item.created_at.slice(0, 19).replace("T", " ")}
                  </td>
                  <td className="p-3">
                    <span className="font-medium">{item.model_name}</span>{" "}
                    <span className="text-xs text-slate-500">v{item.model_version}</span>
                  </td>
                  <td className="p-3 font-medium">
                    {item.team_a} vs {item.team_b}
                  </td>
                  <td className="p-3">
                    {(item.team_a_win_probability * 100).toFixed(1)}% /{" "}
                    {(item.team_b_win_probability * 100).toFixed(1)}%
                  </td>
                  <td className="p-3">
                    {item.actual_winner ? (
                      <span
                        className={`font-semibold ${
                          item.is_correct ? "text-emerald-600" : "text-rose-600"
                        }`}
                      >
                        {item.actual_winner} ({item.is_correct ? "Correct" : "Missed"})
                      </span>
                    ) : (
                      <div className="flex flex-wrap gap-1">
                        <button
                          type="button"
                          onClick={() =>
                            recordMutation.mutate({ id: item.prediction_id, winner: item.team_a })
                          }
                          className="rounded border border-slate-300 px-2 py-0.5 text-xs hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                        >
                          {item.team_a}
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            recordMutation.mutate({ id: item.prediction_id, winner: item.team_b })
                          }
                          className="rounded border border-slate-300 px-2 py-0.5 text-xs hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                        >
                          {item.team_b}
                        </button>
                      </div>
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
