import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { apiClient } from "../api/client";
import { ExplainabilityPanel } from "../components/ExplainabilityPanel";
import { ProbabilityBar } from "../components/ProbabilityBar";
import { ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";
import { CANONICAL_TEAMS, DEFAULT_VENUES } from "../theme/teams";

export function PreMatchPage() {
  const [team1, setTeam1] = useState<string>("Mumbai Indians");
  const [team2, setTeam2] = useState<string>("Chennai Super Kings");
  const [venue, setVenue] = useState<string>(DEFAULT_VENUES[0]);
  const [isImpactEra, setIsImpactEra] = useState(true);
  const [includeToss, setIncludeToss] = useState(false);
  const [tossWinner, setTossWinner] = useState<string>("Mumbai Indians");
  const [tossDecision, setTossDecision] = useState<"bat" | "field">("field");

  const { data: venuesData } = useQuery({
    queryKey: ["venues"],
    queryFn: apiClient.getVenues,
  });

  const venueOptions =
    venuesData?.venues && venuesData.venues.length > 0
      ? venuesData.venues.map((v) => v.venue)
      : DEFAULT_VENUES;

  const mutation = useMutation({
    mutationFn: () => {
      if (includeToss) {
        const validTossWinner = tossWinner === team1 || tossWinner === team2 ? tossWinner : team1;
        return apiClient.predictPostToss({
          team1,
          team2,
          venue,
          is_impact_player_era: isImpactEra,
          toss_winner: validTossWinner,
          toss_decision: tossDecision,
        });
      }
      return apiClient.predictPreMatch({
        team1,
        team2,
        venue,
        is_impact_player_era: isImpactEra,
      });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    mutation.mutate();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Pre-Match & Post-Toss Prediction</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Uses point-in-time Elo, rolling form, head-to-head, and venue history.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="grid gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-2 dark:border-slate-800 dark:bg-slate-900"
      >
        <label className="space-y-1.5 text-sm">
          <span className="font-medium">Team 1</span>
          <select
            value={team1}
            onChange={(e) => setTeam1(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          >
            {CANONICAL_TEAMS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1.5 text-sm">
          <span className="font-medium">Team 2</span>
          <select
            value={team2}
            onChange={(e) => setTeam2(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          >
            {CANONICAL_TEAMS.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1.5 text-sm sm:col-span-2">
          <span className="font-medium">Venue</span>
          <select
            value={venue}
            onChange={(e) => setVenue(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          >
            {venueOptions.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </label>

        <div className="flex flex-wrap items-center gap-6 sm:col-span-2">
          <label className="inline-flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={includeToss}
              onChange={(e) => setIncludeToss(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300"
            />
            <span>Include Toss Result (Post-Toss Model)</span>
          </label>
          <label className="inline-flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={isImpactEra}
              onChange={(e) => setIsImpactEra(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300"
            />
            <span>Impact Player Era (2023+)</span>
          </label>
        </div>

        {includeToss && (
          <>
            <label className="space-y-1.5 text-sm">
              <span className="font-medium">Toss Winner</span>
              <select
                value={tossWinner === team1 || tossWinner === team2 ? tossWinner : team1}
                onChange={(e) => setTossWinner(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              >
                <option value={team1}>{team1}</option>
                <option value={team2}>{team2}</option>
              </select>
            </label>
            <label className="space-y-1.5 text-sm">
              <span className="font-medium">Toss Decision</span>
              <select
                value={tossDecision}
                onChange={(e) => setTossDecision(e.target.value as "bat" | "field")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              >
                <option value="field">Field first</option>
                <option value="bat">Bat first</option>
              </select>
            </label>
          </>
        )}

        <div className="sm:col-span-2">
          <button
            type="submit"
            disabled={mutation.isPending}
            className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {mutation.isPending ? "Predicting..." : "Predict Win Probability"}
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
