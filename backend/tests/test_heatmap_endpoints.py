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


def test_city_lending_demo_dataset_is_available(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/heatmap/datasets", timeout=20)
    assert response.status_code == 200

    datasets = response.json()
    lending_dataset = next(dataset for dataset in datasets if dataset["dataset_id"] == "demo-iowa-city-lending")
    assert lending_dataset["default_color_field"] == "dollars_lent"
    assert lending_dataset["default_size_field"] == "loans_count"
    assert "dollars_lent" in lending_dataset["custom_numeric_fields"]
    assert "target_program" in lending_dataset["custom_categorical_fields"]
    assert lending_dataset["point_count"] >= 20


def test_lending_bootstrap_returns_city_points_with_lending_custom_fields(api_client, api_base_url):
    response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={"dataset_id": "demo-iowa-city-lending"},
        timeout=20,
    )
    assert response.status_code == 200

    data = response.json()
    assert data["active_dataset_id"] == "demo-iowa-city-lending"
    assert len(data["points"]) >= 20
    assert any("dollars_lent" in point.get("custom_numeric_fields", {}) for point in data["points"])
    assert any("loans_count" in point.get("custom_numeric_fields", {}) for point in data["points"])
    assert any("approval_rate" in point.get("custom_numeric_fields", {}) for point in data["points"])
    assert any("target_program" in point.get("custom_categorical_fields", {}) for point in data["points"])


def test_original_demo_dataset_still_loads_with_value_defaults(api_client, api_base_url):
    datasets_response = api_client.get(f"{api_base_url}/api/heatmap/datasets", timeout=20)
    assert datasets_response.status_code == 200
    datasets = datasets_response.json()

    original_dataset = next(dataset for dataset in datasets if dataset["dataset_id"] == "demo-iowa-opportunities")
    assert original_dataset["default_color_field"] == "value"
    assert original_dataset["default_size_field"] == "value"

    bootstrap_response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={"dataset_id": "demo-iowa-opportunities"},
        timeout=20,
    )
    assert bootstrap_response.status_code == 200
    bootstrap_data = bootstrap_response.json()
    assert bootstrap_data["active_dataset_id"] == "demo-iowa-opportunities"
    assert len(bootstrap_data["points"]) > 0


def test_heatmap_bootstrap_returns_demo_payload(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/heatmap/bootstrap", timeout=20)
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data.get("active_dataset_id"), str)
    assert isinstance(data.get("datasets"), list)
    assert isinstance(data.get("points"), list)
    assert isinstance(data.get("summary"), dict)
    assert isinstance(data.get("filter_options", {}).get("visual_numeric_fields"), list)
    assert "total_points" in data["summary"]
    assert data["summary"]["total_points"] >= 0


def test_heatmap_upload_then_dataset_appears_and_bootstrap_loads(api_client, api_base_url):
    dataset_suffix = uuid.uuid4().hex[:8]
    dataset_name = f"TEST Iowa Upload {dataset_suffix}"
    csv_content = """label,city,county,sector,year,value,latitude,longitude,description,source,tags,jobs_supported,project_pipeline,program_focus
Newton Workforce Site,Newton,Jasper,Manufacturing,2025,78,41.699,-93.047,Workforce expansion signal,Partner survey,workforce|expansion,42,7,Industrial retention
Cedar Valley Logistics,Cedar Falls,Black Hawk,Logistics,2024,82,42.534,-92.445,Freight momentum,Regional brief,freight|distribution,65,11,Freight growth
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
    assert "jobs_supported" in upload_data["custom_numeric_fields"]
    assert "project_pipeline" in upload_data["custom_numeric_fields"]
    assert "program_focus" in upload_data["custom_categorical_fields"]
    assert "jobs_supported" in upload_data["visual_numeric_fields"]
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
    assert bootstrap["points"][0]["custom_numeric_fields"]
    assert bootstrap["points"][0]["custom_categorical_fields"]
    assert "jobs_supported" in bootstrap["filter_options"]["custom_numeric_fields"]
    assert "program_focus" in bootstrap["filter_options"]["custom_categorical_fields"]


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


def test_heatmap_custom_field_filters_work(api_client, api_base_url):
    dataset_suffix = uuid.uuid4().hex[:8]
    dataset_name = f"TEST Iowa Custom Filters {dataset_suffix}"
    csv_content = """label,city,county,sector,year,value,latitude,longitude,description,source,tags,jobs_supported,project_pipeline,program_focus
