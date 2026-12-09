"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  CheckCircle2,
  Plus,
  Rocket,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { Mission } from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  ProgressBar,
  Skeleton,
  statusBadgeVariant,
} from "@/components/ui/primitives";

export default function DashboardPage() {
  const { api, user } = useAuth();
  const [missions, setMissions] = useState<Mission[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .listMissions()
      .then((res) => {
        if (active) setMissions(res.missions);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [api]);

  const activeCount = missions.filter(
    (m) => !["COMPLETED", "FAILED", "CANCELLED"].includes(m.status)
  ).length;
  const completedCount = missions.filter((m) => m.status === "COMPLETED").length;

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">
              Welcome, {user?.displayName || "Commander"}
            </h1>
            <p className="mt-1 text-sm text-text-muted">
              Create and track your missions in one place.
            </p>
          </div>
          <Link href="/missions/new">
            <Button>
              <Plus className="h-4 w-4" />
              New Mission
            </Button>
          </Link>
        </div>

        {/* Simple 3-Card Summary */}
        <div className="grid gap-4 sm:grid-cols-3">
          <Card>
            <div className="flex items-center justify-between text-xs text-text-muted">
              <span>Total Missions</span>
              <Rocket className="h-4 w-4 text-accent-primary" />
            </div>
            <p className="mt-2 text-2xl font-bold">{missions.length}</p>
          </Card>
          <Card>
            <div className="flex items-center justify-between text-xs text-text-muted">
              <span>In Progress</span>
              <Activity className="h-4 w-4 text-accent-secondary" />
            </div>
            <p className="mt-2 text-2xl font-bold">{activeCount}</p>
          </Card>
          <Card>
            <div className="flex items-center justify-between text-xs text-text-muted">
              <span>Completed</span>
              <CheckCircle2 className="h-4 w-4 text-accent-success" />
            </div>
            <p className="mt-2 text-2xl font-bold">{completedCount}</p>
          </Card>
        </div>

        {/* Missions List */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold">Recent Missions</h2>
            <Link href="/history" className="text-xs text-accent-secondary hover:underline">
              View all
            </Link>
          </div>

          {loading ? (
            <div className="space-y-3">
              <Skeleton className="h-24 w-full" />
              <Skeleton className="h-24 w-full" />
            </div>
          ) : missions.length === 0 ? (
            <Card className="py-12 text-center">
              <Rocket className="mx-auto mb-3 h-9 w-9 text-accent-primary/70" />
              <h3 className="text-base font-semibold">No missions yet</h3>
              <p className="mx-auto mt-1 max-w-sm text-xs text-text-muted">
                Start your first mission to generate a complete plan, schedule, and PDF.
              </p>
              <Link href="/missions/new" className="mt-4 inline-block">
                <Button size="sm">Create First Mission</Button>
              </Link>
            </Card>
          ) : (
            <div className="space-y-3">
              {missions.slice(0, showAll ? missions.length : 4).map((m) => (
                <Link key={m.missionId} href={`/missions/${m.missionId}`} className="block">
                  <Card className="transition-colors hover:border-accent-primary/40">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold">{m.title}</h3>
                      <Badge variant={statusBadgeVariant(m.status)}>
                        {m.status.replace(/_/g, " ")}
                      </Badge>
                    </div>
                    <p className="mt-1 line-clamp-1 text-xs text-text-muted">{m.objective}</p>
                    <div className="mt-3 flex items-center gap-3">
                      <ProgressBar value={m.progress} className="flex-1" />
                      <span className="text-xs font-medium text-text-muted">
                        {m.progress}%
                      </span>
                    </div>
                  </Card>
                </Link>
              ))}

              {missions.length > 4 && (
                <div className="flex justify-center pt-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setShowAll((prev) => !prev)}
                  >
                    {showAll ? "Show Less" : `Show More (${missions.length - 4} more)`}
                  </Button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
