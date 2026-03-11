import "leaflet/dist/leaflet.css";
import "./App.css";
import { DatabaseZap, MapPinned } from "lucide-react";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";

import { Toaster } from "./components/ui/sonner";
import DashboardPage from "./pages/DashboardPage";
import DatasetsPage from "./pages/DatasetsPage";
import SetupCheckPage from "./pages/SetupCheckPage";

const navLinkClass = ({ isActive }) =>
  `nav-pill ${isActive ? "nav-pill-active" : "nav-pill-idle"}`;

function App() {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <div className="app-noise" aria-hidden="true" />
        <header className="sticky top-0 z-40 border-b border-black/10 bg-white/75 backdrop-blur-xl">
          <div className="mx-auto flex max-w-[1600px] flex-col gap-4 px-4 py-4 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
            <div className="flex items-center gap-4">
              <div
                className="flex h-12 w-12 items-center justify-center rounded-2xl bg-neutral-950 text-white shadow-[0_16px_40px_rgba(17,24,39,0.18)]"
                data-testid="app-brand-mark"
              >
                <MapPinned className="h-6 w-6" />
              </div>
              <div className="min-w-0" data-testid="app-brand-copy">
                <p className="text-xs font-semibold uppercase tracking-[0.3em] text-amber-600">
                  Iowa Opportunity Atlas
                </p>
                <h1 className="font-display text-xl uppercase tracking-tight text-neutral-950 sm:text-2xl">
                  Iowa Heatmap Explorer
                </h1>
              </div>
            </div>

            <nav className="flex flex-wrap items-center gap-3" data-testid="app-main-navigation">
              <NavLink to="/" className={navLinkClass} data-testid="nav-link-dashboard">
                <MapPinned className="h-4 w-4" />
                <span>Map Explorer</span>
              </NavLink>
              <NavLink to="/datasets" className={navLinkClass} data-testid="nav-link-datasets">
                <DatabaseZap className="h-4 w-4" />
                <span>Dataset Studio</span>
              </NavLink>
            </nav>
          </div>
        </header>

        <main className="mx-auto max-w-[1600px] px-4 pb-10 pt-6 sm:px-6 lg:px-8" data-testid="app-main-content">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/datasets" element={<DatasetsPage />} />
            <Route path="/setup-check" element={<SetupCheckPage />} />
          </Routes>
        </main>

        <Toaster richColors position="top-right" />
      </div>
    </BrowserRouter>
  );
}

export default App;
