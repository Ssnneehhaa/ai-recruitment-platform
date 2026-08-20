from __future__ import annotations

import asyncio
import json
import shutil
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import (
    APIRouter,
    File,
    Header,
    HTTPException,
    UploadFile,
)

from app.api.auth import require_role
from app.services.autofill import extract_candidate_info
from app.services.candidate_mapper import map_extracted_candidate
from app.services.hybrid_search import HybridSearchEngine
from app.services.jd_extractor import extract_job_description
from app.services.matching_engine import MatchingEngine
from app.services.parser import parse_document
from app.services.reranker import rerank


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/recruiter",
    tags=["Recruiter"],
)


# ============================================================
# AUTH HELPERS
# ============================================================

def _require_employer_or_admin(
    authorization: str | None,
):
    return require_role(
        authorization,
        {
            "employer",
            "admin",
        },
    )


# ============================================================
# CONFIGURATION
# ============================================================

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

MAX_RESUMES_PER_REQUEST = 20

BASE_DIR = Path(
    __file__
).resolve().parents[2]

UPLOAD_DIR = (
    BASE_DIR
    / "uploads"
)

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

DATA_DIR = (
    BASE_DIR
    / "data"
)

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# FILE HELPERS
# ============================================================

async def _save_upload(
    file: UploadFile,
    directory: Path,
) -> tuple[Path, str]:
    """
    Save an uploaded file safely and return its path
    and original filename.
    """

    original_name = (
        file.filename
        or "uploaded_file"
    )

    suffix = Path(
        original_name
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
                f"{original_name} exceeds the "
                "10 MB file limit."
            ),
        )

    file_id = str(
        uuid.uuid4()
    )

    saved_path = (
        directory
        / f"{file_id}{suffix}"
    )

    saved_path.write_bytes(
        content
    )

    return (
        saved_path,
        original_name,
    )


# ============================================================
# CANDIDATE TEXT
# ============================================================

def _candidate_display_text(
    candidate,
) -> str:
    """
    Build a readable candidate representation for
    the reranker.
    """

    parts: list[str] = []

    if candidate.full_name:
        parts.append(
            candidate.full_name
        )

    if candidate.summary:
        parts.append(
            candidate.summary
        )

    if candidate.location:
        parts.append(
            f"Location: {candidate.location}"
        )

    if candidate.skills:
        parts.append(
            "Skills: "
            + ", ".join(
                candidate.skills
            )
        )

    if candidate.education:
        for education in candidate.education:
            text = " ".join(
                part
                for part in (
                    education.degree,
                    education.field,
                    education.institution,
                    education.details,
                )
                if part
            )

            if text:
                parts.append(
                    f"Education: {text}"
                )

    if candidate.experience:
        for experience in candidate.experience:
            text = " ".join(
                part
                for part in (
                    experience.title,
                    experience.company,
                    " ".join(
                        experience.responsibilities
                    ),
                )
                if part
            )

            if text:
                parts.append(
                    f"Experience: {text}"
                )

    if candidate.certifications:
        parts.append(
            "Certifications: "
            + ", ".join(
                candidate.certifications
            )
        )

    if candidate.projects:
        parts.append(
            "Projects: "
            + ", ".join(
                candidate.projects
            )
        )

    return "\n".join(
        parts
    )


# ============================================================
# RESPONSE SERIALIZATION
# ============================================================

def _serialize_results(
    results,
) -> list[dict]:
    output = []

    for item in results:

        result = item.result

        output.append(
            {
                "rank": result.rank,
                "candidate_id": result.candidate_id,

                "candidate_name": (
                    item.candidate.full_name
                ),

                "score": result.final_score,

                "eligible": item.eligible,

                "semantic_score": (
                    result.semantic_score
                ),

                "lexical_score": (
                    result.lexical_score
                ),

                "reranker_score": (
                    result.reranker_score
                ),

                "requirement_score": (
                    result.requirement_score
                ),

                "relevant_experience_years": (
                    result.relevant_experience_years
                ),

                "requirement_checks": [
                    {
                        "requirement": (
                            check.requirement
                        ),

                        "status": (
                            check.status.value
                        ),

                        "candidate_value": (
                            check.candidate_value
                        ),

                        "required_value": (
                            check.required_value
                        ),
                    }
                    for check
                    in result.requirement_checks
                ],

                "missing_requirements": (
                    result.missing_requirements
                ),

                "evidence": [
                    {
                        "text": evidence.text,

                        "source_type": (
                            evidence.source_type
                        ),

                        "page": evidence.page,

                        "section": evidence.section,
                    }
                    for evidence
                    in result.evidence
                ],
            }
        )

    return output


# ============================================================
# REAL RECRUITER RANKING ENDPOINT
# ============================================================

