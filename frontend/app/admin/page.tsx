"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type DashboardStats = {
  candidates: number;
  resumes: number;
  jobs: number;
  applications: number;
  reels: number;
  published_reels: number;
  conversations: number;
  messages: number;
  unread_messages: number;
  pending_reels: number;
};

type DashboardResponse = {
  status: string;
  dashboard: DashboardStats;
  detail?: unknown;
};

type Candidate = {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  location?: string | null;
  discoverable: number;
  created_at: string;
  updated_at: string;
};

type Job = {
  id: string;
  title: string;
  description?: string | null;
  location?: string | null;
  created_at: string;
  updated_at: string;
};

type Application = {
  id: string;
  candidate_id: string;
  job_id: string;
  resume_id?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  candidate_name?: string | null;
  candidate_email?: string | null;
  job_title?: string | null;
  job_location?: string | null;
};

type Reel = {
  id: string;
  job_id: string;
  employer_id?: string | null;
  title?: string | null;
  description?: string | null;
  video_filename: string;
  status: string;
  moderation_status: string;
  published: boolean | number;
  created_at: string;
  updated_at: string;
  job_title?: string | null;
  job_location?: string | null;
};

type ListResponse<T> = {
  status: string;
  count: number;
  total: number;
  candidates?: T[];
  jobs?: T[];
  applications?: T[];
  reels?: T[];
  detail?: unknown;
};

type AdminTab =
  | "overview"
  | "candidates"
  | "jobs"
  | "applications"
  | "reels";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";


/* ============================================================
   AUTHENTICATED FETCH
============================================================ */

async function adminFetch(
  path: string,
  options: RequestInit = {},
) {
  const token =
    typeof window !== "undefined"
      ? localStorage.getItem(
          "access_token",
        )
      : null;

  const headers = new Headers(
    options.headers,
  );

  if (token) {
    headers.set(
      "Authorization",
      `Bearer ${token}`,
    );
  }

  if (
    options.body &&
    !headers.has(
      "Content-Type",
    )
  ) {
    headers.set(
      "Content-Type",
      "application/json",
    );
  }

  const response =
    await fetch(
      `${API_BASE_URL}${path}`,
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
    if (
      typeof window !==
      "undefined"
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
    }
  }

  return response;
}


