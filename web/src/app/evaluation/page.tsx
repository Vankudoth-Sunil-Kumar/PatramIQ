"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, BarChart3, Play } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api } from "@/lib/api";
import type { EvalMetrics, EvalReport } from "@/lib/types";

const METRIC_ROWS: Array<{ key: keyof EvalMetrics; label: string }> = [
  { key: "recall_at_k", label: "Recall@K (K=5)" },
  { key: "precision_at_k", label: "Precision@K" },
  { key: "mrr", label: "MRR" },
  { key: "ndcg_at_k", label: "nDCG@K" },
  { key: "answer_accuracy", label: "Answer Accuracy" },
  { key: "exact_match", label: "Exact Match" },
  { key: "token_f1", label: "Token F1" },
  { key: "citation_correctness", label: "Citation Correctness" },
  { key: "abstention_accuracy", label: "Abstention Accuracy" },
  { key: "unanswerable_abstention_accuracy", label: "Unanswerable Abstention Acc" },
  { key: "false_abstention_rate", label: "False Abstention Rate" },
  { key: "unsupported_answer_rate", label: "Unsupported Answer Rate" },
  { key: "coverage", label: "Coverage" },
  { key: "selective_risk", label: "Selective Risk" },
  { key: "avg_retrieval_latency_ms", label: "Avg Retrieval Latency (ms)" },
];

