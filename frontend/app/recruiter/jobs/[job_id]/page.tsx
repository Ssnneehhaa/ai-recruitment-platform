"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  useParams,
  useSearchParams,
} from "next/navigation";

type RequirementCheck = {
  requirement: string;
  status: "pass" | "fail" | "needs_review";
  candidate_value?: string | null;
  required_value?: string | null;
  reason?: string | null;
};

type Evidence = {
  text: string;
  source_type: string;
  page?: number | null;
  section?: string | null;
};

type RecommendedCandidate = {
  match_id: string;
  rank: number;
  candidate_id: string;
  candidate_name: string;
  location: string;
  job_id: string;
  resume_id?: string | null;
  resume_filename?: string | null;
  resume_version?: number | null;
  score: number;
  eligible: boolean;
  source: string;
  semantic_score?: number | null;
  lexical_score?: number | null;
  reranker_score?: number | null;
  requirement_score?: number | null;
  relevant_experience_years?: number | null;
  requirement_checks: RequirementCheck[];
  missing_requirements: string[];
  evidence: Evidence[];
};

type DiscoveryResponse = {
  status: string;
  job: {
    id: string;
    title: string;
    company_name: string;
  };
  source: string;
  count: number;
  results: RecommendedCandidate[];
};

type Application = {
  application_id: string;
  candidate_id: string;
  job_id: string;
  candidate_name: string;
  email: string;
  phone: string;
  location: string;
  summary: string;
  skills: string[] | string | null;
  experience: unknown[];
  resume_id: string;
  resume_filename: string;
  resume_version: number;
  status: string;
  created_at: string;
  updated_at: string;
};

type ApplicantsResponse = {
  status: string;
  job: {
    id: string;
    title: string;
    company_name: string;
  };
  count: number;
  applicants: Application[];
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

/* ============================================================
   AUTHENTICATED API FETCH
============================================================ */

function clearSessionAndRedirect() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("token_type");
  localStorage.removeItem("user");
  localStorage.removeItem("user_role");

  window.location.href = "/login";
}

async function authFetch(
  url: string,
  options: RequestInit = {},
) {
  const token =
    localStorage.getItem("access_token");

  if (!token) {
    clearSessionAndRedirect();

    throw new Error(
      "Authentication required.",
    );
  }

  const headers =
    new Headers(options.headers);

  headers.set(
    "Authorization",
    `Bearer ${token}`,
  );

  // Do not set Content-Type for FormData.
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set(
      "Content-Type",
      "application/json",
    );
  }

  const response =
    await fetch(
      url,
      {
        ...options,
        headers,
        cache:
          options.cache ||
          "no-store",
      },
    );

  if (
    response.status === 401 ||
    response.status === 403
  ) {
    clearSessionAndRedirect();

    throw new Error(
      "Your session has expired or you do not have permission to access this resource.",
    );
  }

  return response;
}

