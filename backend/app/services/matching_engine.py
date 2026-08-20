from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.schemas.entities import (
    CandidateProfile,
    Evidence,
    JobDescription,
    MatchResult,
    MatchStatus,
    RequirementCheck,
)

from app.services.embeddings import embed_text
from app.services.hybrid_search import HybridSearchEngine

from app.services.requirements import (
    evaluate_requirements,
    hard_requirements_pass,
    requirement_score,
)

from app.services.reranker import rerank


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_HYBRID_WEIGHT = 0.30
DEFAULT_RERANKER_WEIGHT = 0.30
DEFAULT_REQUIREMENT_WEIGHT = 0.25
DEFAULT_EXPERIENCE_WEIGHT = 0.15

DEFAULT_RETRIEVAL_K = 50
DEFAULT_RERANK_K = 10


# ============================================================
# INTERNAL RESULT
# ============================================================

@dataclass
class ScoredCandidate:
    candidate: CandidateProfile
    result: MatchResult
    eligible: bool


# ============================================================
# TEXT BUILDERS
# ============================================================

def _candidate_search_text(
    candidate: CandidateProfile,
) -> str:
    """
    Build the searchable representation used by
    lexical search, semantic search and reranking.
    """

    parts: list[str] = []

    if candidate.full_name:
        parts.append(candidate.full_name)

    if candidate.summary:
        parts.append(candidate.summary)

    if candidate.location:
        parts.append(
            f"Location: {candidate.location}"
        )

    if candidate.skills:
        parts.append(
            "Skills: "
            + ", ".join(candidate.skills)
        )

    if candidate.certifications:
        parts.append(
            "Certifications: "
            + ", ".join(candidate.certifications)
        )

    if candidate.projects:
        parts.append(
            "Projects: "
            + ", ".join(candidate.projects)
        )

    for education in candidate.education:
        education_text = " ".join(
            part
            for part in (
                education.degree,
                education.field,
                education.institution,
                education.details,
            )
            if part
        )

        if education_text:
            parts.append(
                "Education: " + education_text
            )

    for experience in candidate.experience:
        experience_text = " ".join(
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

        if experience_text:
            parts.append(
                "Experience: "
                + experience_text
            )

    return "\n".join(parts)


def _job_search_text(
    job: JobDescription,
) -> str:
    """
    Build the searchable representation for a JD.
    """

    parts: list[str] = []

    if job.title:
        parts.append(
            f"Job Title: {job.title}"
        )

    if job.company_name:
        parts.append(
            f"Company: {job.company_name}"
        )

    if job.domain:
        parts.append(
            f"Domain: {job.domain}"
        )

    if job.location:
        parts.append(
            f"Location: {job.location}"
        )

    if job.work_mode:
        parts.append(
            f"Work Mode: {job.work_mode.value}"
        )

    if job.employment_type:
        parts.append(
            f"Employment Type: "
            f"{job.employment_type.value}"
        )

    if job.description:
        parts.append(
            job.description
        )

    if job.responsibilities:
        parts.append(
            "Responsibilities: "
            + " ".join(
                job.responsibilities
            )
        )

    if job.requirements:
        parts.append(
            "Required Requirements: "
            + " ".join(
                requirement.name
                for requirement in job.requirements
            )
        )

    if job.preferred_requirements:
        parts.append(
            "Preferred Requirements: "
            + " ".join(
                job.preferred_requirements
            )
        )

    return "\n".join(parts)


# ============================================================
# EXPERIENCE CALCULATION
# ============================================================

def _total_structured_experience_years(
    candidate: CandidateProfile,
) -> float:
    """
    Calculate total structured experience.

    Overlapping employment periods are merged so that the same
    calendar period is not counted twice.

    This is used for the final scoring component.
    Requirement-specific relevance is handled separately by
    requirements.py.
    """

    intervals: list[tuple] = []

    for experience in candidate.experience:

        if (
            experience.start_date is None
            or experience.end_date is None
        ):
            continue

        if (
            experience.end_date
            <= experience.start_date
        ):
            continue

        intervals.append(
            (
                experience.start_date,
                experience.end_date,
            )
        )

    if not intervals:
        return 0.0

    intervals.sort(
        key=lambda item: item[0]
    )

    merged: list[tuple] = [
        intervals[0]
    ]

    for start, end in intervals[1:]:

        last_start, last_end = merged[-1]

        if start <= last_end:
            merged[-1] = (
                last_start,
                max(last_end, end),
            )
        else:
            merged.append(
                (start, end)
            )

    total_days = sum(
        (end - start).days
        for start, end in merged
    )

    return total_days / 365.25


def _experience_score(
    candidate: CandidateProfile,
    job: JobDescription,
) -> tuple[float, float]:

    candidate_years = (
        _total_structured_experience_years(
            candidate
        )
    )

    required_years = max(
        (
            requirement.minimum_years
            for requirement in job.requirements
            if requirement.minimum_years
            is not None
        ),
        default=0.0,
    )

    # If the JD has no explicit minimum experience,
    # we don't penalize the candidate.
    if required_years <= 0:
        return 100.0, candidate_years

    score = min(
        (
            candidate_years
            / required_years
        ) * 100.0,
        100.0,
    )

    return score, candidate_years


# ============================================================
# EVIDENCE
# ============================================================

def _build_evidence(
    candidate: CandidateProfile,
    requirement_results,
) -> list[Evidence]:

    evidence: list[Evidence] = []

    for result in requirement_results:

        if result.status != MatchStatus.PASS:
            continue

        requirement_name = (
            result.requirement.name
            .strip()
            .lower()
        )

        # ----------------------------------------------------
        # SKILL EVIDENCE
        # ----------------------------------------------------

        if (
            result.requirement.type.value
            == "skill"
        ):

            matching_skills = [
                skill
                for skill in candidate.skills
                if skill.strip().lower()
                == requirement_name
            ]

            if matching_skills:
                evidence.append(
                    Evidence(
                        text=(
                            "Candidate skill: "
                            + ", ".join(
                                matching_skills
                            )
                        ),
                        source_type=(
                            "candidate_profile"
                        ),
                        section="skills",
                    )
                )

                continue

        # ----------------------------------------------------
        # EXPERIENCE EVIDENCE
        # ----------------------------------------------------

        if (
            result.requirement.type.value
            == "experience"
        ):

            for experience in candidate.experience:

                text = " | ".join(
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
                    evidence.append(
                        Evidence(
                            text=text,
                            source_type=(
                                "candidate_profile"
                            ),
                            section="experience",
                        )
                    )

        # ----------------------------------------------------
        # CERTIFICATION EVIDENCE
        # ----------------------------------------------------

        if (
            result.requirement.type.value
            == "certification"
        ):

            if candidate.certifications:
                evidence.append(
                    Evidence(
                        text=(
                            "Certifications: "
                            + ", ".join(
                                candidate.certifications
                            )
                        ),
                        source_type=(
                            "candidate_profile"
                        ),
                        section="certifications",
                    )
                )

        # ----------------------------------------------------
        # LOCATION EVIDENCE
        # ----------------------------------------------------

        if (
            result.requirement.type.value
            == "location"
        ):

            if candidate.location:
                evidence.append(
                    Evidence(
                        text=(
                            "Candidate location: "
                            + candidate.location
                        ),
                        source_type=(
                            "candidate_profile"
                        ),
                        section="location",
                    )
                )

    return evidence


# ============================================================
# FINAL SCORE
# ============================================================

def _final_score(
    hybrid_score: float,
    reranker_score: float,
    requirement_score_value: float,
    experience_score: float,
) -> float:
    """
    Combine ranking components into a 0-100 score.

    Current weights:

        Hybrid retrieval      30%
        Reranker              30%
        Requirements          25%
        Experience            15%

    These are configuration values and can later be tuned
    using evaluation data.
    """

    score = (
        DEFAULT_HYBRID_WEIGHT
        * hybrid_score

        + DEFAULT_RERANKER_WEIGHT
        * reranker_score

        + DEFAULT_REQUIREMENT_WEIGHT
        * (
            requirement_score_value
            / 100.0
        )

        + DEFAULT_EXPERIENCE_WEIGHT
        * (
            experience_score
            / 100.0
        )
    )

    return round(
        score * 100.0,
        2,
    )


# ============================================================
# MAIN MATCHING ENGINE
# ============================================================

class MatchingEngine:
    """
    Main reusable recruitment matching engine.

    Pipeline:

        Candidate profiles
              ↓
        Hybrid retrieval
              ↓
            Reranker
              ↓
        Hard requirements
              ↓
       Relevant experience
              ↓
          Evidence
              ↓
         Final score
              ↓
           Ranking
    """

    def __init__(
        self,
        hybrid_search: HybridSearchEngine,
        retrieval_k: int = DEFAULT_RETRIEVAL_K,
        rerank_k: int = DEFAULT_RERANK_K,
    ) -> None:

        self.hybrid_search = (
            hybrid_search
        )

        self.retrieval_k = (
            retrieval_k
        )

        self.rerank_k = (
            rerank_k
        )

    # ========================================================
    # INDEX CANDIDATES
    # ========================================================

    def index_candidates(
        self,
        candidates: dict[
            str,
            CandidateProfile,
        ],
    ) -> None:
        """
        Add candidates to both lexical and semantic retrieval.
        """

        for candidate_id, candidate in (
            candidates.items()
        ):

            search_text = (
                _candidate_search_text(
                    candidate
                )
            )

            if not search_text.strip():
                continue

            embedding = embed_text(
                search_text
            )

            self.hybrid_search.add_candidate(
                candidate_id=candidate_id,
                searchable_text=search_text,
                embedding=embedding,
            )

    # ========================================================
    # RANK
    # ========================================================

    def rank(
        self,
        job: JobDescription,
        candidates: dict[
            str,
            CandidateProfile,
        ],
        *,
        top_k: int = 10,
    ) -> list[ScoredCandidate]:
        """
        Rank candidates against a job.

        Flow:

        1. Build candidate index
        2. Hybrid recall
        3. Cross-encoder reranking
        4. Hard requirement evaluation
        5. Experience calculation
        6. Evidence creation
        7. Final score
        8. Final ranking
        """

        if not candidates:
            return []

        # ----------------------------------------------------
        # 1. INDEX CANDIDATES
        # ----------------------------------------------------

        self.index_candidates(
            candidates
        )

        # ----------------------------------------------------
        # 2. BUILD JOB QUERY
        # ----------------------------------------------------

        query = _job_search_text(
            job
        )

        if not query.strip():
            return []

        query_embedding = embed_text(
            query
        )

        # ----------------------------------------------------
        # 3. HYBRID RETRIEVAL
        # ----------------------------------------------------

        hybrid_results = (
            self.hybrid_search.search(
                query=query,
                query_embedding=query_embedding,
                top_k=self.retrieval_k,
                retrieval_k=self.retrieval_k,
            )
        )

        if not hybrid_results:
            return []

        candidate_lookup = {
            candidate_id: candidate
            for candidate_id, candidate
            in candidates.items()
        }

        rerank_candidates_data: list[
            tuple[str, str]
        ] = []

        for retrieval_result in hybrid_results:

            candidate = (
                candidate_lookup.get(
                    retrieval_result.candidate_id
                )
            )

            if candidate is None:
                continue

            rerank_candidates_data.append(
                (
                    retrieval_result.candidate_id,
                    _candidate_search_text(
                        candidate
                    ),
                )
            )

        if not rerank_candidates_data:
            return []

        # ----------------------------------------------------
        # 4. CROSS-ENCODER RERANKING
        # ----------------------------------------------------

        reranked = rerank(
            query=query,
            candidates=rerank_candidates_data,
            top_k=self.rerank_k,
        )

        hybrid_by_id = {
            result.candidate_id: result
            for result in hybrid_results
        }

        reranker_by_id = {
            result.candidate_id: result
            for result in reranked
        }

        # ----------------------------------------------------
        # 5. SCORE EACH RERANKED CANDIDATE
        # ----------------------------------------------------

        scored: list[ScoredCandidate] = []

        for candidate_id, rerank_result in (
            reranker_by_id.items()
        ):

            candidate = (
                candidate_lookup.get(
                    candidate_id
                )
            )

            hybrid_result = (
                hybrid_by_id.get(
                    candidate_id
                )
            )

            if (
                candidate is None
                or hybrid_result is None
            ):
                continue

            # ------------------------------------------------
            # HARD REQUIREMENTS
            # ------------------------------------------------

            requirement_results = (
                evaluate_requirements(
                    candidate,
                    job,
                )
            )

            hard_pass = (
                hard_requirements_pass(
                    requirement_results
                )
            )

            req_score = (
                requirement_score(
                    requirement_results
                )
            )

            # ------------------------------------------------
            # EXPERIENCE
            # ------------------------------------------------

            exp_score, exp_years = (
                _experience_score(
                    candidate,
                    job,
                )
            )

            # ------------------------------------------------
            # EVIDENCE
            # ------------------------------------------------

            evidence = _build_evidence(
                candidate,
                requirement_results,
            )

            # ------------------------------------------------
            # MISSING / REVIEW REQUIREMENTS
            # ------------------------------------------------

            missing_requirements = [
                result.requirement.name
                for result in requirement_results
                if result.status
                in (
                    MatchStatus.FAIL,
                    MatchStatus.NEEDS_REVIEW,
                )
            ]

            # ------------------------------------------------
            # PUBLIC REQUIREMENT CHECKS
            # ------------------------------------------------

            requirement_checks = [
                RequirementCheck(
                    requirement=(
                        result.requirement.name
                    ),
                    status=result.status,
                    candidate_value=(
                        result.candidate_value
                    ),
                    required_value=(
                        result.required_value
                    ),
                    evidence=[],
                )
                for result in requirement_results
            ]

            # ------------------------------------------------
            # FINAL SCORE
            # ------------------------------------------------

            final_score = _final_score(
                hybrid_score=(
                    hybrid_result.hybrid_score
                ),
                reranker_score=(
                    rerank_result.score
                ),
                requirement_score_value=(
                    req_score
                ),
                experience_score=(
                    exp_score
                ),
            )

            # ------------------------------------------------
            # HARD REQUIREMENT PROTECTION
            # ------------------------------------------------

            if not hard_pass:
                final_score = 0.0

            # ------------------------------------------------
            # BUILD FINAL RESULT
            # ------------------------------------------------

            match_result = MatchResult(
                candidate_id=candidate_id,

                # Will be populated when real resume records
                # are connected.
                resume_id="",

                job_id=(
                    job.id or ""
                ),

                final_score=final_score,

                semantic_score=(
                    hybrid_result.semantic_score
                ),

                lexical_score=(
                    hybrid_result.lexical_score
                ),

                reranker_score=(
                    rerank_result.score
                ),

                requirement_score=(
                    req_score
                ),

                relevant_experience_years=(
                    exp_years
                ),

                requirement_checks=(
                    requirement_checks
                ),

                evidence=evidence,

                missing_requirements=(
                    missing_requirements
                ),

                rank=None,

                model_version=(
                    "qwen3-embedding-0.6b"
                    "+ettin-reranker-68m-v1"
                ),

                ranking_version=(
                    "ranking-v1"
                ),

                created_at=datetime.now(
                    timezone.utc
                ),
            )

            scored.append(
                ScoredCandidate(
                    candidate=candidate,
                    result=match_result,
                    eligible=hard_pass,
                )
            )

        # ----------------------------------------------------
        # 6. FINAL ORDERING
        #
        # Candidates that fail MUST_HAVE requirements
        # are always placed after eligible candidates.
        # ----------------------------------------------------

        scored.sort(
            key=lambda item: (
                item.eligible,
                item.result.final_score,
            ),
            reverse=True,
        )

        # ----------------------------------------------------
        # 7. ASSIGN FINAL RANKS
        # ----------------------------------------------------

        for rank, item in enumerate(
            scored,
            start=1,
        ):
            item.result.rank = rank

        return scored[:top_k]