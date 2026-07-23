import { useState } from "react";
import { api } from "../api/client";
import { useAsync } from "../api/hooks";
import type { Provider } from "../api/types";

export function ProvidersPage() {
  const { data: providers, error, loading, reload } = useAsync(
    () => api.get<Provider[]>("/providers"),
    []
  );
  const [name, setName] = useState("");
  const [litellmModel, setLitellmModel] = useState("");
  const [apiBase, setApiBase] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [verificationCapable, setVerificationCapable] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (!name.trim() || !litellmModel.trim()) {
      setFormError("Name and model id are required.");
      return;
    }
    setSubmitting(true);
    try {
      await api.post("/providers", {
        name,
        litellm_model: litellmModel,
        api_base: apiBase || null,
        api_key: apiKey || null,
        is_verification_capable: verificationCapable,
      });
      setName("");
      setLitellmModel("");
      setApiBase("");
      setApiKey("");
      reload();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function remove(id: string) {
    if (!confirm("Delete this provider?")) return;
    await api.del(`/providers/${id}`);
    reload();
  }

  return (
    <div className="page">
      <h1>LLM Providers</h1>
      <p className="muted">
        Add any LLM by configuring a LiteLLM model string + optional endpoint/key - no hardcoded
        provider list (PRD 6.3). Examples: <code>anthropic/claude-sonnet-5</code>,{" "}
        <code>openai/gpt-4o</code>, <code>ollama/llama3</code>.
      </p>

      <section className="card">
        <h2>New provider</h2>
        <form onSubmit={submit}>
          <div className="field-row">
            <label>
              Display name
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Claude Sonnet" />
            </label>
            <label>
              LiteLLM model
              <input
                value={litellmModel}
                onChange={(e) => setLitellmModel(e.target.value)}
                placeholder="anthropic/claude-sonnet-5"
              />
            </label>
          </div>
          <div className="field-row">
            <label>
              Custom API base (optional, for self-hosted/OpenAI-compatible endpoints)
              <input value={apiBase} onChange={(e) => setApiBase(e.target.value)} placeholder="https://..." />
            </label>
            <label>
              API key (optional, stored encrypted)
              <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} />
            </label>
          </div>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={verificationCapable}
              onChange={(e) => setVerificationCapable(e.target.checked)}
            />
            Eligible to power verification agents / act as arbiter
          </label>

          {formError && <p className="error">{formError}</p>}
          <div className="actions">
            <button type="submit" disabled={submitting}>
              {submitting ? "Adding..." : "Add provider"}
            </button>
          </div>
        </form>
      </section>

      <section>
        <h2>Configured providers</h2>
        {loading && <p>Loading...</p>}
        {error && <p className="error">{error}</p>}
        {providers?.length === 0 && <p className="muted">No providers yet.</p>}
        <table className="table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Model</th>
              <th>API base</th>
              <th>Verification-capable</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {providers?.map((p) => (
              <tr key={p.id}>
                <td>{p.name}</td>
                <td>
                  <code>{p.litellm_model}</code>
                </td>
                <td>{p.api_base ?? "—"}</td>
                <td>{p.is_verification_capable ? "Yes" : "No"}</td>
                <td>
                  <button className="btn-danger-outline" onClick={() => remove(p.id)}>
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