export default function RecruiterJobPage() {
  const params = useParams();
  const searchParams = useSearchParams();

  const jobId =
    typeof params.job_id === "string"
      ? params.job_id
      : "";

  const initialTab =
    searchParams.get("tab") === "applicants"
      ? "applicants"
      : "recommended";

  const [activeTab, setActiveTab] =
    useState<"recommended" | "applicants">(
      initialTab,
    );

  const [recommendations, setRecommendations] =
    useState<RecommendedCandidate[]>([]);

  const [applications, setApplications] =
    useState<Application[]>([]);

  const [loadingRecommendations, setLoadingRecommendations] =
    useState(true);

  const [loadingApplications, setLoadingApplications] =
    useState(false);

  const [runningDiscovery, setRunningDiscovery] =
    useState(false);

  const [error, setError] =
    useState("");

  const [message, setMessage] =
    useState("");

  const [jobTitle, setJobTitle] =
    useState("");

  const [companyName, setCompanyName] =
    useState("");

  useEffect(() => {
    if (!jobId) {
      return;
    }

    loadRecommended();

    if (initialTab === "applicants") {
      loadApplicants();
    }
  }, [jobId]);

  /* ==========================================================
     LOAD AI RECOMMENDED
  ========================================================== */

  const loadRecommended = async () => {
    setLoadingRecommendations(true);
    setError("");

    try {
      const response = await authFetch(
        `${API_BASE_URL}/discovery/jobs/${encodeURIComponent(
          jobId,
        )}/recommended`,
        {
          cache: "no-store",
        },
      );

      if (!response.ok) {
        const text =
          await response.text();

        throw new Error(
          text ||
            "Unable to load AI recommendations.",
        );
      }

      const data: DiscoveryResponse =
        await response.json();

      setRecommendations(
        data.results || [],
      );

      setJobTitle(
        data.job?.title || "",
      );

      setCompanyName(
        data.job?.company_name || "",
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load recommendations.",
      );
    } finally {
      setLoadingRecommendations(false);
    }
  };

  /* ==========================================================
     LOAD EMPLOYER APPLICANTS
  ========================================================== */

  const loadApplicants = async () => {
    setLoadingApplications(true);
    setError("");

    try {
      const response = await authFetch(
        `${API_BASE_URL}/employer/jobs/${encodeURIComponent(
          jobId,
        )}/applicants`,
        {
          cache: "no-store",
        },
      );

      if (!response.ok) {
        const text =
          await response.text();

        throw new Error(
          text ||
            "Unable to load applicants.",
        );
      }

      const data: ApplicantsResponse =
        await response.json();

      setApplications(
        data.applicants || [],
      );

      setJobTitle(
        data.job?.title || "",
      );

      setCompanyName(
        data.job?.company_name || "",
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load applicants.",
      );
    } finally {
      setLoadingApplications(false);
    }
  };

  /* ==========================================================
     RUN AI DISCOVERY
  ========================================================== */

  const runDiscovery = async () => {
    setRunningDiscovery(true);
    setError("");
    setMessage("");

    try {
      const response = await authFetch(
        `${API_BASE_URL}/discovery/jobs/${encodeURIComponent(
          jobId,
        )}/run?top_k=20`,
        {
          method: "POST",
        },
      );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Candidate discovery failed.",
        );
      }

      setMessage(
        `AI discovery completed. ${
          data.count ?? 0
        } candidates were evaluated.`,
      );

      await loadRecommended();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Candidate discovery failed.",
      );
    } finally {
      setRunningDiscovery(false);
    }
  };

  /* ==========================================================
     TAB SWITCH
  ========================================================== */

  const switchTab = (
    tab: "recommended" | "applicants",
  ) => {
    setActiveTab(tab);
    setError("");
    setMessage("");

    if (tab === "applicants") {
      loadApplicants();
    }
  };

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">
      <div className="mx-auto max-w-7xl">

        {/* ==================================================
            HEADER
        ================================================== */}

        <div className="mb-7">

          <Link
            href="/recruiter"
            className="text-sm font-semibold text-blue-600 hover:text-blue-700"
          >
            â† Back to Employer Marketplace
          </Link>

          <div className="mt-4">

            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Employer Workspace
            </p>

            <h1 className="mt-2 text-3xl font-bold text-slate-900 md:text-4xl">
              {jobTitle || "Job"}
            </h1>

            <p className="mt-1 text-slate-600">
              {companyName || "Company"}
            </p>

          </div>

        </div>

        {/* ==================================================
            ACTION BAR
        ================================================== */}

        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">

          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">

            <div>
              <p className="text-sm font-semibold text-slate-800">
                Candidate sourcing
              </p>

              <p className="mt-1 text-xs leading-5 text-slate-500">
                AI Recommended candidates come from platform
                discovery. Applicants are people who actually
                submitted an application.
              </p>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row">

              <Link
                href={`/recruiter/jobs/${encodeURIComponent(
                  jobId,
                )}/reels`}
                className="rounded-xl border border-slate-300 px-5 py-3 text-center text-sm font-semibold text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700"
              >
                Manage Job Reels
              </Link>

              <Link
                href="/recruiter/messages"
                className="rounded-xl border border-slate-300 px-5 py-3 text-center text-sm font-semibold text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700"
              >
                Messages
              </Link>

              <button
                type="button"
                onClick={runDiscovery}
                disabled={runningDiscovery}
                className="rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                {runningDiscovery
                  ? "Running AI Discovery..."
                  : "Run AI Discovery"}
              </button>

            </div>

          </div>

          {error && (
            <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

          {message && (
            <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
              {message}
            </div>
          )}

        </section>

        {/* ==================================================
            TABS
        ================================================== */}

        <section className="mt-6">

          <div className="flex gap-2 border-b border-slate-200">

            <TabButton
              active={
                activeTab === "recommended"
              }
              onClick={() =>
                switchTab(
                  "recommended",
                )
              }
            >
              AI Recommended

              <CountBadge
                value={
                  recommendations.length
                }
              />
            </TabButton>

            <TabButton
              active={
                activeTab === "applicants"
              }
              onClick={() =>
                switchTab(
                  "applicants",
                )
              }
            >
              Applicants

              <CountBadge
                value={
                  applications.length
                }
              />
            </TabButton>

          </div>

        </section>

        {/* ==================================================
            AI RECOMMENDED
        ================================================== */}

        {activeTab === "recommended" && (
          <section className="mt-6">

            {loadingRecommendations ? (
              <LoadingBox
                text="Loading AI recommendations..."
              />
            ) : recommendations.length === 0 ? (
              <EmptyBox
                title="No AI recommendations yet"
                message="Run AI Discovery to search eligible and discoverable platform candidates."
              />
            ) : (
              <div className="space-y-5">

                {recommendations.map(
                  (candidate) => (
                    <RecommendationCard
                      key={
                        candidate.match_id
                      }
                      candidate={
                        candidate
                      }
                    />
                  ),
                )}

              </div>
            )}

          </section>
        )}

        {/* ==================================================
            APPLICANTS
        ================================================== */}

        {activeTab === "applicants" && (
          <section className="mt-6">

            {loadingApplications ? (
              <LoadingBox
                text="Loading applicants..."
              />
            ) : applications.length === 0 ? (
              <EmptyBox
                title="No applicants yet"
                message="Candidates who actually apply to this job will appear here."
              />
            ) : (
              <div className="space-y-4">

                {applications.map(
                  (application) => (
                    <ApplicantCard
                      key={
                        application.application_id
                      }
                      application={
                        application
                      }
                      onStatusChanged={
                        loadApplicants
                      }
                    />
                  ),
                )}

              </div>
            )}

          </section>
        )}

      </div>
    </main>
  );
}


