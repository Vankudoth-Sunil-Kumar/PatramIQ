"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Eye, RefreshCw, Search, Trash2, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { DocumentSummary } from "@/lib/types";

export default function DocumentsPage() {
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [search, setSearch] = useState("");
  const [collectionFilter, setCollectionFilter] = useState("all");
  const [uploadCollection, setUploadCollection] = useState("default");
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const loadDocs = useCallback(async () => {
    try {
      const list = await api.listDocuments();
      setDocs(list);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents.");
    }
  }, []);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setUploadMsg(null);
    setError(null);
    const messages: string[] = [];
    for (const file of Array.from(files)) {
      try {
        const res = await api.uploadDocument(file, uploadCollection || "default");
        messages.push(
          res.is_duplicate
            ? `${file.name}: duplicate detected (kept existing)`
            : `${file.name}: ${res.document.status} (${res.document.page_count} pages)`
        );
      } catch (err) {
        messages.push(
          `${file.name}: failed (${err instanceof Error ? err.message : "error"})`
        );
      }
    }
    setUploadMsg(messages.join(" · "));
    setUploading(false);
    await loadDocs();
  };

  const collections = ["all", ...Array.from(new Set(docs.map((d) => d.collection)))];
  const filtered = docs.filter((d) => {
    const matchesCol = collectionFilter === "all" || d.collection === collectionFilter;
    const matchesQ =
      !search.trim() ||
      d.original_filename.toLowerCase().includes(search.toLowerCase()) ||
      d.collection.toLowerCase().includes(search.toLowerCase());
    return matchesCol && matchesQ;
  });

  return (
    <AppShell>
      <div className="mb-6">
        <h1 className="text-2xl font-bold tracking-tight">Document Management</h1>
        <p className="text-sm text-[#94A3B8] mt-1">
          Upload PDFs, inspect processing status, detect duplicates, reprocess, or open the page viewer.
        </p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`glass-surface rounded-2xl p-6 mb-6 border-2 border-dashed transition ${
          dragOver ? "border-[#5B8CFF] bg-[#5B8CFF]/10" : "border-[#263449]"
        }`}
      >
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="h-12 w-12 rounded-xl bg-[#5B8CFF]/15 border border-[#5B8CFF]/30 flex items-center justify-center">
              <UploadCloud className="h-6 w-6 text-[#5B8CFF]" />
            </div>
            <div>
              <div className="font-semibold text-sm">Drag & drop PDF documents here</div>
              <div className="text-xs text-[#94A3B8] mt-0.5">
                Validates %PDF- header, SHA-256 deduplicates, renders 150 DPI PNGs, and runs Patram extraction.
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <input
              type="text"
              value={uploadCollection}
              onChange={(e) => setUploadCollection(e.target.value)}
              placeholder="Collection tag"
              className="px-3 py-2 rounded-xl bg-[#111827] border border-[#263449] text-sm w-36 focus:outline-none focus:border-[#5B8CFF]"
            />
            <label className="cursor-pointer px-4 py-2 rounded-xl bg-[#5B8CFF] hover:bg-[#4A7BF0] text-white text-sm font-semibold">
              {uploading ? "Processing..." : "Select PDFs"}
              <input
                type="file"
                accept=".pdf,application/pdf"
                multiple
                disabled={uploading}
                onChange={(e) => handleFiles(e.target.files)}
                className="hidden"
              />
            </label>
          </div>
        </div>
        {uploadMsg && <div className="mt-4 text-xs text-[#5CE1D4]">{uploadMsg}</div>}
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3 mb-4">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-[#94A3B8] absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-[#111827] border border-[#263449] text-sm focus:outline-none focus:border-[#5B8CFF]"
          />
        </div>
        <select
          value={collectionFilter}
          onChange={(e) => setCollectionFilter(e.target.value)}
          className="px-3 py-2 rounded-xl bg-[#111827] border border-[#263449] text-sm"
        >
          {collections.map((c) => (
            <option key={c} value={c}>
              Collection: {c}
            </option>
          ))}
        </select>
      </div>

      <div className="glass-surface rounded-2xl overflow-hidden">
        {filtered.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#94A3B8]">
            No documents found. Upload a PDF above to get started.
          </div>
        ) : (
          <div className="divide-y divide-[#263449]">
            {filtered.map((doc) => (
              <div
                key={doc.id}
                className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-[#172235]/50 transition"
              >
                <div>
                  <Link
                    href={`/documents/${doc.id}`}
                    className="font-semibold text-sm hover:text-[#5B8CFF] transition"
                  >
                    {doc.original_filename}
                  </Link>
                  <div className="text-xs text-[#94A3B8] mt-1">
                    Collection: <span className="text-[#F8FAFC]">{doc.collection}</span> ·{" "}
                    {doc.page_count} page(s) · {(doc.file_size_bytes / 1024).toFixed(1)} KB · Status:{" "}
                    <span
                      className={
                        doc.status === "indexed"
                          ? "text-emerald-300"
                          : doc.status === "failed"
                            ? "text-rose-300"
                            : "text-amber-300"
                      }
                    >
                      {doc.status}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <Link
                    href={`/documents/${doc.id}`}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#263449] bg-[#111827] hover:border-[#5B8CFF]/60 text-xs font-medium"
                  >
                    <Eye className="h-3.5 w-3.5" /> Inspect
                  </Link>
                  <button
                    onClick={async () => {
                      await api.reprocessDocument(doc.id);
                      await loadDocs();
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#263449] bg-[#111827] hover:border-[#22C7B8]/60 text-xs font-medium"
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Reprocess
                  </button>
                  <button
                    onClick={async () => {
                      await api.deleteDocument(doc.id);
                      await loadDocs();
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 hover:bg-rose-500/20 text-rose-200 text-xs font-medium"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
