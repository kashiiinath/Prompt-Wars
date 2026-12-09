"use client";

import React, { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, Rocket, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import type { Priority } from "@/lib/types";
import { Button, Card, Input, Textarea } from "@/components/ui/primitives";

function NewMissionForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { api } = useAuth();

  const [objective, setObjective] = useState(
    searchParams.get("objective") || ""
  );
  const [title, setTitle] = useState("");
  const [deadline, setDeadline] = useState("");
  const [priority, setPriority] = useState<Priority>("HIGH");
  const [constraints, setConstraints] = useState("");
  const [requireApproval, setRequireApproval] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fillSample = () => {
    setTitle("College Hackathon — 100 Students (7 Days)");
    setObjective("Organize a college hackathon for 100 students within 7 days.");
    setPriority("CRITICAL");
    setConstraints(
      "Must include a 7-day execution plan, event schedule, preparation checklist, and a registration announcement draft."
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (objective.trim().length < 5) {
      setError("Please enter a clear mission objective (at least 5 characters).");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const mission = await api.createMission({
        objective: objective.trim(),
        title: title.trim() || undefined,
        deadline: deadline || undefined,
        priority,
        constraints: constraints.trim() || undefined,
        require_approval_for_sensitive: requireApproval,
      });
      router.push(`/missions/${mission.missionId}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to start mission");
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Launch New Mission</h1>
          <p className="mt-1 text-sm text-text-muted">
            Define your objective in natural language. MISSION COMMANDER will orchestrate the
            entire workflow.
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={fillSample}>
          <Sparkles className="h-4 w-4 text-accent-secondary" />
          Load Hackathon Sample
        </Button>
      </div>

      <Card className="p-6">
        {error && (
          <div className="mb-5 flex items-center gap-2 rounded-xl border border-accent-danger/40 bg-accent-danger/10 p-3 text-xs text-accent-danger">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-text-muted">
              Mission Objective *
            </label>
            <Textarea
              rows={4}
              required
              value={objective}
              onChange={(e) => setObjective(e.target.value)}
              placeholder="e.g., Organize a college hackathon for 100 students within 7 days."
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-text-muted">
                Mission Title (Optional)
              </label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Auto-generated if left blank"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-text-muted">
                Target Deadline (Optional)
              </label>
              <Input
                type="date"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-text-muted">
                Priority
              </label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as Priority)}
                className="w-full rounded-xl border border-border-subtle bg-bg-secondary px-3.5 py-2.5 text-sm text-text-main focus:border-accent-primary focus:outline-none"
              >
                <option value="LOW">LOW</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="HIGH">HIGH</option>
                <option value="CRITICAL">CRITICAL</option>
              </select>
            </div>

            <div className="flex items-end pb-1">
              <label className="flex cursor-pointer items-center gap-2.5 text-sm">
                <input
                  type="checkbox"
                  checked={requireApproval}
                  onChange={(e) => setRequireApproval(e.target.checked)}
                  className="h-4 w-4 rounded border-border-subtle accent-accent-primary"
                />
                <span>Require human approval for sensitive actions</span>
              </label>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-text-muted">
              Additional Constraints (Optional)
            </label>
            <Textarea
              rows={2}
              value={constraints}
              onChange={(e) => setConstraints(e.target.value)}
              placeholder="Budget limits, target audience, required deliverables..."
            />
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button
              type="button"
              variant="ghost"
              onClick={() => router.push("/dashboard")}
            >
              Cancel
            </Button>
            <Button type="submit" size="lg" disabled={submitting}>
              <Rocket className="h-4 w-4" />
              {submitting ? "Deploying Agents..." : "Start Mission"}
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}

export default function NewMissionPage() {
  return (
    <AppShell>
      <Suspense fallback={<div className="p-8 text-sm text-text-muted">Loading...</div>}>
        <NewMissionForm />
      </Suspense>
    </AppShell>
  );
}

