from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin, require_csrf, require_student
from app.models.user import User
from app.schemas.career import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationUpdate,
    CareerProfileRead,
    CareerProfileUpdate,
    OpportunityCreate,
    OpportunityRead,
)
from app.services.career import (
    create_application,
    create_opportunity,
    get_career_profile,
    get_opportunity,
    list_applications,
    list_opportunities,
    list_saved,
    save_opportunity,
    unsave_opportunity,
    update_application,
    update_career_profile,
)


router = APIRouter(prefix="/career", tags=["Internships and Career"])


@router.get("/profile", response_model=CareerProfileRead)
def career_profile(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> CareerProfileRead:
    return get_career_profile(db, user)


@router.put("/profile", response_model=CareerProfileRead)
def career_profile_update(
    payload: CareerProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> CareerProfileRead:
    return update_career_profile(db, user, payload)


@router.get("/opportunities", response_model=list[OpportunityRead])
def opportunities(
    search: str | None = None,
    skill: str | None = None,
    location: str | None = None,
    work_mode: str | None = None,
    sort: str = "deadline",
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[OpportunityRead]:
    if sort not in ("deadline", "relevance"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid sort option.")
    return list_opportunities(db, user, search, skill, location, work_mode, sort)


@router.get("/opportunities/{opportunity_id}", response_model=OpportunityRead)
def opportunity_detail(
    opportunity_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> OpportunityRead:
    return get_opportunity(db, user, opportunity_id)


@router.put("/opportunities/{opportunity_id}/save", response_model=OpportunityRead)
def bookmark_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> OpportunityRead:
    return save_opportunity(db, user, opportunity_id)


@router.delete("/opportunities/{opportunity_id}/save", status_code=status.HTTP_204_NO_CONTENT)
def remove_bookmark(
    opportunity_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> Response:
    unsave_opportunity(db, user, opportunity_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/saved", response_model=list[OpportunityRead])
def saved_opportunities(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[OpportunityRead]:
    return list_saved(db, user)


@router.post("/applications", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def create_application_record(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> ApplicationRead:
    return create_application(db, user, payload)


@router.get("/applications", response_model=list[ApplicationRead])
def application_history(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[ApplicationRead]:
    return list_applications(db, user)


@router.patch("/applications/{application_id}", response_model=ApplicationRead)
def application_status_update(
    application_id: int,
    payload: ApplicationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> ApplicationRead:
    return update_application(db, user, application_id, payload)


@router.post("/admin/opportunities", response_model=OpportunityRead, status_code=status.HTTP_201_CREATED)
def admin_create_opportunity(
    payload: OpportunityCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
    __: None = Depends(require_csrf),
) -> OpportunityRead:
    return create_opportunity(db, payload)
