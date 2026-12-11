from sqlalchemy import text

from app.core.database import Base, SessionLocal, engine
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog
from app.services.extra_courses import seed_additional_courses
from app.services.industry_catalog import seed_industry_catalog
from app.services.schema import ensure_phase5_schema


def seed() -> None:
    ensure_phase5_schema(engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_assessment(db)
        seed_learning_catalog(db)
        seed_additional_courses(db)
        seed_industry_catalog(db)
    ensure_phase5_schema(engine)
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    print("Database initialized successfully.")


if __name__ == "__main__":
    seed()
