"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type Application = {
  id: string;
  job_id: string;
  job_title: string;
  company_name: string;
  location: string;
  work_mode: string | null;
  resume_id: string;
  resume_version: number;
  status: string;
  created_at: string;
  updated_at: string;
};

type ApplicationsResponse = {
  candidate_id: string;
  count: number;
  applications: Application[];
  detail?: unknown;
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

    throw new Error(
      "Your session has expired or you do not have permission to access this resource.",
    );
  }

  return response;
}


export default function CandidateApplicationsPage() {
  const [applications, setApplications] =
    useState<Application[]>([]);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");


  useEffect(() => {
    void loadApplications();
  }, []);


  const loadApplications =
    async () => {
      setLoading(true);
      setError("");

      try {
        const response =
          await authenticatedFetch(
            `${API_BASE_URL}/applications?candidate_id=${encodeURIComponent(
              CANDIDATE_ID,
            )}`,
          );

        const data =
          (await response.json()) as ApplicationsResponse;

        if (!response.ok) {
          throw new Error(
            getError(
              data.detail,
              "Unable to load applications.",
            ),
          );
        }

        setApplications(
          data.applications || [],
        );

      } catch (err) {

        setError(
          err instanceof Error
            ? err.message
            : "Unable to load applications.",
        );

      } finally {
        setLoading(false);
      }
    };


  const groupedApplications = {
    active: applications.filter(
      (application) =>
        ![
          "rejected",
          "withdrawn",
        ].includes(
          application.status.toLowerCase(),
        ),
    ),

    completed: applications.filter(
      (application) =>
        [
          "rejected",
          "withdrawn",
        ].includes(
          application.status.toLowerCase(),
        ),
    ),
  };


  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">

      <div className="mx-auto max-w-6xl">

        {/* ==================================================
            HEADER
        ================================================== */}

        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">

          <div>

            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Candidate Workspace
            </p>

            <h1 className="mt-2 text-4xl font-bold text-slate-900">
              My Applications
            </h1>

            <p className="mt-2 max-w-3xl text-slate-600">
              Track the jobs you have applied to,
              the resume version submitted, and
              your current application status.
            </p>

          </div>

          <Link
            href="/candidate/jobs"
            className="text-sm font-semibold text-blue-600 hover:text-blue-700"
          >
            Browse more jobs →
          </Link>

        </div>


        {/* ==================================================
            SUMMARY
        ================================================== */}

        <section className="grid gap-4 sm:grid-cols-3">

          <SummaryCard
            label="Total Applications"
            value={
              applications.length
            }
          />

          <SummaryCard
            label="Active"
            value={
              groupedApplications
                .active.length
            }
          />

          <SummaryCard
            label="Completed"
            value={
              groupedApplications
                .completed.length
            }
          />

        </section>


        {/* ==================================================
            ERROR
        ================================================== */}

        {error && (
          <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}


        {/* ==================================================
            LOADING
        ================================================== */}

        {loading && (
          <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">

            <p className="text-sm text-slate-500">
              Loading your applications...
            </p>

          </section>
        )}


        {/* ==================================================
            EMPTY STATE
        ================================================== */}

        {!loading &&
          !error &&
          applications.length === 0 && (
            <section className="mt-6 rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">

              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-2xl">
                📄
              </div>

              <h2 className="mt-5 text-xl font-semibold text-slate-900">
                No applications yet
              </h2>

              <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
                When you apply to a job, your
                application and the exact resume
                version you submitted will appear here.
              </p>

              <Link
                href="/candidate/jobs"
                className="mt-6 inline-block rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700"
              >
                Find Jobs
              </Link>

            </section>
          )}


        {/* ==================================================
            APPLICATIONS
        ================================================== */}

        {!loading &&
          !error &&
          applications.length > 0 && (

            <div className="mt-8 space-y-8">

              {/* Active */}

              {groupedApplications
                .active.length > 0 && (
                <section>

                  <div className="mb-4">

                    <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
                      In Progress
                    </p>

                    <h2 className="mt-1 text-2xl font-bold text-slate-900">
                      Active Applications
                    </h2>

                  </div>

                  <div className="space-y-4">

                    {groupedApplications.active.map(
                      (application) => (
                        <ApplicationCard
                          key={
                            application.id
                          }
                          application={
                            application
                          }
                        />
                      ),
                    )}

                  </div>

                </section>
              )}


              {/* Completed */}

              {groupedApplications
                .completed.length > 0 && (
                <section>

                  <div className="mb-4">

                    <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                      Completed
                    </p>

                    <h2 className="mt-1 text-2xl font-bold text-slate-900">
                      Closed Applications
                    </h2>

                  </div>

                  <div className="space-y-4">

                    {groupedApplications.completed.map(
                      (application) => (
                        <ApplicationCard
                          key={
                            application.id
                          }
                          application={
                            application
                          }
                        />
                      ),
                    )}

                  </div>

                </section>
              )}

            </div>
          )}

      </div>

    </main>
  );
}


/* ============================================================
   APPLICATION CARD
============================================================ */

