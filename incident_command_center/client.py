from __future__ import annotations

from typing import Any

from openenv.core import EnvClient
from openenv.core.client_types import StepResult

from .models import (
    IncidentResponseAction,
    IncidentResponseObservation,
    IncidentResponseState,
)


class IncidentCommandCenterEnv(
    EnvClient[
        IncidentResponseAction,
        IncidentResponseObservation,
        IncidentResponseState,
    ]
):
    """Typed client for the incident command center environment."""

    def _step_payload(self, action: IncidentResponseAction) -> dict[str, Any]:
        return action.model_dump(exclude_none=True)

    def _parse_result(
        self,
        payload: dict[str, Any],
    ) -> StepResult[IncidentResponseObservation]:
        observation = IncidentResponseObservation(
            **payload.get("observation", {}),
            done=payload.get("done", False),
            reward=payload.get("reward"),
        )
        return StepResult(
            observation=observation,
            reward=payload.get("reward"),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: dict[str, Any]) -> IncidentResponseState:
        return IncidentResponseState(**payload)
