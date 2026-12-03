import { useEffect, useState } from "react";
import { fetchHealth, type HealthStatus } from "./api/health";

export function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to reach API");
      });
  }, []);

  return (
    <main
      style={{
        fontFamily: "system-ui, sans-serif",
        maxWidth: 680,
        margin: "3rem auto",
        padding: "0 1rem",
      }}
    >
      <h1>IPL AI Win Predictor</h1>
      <p>Phase 2 Initialisation — Backend Connectivity Check</p>
      {error && (
        <div
          role="alert"
          style={{ padding: "1rem", background: "#fee2e2", color: "#991b1b", borderRadius: 8 }}
        >
          <strong>API Offline:</strong> {error}
        </div>
      )}
      {!error && !health && <p>Checking backend health...</p>}
      {health && (
        <section
          style={{ padding: "1rem", background: "#ecfdf5", color: "#065f46", borderRadius: 8 }}
        >
          <p>
            <strong>Status:</strong> {health.status}
          </p>
          <p>
            <strong>Service:</strong> {health.service} (v{health.version})
          </p>
          <p>
            <strong>Environment:</strong> {health.environment}
          </p>
          <p>
            <strong>Timestamp:</strong> {health.timestamp}
          </p>
        </section>
      )}
    </main>
  );
}

export default App;
