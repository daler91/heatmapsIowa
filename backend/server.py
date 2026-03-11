from datetime import datetime, timezone
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
import uuid

import pandas as pd
from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, File, Form, HTTPException, Query, UploadFile
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.cors import CORSMiddleware


ROOT_DIR = Path(__file__).parent
PROJECT_ROOT = ROOT_DIR.parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="Iowa Heatmap API")
api_router = APIRouter(prefix="/api")
PORTABILITY_FILE_PATHS = [
    PROJECT_ROOT / "frontend" / ".env.example",
    PROJECT_ROOT / "backend" / ".env.example",
    PROJECT_ROOT / "frontend" / "Dockerfile",
    PROJECT_ROOT / "backend" / "Dockerfile",
    PROJECT_ROOT / "docker-compose.yml",
    PROJECT_ROOT / "api" / "index.py",
    PROJECT_ROOT / "README.md",
    PROJECT_ROOT / "PORTABILITY.md",
    PROJECT_ROOT / "handoff" / "export-package.json",
]


def parse_cors_origins(raw_value: str) -> List[str]:
    cleaned = raw_value.strip().strip('"').strip("'")
    if cleaned == "*":
        return ["*"]
    return [origin.strip() for origin in cleaned.split(",") if origin.strip()]

DEMO_DATASET_ID = "demo-iowa-opportunities"
DEMO_DATASET_NAME = "Iowa Opportunity Signals"
LENDING_DEMO_DATASET_ID = "demo-iowa-city-lending"
LENDING_DEMO_DATASET_NAME = "Iowa City Lending Snapshot"
RESERVED_UPLOAD_COLUMNS = {
    "id",
    "label",
    "name",
    "location",
    "site_name",
    "city",
    "community",
    "county",
    "sector",
    "category",
    "year",
    "value",
    "score",
    "intensity",
    "latitude",
    "lat",
    "longitude",
    "lng",
    "lon",
    "description",
    "notes",
    "source",
    "source_label",
    "tags",
}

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

