"use client";

import React, { useState } from "react";
import { Check, Copy, Download, Eye, FileText, X } from "lucide-react";
import type { Deliverable } from "@/lib/types";
import { formatDateTime } from "@/lib/utils";
import { Badge, Button } from "@/components/ui/primitives";

export function DeliverableViewer({
  deliverables,
  onDownload,
  onDownloadPdf,
}: {
  deliverables: Deliverable[];
  onDownload: (deliverableId: string, filename: string) => void;
  onDownloadPdf?: (deliverableId: string, filename: string) => void;
}) {
  const [preview, setPreview] = useState<Deliverable | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  if (deliverables.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-border-subtle bg-bg-card/50 p-8 text-center">
        <FileText className="mx-auto mb-2 h-8 w-8 text-text-muted/60" />
        <p className="text-sm text-text-muted">
          Generated documents, schedules, checklists, and reports will appear here.
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="grid gap-3 sm:grid-cols-2">
        {deliverables.map((d) => (
          <div
            key={d.deliverableId}
            className="flex flex-col justify-between rounded-xl border border-border-subtle bg-bg-secondary/70 p-4"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <h4 className="text-sm font-semibold text-text-main">{d.title}</h4>
                <Badge variant="secondary">{d.docType}</Badge>
              </div>
              <p className="mt-1 font-mono text-[11px] text-text-muted">{d.filename}</p>
              <p className="mt-2 line-clamp-2 text-xs text-text-muted">{d.content}</p>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle pt-3">
              <span className="text-[10px] text-text-muted">
                {d.createdBy} • {formatDateTime(d.createdAt)}
              </span>
              <div className="flex items-center gap-1.5">
                <Button size="sm" variant="ghost" onClick={() => setPreview(d)}>
                  <Eye className="h-3.5 w-3.5" />
                  Preview
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={async () => {
                    await navigator.clipboard.writeText(d.content);
                    setCopiedId(d.deliverableId);
                    setTimeout(() => setCopiedId(null), 1500);
                  }}
                >
                  {copiedId === d.deliverableId ? (
                    <Check className="h-3.5 w-3.5 text-accent-success" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" />
                  )}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => onDownload(d.deliverableId, d.filename)}
                >
                  <Download className="h-3.5 w-3.5" />
                  .md
                </Button>
                {onDownloadPdf && (
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => onDownloadPdf(d.deliverableId, d.filename)}
                  >
                    <Download className="h-3.5 w-3.5" />
                    PDF
                  </Button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {preview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-2xl border border-border-subtle bg-bg-card shadow-2xl">
            <div className="flex items-center justify-between border-b border-border-subtle px-5 py-4">
              <div>
                <h3 className="text-base font-semibold">{preview.title}</h3>
                <p className="font-mono text-xs text-text-muted">{preview.filename}</p>
              </div>
              <button
                onClick={() => setPreview(null)}
                className="rounded-lg p-1.5 text-text-muted hover:bg-bg-elevated"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <pre className="flex-1 overflow-y-auto whitespace-pre-wrap p-5 font-mono text-xs leading-relaxed text-text-main">
              {preview.content}
            </pre>
            <div className="flex justify-end gap-2 border-t border-border-subtle px-5 py-3">
              <Button
                size="sm"
                variant="outline"
                onClick={() => onDownload(preview.deliverableId, preview.filename)}
              >
                <Download className="h-4 w-4" />
                Download {preview.filename}
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

