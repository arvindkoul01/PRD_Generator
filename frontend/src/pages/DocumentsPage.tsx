import { useRef, useState } from "react";
import { api } from "../api/client";
import { useAsync } from "../api/hooks";
import type { IngestedDocument } from "../api/types";

export function DocumentsPage() {
  const { data: documents, error, loading, reload } = useAsync(
    () => api.get<IngestedDocument[]>("/documents"),
    []
  );
  const fileRef = useRef<HTMLInputElement>(null);
  const [title, setTitle] = useState("");
  const [docType, setDocType] = useState("prd");
  const [tags, setTags] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    const file = fileRef.current?.files?.[0];
    if (!file || !title.trim()) {
      setFormError("A file and a title are required.");
      return;
    }
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append(
        "meta",
        JSON.stringify({
          title,
          doc_type: docType,
          source_type: "internal",
          product_line_tags: tags
            .split(",")
            .map((t) => t.trim())
            .filter(Boolean),
          version: "1.0",
        })
      );
      await api.postForm("/documents/ingest", form);
      setTitle("");
      setTags("");
      if (fileRef.current) fileRef.current.value = "";
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function remove(id: string) {
    if (!confirm("Delete this document and its indexed chunks?")) return;
    await api.del(`/documents/${id}`);
    reload();
  }

  return (
    <div className="page">
      <h1>Internal Documents</h1>
      <p className="muted">
        Ingest past PRDs, taxonomies, and competitive research (.txt/.md/.docx). Product-line tags
        scope RAG retrieval per project (PRD 6.1) so e.g. Smart Space docs never leak into a Homes
        PRD unless tagged for both.
      </p>

      <section className="card">
        <h2>Ingest a document</h2>
        <form onSubmit={submit}>
          <div className="field-row">
            <label>
              Title
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Contact Sensor PRD v2" />
            </label>
            <label>
              Doc type
              <input value={docType} onChange={(e) => setDocType(e.target.value)} placeholder="prd" />
            </label>
          </div>
          <label>
            Product line tags (comma-separated)
            <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="smart_space, homes" />
          </label>
          <label>
            File (.txt, .md, .docx)
            <input ref={fileRef} type="file" accept=".txt,.md,.markdown,.docx" />
          </label>

          {formError && <p className="error">{formError}</p>}
          <div className="actions">
            <button type="submit" disabled={submitting}>
              {submitting ? "Ingesting..." : "Ingest"}
            </button>
          </div>
        </form>
      </section>

      <section>
        <h2>Indexed documents</h2>
        {loading && <p>Loading...</p>}
        {error && <p className="error">{error}</p>}
        {documents?.length === 0 && <p className="muted">No documents ingested yet.</p>}
        <table className="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Type</th>
              <th>Tags</th>
              <th>Version</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {documents?.map((d) => (
              <tr key={d.id}>
                <td>{d.title}</td>
                <td>{d.doc_type}</td>
                <td>{d.product_line_tags.join(", ") || "—"}</td>
                <td>{d.version}</td>
                <td>
                  <button className="btn-danger-outline" onClick={() => remove(d.id)}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
