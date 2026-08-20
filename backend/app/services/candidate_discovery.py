from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from app.db.local_db import get_connection
from app.schemas.entities import (
    CandidateProfile,
    JobDescription,
    JobRequirement,
    RequirementPriority,
    RequirementType,
)
from app.services.hybrid_search import HybridSearchEngine
from app.services.matching_engine import MatchingEngine


# ============================================================
# CONFIGURATION
# ============================================================

DISCOVERY_SOURCE = "AI_DISCOVERY"

HYBRID_SEARCH_DIMENSION = 1024
HYBRID_SEARCH_DATABASE = "data/matching_search.db"

SEMANTIC_WEIGHT = 0.65
LEXICAL_WEIGHT = 0.35

RETRIEVAL_K = 50
RERANK_K = 10


# ============================================================
# SHARED HYBRID SEARCH ENGINE
# ============================================================

hybrid_search_engine = HybridSearchEngine(
    dimension=HYBRID_SEARCH_DIMENSION,
    database_path=HYBRID_SEARCH_DATABASE,
    semantic_weight=SEMANTIC_WEIGHT,
    lexical_weight=LEXICAL_WEIGHT,
)


# ============================================================
# HELPERS
# ============================================================

def _now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def _load_json(
    value: Any,
    default: Any,
):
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


def _check_reason(check) -> str | None:
    """
    Current RequirementCheck schema does not necessarily expose
    a 'reason' attribute. Read it defensively.
    """
    return getattr(
        check,
        "reason",
        None,
    )


def _parse_salary(value):
    """
    Convert SQLite salary values such as:
        8-15 LPA
        8 LPA

    into the SalaryRange structure expected by JobDescription.
    """

    if value is None:
        return None

    if isinstance(
        value,
        dict,
    ):
        return value

    text = str(value).strip()

    if not text:
        return None

    normalized = (
        text.upper()
        .replace("₹", "")
        .replace("INR", "")
        .replace("LPA", "")
        .strip()
    )

    normalized = " ".join(
        normalized.split()
    )

    try:
        if "-" in normalized:
            parts = [
                part.strip()
                for part in normalized.split(
                    "-",
                    1,
                )
            ]

            minimum = float(
                parts[0]
            )

            maximum = float(
                parts[1]
            )

            return {
                "min": minimum,
                "max": maximum,
                "currency": "INR",
                "period": "year",
            }

        number = float(
            normalized
        )

        return {
            "min": number,
            "max": number,
            "currency": "INR",
            "period": "year",
        }

    except (
        ValueError,
        TypeError,
    ):
        return None


# ============================================================
# MATCH TABLE
# ============================================================

