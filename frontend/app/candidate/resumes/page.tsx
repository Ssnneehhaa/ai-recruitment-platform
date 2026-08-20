"use client";

import Link from "next/link";
import {
  ChangeEvent,
  useEffect,
  useState,
} from "react";

type Resume = {
  id: string;
  candidate_id: string;
  filename: string;
  file_path: string;
  document_type: string;
  version: number;
  active: boolean;
  created_at: string;
  updated_at: string;
  domain?: string;
  visibility?: string;
};

type ResumeResponse = {
  candidate_id: string;
  count: number;
  resumes: Resume[];
  detail?: unknown;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

const CANDIDATE_ID =
  "demo-candidate-001";

function getToken() {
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

  return token;
}

async function authFetch(
  url: string,
  options: RequestInit = {},
) {
  const token =
    getToken();

  const headers =
    new Headers(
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
      "Session expired.",
    );
  }

  return response;
}

export default function CandidateResumesPage() {
  const [resumes, setResumes] =
    useState<Resume[]>([]);

  const [loading, setLoading] =
    useState(true);

  const [uploading, setUploading] =
    useState(false);

  const [error, setError] =
    useState("");

  const [message, setMessage] =
    useState("");

  const [selectedFile, setSelectedFile] =
    useState<File | null>(null);

  const [domain, setDomain] =
    useState("General");

  const [visibility, setVisibility] =
    useState("visible");

  useEffect(() => {
    void loadResumes();
  }, []);

  async function loadResumes() {
    setLoading(true);
    setError("");

    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/candidate/resumes?candidate_id=${encodeURIComponent(
            CANDIDATE_ID,
          )}`,
        );

      const data =
        (await response.json()) as ResumeResponse;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load resumes.",
          ),
        );
      }

      setResumes(
        data.resumes || [],
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load resumes.",
      );
    } finally {
      setLoading(false);
    }
  }

  function handleFileChange(
    event: ChangeEvent<HTMLInputElement>,
  ) {
    setSelectedFile(
      event.target.files?.[0] ||
        null,
    );
    setMessage("");
    setError("");
  }

  async function uploadResume() {
    if (!selectedFile) {
      setError(
        "Please select a resume file.",
      );
      return;
    }

    setUploading(true);
    setError("");
    setMessage("");

    try {
      const formData =
        new FormData();

      formData.append(
        "file",
        selectedFile,
      );

      formData.append(
        "domain",
        domain,
      );

      formData.append(
        "visibility",
        visibility,
      );

      const response =
        await authFetch(
          `${API_BASE_URL}/candidate/resumes?candidate_id=${encodeURIComponent(
            CANDIDATE_ID,
          )}&domain=${encodeURIComponent(
            domain,
          )}&visibility=${encodeURIComponent(
            visibility,
          )}`,
          {
            method: "POST",
            body: formData,
          },
        );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to upload resume.",
          ),
        );
      }

      setMessage(
        "Resume uploaded and processed successfully.",
      );

      setSelectedFile(null);

      await loadResumes();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to upload resume.",
      );
    } finally {
      setUploading(false);
    }
  }

  async function toggleResume(
    resume: Resume,
  ) {
    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/candidate/resumes/${encodeURIComponent(
            resume.id,
          )}/active?active=${resume.active ? "false" : "true"}`,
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
            "Unable to update resume status.",
          ),
        );
      }

      await loadResumes();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update resume.",
      );
    }
  }

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-10">
      <div className="mx-auto max-w-5xl">
        <div className="mb-8 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Candidate Workspace
            </p>
            <h1 className="mt-2 text-4xl font-bold text-slate-900">
              My Resumes
            </h1>
            <p className="mt-2 text-slate-600">
              Upload, manage and choose the resume versions you use for applications.
            </p>
          </div>

          <Link
            href="/candidate"
            className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-white"
          >
            Dashboard
          </Link>
        </div>

        {error && (
          <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {message && (
          <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
            {message}
          </div>
        )}

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-slate-900">
            Upload Resume
          </h2>

          <div className="mt-5 grid gap-4 md:grid-cols-3">
            <div className="md:col-span-2">
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Resume file
              </label>

              <input
                type="file"
                accept=".pdf,.docx,.xlsx,.xls,.png,.jpg,.jpeg,.webp"
                onChange={handleFileChange}
                className="block w-full rounded-xl border border-slate-300 bg-white p-3 text-sm"
              />

              {selectedFile && (
                <p className="mt-2 text-xs text-slate-500">
                  Selected:{" "}
                  {selectedFile.name}
                </p>
              )}
            </div>

            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Domain
              </label>

              <input
                value={domain}
                onChange={(event) =>
                  setDomain(
                    event.target.value,
                  )
                }
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm"
              />
            </div>
          </div>

          <div className="mt-4 flex flex-col gap-4 md:flex-row md:items-end">
            <div>
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Visibility
              </label>

              <select
                value={visibility}
                onChange={(event) =>
                  setVisibility(
                    event.target.value,
                  )
                }
                className="rounded-xl border border-slate-300 px-4 py-3 text-sm"
              >
                <option value="visible">
                  Visible
                </option>
                <option value="hidden">
                  Hidden
                </option>
              </select>
            </div>

            <button
              type="button"
              onClick={() =>
                void uploadResume()
              }
              disabled={
                uploading ||
                !selectedFile
              }
              className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:bg-slate-300"
            >
              {uploading
                ? "Uploading & processing..."
                : "Upload Resume"}
            </button>
          </div>
        </section>

        <section className="mt-6">
          <div className="mb-4">
            <h2 className="text-2xl font-bold text-slate-900">
              Resume Versions
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              {resumes.length} resume
              {resumes.length === 1
                ? ""
                : "s"} stored
            </p>
          </div>

          {loading ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
              Loading resumes...
            </div>
          ) : resumes.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
              <h3 className="text-xl font-semibold text-slate-800">
                No resumes yet
              </h3>
              <p className="mt-2 text-sm text-slate-500">
                Upload your first resume to start applying.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {resumes.map(
                (resume) => (
                  <div
                    key={resume.id}
                    className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                  >
                    <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="font-bold text-slate-900">
                            {resume.filename}
                          </h3>

                          <span
                            className={`rounded-full px-3 py-1 text-xs font-semibold ${
                              resume.active
                                ? "bg-emerald-50 text-emerald-700"
                                : "bg-slate-100 text-slate-500"
                            }`}
                          >
                            {resume.active
                              ? "Active"
                              : "Archived"}
                          </span>
                        </div>

                        <p className="mt-2 text-sm text-slate-500">
                          Version{" "}
                          {resume.version}
                          {" • "}
                          {resume.document_type.toUpperCase()}
                        </p>

                        {resume.domain && (
                          <p className="mt-1 text-xs text-slate-400">
                            Domain:{" "}
                            {resume.domain}
                          </p>
                        )}
                      </div>

                      <button
                        type="button"
                        onClick={() =>
                          void toggleResume(
                            resume,
                          )
                        }
                        className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        {resume.active
                          ? "Archive"
                          : "Activate"}
                      </button>
                    </div>
                  </div>
                ),
              )}
            </div>
          )}
        </section>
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
  }

  return fallback;
}
