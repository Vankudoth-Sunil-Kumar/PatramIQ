"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  FileText,
  GitCompare,
  LayoutDashboard,
  MessageSquareText,
  Sparkles,
} from "lucide-react";
import { api } from "@/lib/api";
import type { HealthResponse } from "@/lib/types";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/workspace", label: "AI Workspace", icon: MessageSquareText },
  { href: "/compare", label: "Compare Documents", icon: GitCompare },
  { href: "/evaluation", label: "Evaluation Lab", icon: BarChart3 },
  { href: "/infrastructure", label: "Model & Infra", icon: Activity },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthErr, setHealthErr] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .health()
      .then((res) => {
        if (active) {
          setHealth(res);
          setHealthErr(false);
        }
      })
      .catch(() => {
        if (active) setHealthErr(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const patram = health?.patram;
  const statusLabel = healthErr
    ? "API Offline"
    : patram?.is_live_patram
      ? "Live Patram 1.5"
      : patram
        ? `Fixture (${patram.provider_mode})`
        : "Connecting...";

  const dotColor = healthErr
    ? "bg-rose-400"
    : patram?.is_live_patram
      ? "bg-emerald-400"
      : "bg-amber-400";

  return (
    <div className="min-h-screen flex bg-[#0B1120] text-[#F8FAFC]">
      <aside className="w-64 shrink-0 border-r border-[#263449] bg-[#0D1528] flex flex-col justify-between p-4">
        <div>
          <Link href="/" className="flex items-center gap-2.5 px-2 py-2 mb-6 group">
            <div className="h-8 w-8 rounded-lg bg-gradient-to-br from-[#5B8CFF] to-[#22C7B8] flex items-center justify-center shadow-lg shadow-[#5B8CFF]/20">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <div>
              <div className="font-bold tracking-tight text-base leading-none">
                Patram<span className="text-[#5B8CFF]">IQ</span>
              </div>
              <div className="text-[11px] text-[#94A3B8] mt-0.5">Visual Doc Intelligence</div>
            </div>
          </Link>

          <nav className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active =
                pathname === item.href ||
                (item.href !== "/dashboard" && pathname.startsWith(item.href));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                    active
                      ? "bg-[#5B8CFF]/15 text-[#93B4FF] border border-[#5B8CFF]/35"
                      : "text-[#94A3B8] hover:text-[#F8FAFC] hover:bg-[#172235]/70 border border-transparent"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111827]/90 p-3 text-xs">
          <div className="flex items-center gap-2 font-medium text-[#F8FAFC]">
            <span className={`h-2 w-2 rounded-full ${dotColor}`} />
            <span>{statusLabel}</span>
          </div>
          <div className="text-[#94A3B8] mt-1 truncate">
            {patram?.model_id || "bharatgenai/Patram1.5-7B"}
          </div>
        </div>
      </aside>

      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-7xl mx-auto px-6 py-7">{children}</div>
      </main>
    </div>
  );
}
