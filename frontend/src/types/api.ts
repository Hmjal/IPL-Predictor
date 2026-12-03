export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  models_loaded: string[];
  models_missing: string[];
  timestamp: string;
}

export interface FeatureFamilyAttribution {
  family: string;
  impact: number;
  direction: "positive" | "negative" | "neutral";
}

export interface ExplainabilitySummary {
  method: string;
  disclaimer: string;
  plain_language_summary: string;
  family_attributions: FeatureFamilyAttribution[];
}

export interface PredictionResponse {
  prediction_id: string | null;
  model_name: string;
  model_version: string;
  team_a: string;
  team_b: string;
  team_a_win_probability: number;
  team_b_win_probability: number;
  confidence_label: "Low" | "Moderate" | "High";
  computed_state: Record<string, string | number>;
  explainability: ExplainabilitySummary;
  history_saved: boolean;
}

export interface PreMatchPayload {
  team1: string;
  team2: string;
  venue: string;
  is_impact_player_era: boolean;
}

export interface PostTossPayload extends PreMatchPayload {
  toss_winner: string;
  toss_decision: "bat" | "field";
}

export interface LiveChasePayload {
  batting_team: string;
  bowling_team: string;
  venue: string;
  target: number;
  current_score: number;
  overs: number;
  wickets_lost: number;
  runs_last_12_balls: number;
  runs_last_30_balls: number;
  wickets_last_30_balls: number;
  is_impact_player_era: boolean;
}

export interface TeamStat {
  team: string;
  matches: number;
  wins: number;
  losses: number;
  win_rate: number;
  latest_elo?: number;
  by_season?: Array<{
    season: number;
    matches: number;
    wins: number;
    win_rate: number;
  }>;
}

export interface VenueStat {
  venue: string;
  matches: number;
  chased_wins?: number;
  defended_wins?: number;
  chase_win_rate: number;
}

export interface PlayerStat {
  player: string;
  matches: number;
  runs: number;
  balls_faced: number;
  batting_average: number;
  strike_rate: number;
  fours: number;
  sixes: number;
  wickets: number;
  overs_bowled: number;
  economy: number;
}

export interface HistoricalMatch {
  match_id: string;
  season: number;
  match_date: string;
  team1: string;
  team2: string;
  venue: string;
  city: string | null;
  toss_winner: string;
  toss_decision: string;
  winner: string;
  result: string;
  is_dls: boolean;
  is_super_over_match: boolean;
  win_by_runs: number | null;
  win_by_wickets: number | null;
}

export interface HeadToHeadRecord {
  team_a: string;
  team_b: string;
  matches: number;
  team_a_wins: number;
  team_b_wins: number;
}

export interface ModelMetricsDetail {
  n_samples?: number;
  accuracy?: number;
  precision?: number;
  recall?: number;
  f1?: number;
  roc_auc?: number;
  log_loss?: number;
  brier_score?: number;
  confusion_matrix?: number[][];
  calibration_curve?: {
    mean_predicted_prob: number[];
    fraction_of_positives: number[];
  };
}

export interface ModelPerformanceBundle {
  best_model: string;
  test_metrics: ModelMetricsDetail;
  comparison_table?: Record<string, Record<string, number>>;
  baselines?: Record<string, ModelMetricsDetail>;
  bucketed_metrics?: {
    by_over_bucket?: Array<{ bucket: string } & ModelMetricsDetail>;
    by_wickets_remaining?: Array<{ bucket: string } & ModelMetricsDetail>;
  };
}
