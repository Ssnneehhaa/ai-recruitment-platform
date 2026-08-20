from __future__ import annotations

import re
from typing import Any


# ============================================================
# REGEX PATTERNS
# ============================================================

EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)"
)

LINKEDIN_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9._%-]+",
    re.IGNORECASE,
)

GITHUB_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9._-]+",
    re.IGNORECASE,
)

PORTFOLIO_PATTERN = re.compile(
    r"https?://[^\s<>()]+",
    re.IGNORECASE,
)

DATE_PATTERN = re.compile(
    r"""
    (?:
        (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)
        [a-z]*[\s\-]?\d{4}
        |
        \d{4}
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


# ============================================================
# SECTION DEFINITIONS
# ============================================================

SECTION_NAMES = {
    "skills": {
        "skills",
        "technical skills",
        "core skills",
        "key skills",
        "technologies",
        "technical competencies",
        "technical expertise",
        "technical proficiency",
        "tools & technologies",
        "technologies & tools",
    },

    "education": {
        "education",
        "academic background",
        "educational background",
        "qualifications",
        "academic qualifications",
        "academic",
    },

    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "employment history",
        "work history",
        "professional background",

        # Important additions for resumes like yours.
        "engineering experience",
        "technical experience",
        "industry experience",
        "professional experience",
        "career experience",
        "internship experience",
        "internships",
        "professional internships",
        "work & experience",
        "work and experience",
    },

    "certifications": {
        "certifications",
        "certificates",
        "licenses",
        "licenses & certifications",
        "licenses and certifications",
    },

    "summary": {
        "summary",
        "professional summary",
        "profile",
        "objective",
        "career objective",
        "professional profile",
        "about me",
    },

    "projects": {
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
        "selected projects",
    },
}


# ============================================================
# GENERAL HELPERS
# ============================================================

def _lines(text: str) -> list[str]:
    """
    Return cleaned non-empty lines.
    """

    return [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]


def _normalize_heading(
    line: str,
) -> str:
    """
    Normalize section headings so variants such as:

        ENGINEERING EXPERIENCE
        Engineering Experience:
        ENGINEERING EXPERIENCE -
        Engineering Experience |

    all become:

        engineering experience
    """

    value = line.strip().lower()

    value = re.sub(
        r"^[\s:|•*\-]+",
        "",
        value,
    )

    value = re.sub(
        r"[\s:|•*\-]+$",
        "",
        value,
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def _clean_value(
    value: str,
) -> str:
    """
    Remove common bullets/separators.
    """

    value = value.strip()

    value = re.sub(
        r"^[|:;,\-\u2022*\x7f]+",
        "",
        value,
    )

    value = re.sub(
        r"[|:;,\-\u2022*\x7f]+$",
        "",
        value,
    )

    return value.strip()


def _deduplicate(
    values: list[str],
) -> list[str]:
    """
    Case-insensitive deduplication.
    """

    result: list[str] = []
    seen: set[str] = set()

    for value in values:

        value = value.strip()

        if not value:
            continue

        key = value.lower()

        if key not in seen:
            seen.add(key)
            result.append(value)

    return result


def _field_after_label(
    text: str,
    labels: list[str],
) -> str:
    """
    Detect values written like:

        Name: Sneha Singh
        Email: sneha@example.com
        Location - Delhi
    """

    pattern = (
        r"(?im)^\s*(?:"
        + "|".join(
            re.escape(label)
            for label in labels
        )
        + r")\s*[:\-|]\s*(.+?)\s*$"
    )

    match = re.search(
        pattern,
        text,
    )

    if match:
        return _clean_value(
            match.group(1)
        )

    return ""


# ============================================================
# SECTION EXTRACTION
# ============================================================

def _all_section_headings() -> set[str]:
    headings = set()

    for section_values in (
        SECTION_NAMES.values()
    ):
        headings.update(
            _normalize_heading(
                value
            )
            for value in section_values
        )

    return headings


def _find_section(
    lines: list[str],
    names: set[str],
) -> list[str]:
    """
    Extract lines belonging to a section until the next
    recognized section heading.

    Supports heading variants like:
        ENGINEERING EXPERIENCE
        ENGINEERING EXPERIENCE:
        ENGINEERING EXPERIENCE -
    """

    result: list[str] = []
    active = False

    normalized_target_names = {
        _normalize_heading(name)
        for name in names
    }

    normalized_section_names = (
        _all_section_headings()
    )

    for line in lines:

        normalized = _normalize_heading(
            line
        )

        # ----------------------------------------------------
        # Section starts
        # ----------------------------------------------------

        if normalized in normalized_target_names:
            active = True
            continue

        # ----------------------------------------------------
        # Next recognized section
        # ----------------------------------------------------

        if (
            active
            and normalized
            in normalized_section_names
        ):
            break

        if active:
            result.append(line)

    return result


# ============================================================
# NAME
# ============================================================

def _extract_name(
    text: str,
) -> str:

    value = _field_after_label(
        text,
        [
            "name",
            "full name",
            "candidate name",
        ],
    )

    if value:
        return value

    ignored = {
        "resume",
        "curriculum vitae",
        "cv",
        "profile",
        "contact",
        "contact information",
        "professional resume",
    }

    lines = _lines(text)[:20]

    for line in lines:

        candidate = line.strip()

        if candidate.lower() in ignored:
            continue

        if EMAIL_PATTERN.search(
            candidate
        ):
            continue

        if LINKEDIN_PATTERN.search(
            candidate
        ):
            continue

        if GITHUB_PATTERN.search(
            candidate
        ):
            continue

        if PHONE_PATTERN.fullmatch(
            candidate
        ):
            continue

        words = candidate.split()

        if 2 <= len(words) <= 4:

            if re.fullmatch(
                r"[A-Za-z][A-Za-z.'-]*(?:\s+[A-Za-z][A-Za-z.'-]*){1,3}",
                candidate,
            ):
                return candidate

    return ""


# ============================================================
# CONTACT INFORMATION
# ============================================================

def _extract_email(
    text: str,
) -> str:

    match = EMAIL_PATTERN.search(
        text
    )

    if match:
        return match.group(0)

    return ""


def _extract_phone(
    text: str,
) -> str:

    for match in PHONE_PATTERN.finditer(
        text
    ):
        value = match.group(0).strip()

        digits = re.sub(
            r"\D",
            "",
            value,
        )

        if 9 <= len(digits) <= 15:
            return value

    return ""


def _extract_link(
    text: str,
    pattern: re.Pattern[str],
) -> str:

    match = pattern.search(text)

    if not match:
        return ""

    value = match.group(0).rstrip(
        ".,);]"
    )

    if not value.lower().startswith(
        "http"
    ):
        value = (
            "https://"
            + value
        )

    return value


def _extract_portfolio(
    text: str,
    linkedin: str,
    github: str,
) -> str:

    for match in (
        PORTFOLIO_PATTERN.finditer(
            text
        )
    ):
        url = match.group(
            0
        ).rstrip(
            ".,);]"
        )

        lower = url.lower()

        if "linkedin.com" in lower:
            continue

        if "github.com" in lower:
            continue

        return url

    return ""


def _extract_location(
    text: str,
) -> str:

    return _field_after_label(
        text,
        [
            "location",
            "current location",
            "city",
            "address",
            "residence",
            "based in",
        ],
    )


# ============================================================
# SKILLS
# ============================================================

SKILL_PREFIXES = {
    "languages",
    "programming languages",
    "frameworks",
    "frameworks & tools",
    "frameworks and tools",
    "libraries",
    "databases",
    "database",
    "tools",
    "technologies",
    "technologies & tools",
    "devops & infra",
    "devops",
    "concepts",
    "technical skills",
}


def _split_skill_line(
    line: str,
) -> list[str]:

    line = _clean_value(line)

    if not line:
        return []

    if ":" in line:

        prefix, remainder = (
            line.split(
                ":",
                1,
            )
        )

        if (
            prefix.strip().lower()
            in SKILL_PREFIXES
        ):
            line = (
                remainder.strip()
            )

    parts = re.split(
        r"[,;|\u2022]",
        line,
    )

    skills: list[str] = []

    for part in parts:

        skill = _clean_value(
            part
        )

        if not skill:
            continue

        if len(skill) > 80:
            continue

        if len(skill.split()) > 8:
            continue

        skills.append(skill)

    return skills


def _extract_skills(
    text: str,
) -> list[str]:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["skills"],
    )

    if not section:
        return []

    skills: list[str] = []

    for line in section:

        skills.extend(
            _split_skill_line(
                line
            )
        )

    return _deduplicate(
        skills
    )[:100]


# ============================================================
# EDUCATION
# ============================================================

def _extract_education(
    text: str,
) -> list[dict[str, Any]]:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["education"],
    )

    education: list[
        dict[str, Any]
    ] = []

    for line in section:

        line = _clean_value(
            line
        )

        if not line:
            continue

        dates = DATE_PATTERN.findall(
            line
        )

        education.append(
            {
                "details": line,
                "dates": dates[:2],
            }
        )

    return education[:20]


# ============================================================
# EXPERIENCE
# ============================================================

def _looks_like_experience_header(
    line: str,
) -> bool:
    """
    Detect a job header such as:

        LLM / AI Engineer Intern — Ethara AI
        AI/ML Engineer Intern — Ansyst Consultancy
    """

    normalized = (
        line
        .replace("–", "—")
        .replace("-", "—")
    )

    parts = [
        part.strip()
        for part in normalized.split(
            "—"
        )
        if part.strip()
    ]

    if len(parts) < 2:
        return False

    title = parts[0].lower()
    company = parts[-1].lower()

    job_terms = {
        "intern",
        "engineer",
        "developer",
        "architect",
        "analyst",
        "manager",
        "designer",
        "scientist",
        "consultant",
        "lead",
        "specialist",
    }

    has_job_term = any(
        term in title
        for term in job_terms
    )

    return (
        has_job_term
        and bool(company)
    )


def _split_experience_header(
    line: str,
) -> tuple[str, str]:

    normalized = (
        line
        .replace("–", "—")
        .replace("-", "—")
    )

    parts = [
        part.strip()
        for part in normalized.split(
            "—"
        )
        if part.strip()
    ]

    if len(parts) >= 2:
        return (
            parts[0],
            parts[-1],
        )

    return (
        line.strip(),
        "",
    )


def _parse_experience_date_line(
    line: str,
) -> tuple[
    list[str],
    bool,
]:
    """
    Extract dates and identify Present/current roles.
    """

    dates = DATE_PATTERN.findall(
        line
    )

    current = (
        "present"
        in line.lower()
    )

    return (
        dates[:2],
        current,
    )


def _extract_experience(
    text: str,
) -> list[dict[str, Any]]:
    """
    Extract structured experience.

    Unlike the previous implementation, this groups:

        job header
        date line
        bullets

    into one experience record.
    """

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["experience"],
    )

    if not section:
        return []

    experience: list[
        dict[str, Any]
    ] = []

    current: (
        dict[str, Any] | None
    ) = None

    def flush_current():

        nonlocal current

        if current is None:
            return

        if (
            current.get("title")
            or current.get("company")
            or current.get(
                "responsibilities"
            )
        ):
            experience.append(
                current
            )

        current = None

    for raw_line in section:

        line = _clean_value(
            raw_line
        )

        if not line:
            continue

        # ----------------------------------------------------
        # New job
        # ----------------------------------------------------

        if _looks_like_experience_header(
            line
        ):

            flush_current()

            title, company = (
                _split_experience_header(
                    line
                )
            )

            current = {
                "title": title,
                "company": company,
                "dates": [],
                "current": False,
                "responsibilities": [],
            }

            continue

        # ----------------------------------------------------
        # Date line
        # ----------------------------------------------------

        dates, current_flag = (
            _parse_experience_date_line(
                line
            )
        )

        if (
            dates
            or current_flag
        ):

            if current is None:
                # If the PDF starts with a date line before
                # the title, create a temporary record.
                current = {
                    "title": "",
                    "company": "",
                    "dates": [],
                    "current": False,
                    "responsibilities": [],
                }

            if dates:

                current["dates"] = (
                    dates
                )

            current[
                "current"
            ] = current_flag

            continue

        # ----------------------------------------------------
        # Bullet / responsibility
        # ----------------------------------------------------

        if current is None:

            # Ignore stray text before first experience header.
            continue

        cleaned = re.sub(
            r"^[\s•*\-\x7f]+",
            "",
            line,
        ).strip()

        if cleaned:
            current[
                "responsibilities"
            ].append(
                cleaned
            )

    flush_current()

    return experience[:50]


# ============================================================
# CERTIFICATIONS
# ============================================================

def _extract_certifications(
    text: str,
) -> list[str]:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["certifications"],
    )

    values = [
        _clean_value(line)
        for line in section
        if _clean_value(line)
    ]

    return _deduplicate(
        values
    )[:50]


# ============================================================
# SUMMARY
# ============================================================

def _extract_summary(
    text: str,
) -> str:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["summary"],
    )

    if not section:
        return ""

    return " ".join(
        section[:10]
    ).strip()


# ============================================================
# PROJECTS
# ============================================================

def _extract_projects(
    text: str,
) -> list[str]:

    lines = _lines(text)

    section = _find_section(
        lines,
        SECTION_NAMES["projects"],
    )

    values = [
        _clean_value(line)
        for line in section
        if _clean_value(line)
    ]

    return values[:30]


# ============================================================
# CONFIDENCE
# ============================================================

def _confidence(
    value: Any,
    method: str,
) -> float:

    if not value:
        return 0.0

    if method == "regex":
        return 1.0

    if method == "label":
        return 0.95

    if method == "section":
        return 0.85

    if method == "heuristic":
        return 0.70

    return 0.50


# ============================================================
# MAIN EXTRACTION FUNCTION
# ============================================================

def extract_candidate_info(
    document_text: str,
) -> dict[str, Any]:
    """
    Deterministically extract candidate information from
    normalized document text.

    No external LLM/API is required.
    """

    text = document_text.strip()

    # --------------------------------------------------------
    # Contact
    # --------------------------------------------------------

    name = _extract_name(text)

    email = _extract_email(text)

    phone = _extract_phone(text)

    location = _extract_location(text)

    linkedin = _extract_link(
        text,
        LINKEDIN_PATTERN,
    )

    github = _extract_link(
        text,
        GITHUB_PATTERN,
    )

    portfolio = _extract_portfolio(
        text,
        linkedin,
        github,
    )

    # --------------------------------------------------------
    # Resume sections
    # --------------------------------------------------------

    summary = _extract_summary(
        text
    )

    skills = _extract_skills(
        text
    )

    education = _extract_education(
        text
    )

    experience = _extract_experience(
        text
    )

    certifications = (
        _extract_certifications(
            text
        )
    )

    projects = _extract_projects(
        text
    )

    # --------------------------------------------------------
    # Final structured result
    # --------------------------------------------------------

    return {
        "full_name": {
            "value": name,
            "confidence": _confidence(
                name,
                "heuristic",
            ),
            "method": "deterministic",
        },

        "email": {
            "value": email,
            "confidence": _confidence(
                email,
                "regex",
            ),
            "method": "regex",
        },

        "phone": {
            "value": phone,
            "confidence": _confidence(
                phone,
                "regex",
            ),
            "method": "regex",
        },

        "location": {
            "value": location,
            "confidence": _confidence(
                location,
                "label",
            ),
            "method": "deterministic",
        },

        "summary": {
            "value": summary,
            "confidence": _confidence(
                summary,
                "section",
            ),
            "method": "section",
        },

        "skills": {
            "value": skills,
            "confidence": _confidence(
                skills,
                "section",
            ),
            "method": "section",
        },

        "education": {
            "value": education,
            "confidence": _confidence(
                education,
                "section",
            ),
            "method": "section",
        },

        "experience": {
            "value": experience,
            "confidence": _confidence(
                experience,
                "section",
            ),
            "method": "section",
        },

        "certifications": {
            "value": certifications,
            "confidence": _confidence(
                certifications,
                "section",
            ),
            "method": "section",
        },

        "projects": {
            "value": projects,
            "confidence": _confidence(
                projects,
                "section",
            ),
            "method": "section",
        },

        "linkedin": {
            "value": linkedin,
            "confidence": _confidence(
                linkedin,
                "regex",
            ),
            "method": "regex",
        },

        "github": {
            "value": github,
            "confidence": _confidence(
                github,
                "regex",
            ),
            "method": "regex",
        },

        "portfolio": {
            "value": portfolio,
            "confidence": _confidence(
                portfolio,
                "regex",
            ),
            "method": "regex",
        },
    }