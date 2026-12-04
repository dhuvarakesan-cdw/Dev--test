"""Exercise the pilot and preview contracts without a server or Vite."""

from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urljoin

import pytest
from backend.api import main
from httpx import ASGITransport, AsyncClient

_ORIGIN = "http://127.0.0.1:8000"


def _expect(actual: object, expected: object) -> None:
    if actual != expected:
        pytest.fail(f"Expected {expected!r}, got {actual!r}", pytrace=False)


@pytest.fixture
def anyio_backend() -> str:
    """Run the in-process requests on asyncio."""
    return "asyncio"


@pytest.fixture
def build_dir(tmp_path: Path) -> Iterator[Path]:
    """Bind both apps to a temporary, initially absent build directory."""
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
async def test_pilot_serves_only_files_in_the_build(build_dir: Path) -> None:
    """Run 0382ccf826ff43ce85afb7aa2f534530, TASK-002, AC-004.

    Check build-relative references, asset media types, and missing files.
    """
    asset_dir = build_dir / "assets" / "nested"
    asset_dir.mkdir(parents=True)
    styles = "body { color: black; }"
    script = "export {};"
    (asset_dir / "app.css").write_text(styles, encoding="utf-8")
    (asset_dir / "app.js").write_text(script, encoding="utf-8")
    style_path = "./assets/nested/app.css"
    script_path = "./assets/nested/app.js"
    index = (
        f'<link rel="stylesheet" href="{style_path}">'
        f'<script type="module" src="{script_path}"></script>'
    )
    (build_dir / "index.html").write_text(index, encoding="utf-8")
    (build_dir.parent / "outside.css").write_text(styles, encoding="utf-8")

    async with AsyncClient(
        transport=ASGITransport(app=main.pilot_app), base_url=_ORIGIN
    ) as pilot:
        entry = await pilot.get("/")
        _expect(entry.status_code, 200)
        _expect(entry.headers["content-type"].split(";", 1)[0], "text/html")
        _expect(entry.text, index)

        stylesheet = await pilot.get(urljoin(str(entry.url), style_path))
        _expect(stylesheet.status_code, 200)
        media_type = stylesheet.headers["content-type"].split(";", 1)[0]
        _expect(media_type, "text/css")
        _expect(stylesheet.text, styles)

        bundle = await pilot.get(urljoin(str(entry.url), script_path))
        _expect(bundle.status_code, 200)
        media_type = bundle.headers["content-type"].split(";", 1)[0]
        if media_type not in {"text/javascript", "application/javascript"}:
            pytest.fail(f"Expected a JavaScript media type, got {media_type}")
        _expect(bundle.text, script)

        for path in ("/assets/nested/outside.css", "/outside.css"):
            missing = await pilot.get(path)
            _expect(missing.status_code, 404)
            _expect(missing.headers["content-type"], "application/json")


@pytest.mark.anyio
async def test_preview_health_and_pilot_boundaries(build_dir: Path) -> None:
    """Run 0382ccf826ff43ce85afb7aa2f534530, TASK-002, AC-004.

    Check build-independent preview health and absent pilot API routes.
    """
    _expect(build_dir.exists(), False)
    async with AsyncClient(
        transport=ASGITransport(app=main.app), base_url=_ORIGIN
    ) as preview:
        health = await preview.get("/api/health")
        _expect(health.status_code, 200)
        _expect(health.headers["content-type"], "application/json")
        _expect(health.json(), {"status": "ok"})
        _expect((await preview.get("/")).status_code, 503)

    async with AsyncClient(
        transport=ASGITransport(app=main.pilot_app), base_url=_ORIGIN
    ) as pilot:
        for path in ("/api/health", "/docs", "/redoc", "/openapi.json"):
            _expect((await pilot.get(path)).status_code, 404)
        for path in ("/api/tasks", "/api/tasks/example", "/tasks"):
            _expect((await pilot.get(path)).status_code, 404)
            _expect((await pilot.post(path)).status_code, 404)
