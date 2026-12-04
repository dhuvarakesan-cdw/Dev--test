"""Test the static and preview routes in process with isolated artifacts."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from backend.api import main
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

_PILOT_ORIGIN = "http://127.0.0.1:8000"


def _expect_equal(actual: object, expected: object) -> None:
    if actual != expected:
        pytest.fail(f"Expected {expected!r}, got {actual!r}", pytrace=False)


@pytest.fixture
def anyio_backend() -> str:
    """Use asyncio for the in-process ASGI requests."""
    return "asyncio"


@pytest.fixture
def build_dir(tmp_path: Path) -> Iterator[Path]:
    """Substitute an isolated artifact directory for both applications."""
    artifact = tmp_path / "frontend" / "dist"

    def get_artifact() -> Path:
        return artifact

    for application in (main.app, main.pilot_app):
        application.dependency_overrides[main._build_dir] = get_artifact
    try:
        yield artifact
    finally:
        for application in (main.app, main.pilot_app):
            application.dependency_overrides.pop(main._build_dir)


@pytest.mark.anyio
async def test_preview_health_without_build(build_dir: Path) -> None:
    """Run 0382ccf826ff43ce85afb7aa2f534530, TASK-001, AC-002.

    Verify health is preview-only and independent of the build.
    """
    _expect_equal(build_dir.exists(), False)
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url=_PILOT_ORIGIN
    ) as preview:
        response = await preview.get("/api/health")
        _expect_equal(response.status_code, 200)
        _expect_equal(response.json(), {"status": "ok"})

    async with AsyncClient(
        transport=ASGITransport(app=main.pilot_app), base_url=_PILOT_ORIGIN
    ) as pilot:
        _expect_equal((await pilot.get("/api/health")).status_code, 404)
        response = await pilot.get("/")
        _expect_equal(response.status_code, 503)
        _expect_equal(response.json(), {"detail": "Build unavailable"})
        _expect_equal((await pilot.get("/assets/app.js")).status_code, 404)


@pytest.mark.anyio
@pytest.mark.parametrize("application", [main.app, main.pilot_app])
async def test_static_routes(application: FastAPI, build_dir: Path) -> None:
    """Run 0382ccf826ff43ce85afb7aa2f534530, TASK-001, AC-002.

    Verify the entry and bundle are served without fallback routes.
    """
    assets = build_dir / "assets"
    assets.mkdir(parents=True)
    index = '<script type="module" src="/assets/app.js"></script>'
    bundle = 'document.title = "Dev Bug Test";'
    (build_dir / "index.html").write_text(index, encoding="utf-8")
    (assets / "app.js").write_text(bundle, encoding="utf-8")

    async with AsyncClient(
        transport=ASGITransport(app=application), base_url=_PILOT_ORIGIN
    ) as client:
        response = await client.get("/")
        _expect_equal(response.status_code, 200)
        media_type = response.headers["content-type"].split(";")[0]
        _expect_equal(media_type, "text/html")
        _expect_equal(response.text, index)

        response = await client.get("/assets/app.js")
        _expect_equal(response.status_code, 200)
        media_type = response.headers["content-type"].split(";")[0]
        if media_type not in {"text/javascript", "application/javascript"}:
            pytest.fail(
                f"Expected a JavaScript media type, got {media_type!r}"
            )
        _expect_equal(response.text, bundle)

        for path in (
            "/assets/",
            "/assets/missing.js",
            "/index.html",
            "/api/tasks",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/unknown",
        ):
            _expect_equal((await client.get(path)).status_code, 404)