Marshalltown Employer Surge,Marshalltown,Marshall,Manufacturing,2025,80,42.0494,-92.9070,Employer pipeline is strong,Partner survey,manufacturing|jobs,88,14,Employer expansion
Decorah Community Boost,Decorah,Winneshiek,Community,2024,68,43.3033,-91.7857,Community investment signal,Regional brief,community|rural,24,4,Rural quality of life
"""

    upload_response = api_client.post(
        f"{api_base_url}/api/heatmap/upload",
        files={"file": ("custom_filter_upload.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        data={"dataset_name": dataset_name, "description": "TEST custom filters upload"},
        timeout=30,
    )
    assert upload_response.status_code == 200
    dataset_id = upload_response.json()["dataset_id"]

    response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={
            "dataset_id": dataset_id,
            "custom_category_filters": '{"program_focus":"Employer expansion"}',
            "custom_numeric_filters": '{"jobs_supported":{"min":80,"max":100}}',
        },
        timeout=20,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["summary"]["total_points"] == 1
    assert data["points"][0]["custom_categorical_fields"]["program_focus"] == "Employer expansion"
    assert data["points"][0]["custom_numeric_fields"]["jobs_supported"] == 88


# Missing custom numeric values should not break dataset metadata/filter ranges
def test_heatmap_missing_custom_numeric_value_is_handled_safely(api_client, api_base_url):
    dataset_suffix = uuid.uuid4().hex[:8]
    dataset_name = f"TEST Iowa Missing Size {dataset_suffix}"
    csv_content = """label,city,county,sector,year,value,latitude,longitude,description,source,tags,jobs_supported,project_pipeline,program_focus
Des Moines Missing Size,Des Moines,Polk,Workforce,2025,95,41.5868,-93.6250,Missing numeric custom value,Partner intake,workforce|priority,,12,Capacity building
Cedar Rapids Active,Cedar Rapids,Linn,Logistics,2024,90,41.9779,-91.6656,Has full custom fields,Regional brief,logistics|freight,40,9,Freight growth
Ames Expansion,Ames,Story,AgTech,2025,85,42.0308,-93.6319,Has full custom fields,Partner intake,agtech|innovation,70,15,Innovation pipeline
"""

    upload_response = api_client.post(
        f"{api_base_url}/api/heatmap/upload",
        files={"file": ("missing_custom_numeric.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        data={"dataset_name": dataset_name, "description": "TEST missing custom numeric value"},
        timeout=30,
    )
    assert upload_response.status_code == 200
    upload_data = upload_response.json()
    dataset_id = upload_data["dataset_id"]

    assert "jobs_supported" in upload_data["custom_numeric_fields"]
    assert "jobs_supported" in upload_data["visual_numeric_fields"]

    bootstrap_response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={"dataset_id": dataset_id},
        timeout=20,
    )
    assert bootstrap_response.status_code == 200
    data = bootstrap_response.json()

    assert data["summary"]["total_points"] == 3
    assert "jobs_supported" in data["filter_options"]["custom_numeric_fields"]
    assert data["filter_options"]["custom_numeric_fields"]["jobs_supported"]["min"] == 40
    assert data["filter_options"]["custom_numeric_fields"]["jobs_supported"]["max"] == 70
    assert any("jobs_supported" not in point["custom_numeric_fields"] for point in data["points"])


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
    assert isinstance(detail.get("custom_fields", {}), dict)
