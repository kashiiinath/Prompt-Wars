"use client";

import React from "react";
import type { ActivityLog } from "@/lib/types";
import { formatDateTime } from "@/lib/utils";
import { Badge } from "@/components/ui/primitives";

export function ActivityStream({ activities }: { activities: ActivityLog[] }) {
  if (activities.length === 0) {
    return (
      <p className="py-6 text-center text-xs text-text-muted">
        Waiting for agent activity events...
      </p>
    );
  }

  return (
    <div className="max-h-[420px] space-y-2.5 overflow-y-auto pr-1">
      {[...activities].reverse().map((log) => (
        <div
          key={log.logId}
          className="rounded-xl border border-border-subtle bg-bg-secondary/60 p-3 text-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Badge
                variant={
                  log.eventType === "AGENT_ERROR"
                    ? "danger"
                    : log.eventType === "APPROVAL_REQUIRED"
                    ? "warning"
                    : log.eventType === "TOOL_CALL" || log.eventType === "TOOL_RESULT"
                    ? "secondary"
                    : "primary"
                }
              >
                {log.eventType}
              </Badge>
              <span className="font-semibold text-text-main">{log.agentName}</span>
            </div>
            <span className="text-[10px] text-text-muted">
              {formatDateTime(log.timestamp)}
            </span>
          </div>
          <p className="mt-1.5 text-text-muted">{log.message}</p>
        </div>
      ))}
    </div>
  );
}

