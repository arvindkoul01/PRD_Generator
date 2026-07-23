# PRD: AI-Assisted PRD Generator Platform
**Version:** 0.1 (Draft)
**Author:** Arvindd Koul
**Status:** Draft for review
**Date:** July 23, 2026

---

## 1. Overview

A tool that helps product managers author high-quality PRDs faster by combining:
- A **RAG system** grounded in the org's own knowledge (past PRDs, competitive research, taxonomies, specs) plus external sources (standards docs, competitor sites, market data).
- A **multi-LLM reasoning layer** where more than one model independently drafts/critiques content, and the system reconciles their outputs into a single recommended draft.
- **User-defined templates**, so the output structure matches whatever PRD format the org / PM prefers, not a fixed shape.
- **Verification agents** that score the draft for factual grounding, internal consistency, and completeness against the template — before the user ever sees a "final" version.
- A **review workspace** where the PM can see accuracy scores and every source used (internal doc or external link) side-by-side with the draft, edit freely, and only then export a clean document with no citation clutter in the body.

This is essentially a structured co-authoring tool, not an autonomous PRD writer — the human stays the final editor and approver at every stage.

## 2. Problem Statement

Writing a PRD well requires pulling together: prior art (existing PRDs, taxonomies), competitive intelligence, technical constraints, and stakeholder inputs — then structuring it consistently. Today this is manual and slow, and single-LLM drafting tools have two failure modes: (1) they hallucinate specifics with no way to check them against real sources, and (2) they impose their own structure rather than the org's own template. There's also no mechanism to catch internal contradictions (e.g., a requirement in section 4 conflicting with an assumption in section 2) before the document goes out.

## 3. Goals

| Goal | Metric |
|---|---|
| Reduce first-draft PRD authoring time | Target 50-70% reduction vs. manual drafting |
| Ground every substantive claim in a real source | 100% of factual/competitive claims traceable to a source at review time |
| Preserve org-specific PRD structure | Any template importable/definable by user, zero hardcoded structure |
| Catch errors before export | Verification agents flag contradictions, gaps, and unsupported claims pre-export |
| Keep human as final authority | No auto-export; every PRD passes through an editable review step |

## 4. Non-Goals

- Fully autonomous PRD writing with no human review.
- Replacing stakeholder interviews or original product judgment — this tool assembles and drafts, it doesn't decide product strategy.
- A general-purpose document editor; scope is PRD generation specifically (though the templating engine could extend later).

## 5. Users / ICP

- **Primary:** Product Managers (like the PM authoring Mangoe-S / Mangoe Homes PRDs) who repeatedly write structured PRDs and maintain a library of prior specs, taxonomies, and competitive research.
- **Secondary:** Product leads / reviewers who need to sanity-check a PRD's grounding and internal consistency quickly before approving it.

## 6. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Workspace                            │
│  Template Editor | Draft Review & Edit | Source Panel | Export   │
└───────────────────────────┬───────────────────────────────────────┘
                             │
