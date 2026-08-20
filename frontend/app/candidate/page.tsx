"use client";

import Link from "next/link";
import { useState } from "react";

type Resume = {
  id: string;
  name: string;
  domain: string;
  version: number;
  status: "Active" | "Archived";
  visibility: "Discoverable" | "Hidden";
};

type Job = {
  id: string;
  title: string;
  company: string;
  location: string;
  mode: string;
  match: number;
};

type Application = {
  id: string;
  job: string;
  company: string;
  status: string;
};

export default function CandidateDashboard() {
  const [discoverable, setDiscoverable] =
    useState(true);

  // Temporary local data for the UI.
  // We will connect these to the backend later.
  const resumes: Resume[] = [
    {
      id: "r1",
      name: "AI-ML Resume.pdf",
      domain: "Artificial Intelligence",
      version: 3,
      status: "Active",
      visibility: "Discoverable",
    },
    {
      id: "r2",
      name: "Backend Resume.pdf",
      domain: "Backend Development",
      version: 2,
      status: "Active",
      visibility: "Hidden",
    },
  ];

  const recommendedJobs: Job[] = [
    {
      id: "j1",
      title: "Generative AI Engineer",
      company: "Tech Company",
      location: "Noida",
      mode: "Hybrid",
      match: 94,
    },
    {
      id: "j2",
      title: "AI/ML Engineer",
      company: "AI Startup",
      location: "Delhi",
      mode: "Remote",
      match: 91,
    },
    {
      id: "j3",
      title: "Python AI Developer",
      company: "Product Company",
      location: "Bangalore",
      mode: "Hybrid",
      match: 87,
    },
  ];

  const applications: Application[] = [
    {
      id: "a1",
      job: "Gen AI Engineer",
      company: "Tech Company",
      status: "Under Review",
    },
    {
      id: "a2",
      job: "ML Engineer",
      company: "AI Startup",
      status: "Interview",
    },
  ];

  const completedProfileFields = [
    true,  // name
    true,  // summary
    true,  // location
    true,  // skills
    true,  // experience
    true,  // resume
    false, // work authorization/preferences
  ];

  const profileCompletion = Math.round(
    (completedProfileFields.filter(Boolean).length /
      completedProfileFields.length) *
      100,
  );

  return (
    <main className="min-h-screen bg-slate-50">
      <div className="mx-auto max-w-7xl px-5 py-8">

        {/* ==================================================
            TOP HEADER
        ================================================== */}

        <header className="mb-8 flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Candidate Workspace
            </p>

            <h1 className="mt-2 text-3xl font-bold text-slate-900 md:text-4xl">
              Welcome back, Sneha
            </h1>

            <p className="mt-2 text-slate-600">
              Manage your profile, resumes, jobs,
              Reels and applications from one place.
            </p>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row">
            <Link
              href="/candidate/reels"
              className="rounded-xl border border-slate-300 px-6 py-3 text-center font-semibold text-slate-700 transition hover:bg-slate-100"
            >
              Watch Job Reels
            </Link>

            <Link
              href="/candidate/jobs"
              className="rounded-xl bg-blue-600 px-6 py-3 text-center font-semibold text-white transition hover:bg-blue-700"
            >
              Browse Jobs
            </Link>
          </div>
        </header>

        {/* ==================================================
            PROFILE + DISCOVERABILITY
        ================================================== */}

        <section className="grid gap-6 lg:grid-cols-[1fr_350px]">

          {/* Profile */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

            <div className="flex flex-col gap-5 md:flex-row md:items-start md:justify-between">

              <div className="flex items-center gap-4">

                <div className="flex h-16 w-16 items-center justify-center rounded-full bg-blue-100 text-xl font-bold text-blue-700">
                  SS
                </div>

                <div>
                  <h2 className="text-2xl font-bold text-slate-900">
                    Sneha Singh
                  </h2>

                  <p className="mt-1 text-slate-500">
                    AI/ML Engineer • Delhi
                  </p>
                </div>

              </div>

              <Link
                href="/candidate/resumes"
                className="rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
              >
                Manage Profile
              </Link>

            </div>

            {/* Completion */}
            <div className="mt-7">

              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold text-slate-700">
                  Profile Completion
                </p>

                <p className="text-sm font-bold text-blue-600">
                  {profileCompletion}%
                </p>
              </div>

              <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-blue-600 transition-all"
                  style={{
                    width: `${profileCompletion}%`,
                  }}
                />
              </div>

              <p className="mt-2 text-xs text-slate-500">
                Complete your profile to improve job
                recommendations and recruiter discovery.
              </p>

            </div>

            {/* Quick info */}
            <div className="mt-7 grid gap-3 sm:grid-cols-3">

              <InfoCard
                label="Skills"
                value="12"
              />

              <InfoCard
                label="Active Resumes"
                value={String(resumes.length)}
              />

              <InfoCard
                label="Applications"
                value={String(applications.length)}
              />

            </div>

          </div>

          {/* Discoverability */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

            <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
              Employer Discoverability
            </p>

            <h2 className="mt-2 text-xl font-bold text-slate-900">
              Let employers discover you
            </h2>

            <p className="mt-2 text-sm leading-6 text-slate-500">
              When enabled, eligible employers can find
              your discoverable profiles and resumes through
              the platform matching system.
            </p>

            <div className="mt-6 flex items-center justify-between">

              <div>
                <p className="font-semibold text-slate-800">
                  {discoverable
                    ? "Discoverable"
                    : "Hidden"}
                </p>

                <p className="mt-1 text-xs text-slate-500">
                  You control this setting.
                </p>
              </div>

              <button
                type="button"
                onClick={() =>
                  setDiscoverable(
                    (value) => !value,
                  )
                }
                className={`relative h-7 w-12 rounded-full transition ${
                  discoverable
                    ? "bg-blue-600"
                    : "bg-slate-300"
                }`}
                aria-label="Toggle discoverability"
              >
                <span
                  className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition ${
                    discoverable
                      ? "left-6"
                      : "left-1"
                  }`}
                />
              </button>

            </div>

          </div>

        </section>

        {/* ==================================================
            QUICK ACTIONS
        ================================================== */}

        <section className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">

          <QuickAction
            href="/candidate/resumes"
            title="My Resumes"
            description="Upload, manage and choose resume versions."
          />

          <QuickAction
            href="/candidate/jobs"
            title="Find Jobs"
            description="Browse jobs and see your best-fit opportunities."
          />

          {/* NEW */}
          <QuickAction
            href="/candidate/reels"
            title="Job Reels"
            description="Watch short job videos and discover opportunities."
          />

          <QuickAction
            href="/candidate/applications"
            title="Applications"
            description="Track interviews, review and hiring stages."
          />

          <QuickAction
            href="/candidate/notifications"
            title="Notifications"
            description="See new job matches and application updates."
          />

        </section>

        {/* ==================================================
            RECOMMENDED JOBS
        ================================================== */}

        <section className="mt-8">

          <div className="flex items-end justify-between">

            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
                AI Recommendations
              </p>

              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                Jobs for You
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Based on your profile, skills and active resumes.
              </p>
            </div>

            <Link
              href="/candidate/jobs"
              className="text-sm font-semibold text-blue-600 hover:text-blue-700"
            >
              View all
            </Link>

          </div>

          <div className="mt-5 grid gap-4 lg:grid-cols-3">

            {recommendedJobs.map(
              (job) => (
                <Link
                  key={job.id}
                  href={`/candidate/jobs/${job.id}`}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
                >

                  <div className="flex items-start justify-between gap-3">

                    <div>
                      <h3 className="font-semibold text-slate-900">
                        {job.title}
                      </h3>

                      <p className="mt-1 text-sm text-slate-500">
                        {job.company}
                      </p>
                    </div>

                    <div className="rounded-full bg-emerald-50 px-3 py-1.5 text-sm font-bold text-emerald-700">
                      {job.match}%
                    </div>

                  </div>

                  <div className="mt-5 flex flex-wrap gap-2">

                    <Tag text={job.location} />
                    <Tag text={job.mode} />

                  </div>

                  <p className="mt-5 text-sm font-medium text-blue-600">
                    View job →
                  </p>

                </Link>
              ),
            )}

          </div>

        </section>

        {/* ==================================================
            APPLICATIONS
        ================================================== */}

        <section className="mt-8">

          <div className="flex items-end justify-between">

            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                Activity
              </p>

              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                Recent Applications
              </h2>
            </div>

            <Link
              href="/candidate/applications"
              className="text-sm font-semibold text-blue-600 hover:text-blue-700"
            >
              View all
            </Link>

          </div>

          <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">

            <div className="space-y-3">

              {applications.map(
                (application) => (
                  <div
                    key={application.id}
                    className="flex flex-col gap-3 rounded-xl border border-slate-200 p-4 md:flex-row md:items-center md:justify-between"
                  >

                    <div>
                      <p className="font-semibold text-slate-900">
                        {application.job}
                      </p>

                      <p className="mt-1 text-sm text-slate-500">
                        {application.company}
                      </p>
                    </div>

                    <StatusBadge
                      status={
                        application.status
                      }
                    />

                  </div>
                ),
              )}

            </div>

          </div>

        </section>

        {/* ==================================================
            FOOTER NAVIGATION
        ================================================== */}

        <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">

            <FooterLink
              href="/candidate/resumes"
              label="Resumes"
            />

            <FooterLink
              href="/candidate/jobs"
              label="Jobs"
            />

            {/* NEW */}
            <FooterLink
              href="/candidate/reels"
              label="Job Reels"
            />

            <FooterLink
              href="/candidate/applications"
              label="Applications"
            />

            <FooterLink
              href="/candidate/notifications"
              label="Notifications"
            />

            <FooterLink
              href="/candidate/messages"
              label="Messages"
            />

          </div>

        </section>

      </div>
    </main>
  );
}


/* ============================================================
   INFO CARD
============================================================ */

function InfoCard({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl bg-slate-50 p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
        {label}
      </p>

      <p className="mt-1 text-2xl font-bold text-slate-900">
        {value}
      </p>
    </div>
  );
}


/* ============================================================
   QUICK ACTION
============================================================ */

function QuickAction({
  href,
  title,
  description,
}: {
  href: string;
  title: string;
  description: string;
}) {
  return (
    <Link
      href={href}
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-300 hover:shadow-md"
    >
      <h3 className="font-semibold text-slate-900">
        {title}
      </h3>

      <p className="mt-2 text-sm leading-6 text-slate-500">
        {description}
      </p>

      <p className="mt-4 text-sm font-semibold text-blue-600">
        Open →
      </p>
    </Link>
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
   APPLICATION STATUS
============================================================ */

function StatusBadge({
  status,
}: {
  status: string;
}) {
  const isInterview =
    status === "Interview";

  const isReview =
    status === "Under Review";

  return (
    <span
      className={`rounded-full px-3 py-1.5 text-xs font-semibold ${
        isInterview
          ? "bg-emerald-50 text-emerald-700"
          : isReview
            ? "bg-amber-50 text-amber-700"
            : "bg-slate-100 text-slate-600"
      }`}
    >
      {status}
    </span>
  );
}


/* ============================================================
   FOOTER LINK
============================================================ */

function FooterLink({
  href,
  label,
}: {
  href: string;
  label: string;
}) {
  return (
    <Link
      href={href}
      className="rounded-xl border border-slate-200 px-4 py-3 text-center text-sm font-semibold text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700"
    >
      {label}
    </Link>
  );
}