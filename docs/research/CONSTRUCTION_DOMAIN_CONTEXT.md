# Construction Domain Context — Mission-Critical Data Centers

## 1. Why Data Center Construction Needs Contextual Intelligence
Mission-critical data center builds involve thousands of long-lead electrical and mechanical assets (chillers, CRAH/CRAC units, switchgear, UPS modules, transformers, PDUs) installed across multi-floor halls and plant rooms under compressed schedules.

## 2. High-Cost Field Discrepancies Targeted by ARGUS
1. **Wrong-Location Installation:** E.g., a chiller or CRAH unit intended for Floor 4 Plant Room B is rigged into Floor 3 Plant Room A and bolted down before the tag mismatch is noticed.
2. **Specification / Revision Drift:** Equipment delivered matches an older drawing revision (Rev A) while the IFC (Issued for Construction) specification was updated to Rev B (e.g., higher cooling capacity or different voltage).
3. **Short or Substituted Deliveries:** Gate delivery receipts sign off on a PO line, but nameplate model numbers or quantities do not match the approved submittal.
4. **Unresolved Schedule Prerequisites:** Installation crews attempt to set equipment before slab curing, rigging clearance, or upstream electrical rough-in predecessors are complete.

## 3. Synthetic Dataset Policy (Project APEX)
- All sample records in `data/sample_projects/project_apex/` are **100% synthetic**, created specifically for ARGUS development and evaluation.
- Synthetic identifiers use clear prefixes (e.g., `APEX-CH-401`, `SYNTH-PO-2026-001`, `VEND-SYNTH-THERM`) and fictional vendor/model names so no real-world proprietary product data or vendor claims are fabricated.
- **No answer leakage:** Expected evaluation verdicts are never stored in the runtime knowledge base; held-out evaluation scenarios will live separately in `data/evaluation/` in Phase 1.
