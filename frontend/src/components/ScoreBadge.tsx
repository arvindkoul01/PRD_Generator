export function ScoreBadge({ score, degraded }: { score: number | null; degraded?: boolean }) {
  if (score === null) {
    return <span className="badge badge-neutral">not verified</span>;
  }
  const cls = score >= 80 ? "badge-good" : score >= 50 ? "badge-warn" : "badge-bad";
  return (
    <span className={`badge ${cls}`} title={degraded ? "Composite score is degraded: not all agents succeeded" : undefined}>
      {Math.round(score)}
      {degraded ? "*" : ""}
    </span>
  );
}
