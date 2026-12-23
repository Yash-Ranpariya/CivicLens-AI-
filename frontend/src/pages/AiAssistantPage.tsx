import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  BookOpen,
  FileEdit,
  Languages,
  MessageSquare,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api, ApiError } from "../api/client";
import { useToast } from "../context/ToastContext";
import type {
  AssistantLanguage,
  ChatMessageRecord,
  ComplaintCategory,
  ComplaintDraftResponse,
  GenAIStatusResponse,
} from "../types/api";
import { CATEGORY_LABELS, formatDateTime } from "../lib/format";
import { AppShell } from "../components/layout/AppShell";
import {
  Button,
  ConfirmDialog,
  PriorityBadge,
  Skeleton,
  StatusBadge,
  SurfaceCard,
} from "../components/ui/Primitives";

const LANGUAGE_OPTIONS: Array<{ code: AssistantLanguage; label: string; native: string }> = [
  { code: "en", label: "English", native: "EN" },
  { code: "gu", label: "Gujarati", native: "ગુજરાતી" },
  { code: "hi", label: "Hindi", native: "हिन्दी" },
];

const SUGGESTED_QUESTIONS: Record<AssistantLanguage, string[]> = {
  en: [
    "How do I report a pothole or damaged road?",
    "What is the status of my latest complaints?",
    "Which waste classes does Garbage AI detect?",
    "How is complaint priority determined?",
  ],
  gu: [
    "ખાડા કે તૂટેલા રોડની ફરિયાદ કેવી રીતે નોંધાવવી?",
    "મારી તાજેતરની ફરિયાદની સ્થિતિ શું છે?",
    "કચરા અને પાણી લીકેજના ફોટા કેવી રીતે અપલોડ કરવા?",
    "ફરિયાદની અગ્રતા કેવી રીતે નક્કી થાય છે?",
  ],
  hi: [
    "सड़क के गड्ढे की शिकायत कैसे दर्ज करें?",
    "मेरी हाल की शिकायतों की स्थिति क्या है?",
    "कचरा और पानी रिसाव की रिपोर्ट कैसे भेजें?",
    "शिकायत की प्राथमिकता कैसे तय होती है?",
  ],
};

