import type {
  ActivityLog,
  AgentRun,
  Deliverable,
  Mission,
  MissionDetailResponse,
  Priority,
  SystemStatus,
} from "./types";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080").replace(/\/+$/, "");

export class ApiClient {
  private getToken: () => Promise<string | null>;

  constructor(getToken: () => Promise<string | null>) {
    this.getToken = getToken;
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const token = await this.getToken();
    const headers = new Headers(init.headers);
    headers.set("Content-Type", "application/json");
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
    });

    if (!res.ok) {
      let msg = `Request failed (${res.status})`;
      try {
        const body = await res.json();
        if (body.detail) msg = body.detail;
      } catch {
        // ignore
      }
      throw new Error(msg);
    }

    return res.json() as Promise<T>;
  }

  getSystemStatus(): Promise<SystemStatus> {
    return this.request<SystemStatus>("/api/v1/system/status");
  }

  listMissions(): Promise<{ missions: Mission[] }> {
    return this.request<{ missions: Mission[] }>("/api/v1/missions");
  }

  createMission(payload: {
    objective: string;
    title?: string;
    deadline?: string;
    priority: Priority;
    constraints?: string;
    require_approval_for_sensitive: boolean;
  }): Promise<Mission> {
    return this.request<Mission>("/api/v1/missions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  getMissionDetail(missionId: string): Promise<MissionDetailResponse> {
    return this.request<MissionDetailResponse>(`/api/v1/missions/${missionId}`);
  }

  deleteMission(missionId: string): Promise<{ deleted: boolean }> {
    return this.request<{ deleted: boolean }>(`/api/v1/missions/${missionId}`, {
      method: "DELETE",
    });
  }

  pauseMission(missionId: string): Promise<Mission> {
    return this.request<Mission>(`/api/v1/missions/${missionId}/pause`, { method: "POST" });
  }

  resumeMission(missionId: string): Promise<Mission> {
    return this.request<Mission>(`/api/v1/missions/${missionId}/resume`, { method: "POST" });
  }

  cancelMission(missionId: string): Promise<Mission> {
    return this.request<Mission>(`/api/v1/missions/${missionId}/cancel`, { method: "POST" });
  }

  retryTask(missionId: string, taskId: string): Promise<unknown> {
    return this.request(`/api/v1/missions/${missionId}/tasks/${taskId}/retry`, {
      method: "POST",
    });
  }

  decideApproval(
    approvalId: string,
    payload: { decision: "APPROVE" | "REJECT" | "EDIT"; editedContent?: string; note?: string }
  ): Promise<unknown> {
    return this.request(`/api/v1/approvals/${approvalId}/decide`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  listAgentRuns(missionId?: string): Promise<{ agentRuns: AgentRun[] }> {
    const q = missionId ? `?mission_id=${encodeURIComponent(missionId)}` : "";
    return this.request<{ agentRuns: AgentRun[] }>(`/api/v1/agents/runs${q}`);
  }

  listActivities(missionId?: string): Promise<{ activities: ActivityLog[] }> {
    const q = missionId ? `?mission_id=${encodeURIComponent(missionId)}` : "";
    return this.request<{ activities: ActivityLog[] }>(`/api/v1/activities${q}`);
  }

  listDeliverables(missionId?: string): Promise<{ deliverables: Deliverable[] }> {
    const q = missionId ? `?mission_id=${encodeURIComponent(missionId)}` : "";
    return this.request<{ deliverables: Deliverable[] }>(`/api/v1/deliverables${q}`);
  }

  async downloadDeliverable(deliverableId: string, filename: string): Promise<void> {
    return this._downloadBlob(`/api/v1/deliverables/${deliverableId}/download`, filename);
  }

  async downloadDeliverablePdf(deliverableId: string, filename: string): Promise<void> {
    const pdfName = filename.replace(/\.[^/.]+$/, "") + ".pdf";
    return this._downloadBlob(`/api/v1/deliverables/${deliverableId}/download-pdf`, pdfName);
  }

  async downloadMissionPdf(missionId: string, title: string): Promise<void> {
    const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50) || "mission";
    return this._downloadBlob(`/api/v1/missions/${missionId}/export-pdf`, `${slug}-plan.pdf`);
  }

  private async _downloadBlob(path: string, filename: string): Promise<void> {
    const token = await this.getToken();
    const headers: Record<string, string> = {};
    if (token) headers.Authorization = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}${path}`, {
      headers,
    });
    if (!res.ok) throw new Error("Failed to download file");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  getStreamUrl(missionId: string, token: string | null): string {
    const q = token ? `?token=${encodeURIComponent(token)}` : "";
    return `${API_BASE}/api/v1/missions/${missionId}/stream${q}`;
  }
}

