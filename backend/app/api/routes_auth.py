"""Authentication, profile, and user management API endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, record_audit_log, require_roles
from app.core.config import get_settings
from app.core.roles import ADMIN_ONLY_ROLES
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_reset_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.database.session import get_db
from app.models import Responder, User, UserProfile
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    ProfileUpdate,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserRoleUpdate,
)
from app.schemas.common import MessageResponse

router = APIRouter(tags=["Authentication"])


def _issue_tokens(user: User) -> TokenResponse:
    settings = get_settings()
    access = create_access_token(str(user.id), user.role)
    refresh = create_refresh_token(str(user.id), user.role)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    exists = db.query(User).filter(
        or_(User.email == payload.email.lower(), User.username == payload.username)
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="Email or username already registered")

    user = User(
        email=payload.email.lower(),
        username=payload.username,
        hashed_password=hash_password(payload.password),
        role=payload.role.value,
        is_active=True,
        is_verified=True,
    )
    user.profile = UserProfile(
        full_name=payload.full_name or payload.username,
        phone=payload.phone,
        department=payload.department,
        badge_number=payload.badge_number,
    )
    db.add(user)
    db.flush()

    if payload.role.value == "emergency_responder":
        db.add(
            Responder(
                user_id=user.id,
                unit_code=f"UNIT-{user.id:03d}",
                unit_type="traffic_unit",
                availability_status="available",
                phone=payload.phone,
            )
        )

    db.commit()
    db.refresh(user)
    record_audit_log(db, "auth.register", "user", user.id, actor_user_id=user.id, request=request)
    return _issue_tokens(user)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    user = db.query(User).filter(
        or_(User.email == ident.lower(), User.username == ident)
    ).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        record_audit_log(db, "auth.login", "user", ident, request=request, status_value="failure")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    user.last_login = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    record_audit_log(db, "auth.login", "user", user.id, actor_user_id=user.id, request=request)
    return _issue_tokens(user)


@router.post("/auth/logout", response_model=MessageResponse)
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record_audit_log(db, "auth.logout", "user", current_user.id, actor_user_id=current_user.id, request=request)
    return MessageResponse(message="Logged out successfully")


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
        user_id = int(decoded["sub"])
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return _issue_tokens(user)


@router.post("/auth/password-reset/request", response_model=MessageResponse)
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user:
        return MessageResponse(message="If the account exists, reset instructions have been issued.")
    raw, hashed = generate_reset_token()
    user.reset_token_hash = hashed
    user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    db.commit()
    # In dev mode, return token notice only via logs/documentation; avoid leaking in production.
    settings = get_settings()
    detail = f"dev_reset_token={raw}" if settings.app_env == "development" else None
    return MessageResponse(message="If the account exists, reset instructions have been issued.", detail=detail)


@router.post("/auth/password-reset/confirm", response_model=MessageResponse)
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    hashed = hash_token(payload.token)
    user = db.query(User).filter(User.reset_token_hash == hashed).first()
    if not user or not user.reset_token_expires_at:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    exp = user.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired")
    user.hashed_password = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    db.commit()
    return MessageResponse(message="Password updated successfully")


@router.get("/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/auth/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if profile is None:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.get("/users", response_model=list[UserOut])
def list_users(
    _: User = Depends(require_roles(ADMIN_ONLY_ROLES)),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.put("/users/{user_id}", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    admin: User = Depends(require_roles(ADMIN_ONLY_ROLES)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.role is not None:
        user.role = payload.role.value
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    record_audit_log(db, "user.update", "user", user.id, actor_user_id=admin.id, details=payload.model_dump(exclude_unset=True))
    return UserOut.model_validate(user)