function ApplicationCard({
  application,
}: {
  application: Application;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

      <div className="flex flex-col gap-5 md:flex-row md:items-start md:justify-between">

        <div className="min-w-0">

          <div className="flex flex-wrap items-center gap-3">

            <h3 className="text-xl font-bold text-slate-900">
              {application.job_title ||
                "Untitled Job"}
            </h3>

            <StatusBadge
              status={
                application.status
              }
            />

          </div>

          <p className="mt-1 font-medium text-slate-600">
            {application.company_name ||
              "Company not specified"}
          </p>

          <div className="mt-3 flex flex-wrap gap-2">

            {application.location && (
              <Tag
                text={
                  application.location
                }
              />
            )}

            {application.work_mode && (
              <Tag
                text={
                  application.work_mode
                }
              />
            )}

          </div>

        </div>

        <Link
          href={`/candidate/jobs/${application.job_id}`}
          className="shrink-0 rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          View Job
        </Link>

      </div>


      {/* Application information */}

      <div className="mt-6 grid gap-4 border-t border-slate-100 pt-5 sm:grid-cols-3">

        <Info
          label="Resume Submitted"
          value={`Version ${application.resume_version}`}
        />

        <Info
          label="Applied On"
          value={formatDate(
            application.created_at,
          )}
        />

        <Info
          label="Last Updated"
          value={formatDate(
            application.updated_at,
          )}
        />

      </div>


      {/* Progress */}

      <ApplicationProgress
        status={
          application.status
        }
      />


      {/* Application ID */}

      <div className="mt-5 rounded-xl bg-slate-50 p-3">

        <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
          Application ID
        </p>

        <p className="mt-1 break-all text-xs text-slate-600">
          {application.id}
        </p>

      </div>

    </div>
  );
}


/* ============================================================
   PROGRESS
============================================================ */

function ApplicationProgress({
  status,
}: {
  status: string;
}) {
  const normalized =
    status.toLowerCase();

  const stages = [
    "submitted",
    "under_review",
    "shortlisted",
    "interview",
    "offer",
  ];

  const stageLabels = [
    "Submitted",
    "Under Review",
    "Shortlisted",
    "Interview",
    "Offer",
  ];

  let currentIndex =
    stages.indexOf(
      normalized,
    );

  if (
    currentIndex === -1
  ) {
    currentIndex = 0;
  }

  const rejected =
    normalized === "rejected";

  const withdrawn =
    normalized === "withdrawn";


  return (
    <div className="mt-6">

      <p className="mb-3 text-sm font-semibold text-slate-700">
        Application Progress
      </p>

      {rejected ? (

        <div className="rounded-xl border border-red-200 bg-red-50 p-4">

          <p className="font-semibold text-red-700">
            Application Rejected
          </p>

          <p className="mt-1 text-xs text-red-600">
            This application is no longer active.
          </p>

        </div>

      ) : withdrawn ? (

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">

          <p className="font-semibold text-slate-700">
            Application Withdrawn
          </p>

          <p className="mt-1 text-xs text-slate-500">
            This application has been withdrawn.
          </p>

        </div>

      ) : (

        <div className="overflow-x-auto pb-2">

          <div className="flex min-w-[600px] items-start">

            {stageLabels.map(
              (
                label,
                index,
              ) => {

                const completed =
                  index <=
                  currentIndex;

                return (
                  <div
                    key={label}
                    className="flex flex-1 items-start"
                  >

                    <div className="flex flex-col items-center">

                      <div
                        className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                          completed
                            ? "bg-blue-600 text-white"
                            : "bg-slate-100 text-slate-400"
                        }`}
                      >
                        {index + 1}
                      </div>

                      <p
                        className={`mt-2 text-xs font-medium ${
                          completed
                            ? "text-slate-700"
                            : "text-slate-400"
                        }`}
                      >
                        {label}
                      </p>

                    </div>

                    {index <
                      stageLabels.length -
                        1 && (
                      <div
                        className={`mt-4 h-0.5 flex-1 ${
                          index <
                          currentIndex
                            ? "bg-blue-600"
                            : "bg-slate-200"
                        }`}
                      />
                    )}

                  </div>
                );
              },
            )}

          </div>

        </div>

      )}

    </div>
  );
}


/* ============================================================
   SUMMARY CARD
============================================================ */

function SummaryCard({
  label,
  value,
}: {
  label: string;
  value: number;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">

      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </p>

      <p className="mt-2 text-3xl font-bold text-slate-900">
        {value}
      </p>

    </div>
  );
}


/* ============================================================
   INFO
============================================================ */

function Info({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div>

      <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
        {label}
      </p>

      <p className="mt-1 text-sm font-semibold text-slate-700">
        {value}
      </p>

    </div>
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


/* ============================================================
   STATUS
============================================================ */

function StatusBadge({
  status,
}: {
  status: string;
}) {
  const normalized =
    status.toLowerCase();

  const styles: Record<
    string,
    string
  > = {
    submitted:
      "bg-blue-50 text-blue-700",

    under_review:
      "bg-amber-50 text-amber-700",

    shortlisted:
      "bg-purple-50 text-purple-700",

    interview:
      "bg-emerald-50 text-emerald-700",

    offer:
      "bg-green-50 text-green-700",

    rejected:
      "bg-red-50 text-red-700",

    withdrawn:
      "bg-slate-100 text-slate-600",
  };

  const labels: Record<
    string,
    string
  > = {
    submitted:
      "Submitted",

    under_review:
      "Under Review",

    shortlisted:
      "Shortlisted",

    interview:
      "Interview",

    offer:
      "Offer",

    rejected:
      "Rejected",

    withdrawn:
      "Withdrawn",
  };

  return (
    <span
      className={`rounded-full px-3 py-1.5 text-xs font-semibold ${
        styles[normalized] ||
        "bg-slate-100 text-slate-600"
      }`}
    >
      {labels[normalized] ||
        status}
    </span>
  );
}


/* ============================================================
   DATE
============================================================ */

function formatDate(
  value: string,
) {
  if (!value) {
    return "—";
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


/* ============================================================
   ERROR
============================================================ */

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