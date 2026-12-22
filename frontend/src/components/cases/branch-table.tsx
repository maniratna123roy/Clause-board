"use client";

import Link from "next/link";

import { Chip } from "@/components/ui/chip";
import { Cell, Row, Table } from "@/components/ui/table";
import type { Branch, DocumentSummary } from "@/lib/api/client";
import { shortHash } from "@/lib/utils/format";

export function BranchTable({
  caseId,
  documents,
  branches,
  selectedDocId,
  onSelectDoc,
}: {
  caseId: string;
  documents: DocumentSummary[];
  branches: Branch[];
  selectedDocId: string;
  onSelectDoc: (docId: string) => void;
}) {
  if (documents.length === 0) {
    return <p className="text-[14px] text-slate">No documents on this case yet.</p>;
  }
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {documents.map((doc) => (
          <button
            key={doc.id}
            type="button"
            onClick={() => onSelectDoc(doc.id)}
            className={
              doc.id === selectedDocId
                ? "rounded-full border border-baize bg-baize-wash px-4 py-1.5 text-[13px] text-baize"
                : "rounded-full border border-rule px-4 py-1.5 text-[13px] text-slate hover:text-graphite"
            }
          >
            {doc.title}
          </button>
        ))}
      </div>
      {branches.length === 0 ? (
        <p className="text-[14px] text-slate">Choose a document to see its branches.</p>
      ) : (
        <Table head={["Branch", "Head version", "Started from", "Status", ""]}>
          {branches.map((branch) => (
            <Row key={branch.id}>
              <Cell>
                <span className="font-medium text-graphite">{branch.name}</span>
                {branch.name === "main" ? (
                  <>
                    {" "}
                    <Chip tone="baize">Main</Chip>
                  </>
                ) : null}
              </Cell>
              <Cell>
                <span className="font-mono text-[12px]">
                  {branch.head_revision_id ? shortHash(branch.head_revision_id, 8) : "—"}
                </span>
              </Cell>
              <Cell>
                <span className="font-mono text-[12px] text-slate">
                  {branch.created_from_revision_id
                    ? shortHash(branch.created_from_revision_id, 8)
                    : "—"}
                </span>
              </Cell>
              <Cell>
                <span className="text-[13px] text-slate">
                  {branch.name === "main" ? "Saved version" : "Working branch"}
                </span>
              </Cell>
              <Cell>
                <Link
                  href={`/cases/${caseId}/docs/${selectedDocId}?branch=${branch.id}`}
                  className="text-[13px] text-baize underline underline-offset-4"
                >
                  Open editor
                </Link>
              </Cell>
            </Row>
          ))}
        </Table>
      )}
    </div>
  );
}
