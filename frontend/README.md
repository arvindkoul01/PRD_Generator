# PRD Generator - Frontend

React + TypeScript (Vite) workspace UI for the AI-Assisted PRD Generator. See the
[repo root README](../README.md) for full setup instructions and the
[PRD](../docs/PRD-AI-PRD-Generator-v0.1.md) for the product spec.

```bash
cp .env.example .env   # VITE_API_BASE_URL, defaults to http://localhost:8000
npm install
npm run dev
```

## Pages

- `/templates` - define/import PRD templates (sections + intent + required fields).
- `/providers` - register any LLM via a LiteLLM model string.
- `/documents` - ingest internal docs (.txt/.md/.docx) for RAG.
- `/projects` - create a PRD project (template + scope + providers + reconciliation strategy) and
  trigger generation.
- `/review/:runId` - the review workspace: per-section composite score, source panel, model
  disagreement flags, side-by-side model drafts, and export.
