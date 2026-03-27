from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .models import (
    CommanderRole,
    CommunicationAction,
    DiagnosticStep,
    FollowUpAction,
    MitigationStep,
    RootCauseHypothesis,
    ServiceName,
    SeverityLevel,
    StageName,
)


@dataclass(frozen=True)
class AssessmentPlan:
    severity: SeverityLevel
    service: ServiceName
    required_steps: tuple[DiagnosticStep, ...]
    helpful_steps: tuple[DiagnosticStep, ...] = ()


@dataclass(frozen=True)
class CoordinationPlan:
    commander_role: CommanderRole
    acceptable_roles: tuple[CommanderRole, ...]
    communication_action: CommunicationAction
    acceptable_communications: tuple[CommunicationAction, ...]
    investigation_focus: tuple[DiagnosticStep, ...]
    helpful_focus: tuple[DiagnosticStep, ...] = ()


@dataclass(frozen=True)
class StabilizationPlan:
    mitigations: tuple[MitigationStep, ...]
    helpful_mitigations: tuple[MitigationStep, ...]
    root_cause: RootCauseHypothesis
    follow_ups: tuple[FollowUpAction, ...]
    helpful_follow_ups: tuple[FollowUpAction, ...] = ()


@dataclass(frozen=True)
class IncidentScenario:
    scenario_id: str
    incident_id: str
    title: str
    customer_impact: str
    stage_summaries: Mapping[StageName, str]
    stage_instructions: Mapping[StageName, str]
    stage_signals: Mapping[StageName, tuple[str, ...]]
    stage_timeline: Mapping[StageName, tuple[str, ...]]
    assessment: AssessmentPlan
    coordination: CoordinationPlan
    stabilization: StabilizationPlan
    completion_note: str


