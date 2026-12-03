import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { ExplainabilityPanel } from "../components/ExplainabilityPanel";
import { LiveScoreboard } from "../components/LiveScoreboard";
import { ProbabilityBar } from "../components/ProbabilityBar";
import { ErrorBanner, LoadingSkeleton, SimulationBanner } from "../components/StateFeedback";
import { CANONICAL_TEAMS, DEFAULT_VENUES } from "../theme/teams";

const DEMO_SCENARIOS = [
  {
    label: "Tight Death-Overs Chase (16.2 ov)",
    batting_team: "Royal Challengers Bengaluru",
    bowling_team: "Kolkata Knight Riders",
    venue: "M Chinnaswamy Stadium, Bengaluru",
    target: 192,
    current_score: 148,
    overs: 16.2,
    wickets_lost: 4,
    runs_last_12_balls: 22,
    runs_last_30_balls: 54,
    wickets_last_30_balls: 1,
  },
  {
    label: "Powerplay Collapse (5.4 ov)",
    batting_team: "Mumbai Indians",
    bowling_team: "Chennai Super Kings",
    venue: "MA Chidambaram Stadium, Chepauk, Chennai",
    target: 176,
    current_score: 36,
    overs: 5.4,
    wickets_lost: 3,
    runs_last_12_balls: 8,
    runs_last_30_balls: 29,
    wickets_last_30_balls: 3,
  },
];

export function LiveMatchPage() {
  const [simulationMode, setSimulationMode] = useState(false);
  const [battingTeam, setBattingTeam] = useState<string>("Royal Challengers Bengaluru");
  const [bowlingTeam, setBowlingTeam] = useState<string>("Kolkata Knight Riders");
  const [venue, setVenue] = useState<string>(DEFAULT_VENUES[1]);
  const [target, setTarget] = useState(185);
  const [currentScore, setCurrentScore] = useState(112);
  const [overs, setOvers] = useState(12.4);
  const [wicketsLost, setWicketsLost] = useState(3);
  const [runs12, setRuns12] = useState(18);
  const [runs30, setRuns30] = useState(45);
  const [wkts30, setWkts30] = useState(1);

  const mutation = useMutation({
    mutationFn: () =>
      apiClient.predictLive({
        batting_team: battingTeam,
        bowling_team: bowlingTeam,
        venue,
        target,
        current_score: currentScore,
        overs,
        wickets_lost: wicketsLost,
        runs_last_12_balls: runs12,
        runs_last_30_balls: runs30,
        wickets_last_30_balls: wkts30,
        is_impact_player_era: true,
      }),
  });

  const loadScenario = (idx: number) => {
    const s = DEMO_SCENARIOS[idx];
    setSimulationMode(true);
    setBattingTeam(s.batting_team);
    setBowlingTeam(s.bowling_team);
    setVenue(s.venue);
    setTarget(s.target);
    setCurrentScore(s.current_score);
    setOvers(s.overs);
    setWicketsLost(s.wickets_lost);
    setRuns12(s.runs_last_12_balls);
    setRuns30(s.runs_last_30_balls);
    setWkts30(s.wickets_last_30_balls);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Live Second-Innings Chase</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Manual match-state input. Live external feed adapter is disabled unless configured.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {DEMO_SCENARIOS.map((s, i) => (
            <button
              key={s.label}
              type="button"
              onClick={() => loadScenario(i)}
              className="rounded-lg border border-amber-400/60 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-900 hover:bg-amber-100 dark:bg-amber-950/40 dark:text-amber-200"
            >
              Load Demo: {s.label}
            </button>
          ))}
        </div>
      </div>

      {simulationMode && <SimulationBanner label="SIMULATION MODE · DEMO DATA INPUTS" />}

      <LiveScoreboard
        battingTeam={battingTeam}
        bowlingTeam={bowlingTeam}
        target={target}
        score={currentScore}
        overs={overs}
        wickets={wicketsLost}
        computedState={mutation.data?.computed_state}
      />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate();
        }}
        className="grid gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-3 dark:border-slate-800 dark:bg-slate-900"
      >
        <label className="space-y-1 text-sm">
          <span className="font-medium">Batting (Chasing) Team</span>
          <select
            value={battingTeam}
            onChange={(e) => {
              setSimulationMode(false);
              setBattingTeam(e.target.value);
            }}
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
          <span className="font-medium">Bowling (Defending) Team</span>
          <select
            value={bowlingTeam}
            onChange={(e) => {
              setSimulationMode(false);
              setBowlingTeam(e.target.value);
            }}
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
          <span className="font-medium">Venue</span>
          <select
            value={venue}
            onChange={(e) => setVenue(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          >
            {DEFAULT_VENUES.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium">Target</span>
          <input
            type="number"
            min={2}
            max={400}
            value={target}
            onChange={(e) => setTarget(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
          />
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium">Current Score</span>
          <input
            type="number"
            min={0}
            max={399}
            value={currentScore}
            onChange={(e) => setCurrentScore(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
          />
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium">Overs (e.g. 12.4)</span>
          <input
            type="number"
            step="0.1"
            min={0}
            max={20}
            value={overs}
            onChange={(e) => setOvers(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
          />
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium">Wickets Lost (0–10)</span>
          <input
            type="number"
            min={0}
            max={10}
            value={wicketsLost}
            onChange={(e) => setWicketsLost(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
          />
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium">Runs Last 12 Balls</span>
          <input
            type="number"
            min={0}
            max={72}
            value={runs12}
            onChange={(e) => setRuns12(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
          />
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium">Runs / Wkts Last 30 Balls</span>
          <div className="flex gap-2">
            <input
              type="number"
              min={0}
              max={180}
              value={runs30}
              onChange={(e) => setRuns30(Number(e.target.value))}
              aria-label="Runs last 30 balls"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
            />
            <input
              type="number"
              min={0}
              max={10}
              value={wkts30}
              onChange={(e) => setWkts30(Number(e.target.value))}
              aria-label="Wickets last 30 balls"
              className="w-20 rounded-lg border border-slate-300 bg-white px-3 py-2 tabular-nums dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
        </label>

        <div className="sm:col-span-3">
          <button
            type="submit"
            disabled={mutation.isPending}
            className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {mutation.isPending ? "Calculating..." : "Predict Live Win Probability"}
          </button>
        </div>
      </form>

      {mutation.isPending && <LoadingSkeleton rows={2} />}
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
