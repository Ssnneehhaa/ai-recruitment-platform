from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    File,
    Header,
    HTTPException,
    UploadFile,
)
from pydantic import BaseModel, Field

from app.db.local_db import get_connection
from app.services.autofill import extract_candidate_info
from app.services.candidate_mapper import map_extracted_candidate
from app.services.parser import parse_document
from app.api.auth import require_role


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/candidate",
    tags=["Candidate"],
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = (
    BASE_DIR
    / "uploads"
    / "candidates"
)

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".xlsx",
    ".xls",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
}

MAX_FILE_SIZE = 10 * 1024 * 1024


# ============================================================
# RESUME / PARSER METADATA
# ============================================================

SCHEMA_VERSION = 1

PARSER_VERSION = (
    "local-parser-v1"
)

EMBEDDING_MODEL_VERSION = (
    "Qwen3-Embedding-0.6B"
)


# ============================================================
# REQUEST MODELS
# ============================================================

class CandidateProfileRequest(BaseModel):
    candidate_id: str | None = None

    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    summary: str = ""

    skills: list[str] = Field(
        default_factory=list,
    )

    linkedin: str = ""
    github: str = ""
    portfolio: str = ""


# ============================================================
# AUTH HELPERS
# ============================================================

def _require_candidate(
    authorization: str | None,
    candidate_id: str,
):
    """
    Candidate can access only their own resource.
    Admin can access candidate resources.
    """

    session = require_role(
        authorization,
        {
            "candidate",
            "admin",
        },
    )

    if (
        session["role"] == "candidate"
        and session["user_id"]
        != candidate_id
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "You can only access "
                "your own candidate profile."
            ),
        )

    return session


def _require_candidate_or_admin(
    authorization: str | None,
):
    return require_role(
        authorization,
        {
            "candidate",
            "admin",
        },
    )


def _get_resume_owner(
    resume_id: str,
) -> str | None:

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT candidate_id
            FROM resumes
            WHERE id = ?
            """,
            (resume_id,),
        ).fetchone()

        if row is None:
            return None

        return row["candidate_id"]

    finally:
        connection.close()


def _require_resume_access(
    authorization: str | None,
    resume_id: str,
):
    """
    Verify that the resume exists and that the current
    candidate owns it, or that the current user is admin.
    """

    owner_id = _get_resume_owner(
        resume_id
    )

    if owner_id is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found.",
        )

    return _require_candidate(
        authorization,
        owner_id,
    )


# ============================================================
# GENERAL HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _validate_visibility(
    visibility: str,
) -> str:

    if visibility not in {
        "visible",
        "hidden",
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "visibility must be "
                "'visible' or 'hidden'."
            ),
        )

    return visibility


def _safe_json_load(
    value,
    default,
):
    """
    Safely decode JSON stored in SQLite.
    """

    if value is None:
        return default

    if isinstance(
        value,
        (list, dict),
    ):
        return value

    if not isinstance(
        value,
        str,
    ):
        return default

    value = value.strip()

    if not value:
        return default

    try:
        return json.loads(value)

    except (
        json.JSONDecodeError,
        TypeError,
    ):
        return default


def _ensure_candidate(
    candidate_id: str | None = None,
) -> str:
    """
    Create a candidate record if it does not already exist.

    Uses synchronous sqlite3 because our local database
    layer uses standard sqlite3 connections.
    """

    candidate_id = (
        candidate_id
        or str(uuid.uuid4())
    )

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT id
            FROM candidate_profiles
            WHERE id = ?
            """,
            (candidate_id,),
        )

        existing = cursor.fetchone()

        if existing is None:

            now = _now()

            connection.execute(
                """
                INSERT INTO candidate_profiles (
                    id,
                    full_name,
                    email,
                    phone,
                    location,
                    summary,
                    skills,
                    education,
                    experience,
                    certifications,
                    projects,
                    linkedin,
                    github,
                    portfolio,
                    discoverable,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?, '', '', '', '', '',
                    '[]', '[]', '[]', '[]', '[]',
                    '', '', '', 1, ?, ?
                )
                """,
                (
                    candidate_id,
                    now,
                    now,
                ),
            )

            connection.commit()

    finally:
        connection.close()

    return candidate_id


# ============================================================
# PROFILE
# ============================================================

