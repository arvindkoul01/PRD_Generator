import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { useAsync } from "../api/hooks";
import { FlagList } from "../components/FlagList";
import { ScoreBadge } from "../components/ScoreBadge";
import { SourcePanel } from "../components/SourcePanel";
import type { GenerationRun, Project, SectionDraft, SectionReview, Template } from "../api/types";

function SectionCard({ section, onSaved }: { section: SectionDraft; onSaved: () => void }) {
  const { data: review, reload: reloadReview } = useAsync(
    () => api.get<SectionReview>(`/sections/${section.id}/review`),
    [section.id, section.content]
  );
  const [content, setContent] = useState(section.content);
  const [showDrafts, setShowDrafts] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => setContent(section.content), [section.content]);

  const dirty = content !== section.content;

  async function save() {
    setSaving(true);
    try {
      await api.patch(`/sections/${section.id}`, { content });
      reloadReview();
      onSaved();
    } finally {
      setSaving(false);
    }
  }

  function pickDraft(draftContent: string) {
    setContent(draftContent);
  }

  return (
    <div className="card section-card">
      <div className="card-header">
        <h3>{section.section_key}</h3>
        <ScoreBadge score={review?.composite_score ?? null} degraded={review?.degraded} />
      </div>

      <textarea
        className="section-content"
        value={content}
        onChange={(e) => setContent(e.target.value)}
        rows={8}
      />
      <div className="actions">
        <button onClick={save} disabled={!dirty || saving}>
          {saving ? "Saving..." : dirty ? "Save & re-verify" : "Saved"}
        </button>
        {section.model_outputs.length > 1 && (
          <button className="btn-secondary" onClick={() => setShowDrafts((v) => !v)}>
            {showDrafts ? "Hide" : "Show"} {section.model_outputs.length} model drafts
          </button>
        )}
      </div>

      {showDrafts && (
        <div className="draft-grid">
          {section.model_outputs.map((m) => (
            <div className="draft-column" key={m.provider_id}>
              <div className="draft-header">
                <strong>{m.provider_name}</strong>
                <button className="btn-secondary" onClick={() => pickDraft(m.content)}>
                  Use this
                </button>
              </div>
              <pre className="draft-body">{m.content}</pre>
            </div>
          ))}
        </div>
      )}

      <FlagList flags={section.disagreement_flags} />

      <details>
        <summary>Sources ({section.sources.length})</summary>
        <SourcePanel sources={section.sources} />
      </details>

      {review && (
        <details>
          <summary>Verification detail</summary>
          <ul className="verification-list">
            {review.verification_results.map((v) => (
              <li key={v.id}>
                <strong>{v.agent_type}</strong>: {Math.round(v.score)}
                {!v.succeeded && <span className="badge badge-bad">failed</span>}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

export function ReviewPage() {
  const { runId } = useParams<{ runId: string }>();
  const { data: run } = useAsync(() => api.get<GenerationRun>(`/generation-runs/${runId}`), [runId]);
  const { data: project } = useAsync(
    () => (run ? api.get<Project>(`/projects/${run.project_id}`) : Promise.resolve(null)),
    [run?.project_id]
  );
  const { data: template } = useAsync(
    () => (project ? api.get<Template>(`/templates/${project.template_id}`) : Promise.resolve(null)),
    [project?.template_id]
  );
  const {
    data: sections,
    reload: reloadSections,
  } = useAsync(() => api.get<SectionDraft[]>(`/generation-runs/${runId}/sections`), [runId]);

  function download(format: "docx" | "markdown" | "pdf") {
    window.open(`${api.baseUrl}/generation-runs/${runId}/export?format=${format}`, "_blank");
  }

  function downloadAppendix() {
    window.open(`${api.baseUrl}/generation-runs/${runId}/export/source-appendix`, "_blank");
  }

  return (
    <div className="page">
      <h1>Review workspace</h1>
      <p className="muted">
        {template?.name ?? "..."} · Nothing here is exported - scores, sources, and disagreement
        flags are review-only (PRD 6.5).
      </p>

      <div className="actions export-actions">
        <button onClick={() => download("docx")}>Export Word</button>
        <button className="btn-secondary" onClick={() => download("markdown")}>
          Export Markdown
        </button>
        <button className="btn-secondary" onClick={() => download("pdf")}>
          Export PDF
        </button>
        <button className="btn-secondary" onClick={downloadAppendix}>
          Export source appendix
        </button>
      </div>

      {sections
        ?.slice()
        .sort((a, b) => a.section_order - b.section_order)
        .map((s) => (
          <SectionCard key={s.id} section={s} onSaved={reloadSections} />
        ))}
    </div>
  );
}
