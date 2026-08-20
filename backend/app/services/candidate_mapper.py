from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.schemas.entities import (
    CandidateProfile,
    Education,
    WorkExperience,
)


# ============================================================
# BASIC HELPERS
# ============================================================

def _safe_string(value: Any) -> str:
    if value is None:
        return ""

    return str(value).strip()


def _parse_date(value: Any) -> date | None:
    """
    Convert common resume date formats to date objects.

    Supported examples:
        Feb 2026
        October 2025
        2025
        2025-10-01
    """

    if value is None:
        return None

    text = str(value).strip().lower()

    if not text:
        return None

    text = (
        text
        .replace("–", "-")
        .replace("—", "-")
        .strip()
    )

    month_map = {
        "jan": 1,
        "january": 1,
        "feb": 2,
        "february": 2,
        "mar": 3,
        "march": 3,
        "apr": 4,
        "april": 4,
        "may": 5,
        "jun": 6,
        "june": 6,
        "jul": 7,
        "july": 7,
        "aug": 8,
        "august": 8,
        "sep": 9,
        "sept": 9,
        "september": 9,
        "oct": 10,
        "october": 10,
        "nov": 11,
        "november": 11,
        "dec": 12,
        "december": 12,
    }

    # --------------------------------------------------------
    # Month + year
    # --------------------------------------------------------

    match = re.search(
        r"\b("
        r"jan(?:uary)?|"
        r"feb(?:ruary)?|"
        r"mar(?:ch)?|"
        r"apr(?:il)?|"
        r"may|"
        r"jun(?:e)?|"
        r"jul(?:y)?|"
        r"aug(?:ust)?|"
        r"sep(?:t(?:ember)?)?|"
        r"oct(?:ober)?|"
        r"nov(?:ember)?|"
        r"dec(?:ember)?"
        r")"
        r"[\s\-]+"
        r"((?:19|20)\d{2})",
        text,
        flags=re.IGNORECASE,
    )

    if match:
        month_name = match.group(1).lower()
        year = int(match.group(2))

        month = month_map.get(
            month_name
        )

        if month is not None:
            return date(
                year,
                month,
                1,
            )

    # --------------------------------------------------------
    # YYYY-MM-DD
    # --------------------------------------------------------

    match = re.search(
        r"\b((?:19|20)\d{2})-(\d{1,2})-(\d{1,2})\b",
        text,
    )

    if match:
        try:
            return date(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3)),
            )
        except ValueError:
            return None

    # --------------------------------------------------------
    # Year only
    # --------------------------------------------------------

    match = re.fullmatch(
        r"\s*((?:19|20)\d{2})\s*",
        text,
    )

    if match:
        return date(
            int(match.group(1)),
            1,
            1,
        )

    return None


# ============================================================
# EDUCATION
# ============================================================

def _map_education(
    items: Any,
) -> list[Education]:

    if not isinstance(
        items,
        list,
    ):
        return []

    result: list[Education] = []

    for item in items:

        if not isinstance(
            item,
            dict,
        ):
            continue

        details = _safe_string(
            item.get("details")
        )

        if not details:
            continue

        upper = details.upper()

        # Don't treat work history as education.
        if (
            "ENGINEERING EXPERIENCE"
            in upper
            or "PROFESSIONAL EXPERIENCE"
            in upper
            or "WORK EXPERIENCE"
            in upper
        ):
            continue

        if (
            " INTERN" in upper
            or " ENGINEER" in upper
            or " DEVELOPER" in upper
        ):
            continue

        dates = item.get(
            "dates"
        ) or []

        start_date = None
        end_date = None

        if isinstance(
            dates,
            list,
        ):
            if len(dates) >= 1:
                start_date = _parse_date(
                    dates[0]
                )

            if len(dates) >= 2:
                end_date = _parse_date(
                    dates[1]
                )

        result.append(
            Education(
                details=details,
                start_date=start_date,
                end_date=end_date,
            )
        )

    return result


# ============================================================
# EXPERIENCE
# ============================================================

