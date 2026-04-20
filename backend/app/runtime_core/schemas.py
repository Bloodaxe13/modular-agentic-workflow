from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List

from pydantic import BaseModel, Field


class ToolPolicy(BaseModel):
    use_web_search: bool = False
    use_web_browse: bool = False
    allowed_domains: List[str] = Field(default_factory=list)
    external_web_access: bool = True


class AgentNodeSpec(BaseModel):
    name: str
    stage: str
    role: str
    description: str
    prompt_template: str
    tool_policy: ToolPolicy = Field(default_factory=ToolPolicy)
    input_artifacts: List[str] = Field(default_factory=list)
    output_artifacts: List[str] = Field(default_factory=list)
    downstream_candidates: List[str] = Field(default_factory=list)


class ArtifactSpec(BaseModel):
    type: str
    description: str | None = None


class WorkflowRun(BaseModel):
    run_id: str
    workflow_name: str


class ArtifactRecord(BaseModel):
    artifact_id: str
    run_id: str
    node_name: str
    artifact_type: str
    path: str
    status: str = "draft"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TriggerRequest(BaseModel):
    source_node: str
    target_node: str
    reason: str
    required_artifacts: List[str] = Field(default_factory=list)


class NodeExecutionStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    BLOCKED = "blocked"
    WAITING_FOR_DEPENDENCIES = "waiting_for_dependencies"
    FAILED_RETRYABLE = "failed_retryable"
    FAILED_TERMINAL = "failed_terminal"
    COMPLETED = "completed"
    REJECTED_BY_VERIFIER = "rejected_by_verifier"


class ExecutionQueueItem(BaseModel):
    run_id: str
    node_name: str
    status: NodeExecutionStatus = NodeExecutionStatus.READY
    reason: str = "dependency_satisfied"


class NodeExecutionRecord(BaseModel):
    run_id: str
    node_name: str
    status: NodeExecutionStatus = NodeExecutionStatus.PENDING
    reason: str | None = None


class VerificationDecision(str, Enum):
    PASS = "pass"
    REVISE = "revise"
    ESCALATE = "escalate"
    FAIL_TERMINAL = "fail_terminal"


class VerificationReport(BaseModel):
    verifier_name: str
    decision: VerificationDecision
    issues: List[str] = Field(default_factory=list)
    revision_targets: List[str] = Field(default_factory=list)
