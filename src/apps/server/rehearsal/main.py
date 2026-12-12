from contextlib import asynccontextmanager, suppress
import asyncio
import logging
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from src.packages.contracts import ContractError, ERROR_HTTP

from .api import router
from .audio import Audio, router as audio_router
from .launch_ticket import LocalLaunch
from .replay import router as replay_router
from .realtime import ControlStreams, router as realtime_router
from .rooms import Rooms
from .security import Credentials, origin_allowed
from .storage import Repository

VERSION = "0.1.0"
WEB_DIST = Path(__file__).resolve().parents[2] / "web" / "dist"
logger = logging.getLogger(__name__)


def experience_flags() -> dict[str, bool]:
    """The public UI configuration contains only these switches, never environment data."""
    disabled = dict.fromkeys(("ENABLE_C_ENHANCED_CONSOLE", "ENABLE_C_REPLAY_STUDIO", "ENABLE_C_COMPARISON"), False)
    selected = {key: os.getenv(key, "").strip().lower() == "true" for key in disabled}
    if "ENABLE_C_REPLAY_STUDIO" not in os.environ:
        selected["ENABLE_C_REPLAY_STUDIO"] = os.getenv("ENABLE_REPLAY_STUDIO", "").strip().lower() == "true"
    if not any(selected.values()):
        return disabled
    try:
        from src.plugins.experience.flags import EnhancementRegistry

        registry = EnhancementRegistry(flags=selected)
        return {key: registry.enabled(key) for key in disabled}
    except Exception:
        logger.warning("Experience module unavailable. Using baseline views.")
        return disabled


def install_web(app: FastAPI, dist: Path) -> None:
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False, response_model=None)
    def web(path: str, request: Request):
        if path == "api" or path.startswith("api/"):
            raise ContractError("NOT_FOUND", "资源不存在")
        if not (dist / "index.html").is_file():
            return JSONResponse({"detail": "Build the web application first."}, status_code=503)
        requested = (dist / path).resolve()
        if requested.is_relative_to(dist.resolve()) and requested.is_file():
            return FileResponse(requested)
        if "text/html" in request.headers.get("accept", "") or not path:
            return FileResponse(dist / "index.html")
        raise ContractError("NOT_FOUND", "资源不存在")


def create_app(dist: Path = WEB_DIST, data_path: Path | None = None,
               *, local_launch: LocalLaunch | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        path = data_path or Path(os.getenv("DATA_DIR", "data")) / "rehearsal.sqlite"
        repo = Repository(path)
        rooms = Rooms(repo)
        rooms.recover()
        app.state.rooms = rooms
        app.state.credentials = Credentials(repo, local_launch)
        app.state.control = ControlStreams(rooms)
        rooms.notify = lambda room, text: app.state.control.ephemeral(room, "schedule.notice", text)
        app.state.audio = Audio(rooms, app.state.control, path.parent)

        def publish(events, state):
            app.state.audio.on_commit(events, state)
            app.state.control.publish(events, state)

        rooms.publish = publish

        async def checkpoint():
            while True:
                await asyncio.sleep(1)
                try:
                    rooms.checkpoint()
                except sqlite3.Error:
                    logger.error("Session checkpoint did not commit; retrying on the next tick")

        ticker = asyncio.create_task(checkpoint())
        try:
            yield
        finally:
            ticker.cancel()
            with suppress(asyncio.CancelledError):
                await ticker
            repo.close()

    app = FastAPI(title="Rehearsal", version=VERSION, lifespan=lifespan)
    flags = experience_flags()

    @app.get("/api/v1/experience/flags")
    def ui_flags() -> dict[str, bool]:
        return flags

    @app.middleware("http")
    async def protect_api(request: Request, call_next):
        if request.url.path.startswith("/api/") and not origin_allowed(request.headers, request.url.scheme):
            return JSONResponse({"code": "FORBIDDEN", "message": "来源不受信任"}, status_code=403)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        else:
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(ContractError)
    async def known_error(request, exc):
        return JSONResponse({"code": exc.code, "message": str(exc)}, status_code=ERROR_HTTP[exc.code])

    @app.exception_handler(HTTPException)
    async def framework_error(request, exc):
        if exc.status_code in {404, 405}:
            return JSONResponse({"code": "NOT_FOUND", "message": "资源不存在"}, status_code=exc.status_code)
        return JSONResponse({"code": "INTERNAL", "message": "请求失败"}, status_code=exc.status_code)

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        audio = getattr(app.state, "audio", None)
        return {"status": "ok", "asr": "READY" if audio and audio.healthy() else "UNAVAILABLE", "version": VERSION}

    app.include_router(router, prefix="/api/v1")
    app.include_router(realtime_router, prefix="/api/v1")
    app.include_router(audio_router, prefix="/api/v1")
    app.include_router(replay_router, prefix="/api/v1")
    install_web(app, dist)
    return app
