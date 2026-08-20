"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

type LoginResponse = {
  status: string;
  access_token: string;
  token_type: string;
  user: {
    id: string;
    email: string;
    name: string;
    role: "candidate" | "employer" | "admin";
  };
  detail?: unknown;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

export default function LoginPage() {
  const router = useRouter();

  const [email, setEmail] =
    useState("");

  const [password, setPassword] =
    useState("");

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      const response =
        await fetch(
          `${API_BASE_URL}/auth/login`,
          {
            method: "POST",
            headers: {
              "Content-Type":
                "application/json",
            },
            body: JSON.stringify({
              email,
              password,
            }),
          },
        );

      const data =
        (await response.json()) as LoginResponse;

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data.detail,
            "Invalid email or password.",
          ),
        );
      }

      if (
        !data.access_token ||
        !data.user
      ) {
        throw new Error(
          "Login response was incomplete.",
        );
      }

      /*
       * Store authentication data.
       *
       * Development implementation:
       * localStorage.
       *
       * We will later move to a more secure
       * production authentication strategy.
       */

      localStorage.setItem(
        "access_token",
        data.access_token,
      );

      localStorage.setItem(
        "token_type",
        data.token_type ||
          "bearer",
      );

      localStorage.setItem(
        "user",
        JSON.stringify(
          data.user,
        ),
      );

      localStorage.setItem(
        "user_role",
        data.user.role,
      );

      /* ----------------------------------------------------
         ROLE-BASED REDIRECT
      ---------------------------------------------------- */

      if (
        data.user.role ===
        "admin"
      ) {
        router.replace(
          "/admin",
        );
        return;
      }

      if (
        data.user.role ===
        "employer"
      ) {
        router.replace(
          "/recruiter",
        );
        return;
      }

      router.replace(
        "/candidate",
      );

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to log in.",
      );
    } finally {
      setLoading(false);
    }
  }

  function fillDemoAccount(
    role:
      | "candidate"
      | "employer"
      | "admin",
  ) {
    if (
      role === "candidate"
    ) {
      setEmail(
        "candidate@example.com",
      );

      setPassword(
        "candidate123",
      );

      return;
    }

    if (
      role === "employer"
    ) {
      setEmail(
        "employer@example.com",
      );

      setPassword(
        "employer123",
      );

      return;
    }

    setEmail(
      "admin@example.com",
    );

    setPassword(
      "admin123",
    );
  }

  return (
    <main className="min-h-screen bg-slate-950 px-5 py-10 text-white">

      <div className="mx-auto flex min-h-[90vh] max-w-5xl items-center justify-center">

        <div className="grid w-full max-w-4xl overflow-hidden rounded-3xl border border-white/10 bg-white shadow-2xl lg:grid-cols-2">

          {/* ==================================================
              LEFT PANEL
          ================================================== */}

          <section className="hidden bg-gradient-to-br from-blue-950 via-slate-950 to-slate-900 p-10 lg:block">

            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-400">
              AI Recruitment Platform
            </p>

            <h1 className="mt-5 text-4xl font-bold leading-tight">
              Find the right opportunity.
              <br />
              Hire the right talent.
            </h1>

            <p className="mt-5 max-w-md text-sm leading-7 text-slate-400">
              Manage jobs, applications, AI
              candidate matching, Job Reels,
              messaging and hiring workflows
              from one platform.
            </p>

            <div className="mt-10 space-y-4">

              <Feature
                title="AI Candidate Matching"
                text="Discover relevant candidates using skills, requirements and experience."
              />

              <Feature
                title="Job Reels"
                text="Showcase opportunities through short-form job content."
              />

              <Feature
                title="Direct Communication"
                text="Connect employers and candidates through the built-in messaging hub."
              />

            </div>

          </section>

          {/* ==================================================
              LOGIN FORM
          ================================================== */}

          <section className="bg-white p-7 text-slate-900 sm:p-10">

            <div className="mb-8">

              <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
                Welcome Back
              </p>

              <h2 className="mt-2 text-3xl font-bold">
                Sign in
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                Access your recruitment workspace.
              </p>

            </div>

            <form
              onSubmit={
                handleSubmit
              }
              className="space-y-5"
            >

              {/* Email */}

              <div>

                <label
                  htmlFor="email"
                  className="mb-2 block text-sm font-semibold text-slate-700"
                >
                  Email
                </label>

                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(event) =>
                    setEmail(
                      event.target.value,
                    )
                  }
                  placeholder="you@example.com"
                  autoComplete="email"
                  required
                  className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />

              </div>

              {/* Password */}

              <div>

                <label
                  htmlFor="password"
                  className="mb-2 block text-sm font-semibold text-slate-700"
                >
                  Password
                </label>

                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(event) =>
                    setPassword(
                      event.target.value,
                    )
                  }
                  placeholder="Enter your password"
                  autoComplete="current-password"
                  required
                  className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                />

              </div>

              {/* Error */}

              {error && (
                <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                  {error}
                </div>
              )}

              {/* Submit */}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-blue-600 px-5 py-3.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                {loading
                  ? "Signing in..."
                  : "Sign In"}
              </button>

            </form>

            {/* ==================================================
                DEMO ACCOUNTS
            ================================================== */}

            <div className="mt-8 rounded-2xl border border-slate-200 bg-slate-50 p-5">

              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Development Demo Accounts
              </p>

              <p className="mt-1 text-xs text-slate-400">
                These are temporary accounts for testing.
              </p>

              <div className="mt-4 grid gap-2">

                <DemoButton
                  label="Candidate"
                  email="candidate@example.com"
                  onClick={() =>
                    fillDemoAccount(
                      "candidate",
                    )
                  }
                />

                <DemoButton
                  label="Employer"
                  email="employer@example.com"
                  onClick={() =>
                    fillDemoAccount(
                      "employer",
                    )
                  }
                />

                <DemoButton
                  label="Admin"
                  email="admin@example.com"
                  onClick={() =>
                    fillDemoAccount(
                      "admin",
                    )
                  }
                />

              </div>

            </div>

          </section>

        </div>

      </div>

    </main>
  );
}


/* ============================================================
   FEATURE
============================================================ */

function Feature({
  title,
  text,
}: {
  title: string;
  text: string;
}) {
  return (
    <div className="flex gap-3">

      <div className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-blue-500/15 text-xs text-blue-300">
        ✓
      </div>

      <div>

        <p className="font-semibold text-slate-200">
          {title}
        </p>

        <p className="mt-1 text-sm leading-6 text-slate-500">
          {text}
        </p>

      </div>

    </div>
  );
}


/* ============================================================
   DEMO BUTTON
============================================================ */

function DemoButton({
  label,
  email,
  onClick,
}: {
  label: string;
  email: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-left transition hover:border-blue-300 hover:bg-blue-50"
    >

      <span className="text-sm font-semibold text-slate-800">
        {label}
      </span>

      <span className="text-xs text-slate-400">
        {email}
      </span>

    </button>
  );
}


/* ============================================================
   ERROR HELPER
============================================================ */

function getErrorMessage(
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