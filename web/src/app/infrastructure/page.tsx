"use client";

import { useEffect, useState } from "react";
import { Activity, Cpu, Database, Server } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { api, API_BASE_URL } from "@/lib/api";
import type { HealthResponse } from "@/lib/types";

export default function InfrastructurePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch((err) => setError(err instanceof Error ? err.message : "Backend unreachable."));
  }, []);

  const badge = !health
    ? { label: "UNAVAILABLE", cls: "bg-rose-500/15 text-rose-300 border-rose-500/30" }
    : health.patram.is_live_patram
      ? { label: "LIVE PATRAM", cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30" }
      : { label: "FIXTURE / SIMULATED", cls: "bg-amber-500/15 text-amber-300 border-amber-500/30" };

  return (
    <AppShell>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Model & Infrastructure Health</h1>
          <p className="text-sm text-[#94A3B8] mt-1">
            Real-time Patram 1.5 readiness, CUDA/PyTorch telemetry, and secret-safe configuration.
          </p>
        </div>
        <span className={`px-3 py-1.5 rounded-full border text-xs font-bold ${badge.cls}`}>
          {badge.label}
        </span>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200 mb-6">
          Could not reach FastAPI backend at {API_BASE_URL}: {error}
        </div>
      )}

      {health && (
        <div className="grid md:grid-cols-2 gap-5">
          <div className="glass-surface rounded-2xl p-5 space-y-3">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Server className="h-4 w-4 text-[#5B8CFF]" /> Patram 1.5 Inference Adapter
            </div>
            <pre className="p-3 rounded-xl bg-[#070B14] border border-[#263449] text-xs overflow-x-auto">
              {JSON.stringify(health.patram, null, 2)}
            </pre>
          </div>

          <div className="glass-surface rounded-2xl p-5 space-y-3">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Cpu className="h-4 w-4 text-[#22C7B8]" /> Hardware & Runtime Telemetry
            </div>
            <pre className="p-3 rounded-xl bg-[#070B14] border border-[#263449] text-xs overflow-x-auto">
              {JSON.stringify(health.hardware || {}, null, 2)}
            </pre>
          </div>

          <div className="glass-surface rounded-2xl p-5 space-y-3">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Database className="h-4 w-4 text-[#5B8CFF]" /> Database Health
            </div>
            <pre className="p-3 rounded-xl bg-[#070B14] border border-[#263449] text-xs overflow-x-auto">
              {JSON.stringify(health.database, null, 2)}
            </pre>
          </div>

          <div className="glass-surface rounded-2xl p-5 space-y-3">
            <div className="flex items-center gap-2 font-semibold text-sm">
              <Activity className="h-4 w-4 text-[#22C7B8]" /> Public Configuration (Secrets Redacted)
            </div>
            <pre className="p-3 rounded-xl bg-[#070B14] border border-[#263449] text-xs overflow-x-auto">
              {JSON.stringify(health.config, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </AppShell>
  );
}
