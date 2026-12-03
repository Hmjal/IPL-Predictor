import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { ExplainabilityPanel } from "../components/ExplainabilityPanel";
import { LiveScoreboard } from "../components/LiveScoreboard";
import { ProbabilityBar } from "../components/ProbabilityBar";
import { ErrorBanner, SimulationBanner } from "../components/StateFeedback";
import { DEFAULT_VENUES } from "../theme/teams";

export function SimulatorPage() {
  const [target, setTarget] = useState(190);
  const [score, setScore] = useState(120);
  const [completedOvers, setCompletedOvers] = useState(14);
  const [wickets, setWickets] = useState(3);
  const [runsLast12, setRunsLast12] = useState(20);

  const mutation = useMutation({
    mutationFn: () =>
      apiClient.predictLive({
        batting_team: "Mumbai Indians",
        bowling_team: "Chennai Super Kings",
        venue: DEFAULT_VENUES[0],
        target,
        current_score: Math.min(score, target - 1),
        overs: completedOvers,
        wickets_lost: wickets,
        runs_last_12_balls: runsLast12,
        runs_last_30_balls: Math.round(runsLast12 * 2.2),
        wickets_last_30_balls: Math.min(wickets, 2),
        is_impact_player_era: true,
      }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Match What-If Simulator</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Explore how chase pressure, wickets in hand, and momentum shift real model probabilities.
        </p>
      </div>

      <SimulationBanner label="INTERACTIVE WHAT-IF SIMULATOR" />

      <LiveScoreboard
        battingTeam="Mumbai Indians"
        bowlingTeam="Chennai Super Kings"
        target={target}
        score={Math.min(score, target - 1)}
        overs={completedOvers}
        wickets={wickets}
        computedState={mutation.data?.computed_state}
      />

      <div className="grid gap-5 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-2 dark:border-slate-800 dark:bg-slate-900">
        <label className="space-y-1 text-sm">
          <div className="flex justify-between">
            <span>Target</span>
            <span className="tabular-nums font-semibold">{target}</span>
          </div>
          <input
            type="range"
            min={120}
            max={250}
            value={target}
            onChange={(e) => setTarget(Number(e.target.value))}
            className="w-full"
          />
        </label>

        <label className="space-y-1 text-sm">
          <div className="flex justify-between">
            <span>Current Score</span>
            <span className="tabular-nums font-semibold">{Math.min(score, target - 1)}</span>
          </div>
          <input
            type="range"
            min={0}
            max={target - 1}
            value={Math.min(score, target - 1)}
            onChange={(e) => setScore(Number(e.target.value))}
            className="w-full"
          />
        </label>

        <label className="space-y-1 text-sm">
          <div className="flex justify-between">
            <span>Completed Overs</span>
            <span className="tabular-nums font-semibold">{completedOvers}.0</span>
          </div>
          <input
            type="range"
            min={1}
            max={19}
            value={completedOvers}
            onChange={(e) => setCompletedOvers(Number(e.target.value))}
            className="w-full"
          />
        </label>

        <label className="space-y-1 text-sm">
          <div className="flex justify-between">
            <span>Wickets Lost</span>
            <span className="tabular-nums font-semibold">{wickets}</span>
          </div>
          <input
            type="range"
            min={0}
            max={9}
            value={wickets}
            onChange={(e) => setWickets(Number(e.target.value))}
            className="w-full"
          />
        </label>

        <label className="space-y-1 text-sm sm:col-span-2">
          <div className="flex justify-between">
            <span>Runs in Last 12 Balls</span>
            <span className="tabular-nums font-semibold">{runsLast12}</span>
          </div>
          <input
            type="range"
            min={0}
            max={48}
            value={runsLast12}
            onChange={(e) => setRunsLast12(Number(e.target.value))}
            className="w-full"
          />
        </label>

        <div className="sm:col-span-2">
          <button
            type="button"
            onClick={() => mutation.mutate()}
            disabled={mutation.isPending}
            className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {mutation.isPending ? "Simulating..." : "Run Simulation via API"}
          </button>
        </div>
      </div>

      {mutation.isError && <ErrorBanner error={mutation.error} />}
      {mutation.data && (
        <div className="space-y-4">
          <ProbabilityBar
            teamA={mutation.data.team_a}
            teamB={mutation.data.team_b}
            probA={mutation.data.team_a_win_probability}
            probB={mutation.data.team_b_win_probability}
            confidence={mutation.data.confidence_label}
            modelName={mutation.data.model_name}
            modelVersion={mutation.data.model_version}
          />
          <ExplainabilityPanel explainability={mutation.data.explainability} />
        </div>
      )}
    </div>
  );
}
