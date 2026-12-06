"""Independent MCP integration test client for ARGUS.

Simulates an external orchestrator (e.g., Amber) discovering and calling ARGUS MCP tools
over stdio transport. This is an independent test client, NOT a live Kaya API connection.
"""

import asyncio
import base64
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_demo() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    backend_dir = repo_root / "backend"
    data_dir = repo_root / "data" / "sample_projects"
    obs_img = data_dir / "project_apex" / "observations" / "obs_01_nameplate.png"

    env = os.environ.copy()
    env["ARGUS_PROJECT_DATA_DIR"] = str(data_dir)
    env["ARGUS_DATABASE_URL"] = "sqlite:////tmp/argus_mcp_demo.db"
    env["ARGUS_EVIDENCE_STORAGE_DIR"] = "/tmp/argus_mcp_demo_evidence"
    env["PYTHONPATH"] = str(backend_dir)

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "argus.mcp.server"],
        env=env,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_result = await session.list_tools()
            tool_names = [t.name for t in tools_result.tools]
            print(f"[MCP Client] Discovered tools ({len(tool_names)}): {tool_names}")

            for tool_name, args in [
                ("get_project_context", {"project_id": "PROJECT-APEX", "asset_tag": "APEX-CH-401"}),
                ("get_equipment_context", {"project_id": "PROJECT-APEX", "asset_id_or_tag": "APEX-CH-401"}),
                ("get_location_context", {"project_id": "PROJECT-APEX", "location_id_or_marker": "QR-APEX-F4-PRB"}),
                ("get_document_revision_history", {"project_id": "PROJECT-APEX", "document_id": "DOC-MECH-004"}),
                ("get_evidence", {"project_id": "PROJECT-APEX", "source_id": "EV-ASSET-APEX-CH-401"}),
                ("get_schedule_dependencies", {"project_id": "PROJECT-APEX", "activity_id": "ACT-RIG-CH401"}),
            ]:
                res = await session.call_tool(tool_name, arguments=args)
                parsed = json.loads(res.content[0].text)
                print(f"[MCP Client] {tool_name} -> status={parsed.get('status')}")

            img_b64 = base64.b64encode(obs_img.read_bytes()).decode("ascii")
            obs_res = await session.call_tool(
                "analyze_physical_observation",
                arguments={"project_id": "PROJECT-APEX", "images_base64": [img_b64]},
            )
            obs_parsed = json.loads(obs_res.content[0].text)
            obs_id = obs_parsed.get("observation", {}).get("observation_id")
            print(f"[MCP Client] analyze_physical_observation -> status={obs_parsed.get('status')}, obs_id={obs_id}")

            st_res = await session.call_tool(
                "get_observation_status",
                arguments={"project_id": "PROJECT-APEX", "observation_id": obs_id},
            )
            print(f"[MCP Client] get_observation_status -> status={json.loads(st_res.content[0].text).get('status')}")


if __name__ == "__main__":
    asyncio.run(run_demo())
