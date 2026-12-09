"use client";

import React, { useEffect, useState } from "react";
import { Bot, Compass, Cpu, Search, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { AgentName, AgentRun } from "@/lib/types";
import { formatDateTime } from "@/lib/utils";
import { Badge, Card, Skeleton, statusBadgeVariant } from "@/components/ui/primitives";

const AGENT_META: {
  name: AgentName;
  role: string;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  {
    name: "MISSION_COMMANDER",
    role: "Root Orchestrator",
    description: "Parses objectives, delegates subtasks, manages retries/replanning, and compiles the final report.",
    icon: Compass,
  },
  {
    name: "ORACLE",
    role: "Research Agent",
    description: "Executes Google Search grounded research queries and compiles verified facts and sources.",
    icon: Search,
  },
  {
    name: "STRATEGIST",
    role: "Planning Agent",
    description: "Produces structured JSON execution plans with priorities, effort estimates, and dependency graphs.",
    icon: Bot,
  },
  {
    name: "NEXUS",
    role: "Execution Agent",
    description: "Runs allowlisted tools to generate schedules, checklists, announcements, and operational docs.",
    icon: Cpu,
  },
  {
    name: "SENTINEL",
    role: "Verification Agent",
    description: "Audits deliverables and task outputs, enforcing quality and triggering replanning when gaps exist.",
    icon: ShieldCheck,
  },
];

export default function AgentCenterPage() {
  const { api } = useAuth();
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listAgentRuns()
      .then((res) => setRuns(res.agentRuns))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [api]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Agent Center</h1>
          <p className="mt-1 text-sm text-text-muted">
            Inspect the five specialized Google ADK agents, their active status, and execution history.
          </p>
        </div>

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2">
            <Skeleton className="h-44" />
            <Skeleton className="h-44" />
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {AGENT_META.map((agent) => {
              const Icon = agent.icon;
              const agentRuns = runs.filter((r) => r.agentName === agent.name);
              const activeRun = agentRuns.find((r) => r.status === "RUNNING");
              const lastCompleted = agentRuns.find((r) => r.status === "COMPLETED");
              const currentStatus = activeRun ? "RUNNING" : lastCompleted ? "READY" : "IDLE";

              return (
                <Card key={agent.name} className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-bg-secondary text-accent-primary">
                        <Icon className="h-5 w-5" />
                      </div>
                      <div>
                        <h2 className="text-sm font-bold">{agent.name}</h2>
                        <p className="text-xs text-accent-secondary">{agent.role}</p>
                      </div>
                    </div>
                    <Badge variant={activeRun ? "secondary" : "success"}>{currentStatus}</Badge>
                  </div>

                  <p className="text-xs text-text-muted">{agent.description}</p>

                  <div className="space-y-2 rounded-xl bg-bg-secondary/70 p-3 text-xs">
                    <div>
                      <span className="font-semibold text-text-muted">Current Task: </span>
                      <span>{activeRun?.currentTask || "Standby"}</span>
                    </div>
                    <div>
                      <span className="font-semibold text-text-muted">Last Completed: </span>
                      <span>
                        {lastCompleted
                          ? `${lastCompleted.currentTask} (${formatDateTime(lastCompleted.completedAt)})`
                          : "No runs yet"}
                      </span>
                    </div>
                    {lastCompleted?.outputSummary && (
                      <div className="border-t border-border-subtle pt-2">
                        <span className="font-semibold text-text-muted">Latest Output: </span>
                        <p className="mt-1 line-clamp-3 text-[11px] text-text-muted">
                          {lastCompleted.outputSummary}
                        </p>
                      </div>
                    )}
                  </div>

                  {agentRuns.length > 0 && (
                    <div className="space-y-1.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                        Recent Runs ({agentRuns.length})
                      </p>
                      {agentRuns.slice(0, 3).map((r) => (
                        <div
                          key={r.agentRunId}
                          className="flex items-center justify-between text-xs"
                        >
                          <span className="truncate pr-2 text-text-muted">{r.currentTask}</span>
                          <Badge variant={statusBadgeVariant(r.status)}>{r.status}</Badge>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}

