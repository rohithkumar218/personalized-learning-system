import { FormEvent, useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import {
  ArrowLeft,
  Clipboard,
  LoaderCircle,
  MessageSquareText,
  Plus,
  Send,
  ThumbsDown,
  ThumbsUp,
  Trash2,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Link, useSearchParams } from "react-router-dom";

import { Button } from "../components/ui/button";
import { ApiError, apiRequest } from "../lib/api";
import {
  createConversation,
  deleteConversation,
  fetchConversation,
  fetchConversations,
  fetchChatStatus,
  sendChatMessage,
  submitChatFeedback,
  type ChatConversation,
  type ChatConversationSummary,
  type ChatStatus,
} from "../lib/chat";

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError || error instanceof Error ? error.message : fallback;
}

function CodeBlock({ className, children }: { className?: string; children?: ReactNode }) {
  const [copied, setCopied] = useState(false);
  const code = String(children ?? "").replace(/\n$/, "");
  async function copyCode() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // The UI remains usable when clipboard permissions are unavailable.
    }
  }
  if (!className) return <code className="rounded bg-slate-100 px-1.2 py-0.5 text-sm">{children}</code>;
  return (
    <div className="my-4 overflow-hidden rounded-xl border border-slate-700 bg-slate-950">
      <div className="flex justify-end border-b border-slate-700 px-3 py-1">
        <button
          type="button"
          onClick={() => void copyCode()}
          className="flex min-h-9 items-center gap-2 rounded-lg px-2 text-xs font-bold text-slate-200 hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
          aria-label="Copy code"
        >
          <Clipboard className="size-3.5" aria-hidden="true" />
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto p-4 text-sm leading-6 text-slate-100"><code>{children}</code></pre>
    </div>
  );
}

