"""Bounded, persistent, resumable adaptive agent orchestrator."""

import hashlib
import time
import uuid
from datetime import UTC, datetime

from argus.reasoning.decision_engine import run_contextual_reasoning
from argus.reasoning.entity_resolution import resolve_entity
from argus.reasoning.resolution_planner import plan_resolution_actions
from argus.schemas.inspection import (
    EntityMatchStatus,
    InspectionIntent,
    InspectionStatus,
    PerceptionResult,
)
from argus.services.context_service import ProjectContextService
from argus.services.inspection_service import InspectionService
from argus.services.observation_service import ObservationService
from argus.workflows.agent_state import (
    AgentRunRecord,
    AgentRunState,
    ToolExecutionTraceEntry,
    assert_valid_transition,
)
from argus.workflows.tool_planner import rank_evidence_requests_reason, select_policy_reason
from argus.workflows.tool_registry import AgentToolRegistry, build_default_tool_specs


class BudgetExhaustedError(RuntimeError):
    """Raised when an agent run exceeds its configured tool/token/time budget."""


class AdaptiveAgentOrchestrator:
    """Executes bounded, inspectable, resumable investigations over shared ARGUS services."""

    def __init__(
        self,
        context_service: ProjectContextService,
        observation_service: ObservationService,
        inspection_service: InspectionService,
    ) -> None:
        self._context_service = context_service
        self._observation_service = observation_service
        self._inspection_service = inspection_service
        self._registry = self._build_registry()

    def _build_registry(self) -> AgentToolRegistry:
        reg = AgentToolRegistry()
        handlers = {
            "validate_inputs": self._tool_validate_inputs,
            "analyze_observation": self._tool_analyze_observation,
            "retrieve_project_context": self._tool_retrieve_context,
            "resolve_equipment_identity": self._tool_resolve_identity,
            "verify_contextual_requirements": self._tool_verify_requirements,
            "analyze_schedule_impact": self._tool_analyze_impact,
            "plan_resolution_actions": self._tool_plan_actions,
            "persist_inspection_and_review": self._tool_persist,
        }
        for spec in build_default_tool_specs():
            reg.register(spec, handlers[spec.name])
        return reg

    @property
    def registry(self) -> AgentToolRegistry:
        """Expose the typed tool registry."""
        return self._registry

    def _transition(self, run: AgentRunRecord, target: AgentRunState) -> None:
        assert_valid_transition(run.state, target)
        run.state = target
        run.updated_at = datetime.now(UTC)

    def _record_step(
        self,
        run: AgentRunRecord,
        tool_name: str,
        from_state: AgentRunState,
        to_state: AgentRunState,
        policy_reason: str,
        input_summary: dict,
        fn,
    ):
        if run.budget_used.tool_calls >= run.budget.max_tool_calls:
            raise BudgetExhaustedError(
                f"Max tool call budget ({run.budget.max_tool_calls}) reached."
            )
        t0 = time.perf_counter()
        started = datetime.now(UTC)
        try:
            out, out_summary, ev_ids = fn()
            dur = round((time.perf_counter() - t0) * 1000.0, 2)
            run.budget_used.tool_calls += 1
            run.budget_used.elapsed_ms = round(run.budget_used.elapsed_ms + dur, 2)
            run.tool_history.append(
                ToolExecutionTraceEntry(
                    step_id=f"STEP-{len(run.tool_history) + 1:03d}",
                    run_id=run.run_id,
                    tool_name=tool_name,
                    started_at=started,
                    ended_at=datetime.now(UTC),
                    duration_ms=dur,
                    input_summary=input_summary,
                    output_summary=out_summary,
                    status="ok",
                    evidence_ids=ev_ids,
                    from_state=from_state,
                    to_state=to_state,
                    policy_reason=policy_reason,
                )
            )
            return out
        except Exception as exc:
            dur = round((time.perf_counter() - t0) * 1000.0, 2)
            run.budget_used.tool_calls += 1
            run.tool_history.append(
                ToolExecutionTraceEntry(
                    step_id=f"STEP-{len(run.tool_history) + 1:03d}",
                    run_id=run.run_id,
                    tool_name=tool_name,
                    started_at=started,
                    ended_at=datetime.now(UTC),
                    duration_ms=dur,
                    input_summary=input_summary,
                    output_summary={},
                    status="error",
                    from_state=from_state,
                    to_state=AgentRunState.FAILED,
                    policy_reason=policy_reason,
                    error_details=str(exc),
                )
            )
            raise

    def _tool_validate_inputs(self, project_id: str, observation_ids: list[str]):
        bundle = self._context_service.get_context(project_id=project_id)
        obs_list = [self._observation_service.get_observation(project_id, oid) for oid in observation_ids]
        return (bundle, obs_list), {"project_id": project_id, "observation_count": len(obs_list)}, observation_ids

    def _tool_analyze_observation(
        self,
        project_id: str,
        image_payloads: list[bytes],
        location_marker: str | None = None,
        asset_tag_hint: str | None = None,
        notes: str | None = None,
    ):
        obs = self._observation_service.create_observation(
            project_id=project_id,
            image_payloads=image_payloads,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
            notes=notes,
        )
        return obs, {"observation_id": obs.observation_id, "degraded_mode": obs.degraded_mode}, [obs.observation_id]

    def _tool_retrieve_context(self, project_id: str):
        bundle = self._context_service.get_context(project_id=project_id)
        graph = self._context_service.get_graph(project_id)
        return (bundle, graph), {"nodes": graph.graph.number_of_nodes(), "edges": graph.graph.number_of_edges()}, []

    def _tool_resolve_identity(self, bundle, observations: list[PerceptionResult], asset_tag_hint: str | None):
        res = resolve_entity(bundle, observations, asset_tag_hint=asset_tag_hint)
        return res, {"status": res.status.value, "candidate_count": len(res.candidates)}, res.supporting_evidence

    def _tool_verify_requirements(
        self,
        inspection_id: str,
        bundle,
        graph,
        observations: list[PerceptionResult],
        intent: InspectionIntent,
        asset_tag_hint: str | None,
        location_marker: str | None,
        version: int,
    ):
        res = run_contextual_reasoning(
            inspection_id=inspection_id,
            bundle=bundle,
            graph=graph,
            observations=observations,
            intent=intent,
            asset_tag_hint=asset_tag_hint,
            user_location_marker=location_marker,
            result_version=version,
        )
        return res, {"status": res.status.value, "findings": len(res.findings), "missing": len(res.missing_information)}, [e.source_id for e in res.evidence_references[:5]]

    def _tool_analyze_impact(self, inspection_result):
        imp = inspection_result.schedule_impact
        return imp, {"directly_affected": imp.directly_affected if imp else [], "transitively_exposed": imp.transitively_exposed if imp else []}, []

    def _tool_plan_actions(self, inspection_result):
        actions = plan_resolution_actions(inspection_result)
        return actions, {"action_count": len(actions)}, [f.finding_id for f in inspection_result.findings]

    def _tool_persist(self, inspection_result):
        self._inspection_service._save_result(inspection_result, "AGENT_INVESTIGATION_PERSISTED")
        return inspection_result.inspection_id, {"inspection_id": inspection_result.inspection_id, "version": inspection_result.result_version}, []

    @staticmethod
    def compute_fingerprint(
        project_id: str,
        intent: InspectionIntent,
        observation_ids: list[str],
        location_marker: str | None,
        asset_tag_hint: str | None,
    ) -> str:
        """Compute deterministic execution fingerprint to detect unchanged re-runs."""
        raw = f"{project_id}|{intent.value}|{','.join(sorted(observation_ids))}|{location_marker or ''}|{asset_tag_hint or ''}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def execute_run(
        self,
        run: AgentRunRecord,
        image_payloads: list[bytes] | None = None,
        location_marker: str | None = None,
        asset_tag_hint: str | None = None,
        notes: str | None = None,
    ) -> AgentRunRecord:
        """Execute or resume a bounded adaptive investigation."""
        try:
            if run.state == AgentRunState.CREATED:
                self._transition(run, AgentRunState.VALIDATING_INPUT)
                _, obs_list = self._record_step(
                    run,
                    "validate_inputs",
                    AgentRunState.CREATED,
                    AgentRunState.VALIDATING_INPUT,
                    "Validate project scope and existing observation references.",
                    {"project_id": run.project_id, "observation_ids": run.observation_ids},
                    lambda: self._tool_validate_inputs(run.project_id, run.observation_ids),
                )
            else:
                obs_list = [
                    self._observation_service.get_observation(run.project_id, oid)
                    for oid in run.observation_ids
                ]

            if image_payloads:
                prev_state = run.state
                self._transition(run, AgentRunState.ANALYZING_OBSERVATION)
                new_obs = self._record_step(
                    run,
                    "analyze_observation",
                    prev_state,
                    AgentRunState.ANALYZING_OBSERVATION,
                    "Process newly supplied physical image bytes through perception pipeline.",
                    {"image_count": len(image_payloads)},
                    lambda: self._tool_analyze_observation(
                        run.project_id, image_payloads, location_marker, asset_tag_hint, notes
                    ),
                )
                run.observation_ids.append(new_obs.observation_id)
                obs_list.append(new_obs)
                run.budget_used.total_tokens += (
                    new_obs.runtime_metadata.input_tokens + new_obs.runtime_metadata.output_tokens
                )
                run.budget_used.estimated_cost_usd = round(
                    run.budget_used.estimated_cost_usd + new_obs.runtime_metadata.estimated_cost_usd, 6
                )

            fp = self.compute_fingerprint(
                run.project_id, run.intent, run.observation_ids, location_marker, asset_tag_hint
            )
            if run.execution_fingerprint == fp and run.inspection_result is not None:
                run.budget_used.cache_hits += 1
                return run

            prev = run.state
            self._transition(run, AgentRunState.RETRIEVING_CONTEXT)
            bundle, graph = self._record_step(
                run,
                "retrieve_project_context",
                prev,
                AgentRunState.RETRIEVING_CONTEXT,
                "Load project context and ConstructionEvidenceGraph.",
                {"project_id": run.project_id},
                lambda: self._tool_retrieve_context(run.project_id),
            )

            self._transition(run, AgentRunState.RESOLVING_IDENTITY)
            ent_res = self._record_step(
                run,
                "resolve_equipment_identity",
                AgentRunState.RETRIEVING_CONTEXT,
                AgentRunState.RESOLVING_IDENTITY,
                "Resolve physical observation attributes to candidate EquipmentAsset records.",
                {"observation_ids": run.observation_ids},
                lambda: self._tool_resolve_identity(bundle, obs_list, asset_tag_hint),
            )
            run.candidate_assets = ent_res.candidates

            has_loc = bool(location_marker or any(o.normalized_attributes.get("location_marker") for o in obs_list))
            degraded = any(o.degraded_mode for o in obs_list)
            policy_reasons = select_policy_reason(
                run.intent, ent_res.status, has_loc, False, degraded
            )

            self._transition(run, AgentRunState.VERIFYING_REQUIREMENTS)
            insp_id = run.inspection_id or f"INSP-{uuid.uuid4().hex[:10].upper()}"
            run.inspection_id = insp_id
            next_ver = (max(run.result_versions) + 1) if run.result_versions else 1
            insp_res = self._record_step(
                run,
                "verify_contextual_requirements",
                AgentRunState.RESOLVING_IDENTITY,
                AgentRunState.VERIFYING_REQUIREMENTS,
                " ".join(policy_reasons) or "Execute deterministic contextual verification.",
                {"inspection_id": insp_id, "intent": run.intent.value, "version": next_ver},
                lambda: self._tool_verify_requirements(
                    insp_id, bundle, graph, obs_list, run.intent, asset_tag_hint, location_marker, next_ver
                ),
            )

            if insp_res.findings:
                self._transition(run, AgentRunState.ANALYZING_IMPACT)
                self._record_step(
                    run,
                    "analyze_schedule_impact",
                    AgentRunState.VERIFYING_REQUIREMENTS,
                    AgentRunState.ANALYZING_IMPACT,
                    "Confirmed discrepancy detected; analyze downstream schedule dependency exposure.",
                    {"inspection_id": insp_id},
                    lambda: self._tool_analyze_impact(insp_res),
                )

            actions = self._record_step(
                run,
                "plan_resolution_actions",
                run.state,
                run.state,
                "Generate prioritized, role-assigned advisory resolution actions.",
                {"finding_count": len(insp_res.findings)},
                lambda: self._tool_plan_actions(insp_res),
            )
            run.recommended_actions = actions

            self._record_step(
                run,
                "persist_inspection_and_review",
                run.state,
                run.state,
                "Persist versioned InspectionResult and audit trail.",
                {"inspection_id": insp_id, "status": insp_res.status.value},
                lambda: self._tool_persist(insp_res),
            )

            run.inspection_result = insp_res
            run.result_versions.append(next_ver)
            run.pending_evidence_requests = insp_res.missing_information
            run.known_facts = {
                "matched_asset": insp_res.matched_asset.tag_number if insp_res.matched_asset else None,
                "verdict": insp_res.status.value,
                "spatial_status": insp_res.spatial_verification.status if insp_res.spatial_verification else None,
            }
            run.unresolved_facts = [u.summary for u in insp_res.unresolved_findings]
            run.execution_fingerprint = fp

            if insp_res.status == InspectionStatus.NEEDS_MORE_EVIDENCE:
                if run.budget_used.evidence_cycles >= run.budget.max_evidence_cycles:
                    self._transition(run, AgentRunState.AWAITING_HUMAN_REVIEW)
                else:
                    run.budget_used.evidence_cycles += 1
                    _ = rank_evidence_requests_reason(insp_res.status, len(run.candidate_assets))
                    self._transition(run, AgentRunState.AWAITING_EVIDENCE)
            elif insp_res.status == InspectionStatus.HUMAN_REVIEW_REQUIRED or ent_res.status == EntityMatchStatus.CONFLICTING_IDENTIFIERS:
                self._transition(run, AgentRunState.AWAITING_HUMAN_REVIEW)
            else:
                self._transition(run, AgentRunState.COMPLETED)

            return run

        except BudgetExhaustedError as exc:
            run.failure_details = str(exc)
            self._transition(run, AgentRunState.AWAITING_HUMAN_REVIEW)
            return run
        except Exception as exc:
            run.failure_details = str(exc)
            if run.state not in (AgentRunState.COMPLETED, AgentRunState.CANCELLED):
                run.state = AgentRunState.FAILED
                run.updated_at = datetime.now(UTC)
            raise
