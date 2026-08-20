from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# ============================================================
# DEMO USERS
#
# Temporary development authentication.
# We will replace this with database-backed passwords / hashing
# and proper token persistence before production deployment.
# ============================================================

DEMO_USERS = {
    "candidate@example.com": {
        "id": "demo-candidate-001",
        "email": "candidate@example.com",
        "name": "Demo Candidate",
        "role": "candidate",
        "password": "candidate123",
    },
    "employer@example.com": {
        "id": "demo-employer-001",
        "email": "employer@example.com",
        "name": "Demo Employer",
        "role": "employer",
        "password": "employer123",
    },
    "admin@example.com": {
        "id": "demo-admin-001",
        "email": "admin@example.com",
        "name": "Platform Admin",
        "role": "admin",
        "password": "admin123",
    },
}


# ============================================================
# IN-MEMORY SESSIONS
#
# Temporary development implementation.
# Tokens disappear when the backend restarts.
# ============================================================

SESSIONS: dict[str, dict] = {}


# ============================================================
# REQUEST / RESPONSE MODELS
# ============================================================

class LoginRequest(BaseModel):
    email: str
    password: str = Field(
        ...,
        min_length=1,
    )


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str


class LoginResponse(BaseModel):
    status: str
    access_token: str
    token_type: str
    user: UserResponse


# ============================================================
# HELPERS
# ============================================================

def _now() -> datetime:
    return datetime.now(
        timezone.utc
    )


def _create_session(
    user: dict,
) -> tuple[str, datetime]:

    token = secrets.token_urlsafe(
        32
    )

    expires_at = (
        _now()
        + timedelta(
            hours=24
        )
    )

    SESSIONS[token] = {
        "user_id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "expires_at": expires_at,
    }

    return token, expires_at


def _get_session(
    authorization: str | None,
) -> dict:

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    if not authorization.lower().startswith(
        "bearer "
    ):
        raise HTTPException(
            status_code=401,
            detail=(
                "Authorization header must use "
                "Bearer <token>."
            ),
        )

    token = authorization[
        7:
    ].strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Access token is missing.",
        )

    session = SESSIONS.get(
        token
    )

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
        )

    if session["expires_at"] <= _now():
        SESSIONS.pop(
            token,
            None,
        )

        raise HTTPException(
            status_code=401,
            detail="Access token has expired.",
        )

    return session


def require_role(
    authorization: str | None,
    allowed_roles: set[str],
) -> dict:

    session = _get_session(
        authorization
    )

    if session["role"] not in allowed_roles:
        raise HTTPException(
            status_code=403,
            detail=(
                "You do not have permission "
                "to access this resource."
            ),
        )

    return session


# ============================================================
# LOGIN
# ============================================================

@router.post(
    "/login",
    response_model=LoginResponse,
)
def login(
    request: LoginRequest,
):

    email = (
        request.email
        .strip()
        .lower()
    )

    user = DEMO_USERS.get(
        email
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    if not secrets.compare_digest(
        request.password,
        user["password"],
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    token, _ = _create_session(
        user
    )

    return {
        "status": "success",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user["role"],
        },
    }


# ============================================================
# CURRENT USER
# ============================================================

@router.get(
    "/me",
    response_model=UserResponse,
)
def get_current_user(
    authorization: str | None = Header(
        default=None
    ),
):

    session = _get_session(
        authorization
    )

    return {
        "id": session["user_id"],
        "email": session["email"],
        "name": session["name"],
        "role": session["role"],
    }


# ============================================================
# ROLE CHECK ENDPOINTS
# ============================================================

@router.get("/candidate-check")
def candidate_check(
    authorization: str | None = Header(
        default=None
    ),
):
    session = require_role(
        authorization,
        {"candidate"},
    )

    return {
        "status": "success",
        "message": "Candidate access granted.",
        "user": {
            "id": session["user_id"],
            "role": session["role"],
        },
    }


@router.get("/employer-check")
def employer_check(
    authorization: str | None = Header(
        default=None
    ),
):
    session = require_role(
        authorization,
        {"employer"},
    )

    return {
        "status": "success",
        "message": "Employer access granted.",
        "user": {
            "id": session["user_id"],
            "role": session["role"],
        },
    }


@router.get("/admin-check")
def admin_check(
    authorization: str | None = Header(
        default=None
    ),
):
    session = require_role(
        authorization,
        {"admin"},
    )

    return {
        "status": "success",
        "message": "Admin access granted.",
        "user": {
            "id": session["user_id"],
            "role": session["role"],
        },
    }


# ============================================================
# LOGOUT
# ============================================================

@router.post("/logout")
def logout(
    authorization: str | None = Header(
        default=None
    ),
):

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    if not authorization.lower().startswith(
        "bearer "
    ):
        raise HTTPException(
            status_code=401,
            detail=(
                "Authorization header must use "
                "Bearer <token>."
            ),
        )

    token = authorization[
        7:
    ].strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Access token is missing.",
        )

    existed = (
        SESSIONS.pop(
            token,
            None,
        )
        is not None
    )

    return {
        "status": "success",
        "message": (
            "Logged out successfully."
            if existed
            else "Session already ended."
        ),
    }