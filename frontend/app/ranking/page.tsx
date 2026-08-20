"use client";

import { ChangeEvent, useState } from "react";

type RequirementCheck = {
  requirement: string;
  status: "pass" | "fail" | "needs_review";
  candidate_value?: string | null;
  required_value?: string | null;
};

type Evidence = {
  text: string;
  source_type?: string;
  page?: number | null;
  section?: string | null;
};

type RankingResult = {
  rank: number;
  candidate_id: string;
  candidate_name: string;
  score: number;
  eligible: boolean;
  semantic_score: number;
  lexical_score: number;
  reranker_score: number;
  requirement_score: number;
  relevant_experience_years: number;
  requirement_checks: RequirementCheck[];
  missing_requirements: string[];
  evidence: Evidence[];
};

type RankingResponse = {
  status: string;
  request_id: string;
  candidate_count: number;
  job: {
    filename: string;
    title: string;
    location: string;
    work_mode: string | null;
    requirements: {
      type: string;
      name: string;
      priority: string;
      minimum_years: number | null;
    }[];
  };
  results: RankingResult[];
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

const MAX_RESUMES = 20;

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

export default function RankingPage() {
  const [jobFile, setJobFile] =
    useState<File | null>(null);

  const [resumeFiles, setResumeFiles] =
    useState<File[]>([]);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  const [response, setResponse] =
    useState<RankingResponse | null>(null);

  const [selected, setSelected] =
    useState<RankingResult | null>(null);

  // ==========================================================
  // JOB FILE
  // ==========================================================

  const handleJobChange = (
    event: ChangeEvent<HTMLInputElement>,
  ) => {
    const file =
      event.target.files?.[0] ?? null;

    setJobFile(file);
    setError("");
    setResponse(null);
    setSelected(null);

    // Allow selecting the same file again later.
    event.target.value = "";
  };

  // ==========================================================
  // ADD RESUMES
  // ==========================================================

  const handleResumeChange = (
    event: ChangeEvent<HTMLInputElement>,
  ) => {
    const newFiles = Array.from(
      event.target.files ?? [],
    );

    if (newFiles.length === 0) {
      return;
    }

    setResumeFiles((previous) => {
      const existingKeys = new Set(
        previous.map(
          (file) =>
            `${file.name}-${file.size}-${file.lastModified}`,
        ),
      );

      const uniqueFiles = newFiles.filter(
        (file) =>
          !existingKeys.has(
            `${file.name}-${file.size}-${file.lastModified}`,
          ),
      );

      return [
        ...previous,
        ...uniqueFiles,
      ].slice(0, MAX_RESUMES);
    });

    setError("");
    setResponse(null);
    setSelected(null);

    // Reset input so the same file can be selected again.
    event.target.value = "";
  };

  // ==========================================================
  // REMOVE ONE RESUME
  // ==========================================================

  const removeResume = (
    indexToRemove: number,
  ) => {
    setResumeFiles((previous) =>
      previous.filter(
        (_, index) =>
          index !== indexToRemove,
      ),
    );

    setResponse(null);
    setSelected(null);
    setError("");
  };

  // ==========================================================
  // REMOVE ALL RESUMES
  // ==========================================================

  const clearResumes = () => {
    setResumeFiles([]);
    setResponse(null);
    setSelected(null);
    setError("");
  };

  // ==========================================================
  // RUN RANKING
  // ==========================================================

  const runRanking = async () => {
    if (!jobFile) {
      setError(
        "Please select a job description first.",
      );
      return;
    }

    if (resumeFiles.length === 0) {
      setError(
        "Please add at least one candidate resume.",
      );
      return;
    }

    setLoading(true);
    setError("");
    setResponse(null);
    setSelected(null);

    try {
      const formData = new FormData();

      formData.append(
        "job_file",
        jobFile,
      );

      resumeFiles.forEach((file) => {
        formData.append(
          "resumes",
          file,
        );
      });

      const result = await authFetch(
        `${API_BASE_URL}/recruiter/rank-documents`,
        {
          method: "POST",
          body: formData,
        },
      );

      if (!result.ok) {
        const message =
          await result.text();

        throw new Error(
          message ||
            "Candidate ranking failed.",
        );
      }

      const data: RankingResponse =
        await result.json();

      setResponse(data);

      if (data.results.length > 0) {
        setSelected(
          data.results[0],
        );
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to run candidate ranking.",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">
      <div className="mx-auto max-w-7xl">

        {/* ====================================================
            HEADER
        ==================================================== */}

        <div className="mb-8">
          <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
            Recruiter Workspace
          </p>

          <h1 className="mt-2 text-4xl font-bold text-slate-900">
            Resume Ranking
          </h1>

          <p className="mt-3 max-w-3xl text-slate-600">
            Upload a job description and multiple candidate
            resumes. The platform extracts, retrieves,
            reranks, validates requirements and produces
            an explainable candidate ranking.
          </p>
        </div>

        {/* ====================================================
            UPLOAD PANEL
        ==================================================== */}

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

          <div className="grid gap-6 md:grid-cols-2">

            {/* JOB */}
            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Job Description
              </label>

              <label className="flex cursor-pointer items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center transition hover:border-blue-400 hover:bg-blue-50">

                <div>
                  <p className="font-semibold text-slate-800">
                    + Choose Job Description
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    PDF, DOCX, XLSX, XLS or image
                  </p>

                  <input
                    type="file"
                    accept=".pdf,.docx,.xlsx,.xls,.png,.jpg,.jpeg,.webp"
                    onChange={handleJobChange}
                    className="hidden"
                  />
                </div>

              </label>

              {jobFile && (
                <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3">

                  <p className="text-xs font-medium text-slate-500">
                    Selected job description
                  </p>

                  <p className="mt-1 truncate text-sm font-semibold text-slate-800">
                    {jobFile.name}
                  </p>

                </div>
              )}
            </div>

            {/* RESUMES */}
            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Candidate Resumes
              </label>

              <label className="flex cursor-pointer items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center transition hover:border-blue-400 hover:bg-blue-50">

                <div>
                  <p className="font-semibold text-slate-800">
                    + Add Resumes
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    Select one or more candidate files
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    Maximum {MAX_RESUMES} per ranking run
                  </p>

                  <input
                    type="file"
                    multiple
                    accept=".pdf,.docx,.xlsx,.xls,.png,.jpg,.jpeg,.webp"
                    onChange={handleResumeChange}
                    className="hidden"
                  />
                </div>

              </label>

              {resumeFiles.length > 0 && (
                <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4">

                  {/* HEADER */}
                  <div className="mb-3 flex items-center justify-between gap-3">

                    <div>
                      <p className="text-sm font-semibold text-slate-800">
                        Selected Resumes
                      </p>

                      <p className="text-xs text-slate-500">
                        Keep adding files using the button above.
                      </p>
                    </div>

                    <div className="flex items-center gap-2">

                      <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
                        {resumeFiles.length}/{MAX_RESUMES}
                      </span>

                      <button
                        type="button"
                        onClick={clearResumes}
                        className="rounded-lg px-3 py-1 text-xs font-medium text-red-600 transition hover:bg-red-50"
                      >
                        Clear all
                      </button>

                    </div>
                  </div>

                  {/* FILE LIST */}
                  <div className="space-y-2">

                    {resumeFiles.map(
                      (file, index) => (
                        <div
                          key={`${file.name}-${file.size}-${file.lastModified}`}
                          className="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-3"
                        >

                          <div className="min-w-0">

                            <p className="truncate text-sm font-medium text-slate-800">
                              {index + 1}.{" "}
                              {file.name}
                            </p>

                            <p className="mt-0.5 text-xs text-slate-400">
                              {(
                                file.size /
                                1024 /
                                1024
                              ).toFixed(2)}{" "}
                              MB
                            </p>

                          </div>

                          <button
                            type="button"
                            onClick={() =>
                              removeResume(index)
                            }
                            className="shrink-0 rounded-lg px-3 py-1.5 text-sm font-medium text-red-600 transition hover:bg-red-50"
                          >
                            Remove
                          </button>

                        </div>
                      ),
                    )}

                  </div>
                </div>
              )}

            </div>
          </div>

          {/* ACTION BUTTON */}
          <button
            type="button"
            onClick={runRanking}
            disabled={
              loading ||
              !jobFile ||
              resumeFiles.length === 0
            }
            className="mt-6 rounded-xl bg-blue-600 px-7 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {loading
              ? "Processing & Ranking..."
              : "Rank Candidates"}
          </button>

          {/* PROGRESS */}
          {loading && (
            <div className="mt-4 rounded-xl bg-blue-50 p-4 text-sm text-blue-700">

              <div className="flex items-center gap-3">

                <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-200 border-t-blue-600" />

                <div>
                  <p className="font-medium">
                    Processing candidate documents...
                  </p>

                  <p className="mt-1 text-xs text-blue-600">
                    Parsing â†’ extracting â†’ semantic search
                    â†’ reranking â†’ requirement validation
                  </p>
                </div>

              </div>

            </div>
          )}

          {/* ERROR */}
          {error && (
            <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

        </section>

        {/* ====================================================
            RESULTS
        ==================================================== */}

        {response && (
          <div className="mt-8">

            {/* JOB SUMMARY */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

              <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">

                <div>
                  <p className="text-sm text-slate-500">
                    Job
                  </p>

                  <h2 className="mt-1 text-2xl font-bold text-slate-900">
                    {response.job.title}
                  </h2>

                  <p className="mt-1 text-sm text-slate-500">
                    {response.job.location ||
                      "Location not specified"}

                    {response.job.work_mode
                      ? ` â€¢ ${response.job.work_mode}`
                      : ""}
                  </p>
                </div>

                <div className="rounded-xl bg-slate-50 px-4 py-3">
                  <p className="text-xs text-slate-500">
                    Candidates processed
                  </p>

                  <p className="text-2xl font-bold text-slate-900">
                    {response.candidate_count}
                  </p>
                </div>

              </div>

              <div className="mt-5 flex flex-wrap gap-2">

                {response.job.requirements.map(
                  (requirement, index) => (
                    <span
                      key={`${requirement.name}-${index}`}
                      className="rounded-full bg-blue-50 px-3 py-1.5 text-xs font-medium text-blue-700"
                    >
                      {requirement.name}
                    </span>
                  ),
                )}

              </div>

            </section>

            {/* RANKING GRID */}
            <div className="mt-6 grid gap-6 lg:grid-cols-[400px_1fr]">

              {/* CANDIDATE LIST */}
              <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">

                <h2 className="text-lg font-semibold text-slate-900">
                  Ranked Candidates
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Best candidates appear first.
                </p>

                <div className="mt-4 space-y-3">

                  {response.results.length === 0 ? (
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-700">
                      No candidates could be ranked from
                      the uploaded documents.
                    </div>
                  ) : (
                    response.results.map(
                      (result) => (
                        <button
                          type="button"
                          key={result.candidate_id}
                          onClick={() =>
                            setSelected(result)
                          }
                          className={`w-full rounded-xl border p-4 text-left transition ${
                            selected?.candidate_id ===
                            result.candidate_id
                              ? "border-blue-500 bg-blue-50"
                              : "border-slate-200 hover:bg-slate-50"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-3">

                            <div className="min-w-0">

                              <div className="flex items-center gap-3">

                                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs font-bold text-slate-700">
                                  #{result.rank}
                                </span>

                                <span className="truncate font-semibold text-slate-900">
                                  {result.candidate_name ||
                                    "Unnamed candidate"}
                                </span>

                              </div>

                              <p
                                className={`mt-2 text-xs font-medium ${
                                  result.eligible
                                    ? "text-emerald-600"
                                    : "text-red-600"
                                }`}
                              >
                                {result.eligible
                                  ? "Eligible"
                                  : "Mandatory requirement failed"}
                              </p>

                            </div>

                            <span
                              className={`shrink-0 text-xl font-bold ${
                                result.eligible
                                  ? "text-emerald-600"
                                  : "text-slate-400"
                              }`}
                            >
                              {result.score.toFixed(1)}%
                            </span>

                          </div>
                        </button>
                      ),
                    )
                  )}

                </div>
              </section>

              {/* DETAILS */}
              {selected && (
                <CandidateDetails
                  result={selected}
                />
              )}

            </div>
          </div>
        )}

      </div>
    </main>
  );
}

/* ============================================================
   CANDIDATE DETAILS
============================================================ */

function CandidateDetails({
  result,
}: {
  result: RankingResult;
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

      <div className="flex flex-col gap-5 border-b border-slate-200 pb-6 md:flex-row md:items-center md:justify-between">

        <div>
          <p className="text-sm text-slate-500">
            Candidate #{result.rank}
          </p>

          <h2 className="mt-1 text-3xl font-bold text-slate-900">
            {result.candidate_name ||
              "Unnamed candidate"}
          </h2>

          <p
            className={`mt-2 font-medium ${
              result.eligible
                ? "text-emerald-600"
                : "text-red-600"
            }`}
          >
            {result.eligible
              ? "Eligible for this role"
              : "Mandatory requirements not satisfied"}
          </p>
        </div>

        <div className="rounded-2xl bg-slate-50 px-7 py-4 text-center">

          <p className="text-xs uppercase tracking-wider text-slate-500">
            Match Score
          </p>

          <p
            className={`mt-1 text-4xl font-bold ${
              result.eligible
                ? "text-emerald-600"
                : "text-slate-400"
            }`}
          >
            {result.score.toFixed(1)}%
          </p>

        </div>

      </div>

      {/* SCORE BREAKDOWN */}

      <div className="mt-6 grid gap-3 sm:grid-cols-4">

        <ScoreBox
          label="Semantic"
          value={
            result.semantic_score * 100
          }
        />

        <ScoreBox
          label="Lexical"
          value={
            result.lexical_score * 100
          }
        />

        <ScoreBox
          label="Reranker"
          value={
            result.reranker_score * 100
          }
        />

        <ScoreBox
          label="Requirements"
          value={
            result.requirement_score
          }
        />

      </div>

      {/* EXPERIENCE */}

      <div className="mt-6 rounded-xl border border-slate-200 p-5">

        <p className="text-sm text-slate-500">
          Relevant Experience
        </p>

        <p className="mt-1 text-2xl font-bold text-slate-900">
          {result.relevant_experience_years.toFixed(
            1,
          )}{" "}
          years
        </p>

      </div>

      {/* REQUIREMENT CHECKS */}

      <div className="mt-6">

        <h3 className="text-lg font-semibold text-slate-900">
          Requirement Checks
        </h3>

        <div className="mt-3 space-y-3">

          {result.requirement_checks.map(
            (check, index) => (
              <div
                key={`${check.requirement}-${index}`}
                className="flex flex-col gap-3 rounded-xl border border-slate-200 p-4 md:flex-row md:items-center md:justify-between"
              >

                <div>

                  <p className="font-medium text-slate-900">
                    {check.requirement}
                  </p>

                  {check.candidate_value && (
                    <p className="mt-1 text-xs text-slate-500">
                      Candidate:{" "}
                      {check.candidate_value}
                    </p>
                  )}

                  {check.required_value && (
                    <p className="mt-1 text-xs text-slate-400">
                      Required:{" "}
                      {check.required_value}
                    </p>
                  )}

                </div>

                <StatusBadge
                  status={check.status}
                />

              </div>
            ),
          )}

        </div>

      </div>

      {/* MISSING REQUIREMENTS */}

      {result.missing_requirements.length >
        0 && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-5">

          <h3 className="font-semibold text-red-800">
            Missing / Review Requirements
          </h3>

          <div className="mt-3 flex flex-wrap gap-2">

            {result.missing_requirements.map(
              (item) => (
                <span
                  key={item}
                  className="rounded-full bg-white px-3 py-1.5 text-sm font-medium text-red-700"
                >
                  {item}
                </span>
              ),
            )}

          </div>

        </div>
      )}

      {/* EVIDENCE */}

      <div className="mt-6">

        <h3 className="text-lg font-semibold text-slate-900">
          Evidence
        </h3>

        <div className="mt-3 space-y-3">

          {result.evidence.length === 0 ? (
            <p className="text-sm text-slate-500">
              No evidence available.
            </p>
          ) : (
            result.evidence.map(
              (evidence, index) => (
                <div
                  key={`${evidence.text}-${index}`}
                  className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                >

                  <p className="text-sm leading-6 text-slate-700">
                    {evidence.text}
                  </p>

                  <div className="mt-2 text-xs text-slate-400">
                    {evidence.section
                      ? `Section: ${evidence.section}`
                      : evidence.source_type || ""}
                  </div>

                </div>
              ),
            )
          )}

        </div>

      </div>

    </section>
  );
}

/* ============================================================
   SCORE BOX
============================================================ */

function ScoreBox({
  label,
  value,
}: {
  label: string;
  value: number;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">

      <p className="text-xs font-medium text-slate-500">
        {label}
      </p>

      <p className="mt-1 text-xl font-bold text-slate-900">
        {value.toFixed(1)}%
      </p>

    </div>
  );
}

/* ============================================================
   STATUS BADGE
============================================================ */

function StatusBadge({
  status,
}: {
  status: RequirementCheck["status"];
}) {
  const styles = {
    pass:
      "bg-emerald-50 text-emerald-700",
    fail:
      "bg-red-50 text-red-700",
    needs_review:
      "bg-amber-50 text-amber-700",
  };

  const labels = {
    pass: "PASS",
    fail: "FAIL",
    needs_review: "NEEDS REVIEW",
  };

  return (
    <span
      className={`rounded-full px-3 py-1.5 text-xs font-semibold ${styles[status]}`}
    >
      {labels[status]}
    </span>
  );
}

