"""Shared ObservationService orchestrating Phase 2 perception, persistence, and vertical slice."""

import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from argus.core.config import Settings
from argus.perception.attribute_parser import parse_ocr_attributes
from argus.perception.confidence import assess_perception_confidence
from argus.perception.evidence_fusion import fuse_evidence
from argus.perception.evidence_requests import generate_evidence_requests
from argus.perception.gemini_vision import GeminiVisionExtractor
from argus.perception.image_ingestion import ImageIngestionService
from argus.perception.image_quality import assess_image_quality
from argus.perception.normalization import normalize_identifier
from argus.perception.ocr_provider import run_local_ocr
from argus.perception.qr_decoder import decode_qr_markers
from argus.providers.model_base import ModelInvocationError, ModelProviderUnavailableError
from argus.repositories.persistence import InspectionRepository, ObservationRepository
from argus.schemas.domain import ProjectContextBundle
from argus.schemas.inspection import (
    AttributeEvidenceState,
    AuditEvent,
    ContextComparisonItem,
    DecodedMarker,
    EvidenceReference,
    ExtractedAttribute,
    ImageQualityReport,
    IngestedImageRecord,
    OCRResult,
    PerceptionResult,
    RuntimeMetadata,
    VerticalSliceContextMatch,
)
from argus.services.context_service import ProjectContextService


class ObservationNotFoundError(LookupError):
    """Raised when an observation ID does not exist under the given project."""


