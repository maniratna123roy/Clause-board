"use client";

import { Download, Info } from "lucide-react";
import { useState } from "react";

import { api } from "@/lib/api/client";

export function ExportMenu({
  docId,
  revisionId,
  approved,
}: {
  docId: string;
  revisionId?: string;
  approved: boolean;
}) {
  const [showNote, setShowNote] = useState(false);
  return (
    <div className="relative flex items-center gap-1.5">
      <a
        href={api.exportUrl(docId, revisionId)}
        className="inline-flex h-8 items-center gap-1.5 rounded-full border border-rule-strong bg-sheet px-3 text-[13px] font-medium text-graphite transition-all duration-200 hover:border-baize hover:bg-baize-wash hover:text-baize"
      >
        <Download size={14} strokeWidth={1.75} />
        Export .docx
      </a>
      <span
        title={approved ? "Approved" : "UNAPPROVED DRAFT"}
        className={
          approved
            ? "rounded-full bg-baize-wash px-2 py-0.5 text-[11px] font-medium text-baize"
            : "rounded-full bg-ochre-wash px-2 py-0.5 text-[11px] font-medium text-ochre"
        }
      >
        {approved ? "Approved" : "Draft"}
      </span>
      <button
        type="button"
        aria-label="What is kept in the Word file"
        onClick={() => setShowNote((value) => !value)}
        className="flex h-8 w-8 items-center justify-center rounded-full text-slate transition-colors hover:bg-plum-wash hover:text-plum"
      >
        <Info size={15} strokeWidth={1.75} />
      </button>
      {showNote ? (
        <div className="animate-pop-in absolute right-0 top-10 z-20 w-72 rounded-2xl border border-rule bg-sheet p-4 text-[13px] shadow-[0_18px_44px_-18px_rgba(12,12,12,0.4)]">
          <p className="font-medium text-graphite">What is and isn&apos;t kept</p>
          <p className="mt-2 text-slate">
            Headings, lists, bold, italic and Hindi text survive. Comments, AI notes and
            tracked changes stay in Clauseboard. The header reads Approved only for an
            approved merge version; everything else is marked UNAPPROVED DRAFT.
          </p>
        </div>
      ) : null}
    </div>
  );
}
