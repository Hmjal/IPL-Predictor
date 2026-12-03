import type {
  ApiErrorPayload,
  HeadToHeadRecord,
  HealthResponse,
  HistoricalMatch,
  LiveChasePayload,
  ModelPerformanceBundle,
  PlayerStat,
  PostTossPayload,
  PredictionResponse,
  PreMatchPayload,
  TeamStat,
  VenueStat,
} from "../types/api";

export class ApiClientError extends Error {
  code: string;
  status: number;
  details?: unknown;

  constructor(code: string, message: string, status: number, details?: unknown) {
    super(message);
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const errPayload = data as ApiErrorPayload | null;
    const code = errPayload?.error?.code ?? `HTTP_${res.status}`;
    const message = errPayload?.error?.message ?? `Request failed with status ${res.status}`;
    throw new ApiClientError(code, message, res.status, errPayload?.error?.details);
  }
  return data as T;
}

export const apiClient = {
  getHealth: () => requestJson<HealthResponse>("/api/v1/health"),
  predictPreMatch: (payload: PreMatchPayload) =>
    requestJson<PredictionResponse>("/api/v1/predict/pre-match", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  predictPostToss: (payload: PostTossPayload) =>
    requestJson<PredictionResponse>("/api/v1/predict/post-toss", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  predictLive: (payload: LiveChasePayload) =>
    requestJson<PredictionResponse>("/api/v1/predict/live", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getTeams: () => requestJson<{ teams: TeamStat[] }>("/api/v1/teams"),
  getHeadToHead: (teamA: string, teamB: string) =>
    requestJson<HeadToHeadRecord>(
      `/api/v1/teams/head-to-head?team_a=${encodeURIComponent(teamA)}&team_b=${encodeURIComponent(teamB)}`,
    ),
  getVenues: () => requestJson<{ venues: VenueStat[] }>("/api/v1/venues"),
  getPlayers: (search?: string, limit = 50) => {
    const params = new URLSearchParams({ limit: String(limit) });
    if (search) params.set("search", search);
    return requestJson<{ players: PlayerStat[] }>(`/api/v1/players?${params.toString()}`);
  },
  getMatches: (paramsObj: { season?: number; team?: string; limit?: number; offset?: number }) => {
    const params = new URLSearchParams();
    if (paramsObj.season) params.set("season", String(paramsObj.season));
    if (paramsObj.team) params.set("team", paramsObj.team);
    params.set("limit", String(paramsObj.limit ?? 30));
    params.set("offset", String(paramsObj.offset ?? 0));
    return requestJson<{ total: number; items: HistoricalMatch[] }>(
      `/api/v1/matches?${params.toString()}`,
    );
  },
  getModels: () =>
    requestJson<{
      schema_version: string | null;
      checksum_verified: boolean;
      loaded_models: Record<string, Record<string, unknown>>;
      unavailable_models: Record<string, string>;
    }>("/api/v1/models"),
  getModelsPerformance: () =>
    requestJson<{
      models: Record<string, ModelPerformanceBundle>;
      unavailable_models: Record<string, string>;
    }>("/api/v1/models/performance"),
  getHistory: (paramsObj?: { model_name?: string; team?: string; limit?: number }) => {
    const params = new URLSearchParams();
    if (paramsObj?.model_name) params.set("model_name", paramsObj.model_name);
    if (paramsObj?.team) params.set("team", paramsObj.team);
    params.set("limit", String(paramsObj?.limit ?? 50));
    return requestJson<{
      available: boolean;
      message: string;
      items: Array<{
        prediction_id: string;
        model_name: string;
        model_version: string;
        team_a: string;
        team_b: string;
        team_a_win_probability: number;
        team_b_win_probability: number;
        confidence_label: string;
        explanation_summary: string;
        created_at: string;
        actual_winner: string | null;
        is_correct: boolean | null;
      }>;
      recorded_summary?: {
        total_recorded: number;
        correct: number;
        accuracy: number | null;
      } | null;
    }>(`/api/v1/history?${params.toString()}`);
  },
  recordHistoryResult: (predictionId: string, actualWinner: string) =>
    requestJson<{ prediction_id: string; actual_winner: string; is_correct: boolean }>(
      `/api/v1/history/${encodeURIComponent(predictionId)}/result`,
      {
        method: "PATCH",
        body: JSON.stringify({ actual_winner: actualWinner }),
      },
    ),
};
