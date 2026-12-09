"use client";

import React, { useState } from "react";
import { AlertTriangle, Check, Edit3, X } from "lucide-react";
import type { ApprovalRequest } from "@/lib/types";
import { Badge, Button, Card, Textarea } from "@/components/ui/primitives";

export function ApprovalPanel({
  approvals,
  onDecide,
}: {
  approvals: ApprovalRequest[];
  onDecide: (
    approvalId: string,
    decision: "APPROVE" | "REJECT" | "EDIT",
    editedContent?: string,
    note?: string
  ) => Promise<void>;
}) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftContent, setDraftContent] = useState<string>("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const pending = approvals.filter((a) => a.status === "PENDING");
  if (pending.length === 0) return null;

  return (
    <Card className="border-accent-warning/50 bg-accent-warning/5">
      <div className="mb-3 flex items-center gap-2">
        <AlertTriangle className="h-5 w-5 text-accent-warning" />
        <h3 className="text-base font-semibold text-text-main">
          Human-in-the-Loop Approval Required ({pending.length})
        </h3>
      </div>

      <div className="space-y-4">
        {pending.map((appr) => {
          const isEditing = editingId === appr.approvalId;
          const isBusy = busyId === appr.approvalId;

          return (
            <div
              key={appr.approvalId}
              className="rounded-xl border border-border-subtle bg-bg-card p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h4 className="text-sm font-semibold">{appr.title}</h4>
                  <p className="mt-1 text-xs text-text-muted">{appr.reason}</p>
                </div>
                <Badge variant="warning">{appr.agentName}</Badge>
              </div>

              {isEditing ? (
                <Textarea
                  rows={6}
                  className="mt-3 font-mono text-xs"
                  value={draftContent}
                  onChange={(e) => setDraftContent(e.target.value)}
                />
              ) : (
                <pre className="mt-3 max-h-48 overflow-y-auto whitespace-pre-wrap rounded-lg border border-border-subtle bg-bg-secondary p-3 text-xs text-text-main">
                  {appr.proposedContent}
                </pre>
              )}

              <div className="mt-4 flex flex-wrap items-center gap-2">
                {isEditing ? (
                  <>
                    <Button
                      size="sm"
                      disabled={isBusy}
                      onClick={async () => {
                        setBusyId(appr.approvalId);
                        await onDecide(appr.approvalId, "EDIT", draftContent);
                        setEditingId(null);
                        setBusyId(null);
                      }}
                    >
                      <Check className="h-4 w-4" />
                      Save & Approve
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setEditingId(null)}
                    >
                      Cancel Edit
                    </Button>
                  </>
                ) : (
                  <>
                    <Button
                      size="sm"
                      disabled={isBusy}
                      onClick={async () => {
                        setBusyId(appr.approvalId);
                        await onDecide(appr.approvalId, "APPROVE");
                        setBusyId(null);
                      }}
                    >
                      <Check className="h-4 w-4" />
                      Approve & Resume
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={isBusy}
                      onClick={() => {
                        setEditingId(appr.approvalId);
                        setDraftContent(appr.proposedContent);
                      }}
                    >
                      <Edit3 className="h-4 w-4" />
                      Edit Content
                    </Button>
                    <Button
                      size="sm"
                      variant="danger"
                      disabled={isBusy}
                      onClick={async () => {
                        setBusyId(appr.approvalId);
                        await onDecide(appr.approvalId, "REJECT");
                        setBusyId(null);
                      }}
                    >
                      <X className="h-4 w-4" />
                      Reject
                    </Button>
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

