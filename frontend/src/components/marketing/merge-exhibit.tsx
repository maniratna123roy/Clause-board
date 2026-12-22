import { GitMerge } from "lucide-react";

import { RevisionGraph } from "@/components/cases/revision-graph";
import type { Branch, RevisionSummary } from "@/lib/api/client";

const branches: Branch[] = [
  { id: "main", name: "main", head_revision_id: "r1", created_from_revision_id: null },
  { id: "arjun", name: "arjun-liability", head_revision_id: "r3", created_from_revision_id: "r1" },
  { id: "nisha", name: "nisha-liability", head_revision_id: "r4", created_from_revision_id: "r1" },
];

const revisions: RevisionSummary[] = [
  {
    id: "r1", document_id: "d", branch_id: "main", branch_name: "main", kind: "import",
    author_id: null, author_name: "Maya Sen", note: "Imported", content_hash: "a1b2c3d4",
    created_at: "2026-12-22T09:00:00Z", parents: [],
  },
  {
    id: "r2", document_id: "d", branch_id: "main", branch_name: "main", kind: "autosave",
    author_id: null, author_name: "Maya Sen", note: "Saved version", content_hash: "b2c3d4e5",
    created_at: "2026-12-22T09:10:00Z", parents: ["r1"],
  },
  {
    id: "r3", document_id: "d", branch_id: "arjun", branch_name: "arjun-liability", kind: "autosave",
    author_id: null, author_name: "Arjun Mehta", note: "Cap to 4,000,000", content_hash: "c3d4e5f6",
    created_at: "2026-12-22T09:20:00Z", parents: ["r2"],
  },
  {
    id: "r4", document_id: "d", branch_id: "nisha", branch_name: "nisha-liability", kind: "autosave",
    author_id: null, author_name: "Nisha Verma", note: "Cap to 5,000,000", content_hash: "d4e5f6a7",
    created_at: "2026-12-22T09:30:00Z", parents: ["r2"],
  },
  {
    id: "r5", document_id: "d", branch_id: "main", branch_name: "main", kind: "merge",
    author_id: null, author_name: "Maya Sen", note: "Merged approved branches", content_hash: "9f3c1a72",
    created_at: "2026-12-22T10:00:00Z", parents: ["r4", "r3"],
  },
];

export function MergeExhibit() {
  return (
    <div className="hover-lift overflow-hidden rounded-[26px] border border-rule bg-sheet shadow-[0_24px_60px_-42px_rgba(12,12,12,0.55)]">
      <div className="flex items-center gap-2.5 border-b border-rule bg-plum-wash px-5 py-3">
        <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-plum text-white">
          <GitMerge size={15} strokeWidth={1.75} />
        </span>
        <p className="text-[13px] font-medium text-graphite">Three-way comparison · liability cap</p>
      </div>
      <div className="grid gap-6 p-5 lg:grid-cols-2">
        <div className="overflow-hidden rounded-2xl border border-rule">
          <table className="w-full border-collapse text-[13px]">
            <thead>
              <tr className="bg-paper/70 text-left text-[11px] uppercase tracking-[0.08em] text-slate">
                <th className="px-3 py-2 font-medium">Clause</th>
                <th className="px-3 py-2 font-medium">Starting copy</th>
                <th className="px-3 py-2 font-medium">Arjun</th>
                <th className="px-3 py-2 font-medium">Nisha</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-rule transition-colors hover:bg-paper/60">
                <td className="px-3 py-2.5 font-medium">Effective date</td>
                <td className="px-3 py-2.5 text-slate">15 June 2027</td>
                <td className="px-3 py-2.5">Unchanged</td>
                <td className="px-3 py-2.5">Unchanged</td>
              </tr>
              <tr className="border-t border-rule bg-ochre-wash/60 align-top">
                <td className="px-3 py-2.5 font-medium">Liability cap</td>
                <td className="px-3 py-2.5 text-slate">INR 3,000,000</td>
                <td className="px-3 py-2.5 font-medium" style={{ color: "var(--teal)" }}>
                  INR 4,000,000
                </td>
                <td className="px-3 py-2.5 font-medium" style={{ color: "var(--plum)" }}>
                  INR 5,000,000
                </td>
              </tr>
              <tr className="border-t border-rule transition-colors hover:bg-paper/60 align-top">
                <td className="px-3 py-2.5 font-medium">Notice</td>
                <td className="px-3 py-2.5 text-slate">Not stated</td>
                <td className="px-3 py-2.5">Unchanged</td>
                <td className="px-3 py-2.5 font-medium" style={{ color: "var(--plum)" }}>
                  New notice clause
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div>
          <p className="inline-flex items-center gap-1.5 rounded-full bg-ochre-wash px-3 py-1 text-[12px] font-medium text-ochre">
            Liability cap row: needs your decision
          </p>
          <div className="mt-3 rounded-2xl border border-rule bg-paper p-3">
            <RevisionGraph branches={branches} revisions={revisions} />
          </div>
        </div>
      </div>
    </div>
  );
}
