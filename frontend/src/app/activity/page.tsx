"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { ActivityLog } from "@/lib/types";
import { ActivityStream } from "@/components/mission/ActivityStream";
import { Card, Skeleton } from "@/components/ui/primitives";

export default function ActivityCenterPage() {
  const { api } = useAuth();
  const [activities, setActivities] = useState<ActivityLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listActivities()
      .then((res) => setActivities(res.activities))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [api]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Activity Center</h1>
          <p className="mt-1 text-sm text-text-muted">
            Audit trail of all agent delegations, tool calls, approvals, and lifecycle transitions.
          </p>
        </div>

        <Card>
          {loading ? (
            <Skeleton className="h-64" />
          ) : (
            <ActivityStream activities={activities} />
          )}
        </Card>
      </div>
    </AppShell>
  );
}