┌────────────────────────────┴───────────────────────────────────────┐
│                     Orchestration Layer                            │
│  - Section-by-section task planner (driven by user's template)     │
│  - LLM Router (calls N configured models per section/task)          │
│  - Reconciliation Engine (merges/arbitrates multi-model outputs)    │
│  - Verification Agent Pool (accuracy, consistency, completeness)    │
└───────┬───────────────────────────────┬─────────────────────────────┘
        │                               │
┌───────┴────────────┐        ┌─────────┴─────────────┐
│   RAG Retrieval      │        │   LLM Connector Layer  │
│  - Internal doc index│        │  - Pluggable providers │
│  - External web/API  │        │  - BYO model/API key   │
│    retrieval          │        │  - Local/custom models │
└───────────────────────┘        └────────────────────────┘
```

### 6.1 RAG System

- **Internal corpus:** past PRDs, vision/direction docs, taxonomies, competitive research, GTM decks — chunked, embedded, and indexed with metadata (product line, doc type, version, date).
- **External retrieval:** on-demand web search/fetch for competitor sites, standards bodies (e.g., Matter/Thread specs), market reports — treated as a separate, clearly-labeled source class from internal docs.
- **Retrieval scope control:** user can restrict a given PRD's retrieval to specific products/tags (e.g., only Mangoe Homes docs) to avoid cross-contamination between product lines.
- **Freshness handling:** internal docs are versioned; retrieval always surfaces the latest version by default, with older versions available on request.

### 6.2 Template Engine

- User defines or imports a template: a set of named sections, each with a description of intent (e.g., "Problem Statement — 2-3 paragraphs framing the user pain") and optional required sub-fields (tables, RBAC matrices, RACI, etc. — matching patterns already used, like the Contact Sensor PRD's permission matrix).
- Templates are reusable and versionable — one for Smart Space PRDs, one for Homes PRDs, etc.
- The orchestrator turns each template section into a discrete generation task, so models are never asked to freeform an entire PRD at once — this keeps grounding and review tractable per-section.

### 6.3 Multi-LLM Layer ("comply to conclusion")

- **Pluggable model registry:** user can add any LLM by configuring an endpoint + credentials (Anthropic, OpenAI, Google, Mistral, local/self-hosted via an OpenAI-compatible endpoint, etc.). No hardcoded provider list — this is a connector interface, not a fixed set of integrations.
- **Per-section fan-out:** for each template section, the same retrieved context + prompt goes to every configured model.
- **Reconciliation strategies** (user-selectable per project):
  - *Best-of-N with arbitration:* a designated "arbiter" pass (can itself be any configured model) compares the N drafts and produces a merged section, flagging any factual disagreement between models rather than silently picking one.
  - *Consensus-only:* only include statements that appear (in substance) across a majority of model outputs; everything else is flagged as single-source and lower confidence.
  - *Manual pick:* show all N drafts side-by-side, let the PM choose or hand-merge.
- Disagreements between models are never silently resolved — they surface as review flags with the competing statements shown.

### 6.4 Verification Agent Pool

Separate from the drafting models — these agents only check, never write:

| Agent | Checks | Output |
|---|---|---|
| Grounding Agent | Is every specific claim traceable to a retrieved source? | Per-claim: grounded / partially grounded / unsupported |
| Consistency Agent | Do sections contradict each other (numbers, terms, scope)? | List of contradictions with section references |
| Completeness Agent | Does the draft satisfy the template's required fields/sections? | Gap list against template spec |
| Freshness Agent | Are cited internal docs the latest version? Are external facts recent enough? | Staleness flags |

- Each agent produces a score (e.g., 0-100) and the four roll up into a single **composite accuracy score** shown in the review workspace — never inside the exported document itself.
- Verification runs automatically after generation and again on-demand whenever the user edits a section, so the score stays current with manual changes.

### 6.5 Review & Edit Workspace

- Draft shown in template order; each section carries its composite accuracy score and an expandable source panel listing the specific internal docs and external links used, distinctly labeled by type.
- Full manual editing — free text edit of any section, tables, etc. Editing a section triggers re-verification.
- Model disagreement flags and unsupported-claim flags shown inline as review markers (not in the document body).
- Nothing above this point is exported. This is a working/authoring view only.

### 6.6 Export

- Clean output: template-structured document with no scores, no citation markers, no agent flags — matching what the PM signed off on.
- Export formats: Word (.docx) as primary, with Markdown/PDF as secondary options.
- A separate optional "source appendix" can be exported alongside (not embedded) if the PM wants a traceable reference log for audit purposes.

## 7. Functional Requirements

1. User can create/import/edit a PRD template (named sections, section intent, required structured fields).
2. User can scope a project's RAG retrieval to specific internal document sets/tags.
3. User can add, remove, and configure any LLM provider (name, endpoint, auth, model ID) without code changes.
4. User can select a reconciliation strategy per project (arbitration / consensus / manual).
5. System generates a full draft section-by-section, fanning out to all configured models per section.
6. System runs all four verification agents automatically post-generation and after every manual edit.
7. Review workspace displays: per-section accuracy score, source list (internal/external, clearly separated), model-disagreement flags, unsupported-claim flags.
8. User can freely edit any section; edits trigger re-verification, not re-generation.
9. User can export a clean document (no scores/citations) in Word/Markdown/PDF.
10. User can optionally export a separate source appendix.

## 8. Non-Functional Requirements

- **Data isolation:** internal corpus access should respect the same product-line boundaries the org already uses (e.g., Smart Space vs. Homes) to avoid leakage across confidential lines.
- **Auditability:** every generated section retains a log of which models and sources contributed, even though this isn't shown in the final export — useful for later disputes about a claim's origin.
- **Latency:** section-level fan-out to multiple models should be parallelized, not sequential, to keep generation time reasonable as more models are added.
- **Extensibility:** adding a new LLM provider or a new verification agent should not require changes to the template engine or export logic.

## 9. Open Questions

- Should verification agents themselves be model-agnostic (user picks which model powers each agent), or standardized to reduce variance in scoring?
- What's the right default reconciliation strategy for a first-time user — arbitration is more automated but consensus is more conservative/transparent?
- Do we need per-organization/per-user API key management for BYO LLMs, and how is that secured?
- Should external web retrieval be live (fetched at generation time) or cached/refreshed on a schedule for consistency across a project's multiple edit sessions?

## 10. Implementation Stack (Phase 1 target)

Chosen to keep the LLM layer genuinely provider-agnostic (per the "add any LLM" requirement) and to give a concrete build target rather than leaving every choice open.

| Layer | Choice | Why |
|---|---|---|
| Backend framework | Python + FastAPI | Async support for parallel multi-LLM fan-out; every relevant SDK has Python support |
| LLM abstraction | LiteLLM | Unified interface across Anthropic, OpenAI, Google, Mistral, local/Ollama, custom endpoints — satisfies "add any type of LLM" without a bespoke connector per provider |
| Orchestration | LangGraph (or custom async task graph) | Drives the plan → generate → verify pipeline per template section |
| Vector DB | Qdrant or Chroma | Self-hostable, supports metadata filtering for product-line isolation (e.g., Smart Space vs. Homes) |
| Embeddings | Voyage-3 or OpenAI text-embedding-3 | Compatible with both vector DB options |
| Document ingestion | unstructured.io or custom chunker | Handles docx/PDF/markdown corpus (PRDs, taxonomies, decks) |
| External retrieval | Thin web-search/fetch tool, tagged as a distinct source type | Keeps external sources visually/structurally separate from internal docs in the review panel |
| Verification agents | Structured-output (JSON mode) LLM calls via the same LiteLLM interface | No separate framework needed; each agent can run on any configured model |
| Frontend | React + Tiptap/Slate for section editing | Review/edit workspace, side-by-side model drafts, source panel, accuracy scores |
| Export | python-docx (Word), WeasyPrint/Pandoc (PDF) | Matches required export formats |
| Storage | Postgres | Projects, templates, versions, audit logs (separate from vector DB) |

This stack is scoped to **Phase 1** validation (single-LLM generation, template engine, internal-doc RAG, basic export) — it is not yet a production-hardened spec (see Section 12).

## 11. Production Readiness / Hardening (required before real-user rollout)

The Phase 1 stack above validates the workflow but is not production-ready as-is. The following must be explicit scope — not an afterthought — before Phase 3/4 (verification agents + external retrieval) go live with real users, since that's where cost and trust exposure are highest.

**Security & secrets**
- BYO LLM API keys stored in a proper secrets vault (e.g., HashiCorp Vault, AWS Secrets Manager) — never env vars or a plain DB column, since these are customer credentials to third-party services.
- Auth/authz enforced at the RAG query layer itself, not just the UI — product-line isolation (Smart Space vs. Homes) must be a query-time filter, not a display filter.
- Audit logging covering who accessed which internal document and when, not just which model contributed which claim.

**Cost control**
- Per-project budget caps and cost estimation before generation, given that fan-out to N models × M sections × verification agent calls compounds quickly.
- Caching of retrieval results across regenerations to avoid re-embedding/re-querying on every edit-triggered re-verification.

**Reliability**
- Retry/fallback logic if a configured LLM provider is down or rate-limited mid-generation.
- A real job queue (Celery, Temporal, or similar) for long-running multi-section generation — FastAPI alone will block or timeout on large PRDs.
- Defined behavior for partial verification failures (e.g., 3 of 4 agents succeed, one times out) — the composite score must degrade gracefully and visibly, not silently.

**Data governance**
- Explicit data residency/retention policy for internal docs indexed into the vector DB, including encryption-at-rest and deletion rules — self-hosting Qdrant/Chroma helps but doesn't substitute for policy.
- Access logging tied to the audit requirement above.

**Scale**
- Chunking strategy, embedding model choice, and vector DB indexing tuned against actual corpus size and content — untested defaults will silently degrade retrieval quality as the corpus grows.

**Testing / eval**
- A labeled evaluation set to measure whether verification-agent accuracy scores are actually trustworthy over time, with periodic drift checks — without this, the accuracy score is decorative rather than meaningful.

## 12. Phased Rollout (proposed)

1. **Phase 1:** Single-LLM generation + template engine + RAG over internal docs only + basic export. No multi-model, no verification agents yet — validates the core workflow.
2. **Phase 2:** Add pluggable multi-LLM layer + reconciliation strategies.
3. **Phase 3:** Add verification agent pool + accuracy scoring + source review panel.
4. **Phase 4:** External retrieval, source appendix export, audit logging.

---

*Next step: build an interactive prototype (UI mockup + simulated flow) demonstrating template setup → multi-model draft → verification scoring → review/edit → export, so the workflow can be validated before real build investment.*
