from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl, ConfigDict


# ============================================================
# ENUMS
# ============================================================

class WorkMode(str, Enum):
    ONSITE = "onsite"
    HYBRID = "hybrid"
    REMOTE = "remote"


class EmploymentType(str, Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    INTERNSHIP = "internship"
    CONTRACT = "contract"
    TEMPORARY = "temporary"


class RequirementType(str, Enum):
    SKILL = "skill"
    EXPERIENCE = "experience"
    EDUCATION = "education"
    CERTIFICATION = "certification"
    LOCATION = "location"
    WORK_MODE = "work_mode"
    EMPLOYMENT_TYPE = "employment_type"
    SALARY = "salary"
    OTHER = "other"


class RequirementPriority(str, Enum):
    MUST_HAVE = "must_have"
    PREFERRED = "preferred"


class MatchStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    NEEDS_REVIEW = "needs_review"


# ============================================================
# COMMON STRUCTURES
# ============================================================

class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    source_type: str = "resume"
    page: int | None = None
    section: str | None = None


class Education(BaseModel):
    model_config = ConfigDict(extra="forbid")

    degree: str = ""
    field: str = ""
    institution: str = ""
    start_date: date | None = None
    end_date: date | None = None
    details: str = ""


class WorkExperience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = ""
    company: str = ""
    start_date: date | None = None
    end_date: date | None = None
    current: bool = False
    responsibilities: list[str] = Field(default_factory=list)


# ============================================================
# CANDIDATE
# ============================================================

class CandidateProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None

    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""

    summary: str = ""

    skills: list[str] = Field(default_factory=list)

    education: list[Education] = Field(
        default_factory=list
    )

    experience: list[WorkExperience] = Field(
        default_factory=list
    )

    certifications: list[str] = Field(
        default_factory=list
    )

    projects: list[str] = Field(
        default_factory=list
    )

    linkedin: str | None = None
    github: str | None = None
    portfolio: str | None = None

    discoverable: bool = True

    created_at: datetime | None = None
    updated_at: datetime | None = None


# ============================================================
# RESUME
# ============================================================

class Resume(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None

    candidate_id: str

    filename: str
    document_type: str

    storage_path: str | None = None

    version: int = 1
    active: bool = True

    domain: str | None = None

    parsed_text: str = ""

    profile: CandidateProfile | None = None

    created_at: datetime | None = None


# ============================================================
# JOB
# ============================================================

class SalaryRange(BaseModel):
    min_value: float | None = None
    max_value: float | None = None
    currency: str = "INR"
    period: str = "year"


class JobRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None

    type: RequirementType

    name: str

    priority: RequirementPriority = (
        RequirementPriority.PREFERRED
    )

    value: Any = None

    minimum_years: float | None = None

    synonyms: list[str] = Field(
        default_factory=list
    )


class JobDescription(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None

    title: str
    company_name: str = ""

    domain: str | None = None

    location: str = ""

    work_mode: WorkMode | None = None

    employment_type: EmploymentType | None = None

    salary: SalaryRange | None = None

    responsibilities: list[str] = Field(
        default_factory=list
    )

    requirements: list[JobRequirement] = Field(
        default_factory=list
    )

    preferred_requirements: list[str] = Field(
        default_factory=list
    )

    description: str = ""

    created_at: datetime | None = None
    updated_at: datetime | None = None


# ============================================================
# APPLICATION
# ============================================================

class Application(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None

    candidate_id: str
    job_id: str

    resume_id: str

    status: str = "submitted"

    created_at: datetime | None = None
    updated_at: datetime | None = None


# ============================================================
# MATCHING
# ============================================================

class RequirementCheck(BaseModel):
    requirement: str

    status: MatchStatus

    candidate_value: str | None = None

    required_value: str | None = None

    evidence: list[Evidence] = Field(
        default_factory=list
    )


class MatchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    resume_id: str
    job_id: str

    final_score: float = Field(
        ge=0,
        le=100,
    )

    semantic_score: float = 0
    lexical_score: float = 0
    reranker_score: float = 0

    requirement_score: float = 0

    relevant_experience_years: float = 0

    requirement_checks: list[RequirementCheck] = Field(
        default_factory=list
    )

    evidence: list[Evidence] = Field(
        default_factory=list
    )

    missing_requirements: list[str] = Field(
        default_factory=list
    )

    rank: int | None = None

    model_version: str = "deterministic-v1"
    ranking_version: str = "ranking-v1"

    created_at: datetime | None = None


# ============================================================
# SEARCH
# ============================================================

class JobSearchQuery(BaseModel):
    query: str

    location: str | None = None

    work_mode: WorkMode | None = None

    employment_type: EmploymentType | None = None

    min_salary: float | None = None
    max_salary: float | None = None

    min_experience_years: float | None = None

    skills: list[str] = Field(
        default_factory=list
    )

    limit: int = Field(
        default=20,
        ge=1,
        le=100,
    )


class RankedJob(BaseModel):
    job: JobDescription
    match_score: float
    reasons: list[str] = Field(
        default_factory=list
    )