---
title: Incident Command Center Environment
emoji: 🚨
colorFrom: red
colorTo: orange
sdk: docker
pinned: false
app_port: 8000
base_path: /web
tags:
  - openenv
  - rl
  - incident-response
  - reliability
---

# Incident Command Center

Incident Command Center is a production-oriented OpenEnv environment for training and evaluating
agents on multi-step incident response. Each episode simulates a real operational failure such as:

- checkout failures after a bad database migration
- global authentication outages caused by expired TLS certificates
- search freshness degradation after a faulty feature-flag rollout

The environment is intentionally deterministic, typed, and staged so it aligns with the OpenEnv
competition requirements:

- `reset()`, `step()`, and `state()` APIs
- typed action, observation, and state models
- dense reward shaping with a `0.0-1.0` cumulative score
- deterministic grading across assessment, coordination, and stabilization
- Docker and Hugging Face / OpenEnv deployment support

## Why this is a real-world environment

This is not a toy game. The agent must act like an incident commander:

1. **Assessment**  
   Classify severity, identify the affected service, and choose diagnostics.
2. **Coordination**  
   Appoint the right incident lead, choose the communication strategy, and focus investigation.
3. **Stabilization**  
   Pick mitigations, identify root cause, and record follow-up actions.

Each stage is graded independently, then aggregated into a cumulative reward.

## Environment API

### Action

`IncidentResponseAction` contains a stage command plus structured decisions:

- `command`: `assess | coordinate | stabilize`
- `severity`
- `suspected_service`
- `commander_role`
- `communication_action`
- `assessment_steps`
- `investigation_focus`
- `mitigation_steps`
- `root_cause_hypothesis`
- `follow_up_actions`

### Observation

`IncidentResponseObservation` includes:

- current `stage`
- incident and scenario IDs
- summary and customer impact
- live signals and timeline events
- legal commands and available choices
- feedback from the previous action
- score breakdown and cumulative score
- remaining step budget

### State

`IncidentResponseState` exposes:

- `step_count`
- active stage
- completed stages
- score breakdown
- cumulative score
- action history

## Reward shaping

The environment computes a deterministic score for each stage:

- **Assessment**
  - severity classification
  - impacted service selection
  - diagnostic coverage
- **Coordination**
  - commander choice
  - communication choice
  - investigation focus
- **Stabilization**
  - mitigation set
  - root-cause hypothesis
  - follow-up actions

The episode reward is the average of all completed stage scores, normalized to `0.0-1.0`.

## Scenario catalog

Current deterministic scenarios:

1. `payments-db-migration`
2. `auth-expired-certificate`
3. `search-flag-corruption`

`reset(seed=...)` selects a scenario deterministically. You can also force a scenario via
`reset(scenario_id="...")`.

## Quick start

### Install

```bash
python3 -m pip install -e ".[dev]"
```

### Run tests

```bash
pytest
```

### Start the server locally

```bash
python3 -m pip install uv
uv run server
```

Or with uvicorn:

```bash
uvicorn server.app:app --host 0.0.0.0 --port 8000 --reload
```

### Use the typed client

```python
from incident_command_center import IncidentResponseAction, IncidentResponseEnv

with IncidentResponseEnv(base_url="http://localhost:8000").sync() as env:
    result = env.reset(seed=0)
    print(result.observation.stage)

    result = env.step(
        IncidentResponseAction(
            command="assess",
            severity="sev1",
            suspected_service="payments-api",
            assessment_steps=[
                "inspect_error_rate_dashboard",
                "sample_failing_requests",
                "check_recent_db_migrations",
            ],
        )
    )
    print(result.reward, result.observation.feedback)
```

## OpenEnv validation and deployment

### Validate

```bash
openenv validate .
```

### Run with OpenEnv

```bash
openenv serve .
```

### Build Docker image

```bash
docker build -t incident-command-center-env:latest -f server/Dockerfile .
```

### Push to Hugging Face Spaces

```bash
openenv push --repo-id <your-namespace>/incident-command-center
```

## Project structure

```text
.
├── incident_command_center/
│   ├── __init__.py
│   ├── client.py
│   ├── models.py
│   ├── scenarios.py
│   └── server/
│       ├── __init__.py
│       ├── app.py
│       └── environment.py
├── server/
│   ├── __init__.py
│   ├── app.py
│   ├── incident_command_center_environment.py
│   └── Dockerfile
├── tests/
├── openenv.yaml
└── pyproject.toml
```

## Next iteration ideas

- add more enterprise incident scenarios
- expose a grader report endpoint for offline evaluation
- add a lightweight `/web` incident dashboard with richer operator context
- create trajectory-level benchmark scripts for RL training