export default function AdminDashboardPage() {
  const [activeTab, setActiveTab] =
    useState<AdminTab>(
      "overview",
    );

  const [stats, setStats] =
    useState<DashboardStats | null>(
      null,
    );

  const [candidates, setCandidates] =
    useState<Candidate[]>([]);

  const [jobs, setJobs] =
    useState<Job[]>([]);

  const [applications, setApplications] =
    useState<Application[]>([]);

  const [reels, setReels] =
    useState<Reel[]>([]);

  const [loading, setLoading] =
    useState(true);

  const [tableLoading, setTableLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  const [actionLoadingId, setActionLoadingId] =
    useState<string | null>(null);


  useEffect(() => {
    checkAdminSession();
  }, []);


  useEffect(() => {
    if (
      activeTab === "candidates"
    ) {
      loadCandidates();
    }

    if (
      activeTab === "jobs"
    ) {
      loadJobs();
    }

    if (
      activeTab === "applications"
    ) {
      loadApplications();
    }

    if (
      activeTab === "reels"
    ) {
      loadReels();
    }
  }, [activeTab]);


  async function checkAdminSession() {
    const token =
      localStorage.getItem(
        "access_token",
      );

    const role =
      localStorage.getItem(
        "user_role",
      );

    if (
      !token ||
      role !== "admin"
    ) {
      window.location.href =
        "/login";
      return;
    }

    await loadDashboard();
  }


  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const response =
        await adminFetch(
          "/admin/dashboard",
        );

      const data =
        (await response.json()) as DashboardResponse;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load admin dashboard.",
          ),
        );
      }

      setStats(
        data.dashboard,
      );
    } catch (err) {
      handleAuthError(err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load admin dashboard.",
      );
    } finally {
      setLoading(false);
    }
  }


  async function loadCandidates() {
    setTableLoading(true);
    setError("");

    try {
      const response =
        await adminFetch(
          "/admin/candidates?limit=100",
        );

      const data =
        (await response.json()) as ListResponse<Candidate>;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load candidates.",
          ),
        );
      }

      setCandidates(
        data.candidates || [],
      );
    } catch (err) {
      handleAuthError(err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load candidates.",
      );
    } finally {
      setTableLoading(false);
    }
  }


  async function loadJobs() {
    setTableLoading(true);
    setError("");

    try {
      const response =
        await adminFetch(
          "/admin/jobs?limit=100",
        );

      const data =
        (await response.json()) as ListResponse<Job>;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load jobs.",
          ),
        );
      }

      setJobs(
        data.jobs || [],
      );
    } catch (err) {
      handleAuthError(err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load jobs.",
      );
    } finally {
      setTableLoading(false);
    }
  }


  async function loadApplications() {
    setTableLoading(true);
    setError("");

    try {
      const response =
        await adminFetch(
          "/admin/applications?limit=100",
        );

      const data =
        (await response.json()) as ListResponse<Application>;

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
      handleAuthError(err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load applications.",
      );
    } finally {
      setTableLoading(false);
    }
  }


  async function loadReels() {
    setTableLoading(true);
    setError("");

    try {
      const response =
        await adminFetch(
          "/admin/reels?limit=100",
        );

      const data =
        (await response.json()) as ListResponse<Reel>;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load Reels.",
          ),
        );
      }

      setReels(
        data.reels || [],
      );
    } catch (err) {
      handleAuthError(err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load Reels.",
      );
    } finally {
      setTableLoading(false);
    }
  }


  async function updateReelModeration(
    reelId: string,
    moderationStatus:
      | "pending"
      | "approved"
      | "rejected",
  ) {
    setActionLoadingId(
      reelId,
    );

    setError("");

    try {
      const response =
        await adminFetch(
          `/admin/reels/${encodeURIComponent(
            reelId,
          )}/moderation?moderation_status=${encodeURIComponent(
            moderationStatus,
          )}`,
          {
            method: "PATCH",
          },
        );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to update Reel moderation.",
          ),
        );
      }

      await Promise.all([
        loadReels(),
        loadDashboard(),
      ]);
    } catch (err) {
      handleAuthError(err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to update Reel moderation.",
      );
    } finally {
      setActionLoadingId(
        null,
      );
    }
  }


  async function handleLogout() {
    try {
      const token =
        localStorage.getItem(
          "access_token",
        );

      if (token) {
        await fetch(
          `${API_BASE_URL}/auth/logout`,
          {
            method: "POST",
            headers: {
              Authorization:
                `Bearer ${token}`,
            },
          },
        );
      }
    } catch {
      // Logout locally even if API fails.
    }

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


  const renderContent = () => {
    if (
      activeTab ===
      "overview"
    ) {
      return (
        <Overview
          stats={stats}
          onNavigate={
            setActiveTab
          }
        />
      );
    }

    if (
      activeTab ===
      "candidates"
    ) {
      return (
        <CandidatesTable
          candidates={
            candidates
          }
        />
      );
    }

    if (
      activeTab === "jobs"
    ) {
      return (
        <JobsTable
          jobs={jobs}
        />
      );
    }

    if (
      activeTab ===
      "applications"
    ) {
      return (
        <ApplicationsTable
          applications={
            applications
          }
        />
      );
    }

    return (
      <ReelsTable
        reels={reels}
        actionLoadingId={
          actionLoadingId
        }
        onModeration={
          updateReelModeration
        }
      />
    );
  };


  if (loading) {
    return (
      <main className="min-h-screen bg-slate-50 px-5 py-10">
        <div className="mx-auto max-w-7xl">
          <p className="text-sm text-slate-500">
            Loading Admin Dashboard...
          </p>
        </div>
      </main>
    );
  }


  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">

      <div className="mx-auto max-w-7xl">

        {/* ==================================================
            HEADER
        ================================================== */}

        <header className="mb-7 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">

          <div>

            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Platform Administration
            </p>

            <h1 className="mt-2 text-4xl font-bold text-slate-900">
              Admin Dashboard
            </h1>

            <p className="mt-2 text-slate-500">
              Monitor candidates, jobs,
              applications, Reels and
              platform activity.
            </p>

          </div>

          <div className="flex flex-wrap gap-3">

            <button
              type="button"
              onClick={() => {
                void loadDashboard();
              }}
              className="rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Refresh
            </button>

            <Link
              href="/"
              className="rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Home
            </Link>

            <button
              type="button"
              onClick={() => {
                void handleLogout();
              }}
              className="rounded-xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
            >
              Logout
            </button>

          </div>

        </header>


        {/* ==================================================
            ERROR
        ================================================== */}

        {error && (
          <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}


        {/* ==================================================
            NAVIGATION
        ================================================== */}

        <nav className="mb-6 overflow-x-auto rounded-2xl border border-slate-200 bg-white p-2 shadow-sm">

          <div className="flex min-w-max gap-2">

            <AdminTab
              active={
                activeTab ===
                "overview"
              }
              onClick={() =>
                setActiveTab(
                  "overview",
                )
              }
            >
              Overview
            </AdminTab>

            <AdminTab
              active={
                activeTab ===
                "candidates"
              }
              onClick={() =>
                setActiveTab(
                  "candidates",
                )
              }
            >
              Candidates
            </AdminTab>

            <AdminTab
              active={
                activeTab ===
                "jobs"
              }
              onClick={() =>
                setActiveTab(
                  "jobs",
                )
              }
            >
              Jobs
            </AdminTab>

            <AdminTab
              active={
                activeTab ===
                "applications"
              }
              onClick={() =>
                setActiveTab(
                  "applications",
                )
              }
            >
              Applications
            </AdminTab>

            <AdminTab
              active={
                activeTab ===
                "reels"
              }
              onClick={() =>
                setActiveTab(
                  "reels",
                )
              }
            >
              Reels & Moderation
            </AdminTab>

          </div>

        </nav>


        {/* ==================================================
            CONTENT
        ================================================== */}

        {tableLoading ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center shadow-sm">
            <p className="text-sm text-slate-500">
              Loading...
            </p>
          </div>
        ) : (
          renderContent()
        )}

      </div>

    </main>
  );
}


