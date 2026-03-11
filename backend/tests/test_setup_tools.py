from pathlib import Path

import requests


def get_api_base_url() -> str:
    for line in Path("/app/frontend/.env").read_text().splitlines():
        if line.startswith("REACT_APP_BACKEND_URL="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("REACT_APP_BACKEND_URL not found")


def test_setup_check_endpoint():
    response = requests.get(f"{get_api_base_url()}/api/setup/check", timeout=20)
    assert response.status_code == 200

    data = response.json()
    assert data["overall_status"] in ["pass", "warn"]
    assert data["export_package_path"] == "/api/setup/export-package"
    assert isinstance(data["checks"], list)
    assert any(item["key"] == "portability-files" for item in data["checks"])


def test_export_package_endpoint():
    response = requests.get(f"{get_api_base_url()}/api/setup/export-package", timeout=20)
    assert response.status_code == 200

    data = response.json()
    assert data["package_name"] == "iowa-heatmap-handoff-package"
    assert "frontend" in data["required_env"]
    assert "backend" in data["required_env"]
    assert "docker compose up --build" == data["startup_commands"]["docker_compose"]
    assert "docker-compose.yml" in data["included_files"]


def test_portability_files_exist_in_repo():
    root = Path("/app")
    required_files = [
        root / "frontend" / "Dockerfile",
        root / "backend" / "Dockerfile",
        root / "docker-compose.yml",
        root / "handoff" / "export-package.json",
        root / "README.md",
    ]
    assert all(path.exists() for path in required_files)