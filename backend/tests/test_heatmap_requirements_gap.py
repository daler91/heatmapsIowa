import io
import uuid

import pytest
import requests
from dotenv import dotenv_values


# Requirement regression checks for custom-field fallback behavior
frontend_env = dotenv_values("/app/frontend/.env")
BASE_URL = frontend_env.get("REACT_APP_BACKEND_URL")


@pytest.fixture(scope="session")
def api_base_url():
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL is missing in /app/frontend/.env")
    return BASE_URL.rstrip("/")


@pytest.fixture(scope="session")
def api_client():
    session = requests.Session()
    session.headers.update({"Accept": "application/json"})
    return session


def test_bad_value_in_numeric_custom_field_still_keeps_field_available_for_size(api_client, api_base_url):
    dataset_suffix = uuid.uuid4().hex[:8]
    dataset_name = f"TEST Iowa Bad Numeric Fallback {dataset_suffix}"
    csv_content = """label,city,county,sector,year,value,latitude,longitude,jobs_supported,program_focus
Bad Numeric Row,Des Moines,Polk,Workforce,2025,91,41.5868,-93.6250,bad_data,Capacity building
Good Numeric Row,Cedar Rapids,Linn,Logistics,2024,88,41.9779,-91.6656,44,Freight growth
"""

    upload_response = api_client.post(
        f"{api_base_url}/api/heatmap/upload",
        files={"file": ("bad_numeric_fallback.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        data={"dataset_name": dataset_name, "description": "Requirement regression for bad numeric fallback"},
        timeout=30,
    )
    assert upload_response.status_code == 200
    upload_data = upload_response.json()

    # Requirement expectation: malformed values should fallback per-row,
    # but field should remain available as a numeric visual control.
    assert "jobs_supported" in upload_data["custom_numeric_fields"]
    assert "jobs_supported" in upload_data["visual_numeric_fields"]