/* ============================================================
   OVERVIEW
============================================================ */

function Overview({
  stats,
  onNavigate,
}: {
  stats: DashboardStats | null;
  onNavigate: (
    tab: AdminTab,
  ) => void;
}) {
  if (!stats) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
        <p className="text-sm text-slate-500">
          No dashboard data available.
        </p>
      </div>
    );
  }

  return (
    <section>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <StatCard
          label="Candidates"
          value={
            stats.candidates
          }
          description="Registered candidate profiles"
          onClick={() =>
            onNavigate(
              "candidates",
            )
          }
        />

        <StatCard
          label="Resumes"
          value={stats.resumes}
          description="Uploaded resume versions"
        />

        <StatCard
          label="Jobs"
          value={stats.jobs}
          description="Jobs currently stored"
          onClick={() =>
            onNavigate(
              "jobs",
            )
          }
        />

        <StatCard
          label="Applications"
          value={
            stats.applications
          }
          description="Submitted applications"
          onClick={() =>
            onNavigate(
              "applications",
            )
          }
        />

        <StatCard
          label="Job Reels"
          value={stats.reels}
          description={`${stats.published_reels} published`}
          onClick={() =>
            onNavigate(
              "reels",
            )
          }
        />

        <StatCard
          label="Conversations"
          value={
            stats.conversations
          }
          description="Candidate-employer conversations"
        />

        <StatCard
          label="Messages"
          value={
            stats.messages
          }
          description={`${stats.unread_messages} unread`}
        />

        <StatCard
          label="Pending Moderation"
          value={
            stats.pending_reels
          }
          description="Reels requiring review"
          onClick={() =>
            onNavigate(
              "reels",
            )
          }
          highlight={
            stats.pending_reels >
            0
          }
        />

      </div>


      <div className="mt-8 grid gap-6 lg:grid-cols-3">

        <QuickAdminCard
          title="Candidate Management"
          description="Review candidate profiles and discoverability."
          button="View Candidates"
          onClick={() =>
            onNavigate(
              "candidates",
            )
          }
        />

        <QuickAdminCard
          title="Application Monitoring"
          description="Review submitted applications and statuses."
          button="View Applications"
          onClick={() =>
            onNavigate(
              "applications",
            )
          }
        />

        <QuickAdminCard
          title="Reel Moderation"
          description="Review published and pending job Reels."
          button="Review Reels"
          onClick={() =>
            onNavigate(
              "reels",
            )
          }
        />

      </div>

    </section>
  );
}


/* ============================================================
   CANDIDATES
============================================================ */