class ObservationService:
    """Executes the multimodal perception pipeline and persists observation history."""

    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        context_service: ProjectContextService,
        ingestion_service: ImageIngestionService | None = None,
        vision_extractor: GeminiVisionExtractor | None = None,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._context_service = context_service
        self._ingestion = ingestion_service or ImageIngestionService(
            storage_root=settings.evidence_storage_dir,
            max_upload_bytes=settings.max_upload_bytes,
            max_image_pixels=settings.max_image_pixels,
        )
        self._vision = vision_extractor or GeminiVisionExtractor(settings)

    def _run_vertical_slice_lookup(
        self,
        bundle: ProjectContextBundle,
        normalized_attrs: dict[str, object],
        evidence_refs: list[EvidenceReference],
    ) -> VerticalSliceContextMatch:
        """Preliminary exact-match lookup connecting perception to project records.

        Does NOT use fuzzy matching or guess among ambiguous assets.
        NEVER grants installation approval.
        """
        raw_tag = normalized_attrs.get("asset_tag") or normalized_attrs.get("asset_tag_hint")
        if not raw_tag:
            return VerticalSliceContextMatch(
                matched=False,
                note="No unambiguous asset_tag observed; project-record lookup skipped.",
                installation_approved=False,
            )

        norm_tag = normalize_identifier(str(raw_tag))
        matches = [a for a in bundle.assets if normalize_identifier(a.tag_number) == norm_tag]
        if len(matches) == 0:
            return VerticalSliceContextMatch(
                matched=False,
                note=f"Observed tag '{raw_tag}' did not match any record in '{bundle.project.project_id}'.",
                installation_approved=False,
            )
        if len(matches) > 1:
            return VerticalSliceContextMatch(
                matched=False,
                ambiguous=True,
                note=f"Multiple candidate assets matched '{raw_tag}'; refusing to guess.",
                installation_approved=False,
            )

        asset = matches[0]
        po_num = next(
            (po.po_number for po in bundle.purchase_orders if any(ln.line_id == asset.po_line_id for ln in po.lines)),
            None,
        )
        obs_ev_id = evidence_refs[0].source_id if evidence_refs else None
        exp_ev_id = f"EV-ASSET-{asset.tag_number}"

        comparisons: list[ContextComparisonItem] = [
            ContextComparisonItem(
                attribute="tag_number",
                observed_value=raw_tag,
                expected_value=asset.tag_number,
                matches=True,
                observed_evidence_id=obs_ev_id,
                expected_evidence_id=exp_ev_id,
            )
        ]

        for attr_key, expected_val in [
            ("model_number", asset.model_number),
            ("serial_number", asset.serial_number),
            ("location_marker", asset.planned_location_id),
        ]:
            obs_val = normalized_attrs.get(attr_key)
            if obs_val is not None and expected_val is not None:
                obs_norm = normalize_identifier(str(obs_val))
                exp_norm = normalize_identifier(str(expected_val))
                # Also allow matching location QR marker_code against planned_location_id
                is_match = obs_norm == exp_norm
                if attr_key == "location_marker" and not is_match:
                    planned_loc = next(
                        (loc for loc in bundle.locations if loc.location_id == asset.planned_location_id),
                        None,
                    )
                    if planned_loc and planned_loc.marker_code:
                        is_match = obs_norm == normalize_identifier(planned_loc.marker_code)
                comparisons.append(
                    ContextComparisonItem(
                        attribute=attr_key,
                        observed_value=obs_val,
                        expected_value=expected_val,
                        matches=is_match,
                        observed_evidence_id=obs_ev_id,
                        expected_evidence_id=exp_ev_id,
                    )
                )

        return VerticalSliceContextMatch(
            matched=True,
            ambiguous=False,
            asset_id=asset.asset_id,
            tag_number=asset.tag_number,
            planned_location_id=asset.planned_location_id,
            po_number=po_num,
            spec_id=asset.spec_id,
            comparisons=comparisons,
            note="Preliminary exact-match lookup only (record comparison; not installation approval).",
            installation_approved=False,
        )

    def _process_images(
        self,
        project_id: str,
        observation_id: str,
        image_payloads: list[bytes],
        bundle: ProjectContextBundle,
        location_marker: str | None = None,
        asset_tag_hint: str | None = None,
        notes: str | None = None,
        user_reported_at: datetime | None = None,
        prior_result: PerceptionResult | None = None,
    ) -> PerceptionResult:
        t0 = time.perf_counter()

        ingested: list[IngestedImageRecord] = list(prior_result.images) if prior_result else []
        quality_reports: list[ImageQualityReport] = (
            list(prior_result.quality_reports) if prior_result else []
        )
        ocr_results: list[OCRResult] = list(prior_result.ocr_results) if prior_result else []
        decoded_markers: list[DecodedMarker] = (
            list(prior_result.decoded_markers) if prior_result else []
        )
        extracted_attrs: list[ExtractedAttribute] = (
            list(prior_result.extracted_attributes) if prior_result else []
        )
        evidence_refs: list[EvidenceReference] = (
            list(prior_result.evidence_references) if prior_result else []
        )

        new_image_paths: list[tuple[Path, str, str]] = []
        new_ingested: list[IngestedImageRecord] = []
        with self._session_factory() as session:
            obs_repo = ObservationRepository(session)
            for raw_bytes in image_payloads:
                rec = self._ingestion.ingest_bytes(
                    raw_bytes=raw_bytes,
                    project_id=project_id,
                    observation_id=observation_id,
                    user_reported_at=user_reported_at,
                )
                dup = obs_repo.find_by_hash(project_id, rec.content_hash)
                if dup is not None:
                    rec.duplicate_of_image_id = dup.image_id
                new_ingested.append(rec)
                ingested.append(rec)

                img_path = self._ingestion.resolve_safe_path(rec.relative_path)
                derived_dir = img_path.parent / "derived"
                q_rep = assess_image_quality(img_path, rec.image_id, derived_dir=derived_dir)
                if q_rep.derived_enhanced_path:
                    rec.derived_paths.append(q_rep.derived_enhanced_path)
                quality_reports.append(q_rep)

                # Local QR & OCR
                qrs = decode_qr_markers(img_path, rec.image_id, project_id, context_bundle=bundle)
                decoded_markers.extend(qrs)

                enhanced_full = (
                    derived_dir / q_rep.derived_enhanced_path
                    if q_rep.derived_enhanced_path
                    else None
                )
                ocr = run_local_ocr(img_path, rec.image_id, enhanced_path=enhanced_full)
                ocr_results.append(ocr)
                if ocr.raw_text:
                    extracted_attrs.extend(
                        parse_ocr_attributes(ocr.raw_text, rec.image_id, ocr.heuristic_mean_confidence)
                    )

                evidence_refs.append(
                    EvidenceReference(
                        source_id=rec.image_id,
                        source_type="image",
                        document_name=Path(rec.relative_path).name,
                        record_identifier=rec.relative_path,
                        excerpt=f"Sanitized site image ({rec.width}x{rec.height}, {rec.mime_type})",
                        timestamp=rec.server_received_at,
                        provenance="uploaded_sanitized_image",
                        content_hash=rec.content_hash,
                    )
                )
                new_image_paths.append((img_path, rec.mime_type, rec.image_id))

        # Gemini multimodal extraction (optional / graceful degraded mode)
        gemini_used = False
        degraded_mode = False
        model_avail = "not_configured"
        runtime_meta = prior_result.runtime_metadata if prior_result else RuntimeMetadata()

        if self._vision.is_configured and new_image_paths:
            try:
                g_out, g_meta = self._vision.extract_from_images(
                    [(p, m) for p, m, _ in new_image_paths],
                    user_notes=notes,
                )
                gemini_used = True
                model_avail = f"available:{g_meta.model_name}"
                runtime_meta = g_meta
                primary_img_id = new_image_paths[0][2]

                for field_name, val, visible in [
                    ("asset_tag", g_out.visible_asset_tag, True),
                    ("model_number", g_out.visible_model_number, True),
                    ("serial_number", g_out.visible_serial_number, True),
                    ("manufacturer", g_out.visible_manufacturer, True),
                    ("category", g_out.visible_equipment_category, False),
                    ("location_marker", g_out.visible_location_marker, True),
                ]:
                    if val:
                        extracted_attrs.append(
                            ExtractedAttribute(
                                name=field_name,
                                value=val,
                                raw_text=str(val),
                                extraction_method="gemini_vision",
                                confidence_factor=0.8 if visible else 0.55,
                                source_image_id=primary_img_id,
                                evidence_state=(
                                    AttributeEvidenceState.OBSERVED
                                    if visible
                                    else AttributeEvidenceState.INFERRED
                                ),
                            )
                        )
                for va in g_out.visible_attributes:
                    extracted_attrs.append(
                        ExtractedAttribute(
                            name=va.name,
                            value=va.value,
                            unit=va.unit,
                            raw_text=va.raw_text,
                            extraction_method="gemini_vision",
                            confidence_factor=0.8 if va.is_directly_visible else 0.55,
                            source_image_id=primary_img_id,
                            evidence_state=(
                                AttributeEvidenceState.OBSERVED
                                if va.is_directly_visible
                                else AttributeEvidenceState.INFERRED
                            ),
                        )
                    )
            except (ModelProviderUnavailableError, ModelInvocationError) as exc:
                degraded_mode = True
                model_avail = f"degraded_local_only:{exc}"
        else:
            degraded_mode = True
            model_avail = "degraded_local_only:gemini_not_configured"

        fused, norm_map, conflicts = fuse_evidence(
            extracted_attributes=extracted_attrs,
            decoded_markers=decoded_markers,
            quality_reports=quality_reports,
            user_location_marker=location_marker,
            user_asset_tag_hint=asset_tag_hint,
        )

        confidence, missing, status = assess_perception_confidence(
            quality_reports=quality_reports,
            ocr_results=ocr_results,
            decoded_markers=decoded_markers,
            fused_attributes=fused,
            conflicts=conflicts,
            gemini_used=gemini_used,
        )

        # If any OCR was unavailable and Gemini was degraded, note it honestly
        if all(not o.provider_available for o in ocr_results) and degraded_mode:
            degraded_mode = True

        ev_requests = generate_evidence_requests(
            observation_id=observation_id,
            missing_fields=missing,
            quality_reports=quality_reports,
            conflicts=conflicts,
            existing_requests=prior_result.evidence_requests if prior_result else None,
        )

        vertical_match = self._run_vertical_slice_lookup(bundle, norm_map, evidence_refs)
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        result = PerceptionResult(
            observation_id=observation_id,
            project_id=project_id,
            created_at=prior_result.created_at if prior_result else datetime.now(UTC),
            updated_at=datetime.now(UTC),
            images=ingested,
            quality_reports=quality_reports,
            ocr_results=ocr_results,
            decoded_markers=decoded_markers,
            extracted_attributes=extracted_attrs,
            normalized_attributes=norm_map,
            fused_attributes=fused,
            evidence_references=evidence_refs,
            conflicts=conflicts,
            missing_information=missing,
            confidence_assessment=confidence,
            evidence_requests=ev_requests,
            perception_status=status,
            model_availability=model_avail,
            degraded_mode=degraded_mode,
            processing_duration_ms=duration_ms,
            runtime_metadata=runtime_meta,
            vertical_slice_match=vertical_match,
        )

        with self._session_factory() as session:
            obs_repo = ObservationRepository(session)
            obs_repo.save_observation(result)
            for rec in new_ingested:
                obs_repo.save_image_evidence(rec)
            InspectionRepository(session).append_audit_event(
                AuditEvent(
                    event_id=f"EVT-{uuid.uuid4().hex[:10].upper()}",
                    inspection_id=observation_id,
                    actor="argus-perception",
                    event_type="OBSERVATION_ANALYZED" if prior_result is None else "OBSERVATION_SUPPLEMENTED",
                    details={
                        "project_id": project_id,
                        "image_count": len(ingested),
                        "perception_status": status.value,
                        "degraded_mode": degraded_mode,
                    },
                )
            )
        return result

    def create_observation(
        self,
        project_id: str,
        image_payloads: list[bytes],
        location_marker: str | None = None,
        asset_tag_hint: str | None = None,
        notes: str | None = None,
        user_reported_at: datetime | None = None,
    ) -> PerceptionResult:
        """Ingest one or more site photographs and execute the perception pipeline."""
        bundle = self._context_service.get_context(project_id=project_id)
        observation_id = f"OBS-{uuid.uuid4().hex[:10].upper()}"
        return self._process_images(
            project_id=project_id,
            observation_id=observation_id,
            image_payloads=image_payloads,
            bundle=bundle,
            location_marker=location_marker,
            asset_tag_hint=asset_tag_hint,
            notes=notes,
            user_reported_at=user_reported_at,
        )

    def add_evidence(
        self,
        project_id: str,
        observation_id: str,
        image_payloads: list[bytes],
        location_marker: str | None = None,
        notes: str | None = None,
    ) -> PerceptionResult:
        """Supplement an existing persisted observation with additional photographs."""
        bundle = self._context_service.get_context(project_id=project_id)
        prior = self.get_observation(project_id, observation_id)
        return self._process_images(
            project_id=project_id,
            observation_id=observation_id,
            image_payloads=image_payloads,
            bundle=bundle,
            location_marker=location_marker,
            notes=notes,
            prior_result=prior,
        )

    def get_observation(self, project_id: str, observation_id: str) -> PerceptionResult:
        """Retrieve a project-scoped persisted observation."""
        self._context_service.get_context(project_id=project_id)
        with self._session_factory() as session:
            res = ObservationRepository(session).get_observation(project_id, observation_id)
        if res is None:
            raise ObservationNotFoundError(
                f"Observation '{observation_id}' not found in project '{project_id}'."
            )
        return res

    def list_observations(self, project_id: str) -> list[PerceptionResult]:
        """List all persisted observations for a project."""
        from sqlalchemy import select

        from argus.models.tables import ObservationRow

        self._context_service.get_context(project_id=project_id)
        with self._session_factory() as session:
            stmt = (
                select(ObservationRow)
                .where(ObservationRow.project_id == project_id)
                .order_by(ObservationRow.created_at.desc())
            )
            rows = session.scalars(stmt).all()
            return [PerceptionResult.model_validate_json(r.result_json) for r in rows]

    def read_sanitized_image(
        self, project_id: str, observation_id: str, image_id: str
    ) -> tuple[bytes, str]:
        """Safely read a sanitized observation image from storage."""
        obs = self.get_observation(project_id, observation_id)
        rec = next((im for im in obs.images if im.image_id == image_id), None)
        if rec is None:
            raise ObservationNotFoundError(
                f"Image '{image_id}' not found in observation '{observation_id}'."
            )
        safe_path = self._ingestion.resolve_safe_path(rec.relative_path)
        return safe_path.read_bytes(), rec.mime_type

    def get_observation_evidence(
        self, project_id: str, observation_id: str
    ) -> list[IngestedImageRecord]:
        """Retrieve all sanitized image evidence records for a project-scoped observation."""
        self.get_observation(project_id, observation_id)
        with self._session_factory() as session:
            return ObservationRepository(session).list_evidence_for_observation(
                project_id, observation_id
            )
