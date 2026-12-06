.PHONY: install test lint backend frontend mcp-demo demo

install:
	cd backend && uv sync --python 3.12 --extra dev
	cd apps/web && npm install

test:
	cd backend && .venv/bin/pytest -v
	cd apps/web && npm run test && npm run build

lint:
	cd backend && .venv/bin/ruff check argus tests ../tests/integration ../scripts/mcp_client_demo.py

backend:
	cd backend && ARGUS_PROJECT_DATA_DIR=../data/sample_projects .venv/bin/uvicorn argus.api.main:app --host 127.0.0.1 --port 8000 --reload

frontend:
	cd apps/web && npm run dev

mcp-demo:
	backend/.venv/bin/python scripts/mcp_client_demo.py

demo:
	backend/.venv/bin/python scripts/smoke_test_inspection.py
	backend/.venv/bin/python scripts/smoke_test_agent.py
