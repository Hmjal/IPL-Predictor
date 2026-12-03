import { AlertTriangle, FlaskConical, Inbox } from "lucide-react";
import { ApiClientError } from "../api/client";

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-16 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
      ))}
    </div>
  );
}

export function ErrorBanner({ error }: { error: unknown }) {
  const isApiErr = error instanceof ApiClientError;
  const code = isApiErr ? error.code : "ERROR";
  const message = error instanceof Error ? error.message : "An unexpected error occurred.";

  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900 dark:border-red-900/60 dark:bg-red-950/60 dark:text-red-200"
    >
      <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-600 dark:text-red-400" />
      <div>
        <p className="font-semibold">
          {code === "MODEL_UNAVAILABLE"
            ? "Model Artifacts Not Loaded (503 MODEL_UNAVAILABLE)"
            : code}
        </p>
        <p className="mt-0.5 opacity-90">{message}</p>
        {code === "MODEL_UNAVAILABLE" && (
          <p className="mt-1.5 text-xs opacity-80">
            Train models in Google Colab and extract <code>ipl_artifacts.zip</code> into{" "}
            <code>ml/artifacts/</code>, then restart the backend. No placeholder predictions are
            generated.
          </p>
        )}
      </div>
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 p-8 text-center dark:border-slate-700">
      <Inbox className="h-8 w-8 text-slate-400" />
      <h3 className="mt-2 text-sm font-semibold">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-slate-500 dark:text-slate-400">{description}</p>
    </div>
  );
}

export function SimulationBanner({ label = "SIMULATION MODE" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
      <FlaskConical className="h-4 w-4 shrink-0" />
      <span>
        <strong>{label}:</strong> Replaying scenario inputs through the real backend API.
      </span>
    </div>
  );
}
