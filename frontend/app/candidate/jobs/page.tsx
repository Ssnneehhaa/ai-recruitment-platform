"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

type JobRequirement = {
  type: string;
  name: string;
  priority: string;
  minimum_years?: number | null;
  synonyms?: string[];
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
  published: boolean;
};

type JobsResponse = {
  count: number;
  jobs: Job[];
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

export default function CandidateJobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadJobs();
  }, []);

  const loadJobs = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/jobs`,
        {
          cache: "no-store",
        },
      );

      if (!response.ok) {
        const text = await response.text();

        throw new Error(
          text || "Unable to load jobs.",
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

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">
      <div className="mx-auto max-w-7xl">

        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Candidate Workspace
            </p>

            <h1 className="mt-2 text-4xl font-bold text-slate-900">
              Find Jobs
            </h1>

            <p className="mt-2 max-w-3xl text-slate-600">
              Browse available jobs and explore roles
              that match your skills and experience.
            </p>
          </div>

          <Link
            href="/candidate"
            className="text-sm font-semibold text-blue-600 hover:text-blue-700"
          >
            ← Back to Dashboard
          </Link>
        </div>

        {loading && (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
            <p className="text-sm text-slate-500">
              Loading jobs...
            </p>
          </div>
        )}

        {error && (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
            {error}
          </div>
        )}

        {!loading &&
          !error &&
          jobs.length === 0 && (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
              <h2 className="font-semibold text-slate-800">
                No jobs available yet
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                New opportunities will appear here when
                employers publish jobs.
              </p>
            </div>
          )}

        {!loading &&
          !error &&
          jobs.length > 0 && (
            <div className="grid gap-5 lg:grid-cols-2">
              {jobs.map((job) => (
                <Link
                  key={job.id}
                  href={`/candidate/jobs/${job.id}`}
                  className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
                >
                  <div className="flex items-start justify-between gap-4">

                    <div className="min-w-0">
                      <h2 className="text-xl font-bold text-slate-900">
                        {job.title}
                      </h2>

                      <p className="mt-1 text-sm font-medium text-slate-600">
                        {job.company_name ||
                          "Company not specified"}
                      </p>
                    </div>

                    <span className="rounded-full bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
                      {job.domain || "General"}
                    </span>
                  </div>

                  <div className="mt-5 flex flex-wrap gap-2">
                    {job.location && (
                      <Tag text={job.location} />
                    )}

                    {job.work_mode && (
                      <Tag text={job.work_mode} />
                    )}

                    {job.employment_type && (
                      <Tag text={job.employment_type} />
                    )}

                    {job.salary && (
                      <Tag text={job.salary} />
                    )}
                  </div>

                  <p className="mt-5 line-clamp-3 text-sm leading-6 text-slate-600">
                    {job.description}
                  </p>

                  <p className="mt-5 text-sm font-semibold text-blue-600">
                    View job details →
                  </p>
                </Link>
              ))}
            </div>
          )}

      </div>
    </main>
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