export function AiAssistantPage() {
  const navigate = useNavigate();
  const { pushToast } = useToast();
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const [tab, setTab] = useState<"chat" | "writer">("chat");
  const [language, setLanguage] = useState<AssistantLanguage>("en");
  const [statusInfo, setStatusInfo] = useState<GenAIStatusResponse | null>(null);
  const [history, setHistory] = useState<ChatMessageRecord[]>([]);
  const [loadingInit, setLoadingInit] = useState(true);

  const [inputMsg, setInputMsg] = useState("");
  const [sending, setSending] = useState(false);
  const [confirmClearOpen, setConfirmClearOpen] = useState(false);
  const [clearing, setClearing] = useState(false);

  // Complaint Writer state
  const [rawNote, setRawNote] = useState("");
  const [locationHint, setLocationHint] = useState("");
  const [categoryHint, setCategoryHint] = useState<ComplaintCategory | "">("");
  const [drafting, setDrafting] = useState(false);
  const [draftResult, setDraftResult] = useState<ComplaintDraftResponse | null>(null);
  const [draftError, setDraftError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoadingInit(true);
    try {
      const [st, hist] = await Promise.all([api.getGenAiStatus(), api.getGenAiHistory()]);
      setStatusInfo(st);
      setHistory(hist);
    } catch {
      pushToast({ kind: "error", title: "Could not load GenAI assistant status" });
    } finally {
      setLoadingInit(false);
    }
  }, [pushToast]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history, sending]);

  const sendMessage = async (textOverride?: string) => {
    const content = (textOverride ?? inputMsg).trim();
    if (!content || sending) return;

    const optimisticUser: ChatMessageRecord = {
      id: `local-${Date.now()}`,
      role: "user",
      content,
      language,
      sources: [],
      tracked_complaints: [],
      created_at: new Date().toISOString(),
    };
    setHistory((prev) => [...prev, optimisticUser]);
    if (!textOverride) setInputMsg("");
    setSending(true);

    try {
      const res = await api.genaiChat({ message: content, language });
      const assistantMsg: ChatMessageRecord = {
        id: `srv-${Date.now()}`,
        role: "assistant",
        content: res.answer,
        language: res.language,
        sources: res.sources,
        tracked_complaints: res.tracked_complaints,
        created_at: res.created_at,
      };
      setHistory((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setHistory((prev) => prev.filter((m) => m.id !== optimisticUser.id));
      const detail = err instanceof ApiError ? err.message : "Assistant request failed.";
      pushToast({
        kind: "error",
        title: err instanceof ApiError && err.status === 503 ? "LLM API Key Required" : "Chat Error",
        message: detail,
      });
    } finally {
      setSending(false);
    }
  };

  const handleClearHistory = async () => {
    setClearing(true);
    try {
      await api.clearGenAiHistory();
      setHistory([]);
      pushToast({ kind: "success", title: "Conversation cleared" });
    } catch {
      pushToast({ kind: "error", title: "Could not clear history" });
    } finally {
      setClearing(false);
      setConfirmClearOpen(false);
    }
  };

  const handleDraftSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (rawNote.trim().length < 5) return;
    setDrafting(true);
    setDraftError(null);
    try {
      const res = await api.genaiDraftComplaint({
        raw_description: rawNote.trim(),
        language,
        location_hint: locationHint.trim() || undefined,
        category_hint: categoryHint || undefined,
      });
      setDraftResult(res);
      pushToast({ kind: "success", title: "Structured complaint drafted" });
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Could not generate draft.";
      setDraftError(msg);
    } finally {
      setDrafting(false);
    }
  };

  const useDraftInReport = () => {
    if (!draftResult) return;
    navigate("/report", {
      state: {
        draft: {
          title: draftResult.title,
          description: draftResult.description,
          category: draftResult.category,
          address: draftResult.location_hint || "",
        },
      },
    });
  };

  return (
    <AppShell
      title="Civic AI Assistant"
      subtitle="Multilingual guidance, verified RAG policy answers, complaint drafting, and privacy-scoped tracking."
      actions={
        <div className="inline-flex rounded-md border border-[#E5E5DF] bg-[#FFFFFF] p-0.5">
          {LANGUAGE_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              onClick={() => setLanguage(opt.code)}
              className={`px-3 py-1.5 text-xs font-medium rounded min-h-[36px] transition-colors ${
                language === opt.code
                  ? "bg-[#53665A] text-white"
                  : "text-[#727873] hover:text-[#202A27]"
              }`}
            >
              {opt.native}
            </button>
          ))}
        </div>
      }
    >
      {/* Mode Switcher */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-md border border-[#E5E5DF] bg-[#FFFFFF] p-0.5">
          <button
            type="button"
            onClick={() => setTab("chat")}
            className={`inline-flex items-center gap-2 px-4 py-2 text-xs font-medium rounded min-h-[40px] transition-colors ${
              tab === "chat"
                ? "bg-[#53665A] text-white"
                : "text-[#727873] hover:text-[#202A27]"
            }`}
          >
            <MessageSquare className="w-4 h-4" />
            Civic Chat & Tracking
          </button>
          <button
            type="button"
            onClick={() => setTab("writer")}
            className={`inline-flex items-center gap-2 px-4 py-2 text-xs font-medium rounded min-h-[40px] transition-colors ${
              tab === "writer"
                ? "bg-[#53665A] text-white"
                : "text-[#727873] hover:text-[#202A27]"
            }`}
          >
            <FileEdit className="w-4 h-4" />
            AI Complaint Writer
          </button>
        </div>

        {statusInfo && (
          <div className="flex flex-wrap items-center gap-3 text-xs text-[#727873]">
            <span className="inline-flex items-center gap-1.5">
              <BookOpen className="w-3.5 h-3.5 text-[#53665A]" />
              FAISS Index:{" "}
              <strong className="text-[#202A27] tabular-nums">
                {statusInfo.rag_ready ? `${statusInfo.chunk_count} chunks` : "Unavailable"}
              </strong>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-[#53665A]" />
              LLM:{" "}
              <strong className="text-[#202A27]">
                {statusInfo.llm_configured
                  ? `${statusInfo.llm_provider} · ${statusInfo.llm_model}`
                  : "Not configured"}
              </strong>
            </span>
          </div>
        )}
      </div>

      {statusInfo && !statusInfo.llm_configured && (
        <div
          role="alert"
          className="mb-5 bg-[#F8F3E6] border border-[#E7D8B1] text-[#6B4B16] rounded-md px-4 py-3 text-xs flex items-start gap-2.5"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-[#C28A32]" />
          <div>
            <p className="font-semibold text-[#202A27]">Live LLM API key not configured</p>
            <p className="mt-0.5 leading-relaxed">
              {statusInfo.status_message} CivicLens AI never fabricates hardcoded LLM responses. Add{" "}
              <code>GEMINI_API_KEY</code>, <code>OPENAI_API_KEY</code>, or <code>GROQ_API_KEY</code>{" "}
              in <code>.env</code> and restart the backend to enable live multilingual chat and complaint drafting.
            </p>
          </div>
        </div>
      )}

      {tab === "chat" ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Sidebar: Suggested Questions + Privacy Guarantee */}
          <div className="lg:col-span-4 space-y-4">
            <SurfaceCard className="p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-display font-semibold text-sm text-[#202A27] flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4 text-[#D9A441]" />
                  Suggested Prompts
                </h2>
                <Languages className="w-4 h-4 text-[#727873]" />
              </div>
              <div className="space-y-2">
                {SUGGESTED_QUESTIONS[language].map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => void sendMessage(q)}
                    className="w-full text-left text-xs px-3 py-2.5 min-h-[44px] rounded-md bg-[#F6F5F0] hover:bg-[#EFECE4] border border-[#E5E5DF] text-[#202A27] transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </SurfaceCard>

            <SurfaceCard className="p-4 space-y-2 text-xs text-[#727873]">
              <p className="font-semibold text-[#202A27] flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-[#53665A]" />
                Verified Safety & Privacy
              </p>
              <p className="leading-relaxed">
                Responses are grounded strictly in CivicLens RAG documentation and your own authenticated MongoDB complaints. Private records of other residents cannot be accessed.
              </p>
              {history.length > 0 && (
                <div className="pt-2 border-t border-[#E5E5DF]">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => setConfirmClearOpen(true)}
                    className="w-full"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    Clear Chat History
                  </Button>
                </div>
              )}
            </SurfaceCard>
          </div>

          {/* Conversation Thread */}
          <SurfaceCard className="lg:col-span-8 flex flex-col h-[540px] sm:h-[600px] overflow-hidden">
            <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
              {loadingInit ? (
                <div className="space-y-3">
                  <Skeleton className="h-16 w-3/4" />
                  <Skeleton className="h-24 w-4/5 ml-auto" />
                </div>
              ) : history.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center px-4">
                  <div className="w-10 h-10 rounded-md bg-[#F6F5F0] border border-[#E5E5DF] flex items-center justify-center mb-3">
                    <MessageSquare className="w-5 h-5 text-[#53665A]" />
                  </div>
                  <h3 className="font-display font-semibold text-base text-[#202A27]">
                    Ask about reporting or check complaint status
                  </h3>
                  <p className="text-xs text-[#727873] max-w-md mt-1">
                    Select English, Gujarati, or Hindi above, or pick a suggested question to query verified municipal guidelines and your MongoDB submissions.
                  </p>
                </div>
              ) : (
                history.map((msg) => (
                  <div
                    key={msg.id}
                    className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
                  >
                    <div
                      className={`max-w-[92%] sm:max-w-[82%] rounded-lg px-4 py-3 text-sm leading-relaxed ${
                        msg.role === "user"
                          ? "bg-[#53665A] text-white"
                          : "bg-[#F6F5F0] border border-[#E5E5DF] text-[#202A27]"
                      }`}
                    >
                      <p className="whitespace-pre-line">{msg.content}</p>

                      {msg.tracked_complaints && msg.tracked_complaints.length > 0 && (
                        <div className="mt-3 pt-3 border-t border-[#E5E5DF] space-y-2">
                          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#727873] block">
                            Verified MongoDB Records
                          </span>
                          {msg.tracked_complaints.map((c) => (
                            <Link
                              key={c.id}
                              to={`/complaints/${c.id}`}
                              className="block bg-[#FFFFFF] border border-[#E5E5DF] rounded p-2.5 hover:border-[#53665A] transition-colors"
                            >
                              <div className="flex flex-wrap items-center gap-1.5 mb-1">
                                <StatusBadge status={c.status} />
                                <PriorityBadge priority={c.priority} />
                              </div>
                              <p className="text-xs font-semibold text-[#202A27]">{c.title}</p>
                              <p className="text-[11px] text-[#727873] mt-0.5 tabular-nums">
                                {c.ward || c.city} · ID: {c.id}
                              </p>
                            </Link>
                          ))}
                        </div>
                      )}

                      {msg.sources && msg.sources.length > 0 && (
                        <div className="mt-3 pt-2.5 border-t border-[#E5E5DF] flex flex-wrap gap-1.5">
                          {msg.sources.map((s, idx) => (
                            <span
                              key={`${s.source_file}-${idx}`}
                              className="inline-flex items-center px-2 py-0.5 rounded bg-[#FFFFFF] border border-[#E5E5DF] text-[11px] text-[#53665A] font-medium"
                              title={s.excerpt}
                            >
                              {s.source_file} ({Math.round(s.score * 100)}%)
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                    <span className="text-[10px] text-[#727873] mt-1 tabular-nums px-1">
                      {formatDateTime(msg.created_at)}
                    </span>
                  </div>
                ))
              )}

              {sending && (
                <div className="flex items-start" aria-live="polite">
                  <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-lg px-4 py-3 text-xs text-[#727873] inline-flex items-center gap-2">
                    <span className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-[#53665A] animate-bounce" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#53665A] animate-bounce [animation-delay:150ms]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#53665A] animate-bounce [animation-delay:300ms]" />
                    </span>
                    <span>Assistant is retrieving sources and drafting response...</span>
                  </div>
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                void sendMessage();
              }}
              className="p-3 sm:p-4 border-t border-[#E5E5DF] bg-[#FFFFFF] flex items-center gap-2"
            >
              <input
                type="text"
                value={inputMsg}
                onChange={(e) => setInputMsg(e.target.value)}
                placeholder={
                  language === "gu"
                    ? "તમારો પ્રશ્ન લખો અથવા ફરિયાદની સ્થિતિ પૂછો..."
                    : language === "hi"
                    ? "अपना सवाल लिखें या शिकायत की स्थिति पूछें..."
                    : "Ask a reporting question or track your complaint..."
                }
                aria-label="Chat message"
                className="flex-1 min-w-0 min-h-[44px] px-3.5 text-sm bg-[#F6F5F0] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
              />
              <Button type="submit" loading={sending} disabled={!inputMsg.trim()} className="shrink-0">
                <Send className="w-4 h-4" />
                <span className="hidden sm:inline">Send</span>
              </Button>
            </form>
          </SurfaceCard>
        </div>
      ) : (
        /* AI Complaint Writer Mode */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <SurfaceCard className="lg:col-span-6 p-5 sm:p-6">
            <h2 className="font-display font-semibold text-base text-[#202A27]">
              AI Complaint Writer
            </h2>
            <p className="text-xs text-[#727873] mt-1">
              Describe the street issue naturally in Gujarati, Hindi, or English. The assistant structures it into a municipal complaint ready for your review.
            </p>

            {draftError && (
              <div className="mt-4 bg-[#F7ECEB] border border-[#E4BEBB] text-[#953B34] rounded-md px-3.5 py-2.5 text-xs">
                {draftError}
              </div>
            )}

            <form onSubmit={handleDraftSubmit} className="mt-4 space-y-4">
              <div>
                <label htmlFor="rawNote" className="block text-xs font-medium text-[#202A27] mb-1.5">
                  Informal Problem Description
                </label>
                <textarea
                  id="rawNote"
                  required
                  minLength={5}
                  rows={4}
                  value={rawNote}
                  onChange={(e) => setRawNote(e.target.value)}
                  placeholder="e.g. કothrud paud road par mota khada chhe ane pani bharai gayu chhe / Large garbage pile outside school..."
                  className="w-full px-3 py-2.5 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md focus:outline-none focus:border-[#53665A]"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label htmlFor="locHint" className="block text-xs font-medium text-[#202A27] mb-1">
                    Location / Landmark (Optional)
                  </label>
                  <input
                    id="locHint"
                    type="text"
                    value={locationHint}
                    onChange={(e) => setLocationHint(e.target.value)}
                    placeholder="e.g. FC Road, Shivajinagar"
                    className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md"
                  />
                </div>
                <div>
                  <label htmlFor="catHint" className="block text-xs font-medium text-[#202A27] mb-1">
                    Category Hint (Optional)
                  </label>
                  <select
                    id="catHint"
                    value={categoryHint}
                    onChange={(e) => setCategoryHint(e.target.value as ComplaintCategory | "")}
                    className="w-full min-h-[44px] px-3 text-sm bg-[#FFFFFF] border border-[#E5E5DF] rounded-md"
                  >
                    <option value="">Auto-detect from note</option>
                    {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <Button type="submit" loading={drafting} className="w-full">
                <Sparkles className="w-4 h-4" />
                Generate Structured Complaint
              </Button>
            </form>
          </SurfaceCard>

          <SurfaceCard className="lg:col-span-6 p-5 sm:p-6">
            <h2 className="font-display font-semibold text-base text-[#202A27] mb-3">
              Structured Draft Preview
            </h2>
            {draftResult ? (
              <div className="space-y-4">
                <div className="bg-[#F6F5F0] border border-[#E5E5DF] rounded-md p-4 space-y-2.5 text-sm">
                  <div>
                    <span className="text-[11px] uppercase tracking-wider text-[#727873] font-semibold block">
                      Recommended Title
                    </span>
                    <p className="font-semibold text-[#202A27] mt-0.5">{draftResult.title}</p>
                  </div>
                  <div>
                    <span className="text-[11px] uppercase tracking-wider text-[#727873] font-semibold block">
                      Category
                    </span>
                    <p className="font-medium text-[#53665A] mt-0.5">
                      {CATEGORY_LABELS[draftResult.category]}
                    </p>
                  </div>
                  <div>
                    <span className="text-[11px] uppercase tracking-wider text-[#727873] font-semibold block">
                      Formal Description
                    </span>
                    <p className="text-[#202A27] mt-0.5 leading-relaxed">
                      {draftResult.description}
                    </p>
                  </div>
                </div>

                {draftResult.evidence_tips.length > 0 && (
                  <div className="space-y-1.5 text-xs text-[#727873]">
                    <p className="font-semibold text-[#202A27]">Evidence Checklist</p>
                    <ul className="list-disc pl-4 space-y-1">
                      {draftResult.evidence_tips.map((tip, i) => (
                        <li key={i}>{tip}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <Button onClick={useDraftInReport} className="w-full">
                  Use Draft in Report Complaint Form →
                </Button>
              </div>
            ) : (
              <p className="text-xs text-[#727873] leading-relaxed">
                Enter your rough description on the left to generate a clean complaint title, formal municipal description, and photo evidence checklist. You will review and confirm the draft before filing.
              </p>
            )}
          </SurfaceCard>
        </div>
      )}

      <ConfirmDialog
        open={confirmClearOpen}
        title="Clear GenAI conversation history?"
        description="This removes your stored chat messages from MongoDB. Submitted complaints remain untouched."
        confirmLabel="Clear History"
        danger
        loading={clearing}
        onConfirm={() => void handleClearHistory()}
        onCancel={() => setConfirmClearOpen(false)}
      />
    </AppShell>
  );
}
