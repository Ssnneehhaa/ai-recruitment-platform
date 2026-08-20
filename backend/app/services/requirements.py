from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Iterable

from app.schemas.entities import (
    CandidateProfile,
    JobDescription,
    JobRequirement,
    MatchStatus,
    RequirementPriority,
    RequirementType,
)


# ============================================================
# REQUIREMENT RESULT
# ============================================================

@dataclass
class RequirementCheckResult:
    requirement: JobRequirement
    status: MatchStatus
    candidate_value: str | None = None
    required_value: str | None = None
    reason: str = ""


# ============================================================
# SKILL ALIASES
# ============================================================

SKILL_ALIASES: dict[str, set[str]] = {
    "python": {
        "python",
        "python3",
    },

    "fastapi": {
        "fastapi",
    },

    "django": {
        "django",
    },

    "flask": {
        "flask",
    },

    "javascript": {
        "javascript",
        "js",
    },

    "typescript": {
        "typescript",
        "ts",
    },

    "react": {
        "react",
        "reactjs",
        "react.js",
    },

    "node.js": {
        "node.js",
        "nodejs",
        "node",
    },

    "machine learning": {
        "machine learning",
        "ml",
    },

    "deep learning": {
        "deep learning",
        "dl",
    },

    "artificial intelligence": {
        "artificial intelligence",
        "ai",
    },

    "natural language processing": {
        "natural language processing",
        "nlp",
    },

    "rag": {
        "rag",
        "retrieval augmented generation",
        "retrieval-augmented generation",
    },

    "docker": {
        "docker",
    },

    "kubernetes": {
        "kubernetes",
        "k8s",
    },

    "aws": {
        "aws",
        "amazon web services",
    },

    "azure": {
        "azure",
        "microsoft azure",
    },

    "gcp": {
        "gcp",
        "google cloud",
        "google cloud platform",
    },

    "langchain": {
        "langchain",
    },

    "faiss": {
        "faiss",
    },

    "sql": {
        "sql",
    },

    "pytorch": {
        "pytorch",
    },

    "tensorflow": {
        "tensorflow",
    },

    "kafka": {
        "kafka",
    },

    "redis": {
        "redis",
    },

    "mongodb": {
        "mongodb",
        "mongo",
    },

    "postgresql": {
        "postgresql",
        "postgres",
        "postgres sql",
    },
}


# ============================================================
# NORMALIZATION
# ============================================================

