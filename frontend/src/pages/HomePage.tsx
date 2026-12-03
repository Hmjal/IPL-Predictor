import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowRight, BarChart3, ShieldCheck, Sliders } from "lucide-react";
import { apiClient } from "../api/client";
import { ErrorBanner, LoadingSkeleton } from "../components/StateFeedback";

export function HomePage() {
  const {
    data: health,
    isLoading,
    isError,
    error,
  } = useQuery({
    queryKey: ["health"],
    queryFn: apiClient.getHealth,
  });

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8 dark:border-slate-800 dark:bg-slate-900">
        <div className="max-w-3xl space-y-3">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700 dark:bg-blue-950/70 dark:text-blue-300">
            <ShieldCheck className="h-3.5 w-3.5" /> Point-in-Time ML · Zero Data Leakage
          </span>
          <h1 className="text-2xl font-bold tracking-tight sm:text-4xl">IPL AI Win Predictor</h1>
          <p className="text-sm text-slate-600 sm:text-base dark:text-slate-300">
            Calibrated pre-match, post-toss, and ball-by-ball second-innings win probabilities
            trained on Cricsheet IPL history (2008–2026), paired with SHAP feature-family
            explanations and honest baseline benchmarks.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              to="/pre-match"
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
            >
              Pre-Match Predictor <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/live"
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Live Chase Predictor
            </Link>
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        <Link
          to="/live"
          className="rounded-xl border border-slate-200 bg-white p-5 transition-colors hover:border-blue-500 dark:border-slate-800 dark:bg-slate-900"
        >
          <Activity className="h-5 w-5 text-blue-600" />
          <h2 className="mt-3 font-semibold">Live Chase & Simulation</h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Ball-by-ball second-innings win probability using run rate pressure and wicket
            resources.
          </p>
        </Link>
        <Link
          to="/simulator"
          className="rounded-xl border border-slate-200 bg-white p-5 transition-colors hover:border-blue-500 dark:border-slate-800 dark:bg-slate-900"
        >
          <Sliders className="h-5 w-5 text-emerald-600" />
          <h2 className="mt-3 font-semibold">What-If Simulator</h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Adjust target, overs, wickets, and recent momentum to see real-time API probability
            shifts.
          </p>
        </Link>
        <Link
          to="/performance"
          className="rounded-xl border border-slate-200 bg-white p-5 transition-colors hover:border-blue-500 dark:border-slate-800 dark:bg-slate-900"
        >
          <BarChart3 className="h-5 w-5 text-violet-600" />
          <h2 className="mt-3 font-semibold">Model Performance</h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Inspect ROC-AUC, Brier score, calibration curves, and comparisons against Elo & score
            baselines.
          </p>
        </Link>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h2 className="mb-3 text-base font-semibold">System & Artifact Status</h2>
        {isLoading && <LoadingSkeleton rows={1} />}
        {isError && <ErrorBanner error={error} />}
        {health && (
          <div className="grid gap-3 text-sm sm:grid-cols-3">
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <p className="text-xs text-slate-500 dark:text-slate-400">API Status</p>
              <p className="mt-0.5 font-semibold text-emerald-600 dark:text-emerald-400">
                {health.status.toUpperCase()} (v{health.version})
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <p className="text-xs text-slate-500 dark:text-slate-400">Loaded Models</p>
              <p className="mt-0.5 font-semibold">
                {health.models_loaded.length > 0 ? health.models_loaded.join(", ") : "None"}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <p className="text-xs text-slate-500 dark:text-slate-400">Missing Artifacts</p>
              <p className="mt-0.5 font-semibold text-amber-600 dark:text-amber-400">
                {health.models_missing.length > 0 ? health.models_missing.join(", ") : "None"}
              </p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
