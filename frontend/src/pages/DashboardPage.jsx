import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import axios from "axios";
import { motion } from "framer-motion";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CircleMarker, MapContainer, TileLayer, ZoomControl } from "react-leaflet";
import { Link } from "react-router-dom";
import { toast } from "sonner";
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
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from "../components/ui/sheet";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const IOWA_CENTER = [42.05, -93.6];
const EMPTY_FILTERS = {
  sector: "All",
  year: "All",
  search: "",
  minValue: "",
  maxValue: "",
  customCategoryFilters: {},
  customNumericFilters: {},
};

const DEFAULT_DASHBOARD = {
  datasets: [],
  points: [],
  filter_options: {
    sectors: [],
    years: [],
    counties: [],
    visual_numeric_fields: ["value"],
    numeric_field_ranges: {},
    custom_categorical_fields: {},
    custom_numeric_fields: {},
  },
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
};

const humanizeFieldName = (value) => value.replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());

const formatMetricValue = (value) => {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "number") {
    return Number.isInteger(value) ? value.toString() : value.toFixed(2).replace(/\.00$/, "");
  }
  return String(value);
};

const getPointNumericValue = (point, field) => {
  if (!point) return null;
  if (field === "value") return Number(point.value);
  const customValue = point.custom_numeric_fields?.[field];
  return typeof customValue === "number" ? customValue : null;
};

const getFieldRange = (filterOptions, field) => filterOptions.numeric_field_ranges?.[field] || { min: 0, max: 100 };

const normalizeAgainstRange = (value, range) => {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  if (range.max === range.min) return 0.6;
  return Math.max(0, Math.min(1, (value - range.min) / (range.max - range.min)));
};

const resolveMarkerColor = (value, range) => {
  const normalized = normalizeAgainstRange(value, range);
  if (normalized === null) return "#10b981";
  if (normalized < 0.28) return "#3b82f6";
  if (normalized < 0.58) return "#10b981";
  if (normalized < 0.8) return "#f59e0b";
  return "#ef4444";
};

const resolveMarkerRadius = (value, range) => {
  const normalized = normalizeAgainstRange(value, range);
  if (normalized === null) return 16;
  return Math.min(28, Math.max(10, 10 + normalized * 18));
};

