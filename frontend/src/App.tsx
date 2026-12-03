import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { AboutPage } from "./pages/AboutPage";
import { HeadToHeadPage } from "./pages/HeadToHeadPage";
import { HistoricalMatchesPage } from "./pages/HistoricalMatchesPage";
import { HomePage } from "./pages/HomePage";
import { LiveMatchPage } from "./pages/LiveMatchPage";
import { ModelPerformancePage } from "./pages/ModelPerformancePage";
import { PlayerAnalyticsPage } from "./pages/PlayerAnalyticsPage";
import { PredictionHistoryPage } from "./pages/PredictionHistoryPage";
import { PreMatchPage } from "./pages/PreMatchPage";
import { SimulatorPage } from "./pages/SimulatorPage";
import { TeamAnalyticsPage } from "./pages/TeamAnalyticsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
          <Navbar />
          <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 sm:py-8">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/pre-match" element={<PreMatchPage />} />
              <Route path="/live" element={<LiveMatchPage />} />
              <Route path="/simulator" element={<SimulatorPage />} />
              <Route path="/performance" element={<ModelPerformancePage />} />
              <Route path="/teams" element={<TeamAnalyticsPage />} />
              <Route path="/head-to-head" element={<HeadToHeadPage />} />
              <Route path="/matches" element={<HistoricalMatchesPage />} />
              <Route path="/players" element={<PlayerAnalyticsPage />} />
              <Route path="/history" element={<PredictionHistoryPage />} />
              <Route path="/about" element={<AboutPage />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
