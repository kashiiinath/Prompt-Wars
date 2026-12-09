from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MissionStatus(str, Enum):
    MISSION_CREATED = "MISSION_CREATED"
    UNDERSTANDING = "UNDERSTANDING"
    RESEARCH = "RESEARCH"
    PLANNING = "PLANNING"
    DELEGATION = "DELEGATION"
    EXECUTION = "EXECUTION"
    VERIFICATION = "VERIFICATION"
    COMPLETED = "COMPLETED"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    FAILED = "FAILED"
    REPLANNING = "REPLANNING"
    CANCELLED = "CANCELLED"
    PAUSED = "PAUSED"


class AgentName(str, Enum):
    MISSION_COMMANDER = "MISSION_COMMANDER"
    ORACLE = "ORACLE"
    STRATEGIST = "STRATEGIST"
    NEXUS = "NEXUS"
    SENTINEL = "SENTINEL"


class AgentStatus(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    WAITING = "WAITING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Priority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ApprovalStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EDITED = "EDITED"


class MissionCreateRequest(BaseModel):
    objective: str = Field(..., min_length=5, max_length=4000)
    title: str | None = Field(default=None, max_length=200)
    deadline: str | None = None
    priority: Priority = Priority.HIGH
    constraints: str | None = Field(default=None, max_length=2000)
    require_approval_for_sensitive: bool = True


class Mission(BaseModel):
    missionId: str
    userId: str
    title: str
    objective: str
    status: MissionStatus = MissionStatus.MISSION_CREATED
    progress: int = 0
    priority: Priority = Priority.HIGH
    deadline: str | None = None
    constraints: str | None = None
    requireApprovalForSensitive: bool = True
    createdAt: str = Field(default_factory=utc_now)
    updatedAt: str = Field(default_factory=utc_now)
    executionSummary: str | None = None
    finalReport: str | None = None
    errorMessage: str | None = None
    retryCount: int = 0
    iterationCount: int = 0


class MissionTask(BaseModel):
    taskId: str
    missionId: str
    userId: str
    title: str
    description: str
    assignedAgent: AgentName
    status: TaskStatus = TaskStatus.PENDING
    priority: Priority = Priority.MEDIUM
    dependencies: list[str] = Field(default_factory=list)
    estimatedEffort: str | None = None
    toolToUse: str | None = None
    result: str | None = None
    error: str | None = None
    retryCount: int = 0
    createdAt: str = Field(default_factory=utc_now)
    updatedAt: str = Field(default_factory=utc_now)


class AgentRun(BaseModel):
    agentRunId: str
    missionId: str
    userId: str
    agentName: AgentName
    role: str
    status: AgentStatus = AgentStatus.IDLE
    currentTask: str | None = None
    inputSummary: str | None = None
    outputSummary: str | None = None
    errorMessage: str | None = None
    startedAt: str = Field(default_factory=utc_now)
    completedAt: str | None = None


class ActivityLog(BaseModel):
    logId: str
    missionId: str
    userId: str
    agentName: str
    eventType: Literal[
        "LIFECYCLE",
        "AGENT_START",
        "AGENT_COMPLETE",
        "AGENT_ERROR",
        "TOOL_CALL",
        "TOOL_RESULT",
        "APPROVAL_REQUIRED",
        "APPROVAL_RESOLVED",
        "REPLAN",
        "SYSTEM",
    ]
    message: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=utc_now)


class ApprovalRequest(BaseModel):
    approvalId: str
    missionId: str
    userId: str
    taskId: str | None = None
    agentName: AgentName
    actionType: str
    title: str
    reason: str
    proposedContent: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    userNote: str | None = None
    createdAt: str = Field(default_factory=utc_now)
    resolvedAt: str | None = None


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["APPROVE", "REJECT", "EDIT"]
    editedContent: str | None = None
    note: str | None = None


class Deliverable(BaseModel):
    deliverableId: str
    missionId: str
    userId: str
    title: str
    docType: str
    filename: str
    content: str
    createdBy: AgentName = AgentName.NEXUS
    createdAt: str = Field(default_factory=utc_now)
    updatedAt: str = Field(default_factory=utc_now)


class PlannedSubtask(BaseModel):
    key: str
    title: str
    description: str
    assignedAgent: AgentName
    priority: Priority = Priority.MEDIUM
    dependencies: list[str] = Field(default_factory=list)
    estimatedEffort: str = "1h"
    toolToUse: str | None = None
    requiresApproval: bool = False


class StrategistPlan(BaseModel):
    missionTitle: str
    strategySummary: str
    subtasks: list[PlannedSubtask]


class SentinelVerification(BaseModel):
    approved: bool
    completenessScore: int = Field(ge=0, le=100)
    findings: list[str] = Field(default_factory=list)
    missingItems: list[str] = Field(default_factory=list)
    recommendedAction: Literal["COMPLETE", "RETRY_TASKS", "REPLAN"] = "COMPLETE"
    summary: str