@router.get("/profile")
def get_candidate_profile(
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    _require_candidate(
        authorization,
        candidate_id,
    )

    _ensure_candidate(
        candidate_id
    )

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM candidate_profiles
            WHERE id = ?
            """,
            (candidate_id,),
        )

        row = cursor.fetchone()

    finally:
        connection.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found.",
        )

    data = dict(row)

    for key in (
        "skills",
        "education",
        "experience",
        "certifications",
        "projects",
    ):
        data[key] = _safe_json_load(
            data.get(key),
            [],
        )

    data["discoverable"] = bool(
        data.get("discoverable")
    )

    return data


@router.post("/profile")
def save_candidate_profile(
    request: CandidateProfileRequest,
    authorization: str | None = Header(
        default=None,
    ),
):

    candidate_id = (
        request.candidate_id
    )

    if not candidate_id:
        raise HTTPException(
            status_code=400,
            detail=(
                "candidate_id is required "
                "for saving a profile."
            ),
        )

    _require_candidate(
        authorization,
        candidate_id,
    )

    _ensure_candidate(
        candidate_id
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE candidate_profiles
            SET
                full_name = ?,
                email = ?,
                phone = ?,
                location = ?,
                summary = ?,
                skills = ?,
                linkedin = ?,
                github = ?,
                portfolio = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                request.full_name,
                request.email,
                request.phone,
                request.location,
                request.summary,
                json.dumps(
                    request.skills
                ),
                request.linkedin,
                request.github,
                request.portfolio,
                _now(),
                candidate_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "candidate_id": candidate_id,
    }


# ============================================================
# DISCOVERABILITY
# ============================================================

@router.patch(
    "/profile/discoverability"
)
def update_discoverability(
    candidate_id: str,
    discoverable: bool,
    authorization: str | None = Header(
        default=None,
    ),
):

    _require_candidate(
        authorization,
        candidate_id,
    )

    _ensure_candidate(
        candidate_id
    )

    connection = get_connection()

    try:

        connection.execute(
            """
            UPDATE candidate_profiles
            SET
                discoverable = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                1 if discoverable else 0,
                _now(),
                candidate_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "candidate_id": candidate_id,
        "discoverable": discoverable,
    }


# ============================================================
# RESUMES — LIST
# ============================================================

