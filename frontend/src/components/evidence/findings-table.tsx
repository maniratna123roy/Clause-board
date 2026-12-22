"use client";

import Link from "next/link";
import { useState } from "react";

import { CorrectionDialog } from "@/components/evidence/correction-dialog";
import { Chip } from "@/components/ui/chip";
import { EmptyState } from "@/components/ui/empty-state";
import type { CaseDetail, FindingField, FindingRowView } from "@/lib/api/client";
import { useCan } from "@/lib/auth/use-can";

function fieldTone(status: string) {
  if (status === "Single source") return "baize" as const;
  if (status === "Different values") return "ochre" as const;
  return "slate" as const;
}

function originLabel(origin: string) {
  if (origin === "extracted") return "Document";
  if (origin === "lawyer_correction") return "Lawyer correction";
  if (origin === "demo_suggestion") return "Demo suggestion";
  return origin;
}

export function FindingsTable({
  caseId,
  caseData,
  fields,
  onCorrect,
  onConfirm,
  busy,
}: {
  caseId: string;
  caseData: CaseDetail | undefined;
  fields: FindingField[];
  onCorrect: (finding: FindingRowView, value: string, reason: string) => void;
  onConfirm: (findingId: string) => void;
  busy?: boolean;
}) {
  const { can } = useCan(caseData?.allowed_actions);
  const canCorrect = can("doc.edit");
  const canConfirm = can("review.approve");
  const [editing, setEditing] = useState<FindingRowView | null>(null);

  if (fields.length === 0) {
    return <EmptyState message="No findings yet. Run extraction on this case to fill the review table." />;
  }

  return (
    <div className="space-y-8">
      {fields.map((field) => (
        <section key={field.field_key}>
          <div className="flex flex-wrap items-center gap-2 border-b border-rule-strong pb-2">
            <h2 className="text-[18px]">{field.label}</h2>
            <Chip tone={fieldTone(field.status)}>{field.status}</Chip>
            {field.status === "Unknown" ? (
              <span className="text-[13px] text-slate">
                No document states a value. It is never shown as zero.
              </span>
            ) : null}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr className="border-b border-rule text-left text-slate">
                  <th className="px-2 py-2 font-medium">Value</th>
                  <th className="px-2 py-2 font-medium">Supplied by</th>
                  <th className="px-2 py-2 font-medium">Source</th>
                  <th className="px-2 py-2 font-medium">Quoted sentence</th>
                  <th className="px-2 py-2 font-medium">Approval</th>
                  <th className="px-2 py-2 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {field.rows.map((row) => (
                  <tr key={row.id} className="border-b border-rule align-top">
                    <td className="px-2 py-2.5 font-medium text-graphite">
                      {row.value_raw}
                      {row.kind === "unknown" ? (
                        <>
                          {" "}
                          <Chip tone="slate">Unknown</Chip>
                        </>
                      ) : null}
                    </td>
                    <td className="px-2 py-2.5">
                      <span>{originLabel(row.origin)}</span>
                      {row.author_name ? (
                        <span className="block text-[12px] text-slate">
                          by {row.author_name}
                        </span>
                      ) : null}
                      {row.reason ? (
                        <span className="block text-[12px] text-slate">{row.reason}</span>
                      ) : null}
                    </td>
                    <td className="px-2 py-2.5">
                      <span className="block">{row.source_filename ?? "—"}</span>
                      {row.source_version ? (
                        <Chip tone={row.source_version === "Current" ? "baize" : "ochre"}>
                          {row.source_version}
                        </Chip>
                      ) : null}
                    </td>
                    <td className="max-w-xs px-2 py-2.5">
                      {row.quote ? (
                        <details>
                          <summary className="cursor-pointer font-serif text-[14px]">
                            {row.quote.slice(0, 64)}
                            {row.quote.length > 64 ? "…" : ""}
                          </summary>
                          <p className="mt-1 font-serif text-[14px] leading-[1.6] text-graphite">
                            {row.quote}
                          </p>
                        </details>
                      ) : (
                        <span className="text-slate">—</span>
                      )}
                    </td>
                    <td className="px-2 py-2.5">
                      <Chip tone={row.confirmed ? "baize" : "slate"}>
                        {row.confirmed ? "Confirmed by partner" : "Not approved"}
                      </Chip>
                    </td>
                    <td className="px-2 py-2.5">
                      <div className="flex flex-col gap-1">
                        {row.source_file_id ? (
                          <Link
                            href={`/cases/${caseId}/sources/${row.source_file_id}${
                              row.source_block_id ? `?block=${row.source_block_id}` : ""
                            }`}
                            className="text-baize underline underline-offset-4"
                          >
                            Open source
                          </Link>
                        ) : null}
                        {canCorrect ? (
                          <button
                            type="button"
                            className="text-left text-baize underline underline-offset-4"
                            onClick={() => setEditing(row)}
                          >
                            Correct
                          </button>
                        ) : null}
                        {canConfirm && !row.confirmed && row.origin !== "lawyer_correction" ? (
                          <button
                            type="button"
                            className="text-left text-baize underline underline-offset-4"
                            onClick={() => onConfirm(row.id)}
                          >
                            Confirm
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ))}
      <CorrectionDialog
        key={editing?.id ?? "none"}
        finding={editing}
        busy={busy}
        onClose={() => setEditing(null)}
        onSubmit={(value, reason) => {
          if (editing) onCorrect(editing, value, reason);
          setEditing(null);
        }}
      />
      {canCorrect ? null : (
        <p className="text-[12px] text-slate">
          Corrections and confirmations need an editor or partner role.
        </p>
      )}
    </div>
  );
}
