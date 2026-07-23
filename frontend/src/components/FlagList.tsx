import type { ReviewFlag } from "../api/types";

export function FlagList({ flags }: { flags: ReviewFlag[] }) {
  if (flags.length === 0) return null;
  return (
    <ul className="flag-list">
      {flags.map((f, i) => (
        <li key={i} className={f.kind === "disagreement" ? "flag-disagreement" : "flag-single-source"}>
          {f.kind === "disagreement" ? (
            <>
              <strong>Model disagreement</strong> ({f.providers.join(" vs ")}): "{f.statement}" vs "
              {f.competing_statement}"
            </>
          ) : (
            <>
              <strong>Single-source claim</strong> ({f.providers.join(", ")}): "{f.statement}"
            </>
          )}
        </li>
      ))}
    </ul>
  );
}
