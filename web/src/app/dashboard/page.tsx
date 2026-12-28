"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertCircle, ArrowUpRight, CheckCircle2, FileText, Layers, MessageSquare } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { DashboardStats, HealthResponse } from "@/lib/types";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.dashboardStats(), api.health()])
      .then(([s, h]) => {
        setStats(s);
        setHealth(h);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard."));
  }, []);

  const kpis = stats
    ? [
        { label: "Total Documents", value: stats.total_documents, icon: FileText },
        { label: "Indexed Documents", value: stats.indexed_documents, icon: CheckCircle2 },
        { label: "Processed Pages", value: stats.total_pages, icon: Layers },
        { label: "Indexed Chunks", value: stats.total_chunks, icon: Layers },
        { label: "Total Queries", value: stats.total_queries, icon: MessageSquare },
      ]
    : [];

  return (
    <AppShell>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Overview Dashboard</h1>
          <p className="text-sm text-[#94A3B8] mt-1">
            Live database metrics, document queue, and recent retrieval activity.
          </p>
        </div>
        <div className="flex gap-2.5">
          <Link
            href="/documents"
            className="px-4 py-2 rounded-xl border border-[#263449] bg-[#172235] hover:border-[#5B8CFF]/60 text-sm font-medium"
          >
            Upload PDF
          </Link>
          <Link
            href="/workspace"
            className="px-4 py-2 rounded-xl bg-[#5B8CFF] hover:bg-[#4A7BF0] text-white text-sm font-semibold"
          >
            Ask PatramIQ
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200 flex items-center gap-2 mb-6">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>Backend unreachable: {error}</span>
        </div>
      )}

      {!stats && !error && (
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
          {[1, 2, 3, 4, 5].map((n) => (
            <div key={n} className="glass-surface rounded-2xl p-5 h-24 animate-pulse" />
          ))}
        </div>
      )}

      {stats && (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
            {kpis.map((k) => {
              const Icon = k.icon;
              return (
                <div key={k.label} className="glass-surface card-hover rounded-2xl p-5">
                  <div className="flex items-center justify-between text-xs uppercase tracking-wider text-[#94A3B8]">
                    <span>{k.label}</span>
                    <Icon className="h-4 w-4 text-[#5B8CFF]" />
                  </div>
                  <div className="text-3xl font-extrabold mt-2">{k.value}</div>
                </div>
              );
            })}
          </div>

          {health && (
            <div className="glass-surface rounded-2xl p-4 mb-6 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="flex items-center gap-2">
                <span
                  className={`px-2.5 py-1 rounded-full font-semibold ${
                    health.patram.is_live_patram
                      ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                      : "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                  }`}
                >
                  {health.patram.is_live_patram ? "LIVE PATRAM 1.5" : "FIXTURE / SIMULATED"}
                </span>
                <span className="text-[#94A3B8]">{health.patram.message}</span>
              </div>
              <Link href="/infrastructure" className="text-[#5B8CFF] hover:underline font-medium">
                System Health →
              </Link>
            </div>
          )}

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-surface rounded-2xl p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-semibold text-base">Recent Documents</h2>
                <Link href="/documents" className="text-xs text-[#5B8CFF] hover:underline">
                  View all
                </Link>
              </div>
              {stats.recent_documents.length === 0 ? (
                <p className="text-sm text-[#94A3B8]">No documents uploaded yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {stats.recent_documents.map((doc) => (
                    <Link
                      key={doc.id}
                      href={`/documents/${doc.id}`}
                      className="flex items-center justify-between p-3 rounded-xl border border-[#263449] bg-[#111827]/70 hover:border-[#5B8CFF]/50 transition"
                    >
                      <div>
                        <div className="text-sm font-medium">{doc.name}</div>
                        <div className="text-xs text-[#94A3B8]">
                          {doc.page_count} page(s) · Status: {doc.status}
                        </div>
                      </div>
                      <ArrowUpRight className="h-4 w-4 text-[#94A3B8]" />
                    </Link>
                  ))}
                </div>
              )}
            </div>

            <div className="glass-surface rounded-2xl p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-semibold text-base">Recent Questions</h2>
                <Link href="/workspace" className="text-xs text-[#5B8CFF] hover:underline">
                  Open Ask
                </Link>
              </div>
              {stats.recent_queries.length === 0 ? (
                <p className="text-sm text-[#94A3B8]">No questions asked yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {stats.recent_queries.map((q) => (
                    <div
                      key={q.id}
                      className="p-3 rounded-xl border border-[#263449] bg-[#111827]/70"
                    >
                      <div className="text-sm font-medium line-clamp-1">{q.question}</div>
                      <div className="text-xs text-[#94A3B8] mt-1">
                        {q.abstained ? "Abstained (insufficient evidence)" : `Confidence ${(q.confidence * 100).toFixed(0)}%`}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </AppShell>
  );
}