export default function EvaluationPage() {
  const [fixtureReport, setFixtureReport] = useState<EvalReport | null>(null);
  const [liveReport, setLiveReport] = useState<EvalReport | null>(null);
  const [activeTab, setActiveTab] = useState<"fixture" | "live">("fixture");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filterMode, setFilterMode] = useState<"all" | "failures">("all");

  const loadReports = async () => {
    try {
      const res = await api.savedEvaluationReports();
      setFixtureReport(res.fixture_report);
      setLiveReport(res.live_report);
      if (res.live_report) setActiveTab("live");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load evaluation reports.");
    }
  };

  useEffect(() => {
    loadReports();
  }, []);

  const report = activeTab === "live" ? liveReport : fixtureReport;

  return (
    <AppShell>
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Evaluation Lab</h1>
          <p className="text-sm text-[#94A3B8] mt-1">
            Baseline vs Patram 1.5 across the 32-question benchmark with strict fixture/live separation.
          </p>
        </div>
        <button
          onClick={async () => {
            setRunning(true);
            setError(null);
            try {
              const res = await api.runEvaluation();
              if (res.is_simulated_patram) {
                setFixtureReport(res);
                setActiveTab("fixture");
              } else {
                setLiveReport(res);
                setActiveTab("live");
              }
            } catch (err) {
              setError(err instanceof Error ? err.message : "Benchmark run failed.");
            } finally {
              setRunning(false);
            }
          }}
          disabled={running}
          className="px-4 py-2.5 rounded-xl bg-[#5B8CFF] hover:bg-[#4A7BF0] disabled:opacity-50 text-white text-sm font-semibold inline-flex items-center gap-2"
        >
          <Play className="h-4 w-4" />
          {running ? "Running 32-Q Benchmark..." : "Run Reproducible Benchmark"}
        </button>
      </div>

      <div className="flex gap-2 mb-5">
        <button
          onClick={() => setActiveTab("fixture")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold border ${
            activeTab === "fixture"
              ? "border-amber-400/60 bg-amber-500/15 text-amber-200"
              : "border-[#263449] bg-[#111827] text-[#94A3B8]"
          }`}
        >
          Fixture Sanity Check {fixtureReport ? "✓" : "(None)"}
        </button>
        <button
          onClick={() => setActiveTab("live")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold border ${
            activeTab === "live"
              ? "border-emerald-400/60 bg-emerald-500/15 text-emerald-200"
              : "border-[#263449] bg-[#111827] text-[#94A3B8]"
          }`}
        >
          Live Patram 1.5 {liveReport ? "✓" : "(Unavailable on CPU)"}
        </button>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {!report ? (
        <div className="glass-surface rounded-2xl p-8 text-center text-sm text-[#94A3B8]">
          {activeTab === "live"
            ? "No live Patram 1.5 evaluation report exists yet. Connect a 20 GB+ CUDA GPU or vLLM endpoint and run `python scripts/run_evaluation.py`."
            : "No fixture evaluation report found."}
        </div>
      ) : (
        <div className="space-y-6">
          {report.is_simulated_patram && (
            <div className="rounded-2xl border border-amber-500/40 bg-amber-500/10 p-4 text-xs text-amber-200 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>
                <strong>FIXTURE SANITY CHECK ONLY:</strong> This report used simulated fixture extraction (`PATRAM_MODE=fixture`). It validates pipeline logic, not live Patram 1.5 model performance.
              </span>
            </div>
          )}

          <div className="glass-surface rounded-2xl overflow-hidden">
            <div className="px-5 py-3.5 border-b border-[#263449] flex items-center justify-between">
              <div className="flex items-center gap-2 font-semibold text-sm">
                <BarChart3 className="h-4 w-4 text-[#5B8CFF]" />
                <span>
                  {report.dataset_version} — {report.baseline.pipeline_name} vs {report.patram.pipeline_name}
                </span>
              </div>
              <span className="text-xs text-[#94A3B8]">
                {report.patram.metrics.total_questions} Questions ({report.patram.metrics.answerable_questions} answerable, {report.patram.metrics.unanswerable_questions} unanswerable)
              </span>
            </div>
            <table className="w-full text-sm text-left">
              <thead className="bg-[#111827] text-xs uppercase text-[#94A3B8]">
                <tr>
                  <th className="px-5 py-3">Metric</th>
                  <th className="px-5 py-3 text-right">Plain-Text Baseline</th>
                  <th className="px-5 py-3 text-right">Patram Pipeline</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#263449]/70">
                {METRIC_ROWS.map((row) => (
                  <tr key={row.key} className="hover:bg-[#172235]/40">
                    <td className="px-5 py-2.5 text-xs font-medium">{row.label}</td>
                    <td className="px-5 py-2.5 text-xs text-right text-[#94A3B8]">
                      {report.baseline.metrics[row.key]}
                    </td>
                    <td className="px-5 py-2.5 text-xs text-right font-semibold text-[#5CE1D4]">
                      {report.patram.metrics[row.key]}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="glass-surface rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-sm">Per-Question Results & Failure Analysis</h2>
              <div className="flex gap-2">
                {(["all", "failures"] as const).map((m) => (
                  <button
                    key={m}
                    onClick={() => setFilterMode(m)}
                    className={`px-3 py-1 rounded-lg text-xs font-medium ${
                      filterMode === m ? "bg-[#5B8CFF] text-white" : "bg-[#111827] text-[#94A3B8]"
                    }`}
                  >
                    {m === "all" ? "All (32)" : "Failures Only"}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-2 max-h-[420px] overflow-y-auto">
              {report.patram.per_question
                .filter((q) => (filterMode === "all" ? true : !q.answer_correct || !q.citation_correct))
                .map((q) => (
                  <div
                    key={q.id}
                    className="p-3 rounded-xl border border-[#263449] bg-[#111827]/70 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                  >
                    <div>
                      <span className="font-bold text-[#5B8CFF] mr-2">{q.id.toUpperCase()}</span>
                      <span className="text-[#94A3B8] mr-2">[{q.category}]</span>
                      <span>{q.question}</span>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="text-[#94A3B8]">Score {q.top_score.toFixed(2)}</span>
                      <span
                        className={`px-2 py-0.5 rounded font-semibold ${
                          q.answer_correct
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-rose-500/15 text-rose-300"
                        }`}
                      >
                        {q.answer_correct ? "PASS" : "FAIL"}
                      </span>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
