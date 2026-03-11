import io
import uuid

import pytest
import requests
from dotenv import dotenv_values


# Heatmap API smoke + integration tests for datasets/bootstrap/upload flows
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


def test_heatmap_datasets_returns_list(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/heatmap/datasets", timeout=20)
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    first = data[0]
    assert isinstance(first.get("dataset_id"), str)
    assert isinstance(first.get("name"), str)
    assert isinstance(first.get("point_count"), int)


def test_heatmap_bootstrap_returns_demo_payload(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/heatmap/bootstrap", timeout=20)
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data.get("active_dataset_id"), str)
    assert isinstance(data.get("datasets"), list)
    assert isinstance(data.get("points"), list)
    assert isinstance(data.get("summary"), dict)
    assert "total_points" in data["summary"]
    assert data["summary"]["total_points"] >= 0


def test_heatmap_upload_then_dataset_appears_and_bootstrap_loads(api_client, api_base_url):
    dataset_suffix = uuid.uuid4().hex[:8]
    dataset_name = f"TEST Iowa Upload {dataset_suffix}"
    csv_content = """label,city,county,sector,year,value,latitude,longitude,description,source,tags
Newton Workforce Site,Newton,Jasper,Manufacturing,2025,78,41.699,-93.047,Workforce expansion signal,Partner survey,workforce|expansion
Cedar Valley Logistics,Cedar Falls,Black Hawk,Logistics,2024,82,42.534,-92.445,Freight momentum,Regional brief,freight|distribution
"""

    response = api_client.post(
        f"{api_base_url}/api/heatmap/upload",
        files={"file": ("test_iowa_upload.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        data={"dataset_name": dataset_name, "description": "TEST uploaded by pytest"},
        timeout=30,
    )
    assert response.status_code == 200
    upload_data = response.json()
    assert upload_data["name"] == dataset_name
    assert upload_data["source_type"] == "upload"
    assert upload_data["point_count"] == 2
    uploaded_dataset_id = upload_data["dataset_id"]

    datasets_response = api_client.get(f"{api_base_url}/api/heatmap/datasets", timeout=20)
    assert datasets_response.status_code == 200
    datasets = datasets_response.json()
    matching = [d for d in datasets if d["dataset_id"] == uploaded_dataset_id]
    assert len(matching) == 1
    assert matching[0]["name"] == dataset_name

    bootstrap_response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={"dataset_id": uploaded_dataset_id},
        timeout=20,
    )
    assert bootstrap_response.status_code == 200
    bootstrap = bootstrap_response.json()
    assert bootstrap["active_dataset_id"] == uploaded_dataset_id
    assert len(bootstrap["points"]) == 2
    assert bootstrap["summary"]["total_points"] == 2


def test_heatmap_filters_work_with_search_year_sector_and_range(api_client, api_base_url):
    # Use demo dataset (stable seed data)
    dataset_id = "demo-iowa-opportunities"
    response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={
            "dataset_id": dataset_id,
            "sector": "Logistics",
            "year": 2024,
            "search": "Council Bluffs",
            "min_value": 80,
            "max_value": 90,
        },
        timeout=20,
    )
    assert response.status_code == 200
    data = response.json()
    points = data["points"]
    assert len(points) >= 1
    first = points[0]
    assert first["sector"] == "Logistics"
    assert first["year"] == 2024
    assert 80 <= first["value"] <= 90


def test_heatmap_point_detail_returns_selected_point(api_client, api_base_url):
    bootstrap_response = api_client.get(f"{api_base_url}/api/heatmap/bootstrap", timeout=20)
    assert bootstrap_response.status_code == 200
    points = bootstrap_response.json().get("points", [])
    assert len(points) > 0

    point_id = points[0]["id"]
    detail_response = api_client.get(f"{api_base_url}/api/heatmap/points/{point_id}", timeout=20)
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["id"] == point_id
    assert isinstance(detail["label"], str)
    assert isinstance(detail["value"], (int, float))