def _map_experience(
    items: Any,
) -> list[WorkExperience]:
    """
    Map already-structured extractor records directly.

    IMPORTANT:
    The current autofill.py now returns each experience as its
    own dictionary. We intentionally do NOT regroup or mutate
    the records here.

    One input dictionary -> one WorkExperience.
    """

    if not isinstance(
        items,
        list,
    ):
        return []

    result: list[WorkExperience] = []

    for item in items:

        if not isinstance(
            item,
            dict,
        ):
            continue

        # ----------------------------------------------------
        # Preserve THIS record's own title/company.
        # ----------------------------------------------------

        title = _safe_string(
            item.get("title")
        )

        company = _safe_string(
            item.get("company")
        )

        # ----------------------------------------------------
        # Responsibilities
        # ----------------------------------------------------

        responsibilities = item.get(
            "responsibilities",
            [],
        )

        if not isinstance(
            responsibilities,
            list,
        ):
            responsibilities = [
                responsibilities
            ]

        cleaned_responsibilities = [
            _safe_string(value)
            for value in responsibilities
            if _safe_string(value)
        ]

        # ----------------------------------------------------
        # Dates
        # ----------------------------------------------------

        start_date = _parse_date(
            item.get("start_date")
        )

        end_date = _parse_date(
            item.get("end_date")
        )

        # Current extractor format:
        #
        # dates = ["Feb 2026"]
        # dates = ["Oct 2025", "Dec 2025"]
        # dates = ["May 2025", "Oct 2025"]
        #
        dates = item.get("dates")

        if isinstance(
            dates,
            list,
        ):

            if (
                start_date is None
                and len(dates) >= 1
            ):
                start_date = _parse_date(
                    dates[0]
                )

            if (
                end_date is None
                and len(dates) >= 2
            ):
                end_date = _parse_date(
                    dates[1]
                )

        # ----------------------------------------------------
        # Current status
        # ----------------------------------------------------

        current = bool(
            item.get(
                "current",
                False,
            )
        )

        # ----------------------------------------------------
        # Skip a completely empty object.
        # ----------------------------------------------------

        if not (
            title
            or company
            or cleaned_responsibilities
            or start_date
            or end_date
        ):
            continue

        # ----------------------------------------------------
        # One input → one output.
        # ----------------------------------------------------

        result.append(
            WorkExperience(
                title=title,
                company=company,
                start_date=start_date,
                end_date=end_date,
                current=current,
                responsibilities=(
                    cleaned_responsibilities
                ),
            )
        )

    return result


# ============================================================
# SKILL NORMALIZATION
# ============================================================

def _normalize_skills(
    skills: Any,
) -> list[str]:

    if not isinstance(
        skills,
        list,
    ):
        return []

    result: list[str] = []

    for item in skills:

        text = _safe_string(
            item
        )

        if not text:
            continue

        # Split middle-dot separated values.
        text = text.replace(
            " · ",
            ",",
        )

        text = text.replace(
            "·",
            ",",
        )

        parts = [
            part.strip()
            for part in text.split(",")
            if part.strip()
        ]

        result.extend(
            parts
        )

    # --------------------------------------------------------
    # Add common exact skills when present inside noisy text.
    # --------------------------------------------------------

    joined = " ".join(
        result
    ).lower()

    known_skills = [
        "Python",
        "FastAPI",
        "RAG",
        "LangChain",
        "Gemini",
        "Anthropic",
        "FAISS",
        "SQL",
        "PyTorch",
        "TensorFlow",
        "Docker",
        "Kubernetes",
        "AWS",
        "Azure",
        "LLM APIs",
        "AI Agents",
        "Machine Learning",
        "Deep Learning",
        "CI/CD",
    ]

    for skill in known_skills:

        if (
            skill.lower()
            in joined
            and skill
            not in result
        ):
            result.append(
                skill
            )

    # --------------------------------------------------------
    # Deduplicate while preserving order.
    # --------------------------------------------------------

    seen: set[str] = set()
    cleaned: list[str] = []

    for skill in result:

        key = skill.lower()

        if key in seen:
            continue

        seen.add(key)
        cleaned.append(
            skill
        )

    return cleaned


