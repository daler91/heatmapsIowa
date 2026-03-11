from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values


# Setup-check and portability handoff regression tests
frontend_env = dotenv_values("/app/frontend/.env")
BASE_URL = frontend_env.get("REACT_APP_BACKEND_URL")


@pytest.fixture(scope="session")
def api_base_url():
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL missing in /app/frontend/.env")
    return BASE_URL.rstrip("/")


@pytest.fixture(scope="session")
def api_client():
    session = requests.Session()
    session.headers.update({"Accept": "application/json"})
    return session


def test_setup_check_payload_shape(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/setup/check", timeout=20)
    assert response.status_code == 200

    payload = response.json()
    assert payload["overall_status"] in {"pass", "warn", "fail"}
    assert payload["export_package_path"] == "/api/setup/export-package"
    assert isinstance(payload["checks"], list)
    keys = {item["key"] for item in payload["checks"]}
    assert {"mongo-url", "db-name", "mongo-ping", "portability-files"}.issubset(keys)


def test_export_package_payload_shape(api_client, api_base_url):
    response = api_client.get(f"{api_base_url}/api/setup/export-package", timeout=20)
    assert response.status_code == 200

    payload = response.json()
    assert payload["package_name"] == "iowa-heatmap-handoff-package"
    assert payload["startup_commands"]["docker_compose"] == "docker compose up --build"
    assert "REACT_APP_API_BASE_URL" in payload["required_env"]["frontend"]
    assert {"MONGO_URL", "DB_NAME", "CORS_ORIGINS"}.issubset(set(payload["required_env"]["backend"]))


def test_core_dataset_routes_still_work(api_client, api_base_url):
    datasets_response = api_client.get(f"{api_base_url}/api/heatmap/datasets", timeout=20)
    assert datasets_response.status_code == 200
    datasets = datasets_response.json()
    assert len(datasets) >= 2

    bootstrap_response = api_client.get(
        f"{api_base_url}/api/heatmap/bootstrap",
        params={"dataset_id": "demo-iowa-opportunities"},
        timeout=20,
    )
    assert bootstrap_response.status_code == 200
    bootstrap_payload = bootstrap_response.json()
    assert bootstrap_payload["active_dataset_id"] == "demo-iowa-opportunities"
    assert len(bootstrap_payload["points"]) > 0


def test_portability_docs_and_manifest_exist():
    required_files = [
        Path("/app/README.md"),
        Path("/app/PORTABILITY.md"),
        Path("/app/handoff/export-package.json"),
        Path("/app/frontend/.env.example"),
        Path("/app/backend/.env.example"),
    ]
    for file_path in required_files:
        assert file_path.exists()
        assert file_path.is_file()


def test_docker_portability_files_exist():
    required_files = [
        Path("/app/frontend/Dockerfile"),
        Path("/app/frontend/nginx.conf"),
        Path("/app/backend/Dockerfile"),
        Path("/app/docker-compose.yml"),
    ]
    for file_path in required_files:
        assert file_path.exists()
        assert file_path.is_file()


def test_dockerignore_files_exist_for_both_apps():
    # Requested handoff expectation: docker ignore files for frontend and backend
    required_files = [
        Path("/app/frontend/.dockerignore"),
        Path("/app/backend/.dockerignore"),
    ]
    for file_path in required_files:
        assert file_path.exists(), f"Missing docker ignore file: {file_path}"