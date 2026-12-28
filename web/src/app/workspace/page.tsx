"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, FileText, Send, ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { AskResponse, DocumentSummary, QueryHistoryItem } from "@/lib/types";

const EXAMPLE_QUESTIONS = [
  "What is the minimum CGPA and annual income limit for the Merit Scholarship?",
  "What tuition waiver and annual book stipend apply to a 9.2 CGPA?",
  "What is the hostel curfew time on weekdays and weekends?",
  "What is the campus electric scooter parking fee?",
];

export default function WorkspacePage() {
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [collection, setCollection] = useState<string>("all");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [history, setHistory] = useState<QueryHistoryItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.listDocuments(), api.askHistory(12)])
      .then(([d, h]) => {
        setDocs(d);
        setHistory(h);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load workspace."));
  }, []);

  const collections = ["all", ...Array.from(new Set(docs.map((d) => d.collection)))];

  const submitQuestion = async (qText?: string) => {
    const q = (qText ?? question).trim();
    if (!q) return;
    setQuestion(q);
    setLoading(true);
    setError(null);
    try {
      const res = await api.ask({
        question: q,
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
        collection: collection === "all" ? null : collection,
        top_k: 5,
      });
      setResponse(res);
      const updatedHistory = await api.askHistory(12);
      setHistory(updatedHistory);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="mb-5">
        <h1 className="text-2xl font-bold tracking-tight">AI Research Workspace</h1>
        <p className="text-sm text-[#94A3B8] mt-1">
          Evidence-grounded Q&A with page-level citations, conflict detection, and explicit abstention.
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-5">
        {/* Left: Filters & History */}
        <div className="lg:col-span-3 space-y-4">
          <div className="glass-surface rounded-2xl p-4 space-y-3">
            <div className="text-xs font-semibold uppercase text-[#94A3B8]">Source Filters</div>
            <select
              value={collection}
              onChange={(e) => setCollection(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-[#111827] border border-[#263449] text-xs"
            >
              {collections.map((c) => (
                <option key={c} value={c}>
                  Collection: {c}
                </option>
              ))}
            </select>

            <div className="text-xs text-[#94A3B8] pt-1">Restrict to documents (optional):</div>
            <div className="space-y-1.5 max-h-40 overflow-y-auto">
              {docs.map((d) => (
                <label key={d.id} className="flex items-center gap-2 text-xs cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedDocIds.includes(d.id)}
                    onChange={(e) =>
                      setSelectedDocIds((prev) =>
                        e.target.checked ? [...prev, d.id] : prev.filter((id) => id !== d.id)
                      )
                    }
                  />
                  <span className="truncate">{d.original_filename}</span>
                </label>
              ))}
            </div>
          </div>

          <div className="glass-surface rounded-2xl p-4">
            <div className="text-xs font-semibold uppercase text-[#94A3B8] mb-2.5">
              Recent Queries
            </div>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {history.length === 0 ? (
                <div className="text-xs text-[#94A3B8]">No queries yet.</div>
              ) : (
                history.map((h) => (
                  <button
                    key={h.id}
                    onClick={() => submitQuestion(h.question)}
                    className="w-full text-left p-2.5 rounded-xl border border-[#263449] bg-[#111827]/70 hover:border-[#5B8CFF]/50 text-xs transition"
                  >
                    <div className="line-clamp-2 font-medium">{h.question}</div>
                    <div className="text-[11px] text-[#94A3B8] mt-1">
                      {h.abstained ? "Abstained" : `Conf ${(h.confidence * 100).toFixed(0)}%`}
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Center: Conversation */}
        <div className="lg:col-span-5 space-y-4">
          <div className="glass-surface rounded-2xl p-4 space-y-3">
            <div className="flex gap-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") submitQuestion();
                }}
                placeholder="Ask a question across your documents..."
                className="flex-1 px-3.5 py-2.5 rounded-xl bg-[#111827] border border-[#263449] text-sm focus:outline-none focus:border-[#5B8CFF]"
              />
              <button
                onClick={() => submitQuestion()}
                disabled={loading || !question.trim()}
                className="px-4 py-2.5 rounded-xl bg-[#5B8CFF] hover:bg-[#4A7BF0] disabled:opacity-50 text-white text-sm font-semibold inline-flex items-center gap-1.5"
              >
                <Send className="h-4 w-4" />
                {loading ? "Thinking..." : "Ask"}
              </button>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {EXAMPLE_QUESTIONS.map((eq) => (
                <button
                  key={eq}
                  onClick={() => submitQuestion(eq)}
                  className="text-[11px] px-2.5 py-1 rounded-full border border-[#263449] bg-[#111827] hover:border-[#5B8CFF]/60 text-[#94A3B8] hover:text-white transition"
                >
                  {eq}
                </button>
              ))}
            </div>
          </div>

          {error && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
              {error}
            </div>
          )}

          {response && (
            <div className="glass-surface rounded-2xl p-5 space-y-4">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                {response.abstained ? (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30 font-semibold">
                    <ShieldAlert className="h-3.5 w-3.5" /> Insufficient Evidence (Abstained)
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-semibold">
                    <CheckCircle2 className="h-3.5 w-3.5" /> {response.evidence_sufficiency.toUpperCase()}
                  </span>
                )}
                {response.has_conflicts && (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-rose-500/15 text-rose-300 border border-rose-500/30 font-semibold">
                    <AlertTriangle className="h-3.5 w-3.5" /> Conflicting Sources
                  </span>
                )}
                <span className="px-2.5 py-1 rounded-full border border-[#263449] bg-[#111827] text-[#94A3B8]">
                  Score: {response.confidence.toFixed(3)} · {response.total_latency_ms.toFixed(1)} ms
                </span>
              </div>

              <div className="text-sm leading-relaxed whitespace-pre-line text-[#F8FAFC]">
                {response.answer}
              </div>

              {response.abstention_reason && (
                <div className="text-xs text-amber-200/80 border-t border-[#263449] pt-3">
                  {response.abstention_reason}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right: Evidence Panel */}
        <div className="lg:col-span-4 glass-surface rounded-2xl p-4 space-y-3">
          <div className="text-xs font-semibold uppercase text-[#94A3B8]">
            Retrieved Evidence & Citations
          </div>
          {!response && (
            <div className="text-xs text-[#94A3B8]">
              Ask a question to inspect retrieved chunks, scores, and page links.
            </div>
          )}
          {response && response.citations.length === 0 && (
            <div className="text-xs text-[#94A3B8]">
              No supporting evidence exceeded the abstention threshold.
            </div>
          )}
          {response &&
            response.citations.map((cit) => (
              <div
                key={cit.chunk_id}
                className="p-3.5 rounded-xl border border-[#263449] bg-[#111827]/80 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <Link
                    href={`/documents/${cit.document_id}`}
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#5B8CFF] hover:underline"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    {cit.document_name} · p.{cit.page_number}
                  </Link>
                  <span className="text-[11px] text-[#5CE1D4]">
                    {cit.hybrid_score.toFixed(3)}
                  </span>
                </div>
                {cit.section_heading && (
                  <div className="text-[11px] font-medium text-[#94A3B8]">
                    {cit.section_heading}
                  </div>
                )}
                <p className="text-xs text-[#CBD5E1] leading-relaxed">{cit.excerpt}</p>
              </div>
            ))}
        </div>
      </div>
    </AppShell>
  );
}
