import { useState } from "react";
import { api } from "../api/client";
import { useAsync } from "../api/hooks";
import type { Template, TemplateSection } from "../api/types";

function emptySection(order: number): TemplateSection {
  return { key: "", title: "", intent: "", required_fields: [], order };
}

export function TemplatesPage() {
  const { data: templates, error, loading, reload } = useAsync(
    () => api.get<Template[]>("/templates"),
    []
  );
  const [name, setName] = useState("");
  const [productLine, setProductLine] = useState("");
  const [sections, setSections] = useState<TemplateSection[]>([emptySection(0)]);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  function updateSection(i: number, patch: Partial<TemplateSection>) {
    setSections((prev) => prev.map((s, idx) => (idx === i ? { ...s, ...patch } : s)));
  }

  function addSection() {
    setSections((prev) => [...prev, emptySection(prev.length)]);
  }

  function removeSection(i: number) {
    setSections((prev) => prev.filter((_, idx) => idx !== i));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (!name.trim() || sections.some((s) => !s.key.trim() || !s.title.trim())) {
      setFormError("Template name and every section's key/title are required.");
      return;
    }
    setSubmitting(true);
    try {
      await api.post("/templates", {
        name,
        product_line: productLine || null,
        version: "1.0",
        sections,
      });
      setName("");
      setProductLine("");
      setSections([emptySection(0)]);
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function remove(id: string) {
    if (!confirm("Delete this template?")) return;
    await api.del(`/templates/${id}`);
    reload();
  }

  return (
    <div className="page">
      <h1>Templates</h1>
      <p className="muted">
        Define the sections a PRD must have. No fixed structure is hardcoded - each org/team can
        define its own template (PRD 6.2).
      </p>

      <section className="card">
        <h2>New template</h2>
        <form onSubmit={submit}>
          <div className="field-row">
            <label>
              Name
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Smart Space PRD" />
            </label>
            <label>
              Product line (optional)
              <input value={productLine} onChange={(e) => setProductLine(e.target.value)} placeholder="smart_space" />
            </label>
          </div>

          <h3>Sections</h3>
          {sections.map((s, i) => (
            <div className="section-editor" key={i}>
              <div className="field-row">
                <label>
                  Key
                  <input value={s.key} onChange={(e) => updateSection(i, { key: e.target.value })} placeholder="problem_statement" />
                </label>
                <label>
                  Title
                  <input value={s.title} onChange={(e) => updateSection(i, { title: e.target.value })} placeholder="Problem Statement" />
                </label>
                <button type="button" className="btn-danger-outline" onClick={() => removeSection(i)}>
                  Remove
                </button>
              </div>
              <label>
                Intent
                <textarea
                  value={s.intent}
                  onChange={(e) => updateSection(i, { intent: e.target.value })}
                  placeholder="2-3 paragraphs framing the user pain"
                  rows={2}
                />
              </label>
              <label>
                Required fields (comma-separated names, e.g. "rbac_matrix, raci")
                <input
                  value={s.required_fields.map((f) => f.name).join(", ")}
                  onChange={(e) =>
                    updateSection(i, {
                      required_fields: e.target.value
                        .split(",")
                        .map((f) => f.trim())
                        .filter(Boolean)
                        .map((name) => ({ name, type: "table" })),
                    })
                  }
                />
              </label>
            </div>
          ))}
          <button type="button" onClick={addSection}>
            + Add section
          </button>

          {formError && <p className="error">{formError}</p>}
          <div className="actions">
            <button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create template"}
            </button>
          </div>
        </form>
      </section>

      <section>
        <h2>Existing templates</h2>
        {loading && <p>Loading...</p>}
        {error && <p className="error">{error}</p>}
        {templates?.length === 0 && <p className="muted">No templates yet.</p>}
        <div className="grid">
          {templates?.map((t) => (
            <div className="card" key={t.id}>
              <div className="card-header">
                <h3>{t.name}</h3>
                <button className="btn-danger-outline" onClick={() => remove(t.id)}>
                  Delete
                </button>
              </div>
              {t.product_line && <p className="muted">Product line: {t.product_line}</p>}
              <ol>
                {t.sections
                  .slice()
                  .sort((a, b) => a.order - b.order)
                  .map((s) => (
                    <li key={s.key}>
                      <strong>{s.title}</strong> <code>{s.key}</code>
                    </li>
                  ))}
              </ol>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