def _ensure_match_table() -> None:
    connection = get_connection()

    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS candidate_job_matches (
                id TEXT PRIMARY KEY,
                candidate_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                resume_id TEXT,
                score REAL NOT NULL,
                rank INTEGER NOT NULL,
                eligible INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'AI_DISCOVERY',
                semantic_score REAL,
                lexical_score REAL,
                reranker_score REAL,
                requirement_score REAL,
                relevant_experience_years REAL,
                requirement_checks TEXT NOT NULL DEFAULT '[]',
                missing_requirements TEXT NOT NULL DEFAULT '[]',
                evidence TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_candidate_job_matches_job
            ON candidate_job_matches(job_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_candidate_job_matches_candidate
            ON candidate_job_matches(candidate_id)
            """
        )

        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_candidate_job_matches_unique_discovery
            ON candidate_job_matches(
                job_id,
                candidate_id,
                source
            )
            """
        )

        connection.commit()

    finally:
        connection.close()


_ensure_match_table()


# ============================================================
# CANDIDATE PROFILE
# ============================================================

def _candidate_from_row(
    row,
) -> CandidateProfile:
    return CandidateProfile(
        id=row["id"],
        full_name=row["full_name"] or "",
        email=row["email"] or "",
        phone=row["phone"] or "",
        location=row["location"] or "",
        summary=row["summary"] or "",

        skills=_load_json(
            row["skills"],
            [],
        ),

        education=_load_json(
            row["education"],
            [],
        ),

        experience=_load_json(
            row["experience"],
            [],
        ),

        certifications=_load_json(
            row["certifications"],
            [],
        ),

        projects=_load_json(
            row["projects"],
            [],
        ),

        linkedin=row["linkedin"] or None,
        github=row["github"] or None,
        portfolio=row["portfolio"] or None,

        discoverable=bool(
            row["discoverable"]
        ),

        created_at=row[
            "created_at"
        ],

        updated_at=row[
            "updated_at"
        ],
    )


# ============================================================
# RESUME-SPECIFIC CANDIDATE PROFILE
# ============================================================

def _candidate_from_resume_data(
    base_candidate: CandidateProfile,
    parsed_data: dict,
) -> CandidateProfile:
    return CandidateProfile(
        id=base_candidate.id,

        full_name=parsed_data.get(
            "full_name",
            base_candidate.full_name,
        ),

        email=parsed_data.get(
            "email",
            base_candidate.email,
        ),

        phone=parsed_data.get(
            "phone",
            base_candidate.phone,
        ),

        location=parsed_data.get(
            "location",
            base_candidate.location,
        ),

        summary=parsed_data.get(
            "summary",
            base_candidate.summary,
        ),

        skills=parsed_data.get(
            "skills",
            base_candidate.skills,
        ),

        education=parsed_data.get(
            "education",
            base_candidate.education,
        ),

        experience=parsed_data.get(
            "experience",
            base_candidate.experience,
        ),

        certifications=parsed_data.get(
            "certifications",
            base_candidate.certifications,
        ),

        projects=parsed_data.get(
            "projects",
            base_candidate.projects,
        ),

        linkedin=parsed_data.get(
            "linkedin",
            base_candidate.linkedin,
        ),

        github=parsed_data.get(
            "github",
            base_candidate.github,
        ),

        portfolio=parsed_data.get(
            "portfolio",
            base_candidate.portfolio,
        ),

        discoverable=(
            base_candidate.discoverable
        ),

        created_at=(
            base_candidate.created_at
        ),

        updated_at=(
            base_candidate.updated_at
        ),
    )


# ============================================================
# JOB MAPPING
# ============================================================

def _build_job(
    row,
) -> JobDescription:

    raw_requirements = _load_json(
        row["requirements"],
        [],
    )

    requirements: list[
        JobRequirement
    ] = []

    for item in raw_requirements:

        if isinstance(
            item,
            str,
        ):
            requirements.append(
                JobRequirement(
                    type=RequirementType.SKILL,
                    name=item,
                    priority=(
                        RequirementPriority.MUST_HAVE
                    ),
                    value=None,
                    minimum_years=None,
                    synonyms=[],
                )
            )
            continue

        requirement_type = item.get(
            "type",
            "skill",
        )

        priority = item.get(
            "priority",
            "must_have",
        )

        try:
            parsed_type = RequirementType(
                requirement_type
            )
        except ValueError:
            parsed_type = RequirementType.SKILL

        try:
            parsed_priority = (
                RequirementPriority(
                    priority
                )
            )
        except ValueError:
            parsed_priority = (
                RequirementPriority.MUST_HAVE
            )

        requirements.append(
            JobRequirement(
                id=item.get("id"),

                type=parsed_type,

                name=item.get(
                    "name",
                    item.get(
                        "value",
                        "",
                    ),
                ),

                priority=parsed_priority,

                value=item.get(
                    "value"
                ),

                minimum_years=item.get(
                    "minimum_years"
                ),

                synonyms=item.get(
                    "synonyms",
                    [],
                ),
            )
        )

    return JobDescription(
        id=row["id"],

        title=row["title"],

        company_name=(
            row["company_name"]
            or ""
        ),

        domain=row["domain"],

        location=(
            row["location"]
            or ""
        ),

        work_mode=row["work_mode"],

        employment_type=row[
            "employment_type"
        ],

        salary=_parse_salary(
            row["salary"]
        ),

        responsibilities=_load_json(
            row["responsibilities"],
            [],
        ),

        requirements=requirements,

        preferred_requirements=_load_json(
            row["preferred_requirements"],
            [],
        ),

        description=(
            row["description"]
            or ""
        ),

        created_at=row[
            "created_at"
        ],

        updated_at=row[
            "updated_at"
        ],
    )


# ============================================================
# DISCOVERABLE CANDIDATES
# ============================================================

def _load_discoverable_candidates():
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT *
            FROM candidate_profiles
            WHERE discoverable = 1
            """
        ).fetchall()

        candidates = {}

        for row in rows:
            candidate = _candidate_from_row(
                row
            )

            candidates[
                candidate.id
            ] = candidate

        return candidates

    finally:
        connection.close()


# ============================================================
# ACTIVE RESUMES
# ============================================================

def _get_active_resumes(
    candidate_id: str,
):
    connection = get_connection()

    try:
        rows = connection.execute(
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
              AND active = 1
            ORDER BY version DESC
            """,
            (candidate_id,),
        ).fetchall()

        return rows

    finally:
        connection.close()


