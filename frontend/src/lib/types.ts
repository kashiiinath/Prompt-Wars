export type MissionStatus =
  | "MISSION_CREATED"
  | "UNDERSTANDING"
  | "RESEARCH"
  | "PLANNING"
  | "DELEGATION"
  | "EXECUTION"
  | "VERIFICATION"
  | "COMPLETED"
  | "WAITING_FOR_APPROVAL"
  | "FAILED"
  | "REPLANNING"
  | "CANCELLED"
  | "PAUSED";

export type AgentName =
  | "MISSION_COMMANDER"
  | "ORACLE"
  | "STRATEGIST"
  | "NEXUS"
  | "SENTINEL";

export type AgentStatus = "IDLE" | "RUNNING" | "WAITING" | "COMPLETED" | "FAILED";
export type TaskStatus = "PENDING" | "IN_PROGRESS" | "WAITING_APPROVAL" | "COMPLETED" | "FAILED" | "CANCELLED";
export type Priority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type ApprovalStatus = "PENDING" | "APPROVED" | "REJECTED" | "EDITED";

export interface Mission {
  missionId: string;
  userId: string;
  title: string;
  objective: string;
  status: MissionStatus;
  progress: number;
  priority: Priority;
  deadline?: string | null;
  constraints?: string | null;
  requireApprovalForSensitive: boolean;
  createdAt: string;
  updatedAt: string;
  executionSummary?: string | null;
  finalReport?: string | null;
  errorMessage?: string | null;
  retryCount: number;
  iterationCount: number;
}

export interface MissionTask {
  taskId: string;
  missionId: string;
  userId: string;
  title: string;
  description: string;
  assignedAgent: AgentName;
  status: TaskStatus;
  priority: Priority;
  dependencies: string[];
  estimatedEffort?: string | null;
  toolToUse?: string | null;
  result?: string | null;
  error?: string | null;
  retryCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface AgentRun {
  agentRunId: string;
  missionId: string;
  userId: string;
  agentName: AgentName;
  role: string;
  status: AgentStatus;
  currentTask?: string | null;
  inputSummary?: string | null;
  outputSummary?: string | null;
  errorMessage?: string | null;
  startedAt: string;
  completedAt?: string | null;
}

export interface ActivityLog {
  logId: string;
  missionId: string;
  userId: string;
  agentName: string;
  eventType: string;
  message: string;
  metadata: Record<string, unknown>;
  timestamp: string;
}

export interface ApprovalRequest {
  approvalId: string;
  missionId: string;
  userId: string;
  taskId?: string | null;
  agentName: AgentName;
  actionType: string;
  title: string;
  reason: string;
  proposedContent: string;
  status: ApprovalStatus;
  userNote?: string | null;
  createdAt: string;
  resolvedAt?: string | null;
}

export interface Deliverable {
  deliverableId: string;
  missionId: string;
  userId: string;
  title: string;
  docType: string;
  filename: string;
  content: string;
  createdBy: AgentName;
  createdAt: string;
  updatedAt: string;
}

export interface MissionDetailResponse {
  mission: Mission;
  tasks: MissionTask[];
  agentRuns: AgentRun[];
  activities: ActivityLog[];
  approvals: ApprovalRequest[];
  deliverables: Deliverable[];
}

export interface SystemStatus {
  status: string;
  gemini_configured: boolean;
  gemini_model: string;
  firebase_configured: boolean;
  storage_backend: string;
  dev_auth_enabled: boolean;
  tools_registered: number;
}