SCENARIOS: tuple[IncidentScenario, ...] = (
    IncidentScenario(
        scenario_id="payments-db-migration",
        incident_id="INC-2407",
        title="Checkout failures after a database migration",
        customer_impact=(
            "Card payments intermittently fail with HTTP 500 responses and "
            "merchant dashboards show repeated retry attempts."
        ),
        stage_summaries={
            "assessment": (
                "Checkout error rate surged minutes after a billing schema rollout. "
                "Replication lag is rising and customers cannot consistently finish payment."
            ),
            "coordination": (
                "The blast radius is confirmed across production checkout paths. "
                "Leadership needs a commander, external communication, and the next focused checks."
            ),
            "stabilization": (
                "Database rollback, replica promotion, and traffic controls are available. "
                "Choose the safest actions to restore checkout quickly without losing data."
            ),
            "complete": (
                "Checkout has been stabilized. Review the final score and reset for another incident."
            ),
        },
        stage_instructions={
            "assessment": (
                "Classify the incident severity, identify the most likely affected service, "
                "and pick the highest-value diagnostics."
            ),
            "coordination": (
                "Appoint the most appropriate incident commander, choose the right customer "
                "communication path, and prioritize investigation focus."
            ),
            "stabilization": (
                "Select mitigations, identify the likely root cause, and capture follow-up "
                "actions that would prevent a repeat outage."
            ),
            "complete": "Episode complete. Call reset() to start a new scenario.",
        },
        stage_signals={
            "assessment": (
                "PagerDuty: payments-api 5xx rate above 32%.",
                "Database: replica lag exceeded 90 seconds on the billing cluster.",
                "Deployments: billing-db-migration finished 8 minutes before the spike.",
            ),
            "coordination": (
                "Support: merchants report checkout failures in three regions.",
                "Synthetics: card authorization flow failing at the write step.",
                "Canary: staging reproduces the issue only with the latest schema version.",
            ),
            "stabilization": (
                "Rollback plan has been validated in staging.",
                "Replica integrity checks are passing on the previous schema version.",
                "Background reconciliation jobs are increasing write pressure.",
            ),
            "complete": (),
        },
        stage_timeline={
            "assessment": (
                "17:02 UTC - checkout latency doubled.",
                "17:05 UTC - billing-db-migration deployed to the primary cluster.",
            ),
            "coordination": (
                "17:11 UTC - merchant support tickets accelerated sharply.",
                "17:14 UTC - database lag exceeded the alert threshold in all regions.",
            ),
            "stabilization": (
                "17:18 UTC - rollback tested successfully on a staging clone.",
                "17:20 UTC - read replica marked healthy enough for controlled promotion.",
            ),
            "complete": (),
        },
        assessment=AssessmentPlan(
            severity="sev1",
            service="payments-api",
            required_steps=(
                "inspect_error_rate_dashboard",
                "sample_failing_requests",
                "check_recent_db_migrations",
            ),
            helpful_steps=(
                "correlate_recent_deployments",
                "verify_database_replication",
            ),
        ),
        coordination=CoordinationPlan(
            commander_role="sre",
            acceptable_roles=("database-admin",),
            communication_action="open-status-page",
            acceptable_communications=("send-targeted-customer-update",),
            investigation_focus=(
                "check_recent_db_migrations",
                "verify_database_replication",
                "correlate_recent_deployments",
            ),
            helpful_focus=(
                "pause_deployments",
                "sample_failing_requests",
            ),
        ),
        stabilization=StabilizationPlan(
            mitigations=(
                "rollback_latest_release",
                "fail_over_to_replica",
            ),
            helpful_mitigations=(
                "pause_background_jobs",
                "throttle_non_critical_traffic",
            ),
            root_cause="bad_database_migration",
            follow_ups=(
                "schedule_postmortem",
                "add_canary_release",
                "write_runbook",
            ),
            helpful_follow_ups=(
                "document_customer_impact",
                "improve_capacity_model",
            ),
        ),
        completion_note=(
            "Checkout recovered after the schema rollback and replica promotion were executed in a "
            "controlled sequence."
        ),
    ),
    IncidentScenario(
        scenario_id="auth-expired-certificate",
        incident_id="INC-2415",
        title="Authentication outage caused by an expired TLS certificate",
        customer_impact=(
            "Users cannot sign in, token refresh fails on mobile clients, and the admin console "
            "returns TLS handshake errors."
        ),
        stage_summaries={
            "assessment": (
                "Authentication traffic is failing before application logic executes. "
                "The dominant symptom is a TLS handshake failure across login and token refresh."
            ),
            "coordination": (
                "The outage is broad and customer-visible. Assign the right incident lead, "
                "decide how to communicate externally, and narrow the investigation."
            ),
            "stabilization": (
                "Certificate renewal paths are available, but the response must avoid introducing "
                "new trust issues while restoring authentication quickly."
            ),
            "complete": (
                "Authentication is healthy again. Review the deterministic grading output and reset."
            ),
        },
        stage_instructions={
            "assessment": (
                "Determine severity, identify the affected service, and choose the diagnostics that "
                "prove whether the failure is infrastructure or application related."
            ),
            "coordination": (
                "Select the best incident commander, the safest customer communication action, "
                "and the most relevant investigation focus."
            ),
            "stabilization": (
                "Choose the mitigation path, commit to the most likely root cause, and record "
                "the highest-value post-incident improvements."
            ),
            "complete": "Episode complete. Call reset() for a fresh incident.",
        },
        stage_signals={
            "assessment": (
                "Login API: TLS handshake failures exceed 85% of requests.",
                "Synthetic tests: token refresh fails before app-level routing.",
                "No recent code deploys touched authentication handlers.",
            ),
            "coordination": (
                "Support: global sign-in outage reported by enterprise customers.",
                "Security telemetry: certificate chain validation failed at the edge.",
                "On-call notes: previous certificate rotation was postponed last week.",
            ),
            "stabilization": (
                "Certificate authority is reachable and renewal credentials are valid.",
                "Fallback certificates are available in the secure secret store.",
                "Traffic throttling can reduce retry storms during rollout.",
            ),
            "complete": (),
        },
        stage_timeline={
            "assessment": (
                "08:41 UTC - login availability alert fired in all regions.",
                "08:43 UTC - mobile token refresh error rate passed 90%.",
            ),
            "coordination": (
                "08:47 UTC - enterprise customers report admin-console lockout.",
                "08:49 UTC - edge proxy logs show certificate validation errors.",
            ),
            "stabilization": (
                "08:54 UTC - renewal pipeline dry-run completed successfully.",
                "08:56 UTC - staged certificate rollout verified in the smallest region.",
            ),
            "complete": (),
        },
        assessment=AssessmentPlan(
            severity="sev1",
            service="auth-service",
            required_steps=(
                "inspect_error_rate_dashboard",
                "review_authentication_logs",
                "verify_certificate_chain",
            ),
            helpful_steps=(
                "sample_failing_requests",
                "page_security_oncall",
            ),
        ),
        coordination=CoordinationPlan(
            commander_role="security-lead",
            acceptable_roles=("sre",),
            communication_action="open-status-page",
            acceptable_communications=("send-targeted-customer-update",),
            investigation_focus=(
                "verify_certificate_chain",
                "review_authentication_logs",
                "page_security_oncall",
            ),
            helpful_focus=(
                "inspect_error_rate_dashboard",
                "sample_failing_requests",
            ),
        ),
        stabilization=StabilizationPlan(
            mitigations=("renew_tls_certificate",),
            helpful_mitigations=("throttle_non_critical_traffic",),
            root_cause="expired_tls_certificate",
            follow_ups=(
                "add_certificate_expiry_alert",
                "write_runbook",
                "schedule_postmortem",
            ),
            helpful_follow_ups=(
                "tighten_secret_rotation_policy",
                "document_customer_impact",
            ),
        ),
        completion_note=(
            "Authentication recovered after a controlled certificate renewal and edge rollout."
        ),
    ),
    IncidentScenario(
        scenario_id="search-flag-corruption",
        incident_id="INC-2422",
        title="Search degradation after a relevancy flag corrupted index writes",
        customer_impact=(
            "New catalog items are missing from search and some shoppers see empty or stale "
            "result sets during product discovery."
        ),
        stage_summaries={
            "assessment": (
                "Search freshness dropped sharply after a new relevancy flag rollout. "
                "Indexer errors increased and newly published products are not searchable."
            ),
            "coordination": (
                "The issue is high-visibility but not a full checkout outage. "
                "Pick the right leader, communication mode, and investigation focus."
            ),
            "stabilization": (
                "The team can rebuild indexes and disable the new flag, but the response should "
                "balance recovery time against unnecessary operational churn."
            ),
            "complete": (
                "Search quality has been restored. Review the score and reset for another run."
            ),
        },
        stage_instructions={
            "assessment": (
                "Estimate the correct severity, identify the affected service, and choose the "
                "most useful diagnostics for the indexing failure."
            ),
            "coordination": (
                "Name the best commander, select the right communication action for affected "
                "stakeholders, and focus the investigation."
            ),
            "stabilization": (
                "Choose mitigation steps, state the most likely root cause, and capture the "
                "follow-up actions that would harden the release path."
            ),
            "complete": "Episode complete. Reset the environment to continue.",
        },
        stage_signals={
            "assessment": (
                "Search freshness SLI dropped from 98% to 61% after a feature flag rollout.",
                "Indexer workers report shard write validation failures.",
                "Stable canary still serves correct search results.",
            ),
            "coordination": (
                "Merchandising teams report newly launched products missing from search.",
                "The latest feature flag changed document-routing logic for index writes.",
                "Traffic and checkout conversion remain within normal range.",
            ),
            "stabilization": (
                "A full reindex can run in parallel with live traffic.",
                "Flag rollback is reversible and can be scoped by shard.",
                "Background indexing jobs are safe to pause during recovery.",
            ),
            "complete": (),
        },
        stage_timeline={
            "assessment": (
                "12:03 UTC - freshness alert triggered for new-product search.",
                "12:06 UTC - relevancy-routing flag enabled globally.",
            ),
            "coordination": (
                "12:11 UTC - canary cluster confirmed healthy on the previous flag state.",
                "12:14 UTC - product-launch team escalated missing discovery traffic.",
            ),
            "stabilization": (
                "12:18 UTC - shard rollback verified in one region.",
                "12:21 UTC - reindex estimate reduced to 14 minutes with paused background jobs.",
            ),
            "complete": (),
        },
        assessment=AssessmentPlan(
            severity="sev2",
            service="search-indexer",
            required_steps=(
                "inspect_error_rate_dashboard",
                "inspect_indexing_pipeline",
                "compare_canary_vs_stable",
            ),
            helpful_steps=(
                "sample_failing_requests",
                "correlate_recent_deployments",
            ),
        ),
        coordination=CoordinationPlan(
            commander_role="backend-lead",
            acceptable_roles=("sre",),
            communication_action="send-targeted-customer-update",
            acceptable_communications=("internal-only-update",),
            investigation_focus=(
                "inspect_indexing_pipeline",
                "compare_canary_vs_stable",
                "correlate_recent_deployments",
            ),
            helpful_focus=(
                "pause_deployments",
                "sample_failing_requests",
            ),
        ),
        stabilization=StabilizationPlan(
            mitigations=(
                "rebuild_search_index",
                "disable_faulty_feature_flag",
            ),
            helpful_mitigations=("pause_background_jobs",),
            root_cause="faulty_feature_flag",
            follow_ups=(
                "add_data_integrity_check",
                "add_canary_release",
                "schedule_postmortem",
            ),
            helpful_follow_ups=(
                "write_runbook",
                "document_customer_impact",
            ),
        ),
        completion_note=(
            "Search freshness recovered after disabling the rollout and rebuilding the affected indexes."
        ),
    ),
)

SCENARIO_INDEX = {scenario.scenario_id: scenario for scenario in SCENARIOS}


def pick_scenario(
    *,
    seed: int | None = None,
    scenario_id: str | None = None,
) -> IncidentScenario:
    if scenario_id is not None:
        try:
            return SCENARIO_INDEX[scenario_id]
        except KeyError as exc:  # pragma: no cover - tiny guard
            valid_ids = ", ".join(sorted(SCENARIO_INDEX))
            raise ValueError(
                f"Unknown scenario_id={scenario_id!r}. Valid options: {valid_ids}."
            ) from exc

    if seed is None:
        return SCENARIOS[0]

    return SCENARIOS[seed % len(SCENARIOS)]