/* ============================================================
   AI RECOMMENDATION CARD
============================================================ */

function RecommendationCard({
  candidate,
}: {
  candidate: RecommendedCandidate;
}) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

      <div className="flex flex-col gap-5 xl:flex-row xl:items-start xl:justify-between">

        <div className="min-w-0">

          <div className="flex flex-wrap items-center gap-3">

            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-50 text-sm font-bold text-blue-700">
              #{candidate.rank}
            </span>

            <h2 className="text-xl font-bold text-slate-900">
              {candidate.candidate_name ||
                "Unnamed Candidate"}
            </h2>

            {candidate.eligible ? (
              <span className="rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700">
                Eligible
              </span>
            ) : (
              <span className="rounded-full bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700">
                Missing Requirements
              </span>
            )}

          </div>

          <p className="mt-2 text-sm text-slate-500">
            {candidate.location ||
              "Location not provided"}
          </p>

        </div>

        <div className="rounded-2xl bg-blue-50 px-7 py-4 text-center">

          <p className="text-xs font-semibold uppercase tracking-wide text-blue-600">
            Match Score
          </p>

          <p className="mt-1 text-3xl font-bold text-blue-700">
            {formatScore(
              candidate.score,
            )}
            %
          </p>

        </div>

      </div>

      <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">

        <Metric
          label="Semantic"
          value={formatDecimal(
            candidate.semantic_score,
          )}
        />

        <Metric
          label="Reranker"
          value={formatDecimal(
            candidate.reranker_score,
          )}
        />

        <Metric
          label="Requirements"
          value={
            candidate.requirement_score !=
            null
              ? `${Math.round(
                  candidate.requirement_score,
                )}%`
              : "â€”"
          }
        />

        <Metric
          label="Relevant Experience"
          value={
            candidate.relevant_experience_years !=
            null
              ? `${candidate.relevant_experience_years.toFixed(
                  1,
                )} yrs`
              : "â€”"
          }
        />

      </div>

      <div className="mt-6 rounded-xl bg-slate-50 p-4">

        <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
          Resume used
        </p>

        <p className="mt-1 text-sm font-semibold text-slate-800">
          {candidate.resume_filename ||
            candidate.resume_id ||
            "Resume not available"}
        </p>

        {candidate.resume_version !=
          null && (
          <p className="mt-1 text-xs text-slate-500">
            Version{" "}
            {candidate.resume_version}
          </p>
        )}

      </div>

      <div className="mt-6">

        <h3 className="text-sm font-semibold text-slate-800">
          Requirement Checks
        </h3>

        <div className="mt-3 grid gap-3 md:grid-cols-2">

          {candidate.requirement_checks.map(
            (check, index) => (
              <div
                key={`${check.requirement}-${index}`}
                className="rounded-xl border border-slate-200 p-4"
              >

                <div className="flex items-start justify-between gap-3">

                  <div>

                    <p className="font-medium text-slate-800">
                      {check.requirement}
                    </p>

                    <p className="mt-1 text-xs text-slate-500">
                      Required:{" "}
                      {check.required_value ||
                        "â€”"}
                    </p>

                    <p className="mt-1 text-xs text-slate-500">
                      Candidate:{" "}
                      {check.candidate_value ||
                        "â€”"}
                    </p>

                  </div>

                  <StatusPill
                    status={
                      check.status
                    }
                  />

                </div>

                {check.reason && (
                  <p className="mt-3 text-xs leading-5 text-slate-500">
                    {check.reason}
                  </p>
                )}

              </div>
            ),
          )}

        </div>

      </div>

      {candidate.missing_requirements
        .length > 0 && (
        <div className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4">

          <p className="text-sm font-semibold text-red-700">
            Missing Requirements
          </p>

          <div className="mt-2 flex flex-wrap gap-2">

            {candidate.missing_requirements.map(
              (requirement) => (
                <span
                  key={requirement}
                  className="rounded-full bg-white px-3 py-1.5 text-xs font-medium text-red-700"
                >
                  {requirement}
                </span>
              ),
            )}

          </div>

        </div>
      )}

      {candidate.evidence.length > 0 && (
        <div className="mt-6">

          <h3 className="text-sm font-semibold text-slate-800">
            Evidence
          </h3>

          <div className="mt-3 space-y-2">

            {candidate.evidence
              .slice(0, 5)
              .map(
                (evidence, index) => (
                  <div
                    key={index}
                    className="rounded-xl border border-slate-200 p-4"
                  >

                    <p className="text-sm leading-6 text-slate-700">
                      â€œ{evidence.text}â€
                    </p>

                    <p className="mt-2 text-xs text-slate-400">
                      {evidence.source_type}

                      {evidence.section
                        ? ` â€¢ ${evidence.section}`
                        : ""}

                      {evidence.page != null
                        ? ` â€¢ Page ${evidence.page}`
                        : ""}
                    </p>

                  </div>
                ),
              )}

          </div>

        </div>
      )}

    </article>
  );
}


