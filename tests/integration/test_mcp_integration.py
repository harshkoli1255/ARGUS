"""Independent MCP integration test verifying all 20 Phase 1-4 tools and adaptive resumption."""

import base64
import io
import json
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image


@pytest.mark.asyncio
async def test_mcp_server_discovers_all_20_tools_and_resumes_investigation(
    tmp_path: Path,
) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    data_dir = repo_root / "data" / "sample_projects"
    obs_img = data_dir / "project_apex" / "observations" / "obs_01_nameplate.png"

    env = os.environ.copy()
    env["ARGUS_PROJECT_DATA_DIR"] = str(data_dir)
    env["ARGUS_DATABASE_URL"] = f"sqlite:///{tmp_path / 'mcp_p4_test.db'}"
    env["ARGUS_EVIDENCE_STORAGE_DIR"] = str(tmp_path / "mcp_p4_evidence")
    env["GEMINI_API_KEY"] = ""
    env["PYTHONPATH"] = str(backend_dir)

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "argus.mcp.server"],
        env=env,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {tool.name for tool in tools.tools}
            assert len(names) == 20
            assert {
                "start_investigation",
                "resume_investigation",
                "get_investigation_status",
                "get_investigation_trace",
                "get_asset_history",
            }.issubset(names)

            # Start with blank image -> AWAITING_EVIDENCE
            blank = Image.new("RGB", (320, 180), (120, 120, 120))
            b_buf = io.BytesIO()
            blank.save(b_buf, format="PNG")
            blank_b64 = base64.b64encode(b_buf.getvalue()).decode("ascii")

            start_res = await session.call_tool(
                "start_investigation",
                arguments={"project_id": "PROJECT-APEX", "images_base64": [blank_b64]},
            )
            start_payload = json.loads(start_res.content[0].text)
            assert start_payload["status"] == "ok"
            run_id = start_payload["agent_run"]["run_id"]
            assert start_payload["agent_run"]["state"] == "AWAITING_EVIDENCE"

            # Resume with valid nameplate + location -> COMPLETED
            img_b64 = base64.b64encode(obs_img.read_bytes()).decode("ascii")
            res_res = await session.call_tool(
                "resume_investigation",
                arguments={
                    "project_id": "PROJECT-APEX",
                    "run_id": run_id,
                    "images_base64": [img_b64],
                    "location_marker": "LOC-F4-PR-B",
                },
            )
            res_payload = json.loads(res_res.content[0].text)
            assert res_payload["agent_run"]["state"] == "COMPLETED"
            assert res_payload["agent_run"]["inspection_result"]["status"] == "VERIFIED_AGAINST_RECORDS"

            # Retrieve trace & asset history
            tr_res = await session.call_tool(
                "get_investigation_trace",
                arguments={"project_id": "PROJECT-APEX", "run_id": run_id},
            )
            assert len(json.loads(tr_res.content[0].text)["tool_history"]) >= 8

            hist_res = await session.call_tool(
                "get_asset_history",
                arguments={"project_id": "PROJECT-APEX", "asset_id_or_tag": "APEX-CH-401"},
            )
            assert json.loads(hist_res.content[0].text)["history"]["tag_number"] == "APEX-CH-401"
