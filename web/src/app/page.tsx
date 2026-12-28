"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  FileSearch,
  GitCompare,
  Layers,
  ShieldCheck,
  Sparkles,
  UploadCloud,
} from "lucide-react";

const HeroScene3D = dynamic(
  () => import("@/components/HeroScene3D").then((m) => m.HeroScene3D),
  {
    ssr: false,
    loading: () => (
      <div className="h-full w-full rounded-2xl glass-surface flex items-center justify-center text-sm text-[#94A3B8]">
        Initializing 3D Document Engine...
      </div>
    ),
  }
);

const WORKFLOW_STEPS = [
  { step: "01", title: "PDF Upload & Dedup", desc: "Magic-byte validation & SHA-256 deduplication." },
  { step: "02", title: "150 DPI Page Render", desc: "Every page rendered cleanly as an image via PyMuPDF." },
  { step: "03", title: "Patram 1.5 Reading", desc: "Direct VLM extraction of text, headings, and tables." },
  { step: "04", title: "Hybrid Indexing", desc: "Atomic table chunks indexed with Dense + BM25 + RRF." },
  { step: "05", title: "Grounded Citations", desc: "Page-level evidence, conflict alerts & abstention." },
];

const CAPABILITIES = [
  {
    icon: FileSearch,
    title: "Vision-First Document Reading",
    body: "Patram 1.5 reads rendered page images directly without legacy OCR text-shredding, preserving tables and key-value fields.",
  },
  {
    icon: ShieldCheck,
    title: "Zero-Hallucination Abstention",
    body: "Every answer is backed by exact document and page citations. Insufficient evidence triggers explicit abstention.",
  },
  {
    icon: GitCompare,
    title: "Cross-Document Conflict Detection",
    body: "Compare circulars against addenda to surface conflicting deadlines, income ceilings, and numeric changes.",
  },
  {
    icon: BarChart3,
    title: "Reproducible Evaluation Lab",
    body: "32-question benchmark comparing Plain-Text Baseline vs Patram 1.5 with strict fixture/live provenance separation.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#0B1120] text-[#F8FAFC]">
      <header className="sticky top-0 z-30 border-b border-[#263449]/80 bg-[#0B1120]/85 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-[#5B8CFF] to-[#22C7B8] flex items-center justify-center">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <span className="font-bold tracking-tight text-lg">
              Patram<span className="text-[#5B8CFF]">IQ</span>
            </span>
          </div>

          <nav className="hidden md:flex items-center gap-6 text-sm text-[#94A3B8]">
            <Link href="/dashboard" className="hover:text-white transition-colors">Dashboard</Link>
            <Link href="/documents" className="hover:text-white transition-colors">Documents</Link>
            <Link href="/workspace" className="hover:text-white transition-colors">AI Workspace</Link>
            <Link href="/evaluation" className="hover:text-white transition-colors">Evaluation Lab</Link>
            <Link href="/infrastructure" className="hover:text-white transition-colors">Model Health</Link>
          </nav>

          <Link
            href="/workspace"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#5B8CFF] hover:bg-[#4A7BF0] text-white text-sm font-semibold transition-colors"
          >
            Open Workspace <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <section className="max-w-7xl mx-auto px-6 pt-14 pb-16 grid lg:grid-cols-12 gap-10 items-center">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45 }}
          className="lg:col-span-6 space-y-6"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-[#5B8CFF]/40 bg-[#5B8CFF]/10 text-xs font-semibold text-[#93B4FF]">
            <span>BharatGen Patram Innovision · Track 2: Read, Then Retrieve</span>
          </div>

          <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.08]">
            Your Documents Have Answers.{" "}
            <span className="bg-gradient-to-r from-[#5B8CFF] to-[#22C7B8] bg-clip-text text-transparent">
              We Help You Find Them.
            </span>
          </h1>

          <p className="text-base text-[#94A3B8] leading-relaxed max-w-xl">
            <strong className="text-[#F8FAFC]">READ DEEPER. RETRIEVE SMARTER. TRUST THE EVIDENCE.</strong>{" "}
            An intelligent document understanding and multi-document retrieval platform powered by{" "}
            <code className="text-[#5CE1D4]">bharatgenai/Patram1.5-7B</code>.
          </p>

          <div className="flex flex-wrap gap-3 pt-1">
            <Link
              href="/documents"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-gradient-to-r from-[#3B6EF5] to-[#5B8CFF] text-white font-semibold text-sm shadow-lg shadow-[#5B8CFF]/25 hover:opacity-95 transition"
            >
              <UploadCloud className="h-4 w-4" /> Upload Documents
            </Link>
            <Link
              href="/evaluation"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl border border-[#263449] bg-[#172235]/80 hover:border-[#5B8CFF]/60 text-sm font-semibold transition"
            >
              <BarChart3 className="h-4 w-4 text-[#22C7B8]" /> View Evaluation Lab
            </Link>
          </div>
        </motion.div>

        <div className="lg:col-span-6 h-[360px] sm:h-[420px]">
          <HeroScene3D />
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-6 py-12">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#22C7B8] mb-3">
          <Layers className="h-4 w-4" /> How PatramIQ Works
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {WORKFLOW_STEPS.map((s) => (
            <div key={s.step} className="glass-surface card-hover rounded-2xl p-4">
              <div className="text-xs font-bold text-[#5B8CFF]">STEP {s.step}</div>
              <div className="font-semibold text-sm mt-1.5">{s.title}</div>
              <p className="text-xs text-[#94A3B8] mt-1.5 leading-relaxed">{s.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid md:grid-cols-2 gap-5">
          {CAPABILITIES.map((cap) => {
            const Icon = cap.icon;
            return (
              <div key={cap.title} className="glass-surface card-hover rounded-2xl p-6">
                <div className="h-10 w-10 rounded-xl bg-[#5B8CFF]/15 border border-[#5B8CFF]/30 flex items-center justify-center mb-4">
                  <Icon className="h-5 w-5 text-[#5B8CFF]" />
                </div>
                <h3 className="font-semibold text-lg">{cap.title}</h3>
                <p className="text-sm text-[#94A3B8] mt-2 leading-relaxed">{cap.body}</p>
              </div>
            );
          })}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-6 py-10">
        <div className="glass-surface rounded-2xl p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#5CE1D4]">
              <CheckCircle2 className="h-4 w-4" /> Scientific & Privacy Transparency
            </div>
            <p className="text-xs text-[#94A3B8] max-w-2xl">
              PatramIQ strictly separates offline fixture sanity checks from live Patram 1.5 GPU runs,
              uses 100% synthetic institutional documents, and never fabricates citations or live metrics.
            </p>
          </div>
          <Link
            href="/infrastructure"
            className="shrink-0 px-4 py-2.5 rounded-xl border border-[#263449] bg-[#111827] hover:border-[#22C7B8]/60 text-xs font-semibold"
          >
            Inspect Model & Infra →
          </Link>
        </div>
      </section>

      <footer className="border-t border-[#263449] mt-12 py-8 text-center text-xs text-[#94A3B8]">
        PatramIQ 2.0 · BharatGen Patram Innovision Hackathon (Track 2: Read, Then Retrieve)
      </footer>
    </div>
  );
}
