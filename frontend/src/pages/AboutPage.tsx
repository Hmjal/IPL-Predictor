export function AboutPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">About IPL AI Win Predictor</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Architecture, data integrity rules, and honest model limitations.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <h2 className="font-semibold">Data Sources & Franchise Rules</h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-4 text-sm text-slate-600 dark:text-slate-300">
            <li>
              Primary source: Cricsheet IPL ball-by-ball JSON (2008–2026, 1,234 clean matches).
            </li>
            <li>No-result/abandoned matches are excluded from training.</li>
            <li>
              DLS matches are excluded from live chase training (targets are revised mid-match).
            </li>
            <li>
              Super Over ties are labelled by the final winner, with Super Over deliveries excluded
              from live chase features.
            </li>
            <li>
              Franchise continuity: Delhi Daredevils → Delhi Capitals, Kings XI Punjab → Punjab
              Kings, Royal Challengers Bangalore → Royal Challengers Bengaluru.{" "}
              <strong>Deccan Chargers is kept separate from Sunrisers Hyderabad.</strong>
            </li>
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <h2 className="font-semibold">Honest Limitations</h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-4 text-sm text-slate-600 dark:text-slate-300">
            <li>
              <strong>Pre-match cricket is noisy:</strong> With ~1,200 matches total, pre-match
              models typically achieve only modest gains over simple Elo/home baselines.
            </li>
            <li>
              <strong>Impact Player rule (2023+):</strong> Altered scoring rates and squad depth;
              modelled via an explicit era flag.
            </li>
            <li>
              <strong>Attribution ≠ causation:</strong> SHAP values explain how inputs moved the
              model&apos;s prediction, not real-world causal effects.
            </li>
            <li>
              <strong>No live scraping:</strong> Live chase uses manual input or clearly labelled
              simulation mode unless an official API key is configured.
            </li>
          </ul>
        </section>
      </div>
    </div>
  );
}
