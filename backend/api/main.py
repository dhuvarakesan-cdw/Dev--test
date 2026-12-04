"""Serve the React build and expose preview-only health."""

__all__ = ["app", "pilot_app"]

import logging
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

_LOGGER = logging.getLogger("uvicorn.error")
_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class _HealthResponse(BaseModel):
    status: Literal["ok"]


def _build_dir() -> Path:
    return _DIST_DIR


def _find_file(
    directory: Path, name: str, *, subdirectory: str = ""
) -> Path | None:
    try:
        root = directory.resolve() / subdirectory
        candidate = (root / name).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return candidate
    except (OSError, RuntimeError, ValueError):
        return None
    return None


def _create_static_app() -> FastAPI:
    static_app = FastAPI(
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
        redirect_slashes=False,
    )

    @static_app.get(
        "/",
        response_class=FileResponse,
        responses={503: {"description": "Frontend build unavailable"}},
    )
    def get_index(
        build_dir: Annotated[Path, Depends(_build_dir)],
    ) -> FileResponse:
        index = _find_file(build_dir, "index.html")
        if index is None:
            _LOGGER.warning(
                "Frontend build unavailable; run `npm ci` and "
                "`npm run build` in frontend/ before opening the app."
            )
            raise HTTPException(status_code=503, detail="Build unavailable")
        return FileResponse(index, media_type="text/html")

    @static_app.get(
        "/assets/{asset_path:path}",
        response_class=FileResponse,
        responses={404: {"description": "Built asset not found"}},
    )
    def get_asset(
        asset_path: str, build_dir: Annotated[Path, Depends(_build_dir)]
    ) -> FileResponse:
        asset = _find_file(build_dir, asset_path, subdirectory="assets")
        if asset is None:
            raise HTTPException(status_code=404, detail="Asset not found")
        return FileResponse(asset)

    return static_app


app = _create_static_app()
pilot_app = _create_static_app()


@app.get("/api/health", response_model=_HealthResponse)
async def health() -> _HealthResponse:
    """Report preview readiness independently of the frontend build."""
    return _HealthResponse(status="ok")
