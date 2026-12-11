from sqlalchemy import select
from pydantic import TypeAdapter, ValidationError
from pydantic import EmailStr

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import User, UserProfile
from app.schemas.auth import validate_password_strength


def create_first_admin() -> None:
    settings = get_settings()
    if not settings.seed_admin_email or not settings.seed_admin_password:
        raise SystemExit("Set SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD before provisioning an administrator.")
    try:
        validate_password_strength(settings.seed_admin_password)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    try:
        email = str(TypeAdapter(EmailStr).validate_python(settings.seed_admin_email)).lower()
    except ValidationError as exc:
        raise SystemExit("SEED_ADMIN_EMAIL must be a valid email address.") from exc

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.role == "admin")) is not None:
            raise SystemExit("An administrator already exists; refusing to create or promote another account.")
        if db.scalar(select(User.id).where(User.email == email)) is not None:
            raise SystemExit("The configured email already belongs to an account; no role changes were made.")
        admin = User(
            full_name="Platform Administrator",
            email=email,
            hashed_password=hash_password(settings.seed_admin_password),
            role="admin",
            profile=UserProfile(
                educational_qualification="Administrator",
                learning_interests=["Platform administration"],
                learning_goals="Manage platform resources and learner experience.",
            ),
        )
        db.add(admin)
        db.commit()
    print(f"Administrator account provisioned for {email}.")


if __name__ == "__main__":
    create_first_admin()
