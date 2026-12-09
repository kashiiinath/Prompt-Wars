"use client";

import React from "react";
import { RotateCcw, Clock, GitBranch } from "lucide-react";
import type { MissionTask } from "@/lib/types";
import { Badge, Button, statusBadgeVariant } from "@/components/ui/primitives";

export function TaskBoard({
  tasks,
  onRetry,
}: {
  tasks: MissionTask[];
  onRetry: (taskId: string) => void;
}) {
  if (tasks.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-border-subtle bg-bg-card/50 p-8 text-center">
        <p className="text-sm text-text-muted">
          No subtasks delegated yet. STRATEGIST will populate the task board after research completes.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {tasks.map((task) => (
        <div
          key={task.taskId}
          className="rounded-xl border border-border-subtle bg-bg-secondary/70 p-4 transition-colors hover:border-accent-primary/30"
        >
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h4 className="text-sm font-semibold text-text-main">{task.title}</h4>
                <Badge variant={statusBadgeVariant(task.status)}>{task.status}</Badge>
                <Badge variant="primary">{task.assignedAgent}</Badge>
                <Badge
                  variant={
                    task.priority === "CRITICAL"
                      ? "danger"
                      : task.priority === "HIGH"
                      ? "warning"
                      : "neutral"
                  }
                >
                  {task.priority}
                </Badge>
              </div>
              <p className="mt-1.5 text-xs text-text-muted">{task.description}</p>
            </div>

            {task.status === "FAILED" && (
              <Button size="sm" variant="outline" onClick={() => onRetry(task.taskId)}>
                <RotateCcw className="h-3.5 w-3.5" />
                Retry
              </Button>
            )}
          </div>

          <div className="mt-2 flex flex-wrap items-center gap-4 text-[11px] text-text-muted">
            {task.estimatedEffort && (
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3 w-3" />
                Est: {task.estimatedEffort}
              </span>
            )}
            {task.dependencies.length > 0 && (
              <span className="inline-flex items-center gap-1">
                <GitBranch className="h-3 w-3" />
                Depends on {task.dependencies.length} step(s)
              </span>
            )}
          </div>

          {task.result && !task.result.trim().startsWith("Approved & executed") && (
            <div className="mt-3 rounded-lg border border-border-subtle bg-bg-primary/60 p-2.5 text-xs text-text-muted">
              <span className="font-semibold text-accent-success">Summary: </span>
              <span className="line-clamp-2 whitespace-pre-wrap">{task.result}</span>
            </div>
          )}
          {task.error && (
            <div className="mt-3 rounded-lg border border-accent-danger/30 bg-accent-danger/10 p-2.5 text-xs text-accent-danger">
              <span className="font-semibold">Error: </span>
              {task.error}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

