"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  AlertCircle,
  Download,
  Pause,
  Play,
  RefreshCw,
  XOctagon,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { MissionDetailResponse } from "@/lib/types";
import { formatDateTime } from "@/lib/utils";
import {
  Badge,
  Button,
  Card,
  ProgressBar,
  Skeleton,
  statusBadgeVariant,
} from "@/components/ui/primitives";
import { ExecutionGraph } from "@/components/mission/ExecutionGraph";
import { TaskBoard } from "@/components/mission/TaskBoard";
import { ApprovalPanel } from "@/components/mission/ApprovalPanel";
import { DeliverableViewer } from "@/components/mission/DeliverableViewer";

export default function MissionWorkspacePage() {
  const params = useParams<{ id: string }>();
  const missionId = params.id;
  const { api, getToken } = useAuth();

  const [detail, setDetail] = useState<MissionDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"tasks" | "deliverables" | "report">("tasks");

  const fetchDetail = useCallback(async () => {
    try {
      const data = await api.getMissionDetail(missionId);
      setDetail(data);
      setError(null);
    } catch (err: unknown) {
      setDetail((prev) => {
        if (!prev) {
          setError(err instanceof Error ? err.message : "Failed to load mission");
        }
        return prev;
      });
    } finally {
      setLoading(false);
    }
  }, [api, missionId]);

  useEffect(() => {
    fetchDetail();
  }, [fetchDetail]);

  // Real-time SSE stream (debounced) + fallback polling while active
  useEffect(() => {
    let es: EventSource | null = null;
    let cancelled = false;
    let debounceTimer: ReturnType<typeof setTimeout> | null = null;

    async function connectSse() {
      const token = await getToken();
      if (cancelled) return;
      const url = api.getStreamUrl(missionId, token);
      es = new EventSource(url);

      const handleUpdate = () => {
        if (debounceTimer) clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
          fetchDetail();
        }, 800);
      };

      es.addEventListener("mission_updated", handleUpdate);
      es.addEventListener("task_updated", handleUpdate);
      es.addEventListener("agent_run", handleUpdate);
      es.addEventListener("activity", handleUpdate);
      es.addEventListener("approval_required", handleUpdate);
      es.addEventListener("approval_resolved", handleUpdate);
      es.addEventListener("deliverable_created", handleUpdate);
    }

    connectSse();

    const interval = setInterval(() => {
      if (
        detail &&
        !["COMPLETED", "FAILED", "CANCELLED"].includes(detail.mission.status)
      ) {
        fetchDetail();
      }
    }, 5000);

    return () => {
      cancelled = true;
      if (debounceTimer) clearTimeout(debounceTimer);
      if (es) es.close();
      clearInterval(interval);
    };
  }, [api, missionId, getToken, fetchDetail, detail?.mission.status]);

  if (loading) {
    return (
      <AppShell>
        <div className="space-y-4">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      </AppShell>
    );
  }

  if (error || !detail) {
    return (
      <AppShell>
        <Card className="p-8 text-center">
          <AlertCircle className="mx-auto mb-3 h-8 w-8 text-accent-danger" />
          <h2 className="text-lg font-semibold">Unable to Load Mission</h2>
          <p className="mt-1 text-sm text-text-muted">{error || "Mission not found."}</p>
        </Card>
      </AppShell>
    );
  }

  const { mission, tasks, agentRuns, approvals, deliverables } = detail;
  const isTerminal = ["COMPLETED", "FAILED", "CANCELLED"].includes(mission.status);
  const isPaused = mission.status === "PAUSED";

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header + Controls */}
        <Card className="p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="max-w-2xl">
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="text-xl font-bold sm:text-2xl">{mission.title}</h1>
                <Badge variant={statusBadgeVariant(mission.status)}>
                  {mission.status.replace(/_/g, " ")}
                </Badge>
                <Badge variant="primary">{mission.priority}</Badge>
              </div>
              <p className="mt-2 text-sm text-text-muted">{mission.objective}</p>
              <div className="mt-3 flex flex-wrap gap-4 text-xs text-text-muted">
                <span>Created: {formatDateTime(mission.createdAt)}</span>
                {mission.deadline && <span>Deadline: {mission.deadline}</span>}
                <span>Cycle: {mission.iterationCount}</span>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                size="sm"
                variant="secondary"
                onClick={() => api.downloadMissionPdf(mission.missionId, mission.title)}
              >
                <Download className="h-4 w-4" />
                Export Event PDF
              </Button>
              <Button size="sm" variant="ghost" onClick={fetchDetail}>
                <RefreshCw className="h-4 w-4" />
                Refresh
              </Button>
              {!isTerminal && !isPaused && (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    await api.pauseMission(mission.missionId);
                    fetchDetail();
                  }}
                >
                  <Pause className="h-4 w-4" />
                  Pause
                </Button>
              )}
              {isPaused && (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={async () => {
                    await api.resumeMission(mission.missionId);
                    fetchDetail();
                  }}
                >
                  <Play className="h-4 w-4" />
                  Resume
                </Button>
              )}
              {!isTerminal && (
                <Button
                  size="sm"
                  variant="danger"
                  onClick={async () => {
                    await api.cancelMission(mission.missionId);
                    fetchDetail();
                  }}
                >
                  <XOctagon className="h-4 w-4" />
                  Cancel
                </Button>
              )}
            </div>
          </div>

          <div className="mt-5">
            <div className="mb-1.5 flex items-center justify-between text-xs">
              <span className="text-text-muted">Overall Mission Progress</span>
              <span className="font-semibold text-text-main">{mission.progress}%</span>
            </div>
            <ProgressBar value={mission.progress} />
          </div>

          {mission.errorMessage && (
            <div className="mt-4 rounded-xl border border-accent-danger/40 bg-accent-danger/10 p-3 text-xs text-accent-danger">
              <strong>Execution Error:</strong> {mission.errorMessage}
            </div>
          )}
        </Card>

        {/* Pending Approvals */}
        <ApprovalPanel
          approvals={approvals}
          onDecide={async (approvalId, decision, editedContent, note) => {
            await api.decideApproval(approvalId, { decision, editedContent, note });
            await fetchDetail();
          }}
        />

        {/* Live Execution Pipeline */}
        <ExecutionGraph mission={mission} agentRuns={agentRuns} />

        {/* Clean Full-Width Workspace Tabs */}
        <div className="space-y-4">
          <div className="flex items-center gap-2 border-b border-border-subtle pb-2">
            {(
              [
                { id: "tasks", label: `Action Plan (${tasks.length})` },
                { id: "deliverables", label: `Deliverables (${deliverables.length})` },
                { id: "report", label: "Final Report" },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                  activeTab === tab.id
                    ? "bg-accent-primary text-white"
                    : "text-text-muted hover:bg-bg-elevated hover:text-text-main"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {activeTab === "tasks" && (
            <TaskBoard
              tasks={tasks}
              onRetry={async (taskId) => {
                await api.retryTask(mission.missionId, taskId);
                fetchDetail();
              }}
            />
          )}

          {activeTab === "deliverables" && (
            <DeliverableViewer
              deliverables={deliverables}
              onDownload={(id, fname) => api.downloadDeliverable(id, fname)}
              onDownloadPdf={(id, fname) => api.downloadDeliverablePdf(id, fname)}
            />
          )}

          {activeTab === "report" && (
            <Card>
              {mission.finalReport ? (
                <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-text-main">
                  {mission.finalReport}
                </pre>
              ) : (
                <p className="py-8 text-center text-xs text-text-muted">
                  Final Report will appear here once all steps are complete.
                </p>
              )}
            </Card>
          )}
        </div>
      </div>
    </AppShell>
  );
}

