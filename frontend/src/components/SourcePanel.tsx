import type { SourceRef } from "../api/types";

export function SourcePanel({ sources }: { sources: SourceRef[] }) {
  if (sources.length === 0) {
    return <p className="muted">No sources retrieved for this section.</p>;
  }
  return (
    <ul className="source-list">
      {sources.map((s, i) => (
        <li key={i} className={s.source_type === "internal" ? "source-internal" : "source-external"}>
          <span className="source-type-tag">{s.source_type}</span>
          <strong>{s.title}</strong>
          {!s.is_latest_version && <span className="badge badge-warn">stale version</span>}
          <div className="excerpt">{s.excerpt}</div>
        </li>
      ))}
    </ul>
  );
}