LENDING_DEMO_POINT_SEED = [
    {
        "label": "Des Moines Lending Pool",
        "city": "Des Moines",
        "county": "Polk",
        "sector": "Small Business Lending",
        "year": 2025,
        "value": 95,
        "latitude": 41.5868,
        "longitude": -93.6250,
        "description": "Largest sample lending pool in the state, driven by downtown growth, neighborhood revitalization, and flexible capital products.",
        "source_label": "Demo city lending dataset",
        "tags": ["capital", "downtown", "small-business"],
        "custom_numeric_fields": {
            "dollars_lent": 24500000,
            "loans_count": 132,
            "approval_rate": 71,
            "average_loan_size": 185606,
        },
        "custom_categorical_fields": {
            "target_program": "Small business expansion",
            "lender_type": "Regional nonprofit fund",
        },
    },
    {
        "label": "Cedar Rapids Manufacturing Fund",
        "city": "Cedar Rapids",
        "county": "Linn",
        "sector": "Manufacturing Finance",
        "year": 2025,
        "value": 92,
        "latitude": 41.9779,
        "longitude": -91.6656,
        "description": "Strong equipment and working-capital lending for advanced manufacturing firms and suppliers.",
        "source_label": "Demo city lending dataset",
        "tags": ["manufacturing", "equipment", "suppliers"],
        "custom_numeric_fields": {
            "dollars_lent": 18600000,
            "loans_count": 94,
            "approval_rate": 68,
            "average_loan_size": 197872,
        },
        "custom_categorical_fields": {
            "target_program": "Industrial modernization",
            "lender_type": "Revolving loan fund",
        },
    },
    {
        "label": "Davenport Corridor Lending",
        "city": "Davenport",
        "county": "Scott",
        "sector": "Commercial Lending",
        "year": 2025,
        "value": 88,
        "latitude": 41.5236,
        "longitude": -90.5776,
        "description": "East Iowa commercial lending with emphasis on logistics, riverfront industry, and storefront reinvestment.",
        "source_label": "Demo city lending dataset",
        "tags": ["commercial", "logistics", "riverfront"],
        "custom_numeric_fields": {
            "dollars_lent": 15800000,
            "loans_count": 77,
            "approval_rate": 66,
            "average_loan_size": 205195,
        },
        "custom_categorical_fields": {
            "target_program": "Commercial corridor renewal",
            "lender_type": "Regional bank partnership",
        },
    },
    {
        "label": "Sioux City Access Capital",
        "city": "Sioux City",
        "county": "Woodbury",
        "sector": "Community Lending",
        "year": 2025,
        "value": 84,
        "latitude": 42.4963,
        "longitude": -96.4059,
        "description": "Western Iowa lending focused on business retention, trucking services, and community-scale investments.",
        "source_label": "Demo city lending dataset",
        "tags": ["community", "retention", "west-iowa"],
        "custom_numeric_fields": {
            "dollars_lent": 12300000,
            "loans_count": 69,
            "approval_rate": 64,
            "average_loan_size": 178261,
        },
        "custom_categorical_fields": {
            "target_program": "Business retention",
            "lender_type": "Community development lender",
        },
    },
    {
        "label": "Iowa City Growth Lending",
        "city": "Iowa City",
        "county": "Johnson",
        "sector": "Startup Finance",
        "year": 2025,
        "value": 89,
        "latitude": 41.6611,
        "longitude": -91.5302,
        "description": "University-adjacent lending to startups, clinical spinouts, and service firms scaling in Johnson County.",
        "source_label": "Demo city lending dataset",
        "tags": ["startup", "bioscience", "innovation"],
        "custom_numeric_fields": {
            "dollars_lent": 14900000,
            "loans_count": 73,
            "approval_rate": 72,
            "average_loan_size": 204109,
        },
        "custom_categorical_fields": {
            "target_program": "Innovation growth",
            "lender_type": "University-linked fund",
        },
    },
    {
        "label": "Council Bluffs Freight Lending",
        "city": "Council Bluffs",
        "county": "Pottawattamie",
        "sector": "Logistics Finance",
        "year": 2025,
        "value": 86,
        "latitude": 41.2619,
        "longitude": -95.8608,
        "description": "Freight and warehouse financing remains strong due to interstate access and cross-state partnerships.",
        "source_label": "Demo city lending dataset",
        "tags": ["freight", "warehouse", "interstate"],
        "custom_numeric_fields": {
            "dollars_lent": 13400000,
            "loans_count": 71,
            "approval_rate": 67,
            "average_loan_size": 188732,
        },
        "custom_categorical_fields": {
            "target_program": "Freight expansion",
            "lender_type": "Infrastructure lender",
        },
    },
    {
        "label": "Ames Innovation Lending",
        "city": "Ames",
        "county": "Story",
        "sector": "Startup Finance",
        "year": 2025,
        "value": 87,
        "latitude": 42.0308,
        "longitude": -93.6319,
        "description": "Startup and AgTech founders continue drawing flexible capital for commercialization and pilot growth.",
        "source_label": "Demo city lending dataset",
        "tags": ["agtech", "startup", "commercialization"],
        "custom_numeric_fields": {
            "dollars_lent": 12800000,
            "loans_count": 64,
            "approval_rate": 74,
            "average_loan_size": 200000,
        },
        "custom_categorical_fields": {
            "target_program": "Innovation growth",
            "lender_type": "Seed capital network",
        },
    },
    {
        "label": "Waterloo Workforce Lending",
        "city": "Waterloo",
        "county": "Black Hawk",
        "sector": "Workforce Finance",
        "year": 2025,
        "value": 79,
        "latitude": 42.4928,
        "longitude": -92.3426,
        "description": "Capital products support employer-led expansions tied to training and talent retention projects.",
        "source_label": "Demo city lending dataset",
        "tags": ["workforce", "retention", "training"],
        "custom_numeric_fields": {
            "dollars_lent": 9700000,
            "loans_count": 58,
            "approval_rate": 63,
            "average_loan_size": 167241,
        },
        "custom_categorical_fields": {
            "target_program": "Workforce expansion",
            "lender_type": "Regional workforce lender",
        },
    },
    {
        "label": "Dubuque Downtown Loan Hub",
        "city": "Dubuque",
        "county": "Dubuque",
        "sector": "Downtown Revitalization",
        "year": 2025,
        "value": 82,
        "latitude": 42.5006,
        "longitude": -90.6646,
        "description": "Downtown mixed-use, tourism, and small business projects continue to pull financing into the city core.",
        "source_label": "Demo city lending dataset",
        "tags": ["downtown", "tourism", "small-business"],
        "custom_numeric_fields": {
            "dollars_lent": 11100000,
            "loans_count": 60,
            "approval_rate": 70,
            "average_loan_size": 185000,
        },
        "custom_categorical_fields": {
            "target_program": "Downtown revitalization",
            "lender_type": "Main street fund",
        },
    },
    {
        "label": "Mason City Main Street Lending",
        "city": "Mason City",
        "county": "Cerro Gordo",
        "sector": "Community Lending",
        "year": 2024,
        "value": 74,
        "latitude": 43.1536,
        "longitude": -93.2010,
        "description": "Small-dollar business lending is supporting corridor activation and housing-related business services.",
        "source_label": "Demo city lending dataset",
        "tags": ["main-street", "housing", "services"],
        "custom_numeric_fields": {
            "dollars_lent": 7400000,
            "loans_count": 49,
            "approval_rate": 69,
            "average_loan_size": 151020,
        },
        "custom_categorical_fields": {
            "target_program": "Main street recovery",
            "lender_type": "Community loan pool",
        },
    },
    {
        "label": "Marshalltown Recovery Capital",
        "city": "Marshalltown",
        "county": "Marshall",
        "sector": "Community Lending",
        "year": 2024,
        "value": 76,
        "latitude": 42.0494,
        "longitude": -92.9070,
        "description": "Recovery-oriented lending supports childcare, services, and employer stability in the local economy.",
        "source_label": "Demo city lending dataset",
        "tags": ["childcare", "recovery", "services"],
        "custom_numeric_fields": {
            "dollars_lent": 8100000,
            "loans_count": 51,
            "approval_rate": 65,
            "average_loan_size": 158824,
        },
        "custom_categorical_fields": {
            "target_program": "Community recovery",
            "lender_type": "Nonprofit recovery fund",
        },
    },
    {
        "label": "Ottumwa Catalyst Lending",
        "city": "Ottumwa",
        "county": "Wapello",
        "sector": "Industrial Finance",
        "year": 2024,
        "value": 71,
        "latitude": 41.0200,
        "longitude": -92.4149,
        "description": "Capital is moving into redevelopment and industrial reuse projects with moderate but improving volume.",
        "source_label": "Demo city lending dataset",
        "tags": ["industrial", "redevelopment", "reuse"],
        "custom_numeric_fields": {
            "dollars_lent": 6200000,
            "loans_count": 38,
            "approval_rate": 61,
            "average_loan_size": 163158,
        },
        "custom_categorical_fields": {
            "target_program": "Industrial reuse",
            "lender_type": "Regional CDFI",
        },
    },
    {
        "label": "Burlington River Corridor Lending",
        "city": "Burlington",
        "county": "Des Moines",
        "sector": "Commercial Lending",
        "year": 2024,
        "value": 69,
        "latitude": 40.8075,
        "longitude": -91.1129,
        "description": "River corridor lending remains active for business retention and small-scale industrial expansion.",
        "source_label": "Demo city lending dataset",
        "tags": ["river-corridor", "retention", "commercial"],
        "custom_numeric_fields": {
            "dollars_lent": 5800000,
            "loans_count": 34,
            "approval_rate": 60,
            "average_loan_size": 170588,
        },
        "custom_categorical_fields": {
            "target_program": "River corridor business growth",
            "lender_type": "Regional bank partnership",
        },
    },
    {
        "label": "Fort Dodge Growth Capital",
        "city": "Fort Dodge",
        "county": "Webster",
        "sector": "Community Lending",
        "year": 2024,
        "value": 72,
        "latitude": 42.5066,
        "longitude": -94.1908,
        "description": "Flexible capital supports business modernization and broadband-linked growth in north central Iowa.",
        "source_label": "Demo city lending dataset",
        "tags": ["modernization", "broadband", "community"],
        "custom_numeric_fields": {
            "dollars_lent": 6900000,
            "loans_count": 41,
            "approval_rate": 67,
            "average_loan_size": 168293,
        },
        "custom_categorical_fields": {
            "target_program": "Modernization lending",
            "lender_type": "Community loan pool",
        },
    },
    {
        "label": "Muscatine Small Business Lending",
        "city": "Muscatine",
        "county": "Muscatine",
        "sector": "Small Business Lending",
        "year": 2024,
        "value": 73,
        "latitude": 41.4245,
        "longitude": -91.0432,
        "description": "Manufacturing-adjacent suppliers and service firms continue to draw stable lending demand.",
        "source_label": "Demo city lending dataset",
        "tags": ["suppliers", "services", "small-business"],
        "custom_numeric_fields": {
            "dollars_lent": 7100000,
            "loans_count": 43,
            "approval_rate": 66,
            "average_loan_size": 165116,
        },
        "custom_categorical_fields": {
            "target_program": "Supplier growth",
            "lender_type": "Local loan consortium",
        },
    },
    {
        "label": "Clinton Corridor Capital",
        "city": "Clinton",
        "county": "Clinton",
        "sector": "Commercial Lending",
        "year": 2024,
        "value": 68,
        "latitude": 41.8445,
        "longitude": -90.1887,
        "description": "Corridor reinvestment lending remains steady, with selective growth in services and logistics support.",
        "source_label": "Demo city lending dataset",
        "tags": ["corridor", "services", "logistics"],
        "custom_numeric_fields": {
            "dollars_lent": 5400000,
            "loans_count": 32,
            "approval_rate": 58,
            "average_loan_size": 168750,
        },
        "custom_categorical_fields": {
            "target_program": "Corridor renewal",
            "lender_type": "Regional revitalization fund",
        },
    },
    {
        "label": "Pella Expansion Lending",
        "city": "Pella",
        "county": "Marion",
        "sector": "Manufacturing Finance",
        "year": 2025,
        "value": 83,
        "latitude": 41.4081,
        "longitude": -92.9163,
        "description": "Business expansion lending remains strong among advanced manufacturers and supplier networks.",
        "source_label": "Demo city lending dataset",
        "tags": ["expansion", "manufacturing", "supplier"],
        "custom_numeric_fields": {
            "dollars_lent": 10200000,
            "loans_count": 47,
            "approval_rate": 73,
            "average_loan_size": 217021,
        },
        "custom_categorical_fields": {
            "target_program": "Business expansion",
            "lender_type": "Manufacturing growth fund",
        },
    },
    {
        "label": "Newton Reinvestment Lending",
        "city": "Newton",
        "county": "Jasper",
        "sector": "Industrial Finance",
        "year": 2024,
        "value": 75,
        "latitude": 41.6990,
        "longitude": -93.0470,
        "description": "Industrial site reuse and employer attraction efforts are matched by moderate loan activity.",
        "source_label": "Demo city lending dataset",
        "tags": ["reinvestment", "industrial", "sites"],
        "custom_numeric_fields": {
            "dollars_lent": 7900000,
            "loans_count": 39,
            "approval_rate": 64,
            "average_loan_size": 202564,
        },
        "custom_categorical_fields": {
            "target_program": "Industrial reuse",
            "lender_type": "Regional CDFI",
        },
    },
    {
        "label": "Decorah Main Street Lending",
        "city": "Decorah",
        "county": "Winneshiek",
        "sector": "Downtown Revitalization",
        "year": 2024,
        "value": 70,
        "latitude": 43.3033,
        "longitude": -91.7857,
        "description": "Smaller but healthy lending volume supports tourism, downtown commerce, and local entrepreneurship.",
        "source_label": "Demo city lending dataset",
        "tags": ["tourism", "downtown", "entrepreneurship"],
        "custom_numeric_fields": {
            "dollars_lent": 4900000,
            "loans_count": 31,
            "approval_rate": 72,
            "average_loan_size": 158065,
        },
        "custom_categorical_fields": {
            "target_program": "Main street entrepreneurship",
            "lender_type": "Community loan pool",
        },
    },
    {
        "label": "Spencer Regional Lending",
        "city": "Spencer",
        "county": "Clay",
        "sector": "Community Lending",
        "year": 2024,
        "value": 67,
        "latitude": 43.1414,
        "longitude": -95.1444,
        "description": "Northwest Iowa lending is smaller in volume but steady for local business continuity and services.",
        "source_label": "Demo city lending dataset",
        "tags": ["northwest", "continuity", "services"],
        "custom_numeric_fields": {
            "dollars_lent": 4300000,
            "loans_count": 28,
            "approval_rate": 62,
            "average_loan_size": 153571,
        },
        "custom_categorical_fields": {
            "target_program": "Rural business continuity",
            "lender_type": "Community lender",
        },
    },
    {
        "label": "Carroll Ag Lending Pool",
        "city": "Carroll",
        "county": "Carroll",
        "sector": "Ag Finance",
        "year": 2024,
        "value": 72,
        "latitude": 42.0650,
        "longitude": -94.8669,
        "description": "Capital is flowing into ag-linked businesses, light manufacturing, and rural service providers.",
        "source_label": "Demo city lending dataset",
        "tags": ["ag", "rural", "services"],
        "custom_numeric_fields": {
            "dollars_lent": 6600000,
            "loans_count": 37,
            "approval_rate": 70,
            "average_loan_size": 178378,
        },
        "custom_categorical_fields": {
            "target_program": "Ag-linked business growth",
            "lender_type": "Rural lending network",
        },
    },
    {
        "label": "Boone Workforce Loan Fund",
        "city": "Boone",
        "county": "Boone",
        "sector": "Workforce Finance",
        "year": 2024,
        "value": 71,
        "latitude": 42.0597,
        "longitude": -93.8802,
        "description": "Workforce and service-sector lending continues to support smaller market employers.",
        "source_label": "Demo city lending dataset",
        "tags": ["workforce", "services", "small-market"],
        "custom_numeric_fields": {
            "dollars_lent": 6100000,
            "loans_count": 35,
            "approval_rate": 65,
            "average_loan_size": 174286,
        },
        "custom_categorical_fields": {
            "target_program": "Workforce support",
            "lender_type": "Community loan pool",
        },
    },
    {
        "label": "Waverly Community Lending",
        "city": "Waverly",
        "county": "Bremer",
        "sector": "Community Lending",
        "year": 2024,
        "value": 66,
        "latitude": 42.7258,
        "longitude": -92.4755,
        "description": "Steady but smaller volume lending supports local ownership transitions and service-based firms.",
        "source_label": "Demo city lending dataset",
        "tags": ["ownership", "services", "community"],
        "custom_numeric_fields": {
            "dollars_lent": 4100000,
            "loans_count": 27,
            "approval_rate": 71,
            "average_loan_size": 151852,
        },
        "custom_categorical_fields": {
            "target_program": "Local ownership transition",
            "lender_type": "Community loan pool",
        },
    },
    {
        "label": "Storm Lake Opportunity Lending",
        "city": "Storm Lake",
        "county": "Buena Vista",
        "sector": "Community Lending",
        "year": 2024,
        "value": 65,
        "latitude": 42.6411,
        "longitude": -95.2097,
        "description": "Multicultural business formation and service-sector lending continue to build gradual momentum.",
        "source_label": "Demo city lending dataset",
        "tags": ["multicultural", "formation", "services"],
        "custom_numeric_fields": {
            "dollars_lent": 3900000,
            "loans_count": 26,
            "approval_rate": 69,
            "average_loan_size": 150000,
        },
        "custom_categorical_fields": {
            "target_program": "Entrepreneurship access",
            "lender_type": "Inclusive capital network",
        },
    },
    {
        "label": "Bettendorf Professional Lending",
        "city": "Bettendorf",
        "county": "Scott",
        "sector": "Commercial Lending",
        "year": 2025,
        "value": 81,
        "latitude": 41.5250,
        "longitude": -90.5151,
        "description": "Professional services and regional office growth are keeping lending demand strong on the eastern metro edge.",
        "source_label": "Demo city lending dataset",
        "tags": ["professional", "office", "east-iowa"],
        "custom_numeric_fields": {
            "dollars_lent": 9800000,
            "loans_count": 52,
            "approval_rate": 70,
            "average_loan_size": 188462,
        },
        "custom_categorical_fields": {
            "target_program": "Professional services growth",
            "lender_type": "Regional bank partnership",
        },
    },
    {
        "label": "West Des Moines Capital Access",
        "city": "West Des Moines",
        "county": "Dallas",
        "sector": "Commercial Lending",
        "year": 2025,
        "value": 90,
        "latitude": 41.5772,
        "longitude": -93.7113,
        "description": "Corporate services, mixed-use projects, and growth-stage firms continue drawing large loan volume west of the capital.",
        "source_label": "Demo city lending dataset",
        "tags": ["mixed-use", "growth-stage", "capital"],
        "custom_numeric_fields": {
            "dollars_lent": 20100000,
            "loans_count": 101,
            "approval_rate": 73,
            "average_loan_size": 199010,
        },
        "custom_categorical_fields": {
            "target_program": "Growth-stage business lending",
            "lender_type": "Regional growth lender",
        },
    },
]