@router.post(
    "/rank-documents"
)
async def rank_uploaded_documents(
    job_file: UploadFile = File(...),
    resumes: list[UploadFile] = File(...),
    authorization: str | None = Header(
        default=None,
    ),
):
    """
    Complete recruiter workflow:

        Authorization
            ↓
        Employer/Admin check
            ↓
        JD file
            ↓
        JD parser
            ↓
        Structured JobDescription

        Resume files
            ↓
        Parser + OCR
            ↓
        Candidate extraction
            ↓
        CandidateProfile

        CandidateProfile + JobDescription
            ↓
        Hybrid retrieval
            ↓
        Reranker
            ↓
        Hard requirements
            ↓
        Experience
            ↓
        Evidence
            ↓
        Ranked results
    """

    # ========================================================
    # AUTHENTICATION
    # ========================================================

    _require_employer_or_admin(
        authorization
    )

    # ========================================================
    # VALIDATION
    # ========================================================

    if not resumes:
        raise HTTPException(
            status_code=400,
            detail="Upload at least one resume.",
        )

    if len(resumes) > MAX_RESUMES_PER_REQUEST:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Maximum "
                f"{MAX_RESUMES_PER_REQUEST} "
                "resumes per ranking request."
            ),
        )

    request_id = str(
        uuid.uuid4()
    )

    request_dir = (
        UPLOAD_DIR
        / "ranking"
        / request_id
    )

    request_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:

        # ----------------------------------------------------
        # SAVE JD
        # ----------------------------------------------------

        jd_path, jd_filename = (
            await _save_upload(
                job_file,
                request_dir,
            )
        )

        jd_suffix = (
            jd_path.suffix.lower()
        )

        # ----------------------------------------------------
        # PARSE JD
        # ----------------------------------------------------

        parsed_jd = parse_document(
            jd_path,
            jd_suffix,
        )

        jd_text = (
            parsed_jd.get(
                "text",
                "",
            )
        ).strip()

        if not jd_text:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Could not extract text "
                    "from the job description."
                ),
            )

        job = extract_job_description(
            jd_text
        )

        job.id = request_id

        # ----------------------------------------------------
        # PROCESS RESUMES
        # ----------------------------------------------------

        candidates = {}

        resume_metadata = []

        for resume_file in resumes:

            (
                resume_path,
                resume_filename,
            ) = await _save_upload(
                resume_file,
                request_dir,
            )

            resume_suffix = (
                resume_path.suffix.lower()
            )

            parsed_resume = parse_document(
                resume_path,
                resume_suffix,
            )

            resume_text = (
                parsed_resume.get(
                    "text",
                    "",
                )
            ).strip()

            if not resume_text:
                continue

            # ----------------------------------------------
            # Deterministic extraction
            # ----------------------------------------------

            extracted = extract_candidate_info(
                resume_text
            )

            # ----------------------------------------------
            # Canonical candidate schema
            # ----------------------------------------------

            candidate = (
                map_extracted_candidate(
                    extracted
                )
            )

            candidate_id = str(
                uuid.uuid4()
            )

            candidate.id = (
                candidate_id
            )

            candidates[
                candidate_id
            ] = candidate

            resume_metadata.append(
                {
                    "candidate_id": (
                        candidate_id
                    ),

                    "filename": (
                        resume_filename
                    ),

                    "path": str(
                        resume_path
                    ),

                    "document_type": (
                        resume_suffix
                    ),
                }
            )

        if not candidates:
            raise HTTPException(
                status_code=422,
                detail=(
                    "No valid candidate information "
                    "could be extracted from the "
                    "uploaded resumes."
                ),
            )

        # ----------------------------------------------------
        # RUN MATCHING ENGINE
        #
        # CPU/model work is moved to a thread so the FastAPI
        # event loop is not blocked.
        # ----------------------------------------------------

        search_db = (
            DATA_DIR
            / f"ranking_{request_id}.db"
        )

        def run_matching():

            hybrid = HybridSearchEngine(
                dimension=1024,
                database_path=search_db,
                semantic_weight=0.65,
                lexical_weight=0.35,
            )

            engine = MatchingEngine(
                hybrid_search=hybrid,
                retrieval_k=50,
                rerank_k=10,
            )

            return engine.rank(
                job=job,
                candidates=candidates,
                top_k=10,
            )

        results = await asyncio.to_thread(
            run_matching
        )

        # ----------------------------------------------------
        # RESPONSE
        # ----------------------------------------------------

        return {
            "status": "success",

            "request_id": request_id,

            "job": {
                "filename": jd_filename,

                "title": job.title,

                "location": job.location,

                "work_mode": (
                    job.work_mode.value
                    if job.work_mode
                    else None
                ),

                "requirements": [
                    {
                        "type": (
                            requirement.type.value
                        ),

                        "name": (
                            requirement.name
                        ),

                        "priority": (
                            requirement.priority.value
                        ),

                        "minimum_years": (
                            requirement.minimum_years
                        ),
                    }
                    for requirement
                    in job.requirements
                ],
            },

            "candidate_count": len(
                candidates
            ),

            "results": _serialize_results(
                results
            ),

            "resumes": resume_metadata,
        }

    finally:

        # ----------------------------------------------------
        # Remove temporary FTS database used for this request.
        #
        # Uploaded resumes remain in local storage for now.
        # ----------------------------------------------------

        temp_search_db = (
            DATA_DIR
            / f"ranking_{request_id}.db"
        )

        for suffix in (
            "",
            "-wal",
            "-shm",
        ):

            temp_file = Path(
                str(temp_search_db)
                + suffix
            )

            if temp_file.exists():

                try:
                    temp_file.unlink()

                except OSError:
                    pass