/* ============================================================
   APPLICANT CARD
============================================================ */

function ApplicantCard({
  application,
  onStatusChanged,
}: {
  application: Application;
  onStatusChanged: () => void;
}) {
  const [status, setStatus] =
    useState(
      application.status ||
        "submitted",
    );

  const [updating, setUpdating] =
    useState(false);

  const [error, setError] =
    useState("");

  const updateStatus = async (
    newStatus: string,
  ) => {
    setUpdating(true);
    setError("");

    try {
      const response = await authFetch(
        `${API_BASE_URL}/employer/applications/${encodeURIComponent(
          application.application_id,
        )}/status?status=${encodeURIComponent(
          newStatus,
        )}`,
        {
          method: "PATCH",
        },
      );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to update application.",
        );
      }

      setStatus(
        data.new_status ||
          newStatus,
      );

      onStatusChanged();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update application.",
      );
    } finally {
      setUpdating(false);
    }
  };

  const skills =
    normalizeSkills(
      application.skills,
    );

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

      {/* Applicant header */}

      <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">

        <div className="min-w-0">

          <div className="flex flex-wrap items-center gap-3">

            <h2 className="text-xl font-bold text-slate-900">
              {application.candidate_name ||
                "Unnamed Candidate"}
            </h2>

            <StatusPill
              status={status}
            />

            <Link
              href={`/recruiter/messages?candidate_id=${encodeURIComponent(
                application.candidate_id,
              )}&job_id=${encodeURIComponent(
                application.job_id,
              )}&application_id=${encodeURIComponent(
                application.application_id,
              )}`}
              className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700"
            >
              Message Candidate
            </Link>

          </div>

          <p className="mt-1 text-sm text-slate-500">
            {application.location ||
              "Location not provided"}
          </p>

        </div>

        <div className="rounded-xl bg-slate-50 px-4 py-3">

          <p className="text-xs uppercase tracking-wide text-slate-400">
            Resume Submitted
          </p>

          <p className="mt-1 text-sm font-semibold text-slate-800">
            {application.resume_filename ||
              "Resume unavailable"}
          </p>

          <p className="text-xs text-slate-500">
            Version{" "}
            {application.resume_version}
          </p>

        </div>

      </div>

      {/* Candidate information */}

      <div className="mt-5 grid gap-3 md:grid-cols-3">

        <Metric
          label="Email"
          value={
            application.email ||
            "â€”"
          }
        />

        <Metric
          label="Phone"
          value={
            application.phone ||
            "â€”"
          }
        />

        <Metric
          label="Applied"
          value={formatDate(
            application.created_at,
          )}
        />

      </div>

      {/* Skills */}

      <div className="mt-5">

        <p className="text-sm font-semibold text-slate-800">
          Skills
        </p>

        <div className="mt-2 flex flex-wrap gap-2">

          {skills.length > 0 ? (
            skills
              .slice(0, 12)
              .map((skill) => (
                <Tag
                  key={skill}
                  text={skill}
                />
              ))
          ) : (
            <span className="text-sm text-slate-500">
              No skills available
            </span>
          )}

        </div>

      </div>

      {/* Summary */}

      {application.summary && (
        <div className="mt-5 rounded-xl bg-slate-50 p-4">

          <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
            Profile Summary
          </p>

          <p className="mt-2 text-sm leading-6 text-slate-600">
            {application.summary}
          </p>

        </div>
      )}

      {/* Hiring stage */}

      <div className="mt-6 border-t border-slate-100 pt-5">

        <p className="text-sm font-semibold text-slate-800">
          Hiring Stage
        </p>

        <div className="mt-3 flex flex-wrap gap-2">

          {[
            "under_review",
            "shortlisted",
            "interview",
            "offer",
            "rejected",
          ].map(
            (stage) => (
              <button
                key={stage}
                type="button"
                disabled={updating}
                onClick={() =>
                  updateStatus(
                    stage,
                  )
                }
                className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                  status === stage
                    ? "bg-blue-600 text-white"
                    : "border border-slate-300 text-slate-700 hover:bg-slate-50"
                } disabled:cursor-not-allowed disabled:opacity-50`}
              >
                {formatStage(stage)}
              </button>
            ),
          )}

        </div>

        {updating && (
          <p className="mt-3 text-xs text-slate-500">
            Updating application...
          </p>
        )}

        {error && (
          <div className="mt-3 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
            {error}
          </div>
        )}

      </div>

      {/* Application ID */}

      <div className="mt-5 rounded-xl border border-slate-100 bg-slate-50 p-3">

        <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
          Application ID
        </p>

        <p className="mt-1 break-all text-xs text-slate-600">
          {application.application_id}
        </p>

      </div>

    </article>
  );
}


/* ============================================================
   SKILL NORMALIZER
============================================================ */

function normalizeSkills(
  value: unknown,
): string[] {
  if (Array.isArray(value)) {
    return value
      .map((item) =>
        String(item).trim(),
      )
      .filter(Boolean);
  }

  if (typeof value === "string") {
    const text = value.trim();

    if (!text) {
      return [];
    }

    if (
      text.startsWith("[") &&
      text.endsWith("]")
    ) {
      try {
        const parsed =
          JSON.parse(text);

        if (Array.isArray(parsed)) {
          return parsed
            .map((item) =>
              String(item).trim(),
            )
            .filter(Boolean);
        }
      } catch {
        // Fall through.
      }
    }

    return text
      .split(",")
      .map((item) =>
        item.trim(),
      )
      .filter(Boolean);
  }

  return [];
}


/* ============================================================
   UI HELPERS
============================================================ */

function TabButton({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex items-center gap-2 border-b-2 px-5 py-3 text-sm font-semibold transition ${
        active
          ? "border-blue-600 text-blue-700"
          : "border-transparent text-slate-500 hover:text-slate-700"
      }`}
    >
      {children}
    </button>
  );
}