DEMO_DATASETS = [
    {
        "dataset_id": DEMO_DATASET_ID,
        "name": DEMO_DATASET_NAME,
        "description": "Demo Iowa economic development signal dataset with point-based heat spots.",
        "default_color_field": "value",
        "default_size_field": "value",
        "point_seed": DEMO_POINT_SEED,
    },
    {
        "dataset_id": LENDING_DEMO_DATASET_ID,
        "name": LENDING_DEMO_DATASET_NAME,
        "description": "Sample dataset showing money lent to Iowa cities, including loan counts, approval rates, and program focus.",
        "default_color_field": "dollars_lent",
        "default_size_field": "loans_count",
        "point_seed": LENDING_DEMO_POINT_SEED,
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
    custom_fields: List[str] = []
    custom_numeric_fields: List[str] = []
    custom_categorical_fields: List[str] = []
    visual_numeric_fields: List[str] = []
    default_color_field: str = "value"
    default_size_field: str = "value"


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
    custom_fields: Dict[str, Any] = Field(default_factory=dict)
    custom_numeric_fields: Dict[str, float] = Field(default_factory=dict)
    custom_categorical_fields: Dict[str, str] = Field(default_factory=dict)


class NumericRange(BaseModel):
    min: float
    max: float


class FilterOptions(BaseModel):
    sectors: List[str]
    years: List[int]
    counties: List[str]
    visual_numeric_fields: List[str]
    numeric_field_ranges: Dict[str, NumericRange]
    custom_categorical_fields: Dict[str, List[str]]
    custom_numeric_fields: Dict[str, NumericRange]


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


class SetupCheckItem(BaseModel):
    key: str
    label: str
    status: str
    detail: str


class SetupCheckResponse(BaseModel):
    overall_status: str
    checks: List[SetupCheckItem]
    api_base_hint: str
    recommended_architecture: str
    export_package_path: str


class ExportPackageResponse(BaseModel):
    package_name: str
    generated_at: str
    recommended_architecture: str
    required_env: Dict[str, List[str]]
    included_files: List[str]
    startup_commands: Dict[str, str]
    notes: List[str]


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
        if isinstance(value, str):
            value = value.replace(",", "").replace("$", "").replace("%", "").strip()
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


def clean_custom_numeric_fields(values: Optional[dict]) -> Dict[str, float]:
    cleaned: Dict[str, float] = {}
    for key, value in (values or {}).items():
        numeric_value = clean_float(value, None)
        if numeric_value is not None:
            cleaned[key] = round(numeric_value, 2)
    return cleaned


def clean_custom_categorical_fields(values: Optional[dict]) -> Dict[str, str]:
    cleaned: Dict[str, str] = {}
    for key, value in (values or {}).items():
        text_value = clean_text(value)
        if text_value:
            cleaned[key] = text_value
    return cleaned


def parse_json_query_dict(raw_value: Optional[str], label: str) -> Dict[str, Any]:
    if not raw_value:
        return {}
    try:
        parsed = json.loads(raw_value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"{label} must be valid JSON") from exc
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=400, detail=f"{label} must be a JSON object")
    return parsed


def classify_custom_columns(dataframe: pd.DataFrame, custom_columns: List[str]) -> tuple[List[str], List[str]]:
    numeric_columns: List[str] = []
    categorical_columns: List[str] = []

    for column in custom_columns:
        series = dataframe[column].dropna()
        if series.empty:
            categorical_columns.append(column)
            continue
        cleaned_series = series.astype(str).str.replace(",", "", regex=False).str.replace(r"[$%]", "", regex=True).str.strip()
        converted = pd.to_numeric(cleaned_series, errors="coerce")
        numeric_ratio = converted.notna().sum() / len(cleaned_series)
        if converted.notna().sum() > 0 and numeric_ratio >= 0.5:
            numeric_columns.append(column)
        else:
            categorical_columns.append(column)
    return sorted(numeric_columns), sorted(categorical_columns)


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
    default_color_field: str = "value",
    default_size_field: str = "value",
) -> dict:
    sectors = sorted({point["sector"] for point in points})
    years = sorted({point["year"] for point in points})
    custom_numeric_fields = sorted(
        {key for point in points for key in point.get("custom_numeric_fields", {}).keys()}
    )
    custom_categorical_fields = sorted(
        {key for point in points for key in point.get("custom_categorical_fields", {}).keys()}
    )
    visual_numeric_fields = ["value", *custom_numeric_fields]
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
        "custom_fields": sorted({*custom_numeric_fields, *custom_categorical_fields}),
        "custom_numeric_fields": custom_numeric_fields,
        "custom_categorical_fields": custom_categorical_fields,
        "visual_numeric_fields": visual_numeric_fields,
        "default_color_field": default_color_field if default_color_field in visual_numeric_fields else "value",
        "default_size_field": default_size_field if default_size_field in visual_numeric_fields else "value",
    }


