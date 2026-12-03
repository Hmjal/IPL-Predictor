import { motion } from "framer-motion";
import { getTeamTheme } from "../theme/teams";

interface ProbabilityBarProps {
  teamA: string;
  teamB: string;
  probA: number;
  probB: number;
  confidence: "Low" | "Moderate" | "High";
  modelName: string;
  modelVersion: string;
}

export function ProbabilityBar({
  teamA,
  teamB,
  probA,
  probB,
  confidence,
  modelName,
  modelVersion,
}: ProbabilityBarProps) {
  const pctA = Math.round(probA * 1000) / 10;
  const pctB = Math.round(probB * 1000) / 10;
  const themeA = getTeamTheme(teamA);
  const themeB = getTeamTheme(teamB);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Win Probability · {modelName.replace("_", " ")} (v{modelVersion})
        </span>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
          Confidence: {confidence}
        </span>
      </div>

      <div className="mb-2 flex items-baseline justify-between gap-4">
        <div>
          <p className="text-sm font-semibold">{teamA}</p>
          <p className="tabular-nums text-2xl font-bold" style={{ color: themeA.color }}>
            {pctA.toFixed(1)}%
          </p>
        </div>
        <div className="text-right">
          <p className="text-sm font-semibold">{teamB}</p>
          <p className="tabular-nums text-2xl font-bold" style={{ color: themeB.color }}>
            {pctB.toFixed(1)}%
          </p>
        </div>
      </div>

      <div className="flex h-4 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
        <motion.div
          initial={{ width: "50%" }}
          animate={{ width: `${pctA}%` }}
          transition={{ duration: 0.45, ease: "easeOut" }}
          style={{ backgroundColor: themeA.color }}
          aria-label={`${teamA} win probability ${pctA.toFixed(1)}%`}
        />
        <motion.div
          initial={{ width: "50%" }}
          animate={{ width: `${pctB}%` }}
          transition={{ duration: 0.45, ease: "easeOut" }}
          style={{ backgroundColor: themeB.color }}
          aria-label={`${teamB} win probability ${pctB.toFixed(1)}%`}
        />
      </div>
    </div>
  );
}
