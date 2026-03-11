import importlib
from pathlib import Path
import sys

import pytest
import requests
from dotenv import dotenv_values


# Portability regression coverage for serverless entrypoint + required support files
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


def test_serverless_entrypoint_imports_fastapi_app():
    sys.path.insert(0, "/app")
    module = importlib.import_module("api.index")
    assert hasattr(module, "app")
    app = module.app
    assert getattr(app, "title", None) == "Iowa Heatmap API"


def test_portability_support_files_exist():
    required_files = [
        Path("/app/frontend/.env.example"),
        Path("/app/backend/.env.example"),
        Path("/app/PORTABILITY.md"),
    ]
    for file_path in required_files:
        assert file_path.exists()
        assert file_path.is_file()


def test_datasets_endpoint_still_returns_seed_datasets(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/heatmap/datasets", timeout=20)
    assert response.status_code == 200

    datasets = response.json()
    ids = {item["dataset_id"] for item in datasets}
    assert "demo-iowa-opportunities" in ids
    assert "demo-iowa-city-lending" in ids


def test_bootstrap_for_original_demo_still_returns_points(api_client, api_base_url):
    response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={"dataset_id": "demo-iowa-opportunities"},
        timeout=20,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["active_dataset_id"] == "demo-iowa-opportunities"
    assert len(payload["points"]) > 0
