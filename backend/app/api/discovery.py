from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.services.candidate_discovery import (
    discover_candidates_for_job,
)
from app.db.local_db import get_connection


router = APIRouter(
    prefix="/discovery",
    tags=["Candidate Discovery"],
)


# ============================================================
# RUN DISCOVERY
# ============================================================

@router.post("/jobs/{job_id}/run")
def run_job_discovery(
    job_id: str,
    top_k: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
):
    """
    Run Marketplace AI Discovery for a published job.

    This creates/refreshes candidate_job_matches with:
        source = AI_DISCOVERY
    """

    try:
        result = discover_candidates_for_job(
            job_id=job_id,
            top_k=top_k,
        )

        return {
            "status": "success",
            **result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Candidate discovery failed: {exc}",
        ) from exc


# ============================================================
# GET AI RECOMMENDED CANDIDATES
# ============================================================

@router.get("/jobs/{job_id}/recommended")
def get_recommended_candidates(
    job_id: str,
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
):
    """
    Return the persisted AI Recommended candidate list.

    Only AI_DISCOVERY results are returned here.
    """

    connection = get_connection()

    try:
        # ----------------------------------------------------
        # Verify published job exists
        # ----------------------------------------------------

        job = connection.execute(
            """
            SELECT
                id,
                title,
                company_name
            FROM job_catalog
            WHERE id = ?
              AND published = 1
            """,
            (job_id,),
        ).fetchone()

        if job is None:
            raise HTTPException(
                status_code=404,
                detail="Published job not found.",
            )

        # ----------------------------------------------------
        # Fetch recommended candidates
        # ----------------------------------------------------

        rows = connection.execute(
            """
            SELECT
                m.id,
                m.candidate_id,
                m.job_id,
                m.resume_id,
                m.score,
                m.rank,
                m.eligible,
                m.source,
                m.semantic_score,
                m.lexical_score,
                m.reranker_score,
                m.requirement_score,
                m.relevant_experience_years,
                m.requirement_checks,
                m.missing_requirements,
                m.evidence,

                c.full_name,
                c.location

            FROM candidate_job_matches m

            LEFT JOIN candidate_profiles c
                ON c.id = m.candidate_id

            WHERE m.job_id = ?
              AND m.source = 'AI_DISCOVERY'

            ORDER BY
                m.rank ASC,
                m.score DESC

            LIMIT ?
            """,
            (
                job_id,
                limit,
            ),
        ).fetchall()

        results = []

        for row in rows:
            import json

            results.append(
                {
                    "match_id": row["id"],
                    "rank": row["rank"],
                    "candidate_id": row[
                        "candidate_id"
                    ],
                    "candidate_name": (
                        row["full_name"]
                        or "Unnamed candidate"
                    ),
                    "location": (
                        row["location"]
                        or ""
                    ),
                    "job_id": row["job_id"],
                    "resume_id": row[
                        "resume_id"
                    ],
                    "score": row["score"],
                    "eligible": bool(
                        row["eligible"]
                    ),
                    "source": row["source"],
                    "semantic_score": (
                        row["semantic_score"]
                    ),
                    "lexical_score": (
                        row["lexical_score"]
                    ),
                    "reranker_score": (
                        row["reranker_score"]
                    ),
                    "requirement_score": (
                        row["requirement_score"]
                    ),
                    "relevant_experience_years": (
                        row[
                            "relevant_experience_years"
                        ]
                    ),
                    "requirement_checks": json.loads(
                        row[
                            "requirement_checks"
                        ]
                        or "[]"
                    ),
                    "missing_requirements": json.loads(
                        row[
                            "missing_requirements"
                        ]
                        or "[]"
                    ),
                    "evidence": json.loads(
                        row["evidence"]
                        or "[]"
                    ),
                }
            )

        return {
            "status": "success",
            "job": {
                "id": job["id"],
                "title": job["title"],
                "company_name": (
                    job["company_name"]
                    or ""
                ),
            },
            "source": "AI_DISCOVERY",
            "count": len(results),
            "results": results,
        }

    finally:
        connection.close()