# ============================================================
# SCORE ONE RESUME
# ============================================================

def _score_one_resume(
    engine: MatchingEngine,
    job: JobDescription,
    base_candidate: CandidateProfile,
    resume_row,
):
    parsed_data = _load_json(
        resume_row["parsed_data"],
        None,
    )

    if not isinstance(
        parsed_data,
        dict,
    ):
        return None

    resume_candidate = (
        _candidate_from_resume_data(
            base_candidate,
            parsed_data,
        )
    )

    ranked = engine.rank(
        job=job,
        candidates={
            resume_candidate.id:
            resume_candidate
        },
        top_k=1,
    )

    if not ranked:
        return None

    item = ranked[0]

    return {
        "candidate": resume_candidate,
        "resume": resume_row,
        "item": item,
        "result": item.result,
        "eligible": bool(
            item.eligible
        ),
    }


# ============================================================
# BEST RESUME FOR CANDIDATE
# ============================================================

def _find_best_resume(
    engine: MatchingEngine,
    job: JobDescription,
    candidate: CandidateProfile,
):
    resumes = _get_active_resumes(
        candidate.id
    )

    if not resumes:
        return None

    best = None

    for resume in resumes:

        scored = _score_one_resume(
            engine=engine,
            job=job,
            base_candidate=candidate,
            resume_row=resume,
        )

        if scored is None:
            continue

        if (
            best is None
            or scored["result"].final_score
            > best["result"].final_score
        ):
            best = scored

    return best


# ============================================================
# SERIALIZE REQUIREMENT CHECK
# ============================================================

def _serialize_requirement_check(
    check,
):
    return {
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

        # Current RequirementCheck may not have reason.
        "reason": _check_reason(
            check
        ),
    }


# ============================================================
# SERIALIZE EVIDENCE
# ============================================================

def _serialize_evidence(
    evidence_item,
):
    return {
        "text": evidence_item.text,
        "source_type": (
            evidence_item.source_type
        ),
        "page": evidence_item.page,
        "section": (
            evidence_item.section
        ),
    }


# ============================================================
# SAVE DISCOVERY RESULTS
# ============================================================