# ============================================================
# MAIN MAPPER
# ============================================================

def map_extracted_candidate(
    extracted: dict[str, Any],
) -> CandidateProfile:
    """
    Convert extraction output into the canonical
    CandidateProfile schema.
    """

    def field_value(
        field_name: str,
    ) -> str:

        field = extracted.get(
            field_name,
            {},
        )

        if isinstance(
            field,
            dict,
        ):
            return _safe_string(
                field.get(
                    "value"
                )
            )

        return _safe_string(
            field
        )

    # --------------------------------------------------------
    # Extract sections
    # --------------------------------------------------------

    skills_data = extracted.get(
        "skills",
        {},
    )

    certifications_data = extracted.get(
        "certifications",
        {},
    )

    projects_data = extracted.get(
        "projects",
        {},
    )

    education_data = extracted.get(
        "education",
        {},
    )

    experience_data = extracted.get(
        "experience",
        {},
    )

    # --------------------------------------------------------
    # Extract values safely
    # --------------------------------------------------------

    skills = (
        skills_data.get(
            "value",
            [],
        )
        if isinstance(
            skills_data,
            dict,
        )
        else []
    )

    certifications = (
        certifications_data.get(
            "value",
            [],
        )
        if isinstance(
            certifications_data,
            dict,
        )
        else []
    )

    projects = (
        projects_data.get(
            "value",
            [],
        )
        if isinstance(
            projects_data,
            dict,
        )
        else []
    )

    education_items = (
        education_data.get(
            "value",
            [],
        )
        if isinstance(
            education_data,
            dict,
        )
        else []
    )

    experience_items = (
        experience_data.get(
            "value",
            [],
        )
        if isinstance(
            experience_data,
            dict,
        )
        else []
    )

    # --------------------------------------------------------
    # Experience
    #
    # The current extractor gives us correct structured records,
    # so map them directly.
    # --------------------------------------------------------

    experience = _map_experience(
        experience_items
    )

    # --------------------------------------------------------
    # Backward-compatible fallback:
    # Some older resumes may still have their work history
    # inside education. This is ONLY used when experience is
    # genuinely empty.
    #
    # We do not use it when proper experience records exist.
    # --------------------------------------------------------

    if not experience:

        fallback_items = []

        if isinstance(
            education_items,
            list,
        ):

            for item in education_items:

                if not isinstance(
                    item,
                    dict,
                ):
                    continue

                details = _safe_string(
                    item.get("details")
                )

                upper = details.upper()

                if (
                    "ENGINEERING EXPERIENCE"
                    in upper
                    or "PROFESSIONAL EXPERIENCE"
                    in upper
                    or "WORK EXPERIENCE"
                    in upper
                ):
                    continue

                # Only use fallback records that actually
                # contain explicit job-like information.
                if (
                    " INTERN" in upper
                    or " ENGINEER" in upper
                    or " DEVELOPER" in upper
                ):
                    fallback_items.append(
                        item
                    )

        # Older records may not be fully structured, so only
        # attempt mapping if something was found.
        if fallback_items:
            experience = _map_experience(
                fallback_items
            )

    # --------------------------------------------------------
    # Education
    # --------------------------------------------------------

    education = _map_education(
        education_items
    )

    # --------------------------------------------------------
    # Canonical profile
    # --------------------------------------------------------

    return CandidateProfile(
        full_name=field_value(
            "full_name"
        ),

        email=field_value(
            "email"
        ),

        phone=field_value(
            "phone"
        ),

        location=field_value(
            "location"
        ),

        summary=field_value(
            "summary"
        ),

        skills=_normalize_skills(
            skills
        ),

        education=education,

        experience=experience,

        certifications=[
            _safe_string(item)
            for item in certifications
            if _safe_string(item)
        ],

        projects=[
            _safe_string(item)
            for item in projects
            if _safe_string(item)
        ],

        linkedin=(
            field_value(
                "linkedin"
            )
            or None
        ),

        github=(
            field_value(
                "github"
            )
            or None
        ),

        portfolio=(
            field_value(
                "portfolio"
            )
            or None
        ),
    )