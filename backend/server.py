from datetime import datetime, timezone
from io import BytesIO
import logging
import os
from pathlib import Path
import re
from typing import List, Optional
import uuid

import pandas as pd
from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, File, Form, HTTPException, Query, UploadFile
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.cors import CORSMiddleware


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="Iowa Heatmap API")
api_router = APIRouter(prefix="/api")

DEMO_DATASET_ID = "demo-iowa-opportunities"
DEMO_DATASET_NAME = "Iowa Opportunity Signals"

DEMO_POINT_SEED = [
    {
        "label": "Des Moines Innovation Corridor",
        "city": "Des Moines",
        "county": "Polk",
        "sector": "Advanced Manufacturing",
        "year": 2025,
        "value": 94,
        "latitude": 41.6005,
        "longitude": -93.6091,
        "description": "High concentration of industrial project leads, workforce depth, and site-readiness momentum around the metro core.",
        "source_label": "Demo economic development dataset",
        "tags": ["industrial", "workforce", "sites"],
    },
    {
        "label": "West Des Moines Growth Belt",
        "city": "West Des Moines",
        "county": "Dallas",
        "sector": "Corporate Services",
        "year": 2025,
        "value": 81,
        "latitude": 41.5772,
        "longitude": -93.7113,
        "description": "Office expansion and mixed-use investment are driving strong development interest west of the capital.",
        "source_label": "Demo economic development dataset",
        "tags": ["office", "mixed-use", "investment"],
    },
    {
        "label": "Ames AgTech Cluster",
        "city": "Ames",
        "county": "Story",
        "sector": "AgTech",
        "year": 2024,
        "value": 88,
        "latitude": 42.0308,
        "longitude": -93.6319,
        "description": "Research partnerships and startup formation continue to make Ames a strong ag innovation hotspot.",
        "source_label": "Demo economic development dataset",
        "tags": ["research", "startups", "agtech"],
    },
    {
        "label": "Cedar Rapids Supply Chain Hub",
        "city": "Cedar Rapids",
        "county": "Linn",
        "sector": "Logistics",
        "year": 2025,
        "value": 86,
        "latitude": 41.9779,
        "longitude": -91.6656,
        "description": "Strong multimodal access and advanced production capacity make this corridor a durable logistics anchor.",
        "source_label": "Demo economic development dataset",
        "tags": ["freight", "manufacturing", "distribution"],
    },
    {
        "label": "Iowa City Bioscience Node",
        "city": "Iowa City",
        "county": "Johnson",
        "sector": "Bioscience",
        "year": 2024,
        "value": 79,
        "latitude": 41.6611,
        "longitude": -91.5302,
        "description": "University-linked commercialization and clinical research pipelines support steady bioscience growth.",
        "source_label": "Demo economic development dataset",
        "tags": ["bioscience", "research", "commercialization"],
    },
    {
        "label": "Davenport Riverfront Industry Zone",
        "city": "Davenport",
        "county": "Scott",
        "sector": "Advanced Manufacturing",
        "year": 2023,
        "value": 76,
        "latitude": 41.5236,
        "longitude": -90.5776,
        "description": "Riverfront infrastructure and export-oriented facilities continue to attract reinvestment.",
        "source_label": "Demo economic development dataset",
        "tags": ["exports", "riverfront", "industry"],
    },
    {
        "label": "Sioux City Clean Energy Belt",
        "city": "Sioux City",
        "county": "Woodbury",
        "sector": "Clean Energy",
        "year": 2025,
        "value": 84,
        "latitude": 42.4963,
        "longitude": -96.4059,
        "description": "Renewable energy suppliers and resilient utility infrastructure support west-side energy projects.",
        "source_label": "Demo economic development dataset",
        "tags": ["energy", "renewables", "suppliers"],
    },
    {
        "label": "Council Bluffs Freight Gateway",
        "city": "Council Bluffs",
        "county": "Pottawattamie",
        "sector": "Logistics",
        "year": 2024,
        "value": 82,
        "latitude": 41.2619,
        "longitude": -95.8608,
        "description": "Cross-state rail and interstate access create a strong gateway for warehousing and movement of goods.",
        "source_label": "Demo economic development dataset",
        "tags": ["rail", "interstate", "warehouse"],
    },
    {
        "label": "Waterloo Workforce Momentum",
        "city": "Waterloo",
        "county": "Black Hawk",
        "sector": "Workforce",
        "year": 2025,
        "value": 74,
        "latitude": 42.4928,
        "longitude": -92.3426,
        "description": "Talent pipeline initiatives and training investments are improving market readiness for employers.",
        "source_label": "Demo economic development dataset",
        "tags": ["training", "talent", "employers"],
    },
    {
        "label": "Dubuque River Innovation Campus",
        "city": "Dubuque",
        "county": "Dubuque",
        "sector": "Advanced Manufacturing",
        "year": 2023,
        "value": 72,
        "latitude": 42.5006,
        "longitude": -90.6646,
        "description": "Specialty manufacturing and education partnerships are sustaining healthy medium-term expansion.",
        "source_label": "Demo economic development dataset",
        "tags": ["specialty", "education", "expansion"],
    },
    {
        "label": "Pella Precision Manufacturing",
        "city": "Pella",
        "county": "Marion",
        "sector": "Advanced Manufacturing",
        "year": 2024,
        "value": 77,
        "latitude": 41.4081,
        "longitude": -92.9163,
        "description": "Small-market manufacturing excellence and business retention create a notable concentration of opportunity.",
        "source_label": "Demo economic development dataset",
        "tags": ["retention", "precision", "small-market"],
    },
    {
        "label": "Fort Dodge Broadband Readiness",
        "city": "Fort Dodge",
        "county": "Webster",
        "sector": "Broadband",
        "year": 2025,
        "value": 68,
        "latitude": 42.5066,
        "longitude": -94.1908,
        "description": "Connectivity investments are improving business attraction potential in north central Iowa.",
        "source_label": "Demo economic development dataset",
        "tags": ["connectivity", "infrastructure", "rural"],
    },
    {
        "label": "Mason City Housing Activation",
        "city": "Mason City",
        "county": "Cerro Gordo",
        "sector": "Housing",
        "year": 2024,
        "value": 66,
        "latitude": 43.1536,
        "longitude": -93.2010,
        "description": "Housing readiness and neighborhood reinvestment continue to influence employer recruitment conversations.",
        "source_label": "Demo economic development dataset",
        "tags": ["housing", "reinvestment", "recruitment"],
    },
    {
        "label": "Marshalltown Childcare Capacity",
        "city": "Marshalltown",
        "county": "Marshall",
        "sector": "Childcare",
        "year": 2025,
        "value": 63,
        "latitude": 42.0494,
        "longitude": -92.9070,
        "description": "Childcare expansion projects are emerging as a practical workforce retention signal in the region.",
        "source_label": "Demo economic development dataset",
        "tags": ["childcare", "workforce", "retention"],
    },
    {
        "label": "Ottumwa Industrial Recovery Zone",
        "city": "Ottumwa",
        "county": "Wapello",
        "sector": "Site Readiness",
        "year": 2023,
        "value": 61,
        "latitude": 41.0200,
        "longitude": -92.4149,
        "description": "Redevelopment and site prep are creating a measured but promising pipeline for new prospect activity.",
        "source_label": "Demo economic development dataset",
        "tags": ["redevelopment", "sites", "pipeline"],
    },
    {
        "label": "Bettendorf Regional Services Arc",
        "city": "Bettendorf",
        "county": "Scott",
        "sector": "Corporate Services",
        "year": 2024,
        "value": 71,
        "latitude": 41.5250,
        "longitude": -90.5151,
        "description": "Business services and regional office employment are growing steadily along the eastern metro edge.",
        "source_label": "Demo economic development dataset",
        "tags": ["services", "office", "eastern-iowa"],
    },
]


class DatasetSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    dataset_id: str
    name: str
    description: str
    source_type: str
    point_count: int
    sectors: List[str]
    years: List[int]
    uploaded_at: str
    last_updated: str
    file_name: Optional[str] = None


class HeatmapPoint(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    dataset_id: str
    dataset_name: str
    label: str
    city: str
    county: str
    sector: str
    year: int
    value: float
    latitude: float
    longitude: float
    description: str
    source_type: str
    source_label: str
    tags: List[str] = []
    intensity: str
    uploaded_at: str


class FilterOptions(BaseModel):
    sectors: List[str]
    years: List[int]
    counties: List[str]


class OverviewStats(BaseModel):
    total_points: int
    total_value: float
    average_value: float
    covered_counties: int
    top_sector: str
    hottest_location: str
    peak_value: float


class SectorBreakdown(BaseModel):
    name: str
    value: float
    count: int


class YearBreakdown(BaseModel):
    year: int
    total_value: float
    count: int


class DashboardResponse(BaseModel):
    active_dataset_id: str
    datasets: List[DatasetSummary]
    points: List[HeatmapPoint]
    filter_options: FilterOptions
    summary: OverviewStats
    sector_breakdown: List[SectorBreakdown]
    year_breakdown: List[YearBreakdown]


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def clean_text(value, fallback: str = "") -> str:
    if value is None or pd.isna(value):
        return fallback
    text = str(value).strip()
    return text or fallback


def clean_float(value, fallback: float = 0.0) -> float:
    if value is None or pd.isna(value):
        return fallback
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def clean_int(value, fallback: int) -> int:
    if value is None or pd.isna(value):
        return fallback
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return fallback


def clean_tags(value) -> List[str]:
    if isinstance(value, list):
        return [clean_text(tag) for tag in value if clean_text(tag)]
    if value is None or pd.isna(value):
        return []
    raw = re.split(r"[|,;]", str(value))
    return [tag.strip() for tag in raw if tag and tag.strip()]


def intensity_for_value(value: float) -> str:
    if value >= 85:
        return "high"
    if value >= 70:
        return "medium"
    return "emerging"


def build_dataset_doc(
    dataset_id: str,
    name: str,
    description: str,
    source_type: str,
    uploaded_at: str,
    points: List[dict],
    file_name: Optional[str] = None,
) -> dict:
    sectors = sorted({point["sector"] for point in points})
    years = sorted({point["year"] for point in points})
    return {
        "dataset_id": dataset_id,
        "name": name,
        "description": description,
        "source_type": source_type,
        "point_count": len(points),
        "sectors": sectors,
        "years": years,
        "uploaded_at": uploaded_at,
        "last_updated": uploaded_at,
        "file_name": file_name,
    }


def build_point_record(raw: dict, dataset_id: str, dataset_name: str, source_type: str, uploaded_at: str) -> dict:
    current_year = datetime.now(timezone.utc).year
    label = clean_text(raw.get("label") or raw.get("name") or raw.get("location") or raw.get("city"), "Untitled point")
    city = clean_text(raw.get("city"), "Unknown city")
    county = clean_text(raw.get("county"), "Unknown county")
    sector = clean_text(raw.get("sector") or raw.get("category"), "General")
    year = clean_int(raw.get("year"), current_year)
    value = clean_float(raw.get("value"), 0.0)
    latitude = clean_float(raw.get("latitude"), 0.0)
    longitude = clean_float(raw.get("longitude"), 0.0)
    description = clean_text(raw.get("description"), "No description provided.")
    source_label = clean_text(raw.get("source_label") or raw.get("source"), "Uploaded dataset")
    tags = clean_tags(raw.get("tags"))

    return {
        "id": clean_text(raw.get("id"), str(uuid.uuid4())),
        "dataset_id": dataset_id,
        "dataset_name": dataset_name,
        "label": label,
        "city": city,
        "county": county,
        "sector": sector,
        "year": year,
        "value": round(value, 2),
        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),
        "description": description,
        "source_type": source_type,
        "source_label": source_label,
        "tags": tags,
        "intensity": intensity_for_value(value),
        "uploaded_at": uploaded_at,
    }


