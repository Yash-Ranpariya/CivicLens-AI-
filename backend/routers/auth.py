"""Authentication and user management routes."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from backend.config import get_settings
from backend.database import get_db
from backend.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from backend.security import (
    create_access_token,
    get_current_user,
    hash_password,
    rate_limit,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(user_doc: dict[str, Any]) -> UserResponse:
    return UserResponse(
        id=str(user_doc["_id"]),
        email=user_doc["email"],
        full_name=user_doc["full_name"],
        role=user_doc["role"],
        is_active=bool(user_doc.get("is_active", True)),
        created_at=user_doc["created_at"],
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserRegisterRequest,
    db: Database = Depends(get_db),
    _: None = Depends(rate_limit("auth_register", max_requests=20, window_seconds=60)),
) -> TokenResponse:
    """Register a new citizen (or admin with valid ADMIN_INVITE_CODE)."""
    settings = get_settings()
    email = payload.email.lower().strip()

    if payload.role == "admin":
        expected_code = settings.admin_invite_code.strip()
        provided_code = (payload.admin_invite_code or "").strip()
        if not expected_code or not secrets.compare_digest(provided_code, expected_code):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin registration requires a valid ADMIN_INVITE_CODE.",
            )

    now = datetime.now(timezone.utc)
    doc = {
        "email": email,
        "full_name": payload.full_name.strip(),
        "password_hash": hash_password(payload.password),
        "role": payload.role,
        "is_active": True,
        "created_at": now,
    }
    try:
        res = db["users"].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        ) from exc

    doc["_id"] = res.inserted_id
    token, expires_in = create_access_token(
        subject=str(res.inserted_id),
        role=doc["role"],
        extra_claims={"email": email},
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=_serialize_user(doc),
    )


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: UserLoginRequest,
    db: Database = Depends(get_db),
    _: None = Depends(rate_limit("auth_login", max_requests=30, window_seconds=60)),
) -> TokenResponse:
    """Authenticate with email and password and issue a JWT access token."""
    email = payload.email.lower().strip()
    user = db["users"].find_one({"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    token, expires_in = create_access_token(
        subject=str(user["_id"]),
        role=user["role"],
        extra_claims={"email": email},
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=_serialize_user(user),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: dict[str, Any] = Depends(get_current_user)) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return _serialize_user(current_user)


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> UserResponse:
    """Update the currently authenticated user's display name."""
    cleaned = payload.full_name.strip()
    db["users"].update_one({"_id": current_user["_id"]}, {"$set": {"full_name": cleaned}})
    updated = db["users"].find_one({"_id": current_user["_id"]})
    return _serialize_user(updated)
