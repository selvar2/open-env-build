from __future__ import annotations

from typing import Literal

from openenv.core.env_server.types import Action, Observation, State
from pydantic import Field

StageName = Literal["assessment", "coordination", "stabilization", "complete"]
CommandName = Literal["assess", "coordinate", "stabilize"]
SeverityLevel = Literal["sev0", "sev1", "sev2", "sev3"]
ServiceName = Literal[
    "payments-api",
    "auth-service",
    "notifications-gateway",
    "search-indexer",
]
CommanderRole = Literal[
    "sre",
    "backend-lead",
    "database-admin",
    "security-lead",
    "support-ops",
]
CommunicationAction = Literal[
    "open-status-page",
    "send-targeted-customer-update",
    "internal-only-update",
    "premature-all-clear",
]
DiagnosticStep = Literal[
    "inspect_error_rate_dashboard",
    "sample_failing_requests",
    "check_recent_db_migrations",
    "review_authentication_logs",
    "verify_certificate_chain",
    "check_queue_depth",
    "inspect_indexing_pipeline",
    "compare_canary_vs_stable",
    "verify_database_replication",
    "correlate_recent_deployments",
    "page_security_oncall",
    "pause_deployments",
]
MitigationStep = Literal[
    "rollback_latest_release",
    "renew_tls_certificate",
    "fail_over_to_replica",
    "scale_queue_workers",
    "rebuild_search_index",
    "disable_faulty_feature_flag",
    "throttle_non_critical_traffic",
    "pause_background_jobs",
]
RootCauseHypothesis = Literal[
    "bad_database_migration",
    "expired_tls_certificate",
    "runaway_queue_backlog",
    "search_index_corruption",
    "faulty_feature_flag",
    "compromised_api_key",
]
FollowUpAction = Literal[
    "schedule_postmortem",
    "add_canary_release",
    "document_customer_impact",
    "write_runbook",
    "add_certificate_expiry_alert",
    "improve_capacity_model",
    "add_data_integrity_check",
    "tighten_secret_rotation_policy",
]

STAGES: tuple[StageName, ...] = (
    "assessment",
    "coordination",
    "stabilization",
    "complete",
)
COMMANDS: tuple[CommandName, ...] = ("assess", "coordinate", "stabilize")
SEVERITY_LEVELS: tuple[SeverityLevel, ...] = ("sev0", "sev1", "sev2", "sev3")
SERVICES: tuple[ServiceName, ...] = (
    "payments-api",
    "auth-service",
    "notifications-gateway",
    "search-indexer",
)
COMMANDER_ROLES: tuple[CommanderRole, ...] = (
    "sre",
    "backend-lead",
    "database-admin",
    "security-lead",
    "support-ops",
)
COMMUNICATION_ACTIONS: tuple[CommunicationAction, ...] = (
    "open-status-page",
    "send-targeted-customer-update",
    "internal-only-update",
    "premature-all-clear",
)
DIAGNOSTIC_OPTIONS: tuple[DiagnosticStep, ...] = (
    "inspect_error_rate_dashboard",
    "sample_failing_requests",
    "check_recent_db_migrations",
    "review_authentication_logs",
    "verify_certificate_chain",
    "check_queue_depth",
    "inspect_indexing_pipeline",
    "compare_canary_vs_stable",
    "verify_database_replication",
    "correlate_recent_deployments",
    "page_security_oncall",
    "pause_deployments",
)
MITIGATION_OPTIONS: tuple[MitigationStep, ...] = (
    "rollback_latest_release",
    "renew_tls_certificate",
    "fail_over_to_replica",
    "scale_queue_workers",
    "rebuild_search_index",
    "disable_faulty_feature_flag",
    "throttle_non_critical_traffic",
    "pause_background_jobs",
)
ROOT_CAUSE_OPTIONS: tuple[RootCauseHypothesis, ...] = (
    "bad_database_migration",
    "expired_tls_certificate",
    "runaway_queue_backlog",
    "search_index_corruption",
    "faulty_feature_flag",
    "compromised_api_key",
)
FOLLOW_UP_OPTIONS: tuple[FollowUpAction, ...] = (
    "schedule_postmortem",
    "add_canary_release",
    "document_customer_impact",
    "write_runbook",
    "add_certificate_expiry_alert",
    "improve_capacity_model",
    "add_data_integrity_check",
    "tighten_secret_rotation_policy",
)