export function ChatPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const lessonParam = searchParams.get("lesson");
  const [status, setStatus] = useState<ChatStatus | null>(null);
  const [conversations, setConversations] = useState<ChatConversationSummary[]>([]);
  const [conversation, setConversation] = useState<ChatConversation | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState<Record<number, 1 | -1>>({});
  const messagesEnd = useRef<HTMLDivElement>(null);
  const initialized = useRef(false);

  const loadConversations = useCallback(async () => {
    const [providerStatus, items] = await Promise.all([
      fetchChatStatus(),
      fetchConversations(),
    ]);
    setStatus(providerStatus);
    setConversations(items);
  }, []);

  const openConversation = useCallback(async (conversationId: string) => {
    setLoading(true);
    setError("");
    try {
      const detail = await fetchConversation(conversationId);
      setConversation(detail);
    } catch (requestError) {
      setError(errorText(requestError, "We could not open this conversation."));
    } finally {
      setLoading(false);
    }
  }, []);

  const startConversation = useCallback(async (lessonSlug: string | null) => {
    setLoading(true);
    setError("");
    try {
      const created = await createConversation(
        lessonSlug ? "Lesson assistance" : "General learning chat",
        lessonSlug,
      );
      setConversation(created);
      setConversations(await fetchConversations());
      if (lessonSlug) {
        setSearchParams({});
      }
    } catch (requestError) {
      setError(errorText(requestError, "We could not start a conversation."));
    } finally {
      setLoading(false);
    }
  }, [setSearchParams]);

  useEffect(() => {
    if (initialized.current) return;
    initialized.current = true;
    void (async () => {
      try {
        await loadConversations();
        const items = await fetchConversations();
        if (lessonParam) {
          await startConversation(lessonParam);
        } else if (items.length > 0) {
          await openConversation(items[0].id);
        } else {
          await startConversation(null);
        }
      } catch (requestError) {
        setError(errorText(requestError, "We could not load Chat Buddy."));
        setLoading(false);
      }
    })();
  }, [lessonParam, loadConversations, openConversation, startConversation]);

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ block: "nearest" });
  }, [conversation?.messages.length, sending]);

  async function submitMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!conversation || !input.trim()) return;
    setSending(true);
    setError("");
    try {
      const response = await sendChatMessage(
        conversation.id,
        input.trim(),
        lessonParam ?? conversation.lesson_slug,
      );
      setConversation(response.conversation);
      setInput("");
      setConversations(await fetchConversations());
    } catch (requestError) {
      setError(errorText(requestError, "The assistant could not respond."));
    } finally {
      setSending(false);
    }
  }

  async function removeConversation() {
    if (!conversation) return;
    setLoading(true);
    setError("");
    try {
      await deleteConversation(conversation.id);
      setConversations(await fetchConversations());
      await startConversation(conversation.lesson_slug);
    } catch (requestError) {
      setError(errorText(requestError, "We could not clear this conversation."));
    } finally {
      setLoading(false);
    }
  }

  async function rateMessage(messageId: number, rating: 1 | -1) {
    try {
      await submitChatFeedback(messageId, rating);
      setFeedback((current) => ({ ...current, [messageId]: rating }));
    } catch (requestError) {
      setError(errorText(requestError, "We could not save your feedback."));
    }
  }

  const suggestedQuestions = conversation?.lesson_slug
    ? [
        "Summarize this lesson in simple language.",
        "Give me one hint for the lesson exercise.",
        "Explain a difficult concept in this lesson.",
      ]
    : [
        "Explain a Python concept simply.",
        "Help me debug my code.",
        "Give me a short practice question.",
      ];

  return (
    <main className="mx-auto min-h-[calc(100vh-64px)] max-w-7xl px-4 py-6 sm:px-6 sm:py-8">
      <Link
        to="/dashboard"
        className="mb-4 inline-flex min-h-11 items-center gap-2 rounded-lg pr-3 text-sm font-bold text-primary hover:underline focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-200"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Back to dashboard
      </Link>

      <div className="grid min-h-[calc(100vh-180px)] overflow-hidden rounded-3xl border border-indigo-100 bg-white shadow-card lg:grid-cols-[260px_minmax(0,1fr)]">
        <aside className="border-b border-indigo-100 p-4 lg:border-b-0 lg:border-r">
          <Button
            className="w-full"
            onClick={() => void startConversation(null)}
            disabled={loading || sending}
          >
            <Plus className="size-4" aria-hidden="true" />
            New conversation
          </Button>
          <nav className="mt-4 max-h-48 space-y-1 overflow-y-auto lg:max-h-[calc(100vh-280px)]" aria-label="Chat conversations">
            {conversations.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => void openConversation(item.id)}
                className={`w-full rounded-xl px-3 py-3 text-left transition-colors ${
                  conversation?.id === item.id
                    ? "bg-indigo-50 text-primary"
                    : "text-slate-700 hover:bg-slate-50"
                }`}
              >
                <span className="block truncate text-sm font-bold">{item.title}</span>
                <span className="mt-1 block truncate text-xs text-slate-500">
                  {item.last_message ?? `${item.message_count} messages`}
                </span>
              </button>
            ))}
            {conversations.length === 0 && (
              <p className="px-3 py-4 text-sm text-slate-500">No conversations yet.</p>
            )}
          </nav>
        </aside>

        <section className="flex min-h-[620px] flex-col" aria-label="AI Chat Buddy conversation">
          <header className="flex items-start justify-between gap-4 border-b border-indigo-100 px-5 py-4 sm:px-7">
            <div>
              <p className="text-xs font-bold uppercase tracking-wide text-primary">AI Chat Buddy</p>
              <h1 className="mt-1 font-heading text-xl font-bold">
                {conversation?.lesson_slug
                  ? `Lesson help · ${conversation.lesson_slug}`
                  : "Your personalized tutor"}
              </h1>
            </div>
            {conversation && (
              <button
                type="button"
                onClick={() => void removeConversation()}
                className="flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-bold text-red-700 hover:bg-red-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-red-100"
                aria-label="Clear current conversation"
              >
                <Trash2 className="size-4" aria-hidden="true" />
                <span className="hidden sm:inline">Clear</span>
              </button>
            )}
          </header>

          {status && !status.configured && (
            <p role="status" className="mx-5 mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-950 sm:mx-7">
              {status.message}
            </p>
          )}
          {error && (
            <p role="alert" className="mx-5 mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 sm:mx-7">
              {error}
            </p>
          )}

          <div className="flex-1 space-y-5 overflow-y-auto px-5 py-6 sm:px-7" aria-live="polite">
            {loading ? (
              <div className="flex items-center gap-3 text-sm font-semibold text-slate-500">
                <LoaderCircle className="size-5 animate-spin" aria-hidden="true" />
                Loading conversation…
              </div>
            ) : conversation?.messages.length === 0 ? (
              <div className="mx-auto max-w-xl py-8 text-center">
                <span className="mx-auto grid size-12 place-items-center rounded-2xl bg-indigo-50 text-primary">
                  <MessageSquareText className="size-6" aria-hidden="true" />
                </span>
                <h2 className="mt-4 font-heading text-2xl font-bold">What would you like to understand?</h2>
                <p className="mt-2 leading-7 text-slate-600">
                  Ask about a concept, paste an error, or request a hint. The tutor uses your learning level and course context.
                </p>
                <div className="mt-5 flex flex-wrap justify-center gap-2">
                  {suggestedQuestions.map((question) => (
                    <button
                      key={question}
                      type="button"
                      onClick={() => setInput(question)}
                      className="min-h-11 rounded-full border border-indigo-200 bg-white px-4 text-sm font-bold text-primary hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-100"
                    >
                      {question}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              conversation?.messages.map((message) => (
                <article
                  key={message.id}
                  className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[90%] rounded-2xl px-4 py-3 sm:max-w-[78%] ${
                      message.role === "user"
                        ? "bg-primary text-white"
                        : "border border-indigo-100 bg-indigo-50/50 text-slate-800"
                    }`}
                  >
                    {message.role === "assistant" ? (
                      <ReactMarkdown
                        remarkPlugins={[remarkGfm]}
                        components={{
                          code: ({ className, children }) =>
                            <CodeBlock className={className}>{children}</CodeBlock>,
                          a: ({ children, href }) =>
                            <a href={href} target="_blank" rel="noreferrer" className="underline">{children}</a>,
                        }}
                      >
                        {message.content}
                      </ReactMarkdown>
                    ) : (
                      <p className="whitespace-pre-wrap leading-7">{message.content}</p>
                    )}
                    {message.role === "assistant" && (
                      <div className="mt-3 flex gap-1 border-t border-indigo-100 pt-2">
                        <button
                          type="button"
                          onClick={() => void rateMessage(message.id, 1)}
                          className={`grid size-9 place-items-center rounded-lg ${feedback[message.id] === 1 ? "bg-green-100 text-green-800" : "text-slate-500 hover:bg-white"}`}
                          aria-label="Helpful response"
                        >
                          <ThumbsUp className="size-4" aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          onClick={() => void rateMessage(message.id, -1)}
                          className={`grid size-9 place-items-center rounded-lg ${feedback[message.id] === -1 ? "bg-red-100 text-red-800" : "text-slate-500 hover:bg-white"}`}
                          aria-label="Not helpful response"
                        >
                          <ThumbsDown className="size-4" aria-hidden="true" />
                        </button>
                      </div>
                    )}
                  </div>
                </article>
              ))
            )}
            {sending && (
              <div className="flex justify-start">
                <div className="flex items-center gap-2 rounded-2xl border border-indigo-100 bg-indigo-50 px-4 py-3 text-sm font-semibold text-slate-600">
                  <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
                  Chat Buddy is thinking…
                </div>
              </div>
            )}
            <div ref={messagesEnd} />
          </div>

          <form onSubmit={(event) => void submitMessage(event)} className="border-t border-indigo-100 p-4 sm:p-5">
            <div className="flex items-end gap-3">
              <label className="min-w-0 flex-1">
                <span className="sr-only">Message AI Chat Buddy</span>
                <textarea
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      event.currentTarget.form?.requestSubmit();
                    }
                  }}
                  maxLength={4000}
                  rows={2}
                  placeholder="Ask about this concept or paste code…"
                  className="min-h-14 w-full resize-none rounded-xl border border-indigo-200 px-4 py-3 text-base text-slate-900 outline-none focus:border-primary focus:ring-4 focus:ring-indigo-100"
                />
              </label>
              <Button type="submit" disabled={!conversation || !input.trim() || sending} aria-label="Send message">
                {sending
                  ? <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
                  : <Send className="size-4" aria-hidden="true" />}
                <span className="hidden sm:inline">Send</span>
              </Button>
            </div>
            <p className="mt-2 text-right text-xs text-slate-500">{input.length}/4000</p>
          </form>
        </section>
      </div>
    </main>
  );
}
