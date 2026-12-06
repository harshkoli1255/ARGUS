"""FastAPI application factory and lifecycle management."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
