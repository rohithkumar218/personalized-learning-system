from contextlib import asynccontextmanager
from datetime import datetime, timezone
from collections.abc import AsyncIterator

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.auth import router as auth_router
from app.api.adaptive import router as adaptive_router
from app.api.assessments import router as assessment_router
from app.api.learning import router as learning_router
from app.api.chat import router as chat_router
from app.api.gamification import router as gamification_router
from app.api.analytics import router as analytics_router
from app.api.feedback import router as feedback_router
from app.api.career import router as career_router
from app.api.admin import router as admin_router
from app.services.career import seed_sample_opportunities
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine, get_db
from app.schemas.common import HealthResponse
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog
from app.services.extra_courses import seed_additional_courses
from app.services.industry_catalog import seed_industry_catalog
from app.services.schema import ensure_phase5_schema
from app.services.gamification import seed_gamification


settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    ensure_phase5_schema(engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_assessment(db)
        seed_learning_catalog(db)
        seed_additional_courses(db)
        seed_industry_catalog(db)
        seed_gamification(db)
        seed_sample_opportunities(db)
    ensure_phase5_schema(engine)
    yield


app = FastAPI(
    title="Personalized Learning System API",
    version="0.1.0",
    description="Backend for adaptive AI-powered learning.",
    lifespan=lifespan,
)

_dev_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
_allowed_origins = list(dict.fromkeys([*settings.cors_origin_list, *_dev_origins]))

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(assessment_router)
app.include_router(adaptive_router)
app.include_router(learning_router)
app.include_router(chat_router)
app.include_router(gamification_router)
app.include_router(analytics_router)
app.include_router(feedback_router)
app.include_router(career_router)
app.include_router(admin_router)


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(
        status="ok",
        database="connected",
        timestamp=datetime.now(timezone.utc),
    )
