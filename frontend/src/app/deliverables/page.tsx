"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { Deliverable } from "@/lib/types";
import { DeliverableViewer } from "@/components/mission/DeliverableViewer";
import { Skeleton } from "@/components/ui/primitives";

export default function DeliverablesPage() {
  const { api } = useAuth();
  const [deliverables, setDeliverables] = useState<Deliverable[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listDeliverables()
      .then((res) => setDeliverables(res.deliverables))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [api]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Deliverables</h1>
          <p className="mt-1 text-sm text-text-muted">
            Preview, copy, and download schedules, checklists, announcements, and mission reports.
          </p>
        </div>

        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <Skeleton className="h-40" />
            <Skeleton className="h-40" />
          </div>
        ) : (
          <DeliverableViewer
            deliverables={deliverables}
            onDownload={(id, fname) => api.downloadDeliverable(id, fname)}
            onDownloadPdf={(id, fname) => api.downloadDeliverablePdf(id, fname)}
          />
        )}
      </div>
    </AppShell>
  );
}