function FiltersPanel({
  datasets,
  activeDatasetId,
  filters,
  filterOptions,
  visualSettings,
  onDatasetChange,
  onFilterChange,
  onCustomCategoryChange,
  onCustomNumericChange,
  onVisualSettingChange,
  onReset,
}) {
  const customCategoryEntries = Object.entries(filterOptions.custom_categorical_fields || {});
  const customNumericEntries = Object.entries(filterOptions.custom_numeric_fields || {});
  const visualNumericFields = filterOptions.visual_numeric_fields || ["value"];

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
          Choose dataset, shape the map with custom fields, and decide which numeric columns control color and circle size.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-6">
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

        <div className="rounded-[24px] border border-black/5 bg-white/75 p-4" data-testid="dashboard-visual-settings-group">
          <div className="mb-4 flex items-center gap-3">
            <div className="rounded-full bg-amber-100 p-2 text-amber-700">
              <SlidersHorizontal className="h-4 w-4" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Map styling</p>
              <p className="text-sm text-neutral-700" data-testid="dashboard-visual-settings-description">
                Numeric fields can drive color and size independently.
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2" data-testid="dashboard-color-field-group">
              <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Color field</label>
              <Select value={visualSettings.colorField} onValueChange={(value) => onVisualSettingChange("colorField", value)}>
                <SelectTrigger data-testid="dashboard-color-field-select">
                  <SelectValue placeholder="Choose color field" />
                </SelectTrigger>
                <SelectContent>
                  {visualNumericFields.map((field) => (
                    <SelectItem key={field} value={field} data-testid={`dashboard-color-field-option-${field}`}>
                      {humanizeFieldName(field)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2" data-testid="dashboard-size-field-group">
              <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Size field</label>
              <Select value={visualSettings.sizeField} onValueChange={(value) => onVisualSettingChange("sizeField", value)}>
                <SelectTrigger data-testid="dashboard-size-field-select">
                  <SelectValue placeholder="Choose size field" />
                </SelectTrigger>
                <SelectContent>
                  {visualNumericFields.map((field) => (
                    <SelectItem key={field} value={field} data-testid={`dashboard-size-field-option-${field}`}>
                      {humanizeFieldName(field)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        <div className="space-y-2" data-testid="dashboard-filter-search-group">
          <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Search Iowa locations</label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-neutral-400" />
            <Input value={filters.search} onChange={(event) => onFilterChange("search", event.target.value)} className="pl-9" placeholder="Des Moines, logistics, Polk..." data-testid="dashboard-filter-search-input" />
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
            <Input type="number" min="0" value={filters.minValue} onChange={(event) => onFilterChange("minValue", event.target.value)} placeholder="0" data-testid="dashboard-filter-min-value-input" />
          </div>
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Max score</label>
            <Input type="number" min="0" value={filters.maxValue} onChange={(event) => onFilterChange("maxValue", event.target.value)} placeholder="100" data-testid="dashboard-filter-max-value-input" />
          </div>
        </div>

        {customCategoryEntries.length > 0 && (
          <div className="space-y-4" data-testid="dashboard-custom-category-filters-section">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Custom category filters</p>
              <p className="mt-1 text-sm text-neutral-600" data-testid="dashboard-custom-category-filters-description">
                Uploaded text fields become dropdown filters automatically.
              </p>
            </div>
            {customCategoryEntries.map(([field, options]) => (
              <div key={field} className="space-y-2" data-testid={`dashboard-custom-category-group-${field}`}>
                <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">{humanizeFieldName(field)}</label>
                <Select value={filters.customCategoryFilters[field] || "All"} onValueChange={(value) => onCustomCategoryChange(field, value)}>
                  <SelectTrigger data-testid={`dashboard-custom-category-select-${field}`}>
                    <SelectValue placeholder={`All ${humanizeFieldName(field)}`} />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="All">All</SelectItem>
                    {options.map((option) => (
                      <SelectItem key={option} value={option} data-testid={`dashboard-custom-category-option-${field}-${option.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>
                        {option}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            ))}
          </div>
        )}

        {customNumericEntries.length > 0 && (
          <div className="space-y-4" data-testid="dashboard-custom-numeric-filters-section">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Custom numeric filters</p>
              <p className="mt-1 text-sm text-neutral-600" data-testid="dashboard-custom-numeric-filters-description">
                Uploaded numeric columns can filter the map and also power marker styling.
              </p>
            </div>
            {customNumericEntries.map(([field, range]) => (
              <div key={field} className="rounded-[20px] border border-black/5 bg-white/70 p-4" data-testid={`dashboard-custom-numeric-group-${field}`}>
                <div className="mb-3 flex items-center justify-between gap-4">
                  <p className="text-sm font-semibold text-neutral-950" data-testid={`dashboard-custom-numeric-title-${field}`}>{humanizeFieldName(field)}</p>
                  <p className="text-xs uppercase tracking-[0.2em] text-neutral-500" data-testid={`dashboard-custom-numeric-range-${field}`}>
                    {formatMetricValue(range.min)} to {formatMetricValue(range.max)}
                  </p>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <Input type="number" value={filters.customNumericFilters[field]?.min || ""} onChange={(event) => onCustomNumericChange(field, "min", event.target.value)} placeholder="Min" data-testid={`dashboard-custom-numeric-min-${field}`} />
                  <Input type="number" value={filters.customNumericFilters[field]?.max || ""} onChange={(event) => onCustomNumericChange(field, "max", event.target.value)} placeholder="Max" data-testid={`dashboard-custom-numeric-max-${field}`} />
                </div>
              </div>
            ))}
          </div>
        )}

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

function DetailPanel({ selectedPoint, points, summary, activeDataset, onSelectPoint, visualSettings }) {
  const customFieldEntries = selectedPoint ? Object.entries(selectedPoint.custom_fields || {}).sort(([a], [b]) => a.localeCompare(b)) : [];
  const selectedColorValue = getPointNumericValue(selectedPoint, visualSettings.colorField) ?? selectedPoint?.value ?? null;
  const selectedSizeValue = getPointNumericValue(selectedPoint, visualSettings.sizeField);

  return (
    <div className="space-y-6">
      <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-detail-panel">
        <CardHeader className="space-y-3 pb-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-emerald-600" data-testid="dashboard-detail-eyebrow">Selected signal</p>
              <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-detail-title">
                {selectedPoint ? selectedPoint.label : "No point selected"}
              </CardTitle>
            </div>
            <div className="rounded-full bg-emerald-500/10 p-3 text-emerald-700" data-testid="dashboard-detail-icon">
              <MapPin className="h-4 w-4" />
            </div>
          </div>
          <CardDescription className="text-sm text-neutral-600" data-testid="dashboard-detail-description">
            {selectedPoint ? `${selectedPoint.city}, ${selectedPoint.county} County • ${selectedPoint.year}` : "Click a heat spot or choose a highlighted signal to see details."}
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-5">
          {selectedPoint ? (
            <>
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-3xl bg-neutral-950 p-4 text-white" data-testid="dashboard-detail-score-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-white/70">Heat score</p>
                  <p className="mt-2 text-3xl font-semibold" data-testid="dashboard-detail-score-value">{formatMetricValue(selectedPoint.value)}</p>
                </div>
                <div className="rounded-3xl bg-white p-4 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="dashboard-detail-sector-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Sector</p>
                  <p className="mt-2 text-lg font-semibold text-neutral-950" data-testid="dashboard-detail-sector-value">{selectedPoint.sector}</p>
                </div>
                <div className="rounded-3xl bg-white p-4 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="dashboard-detail-color-field-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Color metric</p>
                  <p className="mt-2 text-base font-semibold text-neutral-950" data-testid="dashboard-detail-color-field-label">{humanizeFieldName(visualSettings.colorField)}</p>
                  <p className="mt-1 text-lg font-semibold text-neutral-950" data-testid="dashboard-detail-color-field-value">{formatMetricValue(selectedColorValue)}</p>
                </div>
                <div className="rounded-3xl bg-white p-4 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="dashboard-detail-size-field-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Size metric</p>
                  <p className="mt-2 text-base font-semibold text-neutral-950" data-testid="dashboard-detail-size-field-label">{humanizeFieldName(visualSettings.sizeField)}</p>
                  <p className="mt-1 text-lg font-semibold text-neutral-950" data-testid="dashboard-detail-size-field-value">{formatMetricValue(selectedSizeValue)}</p>
                </div>
              </div>

              <div className="space-y-3" data-testid="dashboard-detail-summary-copy">
                <p className="text-sm leading-7 text-neutral-700" data-testid="dashboard-detail-summary-text">{selectedPoint.description}</p>
                <div className="flex flex-wrap gap-2" data-testid="dashboard-detail-tags-list">
                  {selectedPoint.tags.map((tag) => (
                    <Badge key={tag} variant="secondary" className="rounded-full bg-amber-100 text-amber-900" data-testid={`dashboard-detail-tag-${tag}`}>
                      {tag}
                    </Badge>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2" data-testid="dashboard-detail-metadata-grid">
                <div className="rounded-2xl bg-neutral-100 p-4" data-testid="dashboard-detail-location-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Location</p>
                  <p className="mt-2 font-semibold text-neutral-950" data-testid="dashboard-detail-location-value">{selectedPoint.city}, {selectedPoint.county} County</p>
                </div>
                <div className="rounded-2xl bg-neutral-100 p-4" data-testid="dashboard-detail-source-card">
                  <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Source</p>
                  <p className="mt-2 font-semibold text-neutral-950" data-testid="dashboard-detail-source-value">{selectedPoint.source_label}</p>
                </div>
              </div>

              <div className="rounded-[24px] border border-black/5 bg-white/70 p-4" data-testid="dashboard-detail-custom-fields-card">
                <div className="mb-4 flex items-center justify-between gap-4">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Custom fields</p>
                    <p className="mt-1 text-sm text-neutral-600" data-testid="dashboard-detail-custom-fields-description">Every extra CSV column for this row is available here.</p>
                  </div>
                  <Badge className="rounded-full bg-neutral-950 text-white" data-testid="dashboard-detail-custom-fields-count">{customFieldEntries.length} fields</Badge>
                </div>

                {customFieldEntries.length > 0 ? (
                  <div className="grid gap-3 sm:grid-cols-2" data-testid="dashboard-detail-custom-fields-grid">
                    {customFieldEntries.map(([field, value]) => (
                      <div key={field} className="rounded-2xl bg-neutral-100 p-4" data-testid={`dashboard-detail-custom-field-${field}`}>
                        <p className="text-xs uppercase tracking-[0.24em] text-neutral-500">{humanizeFieldName(field)}</p>
                        <p className="mt-2 font-semibold text-neutral-950" data-testid={`dashboard-detail-custom-field-value-${field}`}>{formatMetricValue(value)}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-2xl border border-dashed border-neutral-300 bg-neutral-50 p-4 text-sm text-neutral-600" data-testid="dashboard-detail-custom-fields-empty-state">
                    This point does not include additional uploaded custom fields.
                  </div>
                )}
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
          <CardTitle className="font-display text-2xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-priority-signals-title">Priority signals</CardTitle>
          <CardDescription data-testid="dashboard-priority-signals-description">Quick-pick the hottest visible opportunities inside {activeDataset?.name || "the current dataset"}.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3" data-testid="dashboard-priority-signals-list">
          {points.slice(0, 5).map((point) => {
            const colorMetric = getPointNumericValue(point, visualSettings.colorField) ?? point.value;
            const sizeMetric = getPointNumericValue(point, visualSettings.sizeField);
            return (
              <button
                key={point.id}
                type="button"
                className={`w-full rounded-3xl border p-4 text-left transition-transform duration-200 hover:-translate-y-1 ${selectedPoint?.id === point.id ? "border-neutral-950 bg-neutral-950 text-white" : "border-neutral-200 bg-white text-neutral-950"}`}
                data-testid={`dashboard-priority-signal-button-${point.id}`}
                onClick={() => onSelectPoint(point)}
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="font-semibold" data-testid={`dashboard-priority-signal-label-${point.id}`}>{point.label}</p>
                    <p className="mt-1 text-sm opacity-80" data-testid={`dashboard-priority-signal-meta-${point.id}`}>{point.city} • {point.sector}</p>
                    <p className="mt-2 text-xs uppercase tracking-[0.18em] opacity-70" data-testid={`dashboard-priority-signal-custom-meta-${point.id}`}>
                      Color: {humanizeFieldName(visualSettings.colorField)} {formatMetricValue(colorMetric)} • Size: {humanizeFieldName(visualSettings.sizeField)} {formatMetricValue(sizeMetric)}
                    </p>
                  </div>
                  <p className="text-2xl font-semibold" data-testid={`dashboard-priority-signal-score-${point.id}`}>{formatMetricValue(point.value)}</p>
                </div>
              </button>
            );
          })}

          {points.length === 0 && (
            <div className="rounded-3xl border border-dashed border-neutral-300 p-4 text-sm text-neutral-600" data-testid="dashboard-priority-signals-empty-state">No visible points match the current filters.</div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-panel rounded-[28px] border-0" data-testid="dashboard-summary-snapshot-panel">
        <CardHeader className="pb-3">
          <CardTitle className="font-display text-2xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-summary-snapshot-title">Snapshot</CardTitle>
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
          <div className="rounded-2xl bg-white p-4 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="dashboard-snapshot-color-setting-card">
            <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Coloring by</p>
            <p className="mt-2 text-lg font-semibold text-neutral-950" data-testid="dashboard-snapshot-color-setting-value">{humanizeFieldName(visualSettings.colorField)}</p>
          </div>
          <div className="rounded-2xl bg-white p-4 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid="dashboard-snapshot-size-setting-card">
            <p className="text-xs uppercase tracking-[0.28em] text-neutral-500">Sizing by</p>
            <p className="mt-2 text-lg font-semibold text-neutral-950" data-testid="dashboard-snapshot-size-setting-value">{humanizeFieldName(visualSettings.sizeField)}</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState(DEFAULT_DASHBOARD);
  const [activeDatasetId, setActiveDatasetId] = useState(() => window.localStorage.getItem("preferredDatasetId") || "demo-iowa-opportunities");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [visualSettings, setVisualSettings] = useState({ colorField: "value", sizeField: "value" });
  const [selectedPoint, setSelectedPoint] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const appliedDatasetDefaultsRef = useRef(null);

  const loadDashboard = useCallback(async () => {
    setIsLoading(true);
    try {
      const params = { dataset_id: activeDatasetId };
      if (filters.sector !== "All") params.sector = filters.sector;
      if (filters.year !== "All") params.year = Number(filters.year);
      if (filters.search.trim()) params.search = filters.search.trim();
      if (filters.minValue !== "") params.min_value = Number(filters.minValue);
      if (filters.maxValue !== "") params.max_value = Number(filters.maxValue);

      const activeCustomCategoryFilters = Object.fromEntries(Object.entries(filters.customCategoryFilters || {}).filter(([, value]) => value && value !== "All"));
      const activeCustomNumericFilters = Object.fromEntries(
        Object.entries(filters.customNumericFilters || {})
          .map(([field, value]) => [field, { min: value?.min, max: value?.max }])
          .filter(([, value]) => value.min !== "" || value.max !== ""),
      );

      if (Object.keys(activeCustomCategoryFilters).length > 0) params.custom_category_filters = JSON.stringify(activeCustomCategoryFilters);
      if (Object.keys(activeCustomNumericFilters).length > 0) params.custom_numeric_filters = JSON.stringify(activeCustomNumericFilters);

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

  const activeDataset = useMemo(() => dashboard.datasets.find((dataset) => dataset.dataset_id === activeDatasetId), [dashboard.datasets, activeDatasetId]);

  useEffect(() => {
    const visualFields = dashboard.filter_options.visual_numeric_fields || ["value"];
    setVisualSettings((current) => ({
      colorField: visualFields.includes(current.colorField) ? current.colorField : "value",
      sizeField: visualFields.includes(current.sizeField) ? current.sizeField : "value",
    }));
  }, [dashboard.filter_options.visual_numeric_fields]);

  useEffect(() => {
    if (!activeDataset) return;
    if (appliedDatasetDefaultsRef.current === activeDataset.dataset_id) return;

    const visualFields = dashboard.filter_options.visual_numeric_fields || ["value"];
    const defaultColorField = activeDataset.default_color_field || "value";
    const defaultSizeField = activeDataset.default_size_field || "value";

    const colorFieldReady = defaultColorField === "value" || visualFields.includes(defaultColorField);
    const sizeFieldReady = defaultSizeField === "value" || visualFields.includes(defaultSizeField);
    if (!colorFieldReady || !sizeFieldReady) return;

    setVisualSettings({
      colorField: visualFields.includes(defaultColorField) ? defaultColorField : "value",
      sizeField: visualFields.includes(defaultSizeField) ? defaultSizeField : "value",
    });
    appliedDatasetDefaultsRef.current = activeDataset.dataset_id;
  }, [activeDataset, dashboard.filter_options.visual_numeric_fields]);

  const metricCards = useMemo(
    () => [
      { key: "visible-signals", label: "Visible signals", value: dashboard.summary.total_points, hint: "points after filters", icon: Layers3 },
      { key: "avg-score", label: "Average score", value: dashboard.summary.average_value, hint: "current heat level", icon: Flame },
      { key: "county-coverage", label: "County coverage", value: dashboard.summary.covered_counties, hint: "counties represented", icon: Building2 },
      { key: "peak-score", label: "Peak score", value: dashboard.summary.peak_value, hint: "hottest visible signal", icon: Sparkles },
    ],
    [dashboard.summary],
  );

  const handleFilterChange = (key, value) => setFilters((current) => ({ ...current, [key]: value }));

  const handleCustomCategoryChange = (field, value) => {
    setFilters((current) => ({
      ...current,
      customCategoryFilters: {
        ...current.customCategoryFilters,
        [field]: value,
      },
    }));
  };

  const handleCustomNumericChange = (field, bound, value) => {
    setFilters((current) => ({
      ...current,
      customNumericFilters: {
        ...current.customNumericFilters,
        [field]: {
          ...(current.customNumericFilters[field] || { min: "", max: "" }),
          [bound]: value,
        },
      },
    }));
  };

  const handleDatasetChange = (value) => {
    setFilters(EMPTY_FILTERS);
    setVisualSettings({ colorField: "value", sizeField: "value" });
    appliedDatasetDefaultsRef.current = null;
    setActiveDatasetId(value);
  };

  const handleResetFilters = () => {
    setFilters(EMPTY_FILTERS);
    setVisualSettings({ colorField: "value", sizeField: "value" });
    toast.success("Filters and marker styling reset to the full Iowa view.");
  };

  const customFieldBadges = activeDataset?.custom_fields || [];
  const colorRange = getFieldRange(dashboard.filter_options, visualSettings.colorField);
  const sizeRange = getFieldRange(dashboard.filter_options, visualSettings.sizeField);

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
                Explore custom Iowa hotspots with upload-driven map styling.
              </h2>
              <p className="mt-4 max-w-2xl text-base leading-8 text-neutral-600" data-testid="dashboard-hero-description">
                Use your CSV’s custom numeric and category fields to filter the map, change marker color, and decide how large every Iowa hotspot should appear.
              </p>
            </div>

            <div className="rounded-[28px] bg-neutral-950 p-6 text-white shadow-[0_20px_50px_rgba(17,24,39,0.18)]" data-testid="dashboard-active-dataset-card">
              <p className="text-xs uppercase tracking-[0.28em] text-white/70">Active dataset</p>
              <p className="mt-3 max-w-[240px] text-2xl font-semibold leading-tight" data-testid="dashboard-active-dataset-name">{activeDataset?.name || "Loading dataset..."}</p>
              <p className="mt-2 text-sm text-white/70" data-testid="dashboard-active-dataset-description">{activeDataset?.description || "Preparing Iowa heatmap data."}</p>
              <div className="mt-5 flex flex-wrap gap-2" data-testid="dashboard-active-dataset-tags">
                <Badge className="rounded-full bg-white/10 text-white">{activeDataset?.point_count || 0} points</Badge>
                <Badge className="rounded-full bg-white/10 text-white">{activeDataset?.source_type || "demo"}</Badge>
                <Badge className="rounded-full bg-white/10 text-white" data-testid="dashboard-active-dataset-custom-field-count">{customFieldBadges.length} custom fields</Badge>
              </div>
              <div className="mt-5 grid gap-3 sm:grid-cols-2" data-testid="dashboard-active-dataset-style-summary">
                <div className="rounded-2xl bg-white/10 p-3" data-testid="dashboard-active-dataset-color-style">
                  <p className="text-[11px] uppercase tracking-[0.2em] text-white/60">Coloring by</p>
                  <p className="mt-1 text-sm font-semibold" data-testid="dashboard-active-dataset-color-style-value">{humanizeFieldName(visualSettings.colorField)}</p>
                </div>
                <div className="rounded-2xl bg-white/10 p-3" data-testid="dashboard-active-dataset-size-style">
                  <p className="text-[11px] uppercase tracking-[0.2em] text-white/60">Sizing by</p>
                  <p className="mt-1 text-sm font-semibold" data-testid="dashboard-active-dataset-size-style-value">{humanizeFieldName(visualSettings.sizeField)}</p>
                </div>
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
                      <p className="mt-3 text-4xl font-semibold text-neutral-950" data-testid={`dashboard-metric-value-${metric.key}`}>{formatMetricValue(metric.value)}</p>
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

          {customFieldBadges.length > 0 && (
            <div className="mt-8" data-testid="dashboard-active-dataset-custom-fields-band">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Custom fields available in this dataset</p>
              <div className="mt-3 flex flex-wrap gap-2" data-testid="dashboard-active-dataset-custom-fields-list">
                {customFieldBadges.map((field) => (
                  <Badge key={field} className="rounded-full bg-white text-neutral-950 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid={`dashboard-active-dataset-custom-field-${field}`}>
                    {humanizeFieldName(field)}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </div>

        <Card className="glass-panel rounded-[32px] border-0" data-testid="dashboard-insight-callout-panel">
          <CardHeader className="pb-4">
            <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="dashboard-insight-callout-title">Why this view works</CardTitle>
            <CardDescription className="text-sm leading-7 text-neutral-600" data-testid="dashboard-insight-callout-description">
              Your uploaded schema is now part of the experience: custom categories become filters and custom numeric columns can directly reshape map emphasis.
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
                Color currently follows <strong>{humanizeFieldName(visualSettings.colorField)}</strong> and circle size follows <strong>{humanizeFieldName(visualSettings.sizeField)}</strong>.
              </p>
            </div>
          </CardContent>
        </Card>
      </motion.section>

      <section className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)_380px]" data-testid="dashboard-main-grid">
        <div className="hidden xl:block" data-testid="dashboard-desktop-filter-column">
          <FiltersPanel
            datasets={dashboard.datasets}
            activeDatasetId={activeDatasetId}
            filters={filters}
            filterOptions={dashboard.filter_options}
            visualSettings={visualSettings}
            onDatasetChange={handleDatasetChange}
            onFilterChange={handleFilterChange}
            onCustomCategoryChange={handleCustomCategoryChange}
            onCustomNumericChange={handleCustomNumericChange}
            onVisualSettingChange={(key, value) => setVisualSettings((current) => ({ ...current, [key]: value }))}
            onReset={handleResetFilters}
          />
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
                  <SheetDescription data-testid="dashboard-mobile-filter-description">Narrow the map, then choose which numeric field controls size and color.</SheetDescription>
                </SheetHeader>
                <div className="mt-6">
                  <FiltersPanel
                    datasets={dashboard.datasets}
                    activeDatasetId={activeDatasetId}
                    filters={filters}
                    filterOptions={dashboard.filter_options}
                    visualSettings={visualSettings}
                    onDatasetChange={handleDatasetChange}
                    onFilterChange={handleFilterChange}
                    onCustomCategoryChange={handleCustomCategoryChange}
                    onCustomNumericChange={handleCustomNumericChange}
                    onVisualSettingChange={(key, value) => setVisualSettings((current) => ({ ...current, [key]: value }))}
                    onReset={handleResetFilters}
                  />
                </div>
              </SheetContent>
            </Sheet>
          </div>

          <div className="absolute right-5 top-5 z-[500] hidden sm:block" data-testid="dashboard-map-overlay-dataset">
            <div className="map-overlay-card px-4 py-3">
              <p className="text-xs uppercase tracking-[0.28em] text-white/65">Live map view</p>
              <p className="mt-1 font-semibold" data-testid="dashboard-map-overlay-dataset-name">{activeDataset?.name || "Loading..."}</p>
              <p className="mt-2 text-xs uppercase tracking-[0.2em] text-white/65" data-testid="dashboard-map-overlay-style-copy">Color: {humanizeFieldName(visualSettings.colorField)} • Size: {humanizeFieldName(visualSettings.sizeField)}</p>
            </div>
          </div>

          <div className="absolute bottom-5 left-5 z-[500] max-w-[340px]" data-testid="dashboard-map-overlay-legend-card">
            <div className="map-overlay-card p-4">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs uppercase tracking-[0.28em] text-white/70">Heat legend</p>
                  <p className="mt-1 text-sm text-white/90" data-testid="dashboard-map-overlay-legend-copy">Color follows {humanizeFieldName(visualSettings.colorField)}. Size follows {humanizeFieldName(visualSettings.sizeField)} with default medium circles when data is missing.</p>
                </div>
                <CalendarRange className="h-5 w-5 text-white/80" />
              </div>
              <div className="mt-4 heat-legend" data-testid="dashboard-map-legend-gradient" />
            </div>
          </div>

          <MapContainer center={IOWA_CENTER} zoom={7} zoomControl={false} className="heatmap-leaflet">
            <ZoomControl position="bottomright" />
            <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; CARTO' url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png" />
            {dashboard.points.map((point) => {
              const colorMetric = getPointNumericValue(point, visualSettings.colorField) ?? point.value;
              const sizeMetric = getPointNumericValue(point, visualSettings.sizeField);
              const fillColor = resolveMarkerColor(colorMetric, colorRange);
              return (
                <CircleMarker
                  key={point.id}
                  center={[point.latitude, point.longitude]}
                  radius={resolveMarkerRadius(sizeMetric, sizeRange)}
                  pathOptions={{
                    color: selectedPoint?.id === point.id ? "#111827" : fillColor,
                    fillColor,
                    fillOpacity: selectedPoint?.id === point.id ? 0.95 : 0.72,
                    weight: selectedPoint?.id === point.id ? 3 : 1.5,
                  }}
                  eventHandlers={{ click: () => setSelectedPoint(point) }}
                />
              );
            })}
          </MapContainer>

          {isLoading && (
            <div className="absolute inset-0 z-[600] flex items-center justify-center bg-white/60 backdrop-blur-sm" data-testid="dashboard-loading-overlay">
              <div className="rounded-full bg-neutral-950 px-5 py-3 text-sm font-semibold text-white">Loading Iowa map…</div>
            </div>
          )}
        </div>

        <DetailPanel selectedPoint={selectedPoint} points={dashboard.points} summary={dashboard.summary} activeDataset={activeDataset} onSelectPoint={setSelectedPoint} visualSettings={visualSettings} />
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