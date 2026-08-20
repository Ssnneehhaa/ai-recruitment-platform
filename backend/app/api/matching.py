from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.schemas.entities import (
    CandidateProfile,
    JobDescription,
)
from app.services.hybrid_search import HybridSearchEngine
from app.services.matching_engine import MatchingEngine


router = APIRouter(
    prefix="/matching",
    tags=["Matching"],
)


# ============================================================
# REQUEST MODEL
# ============================================================

class RankingRequest(BaseModel):
    job: JobDescription

    candidates: dict[
        str,
        CandidateProfile,
    ]

    top_k: int = Field(
        default=10,
        ge=1,
        le=100,
    )


# ============================================================
# LOCAL ENGINE
# ============================================================

# Qwen3-Embedding-0.6B produces 1024-dimensional vectors.
hybrid_search_engine = HybridSearchEngine(
    dimension=1024,
    database_path="data/matching_search.db",
    semantic_weight=0.65,
    lexical_weight=0.35,
)

matching_engine = MatchingEngine(
    hybrid_search=hybrid_search_engine,
    retrieval_k=50,
    rerank_k=10,
)


# ============================================================
# RANKING ENDPOINT
# ============================================================

@router.post("/rank")
async def rank_candidates(
    request: RankingRequest,
) -> dict[str, Any]:

    if not request.candidates:
        raise HTTPException(
            status_code=400,
            detail="At least one candidate is required.",
        )

    try:
        results = matching_engine.rank(
            job=request.job,
            candidates=request.candidates,
            top_k=request.top_k,
        )

        return {
            "status": "success",
            "count": len(results),
            "results": [
                {
                    "rank": item.result.rank,
                    "candidate_id": item.result.candidate_id,
                    "candidate_name": (
                        item.candidate.full_name
                    ),
                    "score": item.result.final_score,
                    "eligible": item.eligible,
                    "semantic_score": (
                        item.result.semantic_score
                    ),
                    "lexical_score": (
                        item.result.lexical_score
                    ),
                    "reranker_score": (
                        item.result.reranker_score
                    ),
                    "requirement_score": (
                        item.result.requirement_score
                    ),
                    "relevant_experience_years": (
                        item.result.relevant_experience_years
                    ),
                    "requirement_checks": [
                        {
                            "requirement": check.requirement,
                            "status": check.status.value,
                            "candidate_value": (
                                check.candidate_value
                            ),
                            "required_value": (
                                check.required_value
                            ),
                        }
                        for check
                        in item.result.requirement_checks
                    ],
                    "missing_requirements": (
                        item.result.missing_requirements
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
                        in item.result.evidence
                    ],
                }
                for item in results
            ],
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Ranking failed: {exc}",
        ) from exc