function CountBadge({
  value,
}: {
  value: number;
}) {
  return (
    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs">
      {value}
    </span>
  );
}

function Metric({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl bg-slate-50 p-4">

      <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
        {label}
      </p>

      <p className="mt-1 break-words text-sm font-semibold text-slate-700">
        {value}
      </p>

    </div>
  );
}

function StatusPill({
  status,
}: {
  status: string;
}) {
  const normalized =
    status.toLowerCase();

  let className =
    "bg-slate-100 text-slate-600";

  if (
    normalized === "pass" ||
    normalized === "shortlisted" ||
    normalized === "offer"
  ) {
    className =
      "bg-emerald-50 text-emerald-700";
  }

  if (
    normalized === "fail" ||
    normalized === "rejected"
  ) {
    className =
      "bg-red-50 text-red-700";
  }

  if (
    normalized === "needs_review" ||
    normalized === "under_review"
  ) {
    className =
      "bg-amber-50 text-amber-700";
  }

  if (
    normalized === "submitted" ||
    normalized === "interview"
  ) {
    className =
      "bg-blue-50 text-blue-700";
  }

  return (
    <span
      className={`rounded-full px-3 py-1.5 text-xs font-semibold ${className}`}
    >
      {formatStage(status)}
    </span>
  );
}

