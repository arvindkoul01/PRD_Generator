# AI-Assisted PRD Generator

A structured co-authoring tool for Product Requirements Documents: RAG grounded in your org's own
docs, multi-LLM drafting with reconciliation, verification agents that score grounding/consistency/
completeness/freshness before you ever see a "final" draft, and a review workspace where you stay
the final editor. See [`docs/PRD-AI-PRD-Generator-v0.1.md`](docs/PRD-AI-PRD-Generator-v0.1.md) for
the full product spec this implements.

This repo is the **Phase 1** build (PRD §12): template engine, pluggable multi-LLM fan-out with all
three reconciliation strategies, RAG over internal docs, the full verification agent pool, and clean
Word/Markdown/PDF export. It intentionally does not yet include the production-hardening items in
PRD §11 (secrets vault, job queue, per-project cost caps, external retrieval) - see
[Known limitations](#known-limitations-vs-production-readiness-prd-11) below.

## Repository layout

```
backend/    FastAPI service - template engine, LLM connector, RAG, orchestration,
            verification agents, export. See backend/app/services/*.
frontend/   React + TypeScript workspace UI (templates, providers, documents,
            projects, generation, review/export).
docs/       The source PRD.
docker-compose.yml   Postgres + Qdrant + backend + frontend for local dev.
```

## Quick start (Docker Compose)

```bash
cp backend/.env.example backend/.env
# generate a Fernet key for BYO-LLM-provider secrets-at-rest and paste it into backend/.env:
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

docker compose up --build
```

- Backend: http://localhost:8000 (docs at `/docs`)
- Frontend: http://localhost:5173

The backend container runs Alembic migrations automatically on startup.

## Local development (without Docker)

**Backend**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # add -r requirements-pdf.txt for PDF export support
cp .env.example .env                      # fill in SECRET_ENCRYPTION_KEY (see above) and DATABASE_URL

# Run Postgres + Qdrant however you like, or point DATABASE_URL at sqlite for a quick local spin:
#   DATABASE_URL=sqlite+aiosqlite:////absolute/path/to/dev.db
alembic upgrade head                      # Postgres only - see note below for sqlite
uvicorn app.main:app --reload
```

> Alembic's migration is written against Postgres types. For a throwaway local SQLite database,
> skip Alembic and create tables directly instead:
> `python -c "import asyncio; from app.db.base import Base; from app.db.session import engine; import app.models; asyncio.run(engine.begin().__aenter__()).run_sync(Base.metadata.create_all)"`
> (or just point at a real Postgres via `docker compose up postgres qdrant`).

**Frontend**

```bash
cd frontend
cp .env.example .env    # VITE_API_BASE_URL, defaults to http://localhost:8000
npm install
npm run dev
```

## Running tests

```bash
cd backend
source .venv/bin/activate
python -m pytest
ruff check app tests
```

Tests run against an in-memory SQLite DB and mock every LLM call (via `unittest.mock`), so no API
keys or running services are required.

## Configuring the platform

1. **Providers** (`/providers` in the UI, or `POST /providers`): register any LLM by its
   [LiteLLM](https://docs.litellm.ai/docs/providers) model string - e.g. `anthropic/claude-sonnet-5`,
   `openai/gpt-4o`, `ollama/llama3`, or a custom OpenAI-compatible `api_base`. API keys are encrypted
   at rest (Fernet, keyed by `SECRET_ENCRYPTION_KEY`) and are never returned by the API once set.
2. **Templates** (`/templates`): define your org's PRD structure - named sections, each with an
   intent description and optional required structured fields (tables, RBAC matrices, etc). Nothing
   is hardcoded; import as many templates as you have PRD formats.
3. **Documents** (`/documents`): ingest past PRDs/taxonomies/competitive research (.txt/.md/.docx
   today - see `app/services/rag/ingestion.py` for where to plug in unstructured.io for PDF/etc).
   Tag documents with product-line tags to scope retrieval.
4. **Projects** (`/projects`): one PRD-in-progress - pick a template, a retrieval scope (which
   document tags this project's RAG can see), which providers to fan out to, and a reconciliation
   strategy (arbitration / consensus / manual).
5. **Generate → Review → Export**: trigger generation from the project page, then open the review
   workspace to see per-section composite accuracy scores, sources, and model-disagreement flags.
   Editing a section re-runs verification (not regeneration). Export produces a clean Word/Markdown/
   PDF doc with no scores or citation markers, plus an optional separate source appendix.

The embeddings model itself (used for RAG retrieval, independent of BYO drafting providers) needs
its own credential - set `OPENAI_API_KEY` (or whichever provider `EMBEDDING_MODEL` in `.env` points
at) in the backend environment.

## Known limitations vs. production readiness (PRD §11)

This build validates the full Phase 1-3 workflow but intentionally defers the hardening PRD §11
calls out as required before a real-user rollout:

- **Secrets**: BYO LLM keys are encrypted in Postgres with a Fernet key from an env var, not a
  dedicated vault (HashiCorp Vault / AWS Secrets Manager).
- **Jobs**: generation runs synchronously inside the request (`POST /projects/{id}/generate`
  awaits the full pipeline). Large multi-section PRDs need a real job queue (Celery/Temporal) to
  avoid blocking/timeouts.
- **Cost control**: no per-project budget caps or pre-generation cost estimation yet.
- **External retrieval**: not wired in (PRD Phase 4) - RAG here only covers ingested internal docs.
- **Auditability**: per-section model/source provenance is retained (`model_outputs`, `sources` on
  `SectionDraft`), but there's no access-log layer for "who viewed which internal doc."

See PRD §11 for the full list before deploying this beyond local/internal use.
