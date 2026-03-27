from __future__ import annotations

from fastapi.testclient import TestClient

from incident_command_center import IncidentResponseAction
from incident_command_center.server.app import app
from incident_command_center.server.environment import IncidentCommandCenterEnvironment


def _perfect_assessment() -> IncidentResponseAction:
    return IncidentResponseAction(
        command="assess",
        severity="sev1",
        suspected_service="payments-api",
        assessment_steps=[
            "inspect_error_rate_dashboard",
            "sample_failing_requests",
            "check_recent_db_migrations",
        ],
    )


def _perfect_coordination() -> IncidentResponseAction:
    return IncidentResponseAction(
        command="coordinate",
        commander_role="sre",
        communication_action="open-status-page",
        investigation_focus=[
            "check_recent_db_migrations",
            "verify_database_replication",
            "correlate_recent_deployments",
        ],
    )


def _perfect_stabilization() -> IncidentResponseAction:
    return IncidentResponseAction(
        command="stabilize",
        mitigation_steps=[
            "rollback_latest_release",
            "fail_over_to_replica",
        ],
        root_cause_hypothesis="bad_database_migration",
        follow_up_actions=[
            "schedule_postmortem",
            "add_canary_release",
            "write_runbook",
        ],
    )


def test_environment_reset_is_deterministic_for_seed() -> None:
    env = IncidentCommandCenterEnvironment()
    obs_a = env.reset(seed=0)
    obs_b = env.reset(seed=0)
    assert obs_a.scenario_id == obs_b.scenario_id == "payments-db-migration"
    assert obs_a.stage == "assessment"
    assert obs_a.legal_commands == ["assess"]


def test_environment_can_complete_perfect_episode() -> None:
    env = IncidentCommandCenterEnvironment()
    obs = env.reset(seed=0)
    assert obs.done is False

    obs = env.step(_perfect_assessment())
    assert obs.stage == "coordination"
    assert obs.reward is not None
    assert obs.reward > 0.0

    obs = env.step(_perfect_coordination())
    assert obs.stage == "stabilization"
    assert obs.reward is not None
    assert obs.reward >= 0.6

    obs = env.step(_perfect_stabilization())
    assert obs.done is True
    assert obs.stage == "complete"
    assert obs.reward == 1.0
    assert obs.score_breakdown == {
        "assessment": 1.0,
        "coordination": 1.0,
        "stabilization": 1.0,
    }


def test_invalid_command_records_zero_for_stage() -> None:
    env = IncidentCommandCenterEnvironment()
    env.reset(seed=0)
    obs = env.step(IncidentResponseAction(command="coordinate"))
    assert obs.stage == "coordination"
    assert obs.score_breakdown["assessment"] == 0.0
    assert "Invalid command" in obs.feedback


def test_http_routes_reset_and_schema() -> None:
    client = TestClient(app)

    schema_response = client.get("/schema")
    assert schema_response.status_code == 200
    schema_payload = schema_response.json()
    assert "command" in schema_payload["action"]["properties"]
    assert "scenario_id" in schema_payload["observation"]["properties"]

    reset_response = client.post("/reset", json={"seed": 0})
    assert reset_response.status_code == 200
    reset_payload = reset_response.json()
    assert reset_payload["done"] is False
    assert reset_payload["observation"]["stage"] == "assessment"
    assert reset_payload["observation"]["scenario_id"] == "payments-db-migration"


def test_http_step_endpoint_returns_typed_observation_shape() -> None:
    client = TestClient(app)
    step_response = client.post(
        "/step",
        json={
            "action": {
                "command": "assess",
                "severity": "sev1",
                "suspected_service": "payments-api",
                "assessment_steps": [
                    "inspect_error_rate_dashboard",
                    "sample_failing_requests",
                    "check_recent_db_migrations",
                ],
            }
        },
    )
    assert step_response.status_code == 200
    payload = step_response.json()
    assert payload["done"] is False
    assert payload["reward"] is not None
    assert "feedback" in payload["observation"]
