from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

VERSION = "0.1.0"
WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"


def install_web(app: FastAPI, dist: Path) -> None:
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False, response_model=None)
    def web(path: str, request: Request):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        if not (dist / "index.html").is_file():
            return JSONResponse({"detail": "Build the web application first."}, status_code=503)
        requested = (dist / path).resolve()
        if requested.is_relative_to(dist.resolve()) and requested.is_file():
            return FileResponse(requested)
        if "text/html" in request.headers.get("accept", "") or not path:
            return FileResponse(dist / "index.html")
        return JSONResponse({"detail": "Not found"}, status_code=404)


def create_app(dist: Path = WEB_DIST) -> FastAPI:
    app = FastAPI(title="Rehearsal", version=VERSION)

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "asr": "UNAVAILABLE", "version": VERSION}

    install_web(app, dist)
    return app
