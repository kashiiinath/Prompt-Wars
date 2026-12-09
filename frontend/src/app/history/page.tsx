"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Download, Eye, FileText, Trash2, X } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { Mission } from "@/lib/types";
import { formatDateTime } from "@/lib/utils";
import {
  Badge,
  Button,
  Card,
  ProgressBar,
  Skeleton,
  statusBadgeVariant,
} from "@/components/ui/primitives";

export default function HistoryPage() {
  const { api } = useAuth();
  const [missions, setMissions] = useState<Mission[]>([]);
  const [loading, setLoading] = useState(true);
  const [reportModal, setReportModal] = useState<Mission | null>(null);

  const load = () => {
    setLoading(true);
    api
      .listMissions()
      .then((res) => setMissions(res.missions))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [api]);

  const exportHistoryMarkdown = () => {
    const lines = [
      "# MISSION X — Saved Mission & Prompt History",
      `Exported: ${new Date().toISOString()}`,
      "",
      ...missions.flatMap((m) => [
        `## ${m.title}`,
        `- **Status:** ${m.status} (${m.progress}%)`,
        `- **Created:** ${m.createdAt}`,
        `- **Objective:** ${m.objective}`,
        m.finalReport ? `\n${m.finalReport}\n` : "",
        "---",
        "",
      ]),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "mission-x-history.md";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Mission History</h1>
            <p className="mt-1 text-sm text-text-muted">
              Review past and active missions, completion percentages, and final reports.
            </p>
          </div>
          {missions.length > 0 && (
            <Button variant="outline" size="sm" onClick={exportHistoryMarkdown}>
              <Download className="h-4 w-4" />
              Save History (.md)
            </Button>
          )}
        </div>

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        ) : missions.length === 0 ? (
          <Card className="py-12 text-center">
            <p className="text-sm text-text-muted">No missions recorded yet.</p>
          </Card>
        ) : (
          <div className="space-y-3">
            {missions.map((m) => (
              <Card
                key={m.missionId}
                className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-semibold">{m.title}</h3>
                    <Badge variant={statusBadgeVariant(m.status)}>
                      {m.status.replace(/_/g, " ")}
                    </Badge>
                  </div>
                  <p className="mt-1 line-clamp-1 text-xs text-text-muted">{m.objective}</p>
                  <div className="mt-2 flex items-center gap-4 text-[11px] text-text-muted">
                    <span>Created: {formatDateTime(m.createdAt)}</span>
                    <div className="flex w-32 items-center gap-2">
                      <ProgressBar value={m.progress} />
                      <span>{m.progress}%</span>
                    </div>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  {m.finalReport && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setReportModal(m)}
                    >
                      <FileText className="h-3.5 w-3.5" />
                      Final Report
                    </Button>
                  )}
                  <Link href={`/missions/${m.missionId}`}>
                    <Button size="sm" variant="secondary">
                      <Eye className="h-3.5 w-3.5" />
                      Workspace
                    </Button>
                  </Link>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={async () => {
                      await api.deleteMission(m.missionId);
                      load();
                    }}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-accent-danger" />
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {reportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-2xl border border-border-subtle bg-bg-card shadow-2xl">
            <div className="flex items-center justify-between border-b border-border-subtle px-5 py-4">
              <h3 className="text-base font-semibold">Final Report — {reportModal.title}</h3>
              <button
                onClick={() => setReportModal(null)}
                className="rounded-lg p-1.5 text-text-muted hover:bg-bg-elevated"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <pre className="flex-1 overflow-y-auto whitespace-pre-wrap p-5 font-sans text-sm leading-relaxed text-text-main">
              {reportModal.finalReport}
            </pre>
          </div>
        </div>
      )}
    </AppShell>
  );
}