def build_point_record(
    raw: dict,
    dataset_id: str,
    dataset_name: str,
    source_type: str,
    uploaded_at: str,
    custom_numeric_fields: Optional[dict] = None,
    custom_categorical_fields: Optional[dict] = None,
) -> dict:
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
    numeric_custom_values = clean_custom_numeric_fields(custom_numeric_fields or raw.get("custom_numeric_fields"))
    categorical_custom_values = clean_custom_categorical_fields(custom_categorical_fields or raw.get("custom_categorical_fields"))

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
        "custom_fields": {**categorical_custom_values, **numeric_custom_values},
        "custom_numeric_fields": numeric_custom_values,
        "custom_categorical_fields": categorical_custom_values,
    }


def build_point_record_from_csv(
    row: dict,
    lat_col: str,
    lon_col: str,
    value_col: str,
    dataset_id: str,
    dataset_name: str,
    uploaded_at: str,
    numeric_custom_columns: List[str],
    categorical_custom_columns: List[str],
) -> Optional[dict]:
    latitude = clean_float(row.get(lat_col), None)
    longitude = clean_float(row.get(lon_col), None)
    value = clean_float(row.get(value_col), None)

    if latitude is None or longitude is None or value is None:
        return None

    custom_numeric_values = {
        column: row.get(column)
        for column in numeric_custom_columns
        if clean_float(row.get(column), None) is not None
    }
    custom_categorical_values = {
        column: row.get(column)
        for column in categorical_custom_columns
        if clean_text(row.get(column))
    }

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
        custom_numeric_fields=custom_numeric_values,
        custom_categorical_fields=custom_categorical_values,
    )

    if not (-97.5 <= record["longitude"] <= -89.0 and 40.0 <= record["latitude"] <= 43.7):
        return None
    return record


