"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type Notification = {
  id: string;
  type: string;
  title: string;
  message: string;
  read: boolean;
  related_job_id?: string | null;
  related_application_id?: string | null;
  created_at: string;
};

type NotificationsResponse = {
  candidate_id: string;
  count: number;
  unread_count: number;
  notifications: Notification[];
  detail?: unknown;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

const CANDIDATE_ID =
  "demo-candidate-001";

function getToken() {
  const token =
    localStorage.getItem("access_token");

  if (!token) {
    window.location.href = "/login";
    throw new Error("Authentication required.");
  }

  return token;
}

async function authFetch(
  url: string,
  options: RequestInit = {},
) {
  const token = getToken();

  const headers = new Headers(
    options.headers,
  );

  headers.set(
    "Authorization",
    `Bearer ${token}`,
  );

  const response = await fetch(
    url,
    {
      ...options,
      headers,
      cache:
        options.cache || "no-store",
    },
  );

  if (
    response.status === 401 ||
    response.status === 403
  ) {
    localStorage.removeItem("access_token");
    localStorage.removeItem("token_type");
    localStorage.removeItem("user");
    localStorage.removeItem("user_role");
    window.location.href = "/login";
    throw new Error("Session expired.");
  }

  return response;
}

export default function NotificationsPage() {
  const [notifications, setNotifications] =
    useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] =
    useState(0);
  const [loading, setLoading] =
    useState(true);
  const [error, setError] =
    useState("");

  useEffect(() => {
    void loadNotifications();
  }, []);

  async function loadNotifications() {
    setLoading(true);
    setError("");

    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/notifications?candidate_id=${encodeURIComponent(
            CANDIDATE_ID,
          )}`,
        );

      const data =
        (await response.json()) as NotificationsResponse;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load notifications.",
          ),
        );
      }

      setNotifications(
        data.notifications || [],
      );

      setUnreadCount(
        data.unread_count || 0,
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load notifications.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function markRead(
    notificationId: string,
  ) {
    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/notifications/${encodeURIComponent(
            notificationId,
          )}/read?candidate_id=${encodeURIComponent(
            CANDIDATE_ID,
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
            "Unable to update notification.",
          ),
        );
      }

      await loadNotifications();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update notification.",
      );
    }
  }

  async function markAllRead() {
    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/notifications/read-all?candidate_id=${encodeURIComponent(
            CANDIDATE_ID,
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
            "Unable to mark notifications as read.",
          ),
        );
      }

      await loadNotifications();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to mark notifications as read.",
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
              Notifications
            </h1>
            <p className="mt-2 text-slate-600">
              Stay updated about your applications and opportunities.
            </p>
          </div>

          <div className="flex gap-3">
            {unreadCount > 0 && (
              <button
                type="button"
                onClick={() =>
                  void markAllRead()
                }
                className="rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
              >
                Mark all read
              </button>
            )}

            <Link
              href="/candidate"
              className="rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-white"
            >
              Dashboard
            </Link>
          </div>
        </div>

        {error && (
          <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="mb-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-sm text-slate-500">
            Unread notifications
          </p>
          <p className="mt-1 text-3xl font-bold text-slate-900">
            {unreadCount}
          </p>
        </div>

        {loading ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
            <p className="text-sm text-slate-500">
              Loading notifications...
            </p>
          </div>
        ) : notifications.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
            <h2 className="text-xl font-semibold text-slate-800">
              No notifications
            </h2>
            <p className="mt-2 text-sm text-slate-500">
              You’re all caught up.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {notifications.map(
              (notification) => (
                <div
                  key={notification.id}
                  className={`rounded-2xl border p-5 shadow-sm ${
                    notification.read
                      ? "border-slate-200 bg-white"
                      : "border-blue-200 bg-blue-50"
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="font-semibold text-slate-900">
                          {notification.title}
                        </h2>

                        {!notification.read && (
                          <span className="rounded-full bg-blue-600 px-2.5 py-1 text-[10px] font-bold uppercase text-white">
                            New
                          </span>
                        )}
                      </div>

                      <p className="mt-2 text-sm leading-6 text-slate-600">
                        {notification.message}
                      </p>

                      <p className="mt-2 text-xs text-slate-400">
                        {formatDate(
                          notification.created_at,
                        )}
                      </p>
                    </div>

                    {!notification.read && (
                      <button
                        type="button"
                        onClick={() =>
                          void markRead(
                            notification.id,
                          )
                        }
                        className="shrink-0 rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-white"
                      >
                        Mark read
                      </button>
                    )}
                  </div>
                </div>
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

function formatDate(
  value: string,
) {
  const date = new Date(value);

  if (
    Number.isNaN(
      date.getTime(),
    )
  ) {
    return value;
  }

  return date.toLocaleString(
    undefined,
    {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    },
  );
}