function CandidatesTable({
  candidates,
}: {
  candidates: Candidate[];
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">

      <div className="border-b border-slate-200 p-6">

        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Platform Users
        </p>

        <h2 className="mt-1 text-2xl font-bold text-slate-900">
          Candidates
        </h2>

      </div>

      {candidates.length === 0 ? (
        <EmptyState
          message="No candidates found."
        />
      ) : (
        <div className="overflow-x-auto">

          <table className="w-full min-w-[800px]">

            <thead className="bg-slate-50">

              <tr>

                <TableHeader>
                  Candidate
                </TableHeader>

                <TableHeader>
                  Email
                </TableHeader>

                <TableHeader>
                  Location
                </TableHeader>

                <TableHeader>
                  Discoverable
                </TableHeader>

                <TableHeader>
                  Created
                </TableHeader>

              </tr>

            </thead>

            <tbody className="divide-y divide-slate-100">

              {candidates.map(
                (candidate) => (
                  <tr
                    key={
                      candidate.id
                    }
                    className="hover:bg-slate-50"
                  >

                    <TableCell>

                      <p className="font-semibold text-slate-900">
                        {candidate.full_name ||
                          "Unnamed"}
                      </p>

                      <p className="mt-1 text-xs text-slate-400">
                        {candidate.id}
                      </p>

                    </TableCell>

                    <TableCell>
                      {candidate.email ||
                        "—"}
                    </TableCell>

                    <TableCell>
                      {candidate.location ||
                        "—"}
                    </TableCell>

                    <TableCell>

                      <StatusBadge
                        text={
                          candidate.discoverable
                            ? "Yes"
                            : "No"
                        }
                        type={
                          candidate.discoverable
                            ? "success"
                            : "neutral"
                        }
                      />

                    </TableCell>

                    <TableCell>
                      {formatDate(
                        candidate.created_at,
                      )}
                    </TableCell>

                  </tr>
                ),
              )}

            </tbody>

          </table>

        </div>
      )}

    </section>
  );
}


/* ============================================================
   JOBS
============================================================ */

function JobsTable({
  jobs,
}: {
  jobs: Job[];
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">

      <div className="border-b border-slate-200 p-6">

        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Marketplace
        </p>

        <h2 className="mt-1 text-2xl font-bold text-slate-900">
          Jobs
        </h2>

      </div>

      {jobs.length === 0 ? (
        <EmptyState
          message="No jobs found."
        />
      ) : (
        <div className="overflow-x-auto">

          <table className="w-full min-w-[800px]">

            <thead className="bg-slate-50">

              <tr>

                <TableHeader>
                  Job
                </TableHeader>

                <TableHeader>
                  Location
                </TableHeader>

                <TableHeader>
                  Created
                </TableHeader>

                <TableHeader>
                  Updated
                </TableHeader>

              </tr>

            </thead>

            <tbody className="divide-y divide-slate-100">

              {jobs.map(
                (job) => (
                  <tr
                    key={
                      job.id
                    }
                    className="hover:bg-slate-50"
                  >

                    <TableCell>

                      <p className="font-semibold text-slate-900">
                        {job.title}
                      </p>

                      <p className="mt-1 max-w-lg truncate text-xs text-slate-500">
                        {job.description ||
                          "No description"}
                      </p>

                      <p className="mt-1 text-[11px] text-slate-400">
                        {job.id}
                      </p>

                    </TableCell>

                    <TableCell>
                      {job.location ||
                        "—"}
                    </TableCell>

                    <TableCell>
                      {formatDate(
                        job.created_at,
                      )}
                    </TableCell>

                    <TableCell>
                      {formatDate(
                        job.updated_at,
                      )}
                    </TableCell>

                  </tr>
                ),
              )}

            </tbody>

          </table>

        </div>
      )}

    </section>
  );
}


/* ============================================================
   APPLICATIONS
============================================================ */