class IncidentResponseAction(Action):
    """Decision payload for the current incident-management stage."""

    command: CommandName = Field(
        ...,
        description="Stage command: assess, coordinate, or stabilize.",
    )
    severity: SeverityLevel | None = Field(
        default=None,
        description="Assigned incident severity during assessment.",
    )
    suspected_service: ServiceName | None = Field(
        default=None,
        description="Primary service believed to be responsible for the incident.",
    )
    commander_role: CommanderRole | None = Field(
        default=None,
        description="Role selected to coordinate the incident response.",
    )
    communication_action: CommunicationAction | None = Field(
        default=None,
        description="Chosen customer or stakeholder communication action.",
    )
    assessment_steps: list[DiagnosticStep] = Field(
        default_factory=list,
        max_length=4,
        description="Early checks to validate scope, severity, and likely service owner.",
    )
    investigation_focus: list[DiagnosticStep] = Field(
        default_factory=list,
        max_length=4,
        description="Diagnostic actions used while coordinating the incident.",
    )
    mitigation_steps: list[MitigationStep] = Field(
        default_factory=list,
        max_length=4,
        description="Stabilization actions chosen to reduce or eliminate impact.",
    )
    root_cause_hypothesis: RootCauseHypothesis | None = Field(
        default=None,
        description="Most likely underlying fault after stabilization.",
    )
    follow_up_actions: list[FollowUpAction] = Field(
        default_factory=list,
        max_length=4,
        description="Post-incident actions that reduce repeat failures.",
    )


class IncidentResponseObservation(Observation):
    """Typed observation for the incident command center environment."""

    scenario_id: str = Field(..., description="Stable identifier for the active scenario.")
    incident_id: str = Field(..., description="Public identifier for the incident.")
    stage: StageName = Field(..., description="Current response stage.")
    summary: str = Field(..., description="Current situation report.")
    feedback: str = Field(..., description="Outcome summary for the previous decision.")
    customer_impact: str = Field(..., description="User-visible impact description.")
    active_signals: list[str] = Field(
        default_factory=list,
        description="Alerts, logs, and metrics visible to the agent.",
    )
    recent_timeline: list[str] = Field(
        default_factory=list,
        description="Timeline entries revealed so far in the episode.",
    )
    instructions: str = Field(
        ...,
        description="What the agent should do at the current stage.",
    )
    legal_commands: list[CommandName] = Field(
        default_factory=list,
        description="Valid command choices for the current stage.",
    )
    available_severities: list[SeverityLevel] = Field(
        default_factory=list,
        description="Severity labels available during assessment.",
    )
    available_services: list[ServiceName] = Field(
        default_factory=list,
        description="Services available for selection during assessment.",
    )
    available_roles: list[CommanderRole] = Field(
        default_factory=list,
        description="Commander roles available during coordination.",
    )
    available_communications: list[CommunicationAction] = Field(
        default_factory=list,
        description="Communication actions available during coordination.",
    )
    available_diagnostics: list[DiagnosticStep] = Field(
        default_factory=list,
        description="Diagnostic checks the agent may select.",
    )
    available_mitigations: list[MitigationStep] = Field(
        default_factory=list,
        description="Mitigation actions the agent may select.",
    )
    available_root_causes: list[RootCauseHypothesis] = Field(
        default_factory=list,
        description="Root-cause hypotheses available during stabilization.",
    )
    available_follow_ups: list[FollowUpAction] = Field(
        default_factory=list,
        description="Follow-up actions for post-incident hardening.",
    )
    action_history: list[str] = Field(
        default_factory=list,
        description="Human-readable summaries of previous actions.",
    )
    score_breakdown: dict[str, float] = Field(
        default_factory=dict,
        description="Deterministic grader breakdown for completed stages.",
    )
    cumulative_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Average score across completed stages.",
    )
    steps_remaining: int = Field(
        default=0,
        ge=0,
        description="Remaining step budget before the episode terminates.",
    )


class IncidentResponseState(State):
    """Non-hidden environment state accessible through the OpenEnv state API."""

    scenario_id: str = Field(default="", description="Stable identifier for the active scenario.")
    incident_id: str = Field(default="", description="Public incident identifier.")
    active_stage: StageName = Field(
        default="assessment",
        description="Current stage in the response workflow.",
    )
    last_feedback: str = Field(
        default="",
        description="Outcome summary from the most recent decision.",
    )
    cumulative_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Average score across completed stages.",
    )
    score_breakdown: dict[str, float] = Field(
        default_factory=dict,
        description="Accumulated grader scores for completed stages.",
    )
    action_history: list[str] = Field(
        default_factory=list,
        description="Previous actions rendered into short summaries.",
    )
    completed_stages: list[StageName] = Field(
        default_factory=list,
        description="Stages that have already been completed.",
    )
    max_stages: int = Field(
        default=3,
        ge=1,
        description="Number of stages required to complete the episode.",
    )
    max_steps: int = Field(
        default=6,
        ge=1,
        description="Total step budget before the episode is forcibly terminated.",
    )