def build_point_record_from_csv(
    row: dict,
    lat_col: str,
    lon_col: str,
    value_col: str,
    dataset_id: str,
    dataset_name: str,
    uploaded_at: str,
) -> Optional[dict]:
    latitude = clean_float(row.get(lat_col), None)
    longitude = clean_float(row.get(lon_col), None)
    value = clean_float(row.get(value_col), None)

    if latitude is None or longitude is None or value is None:
        return None

    record = build_point_record(
        {
            "id": row.get("id"),
            "label": row.get("label") or row.get("name") or row.get("location") or row.get("site_name"),
            "city": row.get("city") or row.get("community"),
            "county": row.get("county"),
            "sector": row.get("sector") or row.get("category"),
            "year": row.get("year"),
            "value": value,
            "latitude": latitude,
            "longitude": longitude,
            "description": row.get("description") or row.get("notes"),
            "source_label": row.get("source") or row.get("source_label"),
            "tags": row.get("tags"),
        },
        dataset_id,
        dataset_name,
        "upload",
        uploaded_at,
    )

    if not (-97.5 <= record["longitude"] <= -89.0 and 40.0 <= record["latitude"] <= 43.7):
        return None
    return record


def build_filter_options(points: List[dict]) -> FilterOptions:
    return FilterOptions(
        sectors=sorted({point["sector"] for point in points}),
        years=sorted({point["year"] for point in points}),
        counties=sorted({point["county"] for point in points}),
    )


