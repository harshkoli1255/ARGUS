"""FastAPI application factory and lifecycle management."""

import hmac
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from argus import __version__
from argus.api.routes import router
from argus.core.config import Settings, get_settings
from argus.core.database import create_db_engine, init_db, make_session_factory
from argus.providers.gemini_provider import GeminiModelProvider
from argus.providers.local_provider import LocalProjectContextProvider
from argus.repositories.persistence import ProjectRepository
from argus.services.context_service import ProjectContextService
from argus.services.contextual_memory_service import ContextualMemoryService
from argus.services.inspection_service import InspectionService
from argus.services.investigation_service import InvestigationService
from argus.services.observation_service import ObservationService
from argus.services.review_service import ReviewService


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the ARGUS FastAPI application."""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_db_engine(cfg.database_url)
        init_db(engine)
        session_factory = make_session_factory(engine)

        context_provider = LocalProjectContextProvider(cfg.project_data_dir)
        context_service = ProjectContextService(provider=context_provider)
        model_provider = GeminiModelProvider(settings=cfg)
        observation_service = ObservationService(
            settings=cfg,
            session_factory=session_factory,
            context_service=context_service,
        )
        inspection_service = InspectionService(
            session_factory=session_factory,
            context_service=context_service,
            observation_service=observation_service,
        )
        review_service = ReviewService(session_factory=session_factory)
        memory_service = ContextualMemoryService(
            session_factory=session_factory,
            context_service=context_service,
        )
        investigation_service = InvestigationService(
            session_factory=session_factory,
            context_service=context_service,
            observation_service=observation_service,
            inspection_service=inspection_service,
            review_service=review_service,
        )

        # Persist loaded project metadata into SQLite on startup
        with session_factory() as session:
            repo = ProjectRepository(session)
            for project in context_service.list_projects():
                repo.upsert(project)

        app.state.settings = cfg
        app.state.db_engine = engine
        app.state.session_factory = session_factory
        app.state.context_service = context_service
        app.state.model_provider = model_provider
        app.state.observation_service = observation_service
        app.state.inspection_service = inspection_service
        app.state.review_service = review_service
        app.state.memory_service = memory_service
        app.state.investigation_service = investigation_service
        yield
        engine.dispose()

    app = FastAPI(
        title="ARGUS — Adaptive Reasoning and Grounded Understanding System",
        version=__version__,
        lifespan=lifespan,
    )

    mutation_hits: dict[str, deque[float]] = defaultdict(deque)
    gemini_hits: dict[str, deque[float]] = defaultdict(deque)

    @app.middleware("http")
    async def public_demo_protection(request: Request, call_next):
        """Enforce optional demo token and per-IP rate limits on mutation endpoints."""
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/"):
            if cfg.demo_access_token and cfg.demo_access_token.strip():
                provided = request.headers.get("X-ARGUS-Demo-Token", "")
                if not hmac.compare_digest(provided, cfg.demo_access_token.strip()):
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Missing or invalid X-ARGUS-Demo-Token."},
                    )

            forwarded_for = request.headers.get("x-forwarded-for", "")
            client_ip = (
                forwarded_for.split(",")[0].strip()
                if forwarded_for
                else (request.client.host if request.client else "unknown")
            )
            now = time.monotonic()
            window = 60.0

            bucket = mutation_hits[client_ip]
            while bucket and now - bucket[0] > window:
                bucket.popleft()
            if len(bucket) >= cfg.mutation_rate_limit_per_minute:
                return JSONResponse(
                    status_code=429,
                    headers={"Retry-After": "60"},
                    content={"detail": "Rate limit exceeded for mutation requests. Try again shortly."},
                )
            bucket.append(now)

            is_expensive = any(
                seg in request.url.path
                for seg in ("/observations", "/inspections", "/investigations", "/resume", "/counterfactual")
            )
            if is_expensive:
                ai_bucket = gemini_hits[client_ip]
                while ai_bucket and now - ai_bucket[0] > window:
                    ai_bucket.popleft()
                if len(ai_bucket) >= cfg.gemini_rate_limit_per_minute:
                    return JSONResponse(
                        status_code=429,
                        headers={"Retry-After": "60"},
                        content={"detail": "AI verification rate limit exceeded. Please wait a minute."},
                    )
                ai_bucket.append(now)

        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