def _normalize(
    text: str,
) -> str:
    """
    Normalize text for deterministic comparisons.
    """

    text = (
        text
        .lower()
        .strip()
    )

    text = re.sub(
        r"[^a-z0-9+#.\- ]+",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def _normalized_skills(
    skills: Iterable[str],
) -> set[str]:
    return {
        _normalize(skill)
        for skill in skills
        if skill
        and skill.strip()
    }


# ============================================================
# CANDIDATE EVIDENCE
# ============================================================

def _candidate_experience_text(
    candidate: CandidateProfile,
) -> str:
    """
    Build searchable text from structured work experience.

    This is intentionally based on structured fields rather
    than raw resume text.
    """

    parts: list[str] = []

    for experience in (
        candidate.experience
    ):

        if experience.title:
            parts.append(
                experience.title
            )

        if experience.company:
            parts.append(
                experience.company
            )

        for responsibility in (
            experience.responsibilities
        ):
            if responsibility:
                parts.append(
                    responsibility
                )

    return _normalize(
        " ".join(parts)
    )


def _candidate_project_text(
    candidate: CandidateProfile,
) -> str:

    return _normalize(
        " ".join(
            project
            for project
            in candidate.projects
            if project
        )
    )


def _candidate_certification_text(
    candidate: CandidateProfile,
) -> str:

    return _normalize(
        " ".join(
            certification
            for certification
            in candidate.certifications
            if certification
        )
    )


def _candidate_education_text(
    candidate: CandidateProfile,
) -> str:

    parts: list[str] = []

    for education in (
        candidate.education
    ):
        if education.details:
            parts.append(
                education.details
            )

    return _normalize(
        " ".join(parts)
    )


def _candidate_search_evidence(
    candidate: CandidateProfile,
) -> str:
    """
    Searchable candidate evidence across the complete
    structured profile.
    """

    pieces = [
        candidate.summary or "",
        _candidate_experience_text(
            candidate
        ),
        _candidate_project_text(
            candidate
        ),
        _candidate_certification_text(
            candidate
        ),
        _candidate_education_text(
            candidate
        ),
    ]

    return _normalize(
        " ".join(pieces)
    )


# ============================================================
# SKILL MATCHING
# ============================================================

def _skill_matches(
    candidate_skills: set[str],
    required_skill: str,
) -> bool:
    """
    Exact + alias matching.
    """

    required = _normalize(
        required_skill
    )

    if required in candidate_skills:
        return True

    aliases = SKILL_ALIASES.get(
        required,
        {required},
    )

    return any(
        candidate_skill in aliases
        for candidate_skill
        in candidate_skills
    )


def _skill_in_text(
    text: str,
    required_skill: str,
) -> bool:
    """
    Check a requirement against structured narrative evidence.

    We use aliases and word-boundary matching instead of loose
    substring matching where possible.
    """

    normalized_text = _normalize(
        text
    )

    required = _normalize(
        required_skill
    )

    aliases = SKILL_ALIASES.get(
        required,
        {required},
    )

    for alias in aliases:

        alias = _normalize(
            alias
        )

        if not alias:
            continue

        # Multi-word / dotted terms can be checked directly.
        if (
            alias in normalized_text
        ):
            return True

        # Exact word-level check for short/simple skills.
        escaped = re.escape(
            alias
        )

        if re.search(
            rf"(?<![a-z0-9]){escaped}(?![a-z0-9])",
            normalized_text,
        ):
            return True

    return False


def _skill_evidence(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> tuple[bool, str]:
    """
    Search skills first, then structured experience/projects/
    summary/education/certifications.
    """

    candidate_skills = (
        _normalized_skills(
            candidate.skills
        )
    )

    if _skill_matches(
        candidate_skills,
        requirement.name,
    ):
        return (
            True,
            ", ".join(
                candidate.skills
            ),
        )

    # --------------------------------------------------------
    # Structured work experience
    # --------------------------------------------------------

    for experience in (
        candidate.experience
    ):

        experience_parts = [
            experience.title or "",
            experience.company or "",
            *experience.responsibilities,
        ]

        text = " ".join(
            experience_parts
        )

        if _skill_in_text(
            text,
            requirement.name,
        ):
            return (
                True,
                text.strip(),
            )

    # --------------------------------------------------------
    # Projects
    # --------------------------------------------------------

    project_text = (
        _candidate_project_text(
            candidate
        )
    )

    if _skill_in_text(
        project_text,
        requirement.name,
    ):
        return (
            True,
            project_text,
        )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    if _skill_in_text(
        candidate.summary or "",
        requirement.name,
    ):
        return (
            True,
            candidate.summary,
        )

    # --------------------------------------------------------
    # Certifications
    # --------------------------------------------------------

    certification_text = (
        _candidate_certification_text(
            candidate
        )
    )

    if _skill_in_text(
        certification_text,
        requirement.name,
    ):
        return (
            True,
            certification_text,
        )

    # --------------------------------------------------------
    # Education
    # --------------------------------------------------------

    education_text = (
        _candidate_education_text(
            candidate
        )
    )

    if _skill_in_text(
        education_text,
        requirement.name,
    ):
        return (
            True,
            education_text,
        )

    return (
        False,
        "",
    )


# ============================================================
# EXPERIENCE CALCULATION
# ============================================================

def _calculate_relevant_experience_years(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> float | None:
    """
    Calculate relevant experience in years.

    Generic requirement:
        "3 years experience"

    counts all valid employment intervals.

    Specific requirement:
        "3 years Python experience"

    counts only roles whose title/company/responsibilities
    contain the relevant requirement terms.

    Current roles use today's date as their effective end date.
    Overlapping intervals are merged to prevent double-counting.
    """

    if (
        requirement.minimum_years
        is None
    ):
        return None

    requirement_text = _normalize(
        requirement.name
    )

    # --------------------------------------------------------
    # Generic experience
    # --------------------------------------------------------

    generic_experience = any(
        phrase in requirement_text
        for phrase in (
            "years experience",
            "year experience",
            "years of experience",
            "year of experience",
            "minimum experience",
            "minimum years",
        )
    )

    # --------------------------------------------------------
    # Specific relevant terms
    # --------------------------------------------------------

    relevant_terms: set[str] = set()

    if not generic_experience:

        relevant_terms.add(
            requirement_text
        )

        relevant_terms.update(
            _normalize(
                synonym
            )
            for synonym
            in requirement.synonyms
            if synonym
        )

        # Include aliases for recognized skills.
        aliases = SKILL_ALIASES.get(
            requirement_text,
            set(),
        )

        relevant_terms.update(
            _normalize(alias)
            for alias in aliases
        )

    intervals: list[
        tuple[date, date]
    ] = []

    for experience in (
        candidate.experience
    ):

        # ----------------------------------------------------
        # Start date is mandatory.
        # ----------------------------------------------------

        if (
            experience.start_date
            is None
        ):
            continue

        # ----------------------------------------------------
        # Current role:
        # use today's date.
        # ----------------------------------------------------

        if (
            experience.end_date
            is None
            and experience.current
        ):
            end_date = date.today()

        elif (
            experience.end_date
            is not None
        ):
            end_date = (
                experience.end_date
            )

        else:
            # Incomplete historical interval.
            continue

        # ----------------------------------------------------
        # Build searchable experience text.
        # ----------------------------------------------------

        searchable_parts = [
            experience.title or "",
            experience.company or "",
            *experience.responsibilities,
        ]

        searchable_text = _normalize(
            " ".join(
                searchable_parts
            )
        )

        # ----------------------------------------------------
        # Determine relevance.
        # ----------------------------------------------------

        if generic_experience:

            relevant = True

        else:

            relevant = any(
                term
                and (
                    term in searchable_text
                    or _skill_in_text(
                        searchable_text,
                        term,
                    )
                )
                for term
                in relevant_terms
            )

        if not relevant:
            continue

        start = (
            experience.start_date
        )

        if end_date <= start:
            continue

        intervals.append(
            (
                start,
                end_date,
            )
        )

    # --------------------------------------------------------
    # No usable intervals.
    # --------------------------------------------------------

    if not intervals:
        return 0.0

    # --------------------------------------------------------
    # Sort.
    # --------------------------------------------------------

    intervals.sort(
        key=lambda interval: interval[0]
    )

    # --------------------------------------------------------
    # Merge overlapping/adjacent intervals.
    # --------------------------------------------------------

    merged: list[
        tuple[date, date]
    ] = [
        intervals[0]
    ]

    for start, end in intervals[1:]:

        last_start, last_end = (
            merged[-1]
        )

        if start <= last_end:

            merged[-1] = (
                last_start,
                max(
                    last_end,
                    end,
                ),
            )

        else:

            merged.append(
                (
                    start,
                    end,
                )
            )

    # --------------------------------------------------------
    # Convert days → years.
    # --------------------------------------------------------

    total_days = sum(
        (
            end - start
        ).days
        for start, end
        in merged
    )

    return (
        total_days / 365.25
    )


# ============================================================
# SKILL REQUIREMENT
# ============================================================

def _check_skill(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> RequirementCheckResult:

    matched, evidence = (
        _skill_evidence(
            candidate,
            requirement,
        )
    )

    if matched:

        return RequirementCheckResult(
            requirement=requirement,
            status=MatchStatus.PASS,
            candidate_value=(
                evidence
                or ", ".join(
                    candidate.skills
                )
            ),
            required_value=(
                requirement.name
            ),
            reason=(
                "Required skill found in "
                "structured candidate evidence."
            ),
        )

    # --------------------------------------------------------
    # MUST_HAVE → FAIL
    # PREFERRED → NEEDS_REVIEW
    # --------------------------------------------------------

    status = (
        MatchStatus.FAIL
        if (
            requirement.priority
            == RequirementPriority.MUST_HAVE
        )
        else MatchStatus.NEEDS_REVIEW
    )

    return RequirementCheckResult(
        requirement=requirement,
        status=status,
        candidate_value=", ".join(
            candidate.skills
        ),
        required_value=(
            requirement.name
        ),
        reason=(
            "Required skill was not found "
            "in the candidate's structured "
            "profile evidence."
        ),
    )


# ============================================================
# EXPERIENCE REQUIREMENT
# ============================================================

def _check_experience(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> RequirementCheckResult:

    years = (
        _calculate_relevant_experience_years(
            candidate,
            requirement,
        )
    )

    required_years = (
        requirement.minimum_years
    )

    # --------------------------------------------------------
    # Cannot calculate reliably.
    # --------------------------------------------------------

    if years is None:

        return RequirementCheckResult(
            requirement=requirement,
            status=MatchStatus.NEEDS_REVIEW,
            candidate_value=None,
            required_value=(
                str(required_years)
                if required_years
                is not None
                else None
            ),
            reason=(
                "Relevant experience could not "
                "be determined reliably from "
                "the structured employment data."
            ),
        )

    passed = (
        required_years is not None
        and years >= required_years
    )

    return RequirementCheckResult(
        requirement=requirement,
        status=(
            MatchStatus.PASS
            if passed
            else MatchStatus.FAIL
        ),
        candidate_value=(
            f"{years:.2f} years"
        ),
        required_value=(
            f"{required_years:.2f} years"
            if required_years
            is not None
            else None
        ),
        reason=(
            "Relevant experience meets "
            "the requirement."
            if passed
            else
            "Relevant experience is below "
            "the requirement."
        ),
    )


# ============================================================
# LOCATION REQUIREMENT
# ============================================================

def _check_location(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> RequirementCheckResult:

    candidate_location = _normalize(
        candidate.location
    )

    required_location = _normalize(
        str(
            requirement.value
            or requirement.name
        )
    )

    matched = bool(
        candidate_location
        and required_location
        and (
            required_location
            in candidate_location
            or candidate_location
            in required_location
        )
    )

    if matched:

        return RequirementCheckResult(
            requirement=requirement,
            status=MatchStatus.PASS,
            candidate_value=(
                candidate.location
            ),
            required_value=str(
                requirement.value
                or requirement.name
            ),
            reason=(
                "Candidate location satisfies "
                "the requirement."
            ),
        )

    return RequirementCheckResult(
        requirement=requirement,
        status=(
            MatchStatus.FAIL
            if (
                requirement.priority
                == RequirementPriority.MUST_HAVE
            )
            else MatchStatus.NEEDS_REVIEW
        ),
        candidate_value=(
            candidate.location
            or None
        ),
        required_value=str(
            requirement.value
            or requirement.name
        ),
        reason=(
            "Required location was not confirmed."
        ),
    )


# ============================================================
# CERTIFICATION REQUIREMENT
# ============================================================

def _check_certification(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> RequirementCheckResult:

    candidate_certs = [
        _normalize(cert)
        for cert
        in candidate.certifications
    ]

    required = _normalize(
        requirement.name
    )

    found = any(
        required in cert
        or cert in required
        for cert in candidate_certs
    )

    if found:

        status = (
            MatchStatus.PASS
        )

        reason = (
            "Required certification found."
        )

    elif (
        requirement.priority
        == RequirementPriority.MUST_HAVE
    ):

        status = (
            MatchStatus.FAIL
        )

        reason = (
            "Required certification was not found."
        )

    else:

        status = (
            MatchStatus.NEEDS_REVIEW
        )

        reason = (
            "Preferred certification was not found."
        )

    return RequirementCheckResult(
        requirement=requirement,
        status=status,
        candidate_value=", ".join(
            candidate.certifications
        ),
        required_value=(
            requirement.name
        ),
        reason=reason,
    )


# ============================================================
# GENERIC REQUIREMENT DISPATCH
# ============================================================

def check_requirement(
    candidate: CandidateProfile,
    requirement: JobRequirement,
) -> RequirementCheckResult:
    """
    Evaluate one requirement with the appropriate
    deterministic validator.
    """

    if (
        requirement.type
        == RequirementType.SKILL
    ):

        return _check_skill(
            candidate,
            requirement,
        )

    if (
        requirement.type
        == RequirementType.EXPERIENCE
    ):

        return _check_experience(
            candidate,
            requirement,
        )

    if (
        requirement.type
        == RequirementType.LOCATION
    ):

        return _check_location(
            candidate,
            requirement,
        )

    if (
        requirement.type
        == RequirementType.CERTIFICATION
    ):

        return _check_certification(
            candidate,
            requirement,
        )

    return RequirementCheckResult(
        requirement=requirement,
        status=MatchStatus.NEEDS_REVIEW,
        candidate_value=None,
        required_value=str(
            requirement.value
            or requirement.name
        ),
        reason=(
            "No deterministic validator is "
            "currently configured for this "
            "requirement type."
        ),
    )


# ============================================================
# EVALUATE COMPLETE JOB
# ============================================================

def evaluate_requirements(
    candidate: CandidateProfile,
    job: JobDescription,
) -> list[RequirementCheckResult]:
    """
    Evaluate every job requirement.
    """

    return [
        check_requirement(
            candidate,
            requirement,
        )
        for requirement
        in job.requirements
    ]


# ============================================================
# HARD REQUIREMENT CHECK
# ============================================================

def hard_requirements_pass(
    results: list[RequirementCheckResult],
) -> bool:
    """
    A candidate fails only when a MUST_HAVE requirement
    explicitly fails.

    NEEDS_REVIEW does not automatically reject.
    """

    return not any(
        result.status
        == MatchStatus.FAIL
        and result.requirement.priority
        == RequirementPriority.MUST_HAVE
        for result in results
    )


# ============================================================
# REQUIREMENT SCORE
# ============================================================

def requirement_score(
    results: list[RequirementCheckResult],
) -> float:
    """
    Calculate deterministic requirement score from 0–100.

    MUST_HAVE = weight 2
    PREFERRED = weight 1

    PASS = full credit
    NEEDS_REVIEW = half credit
    FAIL = zero credit
    """

    if not results:
        return 100.0

    total_weight = 0.0
    earned_weight = 0.0

    for result in results:

        weight = (
            2.0
            if (
                result.requirement.priority
                == RequirementPriority.MUST_HAVE
            )
            else 1.0
        )

        total_weight += weight

        if (
            result.status
            == MatchStatus.PASS
        ):

            earned_weight += weight

        elif (
            result.status
            == MatchStatus.NEEDS_REVIEW
        ):

            earned_weight += (
                weight * 0.5
            )

    if total_weight == 0:
        return 100.0

    return (
        earned_weight
        / total_weight
        * 100
    )