def build_filter_options(points: List[dict]) -> FilterOptions:
    custom_categorical_fields: Dict[str, set] = {}
    custom_numeric_values: Dict[str, List[float]] = {}

    for point in points:
        for key, value in point.get("custom_categorical_fields", {}).items():
            custom_categorical_fields.setdefault(key, set()).add(value)
        for key, value in point.get("custom_numeric_fields", {}).items():
            custom_numeric_values.setdefault(key, []).append(value)

    numeric_field_ranges: Dict[str, NumericRange] = {}
    if points:
        base_values = [point["value"] for point in points]
        numeric_field_ranges["value"] = NumericRange(min=min(base_values), max=max(base_values))
    for key, values in custom_numeric_values.items():
        if values:
            numeric_field_ranges[key] = NumericRange(min=min(values), max=max(values))

    return FilterOptions(
        sectors=sorted({point["sector"] for point in points}),
        years=sorted({point["year"] for point in points}),
        counties=sorted({point["county"] for point in points}),
        visual_numeric_fields=["value", *sorted(custom_numeric_values.keys())],
        numeric_field_ranges=numeric_field_ranges,
        custom_categorical_fields={key: sorted(values) for key, values in custom_categorical_fields.items()},
        custom_numeric_fields={key: NumericRange(min=min(values), max=max(values)) for key, values in custom_numeric_values.items() if values},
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
    custom_category_filters: Optional[Dict[str, str]] = None,
    custom_numeric_filters: Optional[Dict[str, Dict[str, float]]] = None,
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
    for field, selected_value in (custom_category_filters or {}).items():
        if selected_value:
            query[f"custom_categorical_fields.{field}"] = selected_value
    for field, bounds in (custom_numeric_filters or {}).items():
        range_query: dict = {}
        minimum = clean_float(bounds.get("min"), None)
        maximum = clean_float(bounds.get("max"), None)
        if minimum is not None:
            range_query["$gte"] = minimum
        if maximum is not None:
            range_query["$lte"] = maximum
        if range_query:
            query[f"custom_numeric_fields.{field}"] = range_query
    if search:
        query["$or"] = [
            {"label": {"$regex": search, "$options": "i"}},
            {"city": {"$regex": search, "$options": "i"}},
            {"county": {"$regex": search, "$options": "i"}},
            {"sector": {"$regex": search, "$options": "i"}},
        ]

    return await db.heatmap_points.find(query, {"_id": 0}).sort("value", -1).to_list(2000)


async def ensure_demo_dataset() -> None:
    for demo_dataset in DEMO_DATASETS:
        dataset_id = demo_dataset["dataset_id"]
        existing_dataset = await db.datasets.find_one({"dataset_id": dataset_id}, {"_id": 0})
        existing_points = await db.heatmap_points.count_documents({"dataset_id": dataset_id})
        uploaded_at = existing_dataset.get("uploaded_at", iso_now()) if existing_dataset else iso_now()
        points = [
            build_point_record(seed, dataset_id, demo_dataset["name"], "demo", uploaded_at)
            for seed in demo_dataset["point_seed"]
        ]
        dataset_doc = build_dataset_doc(
            dataset_id,
            demo_dataset["name"],
            demo_dataset["description"],
            "demo",
            uploaded_at,
            points,
            default_color_field=demo_dataset.get("default_color_field", "value"),
            default_size_field=demo_dataset.get("default_size_field", "value"),
        )
        dataset_doc["uploaded_at"] = uploaded_at
        dataset_doc["last_updated"] = iso_now()

        await db.datasets.update_one(
            {"dataset_id": dataset_id},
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


@api_router.get("/setup/check", response_model=SetupCheckResponse)
async def get_setup_check() -> SetupCheckResponse:
    checks: List[SetupCheckItem] = []

    checks.append(
        SetupCheckItem(
            key="mongo-url",
            label="Backend database URL",
            status="pass" if bool(os.environ.get("MONGO_URL")) else "fail",
            detail="MONGO_URL is configured for MongoDB access." if bool(os.environ.get("MONGO_URL")) else "MONGO_URL is missing.",
        )
    )
    checks.append(
        SetupCheckItem(
            key="db-name",
            label="Backend database name",
            status="pass" if bool(os.environ.get("DB_NAME")) else "fail",
            detail="DB_NAME is configured." if bool(os.environ.get("DB_NAME")) else "DB_NAME is missing.",
        )
    )

    try:
        await db.command("ping")
        mongo_detail = "MongoDB connection responded successfully."
        mongo_status = "pass"
    except Exception as exc:
        mongo_detail = f"MongoDB ping failed: {exc}"
        mongo_status = "fail"
    checks.append(
        SetupCheckItem(
            key="mongo-ping",
            label="Database connection",
            status=mongo_status,
            detail=mongo_detail,
        )
    )

    dataset_count = await db.datasets.count_documents({})
    checks.append(
        SetupCheckItem(
            key="seeded-datasets",
            label="Demo datasets available",
            status="pass" if dataset_count >= 2 else "warn",
            detail=f"Found {dataset_count} dataset(s) in the database.",
        )
    )

    missing_paths = [str(path.relative_to(PROJECT_ROOT)) for path in PORTABILITY_FILE_PATHS if not path.exists()]
    checks.append(
        SetupCheckItem(
            key="portability-files",
            label="Portability handoff files",
            status="pass" if not missing_paths else "fail",
            detail="All handoff files are present." if not missing_paths else f"Missing: {', '.join(missing_paths)}",
        )
    )

    cors_value = os.environ.get("CORS_ORIGINS", "")
    checks.append(
        SetupCheckItem(
            key="cors-origins",
            label="Frontend allowlist",
            status="pass" if bool(cors_value) else "warn",
            detail=f"CORS_ORIGINS is set to: {cors_value or 'not configured'}",
        )
    )

    overall_status = "pass" if all(check.status == "pass" for check in checks) else "warn"

    return SetupCheckResponse(
        overall_status=overall_status,
        checks=checks,
        api_base_hint="Use REACT_APP_API_BASE_URL on the frontend host and point it at this backend domain.",
        recommended_architecture="Frontend on Vercel or another static host, FastAPI backend on a Python host, MongoDB Atlas for the database.",
        export_package_path="/api/setup/export-package",
    )


@api_router.get("/setup/export-package", response_model=ExportPackageResponse)
async def get_export_package() -> ExportPackageResponse:
    included_files = [str(path.relative_to(PROJECT_ROOT)) for path in PORTABILITY_FILE_PATHS if path.exists()]
    return ExportPackageResponse(
        package_name="iowa-heatmap-handoff-package",
        generated_at=iso_now(),
        recommended_architecture="Frontend on Vercel or another static host, FastAPI backend on a Python host, MongoDB Atlas for the database.",
        required_env={
            "frontend": ["REACT_APP_API_BASE_URL"],
            "backend": ["MONGO_URL", "DB_NAME", "CORS_ORIGINS"],
        },
        included_files=included_files,
        startup_commands={
            "frontend_local": "cd frontend && yarn install && yarn start",
            "backend_local": "cd backend && pip install -r requirements.txt && uvicorn server:app --host 0.0.0.0 --port 8001",
            "docker_compose": "docker compose up --build",
        },
        notes=[
            "Set the frontend API base URL to your deployed backend domain before building the frontend.",
            "Update backend CORS_ORIGINS to include your frontend domain.",
            "CSV uploads are processed in memory, so large files may need higher request limits on your backend host.",
        ],
    )


@api_router.get("/heatmap/template")
async def get_csv_template() -> dict:
    return {
        "required_columns": ["latitude", "longitude", "value"],
        "optional_columns": [
            "label",
            "city",
            "county",
            "sector",
            "year",
            "description",
            "source",
            "tags",
            "jobs_supported",
            "project_pipeline",
            "program_focus",
        ],
        "custom_field_support": {
            "numeric_fields_can_control": ["circle size", "circle color", "numeric range filters"],
            "categorical_fields_can_control": ["dropdown filters", "detail panel context", "dataset summaries"],
        },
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
            "jobs_supported": 42,
            "project_pipeline": 7,
            "program_focus": "Industrial retention",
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
    custom_category_filters: Optional[str] = Query(None),
    custom_numeric_filters: Optional[str] = Query(None),
) -> DashboardResponse:
    await ensure_demo_dataset()
    datasets = await get_dataset_documents()
    available_ids = {item["dataset_id"] for item in datasets}
    active_dataset_id = dataset_id or DEMO_DATASET_ID
    if active_dataset_id not in available_ids:
        raise HTTPException(status_code=404, detail="Dataset not found")

    parsed_category_filters = {
        key: clean_text(value)
        for key, value in parse_json_query_dict(custom_category_filters, "custom_category_filters").items()
        if clean_text(value)
    }
    parsed_numeric_filters = {
        key: value
        for key, value in parse_json_query_dict(custom_numeric_filters, "custom_numeric_filters").items()
        if isinstance(value, dict)
    }

    all_points = await get_points_for_dataset(active_dataset_id)
    filtered_points = await get_points_for_dataset(
        active_dataset_id,
        sector,
        year,
        search,
        min_value,
        max_value,
        parsed_category_filters,
        parsed_numeric_filters,
    )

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
    custom_columns = [column for column in dataframe.columns if column not in RESERVED_UPLOAD_COLUMNS]
    numeric_custom_columns, categorical_custom_columns = classify_custom_columns(dataframe, custom_columns)

    rows = dataframe.to_dict(orient="records")
    points = [
        build_point_record_from_csv(
            row,
            lat_col,
            lon_col,
            value_col,
            dataset_id,
            final_name,
            uploaded_at,
            numeric_custom_columns,
            categorical_custom_columns,
        )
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
        default_color_field="value",
        default_size_field="value",
    )

    await db.datasets.insert_one(dict(dataset_doc))
    await db.heatmap_points.insert_many(list(points))
    return DatasetSummary.model_validate(dataset_doc)


app.include_router(api_router)

cors_origins = parse_cors_origins(os.environ.get("CORS_ORIGINS", "*"))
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