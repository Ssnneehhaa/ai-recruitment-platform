"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

type Job = {
  id: string;
  title: string;
  company_name?: string | null;
  location?: string | null;
};

type Reel = {
  id: string;
  job_id: string;
  employer_id?: string | null;
  title?: string | null;
  description?: string | null;
  video_filename?: string | null;
  duration_seconds?: number | null;
  status: string;
  moderation_status: string;
  published: boolean;
  created_at: string;
  updated_at: string;
};

type ReelsResponse = {
  status: string;
  job_id: string;
  count: number;
  reels: Reel[];
};

type Analytics = {
  views: number;
  clicks: number;
  applications: number;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

const EMPLOYER_ID = "demo-employer-001";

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

export default function RecruiterJobReelsPage() {
  const params = useParams();

  const jobId = String(
    params?.job_id || "",
  );

  const [job, setJob] =
    useState<Job | null>(null);

  const [reels, setReels] =
    useState<Reel[]>([]);

  const [analytics, setAnalytics] =
    useState<Record<string, Analytics>>(
      {},
    );

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [creating, setCreating] =
    useState(false);

  const [processingId, setProcessingId] =
    useState<string | null>(null);

  const [publishingId, setPublishingId] =
    useState<string | null>(null);

  const [title, setTitle] =
    useState("");

  const [description, setDescription] =
    useState("");

  const [useMock, setUseMock] =
    useState(true);

  useEffect(() => {
    if (!jobId) {
      return;
    }

    loadPage();
  }, [jobId]);

  async function loadPage() {
    setLoading(true);
    setError("");

    try {
      const [
        jobResponse,
        reelsResponse,
      ] = await Promise.all([
        authFetch(
          `${API_BASE_URL}/jobs/${encodeURIComponent(
            jobId,
          )}`,
          {
            cache: "no-store",
          },
        ),

        authFetch(
          `${API_BASE_URL}/reels/job/${encodeURIComponent(
            jobId,
          )}`,
          {
            cache: "no-store",
          },
        ),
      ]);

      const jobData =
        await jobResponse.json();

      const reelsData =
        (await reelsResponse.json()) as ReelsResponse;

      if (!jobResponse.ok) {
        throw new Error(
          typeof jobData?.detail === "string"
            ? jobData.detail
            : "Unable to load job.",
        );
      }

      if (!reelsResponse.ok) {
        throw new Error(
          "Unable to load Job Reels.",
        );
      }

      setJob(jobData);

      setReels(
        Array.isArray(
          reelsData.reels,
        )
          ? reelsData.reels
          : [],
      );

      await loadAnalytics(
        reelsData.reels || [],
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load Job Reels.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function loadAnalytics(
    reelList: Reel[],
  ) {
    const nextAnalytics: Record<
      string,
      Analytics
    > = {};

    await Promise.all(
      reelList.map(
        async (reel) => {
          try {
            const response =
              await authFetch(
                `${API_BASE_URL}/reels/${encodeURIComponent(
                  reel.id,
                )}/analytics`,
                {
                  cache: "no-store",
                },
              );

            if (!response.ok) {
              return;
            }

            const data =
              await response.json();

            if (
              data?.analytics
            ) {
              nextAnalytics[
                reel.id
              ] =
                data.analytics;
            }
          } catch {
            // Analytics should not block the page.
          }
        },
      ),
    );

    setAnalytics(
      nextAnalytics,
    );
  }

  async function createReel() {
    if (!jobId) {
      return;
    }

    setCreating(true);
    setError("");

    try {
      const formData =
        new FormData();

      formData.append(
        "job_id",
        jobId,
      );

      formData.append(
        "employer_id",
        EMPLOYER_ID,
      );

      formData.append(
        "title",
        title ||
          job?.title ||
          "Job Reel",
      );

      formData.append(
        "description",
        description,
      );

      if (useMock) {
        formData.append(
          "mock",
          "true",
        );
      }

      const response =
        await authFetch(
          `${API_BASE_URL}/reels/create`,
          {
            method: "POST",
            body: formData,
          },
        );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : "Unable to create Reel.",
        );
      }

      setTitle("");
      setDescription("");

      await loadPage();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to create Reel.",
      );
    } finally {
      setCreating(false);
    }
  }

  async function processReel(
    reelId: string,
  ) {
    setProcessingId(reelId);
    setError("");

    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/reels/${encodeURIComponent(
            reelId,
          )}/process`,
          {
            method: "POST",
          },
        );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : "Unable to process Reel.",
        );
      }

      await loadPage();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to process Reel.",
      );
    } finally {
      setProcessingId(
        null,
      );
    }
  }

  async function togglePublish(
    reel: Reel,
  ) {
    setPublishingId(
      reel.id,
    );
    setError("");

    try {
      const endpoint =
        reel.published
          ? "unpublish"
          : "publish";

      const response =
        await authFetch(
          `${API_BASE_URL}/reels/${encodeURIComponent(
            reel.id,
          )}/${endpoint}`,
          {
            method: "POST",
          },
        );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : "Unable to update Reel.",
        );
      }

      await loadPage();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update Reel.",
      );
    } finally {
      setPublishingId(
        null,
      );
    }
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-slate-50 px-5 py-10">
        <div className="mx-auto max-w-7xl">
          <p className="text-sm text-slate-500">
            Loading Job Reels...
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">
      <div className="mx-auto max-w-7xl">

        {/* Header */}

        <div className="mb-8">
          <Link
            href={`/recruiter/jobs/${jobId}`}
            className="text-sm font-semibold text-blue-600 hover:text-blue-700"
          >
            â† Back to Job
          </Link>

          <p className="mt-6 text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
            Employer Workspace
          </p>

          <h1 className="mt-2 text-4xl font-bold text-slate-900">
            Job Reels
          </h1>

          <p className="mt-2 max-w-3xl text-slate-600">
            Create short videos for this job,
            publish them to candidates, and
            monitor engagement.
          </p>

          {job && (
            <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-xl font-bold text-slate-900">
                {job.title}
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                {job.company_name ||
                  "Company"}
                {job.location
                  ? ` â€¢ ${job.location}`
                  : ""}
              </p>
            </div>
          )}
        </div>

        {error && (
          <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Create Reel */}

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

          <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                Create
              </p>

              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                Publish a Job Reel
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Add a short video that candidates
                can discover from the Reel feed.
              </p>
            </div>

            <span className="rounded-full bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-700">
              Development upload mode
            </span>
          </div>

          <div className="mt-6 grid gap-5 md:grid-cols-2">

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Reel title
              </label>

              <input
                value={title}
                onChange={(event) =>
                  setTitle(
                    event.target.value,
                  )
                }
                placeholder={
                  job?.title ||
                  "Job Reel"
                }
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Description
              </label>

              <input
                value={description}
                onChange={(event) =>
                  setDescription(
                    event.target.value,
                  )
                }
                placeholder="Why should candidates consider this opportunity?"
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </div>

          </div>

          <div className="mt-5 rounded-xl bg-slate-50 p-4">

            <label className="flex cursor-pointer items-center gap-3">

              <input
                type="checkbox"
                checked={useMock}
                onChange={(event) =>
                  setUseMock(
                    event.target.checked,
                  )
                }
                className="h-4 w-4 rounded border-slate-300"
              />

              <span className="text-sm font-medium text-slate-700">
                Use development mock video
              </span>

            </label>

            <p className="mt-2 text-xs leading-5 text-slate-500">
              Mock mode lets us test the complete
              Reel workflow without requiring an
              actual video file.
            </p>

          </div>

          <div className="mt-5 flex justify-end">

            <button
              type="button"
              onClick={createReel}
              disabled={creating}
              className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              {creating
                ? "Creating..."
                : "Create Reel"}
            </button>

          </div>

        </section>

        {/* Existing reels */}

        <section className="mt-8">

          <div className="flex items-end justify-between">

            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                Published Content
              </p>

              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                Your Job Reels
              </h2>
            </div>

            <span className="rounded-full bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
              {reels.length} Reel
              {reels.length === 1
                ? ""
                : "s"}
            </span>

          </div>

          {reels.length === 0 ? (
            <div className="mt-5 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
              <p className="font-semibold text-slate-700">
                No Reels created yet
              </p>

              <p className="mt-1 text-sm text-slate-500">
                Create your first Job Reel above.
              </p>
            </div>
          ) : (
            <div className="mt-5 space-y-4">

              {reels.map(
                (reel) => {
                  const reelAnalytics =
                    analytics[
                      reel.id
                    ];

                  return (
                    <article
                      key={reel.id}
                      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
                    >

                      <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">

                        <div className="min-w-0">

                          <div className="flex flex-wrap items-center gap-2">

                            <h3 className="text-xl font-bold text-slate-900">
                              {reel.title ||
                                job?.title ||
                                "Job Reel"}
                            </h3>

                            <StatusBadge
                              text={
                                reel.published
                                  ? "Published"
                                  : reel.status ===
                                      "ready"
                                    ? "Ready"
                                    : "Processing"
                              }
                              type={
                                reel.published
                                  ? "success"
                                  : reel.status ===
                                      "ready"
                                    ? "info"
                                    : "warning"
                              }
                            />

                          </div>

                          <p className="mt-2 text-sm text-slate-500">
                            {reel.description ||
                              "No description"}
                          </p>

                          <p className="mt-2 text-xs text-slate-400">
                            {reel.video_filename}
                          </p>

                          <div className="mt-5 grid grid-cols-3 gap-3">

                            <Metric
                              label="Views"
                              value={
                                reelAnalytics
                                  ?.views ??
                                0
                              }
                            />

                            <Metric
                              label="Clicks"
                              value={
                                reelAnalytics
                                  ?.clicks ??
                                0
                              }
                            />

                            <Metric
                              label="Applications"
                              value={
                                reelAnalytics
                                  ?.applications ??
                                0
                              }
                            />

                          </div>

                        </div>

                        <div className="flex shrink-0 flex-col gap-3 lg:w-48">

                          {reel.status !==
                            "ready" && (
                            <button
                              type="button"
                              onClick={() =>
                                processReel(
                                  reel.id,
                                )
                              }
                              disabled={
                                processingId ===
                                reel.id
                              }
                              className="rounded-xl bg-slate-900 px-4 py-3 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
                            >
                              {processingId ===
                              reel.id
                                ? "Processing..."
                                : "Process Reel"}
                            </button>
                          )}

                          {reel.status ===
                            "ready" && (
                            <button
                              type="button"
                              onClick={() =>
                                togglePublish(
                                  reel,
                                )
                              }
                              disabled={
                                publishingId ===
                                reel.id
                              }
                              className={`rounded-xl px-4 py-3 text-sm font-semibold transition ${
                                reel.published
                                  ? "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                                  : "bg-blue-600 text-white hover:bg-blue-700"
                              } disabled:cursor-not-allowed disabled:opacity-50`}
                            >
                              {publishingId ===
                              reel.id
                                ? "Updating..."
                                : reel.published
                                  ? "Unpublish"
                                  : "Publish"}
                            </button>
                          )}

                          {reel.published && (
                            <Link
                              href="/candidate/reels"
                              target="_blank"
                              className="rounded-xl border border-slate-300 px-4 py-3 text-center text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
                            >
                              View Candidate Feed
                            </Link>
                          )}

                        </div>

                      </div>

                    </article>
                  );
                },
              )}

            </div>
          )}

        </section>

      </div>
    </main>
  );
}


/* ============================================================
   STATUS
============================================================ */

function StatusBadge({
  text,
  type,
}: {
  text: string;
  type:
    | "success"
    | "warning"
    | "info";
}) {
  const className =
    type === "success"
      ? "bg-emerald-50 text-emerald-700"
      : type === "warning"
        ? "bg-amber-50 text-amber-700"
        : "bg-blue-50 text-blue-700";

  return (
    <span
      className={`rounded-full px-3 py-1.5 text-xs font-semibold ${className}`}
    >
      {text}
    </span>
  );
}


/* ============================================================
   METRIC
============================================================ */

function Metric({
  label,
  value,
}: {
  label: string;
  value: number;
}) {
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
        {label}
      </p>

      <p className="mt-1 text-xl font-bold text-slate-900">
        {value}
      </p>
    </div>
  );
}

