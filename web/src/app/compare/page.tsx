"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, GitCompare } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { CompareResponse, DocumentSummary } from "@/lib/types";

export default function ComparePage() {
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [topic, setTopic] = useState("scholarship income limit and application deadline");
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listDocuments()
      .then((list) => {
        setDocs(list);
        if (list.length >= 2) {
          setSelectedIds([list[0].id, list[1].id]);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load documents."));
  }, []);

  const runCompare = async () => {
    if (selectedIds.length < 2 || !topic.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.compare({ topic: topic.trim(), document_ids: selectedIds });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="mb-6">
        <h1 className="text-2xl font-bold tracking-tight">Cross-Document Comparison</h1>
        <p className="text-sm text-[#94A3B8] mt-1">
          Compare rules, amounts, and deadlines across documents with page-level conflict detection.
        </p>
      </div>

      <div className="glass-surface rounded-2xl p-5 mb-6 space-y-4">
        <div>
          <div className="text-xs font-semibold uppercase text-[#94A3B8] mb-2">
            Select 2 or More Documents
          </div>
          {docs.length < 2 ? (
            <div className="text-xs text-[#94A3B8]">
              Upload at least 2 documents in Document Management first.
            </div>
          ) : (
            <div className="flex flex-wrap gap-2">
              {docs.map((d) => {
                const active = selectedIds.includes(d.id);
                return (
                  <button
                    key={d.id}
                    onClick={() =>
                      setSelectedIds((prev) =>
                        active ? prev.filter((id) => id !== d.id) : [...prev, d.id]
                      )
                    }
                    className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                      active
                        ? "border-[#5B8CFF] bg-[#5B8CFF]/15 text-white"
                        : "border-[#263449] bg-[#111827] text-[#94A3B8]"
                    }`}
                  >
                    {d.original_filename}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Comparison topic..."
            className="flex-1 min-w-[240px] px-3.5 py-2.5 rounded-xl bg-[#111827] border border-[#263449] text-sm"
          />
          <button
            onClick={runCompare}
            disabled={loading || selectedIds.length < 2}
            className="px-5 py-2.5 rounded-xl bg-[#5B8CFF] hover:bg-[#4A7BF0] disabled:opacity-50 text-white text-sm font-semibold inline-flex items-center gap-2"
          >
            <GitCompare className="h-4 w-4" />
            {loading ? "Comparing..." : "Compare Documents"}
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {result && (
        <div className="space-y-4">
          <div
            className={`rounded-2xl p-4 border flex items-center gap-2.5 text-sm ${
              result.conflict_detected
                ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
                : "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
            }`}
          >
            {result.conflict_detected ? (
              <AlertTriangle className="h-4 w-4 shrink-0" />
            ) : (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            )}
            <span>{result.conflict_summary}</span>
          </div>

          {result.repeated_terms.length > 0 && (
            <div className="text-xs text-[#94A3B8]">
              Shared key terms: {result.repeated_terms.join(", ")}
            </div>
          )}

          <div className="grid md:grid-cols-2 gap-4">
            {result.rows.map((row) => (
              <div key={row.document_id} className="glass-surface rounded-2xl p-5 space-y-2.5">
                <div className="flex items-center justify-between">
                  <Link
                    href={`/documents/${row.document_id}`}
                    className="font-semibold text-sm text-[#5B8CFF] hover:underline"
                  >
                    {row.document_name} · p.{row.page_number}
                  </Link>
                  <span className="text-xs text-[#5CE1D4]">
                    Score {row.relevance_score.toFixed(3)}
                  </span>
                </div>
                {row.key_numbers.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {row.key_numbers.map((n, i) => (
                      <span
                        key={i}
                        className="px-2 py-0.5 rounded bg-[#111827] border border-[#263449] text-[11px]"
                      >
                        {n}
                      </span>
                    ))}
                  </div>
                )}
                <p className="text-xs text-[#CBD5E1] leading-relaxed">{row.extracted_evidence}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </AppShell>
  );
}