def _save_match_results(
    job_id: str,
    results,
):
    connection = get_connection()

    try:

        connection.execute(
            """
            DELETE FROM candidate_job_matches
            WHERE job_id = ?
              AND source = ?
            """,
            (
                job_id,
                DISCOVERY_SOURCE,
            ),
        )

        now = _now()

        for item in results:

            result = item[
                "result"
            ]

            requirement_checks = [
                _serialize_requirement_check(
                    check
                )
                for check
                in result.requirement_checks
            ]

            evidence = [
                _serialize_evidence(
                    evidence_item
                )
                for evidence_item
                in result.evidence
            ]

            connection.execute(
                """
                INSERT INTO candidate_job_matches (
                    id,
                    candidate_id,
                    job_id,
                    resume_id,
                    score,
                    rank,
                    eligible,
                    source,
                    semantic_score,
                    lexical_score,
                    reranker_score,
                    requirement_score,
                    relevant_experience_years,
                    requirement_checks,
                    missing_requirements,
                    evidence,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    str(
                        uuid.uuid4()
                    ),

                    item[
                        "candidate"
                    ].id,

                    job_id,

                    (
                        item["resume"]["id"]
                        if item["resume"]
                        is not None
                        else None
                    ),

                    result.final_score,

                    item["rank"],

                    (
                        1
                        if item["eligible"]
                        else 0
                    ),

                    DISCOVERY_SOURCE,

                    result.semantic_score,

                    result.lexical_score,

                    result.reranker_score,

                    result.requirement_score,

                    result.relevant_experience_years,

                    json.dumps(
                        requirement_checks
                    ),

                    json.dumps(
                        result.missing_requirements
                    ),

                    json.dumps(
                        evidence
                    ),

                    now,

                    now,
                ),
            )

        connection.commit()

    finally:
        connection.close()


# ============================================================
# MAIN DISCOVERY
# ============================================================

def discover_candidates_for_job(
    job_id: str,
    top_k: int = 20,
):
    """
    Marketplace AI Discovery:

        Published Job
              ↓
        Discoverable Candidates
              ↓
        All Active Resumes
              ↓
        Resume-specific Matching
              ↓
        Best Resume per Candidate
              ↓
        Global Ranking
              ↓
        AI Recommended
    """

    connection = get_connection()

    try:
        job_row = connection.execute(
            """
            SELECT *
            FROM job_catalog
            WHERE id = ?
              AND published = 1
            """,
            (job_id,),
        ).fetchone()

    finally:
        connection.close()

    if job_row is None:
        raise ValueError(
            "Published job not found."
        )

    job = _build_job(
        job_row
    )

    candidates = (
        _load_discoverable_candidates()
    )

    if not candidates:
        return {
            "job_id": job_id,
            "source": DISCOVERY_SOURCE,
            "count": 0,
            "results": [],
        }

    engine = MatchingEngine(
        hybrid_search=hybrid_search_engine,
        retrieval_k=RETRIEVAL_K,
        rerank_k=RERANK_K,
    )

    candidate_results = []

    for candidate in candidates.values():

        best = _find_best_resume(
            engine=engine,
            job=job,
            candidate=candidate,
        )

        if best is None:
            continue

        candidate_results.append(
            best
        )

    candidate_results.sort(
        key=lambda item: (
            item["result"].final_score
        ),
        reverse=True,
    )

    candidate_results = (
        candidate_results[:top_k]
    )

    for rank, item in enumerate(
        candidate_results,
        start=1,
    ):
        item["rank"] = rank

    _save_match_results(
        job_id=job_id,
        results=candidate_results,
    )

    output = []

    for item in candidate_results:

        candidate = item[
            "candidate"
        ]

        resume = item[
            "resume"
        ]

        result = item[
            "result"
        ]

        output.append(
            {
                "rank": item[
                    "rank"
                ],

                "candidate_id": (
                    candidate.id
                ),

                "candidate_name": (
                    candidate.full_name
                ),

                "location": (
                    candidate.location
                ),

                "score": (
                    result.final_score
                ),

                "eligible": (
                    item["eligible"]
                ),

                "source": (
                    DISCOVERY_SOURCE
                ),

                "resume_id": (
                    resume["id"]
                    if resume
                    else None
                ),

                "resume_filename": (
                    resume["filename"]
                    if resume
                    else None
                ),

                "resume_version": (
                    resume["version"]
                    if resume
                    else None
                ),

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
                    _serialize_requirement_check(
                        check
                    )
                    for check
                    in result.requirement_checks
                ],

                "missing_requirements": (
                    result.missing_requirements
                ),

                "evidence": [
                    _serialize_evidence(
                        evidence_item
                    )
                    for evidence_item
                    in result.evidence
                ],
            }
        )

    return {
        "job_id": job_id,
        "source": DISCOVERY_SOURCE,
        "count": len(output),
        "results": output,
    }