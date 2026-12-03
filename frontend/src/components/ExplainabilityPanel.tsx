import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Info } from "lucide-react";
import type { ExplainabilitySummary } from "../types/api";

interface ExplainabilityPanelProps {
  explainability: ExplainabilitySummary;
}

export function ExplainabilityPanel({ explainability }: ExplainabilityPanelProps) {
  const chartData = explainability.family_attributions.map((a) => ({
    family: a.family.replace(/_/g, " "),
    impact: a.impact,
    direction: a.direction,
  }));

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-3 flex items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold">Explainable AI (Feature Family Attributions)</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">{explainability.method}</p>
        </div>
      </div>

      <p className="mb-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-700 dark:bg-slate-800/70 dark:text-slate-200">
        {explainability.plain_language_summary}
      </p>

      {chartData.length > 0 && (
        <div className="h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} layout="vertical" margin={{ left: 24, right: 16 }}>
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="family" width={140} tick={{ fontSize: 11 }} />
              <Tooltip
                formatter={(value: unknown) => [Number(value).toFixed(4), "Log-Odds Impact"]}
              />
              <Bar dataKey="impact" radius={[0, 4, 4, 0]}>
                {chartData.map((entry, idx) => (
                  <Cell
                    key={idx}
                    fill={entry.impact > 0 ? "#10B981" : entry.impact < 0 ? "#EF4444" : "#64748B"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      <p className="mt-3 flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
        <Info className="h-3.5 w-3.5 shrink-0" />
        {explainability.disclaimer}
      </p>
    </section>
  );
}
