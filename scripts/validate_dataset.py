"""Dataset validation script for ARGUS Phase 1.

Validates schemas, referential integrity, schedule DAG acyclicity,
evidence file existence, SHA-256 hashes, and DATASET_MANIFEST.json.
"""

import json
import sys
from pathlib import Path

from argus.providers.local_provider import LocalProjectContextProvider
from argus.services.ingestion_validator import validate_project_bundle


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    sample_root = repo_root / "data" / "sample_projects"
    manifest_path = repo_root / "data" / "DATASET_MANIFEST.json"

    if not manifest_path.is_file():
        print(f"ERROR: Missing manifest at {manifest_path}")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    provider = LocalProjectContextProvider(sample_root)
    projects = provider.list_projects()
    print(f"Loaded {len(projects)} project(s) from {sample_root}: {[p.project_id for p in projects]}")

    all_ok = True
    for proj in projects:
        bundle = provider.get_project_context(proj.project_id)
        proj_dir = sample_root / ("project_apex" if proj.project_id == "PROJECT-APEX" else "project_meridian")
        report = validate_project_bundle(bundle, project_dir=proj_dir)
        print(
            f"[{proj.project_id}] valid={report['valid']} errors={report['error_count']} "
            f"nodes={report['graph_summary']['total_nodes']} edges={report['graph_summary']['total_edges']}"
        )
        if not report["valid"]:
            all_ok = False
            for err in report["errors"]:
                print(f"  - {err}")

    print(f"Manifest seed={manifest.get('generation_seed')} files={manifest.get('file_count')}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
