import { useEffect, useState } from "react";
import axios from "axios";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Textarea } from "../components/ui/textarea";
import { FileSpreadsheet, MapPinned, Sparkles, UploadCloud } from "lucide-react";

const humanizeFieldName = (value) => value.replace(/_/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function DatasetsPage() {
  const navigate = useNavigate();
  const [datasets, setDatasets] = useState([]);
  const [template, setTemplate] = useState({ required_columns: [], optional_columns: [], sample_row: {} });
  const [datasetName, setDatasetName] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);

  useEffect(() => {
    const loadResources = async () => {
      try {
        const [datasetsResponse, templateResponse] = await Promise.all([
          axios.get(`${API}/heatmap/datasets`),
          axios.get(`${API}/heatmap/template`),
        ]);
        setDatasets(datasetsResponse.data);
        setTemplate(templateResponse.data);
      } catch (error) {
        toast.error(error.response?.data?.detail || "Could not load dataset tools right now.");
      }
    };

    loadResources();
  }, []);

  const handleUpload = async (event) => {
    event.preventDefault();

    if (!file) {
      toast.error("Choose a CSV file before uploading.");
      return;
    }

    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      if (datasetName.trim()) formData.append("dataset_name", datasetName.trim());
      if (description.trim()) formData.append("description", description.trim());

      const { data } = await axios.post(`${API}/heatmap/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      toast.success(`${data.name} is ready on the map.`);
      window.localStorage.setItem("preferredDatasetId", data.dataset_id);
      navigate("/");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Upload failed. Please check your CSV format.");
    } finally {
      setIsUploading(false);
    }
  };

  const openDataset = (datasetId) => {
    window.localStorage.setItem("preferredDatasetId", datasetId);
    navigate("/");
  };

  return (
    <div className="space-y-8" data-testid="datasets-page">
      <motion.section initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }} className="grid gap-6 xl:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)]">
        <Card className="glass-panel rounded-[32px] border-0" data-testid="datasets-upload-card">
          <CardHeader className="space-y-4 pb-4">
            <div className="inline-flex w-fit items-center gap-2 rounded-full bg-amber-100 px-4 py-2 text-xs font-semibold uppercase tracking-[0.3em] text-amber-800" data-testid="datasets-upload-badge">
              <UploadCloud className="h-3.5 w-3.5" />
              Dataset Studio
            </div>
            <CardTitle className="font-display text-4xl uppercase tracking-tight text-neutral-950" data-testid="datasets-upload-title">Upload custom Iowa heatmap data</CardTitle>
            <CardDescription className="max-w-2xl text-base leading-8 text-neutral-600" data-testid="datasets-upload-description">
              Bring in your own CSV and instantly point the Iowa map at custom opportunity signals, community assets, or any nonprofit tracking dataset. Extra numeric columns can drive marker size and color, and extra text fields become filters.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-5" onSubmit={handleUpload} data-testid="datasets-upload-form">
              <div className="space-y-2" data-testid="datasets-upload-name-group">
                <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Dataset name</label>
                <Input value={datasetName} onChange={(event) => setDatasetName(event.target.value)} placeholder="Example: 2025 child care investment pipeline" data-testid="datasets-upload-name-input" />
              </div>

              <div className="space-y-2" data-testid="datasets-upload-description-group">
                <label className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Short description</label>
                <Textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="Tell your team what this dataset is tracking across Iowa." className="min-h-[120px]" data-testid="datasets-upload-description-input" />
              </div>

              <label htmlFor="dataset-file-upload" className="block cursor-pointer rounded-[28px] border border-dashed border-neutral-300 bg-white/80 p-6 transition-colors duration-200 hover:border-neutral-950" data-testid="datasets-upload-file-zone">
                <div className="flex items-start gap-4">
                  <div className="rounded-2xl bg-neutral-950 p-3 text-white">
                    <FileSpreadsheet className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-lg font-semibold text-neutral-950" data-testid="datasets-upload-file-label">Choose CSV file</p>
                    <p className="mt-2 text-sm leading-7 text-neutral-600" data-testid="datasets-upload-file-copy">
                      Required columns: latitude, longitude, value. Add any extra numeric or text fields you want — the app will surface them in filters, details, and map styling controls.
                    </p>
                    <p className="mt-3 text-sm font-semibold text-amber-700" data-testid="datasets-upload-file-selected-name">{file ? file.name : "No file selected yet"}</p>
                  </div>
                </div>
                <Input id="dataset-file-upload" type="file" accept=".csv" className="mt-4" onChange={(event) => setFile(event.target.files?.[0] || null)} data-testid="datasets-upload-file-input" />
              </label>

              <Button type="submit" className="rounded-full px-6" disabled={isUploading} data-testid="datasets-upload-submit-button">
                <UploadCloud className="mr-2 h-4 w-4" />
                {isUploading ? "Uploading…" : "Upload and open on map"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card className="glass-panel rounded-[32px] border-0" data-testid="datasets-template-card">
            <CardHeader className="pb-4">
              <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="datasets-template-title">CSV structure guide</CardTitle>
              <CardDescription data-testid="datasets-template-description">Keep uploads simple. The app needs coordinates and a value, then it can enrich the rest of the story around those points.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              <div data-testid="datasets-template-required-columns">
                <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Required columns</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {template.required_columns.map((column) => (
                    <Badge key={column} className="rounded-full bg-neutral-950 text-white" data-testid={`datasets-template-required-${column}`}>
                      {column}
                    </Badge>
                  ))}
                </div>
              </div>

              <div data-testid="datasets-template-optional-columns">
                <p className="text-xs font-semibold uppercase tracking-[0.28em] text-neutral-500">Optional columns</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {template.optional_columns.map((column) => (
                    <Badge key={column} variant="secondary" className="rounded-full bg-amber-100 text-amber-900" data-testid={`datasets-template-optional-${column}`}>
                      {column}
                    </Badge>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2" data-testid="datasets-template-custom-field-support-grid">
                <div className="rounded-[24px] bg-amber-50 p-4" data-testid="datasets-template-custom-numeric-card">
                  <p className="text-xs font-semibold uppercase tracking-[0.28em] text-amber-700">Custom numeric fields</p>
                  <p className="mt-2 text-sm leading-7 text-neutral-700" data-testid="datasets-template-custom-numeric-copy">
                    Great for jobs supported, project pipeline, investment amount, readiness score, or any column you want to use for circle size, color, and range filters.
                  </p>
                </div>
                <div className="rounded-[24px] bg-emerald-50 p-4" data-testid="datasets-template-custom-category-card">
                  <p className="text-xs font-semibold uppercase tracking-[0.28em] text-emerald-700">Custom category fields</p>
                  <p className="mt-2 text-sm leading-7 text-neutral-700" data-testid="datasets-template-custom-category-copy">
                    Use columns like program focus, region, stage, partner type, or community priority to create dropdown filters and richer point details.
                  </p>
                </div>
              </div>

              <div className="rounded-[28px] bg-neutral-950 p-5 text-white" data-testid="datasets-template-sample-row-card">
                <div className="flex items-center gap-3">
                  <Sparkles className="h-5 w-5 text-amber-300" />
                  <p className="text-sm font-semibold uppercase tracking-[0.28em]">Sample row</p>
                </div>
                <pre className="mt-4 overflow-x-auto text-sm leading-7 text-white/90" data-testid="datasets-template-sample-row-json">
                  {JSON.stringify(template.sample_row, null, 2)}
                </pre>
              </div>
            </CardContent>
          </Card>

          <Card className="glass-panel rounded-[32px] border-0" data-testid="datasets-existing-list-card">
            <CardHeader className="pb-4">
              <CardTitle className="font-display text-3xl uppercase tracking-tight text-neutral-950" data-testid="datasets-existing-list-title">Available datasets</CardTitle>
              <CardDescription data-testid="datasets-existing-list-description">Jump back into the map with any demo or uploaded dataset.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4" data-testid="datasets-existing-list">
              {datasets.map((dataset) => (
                <div key={dataset.dataset_id} className="rounded-[28px] border border-black/5 bg-white/85 p-5 shadow-[0_12px_30px_rgba(15,23,42,0.05)]" data-testid={`datasets-existing-card-${dataset.dataset_id}`}>
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="min-w-0 flex-1">
                      <p className="text-xl font-semibold text-neutral-950" data-testid={`datasets-existing-name-${dataset.dataset_id}`}>{dataset.name}</p>
                      <p className="mt-2 text-sm leading-7 text-neutral-600" data-testid={`datasets-existing-description-${dataset.dataset_id}`}>{dataset.description}</p>
                      <div className="mt-3 flex flex-wrap gap-2" data-testid={`datasets-existing-badges-${dataset.dataset_id}`}>
                        <Badge className="rounded-full bg-neutral-950 text-white">{dataset.point_count} points</Badge>
                        <Badge variant="secondary" className="rounded-full bg-emerald-100 text-emerald-900">{dataset.source_type}</Badge>
                        <Badge variant="secondary" className="rounded-full bg-amber-100 text-amber-900" data-testid={`datasets-existing-custom-field-count-${dataset.dataset_id}`}>
                          {dataset.custom_fields?.length || 0} custom fields
                        </Badge>
                      </div>

                      {(dataset.custom_fields?.length || 0) > 0 && (
                        <div className="mt-4 space-y-3" data-testid={`datasets-existing-custom-fields-${dataset.dataset_id}`}>
                          <p className="text-xs font-semibold uppercase tracking-[0.24em] text-neutral-500">Available custom fields</p>
                          <div className="flex flex-wrap gap-2">
                            {dataset.custom_fields.slice(0, 8).map((field) => (
                              <Badge key={field} className="rounded-full bg-white text-neutral-950 shadow-[inset_0_0_0_1px_rgba(15,23,42,0.08)]" data-testid={`datasets-existing-custom-field-${dataset.dataset_id}-${field}`}>
                                {humanizeFieldName(field)}
                              </Badge>
                            ))}
                          </div>
                          <div className="flex flex-wrap gap-2 text-xs uppercase tracking-[0.18em] text-neutral-500" data-testid={`datasets-existing-style-fields-${dataset.dataset_id}`}>
                              <span data-testid={`datasets-existing-visual-fields-${dataset.dataset_id}`}>
                              Visual fields: {((dataset.visual_numeric_fields && dataset.visual_numeric_fields.length > 0) ? dataset.visual_numeric_fields : ["value"]).map(humanizeFieldName).join(", ")}
                            </span>
                          </div>
                        </div>
                      )}
                    </div>

                    <Button type="button" variant="outline" className="rounded-full bg-white" onClick={() => openDataset(dataset.dataset_id)} data-testid={`datasets-open-map-button-${dataset.dataset_id}`}>
                      <MapPinned className="mr-2 h-4 w-4" />
                      Open on map
                    </Button>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </motion.section>
    </div>
  );
}