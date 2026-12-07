"""FastAPI Application Entrypoint for PAY MEX Living Neural Brain & Swarm Orchestrator."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agents.graph_orchestrator import close_checkpointer, init_checkpointer
from app.api.routes import bootstrap_demo_persistence, router as api_router
from app.config import REPO_ROOT, get_settings
from app.security.rate_limit import SecurityAndRateLimitMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    bootstrap_demo_persistence()
    await init_checkpointer()
    yield
    await close_checkpointer()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=settings.promise,
        lifespan=lifespan,
    )

    default_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    cors_origins = list(dict.fromkeys([*default_origins, *settings.allowed_origins]))

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_origin_regex=r"^https://([a-zA-Z0-9-]+\.)*vercel\.app$|^http://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityAndRateLimitMiddleware, max_requests_per_minute=300)
    app.include_router(api_router)

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok", "service": "paymex-neural-brain"}

    # Serve compiled frontend dist if built
    dist_dir: Path = REPO_ROOT / "frontend" / "dist"
    if dist_dir.exists() and (dist_dir / "index.html").exists():
        assets_dir = dist_dir / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            candidate = dist_dir / full_path
            if full_path and candidate.exists() and candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(dist_dir / "index.html"))

    return app


app = create_app()