function ApplicationsTable({
  applications,
}: {
  applications: Application[];
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">

      <div className="border-b border-slate-200 p-6">

        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Hiring Activity
        </p>

        <h2 className="mt-1 text-2xl font-bold text-slate-900">
          Applications
        </h2>

      </div>

      {applications.length === 0 ? (
        <EmptyState
          message="No applications found."
        />
      ) : (
        <div className="overflow-x-auto">

          <table className="w-full min-w-[950px]">

            <thead className="bg-slate-50">

              <tr>

                <TableHeader>
                  Candidate
                </TableHeader>

                <TableHeader>
                  Job
                </TableHeader>

                <TableHeader>
                  Status
                </TableHeader>

                <TableHeader>
                  Applied
                </TableHeader>

                <TableHeader>
                  Application ID
                </TableHeader>

              </tr>

            </thead>

            <tbody className="divide-y divide-slate-100">

              {applications.map(
                (application) => (
                  <tr
                    key={
                      application.id
                    }
                    className="hover:bg-slate-50"
                  >

                    <TableCell>

                      <p className="font-semibold text-slate-900">
                        {application.candidate_name ||
                          "Unknown Candidate"}
                      </p>

                      <p className="mt-1 text-xs text-slate-500">
                        {application.candidate_email ||
                          "—"}
                      </p>

                    </TableCell>

                    <TableCell>

                      <p className="font-medium text-slate-800">
                        {application.job_title ||
                          application.job_id}
                      </p>

                      <p className="mt-1 text-xs text-slate-500">
                        {application.job_location ||
                          "—"}
                      </p>

                    </TableCell>

                    <TableCell>

                      <StatusBadge
                        text={formatStage(
                          application.status,
                        )}
                        type={getStatusType(
                          application.status,
                        )}
                      />

                    </TableCell>

                    <TableCell>
                      {formatDate(
                        application.created_at,
                      )}
                    </TableCell>

                    <TableCell>

                      <p className="max-w-[220px] truncate text-xs text-slate-500">
                        {application.id}
                      </p>

                    </TableCell>

                  </tr>
                ),
              )}

            </tbody>

          </table>

        </div>
      )}

    </section>
  );
}


/* ============================================================
   REELS
============================================================ */

function ReelsTable({
  reels,
  actionLoadingId,
  onModeration,
}: {
  reels: Reel[];
  actionLoadingId: string | null;
  onModeration: (
    reelId: string,
    status:
      | "pending"
      | "approved"
      | "rejected",
  ) => void;
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">

      <div className="border-b border-slate-200 p-6">

        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Content Safety
        </p>

        <h2 className="mt-1 text-2xl font-bold text-slate-900">
          Reel Moderation
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          Review job Reels and control their moderation state.
        </p>

      </div>

      {reels.length === 0 ? (
        <EmptyState
          message="No Reels found."
        />
      ) : (
        <div className="divide-y divide-slate-100">

          {reels.map(
            (reel) => {
              const published =
                Boolean(
                  reel.published,
                );

              const busy =
                actionLoadingId ===
                reel.id;

              return (
                <div
                  key={
                    reel.id
                  }
                  className="p-6"
                >

                  <div className="flex flex-col gap-5 xl:flex-row xl:items-start xl:justify-between">

                    <div className="min-w-0">

                      <div className="flex flex-wrap items-center gap-2">

                        <h3 className="text-lg font-bold text-slate-900">
                          {reel.title ||
                            reel.job_title ||
                            "Job Reel"}
                        </h3>

                        <StatusBadge
                          text={
                            reel.moderation_status
                          }
                          type={
                            getModerationType(
                              reel.moderation_status,
                            )
                          }
                        />

                        <StatusBadge
                          text={
                            published
                              ? "Published"
                              : "Not Published"
                          }
                          type={
                            published
                              ? "success"
                              : "neutral"
                          }
                        />

                      </div>

                      <p className="mt-2 text-sm text-slate-500">
                        Job:{" "}
                        {reel.job_title ||
                          reel.job_id}
                      </p>

                      <p className="mt-1 text-xs text-slate-400">
                        Employer:{" "}
                        {reel.employer_id ||
                          "—"}
                      </p>

                      <p className="mt-1 text-xs text-slate-400">
                        Video:{" "}
                        {reel.video_filename}
                      </p>

                      {reel.description && (
                        <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600">
                          {reel.description}
                        </p>
                      )}

                    </div>

                    <div className="flex flex-wrap gap-2">

                      <button
                        type="button"
                        disabled={
                          busy
                        }
                        onClick={() =>
                          onModeration(
                            reel.id,
                            "approved",
                          )
                        }
                        className="rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Approve
                      </button>

                      <button
                        type="button"
                        disabled={
                          busy
                        }
                        onClick={() =>
                          onModeration(
                            reel.id,
                            "rejected",
                          )
                        }
                        className="rounded-xl bg-red-600 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Reject
                      </button>

                      <button
                        type="button"
                        disabled={
                          busy
                        }
                        onClick={() =>
                          onModeration(
                            reel.id,
                            "pending",
                          )
                        }
                        className="rounded-xl border border-slate-300 px-4 py-2.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Pending
                      </button>

                    </div>

                  </div>

                </div>
              );
            },
          )}

        </div>
      )}

    </section>
  );
}


