"""Authentication routes: register, login."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.accounting import LoginRequest, RegisterRequest, TokenResponse
from app.services.auth_service import login, register_org_and_owner

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    return register_org_and_owner(
        db=db,
        org_name=payload.org_name,
        country=payload.country,
        currency=payload.currency,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
    )


@router.post("/login", response_model=TokenResponse)
def login_route(payload: LoginRequest, db: Session = Depends(get_db)):
    return login(db=db, email=payload.email, password=payload.password)
