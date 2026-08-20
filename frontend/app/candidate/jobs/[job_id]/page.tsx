"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";


type JobRequirement = {
  type: string;
  name: string;
  priority: string;
  minimum_years?: number | null;
};


type Job = {
  id: string;
  title: string;
  company_name: string;
  domain?: string | null;
  location: string;
  work_mode?: string | null;
  employment_type?: string | null;
  salary?: string | null;
  responsibilities: string[];
  requirements: JobRequirement[];
  preferred_requirements: string[];
  description: string;
};


type Resume = {
  id: string;
  candidate_id?: string;
  filename: string;
  version: number;
  active: boolean;
  document_type: string;
  created_at: string;
};


const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

const CANDIDATE_ID =
  "demo-candidate-001";


/* ============================================================
   AUTHENTICATED FETCH
============================================================ */

async function authenticatedFetch(
  url: string,
  options: RequestInit = {},
) {
  const token =
    localStorage.getItem(
      "access_token",
    );

  if (!token) {
    window.location.href =
      "/login";

    throw new Error(
      "Authentication required.",
    );
  }

  const headers = new Headers(
    options.headers,
  );

  headers.set(
    "Authorization",
    `Bearer ${token}`,
  );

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


function clearSessionAndRedirect() {
  localStorage.removeItem(
    "access_token",
  );

  localStorage.removeItem(
    "token_type",
  );

  localStorage.removeItem(
    "user",
  );

  localStorage.removeItem(
    "user_role",
  );

  window.location.href =
    "/login";
}


export default function JobDetailsPage() {
  const params = useParams();

  const jobId =
    typeof params.job_id ===
    "string"
      ? params.job_id
      : "";

  const [job, setJob] =
    useState<Job | null>(null);

  const [resumes, setResumes] =
    useState<Resume[]>([]);

  const [selectedResumeId, setSelectedResumeId] =
    useState("");

  const [loading, setLoading] =
    useState(true);

  const [applying, setApplying] =
    useState(false);

  const [error, setError] =
    useState("");

  const [message, setMessage] =
    useState("");


  // ==========================================================
  // LOAD JOB + RESUMES
  // ==========================================================

  useEffect(() => {
    if (!jobId) {
      return;
    }

    void loadJob();
    void loadResumes();
  }, [jobId]);


  const loadJob = async () => {
    try {
      const response =
        await fetch(
          `${API_BASE_URL}/jobs/${encodeURIComponent(
            jobId,
          )}`,
          {
            cache: "no-store",
          },
        );

      if (!response.ok) {
        const text =
          await response.text();

        throw new Error(
          text ||
            "Unable to load this job.",
        );
      }

      const data: Job =
        await response.json();

      setJob(data);

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load job.",
      );
    } finally {
      setLoading(false);
    }
  };


  const loadResumes = async () => {
    try {
      const response =
        await authenticatedFetch(
          `${API_BASE_URL}/candidate/resumes?candidate_id=${encodeURIComponent(
            CANDIDATE_ID,
          )}`,
        );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load resumes.",
          ),
        );
      }

      const activeResumes =
        (data.resumes || []).filter(
          (resume: Resume) =>
            resume.active === true,
        );

      setResumes(
        activeResumes,
      );

      if (
        activeResumes.length >
        0
      ) {
        setSelectedResumeId(
          activeResumes[0].id,
        );
      }

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load resumes.",
      );
    }
  };


  // ==========================================================
  // APPLY
  // ==========================================================

  const handleApply =
    async () => {
      if (!job) {
        return;
      }

      if (!selectedResumeId) {
        setError(
          "Please select a resume before applying.",
        );

        return;
      }

      setApplying(true);
      setError("");
      setMessage("");

      try {
        const response =
          await authenticatedFetch(
            `${API_BASE_URL}/applications/jobs/${encodeURIComponent(
              job.id,
            )}/apply?candidate_id=${encodeURIComponent(
              CANDIDATE_ID,
            )}&resume_id=${encodeURIComponent(
              selectedResumeId,
            )}`,
            {
              method: "POST",
            },
          );

        const data =
          await response.json();

        if (!response.ok) {

          if (
            response.status ===
              409 &&
            typeof data.detail ===
              "object"
          ) {
            throw new Error(
              `${data.detail.message} Application ID: ${data.detail.application_id}`,
            );
          }

          throw new Error(
            getError(
              data.detail,
              "Application failed.",
            ),
          );
        }

        const selectedResume =
          resumes.find(
            (resume) =>
              resume.id ===
              selectedResumeId,
          );

        setMessage(
          `Application submitted successfully. Resume: ${
            selectedResume?.filename ||
            data.resume_filename ||
            "Selected resume"
          } (Version ${
            selectedResume?.version ||
            data.resume_version ||
            "—"
          }).`,
        );

      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to submit application.",
        );
      } finally {
        setApplying(false);
      }
    };


  // ==========================================================
  // LOADING
  // ==========================================================

  if (loading) {
    return (
      <main className="min-h-screen bg-slate-50 px-5 py-10">

        <div className="mx-auto max-w-5xl rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">

          <p className="text-sm text-slate-500">
            Loading job...
          </p>

        </div>

      </main>
    );
  }


  // ==========================================================
  // JOB NOT FOUND
  // ==========================================================

  if (!job) {
    return (
      <main className="min-h-screen bg-slate-50 px-5 py-10">

        <div className="mx-auto max-w-5xl">

          <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-red-700">
            {error ||
              "Job not found."}
          </div>

          <Link
            href="/candidate/jobs"
            className="mt-4 inline-block text-sm font-semibold text-blue-600"
          >
            ← Back to Jobs
          </Link>

        </div>

      </main>
    );
  }


  // ==========================================================
  // MAIN PAGE
  // ==========================================================

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">

      <div className="mx-auto max-w-6xl">

        <Link
          href="/candidate/jobs"
          className="text-sm font-semibold text-blue-600 hover:text-blue-700"
        >
          ← Back to Jobs
        </Link>


        {/* ==================================================
            JOB HEADER
        ================================================== */}

        <section className="mt-5 rounded-2xl border border-slate-200 bg-white p-7 shadow-sm">

          <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">

            <div>

              <span className="rounded-full bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
                {job.domain ||
                  "General"}
              </span>

              <h1 className="mt-4 text-3xl font-bold text-slate-900">
                {job.title}
              </h1>

              <p className="mt-2 text-lg font-medium text-slate-700">
                {job.company_name ||
                  "Company not specified"}
              </p>

              <div className="mt-4 flex flex-wrap gap-2">

                {job.location && (
                  <Tag
                    text={
                      job.location
                    }
                  />
                )}

                {job.work_mode && (
                  <Tag
                    text={
                      job.work_mode
                    }
                  />
                )}

                {job.employment_type && (
                  <Tag
                    text={
                      job.employment_type
                    }
                  />
                )}

                {job.salary && (
                  <Tag
                    text={
                      job.salary
                    }
                  />
                )}

              </div>

            </div>


            <div className="rounded-2xl bg-emerald-50 px-7 py-5 text-center">

              <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                Job Match
              </p>

              <p className="mt-1 text-2xl font-bold text-emerald-700">
                Best-fit matching
              </p>

              <p className="mt-1 text-xs text-emerald-600">
                Your resume will be evaluated against this role.
              </p>

            </div>

          </div>

        </section>


        <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_380px]">

          {/* ==================================================
              JOB DETAILS
          ================================================== */}

          <div className="space-y-6">

            {/* About */}

            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

              <h2 className="text-xl font-semibold text-slate-900">
                About the Role
              </h2>

              <p className="mt-4 whitespace-pre-line text-sm leading-7 text-slate-600">
                {job.description ||
                  "No detailed job description available."}
              </p>

            </section>


            {/* Responsibilities */}

            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

              <h2 className="text-xl font-semibold text-slate-900">
                Responsibilities
              </h2>

              {job.responsibilities
                .length ===
              0 ? (

                <p className="mt-4 text-sm text-slate-500">
                  No responsibilities provided.
                </p>

              ) : (

                <ul className="mt-4 space-y-3">

                  {job.responsibilities.map(
                    (
                      item,
                      index,
                    ) => (
                      <li
                        key={index}
                        className="flex gap-3 text-sm leading-6 text-slate-600"
                      >

                        <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-blue-500" />

                        <span>
                          {item}
                        </span>

                      </li>
                    ),
                  )}

                </ul>
              )}

            </section>


            {/* Requirements */}

            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

              <h2 className="text-xl font-semibold text-slate-900">
                Requirements
              </h2>

              {job.requirements
                .length ===
              0 ? (

                <p className="mt-4 text-sm text-slate-500">
                  No requirements provided.
                </p>

              ) : (

                <div className="mt-4 space-y-3">

                  {job.requirements.map(
                    (
                      requirement,
                      index,
                    ) => (
                      <div
                        key={`${requirement.name}-${index}`}
                        className="flex items-center justify-between gap-4 rounded-xl border border-slate-200 p-4"
                      >

                        <div>

                          <p className="font-medium text-slate-800">
                            {requirement.name}
                          </p>

                          <p className="mt-1 text-xs text-slate-500">
                            {requirement.type}

                            {requirement.minimum_years
                              ? ` • ${requirement.minimum_years}+ years`
                              : ""}
                          </p>

                        </div>

                        <span
                          className={`shrink-0 rounded-full px-3 py-1 text-xs font-semibold ${
                            requirement.priority ===
                            "must_have"
                              ? "bg-red-50 text-red-700"
                              : "bg-blue-50 text-blue-700"
                          }`}
                        >
                          {requirement.priority ===
                          "must_have"
                            ? "Must Have"
                            : "Preferred"}
                        </span>

                      </div>
                    ),
                  )}

                </div>
              )}

            </section>


            {/* Preferred */}

            {job.preferred_requirements
              .length > 0 && (
              <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

                <h2 className="text-xl font-semibold text-slate-900">
                  Preferred Skills
                </h2>

                <div className="mt-4 flex flex-wrap gap-2">

                  {job.preferred_requirements.map(
                    (item) => (
                      <Tag
                        key={item}
                        text={item}
                      />
                    ),
                  )}

                </div>

              </section>
            )}

          </div>


          {/* ==================================================
              APPLY PANEL
          ================================================== */}

          <aside className="h-fit rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:sticky lg:top-6">

            <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
              Apply for this role
            </p>

            <h2 className="mt-2 text-2xl font-bold text-slate-900">
              Choose your resume
            </h2>

            <p className="mt-2 text-sm leading-6 text-slate-500">
              Select the exact active resume you want to
              submit. This version will be permanently
              attached to your application.
            </p>


            {resumes.length ===
            0 ? (

              <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4">

                <p className="font-semibold text-amber-800">
                  No active resumes found.
                </p>

                <p className="mt-1 text-sm text-amber-700">
                  Add a resume before applying.
                </p>

                <Link
                  href="/candidate/resumes"
                  className="mt-4 inline-block rounded-xl bg-amber-600 px-4 py-2 text-sm font-semibold text-white"
                >
                  Manage Resumes
                </Link>

              </div>

            ) : (

              <div className="mt-5 space-y-3">

                {resumes.map(
                  (resume) => (
                    <label
                      key={resume.id}
                      className={`block cursor-pointer rounded-xl border p-4 transition ${
                        selectedResumeId ===
                        resume.id
                          ? "border-blue-500 bg-blue-50"
                          : "border-slate-200 hover:bg-slate-50"
                      }`}
                    >

                      <div className="flex gap-3">

                        <input
                          type="radio"
                          name="resume"
                          value={
                            resume.id
                          }
                          checked={
                            selectedResumeId ===
                            resume.id
                          }
                          onChange={() =>
                            setSelectedResumeId(
                              resume.id,
                            )
                          }
                          className="mt-1"
                        />

                        <div>

                          <p className="font-semibold text-slate-900">
                            {resume.filename}
                          </p>

                          <p className="mt-1 text-xs text-slate-500">
                            Version{" "}
                            {
                              resume.version
                            }
                            {" • "}
                            {resume.document_type.toUpperCase()}
                          </p>

                          <p className="mt-1 text-xs text-emerald-600">
                            Active
                          </p>

                        </div>

                      </div>

                    </label>
                  ),
                )}

              </div>
            )}


            <button
              type="button"
              onClick={
                handleApply
              }
              disabled={
                applying ||
                !selectedResumeId ||
                resumes.length === 0
              }
              className="mt-6 w-full rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              {applying
                ? "Submitting Application..."
                : "Apply with Selected Resume"}
            </button>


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

          </aside>

        </div>

      </div>

    </main>
  );
}


// ============================================================
// TAG
// ============================================================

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


// ============================================================
// ERROR
// ============================================================

function getError(
  detail: unknown,
  fallback: string,
): string {
  if (
    typeof detail === "string" &&
    detail.trim()
  ) {
    return detail;
  }

  if (
    typeof detail === "object" &&
    detail !== null
  ) {
    const value =
      detail as Record<
        string,
        unknown
      >;

    if (
      typeof value.message ===
      "string"
    ) {
      return value.message;
    }

    if (
      typeof value.error ===
      "string"
    ) {
      return value.error;
    }

    try {
      return JSON.stringify(
        detail,
      );
    } catch {
      return fallback;
    }
  }

  return fallback;
}