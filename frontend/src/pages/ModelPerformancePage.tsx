import { useQuery } from "@tanstack/react-query";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "../api/client";
import { EmptyState, ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";

export function ModelPerformancePage() {
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["models-performance"],
    queryFn: apiClient.getModelsPerformance,
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (isError) return <ErrorBanner error={error} />;

  const modelEntries = Object.entries(data?.models ?? {});
  if (modelEntries.length === 0) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold tracking-tight">Model Performance</h1>
        <EmptyState
          title="No Trained Model Metrics Loaded"
          description="Run notebooks 01–06 in Google Colab and extract ipl_artifacts.zip into ml/artifacts/ to view real test metrics, calibration curves, and baseline comparisons."
        />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Model Performance & Calibration</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Metrics loaded directly from exported <code>metrics.json</code> on the untouched test set
          (2025–2026).
        </p>
      </div>

      {modelEntries.map(([name, bundle]) => {
        const tm = bundle.test_metrics;
        const calData =
          tm.calibration_curve?.mean_predicted_prob.map((p, idx) => ({
            predicted: Number(p.toFixed(3)),
            actual: Number((tm.calibration_curve?.fraction_of_positives[idx] ?? 0).toFixed(3)),
            ideal: Number(p.toFixed(3)),
          })) ?? [];

        return (
          <section
            key={name}
            className="space-y-5 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold capitalize">
                {name.replace("_", " ")} · Best: {bundle.best_model}
              </h2>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                Test Samples: {tm.n_samples ?? "—"}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-6">
              {[
                ["Accuracy", tm.accuracy?.toFixed(3)],
                ["Precision", tm.precision?.toFixed(3)],
                ["Recall", tm.recall?.toFixed(3)],
                ["F1", tm.f1?.toFixed(3)],
                ["ROC-AUC", tm.roc_auc?.toFixed(3)],
                ["Brier Score", tm.brier_score?.toFixed(4)],
              ].map(([label, val]) => (
                <div
                  key={String(label)}
                  className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60"
                >
                  <p className="text-xs text-slate-500 dark:text-slate-400">{label}</p>
                  <p className="mt-0.5 tabular-nums text-lg font-bold">{val ?? "—"}</p>
                </div>
              ))}
            </div>

            {calData.length > 0 && (
              <div className="h-64 w-full">
                <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">
                  Calibration Curve (Predicted vs Actual Win Frequency)
                </p>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={calData}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis dataKey="predicted" type="number" domain={[0, 1]} />
                    <YAxis domain={[0, 1]} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="ideal"
                      stroke="#94A3B8"
                      strokeDasharray="4 4"
                      dot={false}
                      name="Perfect Calibration"
                    />
                    <Line
                      type="monotone"
                      dataKey="actual"
                      stroke="#3B82F6"
                      strokeWidth={2}
                      name="Model"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}

            {bundle.comparison_table && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800">
                      <th className="py-2 pr-4">Model</th>
                      <th className="py-2 pr-4">Test Acc</th>
                      <th className="py-2 pr-4">Test ROC-AUC</th>
                      <th className="py-2 pr-4">Test Log Loss</th>
                      <th className="py-2">Test Brier</th>
                    </tr>
                  </thead>
                  <tbody className="tabular-nums">
                    {Object.entries(bundle.comparison_table).map(([mName, mVals]) => (
                      <tr
                        key={mName}
                        className="border-b border-slate-100 dark:border-slate-800/60"
                      >
                        <td className="py-2 pr-4 font-medium">{mName}</td>
                        <td className="py-2 pr-4">{mVals.test_accuracy?.toFixed(3)}</td>
                        <td className="py-2 pr-4">{mVals.test_roc_auc?.toFixed(3)}</td>
                        <td className="py-2 pr-4">{mVals.test_log_loss?.toFixed(4)}</td>
                        <td className="py-2">{mVals.test_brier_score?.toFixed(4)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        );
      })}
    </div>
  );
}
