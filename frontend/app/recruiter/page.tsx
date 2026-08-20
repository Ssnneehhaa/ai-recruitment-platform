"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type Job = {
  id: string;
  title: string;
  company_name: string;
  location: string;
  work_mode?: string | null;
  domain?: string | null;
};

type JobsResponse = {
  count: number;
  jobs: Job[];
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

export default function RecruiterMarketplacePage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] =
    useState(true);
  const [error, setError] =
    useState("");

  useEffect(() => {
    loadJobs();
  }, []);

  const loadJobs = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await authFetch(
        `${API_BASE_URL}/jobs`,
        {
          cache: "no-store",
        },
      );

      if (!response.ok) {
        throw new Error(
          "Unable to load employer jobs.",
        );
      }

      const data: JobsResponse =
        await response.json();

      setJobs(data.jobs || []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load jobs.",
      );
    } finally {
      setLoading(false);
    }
  };

  const firstJobId =
    jobs.length > 0
      ? jobs[0].id
      : null;

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">
      <div className="mx-auto max-w-7xl">

        {/* ==================================================
            HEADER
        ================================================== */}

        <div className="mb-8">

          <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
            Employer Workspace
          </p>

          <h1 className="mt-2 text-4xl font-bold text-slate-900">
            Marketplace
          </h1>

          <p className="mt-2 max-w-3xl text-slate-600">
            Publish jobs, discover platform candidates with
            AI matching, and manage applicants.
          </p>

        </div>

        {/* ==================================================
            QUICK ACTIONS
        ================================================== */}

        <div className="grid gap-4 md:grid-cols-3">

          {/* --------------------------------------------------
              PRIVATE RANKING
          -------------------------------------------------- */}

          <Link
            href="/ranking"
            className="cursor-pointer rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
          >
            <p className="text-sm font-semibold text-blue-600">
              Private Ranking
            </p>

            <h2 className="mt-2 text-xl font-bold text-slate-900">
              Rank Uploaded Resumes
            </h2>

            <p className="mt-2 text-sm text-slate-500">
              Upload a JD and external resumes for private
              AI ranking.
            </p>

            <p className="mt-4 text-sm font-semibold text-blue-600">
              Open Private Ranking â†’
            </p>
          </Link>

          {/* --------------------------------------------------
              MARKETPLACE
          -------------------------------------------------- */}

          {firstJobId ? (
            <Link
              href={`/recruiter/jobs/${firstJobId}`}
              className="cursor-pointer rounded-2xl border border-blue-200 bg-blue-50 p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-400 hover:shadow-md"
            >
              <p className="text-sm font-semibold text-blue-600">
                Marketplace
              </p>

              <h2 className="mt-2 text-xl font-bold text-slate-900">
                Discover Candidates
              </h2>

              <p className="mt-2 text-sm text-slate-600">
                Automatically discover eligible platform
                candidates for published jobs.
              </p>

              <p className="mt-4 text-sm font-semibold text-blue-700">
                View AI Recommended â†’
              </p>
            </Link>
          ) : (
            <div className="rounded-2xl border border-blue-200 bg-blue-50 p-5 opacity-70">
              <p className="text-sm font-semibold text-blue-600">
                Marketplace
              </p>

              <h2 className="mt-2 text-xl font-bold text-slate-900">
                Discover Candidates
              </h2>

              <p className="mt-2 text-sm text-slate-600">
                Publish a job first to begin automatic
                candidate discovery.
              </p>
            </div>
          )}

          {/* --------------------------------------------------
              APPLICANTS
          -------------------------------------------------- */}

          {firstJobId ? (
            <Link
              href={`/recruiter/jobs/${firstJobId}?tab=applicants`}
              className="cursor-pointer rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
            >
              <p className="text-sm font-semibold text-blue-600">
                Hiring
              </p>

              <h2 className="mt-2 text-xl font-bold text-slate-900">
                Applicants
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                Manage candidates who have actually applied.
              </p>

              <p className="mt-4 text-sm font-semibold text-blue-600">
                View Applicants â†’
              </p>
            </Link>
          ) : (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 opacity-70">
              <p className="text-sm font-semibold text-blue-600">
                Hiring
              </p>

              <h2 className="mt-2 text-xl font-bold text-slate-900">
                Applicants
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                Publish a job first to manage applicants.
              </p>
            </div>
          )}

        </div>

        {/* ==================================================
            PUBLISHED JOBS
        ================================================== */}

        <section className="mt-8">

          <div className="flex items-end justify-between">

            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                Published Jobs
              </p>

              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                AI Candidate Discovery
              </h2>
            </div>

            <span className="rounded-full bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
              {jobs.length} job
              {jobs.length !== 1
                ? "s"
                : ""}
            </span>

          </div>

          {/* Loading */}

          {loading && (
            <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm">
              <p className="text-sm text-slate-500">
                Loading jobs...
              </p>
            </div>
          )}

          {/* Error */}

          {error && (
            <div className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

          {/* Empty */}

          {!loading &&
            !error &&
            jobs.length === 0 && (
              <div className="mt-5 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">

                <p className="font-semibold text-slate-700">
                  No published jobs
                </p>

                <p className="mt-1 text-sm text-slate-500">
                  Publish a job to begin automatic candidate
                  discovery.
                </p>

              </div>
            )}

          {/* Jobs */}

          {!loading &&
            !error &&
            jobs.length > 0 && (
              <div className="mt-5 space-y-4">

                {jobs.map((job) => (
                  <Link
                    key={job.id}
                    href={`/recruiter/jobs/${job.id}`}
                    className="block cursor-pointer rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
                  >

                    <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">

                      <div>

                        <h3 className="text-xl font-bold text-slate-900">
                          {job.title}
                        </h3>

                        <p className="mt-1 text-sm font-medium text-slate-600">
                          {job.company_name ||
                            "Company not specified"}
                        </p>

                        <div className="mt-3 flex flex-wrap gap-2">

                          {job.location && (
                            <Tag
                              text={job.location}
                            />
                          )}

                          {job.work_mode && (
                            <Tag
                              text={job.work_mode}
                            />
                          )}

                          {job.domain && (
                            <Tag
                              text={job.domain}
                            />
                          )}

                        </div>

                      </div>

                      <div className="rounded-xl bg-blue-50 px-5 py-3 text-center">

                        <p className="text-xs font-semibold uppercase tracking-wide text-blue-600">
                          Marketplace
                        </p>

                        <p className="mt-1 text-sm font-bold text-blue-700">
                          View AI Recommended â†’
                        </p>

                      </div>

                    </div>

                  </Link>
                ))}

              </div>
            )}

        </section>

      </div>
    </main>
  );
}

/* ============================================================
   TAG
============================================================ */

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

