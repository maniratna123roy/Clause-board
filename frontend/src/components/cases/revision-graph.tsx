import type { Branch, RevisionSummary } from "@/lib/api/client";
import { shortHash } from "@/lib/utils/format";

export function RevisionGraph({
  branches,
  revisions,
}: {
  branches: Branch[];
  revisions: RevisionSummary[];
}) {
  if (branches.length === 0) return null;
  const lanes = branches.slice(0, 6);
  const laneHeight = 58;
  const nodeGap = 46;
  const laneOfRevision = new Map<string, string>();
  for (const revision of revisions) laneOfRevision.set(revision.id, revision.branch_id);
  const laneIndex = new Map(lanes.map((branch, index) => [branch.id, index]));
  const position = new Map<string, { x: number; y: number }>();
  for (const branch of lanes) {
    const own = revisions
      .filter((revision) => revision.branch_id === branch.id)
      .reverse();
    own.forEach((revision, order) => {
      position.set(revision.id, {
        x: 90 + order * nodeGap,
        y: 26 + (laneIndex.get(branch.id) ?? 0) * laneHeight,
      });
    });
  }
  const width = Math.max(360, 120 + Math.max(0, revisions.length) * nodeGap);
  const height = lanes.length * laneHeight + 24;
  const edges: { from: string; to: string }[] = [];
  for (const revision of revisions) {
    for (const parent of revision.parents) {
      if (position.has(parent) && position.has(revision.id)) {
        edges.push({ from: parent, to: revision.id });
      }
    }
  }
  return (
    <div className="overflow-x-auto">
      <svg width={width} height={height} role="img" aria-label="Branch revision graph">
        {lanes.map((branch, index) => {
          const y = 26 + index * laneHeight;
          return (
            <g key={branch.id}>
              <line
                x1="24"
                y1={y}
                x2={width - 16}
                y2={y}
                stroke="var(--rule)"
                strokeWidth="1.25"
              />
              <text
                x="24"
                y={y - 10}
                fontSize="11"
                fill="var(--slate)"
                fontFamily="var(--font-sans)"
              >
                {branch.name}
              </text>
            </g>
          );
        })}
        {edges.map((edge, index) => {
          const from = position.get(edge.from);
          const to = position.get(edge.to);
          if (!from || !to) return null;
          return (
            <line
              key={`${edge.from}-${edge.to}-${index}`}
              x1={from.x}
              y1={from.y}
              x2={to.x}
              y2={to.y}
              stroke="var(--slate)"
              strokeWidth="1.25"
            />
          );
        })}
        {revisions.map((revision) => {
          const point = position.get(revision.id);
          if (!point) return null;
          const isMerge = revision.kind === "merge";
          return (
            <g key={revision.id}>
              <circle
                cx={point.x}
                cy={point.y}
                r={isMerge ? 6.5 : 5}
                fill={isMerge ? "var(--baize-wash)" : "var(--sheet)"}
                stroke={isMerge ? "var(--baize)" : "var(--graphite)"}
                strokeWidth="1.25"
              >
                <title>{`${revision.branch_name}: ${revision.note || revision.kind} (${shortHash(revision.content_hash, 6)})`}</title>
              </circle>
              {isMerge ? (
                <text
                  x={point.x + 9}
                  y={point.y + 4}
                  fontSize="10"
                  fill="var(--baize)"
                  fontFamily="var(--font-sans)"
                >
                  merge
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