function Tag({
  text,
}: {
  text: string;
}) {
  return (
    <span className="rounded-full bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600">
      {text}
    </span>
  );
}

function formatScore(
  value: number,
) {
  return Number.isFinite(value)
    ? value.toFixed(1)
    : "0.0";
}

function formatDecimal(
  value?: number | null,
) {
  return value != null &&
    Number.isFinite(value)
    ? value.toFixed(2)
    : "â€”";
}

function formatDate(
  value: string,
) {
  if (!value) {
    return "â€”";
  }

  const date =
    new Date(value);

  if (
    Number.isNaN(
      date.getTime(),
    )
  ) {
    return value;
  }

  return date.toLocaleDateString(
    undefined,
    {
      day: "numeric",
      month: "short",
      year: "numeric",
    },
  );
}

function formatStage(
  value: string,
) {
  return value
    .replaceAll("_", " ")
    .replace(
      /\b\w/g,
      (letter) =>
        letter.toUpperCase(),
    );
}

function LoadingBox({
  text,
}: {
  text: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
      <p className="text-sm text-slate-500">
        {text}
      </p>
    </div>
  );
}

function EmptyBox({
  title,
  message,
}: {
  title: string;
  message: string;
}) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">

      <h2 className="text-xl font-semibold text-slate-800">
        {title}
      </h2>

      <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-slate-500">
        {message}
      </p>

    </div>
  );
}

