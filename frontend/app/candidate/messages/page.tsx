"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type Conversation = {
  id: string;
  candidate_id: string;
  employer_id: string;
  job_id?: string | null;
  application_id?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  last_message?: {
    id: string;
    sender_type: string;
    message: string;
    read: number;
    created_at: string;
  } | null;
  unread_count?: number;
};

type Message = {
  id: string;
  conversation_id: string;
  sender_type: "candidate" | "employer";
  sender_id: string;
  message: string;
  read: number;
  created_at: string;
};

type ConversationsResponse = {
  status: string;
  count: number;
  conversations: Conversation[];
  detail?: unknown;
};

type ConversationResponse = {
  status: string;
  conversation: Conversation;
  messages: Message[];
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

  if (
    options.body &&
    !headers.has("Content-Type")
  ) {
    headers.set(
      "Content-Type",
      "application/json",
    );
  }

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

export default function CandidateMessagesPage() {
  const [conversations, setConversations] =
    useState<Conversation[]>([]);
  const [selectedConversationId, setSelectedConversationId] =
    useState<string | null>(null);
  const [messages, setMessages] =
    useState<Message[]>([]);
  const [messageText, setMessageText] =
    useState("");
  const [loading, setLoading] =
    useState(true);
  const [loadingMessages, setLoadingMessages] =
    useState(false);
  const [sending, setSending] =
    useState(false);
  const [error, setError] =
    useState("");

  useEffect(() => {
    void loadConversations();
  }, []);

  async function loadConversations() {
    setLoading(true);
    setError("");

    try {
      const response = await authFetch(
        `${API_BASE_URL}/messages/conversations?user_type=candidate&user_id=${encodeURIComponent(
          CANDIDATE_ID,
        )}`,
      );

      const data =
        (await response.json()) as ConversationsResponse;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load conversations.",
          ),
        );
      }

      const list =
        data.conversations || [];

      setConversations(list);

      if (
        list.length > 0 &&
        !selectedConversationId
      ) {
        await openConversation(
          list[0].id,
        );
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load conversations.",
      );
    } finally {
      setLoading(false);
    }
  }

  async function openConversation(
    conversationId: string,
  ) {
    setSelectedConversationId(
      conversationId,
    );
    setLoadingMessages(true);
    setError("");

    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/messages/conversations/${encodeURIComponent(
            conversationId,
          )}`,
        );

      const data =
        (await response.json()) as ConversationResponse;

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to load conversation.",
          ),
        );
      }

      setMessages(
        data.messages || [],
      );

      await markConversationRead(
        conversationId,
      );

      setConversations(
        (current) =>
          current.map(
            (conversation) =>
              conversation.id ===
              conversationId
                ? {
                    ...conversation,
                    unread_count: 0,
                  }
                : conversation,
          ),
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load conversation.",
      );
    } finally {
      setLoadingMessages(false);
    }
  }

  async function markConversationRead(
    conversationId: string,
  ) {
    try {
      await authFetch(
        `${API_BASE_URL}/messages/conversations/${encodeURIComponent(
          conversationId,
        )}/read?user_type=candidate`,
        {
          method: "PATCH",
        },
      );
    } catch {
      // Read state should not block the UI.
    }
  }

  async function sendMessage() {
    const text =
      messageText.trim();

    if (
      !selectedConversationId ||
      !text ||
      sending
    ) {
      return;
    }

    setSending(true);
    setError("");

    try {
      const response =
        await authFetch(
          `${API_BASE_URL}/messages/conversations/${encodeURIComponent(
            selectedConversationId,
          )}/messages`,
          {
            method: "POST",
            body: JSON.stringify({
              sender_type: "candidate",
              sender_id:
                CANDIDATE_ID,
              message: text,
            }),
          },
        );

      const data =
        (await response.json()) as {
          status?: string;
          message?: Message;
          detail?: unknown;
        };

      if (!response.ok) {
        throw new Error(
          getError(
            data.detail,
            "Unable to send message.",
          ),
        );
      }

      if (data.message) {
        setMessages(
          (current) => [
            ...current,
            data.message!,
          ],
        );
      }

      setMessageText("");
      await loadConversations();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to send message.",
      );
    } finally {
      setSending(false);
    }
  }

  const selectedConversation =
    conversations.find(
      (conversation) =>
        conversation.id ===
        selectedConversationId,
    ) || null;

  return (
    <main className="min-h-screen bg-slate-50">
      <div className="mx-auto max-w-7xl px-5 py-8">
        <header className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-blue-600">
              Candidate Workspace
            </p>
            <h1 className="mt-2 text-3xl font-bold text-slate-900">
              Messages
            </h1>
            <p className="mt-1 text-slate-500">
              Communicate directly with employers.
            </p>
          </div>

          <Link
            href="/candidate"
            className="rounded-xl border border-slate-300 px-5 py-3 text-center text-sm font-semibold text-slate-700 hover:bg-white"
          >
            Back to Dashboard
          </Link>
        </header>

        {error && (
          <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        <section className="grid min-h-[650px] overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm lg:grid-cols-[340px_1fr]">
          <aside className="border-b border-slate-200 lg:border-b-0 lg:border-r">
            <div className="border-b border-slate-200 p-5">
              <h2 className="font-semibold text-slate-900">
                Conversations
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                {conversations.length} conversation
                {conversations.length === 1
                  ? ""
                  : "s"}
              </p>
            </div>

            {loading ? (
              <div className="p-5 text-sm text-slate-500">
                Loading conversations...
              </div>
            ) : conversations.length === 0 ? (
              <div className="p-6 text-center">
                <p className="font-semibold text-slate-800">
                  No messages yet
                </p>
                <p className="mt-1 text-sm text-slate-500">
                  Employer conversations will appear here.
                </p>
              </div>
            ) : (
              <div className="divide-y">
                {conversations.map(
                  (conversation) => (
                    <button
                      key={conversation.id}
                      type="button"
                      onClick={() =>
                        void openConversation(
                          conversation.id,
                        )
                      }
                      className={`w-full p-5 text-left transition ${
                        selectedConversationId ===
                        conversation.id
                          ? "bg-blue-50"
                          : "hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="font-semibold text-slate-900">
                            Employer
                          </p>
                          <p className="mt-1 truncate text-sm text-slate-500">
                            {conversation.last_message?.message ||
                              "No messages yet"}
                          </p>
                        </div>

                        {!!conversation.unread_count && (
                          <span className="flex h-6 min-w-6 items-center justify-center rounded-full bg-blue-600 px-2 text-xs font-bold text-white">
                            {conversation.unread_count}
                          </span>
                        )}
                      </div>
                    </button>
                  ),
                )}
              </div>
            )}
          </aside>

          <div className="flex min-h-[650px] flex-col">
            {!selectedConversation ? (
              <div className="flex flex-1 items-center justify-center p-8 text-center">
                <div>
                  <h2 className="text-xl font-bold text-slate-900">
                    Select a conversation
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Choose a conversation to start messaging.
                  </p>
                </div>
              </div>
            ) : (
              <>
                <div className="border-b border-slate-200 p-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-blue-600">
                    Employer Conversation
                  </p>
                  <h2 className="mt-1 text-lg font-bold text-slate-900">
                    Employer
                  </h2>
                  {selectedConversation.job_id && (
                    <p className="mt-1 text-xs text-slate-500">
                      Job ID:{" "}
                      {selectedConversation.job_id}
                    </p>
                  )}
                </div>

                <div className="flex-1 space-y-4 overflow-y-auto bg-slate-50 p-5">
                  {loadingMessages ? (
                    <p className="text-center text-sm text-slate-500">
                      Loading messages...
                    </p>
                  ) : messages.length === 0 ? (
                    <div className="flex h-full min-h-[400px] items-center justify-center text-center">
                      <div>
                        <p className="font-semibold text-slate-700">
                          No messages yet
                        </p>
                        <p className="mt-1 text-sm text-slate-500">
                          Send the first message.
                        </p>
                      </div>
                    </div>
                  ) : (
                    messages.map(
                      (message) => {
                        const mine =
                          message.sender_type ===
                          "candidate";

                        return (
                          <div
                            key={message.id}
                            className={`flex ${
                              mine
                                ? "justify-end"
                                : "justify-start"
                            }`}
                          >
                            <div
                              className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                                mine
                                  ? "bg-blue-600 text-white"
                                  : "bg-white text-slate-800 shadow-sm"
                              }`}
                            >
                              <p className="whitespace-pre-wrap text-sm leading-6">
                                {message.message}
                              </p>
                              <p
                                className={`mt-2 text-[10px] ${
                                  mine
                                    ? "text-blue-100"
                                    : "text-slate-400"
                                }`}
                              >
                                {formatTime(
                                  message.created_at,
                                )}
                              </p>
                            </div>
                          </div>
                        );
                      },
                    )
                  )}
                </div>

                <div className="border-t border-slate-200 bg-white p-4">
                  <div className="flex items-end gap-3">
                    <textarea
                      value={messageText}
                      onChange={(event) =>
                        setMessageText(
                          event.target.value,
                        )
                      }
                      onKeyDown={(event) => {
                        if (
                          event.key ===
                            "Enter" &&
                          !event.shiftKey
                        ) {
                          event.preventDefault();
                          void sendMessage();
                        }
                      }}
                      rows={2}
                      placeholder="Write a message..."
                      className="min-h-[52px] flex-1 resize-none rounded-2xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                    />

                    <button
                      type="button"
                      onClick={() =>
                        void sendMessage()
                      }
                      disabled={
                        sending ||
                        !messageText.trim()
                      }
                      className="rounded-2xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white disabled:bg-slate-300"
                    >
                      {sending
                        ? "Sending..."
                        : "Send"}
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>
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

function formatTime(value: string) {
  const date = new Date(value);

  if (
    Number.isNaN(
      date.getTime(),
    )
  ) {
    return value;
  }

  return date.toLocaleTimeString(
    undefined,
    {
      hour: "numeric",
      minute: "2-digit",
    },
  );
}
