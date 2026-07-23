import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import { useAsync } from "../api/hooks";
import type { GenerationRun, Project, Template } from "../api/types";

export function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const { data: project } = useAsync(() => api.get<Project>(`/projects/${projectId}`), [projectId]);
  const { data: template } = useAsync(
    () => (project ? api.get<Template>(`/templates/${project.template_id}`) : Promise.resolve(null)),
    [project?.template_id]
  );
  const { data: runs, reload } = useAsync(
    () => api.get<GenerationRun[]>(`/projects/${projectId}/generation-runs`),
    [projectId]
  );
  const [generating, setGenerating] = useState(false);
  const [genError, setGenError] = useState<string | null>(null);

  async function generate() {
    setGenerating(true);
    setGenError(null);
    try {
      const run = await api.post<GenerationRun>(`/projects/${projectId}/generate`);
      reload();
      if (run.status === "completed") {
        navigate(`/review/${run.id}`);
      }
    } catch (err) {
      setGenError(err instanceof Error ? err.message : String(err));
    } finally {
      setGenerating(false);
    }
  }

  if (!project) return <div className="page">Loading...</div>;

  return (
    <div className="page">
      <h1>{project.name}</h1>
      <p className="muted">
        Template: {template?.name ?? "..."} · Strategy: {project.reconciliation_strategy} · Scope:{" "}
        {project.retrieval_scope_tags.join(", ") || "unscoped"}
      </p>

      <div className="actions">
        <button onClick={generate} disabled={generating}>
          {generating ? "Generating (this can take a while)..." : "Generate draft"}
        </button>
      </div>
      {genError && <p className="error">{genError}</p>}

      <h2>Generation runs</h2>
      {runs?.length === 0 && <p className="muted">No generation runs yet.</p>}
      <table className="table">
        <thead>
          <tr>
            <th>Status</th>
            <th>Error</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {runs?.map((r) => (
            <tr key={r.id}>
              <td>
                <span className={`badge ${r.status === "completed" ? "badge-good" : r.status === "failed" ? "badge-bad" : "badge-neutral"}`}>
                  {r.status}
                </span>
              </td>
              <td>{r.error_message ?? "—"}</td>
              <td>
                {r.status === "completed" && <Link to={`/review/${r.id}`}>Open review workspace →</Link>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