def build_overview_stats(points: List[dict]) -> OverviewStats:
    if not points:
        return OverviewStats(
            total_points=0,
            total_value=0,
            average_value=0,
            covered_counties=0,
            top_sector="No data",
            hottest_location="No selection",
            peak_value=0,
        )

    total_points = len(points)
    total_value = round(sum(point["value"] for point in points), 2)
    average_value = round(total_value / total_points, 2)
    top_point = max(points, key=lambda point: point["value"])
    sector_totals: dict[str, float] = {}
    for point in points:
        sector_totals[point["sector"]] = sector_totals.get(point["sector"], 0) + point["value"]
    top_sector = max(sector_totals.items(), key=lambda item: item[1])[0]

    return OverviewStats(
        total_points=total_points,
        total_value=total_value,
        average_value=average_value,
        covered_counties=len({point["county"] for point in points}),
        top_sector=top_sector,
        hottest_location=f"{top_point['label']} · {top_point['city']}",
        peak_value=top_point["value"],
    )


def build_sector_breakdown(points: List[dict]) -> List[SectorBreakdown]:
    totals: dict[str, dict] = {}
    for point in points:
        sector = point["sector"]
        current = totals.setdefault(sector, {"name": sector, "value": 0.0, "count": 0})
        current["value"] += point["value"]
        current["count"] += 1
    ordered = sorted(totals.values(), key=lambda item: item["value"], reverse=True)
    return [SectorBreakdown(name=item["name"], value=round(item["value"], 2), count=item["count"]) for item in ordered]


def build_year_breakdown(points: List[dict]) -> List[YearBreakdown]:
    totals: dict[int, dict] = {}
    for point in points:
        year = point["year"]
        current = totals.setdefault(year, {"year": year, "total_value": 0.0, "count": 0})
        current["total_value"] += point["value"]
        current["count"] += 1
    ordered = sorted(totals.values(), key=lambda item: item["year"])
    return [YearBreakdown(year=item["year"], total_value=round(item["total_value"], 2), count=item["count"]) for item in ordered]


async def get_dataset_documents() -> List[dict]:
    dataset_docs = await db.datasets.find({}, {"_id": 0}).to_list(100)
    dataset_docs.sort(key=lambda item: item.get("uploaded_at", ""), reverse=True)
    dataset_docs.sort(key=lambda item: item.get("source_type") != "demo")
    return dataset_docs


