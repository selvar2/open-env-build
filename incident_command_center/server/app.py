from __future__ import annotations

from threading import Lock

import uvicorn
from fastapi import Body
from openenv.core.env_server.http_server import create_app
from openenv.core.env_server.serialization import deserialize_action, serialize_observation
from openenv.core.env_server.types import ResetRequest, ResetResponse, SchemaResponse, StepRequest, StepResponse

from ..models import (
    IncidentResponseAction,
    IncidentResponseObservation,
    IncidentResponseState,
)
from .environment import IncidentCommandCenterEnvironment

_STATEFUL_HTTP_PATHS = {"/reset", "/step", "/state", "/schema"}


def _build_base_app():
    base_app = create_app(
        IncidentCommandCenterEnvironment,
        IncidentResponseAction,
        IncidentResponseObservation,
        env_name="incident_command_center",
        max_concurrent_envs=16,
    )
    base_app.router.routes = [
        route for route in base_app.router.routes if route.path not in _STATEFUL_HTTP_PATHS
    ]
    return base_app


app = _build_base_app()
_http_env = IncidentCommandCenterEnvironment()
_http_env_lock = Lock()


@app.post("/reset", response_model=ResetResponse, tags=["Environment Control"])
async def reset(request: ResetRequest = Body(default_factory=ResetRequest)) -> ResetResponse:
    kwargs = request.model_dump(exclude_unset=True)
    with _http_env_lock:
        observation = _http_env.reset(**kwargs)
    return ResetResponse(**serialize_observation(observation))


@app.post("/step", response_model=StepResponse, tags=["Environment Control"])
async def step(request: StepRequest) -> StepResponse:
    action = deserialize_action(request.action, IncidentResponseAction)
    kwargs = request.model_dump(exclude_unset=True, exclude={"action"})
    with _http_env_lock:
        observation = _http_env.step(action, **kwargs)
    return StepResponse(**serialize_observation(observation))


@app.get("/state", response_model=IncidentResponseState, tags=["State Management"])
async def state() -> IncidentResponseState:
    with _http_env_lock:
        return _http_env.state.model_copy(deep=True)


@app.get("/schema", response_model=SchemaResponse, tags=["Schema"])
async def schema() -> SchemaResponse:
    return SchemaResponse(
        action=IncidentResponseAction.model_json_schema(),
        observation=IncidentResponseObservation.model_json_schema(),
        state=IncidentResponseState.model_json_schema(),
    )


def main(host: str = "0.0.0.0", port: int = 8000) -> None:
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
