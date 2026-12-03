interface LiveScoreboardProps {
  battingTeam: string;
  bowlingTeam: string;
  target: number;
  score: number;
  overs: number;
  wickets: number;
  computedState?: Record<string, string | number>;
}

export function LiveScoreboard({
  battingTeam,
  bowlingTeam,
  target,
  score,
  overs,
  wickets,
  computedState,
}: LiveScoreboardProps) {
  const runsLeft = computedState?.runs_left ?? Math.max(0, target - score);
  const crr = computedState?.current_run_rate ?? "—";
  const rrr = computedState?.required_run_rate ?? "—";

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-900 p-5 text-white shadow-xs dark:border-slate-800">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
        <span>2ND INNINGS CHASE · VS {bowlingTeam.toUpperCase()}</span>
        <span className="tabular-nums">TARGET {target}</span>
      </div>
      <div className="mt-2 flex flex-wrap items-baseline justify-between gap-4">
        <div>
          <h3 className="text-lg font-semibold">{battingTeam}</h3>
          <p className="tabular-nums text-3xl font-bold tracking-tight">
            {score}/{wickets}{" "}
            <span className="text-base font-normal text-slate-400">({overs} ov)</span>
          </p>
        </div>
        <div className="flex gap-5 text-right tabular-nums">
          <div>
            <p className="text-xs text-slate-400">NEED</p>
            <p className="text-lg font-semibold text-amber-400">{runsLeft} runs</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">CRR</p>
            <p className="text-lg font-semibold">{crr}</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">RRR</p>
            <p className="text-lg font-semibold text-rose-400">{rrr}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
