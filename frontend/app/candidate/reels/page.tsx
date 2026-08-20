"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type Reel = {
  id: string;
  job_id: string;
  employer_id?: string | null;
  title?: string | null;
  description?: string | null;
  video_path: string;
  video_filename: string;
  duration_seconds?: number | null;
  status: string;
  moderation_status: string;
  published: boolean;
  job_title?: string;
  job_location?: string;
};

type ReelFeedResponse = {
  status: string;
  count: number;
  reels: Reel[];
  detail?: unknown;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

const CANDIDATE_ID =
  "demo-candidate-001";

async function fetchFeed() {
  const response =
    await fetch(
      `${API_BASE_URL}/reels/feed?candidate_id=${encodeURIComponent(
        CANDIDATE_ID,
      )}`,
      {
        cache: "no-store",
      },
    );

  if (!response.ok) {
    const data =
      await response.json();

    throw new Error(
      getError(
        data.detail,
        "Unable to load Reels.",
      ),
    );
  }

  return (await response.json()) as ReelFeedResponse;
}

export default function CandidateReelsPage() {
  const [reels, setReels] =
    useState<Reel[]>([]);
  const [loading, setLoading] =
    useState(true);
  const [error, setError] =
    useState("");

  useEffect(() => {
    void loadReels();
  }, []);

  async function loadReels() {
    setLoading(true);
    setError("");

    try {
      const data =
        await fetchFeed();

      setReels(
        data.reels || [],
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load Reels.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function trackEvent(
    reel: Reel,
    eventType: "VIEW" | "CLICK",
  ) {
    try {
      await fetch(
        `${API_BASE_URL}/reels/${encodeURIComponent(
          reel.id,
        )}/events?event_type=${eventType}&candidate_id=${encodeURIComponent(
          CANDIDATE_ID,
        )}`,
        {
          method: "POST",
        },
      );
    } catch {
      // Analytics failure should never block the feed.
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-8 text-white">
      <div className="mx-auto max-w-5xl">
        <div className="mb-8 flex items-end justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-400">
              Candidate Workspace
            </p>
            <h1 className="mt-2 text-4xl font-bold">
              Job Reels
            </h1>
            <p className="mt-2 text-slate-400">
              Discover opportunities through short-form job content.
            </p>
          </div>

          <Link
            href="/candidate"
            className="rounded-xl border border-white/20 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/10"
          >
            Dashboard
          </Link>
        </div>

        {error && (
          <div className="mb-5 rounded-xl border border-red-400/30 bg-red-500/10 p-4 text-sm text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <div className="rounded-3xl border border-white/10 bg-white/5 p-12 text-center">
            Loading Reels...
          </div>
        ) : reels.length === 0 ? (
          <div className="rounded-3xl border border-white/10 bg-white/5 p-12 text-center">
            <h2 className="text-xl font-semibold">
              No published Reels yet
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              New job Reels will appear here.
            </p>
          </div>
        ) : (
          <div className="grid gap-6 md:grid-cols-2">
            {reels.map(
              (reel) => (
                <article
                  key={reel.id}
                  className="overflow-hidden rounded-3xl border border-white/10 bg-white/5"
                  onMouseEnter={() =>
                    void trackEvent(
                      reel,
                      "VIEW",
                    )
                  }
                >
                  <div className="aspect-[9/13] bg-black">
                    <video
                      src={`${API_BASE_URL}/reels/media?path=${encodeURIComponent(
                        reel.video_path,
                      )}`}
                      controls
                      playsInline
                      className="h-full w-full object-cover"
                    />
                  </div>

                  <div className="p-5">
                    <p className="text-xs font-semibold uppercase tracking-wide text-blue-400">
                      {reel.job_title ||
                        "Job Opportunity"}
                    </p>

                    <h2 className="mt-2 text-xl font-bold">
                      {reel.title ||
                        reel.job_title ||
                        "Job Reel"}
                    </h2>

                    {reel.job_location && (
                      <p className="mt-1 text-sm text-slate-400">
                        {reel.job_location}
                      </p>
                    )}

                    {reel.description && (
                      <p className="mt-3 text-sm leading-6 text-slate-300">
                        {reel.description}
                      </p>
                    )}

                    <Link
                      href={`/candidate/jobs/${reel.job_id}`}
                      onClick={() =>
                        void trackEvent(
                          reel,
                          "CLICK",
                        )
                      }
                      className="mt-5 inline-block rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
                    >
                      View Job
                    </Link>
                  </div>
                </article>
              ),
            )}
          </div>
        )}
      </div>
    </main>
  );
}

function getError(
  detail: unknown,
  fallback: string,
) {
  if (
    typeof detail === "string" &&
    detail.trim()
  ) {
    return detail;
  }

  return fallback;
}