async def get_points_for_dataset(
    dataset_id: str,
    sector: Optional[str] = None,
    year: Optional[int] = None,
    search: Optional[str] = None,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> List[dict]:
    query: dict = {"dataset_id": dataset_id}

    if sector:
        query["sector"] = sector
    if year is not None:
        query["year"] = year
    if min_value is not None or max_value is not None:
        query["value"] = {}
        if min_value is not None:
            query["value"]["$gte"] = min_value
        if max_value is not None:
            query["value"]["$lte"] = max_value
    if search:
        query["$or"] = [
            {"label": {"$regex": search, "$options": "i"}},
            {"city": {"$regex": search, "$options": "i"}},
            {"county": {"$regex": search, "$options": "i"}},
            {"sector": {"$regex": search, "$options": "i"}},
        ]

    return await db.heatmap_points.find(query, {"_id": 0}).sort("value", -1).to_list(2000)


async def ensure_demo_dataset() -> None:
    existing_dataset = await db.datasets.find_one({"dataset_id": DEMO_DATASET_ID}, {"_id": 0})
    existing_points = await db.heatmap_points.count_documents({"dataset_id": DEMO_DATASET_ID})

    if existing_dataset and existing_points:
        return

    uploaded_at = iso_now()
    points = [
        build_point_record(seed, DEMO_DATASET_ID, DEMO_DATASET_NAME, "demo", uploaded_at)
        for seed in DEMO_POINT_SEED
    ]
    dataset_doc = build_dataset_doc(
        DEMO_DATASET_ID,
        DEMO_DATASET_NAME,
        "Demo Iowa economic development signal dataset with point-based heat spots.",
        "demo",
        uploaded_at,
        points,
    )

    await db.datasets.update_one(
        {"dataset_id": DEMO_DATASET_ID},
        {"$set": dataset_doc},
        upsert=True,
    )

    if not existing_points:
        await db.heatmap_points.insert_many(points)


@app.on_event("startup")
async def startup_event() -> None:
    await ensure_demo_dataset()


@api_router.get("/")
async def root() -> dict:
    return {"message": "Iowa heatmap API is ready"}


@api_router.get("/heatmap/template")
async def get_csv_template() -> dict:
    return {
        "required_columns": ["latitude", "longitude", "value"],
        "optional_columns": ["label", "city", "county", "sector", "year", "description", "source", "tags"],
        "sample_row": {
            "label": "Newton Workforce Site",
            "city": "Newton",
            "county": "Jasper",
            "sector": "Manufacturing",
            "year": 2025,
            "value": 78,
            "latitude": 41.699,
            "longitude": -93.047,
            "description": "Example economic development signal point.",
            "source": "Partner survey",
            "tags": "workforce, expansion",
        },
    }


@api_router.get("/heatmap/datasets", response_model=List[DatasetSummary])
async def list_datasets() -> List[DatasetSummary]:
    await ensure_demo_dataset()
    return [DatasetSummary.model_validate(item) for item in await get_dataset_documents()]


@api_router.get("/heatmap/bootstrap", response_model=DashboardResponse)
async def get_heatmap_dashboard(
    dataset_id: Optional[str] = Query(None),
    sector: Optional[str] = Query(None),
    year: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    min_value: Optional[float] = Query(None),
    max_value: Optional[float] = Query(None),
) -> DashboardResponse:
    await ensure_demo_dataset()
    datasets = await get_dataset_documents()
    available_ids = {item["dataset_id"] for item in datasets}
    active_dataset_id = dataset_id or DEMO_DATASET_ID
    if active_dataset_id not in available_ids:
        raise HTTPException(status_code=404, detail="Dataset not found")

    all_points = await get_points_for_dataset(active_dataset_id)
    filtered_points = await get_points_for_dataset(active_dataset_id, sector, year, search, min_value, max_value)

    return DashboardResponse(
        active_dataset_id=active_dataset_id,
        datasets=[DatasetSummary.model_validate(item) for item in datasets],
        points=[HeatmapPoint.model_validate(item) for item in filtered_points],
        filter_options=build_filter_options(all_points),
        summary=build_overview_stats(filtered_points),
        sector_breakdown=build_sector_breakdown(filtered_points),
        year_breakdown=build_year_breakdown(filtered_points),
    )


@api_router.get("/heatmap/points/{point_id}", response_model=HeatmapPoint)
async def get_heatmap_point(point_id: str) -> HeatmapPoint:
    point = await db.heatmap_points.find_one({"id": point_id}, {"_id": 0})
    if not point:
        raise HTTPException(status_code=404, detail="Point not found")
    return HeatmapPoint.model_validate(point)


@api_router.post("/heatmap/upload", response_model=DatasetSummary)
async def upload_heatmap_dataset(
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
) -> DatasetSummary:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a CSV file")

    file_contents = await file.read()
    if not file_contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        dataframe = pd.read_csv(BytesIO(file_contents))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read CSV: {exc}") from exc

    if dataframe.empty:
        raise HTTPException(status_code=400, detail="CSV contains no rows")

    dataframe.columns = [slugify(str(column)) for column in dataframe.columns]
    lat_col = next((column for column in ["latitude", "lat"] if column in dataframe.columns), None)
    lon_col = next((column for column in ["longitude", "lng", "lon"] if column in dataframe.columns), None)
    value_col = next((column for column in ["value", "score", "intensity"] if column in dataframe.columns), None)

    if not lat_col or not lon_col or not value_col:
        raise HTTPException(
            status_code=400,
            detail="CSV must include latitude/lat, longitude/lng/lon, and value/score/intensity columns",
        )

    uploaded_at = iso_now()
    final_name = clean_text(dataset_name, Path(file.filename).stem.replace("_", " ").title())
    final_description = clean_text(
        description,
        "Uploaded custom Iowa dataset for point-based heatmap analysis.",
    )
    dataset_id = f"upload-{uuid.uuid4().hex[:10]}"

    rows = dataframe.to_dict(orient="records")
    points = [
        build_point_record_from_csv(row, lat_col, lon_col, value_col, dataset_id, final_name, uploaded_at)
        for row in rows
    ]
    points = [point for point in points if point is not None]

    if not points:
        raise HTTPException(
            status_code=400,
            detail="No valid Iowa points found. Ensure coordinates fall within Iowa and required columns are filled.",
        )

    dataset_doc = build_dataset_doc(
        dataset_id,
        final_name,
        final_description,
        "upload",
        uploaded_at,
        points,
        file.filename,
    )

    await db.datasets.insert_one(dict(dataset_doc))
    await db.heatmap_points.insert_many(list(points))
    return DatasetSummary.model_validate(dataset_doc)


app.include_router(api_router)

cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_credentials=False if cors_origins == ["*"] else True,
    allow_origins=cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)
logger.info("Iowa heatmap API configured")


@app.on_event("shutdown")
async def shutdown_db_client() -> None:
    client.close()