/* ============================================================
   UI COMPONENTS
============================================================ */

function AdminTab({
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
      className={`rounded-xl px-4 py-2.5 text-sm font-semibold transition ${
        active
          ? "bg-blue-600 text-white"
          : "text-slate-600 hover:bg-slate-100"
      }`}
    >
      {children}
    </button>
  );
}


function StatCard({
  label,
  value,
  description,
  onClick,
  highlight = false,
}: {
  label: string;
  value: number;
  description: string;
  onClick?: () => void;
  highlight?: boolean;
}) {
  const content = (
    <>
      <p className="text-sm font-semibold text-slate-500">
        {label}
      </p>

      <p
        className={`mt-2 text-4xl font-bold ${
          highlight
            ? "text-red-600"
            : "text-slate-900"
        }`}
      >
        {value}
      </p>

      <p className="mt-2 text-xs leading-5 text-slate-500">
        {description}
      </p>
    </>
  );

  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        className="rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
      >
        {content}
      </button>
    );
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      {content}
    </div>
  );
}


function QuickAdminCard({
  title,
  description,
  button,
  onClick,
}: {
  title: string;
  description: string;
  button: string;
  onClick: () => void;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

      <h3 className="text-lg font-bold text-slate-900">
        {title}
      </h3>

      <p className="mt-2 text-sm leading-6 text-slate-500">
        {description}
      </p>

      <button
        type="button"
        onClick={onClick}
        className="mt-5 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700"
      >
        {button}
      </button>

    </div>
  );
}


function TableHeader({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <th className="px-5 py-4 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
      {children}
    </th>
  );
}


function TableCell({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <td className="px-5 py-4 text-sm text-slate-600">
      {children}
    </td>
  );
}


function StatusBadge({
  text,
  type,
}: {
  text: string;
  type:
    | "success"
    | "danger"
    | "warning"
    | "neutral";
}) {
  const classes =
    type === "success"
      ? "bg-emerald-50 text-emerald-700"
      : type === "danger"
        ? "bg-red-50 text-red-700"
        : type === "warning"
          ? "bg-amber-50 text-amber-700"
          : "bg-slate-100 text-slate-600";

  return (
    <span
      className={`rounded-full px-3 py-1.5 text-xs font-semibold ${classes}`}
    >
      {text}
    </span>
  );
}


function EmptyState({
  message,
}: {
  message: string;
}) {
  return (
    <div className="p-12 text-center">
      <p className="text-sm text-slate-500">
        {message}
      </p>
    </div>
  );
}


/* ============================================================
   HELPERS
============================================================ */

function handleAuthError(
  error: unknown,
) {
  const message =
    error instanceof Error
      ? error.message
      : "";

  if (
    message.includes(
      "Authentication required",
    ) ||
    message.includes(
      "Invalid or expired",
    ) ||
    message.includes(
      "permission",
    )
  ) {
    if (
      typeof window !==
      "undefined"
    ) {
      window.location.href =
        "/login";
    }
  }
}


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


function getStatusType(
  status: string,
):
  | "success"
  | "danger"
  | "warning"
  | "neutral" {
  const normalized =
    status.toLowerCase();

  if (
    normalized ===
      "shortlisted" ||
    normalized ===
      "interview" ||
    normalized ===
      "offer"
  ) {
    return "success";
  }

  if (
    normalized ===
    "rejected"
  ) {
    return "danger";
  }

  if (
    normalized ===
      "under_review" ||
    normalized ===
      "submitted"
  ) {
    return "warning";
  }

  return "neutral";
}


function getModerationType(
  status: string,
):
  | "success"
  | "danger"
  | "warning"
  | "neutral" {
  const normalized =
    status.toLowerCase();

  if (
    normalized ===
    "approved"
  ) {
    return "success";
  }

  if (
    normalized ===
    "rejected"
  ) {
    return "danger";
  }

  if (
    normalized ===
    "pending"
  ) {
    return "warning";
  }

  return "neutral";
}