@router.get("/resumes")
def get_candidate_resumes(
    candidate_id: str,
    authorization: str | None = Header(
        default=None,
    ),
):

    _require_candidate(
        authorization,
        candidate_id,
    )

    _ensure_candidate(
        candidate_id
    )

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT
                id,
                candidate_id,
                filename,
                file_path,
                document_type,
                version,
                active,
                created_at,
                parsed_text,
                parsed_data,
                domain,
                visibility,
                schema_version,
                parser_version,
                embedding_model_version,
                updated_at
            FROM resumes
            WHERE candidate_id = ?
            ORDER BY version DESC
            """,
            (candidate_id,),
        )

        rows = cursor.fetchall()

    finally:
        connection.close()

    resumes = []

    for row in rows:

        resumes.append(
            {
                "id": row["id"],
                "candidate_id": row[
                    "candidate_id"
                ],
                "filename": row[
                    "filename"
                ],
                "file_path": row[
                    "file_path"
                ],
                "document_type": row[
                    "document_type"
                ],
                "version": row[
                    "version"
                ],
                "active": bool(
                    row["active"]
                ),
                "created_at": row[
                    "created_at"
                ],
                "updated_at": row[
                    "updated_at"
                ],
                "domain": (
                    row["domain"]
                    or "General"
                ),
                "visibility": (
                    row["visibility"]
                    or "visible"
                ),
                "schema_version": (
                    row["schema_version"]
                    or SCHEMA_VERSION
                ),
                "parser_version": (
                    row["parser_version"]
                    or PARSER_VERSION
                ),
                "embedding_model_version": (
                    row[
                        "embedding_model_version"
                    ]
                    or EMBEDDING_MODEL_VERSION
                ),
                "parsed_text": (
                    row["parsed_text"]
                    or ""
                ),
                "parsed_data": _safe_json_load(
                    row["parsed_data"],
                    None,
                ),
            }
        )

    return {
        "candidate_id": candidate_id,
        "count": len(resumes),
        "resumes": resumes,
    }


# ============================================================
# RESUMES — UPLOAD
# ============================================================

@router.post("/resumes")
async def upload_candidate_resume(
    candidate_id: str,
    file: UploadFile = File(...),
    domain: str = "General",
    visibility: str = "visible",
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Upload, parse and store a candidate resume.

    Each resume stores its own:
        parsed text
        parsed structured data
        domain
        visibility
        schema version
        parser version
        embedding model version
        timestamps
    """

    _require_candidate(
        authorization,
        candidate_id,
    )

    visibility = _validate_visibility(
        visibility
    )

    _ensure_candidate(
        candidate_id
    )

    filename = (
        file.filename
        or "resume"
    )

    suffix = Path(
        filename
    ).suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=(
                f"Unsupported file type: {suffix}"
            ),
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=(
                "Maximum upload size is 10 MB."
            ),
        )

    resume_id = str(
        uuid.uuid4()
    )

    candidate_directory = (
        UPLOAD_DIR
        / candidate_id
    )

    candidate_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    saved_path = (
        candidate_directory
        / f"{resume_id}{suffix}"
    )

    saved_path.write_bytes(
        content
    )

    try:

        # ----------------------------------------------------
        # Parse document
        # ----------------------------------------------------

        parsed = parse_document(
            saved_path,
            suffix,
        )

        resume_text = (
            parsed.get(
                "text",
                "",
            )
            .strip()
        )

        if not resume_text:
            raise HTTPException(
                status_code=422,
                detail=(
                    "No text could be extracted "
                    "from the uploaded resume."
                ),
            )

        # ----------------------------------------------------
        # Structured extraction
        # ----------------------------------------------------

        extracted = extract_candidate_info(
            resume_text
        )

        # ----------------------------------------------------
        # Map to canonical profile
        # ----------------------------------------------------

        mapped = map_extracted_candidate(
            extracted
        )

        parsed_profile = (
            mapped.model_dump(
                mode="json"
            )
        )

        # ----------------------------------------------------
        # Store resume
        # ----------------------------------------------------

        connection = get_connection()

        try:

            cursor = connection.execute(
                """
                SELECT
                    COALESCE(
                        MAX(version),
                        0
                    ) AS max_version
                FROM resumes
                WHERE candidate_id = ?
                """,
                (candidate_id,),
            )

            row = cursor.fetchone()

            next_version = (
                int(
                    row["max_version"]
                    or 0
                )
                + 1
            )

            now = _now()

            connection.execute(
                """
                INSERT INTO resumes (
                    id,
                    candidate_id,
                    filename,
                    file_path,
                    document_type,
                    version,
                    active,
                    created_at,
                    parsed_text,
                    parsed_data,
                    domain,
                    visibility,
                    schema_version,
                    parser_version,
                    embedding_model_version,
                    updated_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    resume_id,
                    candidate_id,
                    filename,
                    str(saved_path),
                    suffix,
                    next_version,
                    1,
                    now,

                    # Individual resume text
                    resume_text,

                    # Individual resume structured data
                    json.dumps(
                        parsed_profile
                    ),

                    # Resume domain
                    domain,

                    # Candidate-controlled visibility
                    visibility,

                    # Schema version
                    SCHEMA_VERSION,

                    # Parser version
                    PARSER_VERSION,

                    # Embedding model version
                    EMBEDDING_MODEL_VERSION,

                    # Updated timestamp
                    now,
                ),
            )

            # ------------------------------------------------
            # Update canonical candidate profile
            # ------------------------------------------------

            connection.execute(
                """
                UPDATE candidate_profiles
                SET
                    full_name = ?,
                    email = ?,
                    phone = ?,
                    location = ?,
                    summary = ?,
                    skills = ?,
                    education = ?,
                    experience = ?,
                    certifications = ?,
                    projects = ?,
                    linkedin = ?,
                    github = ?,
                    portfolio = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    mapped.full_name,
                    mapped.email,
                    mapped.phone,
                    mapped.location,
                    mapped.summary,

                    json.dumps(
                        mapped.skills
                    ),

                    json.dumps(
                        [
                            item.model_dump(
                                mode="json"
                            )
                            for item
                            in mapped.education
                        ]
                    ),

                    json.dumps(
                        [
                            item.model_dump(
                                mode="json"
                            )
                            for item
                            in mapped.experience
                        ]
                    ),

                    json.dumps(
                        mapped.certifications
                    ),

                    json.dumps(
                        mapped.projects
                    ),

                    mapped.linkedin
                    or "",

                    mapped.github
                    or "",

                    mapped.portfolio
                    or "",

                    now,
                    candidate_id,
                ),
            )

            connection.commit()

        except Exception:
            connection.rollback()

            if saved_path.exists():
                try:
                    saved_path.unlink()
                except OSError:
                    pass

            raise

        finally:
            connection.close()

    except HTTPException:

        if saved_path.exists():
            try:
                saved_path.unlink()
            except OSError:
                pass

        raise

    except Exception:

        if saved_path.exists():
            try:
                saved_path.unlink()
            except OSError:
                pass

        raise

    return {
        "status": "success",
        "candidate_id": candidate_id,

        "resume": {
            "id": resume_id,
            "filename": filename,
            "domain": domain,
            "visibility": visibility,
            "version": next_version,
            "active": True,

            "parsed_text": resume_text,

            "parsed_data": parsed_profile,

            "parsed_profile": parsed_profile,

            "schema_version": (
                SCHEMA_VERSION
            ),

            "parser_version": (
                PARSER_VERSION
            ),

            "embedding_model_version": (
                EMBEDDING_MODEL_VERSION
            ),

            "parser_metadata": (
                parsed.get(
                    "metadata",
                    {},
                )
            ),

            "created_at": now,
            "updated_at": now,
        },
    }


# ============================================================
# RESUMES — ACTIVE / ARCHIVE
# ============================================================

@router.patch(
    "/resumes/{resume_id}/active"
)
def update_resume_active(
    resume_id: str,
    active: bool,
    authorization: str | None = Header(
        default=None,
    ),
):

    # --------------------------------------------------------
    # Check ownership / admin access
    # --------------------------------------------------------

    _require_resume_access(
        authorization,
        resume_id,
    )

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            SELECT id
            FROM resumes
            WHERE id = ?
            """,
            (resume_id,),
        )

        row = cursor.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Resume not found.",
            )

        connection.execute(
            """
            UPDATE resumes
            SET
                active = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                1 if active else 0,
                _now(),
                resume_id,
            ),
        )

        connection.commit()

    finally:
        connection.close()

    return {
        "status": "success",
        "resume_id": resume_id,
        "active": active,
    }