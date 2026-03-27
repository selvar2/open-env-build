from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
from uuid import uuid4

from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import EnvironmentMetadata
from openenv.core.rubrics import Rubric

from ..models import (
    COMMANDER_ROLES,
    COMMUNICATION_ACTIONS,
    DIAGNOSTIC_OPTIONS,
    FOLLOW_UP_OPTIONS,
    MITIGATION_OPTIONS,
    ROOT_CAUSE_OPTIONS,
    SEVERITY_LEVELS,
    SERVICES,
    CommandName,
    IncidentResponseAction,
    IncidentResponseObservation,
    IncidentResponseState,
    StageName,
)
from ..scenarios import IncidentScenario, pick_scenario


@dataclass(frozen=True)
class StageEvaluation:
    stage: StageName
    score: float
    feedback: str
    details: dict[str, float]


def _unique_preserving_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            ordered.append(value)
    return ordered


class IncidentResponseRubric(Rubric):
    """Deterministic final-score rubric based on cumulative stage quality."""

    def forward(self, action: IncidentResponseAction, observation: IncidentResponseObservation) -> float:
        return float(observation.cumulative_score)


class IncidentCommandCenterEnvironment(
    Environment[
        IncidentResponseAction,
        IncidentResponseObservation,
        IncidentResponseState,
    ]
):
    """Production incident-response simulator for OpenEnv."""

    SUPPORTS_CONCURRENT_SESSIONS = True
    MAX_STEPS = 6
    STAGE_SEQUENCE: tuple[StageName, ...] = (
        "assessment",
        "coordination",
        "stabilization",
    )
    COMMAND_BY_STAGE: dict[StageName, CommandName] = {
        "assessment": "assess",
        "coordination": "coordinate",
        "stabilization": "stabilize",
    }

    def __init__(self) -> None:
        super().__init__(rubric=IncidentResponseRubric())
        self._scenario: IncidentScenario | None = None
        self._current_stage: StageName = "assessment"
        self._feedback = ""
        self._state = IncidentResponseState(max_steps=self.MAX_STEPS)

    def reset(
        self,
        seed: int | None = None,
        episode_id: str | None = None,
        **kwargs,
    ) -> IncidentResponseObservation:
        self._reset_rubric()
        scenario_id = kwargs.get("scenario_id")
        self._scenario = pick_scenario(seed=seed, scenario_id=scenario_id)
        self._current_stage = "assessment"
        self._feedback = (
            f"New incident opened: {self._scenario.title}. Start with assessment."
        )
        self._state = IncidentResponseState(
            episode_id=episode_id or str(uuid4()),
            step_count=0,
            scenario_id=self._scenario.scenario_id,
            incident_id=self._scenario.incident_id,
            active_stage=self._current_stage,
            last_feedback=self._feedback,
            cumulative_score=0.0,
            score_breakdown={},
            action_history=[],
            completed_stages=[],
            max_stages=len(self.STAGE_SEQUENCE),
            max_steps=self.MAX_STEPS,
        )
        return self._build_observation(done=False, reward=None)

    def step(
        self,
        action: IncidentResponseAction,
        timeout_s: float | None = None,
        **kwargs,
    ) -> IncidentResponseObservation:
        del timeout_s, kwargs
        scenario = self._require_scenario()

        if self._current_stage == "complete":
            self._feedback = "Episode already complete. Call reset() to start again."
            return self._build_observation(
                done=True,
                reward=self._state.cumulative_score,
            )

        self._state.step_count += 1
        stage = self._current_stage
        expected_command = self.COMMAND_BY_STAGE[stage]

        if action.command != expected_command:
            score = 0.0
            self._feedback = (
                f"Invalid command for {stage}: expected '{expected_command}' but received '{action.command}'."
            )
            self._record_stage_result(
                stage=stage,
                score=score,
                summary=f"{stage}: invalid command {action.command}",
            )
            self._advance_stage_or_terminate(force_terminal=self._state.step_count >= self.MAX_STEPS)
            observation = self._build_observation(done=self._is_done(), reward=None)
            observation.reward = round(float(self._apply_rubric(action, observation)), 3)
            return observation

        evaluation = self._evaluate_stage(stage, action, scenario)
        self._feedback = evaluation.feedback
        self._record_stage_result(
            stage=stage,
            score=evaluation.score,
            summary=f"{stage}: {evaluation.feedback}",
        )

        self._advance_stage_or_terminate(force_terminal=self._state.step_count >= self.MAX_STEPS)
        observation = self._build_observation(done=self._is_done(), reward=None)
        observation.reward = round(float(self._apply_rubric(action, observation)), 3)
        return observation

    @property
    def state(self) -> IncidentResponseState:
        return self._state

    def get_metadata(self) -> EnvironmentMetadata:
        return EnvironmentMetadata(
            name="incident-command-center",
            description=(
                "A deterministic production incident-response simulator for training "
                "agents to classify, coordinate, and mitigate live service incidents."
            ),
            version="0.1.0",
        )

    def _require_scenario(self) -> IncidentScenario:
        if self._scenario is None:  # pragma: no cover - defensive guard
            raise RuntimeError("Environment is not initialised. Call reset() before step().")
        return self._scenario

    def _evaluate_stage(
        self,
        stage: StageName,
        action: IncidentResponseAction,
        scenario: IncidentScenario,
    ) -> StageEvaluation:
        if stage == "assessment":
            return self._score_assessment(action, scenario)
        if stage == "coordination":
            return self._score_coordination(action, scenario)
        if stage == "stabilization":
            return self._score_stabilization(action, scenario)
        raise RuntimeError(f"Unsupported stage: {stage}")  # pragma: no cover

    def _score_assessment(
        self,
        action: IncidentResponseAction,
        scenario: IncidentScenario,
    ) -> StageEvaluation:
        plan = scenario.assessment
        diagnostics = _unique_preserving_order(action.assessment_steps)
        details = {
            "severity": 1.0 if action.severity == plan.severity else 0.0,
            "service": 1.0 if action.suspected_service == plan.service else 0.0,
            "diagnostics": self._score_selected_steps(
                selected=diagnostics,
                required=plan.required_steps,
                helpful=plan.helpful_steps,
            ),
        }
        score = self._weighted_score(
            details,
            weights={"severity": 0.3, "service": 0.3, "diagnostics": 0.4},
        )
        feedback = self._compose_feedback(
            stage="assessment",
            score=score,
            highlights=[
                self._match_feedback("severity", action.severity, plan.severity),
                self._match_feedback("service", action.suspected_service, plan.service),
                self._selection_feedback(
                    "diagnostics",
                    diagnostics,
                    required=plan.required_steps,
                    helpful=plan.helpful_steps,
                ),
            ],
        )
        return StageEvaluation(stage="assessment", score=score, feedback=feedback, details=details)

    def _score_coordination(
        self,
        action: IncidentResponseAction,
        scenario: IncidentScenario,
    ) -> StageEvaluation:
        plan = scenario.coordination
        investigation_focus = _unique_preserving_order(action.investigation_focus)
        commander_good = action.commander_role == plan.commander_role
        commander_ok = action.commander_role in plan.acceptable_roles
        communication_good = action.communication_action == plan.communication_action
        communication_ok = action.communication_action in plan.acceptable_communications
        details = {
            "commander": 1.0 if commander_good else (0.6 if commander_ok else 0.0),
            "communication": 1.0 if communication_good else (0.5 if communication_ok else 0.0),
            "investigation": self._score_selected_steps(
                selected=investigation_focus,
                required=plan.investigation_focus,
                helpful=plan.helpful_focus,
            ),
        }
        score = self._weighted_score(
            details,
            weights={"commander": 0.35, "communication": 0.25, "investigation": 0.4},
        )
        feedback = self._compose_feedback(
            stage="coordination",
            score=score,
            highlights=[
                self._graded_feedback(
                    "commander",
                    action.commander_role,
                    plan.commander_role,
                    details["commander"],
                ),
                self._graded_feedback(
                    "communication",
                    action.communication_action,
                    plan.communication_action,
                    details["communication"],
                ),
                self._selection_feedback(
                    "investigation",
                    investigation_focus,
                    required=plan.investigation_focus,
                    helpful=plan.helpful_focus,
                ),
            ],
        )
        return StageEvaluation(stage="coordination", score=score, feedback=feedback, details=details)

    def _score_stabilization(
        self,
        action: IncidentResponseAction,
        scenario: IncidentScenario,
    ) -> StageEvaluation:
        plan = scenario.stabilization
        mitigations = _unique_preserving_order(action.mitigation_steps)
        follow_ups = _unique_preserving_order(action.follow_up_actions)
        details = {
            "mitigations": self._score_selected_steps(
                selected=mitigations,
                required=plan.mitigations,
                helpful=plan.helpful_mitigations,
            ),
            "root_cause": 1.0 if action.root_cause_hypothesis == plan.root_cause else 0.0,
            "follow_ups": self._score_selected_steps(
                selected=follow_ups,
                required=plan.follow_ups,
                helpful=plan.helpful_follow_ups,
            ),
        }
        score = self._weighted_score(
            details,
            weights={"mitigations": 0.45, "root_cause": 0.25, "follow_ups": 0.3},
        )
        feedback = self._compose_feedback(
            stage="stabilization",
            score=score,
            highlights=[
                self._selection_feedback(
                    "mitigations",
                    mitigations,
                    required=plan.mitigations,
                    helpful=plan.helpful_mitigations,
                ),
                self._match_feedback(
                    "root cause",
                    action.root_cause_hypothesis,
                    plan.root_cause,
                ),
                self._selection_feedback(
                    "follow-ups",
                    follow_ups,
                    required=plan.follow_ups,
                    helpful=plan.helpful_follow_ups,
                ),
            ],
        )
        return StageEvaluation(stage="stabilization", score=score, feedback=feedback, details=details)

    def _score_selected_steps(
        self,
        *,
        selected: list[str],
        required: tuple[str, ...],
        helpful: tuple[str, ...],
    ) -> float:
        if not required and not helpful:
            return 1.0
        selected_set = set(selected)
        required_set = set(required)
        helpful_set = set(helpful)
        if not selected:
            return 0.0

        required_score = len(selected_set & required_set) / max(len(required_set), 1)
        helpful_score = (
            len(selected_set & helpful_set) / max(len(helpful_set), 1)
            if helpful_set
            else 0.0
        )
        irrelevant = max(len(selected_set - required_set - helpful_set), 0)
        penalty = min(0.1 * irrelevant, 0.3)
        raw_score = required_score
        if required_score < 1.0 and helpful_score > 0.0:
            raw_score += 0.15 * helpful_score
        raw_score -= penalty
        return round(max(0.0, min(1.0, raw_score)), 3)

    def _weighted_score(self, details: dict[str, float], weights: dict[str, float]) -> float:
        score = sum(details[name] * weight for name, weight in weights.items())
        return round(max(0.0, min(1.0, score)), 3)

    def _match_feedback(self, label: str, chosen: str | None, expected: str) -> str:
        if chosen == expected:
            return f"{label} matched expected choice '{expected}'."
        if chosen is None:
            return f"{label} was omitted; expected '{expected}'."
        return f"{label} '{chosen}' missed expected choice '{expected}'."

    def _graded_feedback(self, label: str, chosen: str | None, expected: str, score: float) -> str:
        if score >= 0.99:
            return f"{label} matched ideal choice '{expected}'."
        if score >= 0.5:
            return f"{label} '{chosen}' was workable, but '{expected}' was stronger."
        if chosen is None:
            return f"{label} was omitted; expected '{expected}'."
        return f"{label} '{chosen}' was a weak fit; expected '{expected}'."

    def _selection_feedback(
        self,
        label: str,
        selected: list[str],
        *,
        required: tuple[str, ...],
        helpful: tuple[str, ...],
    ) -> str:
        if not selected:
            return f"No {label} selected; required focus was {', '.join(required)}."

        selected_set = set(selected)
        required_set = set(required)
        helpful_set = set(helpful)
        matched_required = [item for item in selected if item in required_set]
        matched_helpful = [item for item in selected if item in helpful_set and item not in required_set]
        irrelevant = [item for item in selected if item not in required_set and item not in helpful_set]

        parts: list[str] = []
        if matched_required:
            parts.append(f"matched required {label}: {', '.join(matched_required)}")
        if matched_helpful:
            parts.append(f"useful extra {label}: {', '.join(matched_helpful)}")
        missing = [item for item in required if item not in selected_set]
        if missing:
            parts.append(f"missed required {label}: {', '.join(missing)}")
        if irrelevant:
            parts.append(f"low-value {label}: {', '.join(irrelevant)}")
        return "; ".join(parts)

    def _compose_feedback(self, *, stage: StageName, score: float, highlights: list[str]) -> str:
        return f"{stage.title()} score {score:.3f}. " + " ".join(highlights)

    def _record_stage_result(self, *, stage: StageName, score: float, summary: str) -> None:
        self._state.completed_stages.append(stage)
        self._state.score_breakdown[stage] = round(score, 3)
        self._state.action_history.append(summary)
        completed_scores = list(self._state.score_breakdown.values())
        self._state.cumulative_score = round(sum(completed_scores) / len(completed_scores), 3)
        self._state.last_feedback = self._feedback

    def _advance_stage_or_terminate(self, *, force_terminal: bool) -> None:
        if force_terminal or len(self._state.completed_stages) >= len(self.STAGE_SEQUENCE):
            self._current_stage = "complete"
        else:
            next_index = len(self._state.completed_stages)
            self._current_stage = self.STAGE_SEQUENCE[next_index]
        self._state.active_stage = self._current_stage

    def _is_done(self) -> bool:
        return self._current_stage == "complete" or self._state.step_count >= self.MAX_STEPS

    def _build_observation(
        self,
        *,
        done: bool,
        reward: float | None,
    ) -> IncidentResponseObservation:
        scenario = self._require_scenario()
        stage = self._current_stage
        if stage == "complete":
            summary = scenario.completion_note
            instructions = scenario.stage_instructions["complete"]
            signals: tuple[str, ...] = ()
            timeline: tuple[str, ...] = ()
            legal_commands: list[CommandName] = []
        else:
            summary = scenario.stage_summaries[stage]
            instructions = scenario.stage_instructions[stage]
            signals = scenario.stage_signals[stage]
            timeline = scenario.stage_timeline[stage]
            legal_commands = [self.COMMAND_BY_STAGE[stage]]

        return IncidentResponseObservation(
            scenario_id=scenario.scenario_id,
            incident_id=scenario.incident_id,
            stage=stage,
            summary=summary,
            feedback=self._feedback,
            customer_impact=scenario.customer_impact,
            active_signals=list(signals),
            recent_timeline=list(timeline),
            instructions=instructions,
            legal_commands=legal_commands,
            available_severities=list(SEVERITY_LEVELS if stage == "assessment" else []),
            available_services=list(SERVICES if stage == "assessment" else []),
            available_roles=list(COMMANDER_ROLES if stage == "coordination" else []),
            available_communications=list(
                COMMUNICATION_ACTIONS if stage == "coordination" else []
            ),
            available_diagnostics=list(
                DIAGNOSTIC_OPTIONS if stage in {"assessment", "coordination"} else []
            ),
            available_mitigations=list(MITIGATION_OPTIONS if stage == "stabilization" else []),
            available_root_causes=list(ROOT_CAUSE_OPTIONS if stage == "stabilization" else []),
            available_follow_ups=list(FOLLOW_UP_OPTIONS if stage == "stabilization" else []),
            action_history=list(self._state.action_history),
            score_breakdown=dict(self._state.score_breakdown),
            cumulative_score=self._state.cumulative_score,
            steps_remaining=max(self.MAX_STEPS - self._state.step_count, 0),
            done=done,
            reward=reward,
        )
