import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useAsync } from "../api/hooks";
import type { Project, Provider, Template } from "../api/types";

export function ProjectsPage() {
  const { data: projects, error, loading, reload } = useAsync(
    () => api.get<Project[]>("/projects"),
    []
  );
  const { data: templates } = useAsync(() => api.get<Template[]>("/templates"), []);
  const { data: providers } = useAsync(() => api.get<Provider[]>("/providers"), []);

  const [name, setName] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [scopeTags, setScopeTags] = useState("");
  const [strategy, setStrategy] = useState<"arbitration" | "consensus" | "manual">("arbitration");
  const [selectedProviders, setSelectedProviders] = useState<string[]>([]);
  const [arbiterId, setArbiterId] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function toggleProvider(id: string) {
    setSelectedProviders((prev) => (prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (!name.trim() || !templateId || selectedProviders.length === 0) {
      setFormError("Name, template, and at least one provider are required.");
      return;
    }
    if (strategy !== "manual" && !arbiterId) {
      setFormError("Arbitration/consensus strategies require an arbiter provider.");
      return;
    }
    setSubmitting(true);
    try {
      await api.post("/projects", {
        name,
        template_id: templateId,
        retrieval_scope_tags: scopeTags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
        reconciliation_strategy: strategy,
        provider_ids: selectedProviders,
        arbiter_provider_id: strategy === "manual" ? null : arbiterId,
      });
      setName("");
      setScopeTags("");
      setSelectedProviders([]);
      setArbiterId("");
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page">
      <h1>Projects</h1>
      <p className="muted">
        A project is one PRD-in-progress: a template + RAG scope + configured models +
        reconciliation strategy (PRD 6).
      </p>

      <section className="card">
        <h2>New project</h2>
        <form onSubmit={submit}>
          <div className="field-row">
            <label>
              Name
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Mangoe Homes PRD v1" />
            </label>
            <label>
              Template
              <select value={templateId} onChange={(e) => setTemplateId(e.target.value)}>
                <option value="">Select a template...</option>
                {templates?.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Retrieval scope tags (comma-separated, restricts RAG to matching internal docs)
            <input value={scopeTags} onChange={(e) => setScopeTags(e.target.value)} placeholder="homes" />
          </label>

          <label>Reconciliation strategy</label>
          <div className="radio-row">
            {(["arbitration", "consensus", "manual"] as const).map((s) => (
              <label key={s} className="checkbox-row">
                <input type="radio" name="strategy" checked={strategy === s} onChange={() => setStrategy(s)} />
                {s}
              </label>
            ))}
          </div>

          <label>Models to fan out to</label>
          <div className="checkbox-grid">
            {providers?.map((p) => (
              <label key={p.id} className="checkbox-row">
                <input
                  type="checkbox"
                  checked={selectedProviders.includes(p.id)}
                  onChange={() => toggleProvider(p.id)}
                />
                {p.name} <code>{p.litellm_model}</code>
              </label>
            ))}
          </div>

          {strategy !== "manual" && (
            <label>
              Arbiter model
              <select value={arbiterId} onChange={(e) => setArbiterId(e.target.value)}>
                <option value="">Select an arbiter...</option>
                {providers
                  ?.filter((p) => p.is_verification_capable)
                  .map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
              </select>
            </label>
          )}

          {formError && <p className="error">{formError}</p>}
          <div className="actions">
            <button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create project"}
            </button>
          </div>
        </form>
      </section>

      <section>
        <h2>Existing projects</h2>
        {loading && <p>Loading...</p>}
        {error && <p className="error">{error}</p>}
        {projects?.length === 0 && <p className="muted">No projects yet.</p>}
        <div className="grid">
          {projects?.map((p) => (
            <Link className="card card-link" to={`/projects/${p.id}`} key={p.id}>
              <h3>{p.name}</h3>
              <p className="muted">Strategy: {p.reconciliation_strategy}</p>
              <p className="muted">Scope: {p.retrieval_scope_tags.join(", ") || "unscoped"}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
