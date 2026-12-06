# GitHub Publishing Guide — ARGUS (`v1.0.0-rc.1`)

> **Authorization Required:** Do not push or create a public repository without explicit user authorization.

## 1. Pre-Push Hygiene Verified
- `.env` is gitignored and excluded from Docker builds (`.dockerignore`).
- `submission/backups/`, `.venv/`, `node_modules/`, `apps/web/dist/`, `data/*.db*`, `data/evidence/`, `apps/web/test-results/`, and `apps/web/playwright-report/` are excluded via `.gitignore`.
- Secret scan across `backend/argus/`, `apps/web/src/`, `apps/web/dist/`, `scripts/`, `docs/`, `submission/`, `README.md`, and `docker-compose.yml`: **`NO_SECRETS_IN_CODE`**.
- `git remote -v`: currently empty; `main` branch has no commits yet.

## 2. Exact Commands to Publish (User-Executed)
```bash
# 1. Stage reviewed project files (excluding runtime artifacts, .env, and backups)
git add .gitignore .dockerignore Makefile docker-compose.yml .env.example \
  AGENTS.md PROJECT_CONTEXT.md README.md CHANGELOG.md SECURITY.md \
  PHASE_* ARGUS_UI_UX_REDESIGN_V2_REPORT.md SITE_INTELLIGENCE_REDESIGN_REPORT.md \
  FINAL_RELEASE_SYNCHRONIZATION_REPORT.md \
  backend/ apps/web/ data/ scripts/ tests/ docs/ submission/

# 2. Verify staged files contain no .env, node_modules, .venv, or submission/backups
git status --short

# 3. Create release candidate commit & tag
git commit -m "chore(release): prepare ARGUS v1.0.0-rc.1 (Concept C + Site Intelligence + synchronized assets)"
git tag -a v1.0.0-rc.1 -m "ARGUS v1.0.0-rc.1"

# 4. Add your GitHub remote and push (replace <YOUR_ORG_OR_USER>)
git remote add origin https://github.com/<YOUR_ORG_OR_USER>/ARGUS.git
git push -u origin main --tags
```
