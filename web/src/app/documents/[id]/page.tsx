"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ZoomIn, ZoomOut } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { DocumentDetail } from "@/lib/types";

export default function DocumentViewerPage() {
  const params = useParams<{ id: string }>();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [pageIndex, setPageIndex] = useState(0);
  const [zoom, setZoom] = useState(100);
  const [tab, setTab] = useState<"text" | "tables" | "raw" | "logs">("text");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!params?.id) return;
    api
      .getDocument(params.id)
      .then(setDoc)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load document."));
  }, [params?.id]);

  const currentPage = doc?.pages[pageIndex];

  return (
    <AppShell>
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200 mb-4">
          {error}
        </div>
      )}

      {!doc && !error && <div className="text-sm text-[#94A3B8]">Loading document...</div>}

      {doc && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div>
              <h1 className="text-xl font-bold">{doc.original_filename}</h1>
              <div className="text-xs text-[#94A3B8] mt-1">
                Collection: {doc.collection} · {doc.page_count} page(s) · Status: {doc.status}
              </div>
            </div>
            {currentPage && (
              <div className="flex items-center gap-2 text-xs">
                <span
                  className={`px-2.5 py-1 rounded-full font-semibold ${
                    currentPage.is_simulated
                      ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                      : "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                  }`}
                >
                  {currentPage.is_simulated
                    ? "OFFLINE FIXTURE (Simulated)"
                    : `LIVE PATRAM (${currentPage.provider_mode})`}
                </span>
                <span className="px-2.5 py-1 rounded-full border border-[#263449] bg-[#172235]">
                  {currentPage.latency_ms.toFixed(1)} ms
                </span>
              </div>
            )}
          </div>

          <div className="grid lg:grid-cols-12 gap-5">
            {/* Left: Page Thumbnails */}
            <div className="lg:col-span-2 glass-surface rounded-2xl p-3 space-y-2 max-h-[75vh] overflow-y-auto">
              <div className="text-xs font-semibold text-[#94A3B8] uppercase px-1">Pages</div>
              {doc.pages.map((p, idx) => (
                <button
                  key={p.id}
                  onClick={() => setPageIndex(idx)}
                  className={`w-full text-left p-2 rounded-xl border text-xs transition ${
                    idx === pageIndex
                      ? "border-[#5B8CFF] bg-[#5B8CFF]/15 text-white"
                      : "border-[#263449] bg-[#111827]/70 text-[#94A3B8] hover:text-white"
                  }`}
                >
                  Page {p.page_number}
                </button>
              ))}
            </div>

            {/* Center: Rendered Page Image */}
            <div className="lg:col-span-5 glass-surface rounded-2xl p-4 flex flex-col">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-semibold text-[#94A3B8]">
                  Rendered Page {currentPage?.page_number ?? "-"}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setZoom((z) => Math.max(60, z - 15))}
                    className="p-1.5 rounded-lg border border-[#263449] bg-[#111827]"
                  >
                    <ZoomOut className="h-3.5 w-3.5" />
                  </button>
                  <span className="text-xs text-[#94A3B8]">{zoom}%</span>
                  <button
                    onClick={() => setZoom((z) => Math.min(180, z + 15))}
                    className="p-1.5 rounded-lg border border-[#263449] bg-[#111827]"
                  >
                    <ZoomIn className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              <div className="flex-1 overflow-auto rounded-xl bg-[#070B14] border border-[#263449] p-3 flex justify-center">
                {currentPage ? (
                  <img
                    src={api.pageImageUrl(doc.id, currentPage.page_number)}
                    alt={`Page ${currentPage.page_number}`}
                    style={{ width: `${zoom}%` }}
                    className="h-auto rounded shadow-lg object-contain"
                  />
                ) : (
                  <div className="text-xs text-[#94A3B8] py-12">No rendered page available.</div>
                )}
              </div>
            </div>

            {/* Right: Patram Extraction */}
            <div className="lg:col-span-5 glass-surface rounded-2xl p-4 flex flex-col">
              <div className="flex gap-2 border-b border-[#263449] pb-3 mb-3">
                {(["text", "tables", "raw", "logs"] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => setTab(t)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize ${
                      tab === t
                        ? "bg-[#5B8CFF] text-white"
                        : "bg-[#111827] text-[#94A3B8] hover:text-white"
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>

              {currentPage && tab === "text" && (
                <div className="space-y-3 text-sm overflow-y-auto max-h-[62vh]">
                  {currentPage.headings.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {currentPage.headings.map((h, i) => (
                        <span
                          key={i}
                          className="px-2.5 py-1 rounded-md bg-[#5B8CFF]/15 border border-[#5B8CFF]/30 text-xs text-[#93B4FF]"
                        >
                          {h}
                        </span>
                      ))}
                    </div>
                  )}
                  <pre className="whitespace-pre-wrap font-sans text-sm text-[#E2E8F0] leading-relaxed">
                    {currentPage.extracted_text || "No text extracted."}
                  </pre>
                </div>
              )}

              {currentPage && tab === "tables" && (
                <div className="space-y-4 overflow-y-auto max-h-[62vh]">
                  {currentPage.tables.length === 0 ? (
                    <div className="text-xs text-[#94A3B8]">No tables extracted on this page.</div>
                  ) : (
                    currentPage.tables.map((tbl, i) => (
                      <div key={i} className="rounded-xl border border-[#263449] overflow-x-auto">
                        {tbl.title && (
                          <div className="px-3 py-2 bg-[#111827] text-xs font-semibold border-b border-[#263449]">
                            {tbl.title}
                          </div>
                        )}
                        <table className="w-full text-xs text-left">
                          {tbl.headers?.length > 0 && (
                            <thead className="bg-[#111827]/80 text-[#94A3B8]">
                              <tr>
                                {tbl.headers.map((h, hi) => (
                                  <th key={hi} className="px-3 py-2 border-b border-[#263449]">
                                    {h}
                                  </th>
                                ))}
                              </tr>
                            </thead>
                          )}
                          <tbody>
                            {tbl.rows?.map((row, ri) => (
                              <tr key={ri} className="border-b border-[#263449]/60">
                                {row.map((cell, ci) => (
                                  <td key={ci} className="px-3 py-2">
                                    {cell}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ))
                  )}
                  {Object.keys(currentPage.structured_fields || {}).length > 0 && (
                    <div>
                      <div className="text-xs font-semibold text-[#94A3B8] mb-1.5">
                        Structured Fields
                      </div>
                      <pre className="p-3 rounded-xl bg-[#070B14] border border-[#263449] text-xs overflow-x-auto">
                        {JSON.stringify(currentPage.structured_fields, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              )}

              {currentPage && tab === "raw" && (
                <pre className="p-3 rounded-xl bg-[#070B14] border border-[#263449] text-xs overflow-auto max-h-[62vh]">
                  {currentPage.raw_output}
                </pre>
              )}

              {tab === "logs" && (
                <div className="space-y-2 overflow-y-auto max-h-[62vh]">
                  {doc.logs.map((l) => (
                    <div key={l.id} className="p-2.5 rounded-lg bg-[#111827] border border-[#263449] text-xs">
                      <span className="font-semibold text-[#5B8CFF]">[{l.level}]</span>{" "}
                      {l.page_number ? `p.${l.page_number}: ` : ""}
                      {l.message}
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
