"use client";

import React from "react";
import { motion } from "framer-motion";
import {
  Bot,
  CheckCircle2,
  Compass,
  Cpu,
  Search,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import type { AgentRun, Mission, MissionStatus } from "@/lib/types";
import { cn, formatDateTime } from "@/lib/utils";
import { Badge } from "@/components/ui/primitives";

interface StageNode {
  id: string;
  label: string;
  subtitle: string;
  agentKey?: string;
  activeStatuses: MissionStatus[];
  completedAfterIndex: number;
  icon: React.ComponentType<{ className?: string }>;
}

const STAGES: StageNode[] = [
  {
    id: "USER",
    label: "USER MISSION",
    subtitle: "Natural Language Objective",
    activeStatuses: ["MISSION_CREATED"],
    completedAfterIndex: 0,
    icon: Sparkles,
  },
  {
    id: "COMMANDER",
    label: "MISSION COMMANDER",
    subtitle: "Root Orchestrator",
    agentKey: "MISSION_COMMANDER",
    activeStatuses: ["UNDERSTANDING", "DELEGATION"],
    completedAfterIndex: 1,
    icon: Compass,
  },
  {
    id: "ORACLE",
    label: "ORACLE",
    subtitle: "Google Search Research",
    agentKey: "ORACLE",
    activeStatuses: ["RESEARCH"],
    completedAfterIndex: 2,
    icon: Search,
  },
  {
    id: "STRATEGIST",
    label: "STRATEGIST",
    subtitle: "Structured Planning",
    agentKey: "STRATEGIST",
    activeStatuses: ["PLANNING", "REPLANNING"],
    completedAfterIndex: 3,
    icon: Bot,
  },
  {
    id: "NEXUS",
    label: "NEXUS",
    subtitle: "Tool Execution",
    agentKey: "NEXUS",
    activeStatuses: ["EXECUTION", "WAITING_FOR_APPROVAL"],
    completedAfterIndex: 4,
    icon: Cpu,
  },
  {
    id: "SENTINEL",
    label: "SENTINEL",
    subtitle: "Verification & QA",
    agentKey: "SENTINEL",
    activeStatuses: ["VERIFICATION"],
    completedAfterIndex: 5,
    icon: ShieldCheck,
  },
  {
    id: "DONE",
    label: "MISSION COMPLETE",
    subtitle: "Final Report Ready",
    activeStatuses: ["COMPLETED"],
    completedAfterIndex: 6,
    icon: CheckCircle2,
  },
];

const STATUS_STAGE_INDEX: Record<MissionStatus, number> = {
  MISSION_CREATED: 0,
  UNDERSTANDING: 1,
  RESEARCH: 2,
  PLANNING: 3,
  DELEGATION: 3,
  EXECUTION: 4,
  WAITING_FOR_APPROVAL: 4,
  PAUSED: 4,
  REPLANNING: 3,
  VERIFICATION: 5,
  COMPLETED: 6,
  FAILED: 4,
  CANCELLED: 4,
};

export function ExecutionGraph({
  mission,
  agentRuns,
}: {
  mission: Mission;
  agentRuns: AgentRun[];
}) {
  const currentIdx = STATUS_STAGE_INDEX[mission.status] ?? 0;
  const isFailed = mission.status === "FAILED" || mission.status === "CANCELLED";

  const latestRunByAgent = new Map<string, AgentRun>();
  for (const r of agentRuns) {
    if (!latestRunByAgent.has(r.agentName)) {
      latestRunByAgent.set(r.agentName, r);
    }
  }

  return (
    <div className="rounded-2xl border border-border-subtle bg-bg-card p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-text-main">
            Live Multi-Agent Execution Pipeline
          </h3>
          <p className="text-xs text-text-muted">
            Real-time ADK orchestration lifecycle driven by backend events
          </p>
        </div>
        <Badge
          variant={
            mission.status === "COMPLETED"
              ? "success"
              : isFailed
              ? "danger"
              : "secondary"
          }
        >
          {mission.status.replace(/_/g, " ")}
        </Badge>
      </div>

      <div className="relative overflow-x-auto pb-2">
        <div className="flex min-w-[780px] items-center justify-between gap-2">
          {STAGES.map((stage, idx) => {
            const Icon = stage.icon;
            const run = stage.agentKey ? latestRunByAgent.get(stage.agentKey) : undefined;
            const isCompletedMission = mission.status === "COMPLETED";
            const isActive =
              !isCompletedMission &&
              (stage.activeStatuses.includes(mission.status) ||
                run?.status === "RUNNING");
            const isDone =
              isCompletedMission ||
              (!isActive && currentIdx > stage.completedAfterIndex);
            const nodeFailed =
              !isCompletedMission &&
              ((isFailed && isActive) || run?.status === "FAILED");

            return (
              <React.Fragment key={stage.id}>
                <motion.div
                  initial={{ opacity: 0.85, scale: 0.98 }}
                  animate={{
                    opacity: 1,
                    scale: isActive ? 1.03 : 1,
                  }}
                  transition={{ duration: 0.25 }}
                  className={cn(
                    "relative flex w-36 shrink-0 flex-col items-center rounded-xl border p-3 text-center transition-colors",
                    nodeFailed
                      ? "border-accent-danger/60 bg-accent-danger/10"
                      : isActive
                      ? "border-accent-secondary bg-accent-secondary/10 shadow-lg shadow-accent-secondary/10"
                      : isDone
                      ? "border-accent-success/40 bg-accent-success/5"
                      : "border-border-subtle bg-bg-secondary/60"
                  )}
                >
                  {isActive && !nodeFailed && (
                    <span className="absolute -right-1 -top-1 flex h-3 w-3">
                      <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-accent-secondary opacity-75" />
                      <span className="relative inline-flex h-3 w-3 rounded-full bg-accent-secondary" />
                    </span>
                  )}

                  <div
                    className={cn(
                      "mb-2 flex h-9 w-9 items-center justify-center rounded-lg",
                      nodeFailed
                        ? "bg-accent-danger/20 text-accent-danger"
                        : isActive
                        ? "bg-accent-secondary/20 text-accent-secondary"
                        : isDone
                        ? "bg-accent-success/20 text-accent-success"
                        : "bg-bg-elevated text-text-muted"
                    )}
                  >
                    {nodeFailed ? (
                      <XCircle className="h-5 w-5" />
                    ) : (
                      <Icon className="h-5 w-5" />
                    )}
                  </div>

                  <span className="text-[11px] font-bold tracking-wide text-text-main">
                    {stage.label}
                  </span>
                  <span className="mt-0.5 text-[10px] text-text-muted">
                    {stage.subtitle}
                  </span>
                  {run?.startedAt && (
                    <span className="mt-1.5 text-[9px] text-text-muted/80">
                      {formatDateTime(run.completedAt || run.startedAt)}
                    </span>
                  )}
                </motion.div>

                {idx < STAGES.length - 1 && (
                  <div className="relative h-0.5 flex-1 bg-border-subtle">
                    <motion.div
                      className={cn(
                        "h-full",
                        isDone
                          ? "bg-accent-success"
                          : isActive
                          ? "bg-gradient-to-r from-accent-primary to-accent-secondary"
                          : "bg-transparent"
                      )}
                      initial={{ width: "0%" }}
                      animate={{ width: isDone || isActive ? "100%" : "0%" }}
                      transition={{ duration: 0.4 }}
                    />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </div>
  );
}

