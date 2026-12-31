"""Serves the React app (frontend/, built into app/static/dist)."""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from starlette.staticfiles import StaticFiles

STATIC = Path(__file__).resolve().parents[1] / "static"
DIST = STATIC / "dist"
STATIC.mkdir(exist_ok=True)        # holds only built files, so a fresh copy of the project lacks it
router = APIRouter(include_in_schema=False)

NOT_BUILT = """<!doctype html><meta charset="utf-8"><title>AI Live Interviewer</title>
<body style="font:1rem/1.6 system-ui;max-width:34rem;margin:15vh auto;padding:0 1rem">
<h1>The pages haven't been built yet</h1>
<p>Stop the server and start it with <code>./scripts/run.sh</code>, which builds them first.</p>"""


class BuiltFiles(StaticFiles):
    """Built files have a hash in their name, so a browser may keep them for good."""

    def file_response(self, full_path, *args, **kwargs):
        response = super().file_response(full_path, *args, **kwargs)
        hashed = Path(full_path).parent == DIST / "assets"
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if hashed else "no-cache"
        return response


@router.get("/icon.svg")
@router.get("/favicon.ico")
def icon():
    return FileResponse(DIST / "icon.svg") if (DIST / "icon.svg").is_file() else HTMLResponse("", 404)


@router.get("/{path:path}")
def page(path: str):
    """Every other address is a page, and React decides which one."""
    if path.startswith(("api/", "ws/", "static/")):
        raise HTTPException(404, "Not found")
    index = DIST / "index.html"
    if not index.is_file():
        return HTMLResponse(NOT_BUILT, 503)
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
