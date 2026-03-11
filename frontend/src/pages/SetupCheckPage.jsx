import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { apiBaseUrl, apiClient } from "../lib/api";
import { toast } from "sonner";
import { CheckCircle2, Download, ExternalLink, ServerCog, ShieldCheck, TriangleAlert } from "lucide-react";

const statusStyles = {
  pass: "bg-emerald-100 text-emerald-900",
  warn: "bg-amber-100 text-amber-900",
  fail: "bg-red-100 text-red-900",
};

const labelize = (value) => value.replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());

export default function SetupCheckPage() {
  const [setupState, setSetupState] = useState({
    overall_status: "warn",
    checks: [],
    api_base_hint: "",
    recommended_architecture: "",
    export_package_path: "/api/setup/export-package",
  });
  const [isLoading, setIsLoading] = useState(true);
  const [isExporting, setIsExporting] = useState(false);

  useEffect(() => {
    const loadSetupCheck = async () => {
      setIsLoading(true);
      try {
        const { data } = await apiClient.get("/setup/check");
        setSetupState(data);
      } catch (error) {
        toast.error(error.response?.data?.detail || "Could not load the setup check right now.");
      } finally {
        setIsLoading(false);
      }
    };

    loadSetupCheck();
  }, []);

  const frontendChecks = useMemo(
    () => [
      {
        key: "frontend-api-env",
        label: "Frontend API environment",
        status: process.env.REACT_APP_API_BASE_URL || process.env.REACT_APP_BACKEND_URL ? "pass" : "fail",
        detail: process.env.REACT_APP_API_BASE_URL
          ? "REACT_APP_API_BASE_URL is present."
          : process.env.REACT_APP_BACKEND_URL
            ? "Using backward-compatible REACT_APP_BACKEND_URL."
            : "No frontend API environment variable was found.",
      },
      {
        key: "frontend-api-base",
        label: "Resolved API base",
        status: "pass",
        detail: apiBaseUrl,
      },
      {
        key: "frontend-hidden-route",
        label: "Setup page access",
        status: "pass",
        detail: "This page lives at /setup-check so it stays out of the main navigation.",
      },
    ],
    [],
  );

  const handleExport = async () => {
    setIsExporting(true);
    try {
      const { data } = await apiClient.get("/setup/export-package");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const downloadUrl = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = downloadUrl;
      anchor.download = `${data.package_name}.json`;
      anchor.click();
      window.URL.revokeObjectURL(downloadUrl);
      toast.success("Export package downloaded.");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Could not export the handoff package.");
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="space-y-8" data-testid="setup-check-page">
      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }} className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_380px]">
        <Card className="glass-panel rounded-[32px] border-0" data-testid="setup-check-hero-card">
          <CardHeader className="space-y-4 pb-4">
            <div className="inline-flex w-fit items-center gap-2 rounded-full bg-emerald-100 px-4 py-2 text-xs font-semibold uppercase tracking-[0.3em] text-emerald-800" data-testid="setup-check-hero-badge">
              <ShieldCheck className="h-3.5 w-3.5" />
              Deployment setup check
            </div>
            <CardTitle className="font-display text-4xl uppercase tracking-tight text-neutral-950" data-testid="setup-check-hero-title">
              Portable handoff review for this Iowa heatmap app
            </CardTitle>
            <CardDescription className="max-w-3xl text-base leading-8 text-neutral-600" data-testid="setup-check-hero-description">
              This hidden page gives both simple pass/fail guidance and technical details so you can move the app off Emergent with less guesswork.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-6">
            <div className="grid gap-4 md:grid-cols-3" data-testid="setup-check-summary-grid">
              <div className="rounded-[28px] bg-neutral-950 p-5 text-white" data-testid="setup-check-overall-status-card">
                <p className="text-xs uppercase tracking-[0.28em] text-white/70">Overall status</p>
                <p className="mt-3 text-3xl font-semibold" data-testid="setup-check-overall-status-value">{labelize(setupState.overall_status)}</p>
              </div>
              <div className="rounded-[28px] bg-white p-5 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="setup-check-api-base-card">
                <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Resolved API base</p>
                <p className="mt-3 text-sm font-semibold text-neutral-950 break-all" data-testid="setup-check-api-base-value">{apiBaseUrl}</p>
              </div>
              <div className="rounded-[28px] bg-white p-5 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="setup-check-export-card">
                <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Export package</p>
                <Button type="button" className="mt-3 rounded-full" onClick={handleExport} disabled={isExporting} data-testid="setup-check-export-button">
                  <Download className="mr-2 h-4 w-4" />
                  {isExporting ? "Preparing…" : "Download handoff package"}
                </Button>
              </div>
            </div>

            <div className="rounded-[28px] border border-black/5 bg-white/80 p-5" data-testid="setup-check-architecture-card">
              <div className="flex items-start gap-3">
                <div className="rounded-full bg-amber-100 p-2 text-amber-700">
                  <ServerCog className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Recommended architecture</p>
                  <p className="mt-2 text-sm leading-7 text-neutral-700" data-testid="setup-check-architecture-value">{setupState.recommended_architecture}</p>
                  <p className="mt-2 text-sm leading-7 text-neutral-600" data-testid="setup-check-api-hint">{setupState.api_base_hint}</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="glass-panel rounded-[32px] border-0" data-testid="setup-check-side-panel">
          <CardHeader className="pb-4">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="setup-check-side-title">
              Quick handoff notes
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-[24px] bg-emerald-50 p-4" data-testid="setup-check-side-note-env">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-emerald-700">Frontend env</p>
              <p className="mt-2 text-sm leading-7 text-neutral-700">Set <strong>REACT_APP_API_BASE_URL</strong> on the frontend host before building.</p>
            </div>
            <div className="rounded-[24px] bg-amber-50 p-4" data-testid="setup-check-side-note-backend">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-amber-700">Backend env</p>
              <p className="mt-2 text-sm leading-7 text-neutral-700">Set <strong>MONGO_URL</strong>, <strong>DB_NAME</strong>, and <strong>CORS_ORIGINS</strong> on the backend host.</p>
            </div>
            <div className="inline-flex items-start gap-2 text-sm font-semibold text-neutral-950" data-testid="setup-check-portability-note">
              <ExternalLink className="mt-0.5 h-4 w-4" />
              <span>See <strong>README.md</strong>, <strong>PORTABILITY.md</strong>, and <strong>handoff/export-package.json</strong> in the repo for handoff files.</span>
            </div>
          </CardContent>
        </Card>
      </motion.section>

      <section className="grid gap-6 xl:grid-cols-2" data-testid="setup-check-details-grid">
        <Card className="glass-panel rounded-[32px] border-0" data-testid="setup-check-backend-card">
          <CardHeader className="pb-4">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="setup-check-backend-title">
              Backend checks
            </CardTitle>
            <CardDescription data-testid="setup-check-backend-description">
              Simple deployment signals with technical detail included.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4" data-testid="setup-check-backend-list">
            {setupState.checks.map((check) => (
              <div key={check.key} className="rounded-[24px] border border-black/5 bg-white/85 p-4" data-testid={`setup-check-backend-item-${check.key}`}>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-semibold text-neutral-950" data-testid={`setup-check-backend-item-label-${check.key}`}>{check.label}</p>
                    <p className="mt-2 text-sm leading-7 text-neutral-600" data-testid={`setup-check-backend-item-detail-${check.key}`}>{check.detail}</p>
                  </div>
                  <Badge className={`rounded-full ${statusStyles[check.status] || statusStyles.warn}`} data-testid={`setup-check-backend-item-status-${check.key}`}>
                    {check.status === "pass" ? <CheckCircle2 className="mr-1 h-3.5 w-3.5" /> : <TriangleAlert className="mr-1 h-3.5 w-3.5" />}
                    {labelize(check.status)}
                  </Badge>
                </div>
              </div>
            ))}

            {isLoading && <div className="text-sm text-neutral-600" data-testid="setup-check-backend-loading">Loading backend checks…</div>}
          </CardContent>
        </Card>

        <Card className="glass-panel rounded-[32px] border-0" data-testid="setup-check-frontend-card">
          <CardHeader className="pb-4">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="setup-check-frontend-title">
              Frontend checks
            </CardTitle>
            <CardDescription data-testid="setup-check-frontend-description">
              Build-time configuration details for handoff and deployment.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4" data-testid="setup-check-frontend-list">
            {frontendChecks.map((check) => (
              <div key={check.key} className="rounded-[24px] border border-black/5 bg-white/85 p-4" data-testid={`setup-check-frontend-item-${check.key}`}>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-semibold text-neutral-950" data-testid={`setup-check-frontend-item-label-${check.key}`}>{check.label}</p>
                    <p className="mt-2 text-sm leading-7 text-neutral-600 break-all" data-testid={`setup-check-frontend-item-detail-${check.key}`}>{check.detail}</p>
                  </div>
                  <Badge className={`rounded-full ${statusStyles[check.status] || statusStyles.warn}`} data-testid={`setup-check-frontend-item-status-${check.key}`}>
                    {check.status === "pass" ? <CheckCircle2 className="mr-1 h-3.5 w-3.5" /> : <TriangleAlert className="mr-1 h-3.5 w-3.5" />}
                    {labelize(check.status)}
                  </Badge>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}