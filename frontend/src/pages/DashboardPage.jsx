import { useCallback, useEffect, useMemo, useState } from "react";
import axios from "axios";
import { motion } from "framer-motion";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CircleMarker, MapContainer, TileLayer, ZoomControl } from "react-leaflet";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from "../components/ui/sheet";
import {
  ArrowUpRight,
  Building2,
  CalendarRange,
  Factory,
  Filter,
  Flame,
  Layers3,
  MapPin,
  Menu,
  RefreshCw,
  ScanSearch,
  Search,
  Sparkles,
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const IOWA_CENTER = [42.05, -93.6];
const EMPTY_FILTERS = {
  sector: "All",
  year: "All",
  search: "",
  minValue: "",
  maxValue: "",
};

const markerColor = (value) => {
  if (value >= 85) return "#ef4444";
  if (value >= 70) return "#10b981";
  return "#3b82f6";
};

const markerRadius = (value) => Math.min(24, Math.max(10, value / 4));

function FiltersPanel({ datasets, activeDatasetId, filters, filterOptions, onDatasetChange, onFilterChange, onReset }) {
  return (
    <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-filter-panel">
      <CardHeader className="space-y-3 pb-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-amber-600" data-testid="dashboard-filter-panel-eyebrow">
              Filter stack
            </p>
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-filter-panel-title">
              Tune the Iowa view
            </CardTitle>
          </div>
          <div className="rounded-full bg-neutral-950 p-3 text-white" data-testid="dashboard-filter-panel-icon">
            <Filter className="h-4 w-4" />
          </div>
        </div>
        <CardDescription className="text-sm text-neutral-600" data-testid="dashboard-filter-panel-description">
          Switch datasets, narrow the visible signals, and surface the hottest locations in a few clicks.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="space-y-2" data-testid="dashboard-filter-dataset-group">
          <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Dataset</label>
          <Select value={activeDatasetId} onValueChange={onDatasetChange}>
            <SelectTrigger data-testid="dashboard-filter-dataset-select">
              <SelectValue placeholder="Choose dataset" />
            </SelectTrigger>
            <SelectContent>
              {datasets.map((dataset) => (
                <SelectItem key={dataset.dataset_id} value={dataset.dataset_id}>
                  {dataset.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2" data-testid="dashboard-filter-search-group">
          <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Search Iowa locations</label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-neutral-400" />
            <Input
              value={filters.search}
              onChange={(event) => onFilterChange("search", event.target.value)}
              className="pl-9"
              placeholder="Des Moines, logistics, Polk..."
              data-testid="dashboard-filter-search-input"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2" data-testid="dashboard-filter-sector-group">
            <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Sector</label>
            <Select value={filters.sector} onValueChange={(value) => onFilterChange("sector", value)}>
              <SelectTrigger data-testid="dashboard-filter-sector-select">
                <SelectValue placeholder="All sectors" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="All">All sectors</SelectItem>
                {filterOptions.sectors.map((sector) => (
                  <SelectItem key={sector} value={sector}>
                    {sector}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2" data-testid="dashboard-filter-year-group">
            <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Year</label>
            <Select value={filters.year} onValueChange={(value) => onFilterChange("year", value)}>
              <SelectTrigger data-testid="dashboard-filter-year-select">
                <SelectValue placeholder="All years" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="All">All years</SelectItem>
                {filterOptions.years.map((year) => (
                  <SelectItem key={year} value={String(year)}>
                    {year}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2" data-testid="dashboard-filter-value-range-group">
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Min score</label>
            <Input
              type="number"
              min="0"
              value={filters.minValue}
              onChange={(event) => onFilterChange("minValue", event.target.value)}
              placeholder="0"
              data-testid="dashboard-filter-min-value-input"
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Max score</label>
            <Input
              type="number"
              min="0"
              value={filters.maxValue}
              onChange={(event) => onFilterChange("maxValue", event.target.value)}
              placeholder="100"
              data-testid="dashboard-filter-max-value-input"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-3">
          <Button type="button" onClick={onReset} className="rounded-full" data-testid="dashboard-filter-reset-button">
            <RefreshCw className="mr-2 h-4 w-4" />
            Reset filters
          </Button>
          <Button asChild variant="outline" className="rounded-full bg-white" data-testid="dashboard-filter-upload-link-button">
            <Link to="/datasets">
              <ArrowUpRight className="mr-2 h-4 w-4" />
              Upload fresh data
            </Link>
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

function DetailPanel({ selectedPoint, points, summary, activeDataset, onSelectPoint }) {
  return (
    <div className="space-y-6">
      <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-detail-panel">
        <CardHeader className="space-y-3 pb-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-emerald-600" data-testid="dashboard-detail-eyebrow">
                Selected signal
              </p>
              <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-detail-title">
                {selectedPoint ? selectedPoint.label : "No point selected"}
              </CardTitle>
            </div>
            <div className="rounded-full bg-emerald-500/10 p-3 text-emerald-700" data-testid="dashboard-detail-icon">
              <MapPin className="h-4 w-4" />
            </div>
          </div>
          <CardDescription className="text-sm text-neutral-600" data-testid="dashboard-detail-description">
            {selectedPoint
              ? `${selectedPoint.city}, ${selectedPoint.county} County • ${selectedPoint.year}`
              : "Click a heat spot or choose a highlighted signal to see details."}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          {selectedPoint ? (
            <>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-3xl bg-neutral-950 p-4 text-white" data-testid="dashboard-detail-score-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-white/70">Heat score</p>
                  <p className="mt-2 text-3xl font-semibold" data-testid="dashboard-detail-score-value">{selectedPoint.value}</p>
                </div>
                <div className="rounded-3xl bg-white p-4 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="dashboard-detail-sector-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Sector</p>
                  <p className="mt-2 text-xl font-semibold text-neutral-950" data-testid="dashboard-detail-sector-value">{selectedPoint.sector}</p>
                </div>
              </div>

              <div className="space-y-3" data-testid="dashboard-detail-summary-copy">
                <p className="text-sm leading-7 text-neutral-700" data-testid="dashboard-detail-summary-text">
                  {selectedPoint.description}
                </p>
                <div className="flex flex-wrap gap-2" data-testid="dashboard-detail-tags-list">
                  {selectedPoint.tags.map((tag) => (
                    <Badge key={tag} variant="secondary" className="rounded-full bg-amber-100 text-amber-900">
                      {tag}
                    </Badge>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2" data-testid="dashboard-detail-metadata-grid">
                <div className="rounded-2xl bg-neutral-100 p-4" data-testid="dashboard-detail-location-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Location</p>
                  <p className="mt-2 font-semibold text-neutral-950" data-testid="dashboard-detail-location-value">
                    {selectedPoint.city}, {selectedPoint.county} County
                  </p>
                </div>
                <div className="rounded-2xl bg-neutral-100 p-4" data-testid="dashboard-detail-source-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Source</p>
                  <p className="mt-2 font-semibold text-neutral-950" data-testid="dashboard-detail-source-value">{selectedPoint.source_label}</p>
                </div>
              </div>
            </>
          ) : (
            <div className="rounded-3xl border border-dashed border-neutral-300 bg-neutral-50 p-6 text-sm text-neutral-600" data-testid="dashboard-detail-empty-state">
              Select a visible signal from the map or the list below to inspect the hotspot in more detail.
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-priority-signals-panel">
        <CardHeader className="pb-3">
          <CardTitle className="font-display text-2xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-priority-signals-title">
            Priority signals
          </CardTitle>
          <CardDescription data-testid="dashboard-priority-signals-description">
            Quick-pick the hottest visible opportunities inside {activeDataset?.name || "the current dataset"}.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3" data-testid="dashboard-priority-signals-list">
          {points.slice(0, 5).map((point) => (
            <button
              key={point.id}
              type="button"
              className={`w-full rounded-3xl border p-4 text-left transition-transform duration-200 hover:-translate-y-1 ${
                selectedPoint?.id === point.id ? "border-neutral-950 bg-neutral-950 text-white" : "border-neutral-200 bg-white text-neutral-950"
              }`}
              data-testid={`dashboard-priority-signal-button-${point.id}`}
              onClick={() => onSelectPoint(point)}
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="font-semibold" data-testid={`dashboard-priority-signal-label-${point.id}`}>{point.label}</p>
                  <p className="mt-1 text-sm opacity-80" data-testid={`dashboard-priority-signal-meta-${point.id}`}>
                    {point.city} • {point.sector}
                  </p>
                </div>
                <p className="text-2xl font-semibold" data-testid={`dashboard-priority-signal-score-${point.id}`}>{point.value}</p>
              </div>
            </button>
          ))}

          {points.length === 0 && (
            <div className="rounded-3xl border border-dashed border-neutral-300 p-4 text-sm text-neutral-600" data-testid="dashboard-priority-signals-empty-state">
              No visible points match the current filters.
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-summary-snapshot-panel">
        <CardHeader className="pb-3">
          <CardTitle className="font-display text-2xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-summary-snapshot-title">
            Snapshot
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-2xl bg-amber-50 p-4" data-testid="dashboard-snapshot-top-sector-card">
            <p className="text-xs uppercase tracking-[0.28em] text-amber-700">Top sector</p>
            <p className="mt-2 text-lg font-semibold text-neutral-950" data-testid="dashboard-snapshot-top-sector-value">{summary.top_sector}</p>
          </div>
          <div className="rounded-2xl bg-emerald-50 p-4" data-testid="dashboard-snapshot-hotspot-card">
            <p className="text-xs uppercase tracking-[0.28em] text-emerald-700">Hottest location</p>
            <p className="mt-2 text-lg font-semibold text-neutral-950" data-testid="dashboard-snapshot-hotspot-value">{summary.hottest_location}</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState({
    datasets: [],
    points: [],
    filter_options: { sectors: [], years: [], counties: [] },
    summary: {
      total_points: 0,
      total_value: 0,
      average_value: 0,
      covered_counties: 0,
      top_sector: "No data",
      hottest_location: "No selection",
      peak_value: 0,
    },
    sector_breakdown: [],
    year_breakdown: [],
  });
  const [activeDatasetId, setActiveDatasetId] = useState(() => window.localStorage.getItem("preferredDatasetId") || "demo-iowa-opportunities");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [selectedPoint, setSelectedPoint] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadDashboard = useCallback(async () => {
    setIsLoading(true);
    try {
      const params = { dataset_id: activeDatasetId };
      if (filters.sector !== "All") params.sector = filters.sector;
      if (filters.year !== "All") params.year = Number(filters.year);
      if (filters.search.trim()) params.search = filters.search.trim();
      if (filters.minValue !== "") params.min_value = Number(filters.minValue);
      if (filters.maxValue !== "") params.max_value = Number(filters.maxValue);

      const { data } = await axios.get(`${API}/heatmap/bootstrap`, { params });
      setDashboard(data);
      setActiveDatasetId(data.active_dataset_id);
      window.localStorage.setItem("preferredDatasetId", data.active_dataset_id);
    } catch (error) {
      toast.error(error.response?.data?.detail || "Could not load the Iowa dashboard right now.");
    } finally {
      setIsLoading(false);
    }
  }, [activeDatasetId, filters]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (!dashboard.points.length) {
      setSelectedPoint(null);
      return;
    }
    setSelectedPoint((current) => dashboard.points.find((point) => point.id === current?.id) || dashboard.points[0]);
  }, [dashboard.points]);

  const activeDataset = useMemo(
    () => dashboard.datasets.find((dataset) => dataset.dataset_id === activeDatasetId),
    [dashboard.datasets, activeDatasetId],
  );

  const metricCards = useMemo(
    () => [
      { key: "visible-signals", label: "Visible signals", value: dashboard.summary.total_points, hint: "points after filters", icon: Layers3 },
      { key: "avg-score", label: "Average score", value: dashboard.summary.average_value, hint: "current heat level", icon: Flame },
      { key: "county-coverage", label: "County coverage", value: dashboard.summary.covered_counties, hint: "counties represented", icon: Building2 },
      { key: "peak-score", label: "Peak score", value: dashboard.summary.peak_value, hint: "hottest visible signal", icon: Sparkles },
    ],
    [dashboard.summary],
  );

  const handleFilterChange = (key, value) => {
    setFilters((current) => ({ ...current, [key]: value }));
  };

  const handleDatasetChange = (value) => {
    setFilters(EMPTY_FILTERS);
    setActiveDatasetId(value);
  };

  const handleResetFilters = () => {
    setFilters(EMPTY_FILTERS);
    toast.success("Filters reset to the full Iowa view.");
  };

  return (
    <div className="space-y-8" data-testid="dashboard-page">
      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }} className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_380px]">
        <div className="glass-panel rounded-[32px] p-6 sm:p-8" data-testid="dashboard-hero-panel">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div className="max-w-3xl">
              <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-amber-100 px-4 py-2 text-xs font-semibold uppercase tracking-[0.3em] text-amber-800" data-testid="dashboard-hero-badge">
                <ScanSearch className="h-3.5 w-3.5" />
                Iowa economic development focus
              </div>
              <h2 className="text-balance font-display text-4xl uppercase tracking-tight text-neutral-950 sm:text-5xl lg:text-6xl" data-testid="dashboard-hero-title">
                Explore custom Iowa hotspots with a bold point-based heatmap.
              </h2>
              <p className="mt-4 max-w-2xl text-base leading-8 text-neutral-600" data-testid="dashboard-hero-description">
                View opportunity signals, filter by sector or year, click into specific Iowa locations, and swap between demo data and your own CSV uploads.
              </p>
            </div>

            <div className="rounded-[28px] bg-neutral-950 p-6 text-white shadow-[0_20px_50px_rgba(17,24,39,0.18)]" data-testid="dashboard-active-dataset-card">
              <p className="text-xs uppercase tracking-[0.28em] text-white/70">Active dataset</p>
              <p className="mt-3 max-w-[240px] text-2xl font-semibold leading-tight" data-testid="dashboard-active-dataset-name">
                {activeDataset?.name || "Loading dataset..."}
              </p>
              <p className="mt-2 text-sm text-white/70" data-testid="dashboard-active-dataset-description">
                {activeDataset?.description || "Preparing Iowa heatmap data."}
              </p>
              <div className="mt-5 flex flex-wrap gap-2" data-testid="dashboard-active-dataset-tags">
                <Badge className="rounded-full bg-white/10 text-white">{activeDataset?.point_count || 0} points</Badge>
                <Badge className="rounded-full bg-white/10 text-white">{activeDataset?.source_type || "demo"}</Badge>
              </div>
            </div>
          </div>

          <div className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-4" data-testid="dashboard-metric-grid">
            {metricCards.map((metric, index) => {
              const Icon = metric.icon;
              return (
                <div key={metric.key} className={`page-entrance rounded-[28px] border border-black/5 bg-white/85 p-5 shadow-[0_12px_30px_rgba(15,23,42,0.06)] stagger-${Math.min(index + 1, 3)}`} data-testid={`dashboard-metric-card-${metric.key}`}>
                  <div className="flex items-center justify-between gap-4">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-[0.3em] text-neutral-500" data-testid={`dashboard-metric-label-${metric.key}`}>{metric.label}</p>
                      <p className="mt-3 text-4xl font-semibold text-neutral-950" data-testid={`dashboard-metric-value-${metric.key}`}>{metric.value}</p>
                    </div>
                    <div className="rounded-full bg-amber-100 p-3 text-amber-700" data-testid={`dashboard-metric-icon-${metric.key}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                  </div>
                  <p className="mt-4 text-sm text-neutral-500" data-testid={`dashboard-metric-hint-${metric.key}`}>{metric.hint}</p>
                </div>
              );
            })}
          </div>
        </div>

        <Card className="glass-panel rounded-[32px] border-0" data-testid="dashboard-insight-callout-panel">
          <CardHeader className="pb-4">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-insight-callout-title">
              Why this view works
            </CardTitle>
            <CardDescription className="text-sm leading-7 text-neutral-600" data-testid="dashboard-insight-callout-description">
              Built for an economic development nonprofit: the map stays front-and-center while the summary cards, filters, and point details remain easy for non-technical stakeholders to scan.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-sm text-neutral-700">
            <div className="rounded-3xl bg-neutral-950 p-5 text-white" data-testid="dashboard-insight-callout-primary">
              <p className="text-xs uppercase tracking-[0.28em] text-white/70">Current leader</p>
              <p className="mt-2 text-2xl font-semibold" data-testid="dashboard-insight-callout-leader">{dashboard.summary.hottest_location}</p>
            </div>
            <div className="rounded-3xl bg-amber-50 p-5" data-testid="dashboard-insight-callout-secondary">
              <div className="flex items-center gap-3">
                <Factory className="h-5 w-5 text-amber-700" />
                <p className="font-semibold text-neutral-950" data-testid="dashboard-insight-callout-sector">Top sector: {dashboard.summary.top_sector}</p>
              </div>
              <p className="mt-3 leading-7 text-neutral-600" data-testid="dashboard-insight-callout-copy">
                Filter down by sector or year to prepare board-ready stories, coalition updates, or county partner briefings.
              </p>
            </div>
          </CardContent>
        </Card>
      </motion.section>

      <section className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)_380px]" data-testid="dashboard-main-grid">
        <div className="hidden xl:block" data-testid="dashboard-desktop-filter-column">
          <FiltersPanel datasets={dashboard.datasets} activeDatasetId={activeDatasetId} filters={filters} filterOptions={dashboard.filter_options} onDatasetChange={handleDatasetChange} onFilterChange={handleFilterChange} onReset={handleResetFilters} />
        </div>

        <div className="map-surface" data-testid="dashboard-map-surface">
          <div className="absolute left-5 top-5 z-[500] xl:hidden">
            <Sheet>
              <SheetTrigger asChild>
                <Button className="rounded-full bg-neutral-950 text-white hover:bg-neutral-800" data-testid="dashboard-mobile-filter-trigger">
                  <Menu className="mr-2 h-4 w-4" />
                  Filters
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-full overflow-y-auto sm:max-w-md">
                <SheetHeader>
                  <SheetTitle data-testid="dashboard-mobile-filter-title">Iowa filter controls</SheetTitle>
                  <SheetDescription data-testid="dashboard-mobile-filter-description">Narrow the map without leaving the main view.</SheetDescription>
                </SheetHeader>
                <div className="mt-6">
                  <FiltersPanel datasets={dashboard.datasets} activeDatasetId={activeDatasetId} filters={filters} filterOptions={dashboard.filter_options} onDatasetChange={handleDatasetChange} onFilterChange={handleFilterChange} onReset={handleResetFilters} />
                </div>
              </SheetContent>
            </Sheet>
          </div>

          <div className="absolute right-5 top-5 z-[500] hidden sm:block" data-testid="dashboard-map-overlay-dataset">
            <div className="map-overlay-card px-4 py-3">
              <p className="text-xs uppercase tracking-[0.28em] text-white/65">Live map view</p>
              <p className="mt-1 font-semibold" data-testid="dashboard-map-overlay-dataset-name">{activeDataset?.name || "Loading..."}</p>
            </div>
          </div>

          <div className="absolute bottom-5 left-5 z-[500] max-w-[320px]" data-testid="dashboard-map-overlay-legend-card">
            <div className="map-overlay-card p-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs uppercase tracking-[0.28em] text-white/70">Heat legend</p>
                  <p className="mt-1 text-sm text-white/90" data-testid="dashboard-map-overlay-legend-copy">Blue = emerging • Green = active • Red = highest intensity</p>
                </div>
                <CalendarRange className="h-5 w-5 text-white/80" />
              </div>
              <div className="mt-4 heat-legend" data-testid="dashboard-map-legend-gradient" />
            </div>
          </div>

          <MapContainer center={IOWA_CENTER} zoom={7} zoomControl={false} className="heatmap-leaflet">
            <ZoomControl position="bottomright" />
            <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; CARTO' url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png" />
            {dashboard.points.map((point) => (
              <CircleMarker
                key={point.id}
                center={[point.latitude, point.longitude]}
                radius={markerRadius(point.value)}
                pathOptions={{
                  color: selectedPoint?.id === point.id ? "#111827" : markerColor(point.value),
                  fillColor: markerColor(point.value),
                  fillOpacity: selectedPoint?.id === point.id ? 0.95 : 0.72,
                  weight: selectedPoint?.id === point.id ? 3 : 1.5,
                }}
                eventHandlers={{ click: () => setSelectedPoint(point) }}
              />
            ))}
          </MapContainer>

          {isLoading && (
            <div className="absolute inset-0 z-[600] flex items-center justify-center bg-white/60 backdrop-blur-sm" data-testid="dashboard-loading-overlay">
              <div className="rounded-full bg-neutral-950 px-5 py-3 text-sm font-semibold text-white">Loading Iowa map…</div>
            </div>
          )}
        </div>

        <DetailPanel selectedPoint={selectedPoint} points={dashboard.points} summary={dashboard.summary} activeDataset={activeDataset} onSelectPoint={setSelectedPoint} />
      </section>

      <section className="grid gap-6 xl:grid-cols-2" data-testid="dashboard-charts-section">
        <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-sector-chart-card">
          <CardHeader className="pb-3">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-sector-chart-title">Sector concentration</CardTitle>
            <CardDescription data-testid="dashboard-sector-chart-description">Compare where the current view is clustering across economic development themes.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[280px]" data-testid="dashboard-sector-chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dashboard.sector_breakdown.slice(0, 6)} margin={{ top: 12, right: 12, left: -18, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(15,23,42,0.08)" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} angle={-18} textAnchor="end" height={54} interval={0} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="value" radius={[16, 16, 0, 0]} fill="#f59e0b" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-year-chart-card">
          <CardHeader className="pb-3">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-year-chart-title">Year trend</CardTitle>
            <CardDescription data-testid="dashboard-year-chart-description">See how visible signal intensity changes across years in the active filter set.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[280px]" data-testid="dashboard-year-chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={dashboard.year_breakdown} margin={{ top: 12, right: 12, left: -18, bottom: 8 }}>
                  <defs>
                    <linearGradient id="yearHeatFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.65} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0.05} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(15,23,42,0.08)" />
                  <XAxis dataKey="year" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="total_value" stroke="#10b981" fill="url(#yearHeatFill)" strokeWidth={3} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}