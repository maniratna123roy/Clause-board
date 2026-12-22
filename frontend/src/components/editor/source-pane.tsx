"use client";

import { X } from "lucide-react";
import { useState } from "react";

import { SourceViewer } from "@/components/evidence/source-viewer";
import { useCaseTree } from "@/lib/api/hooks/use-cases";

export function SourcePane({
  caseId,
  originFileId,
  cite,
  onClose,
}: {
  caseId: string;
  originFileId?: string | null;
  cite?: string;
  onClose: () => void;
}) {
  const { data } = useCaseTree(caseId);
  const files = data?.files ?? [];
  const [selected, setSelected] = useState<string>(originFileId ?? "");
  const active = selected || originFileId || files[0]?.id || "";
  const current = files.find((file) => file.id === active);
  return (
    <div className="fixed inset-0 z-40 flex">
      <button
        type="button"
        aria-label="Close source pane"
        onClick={onClose}
        className="animate-pop-in absolute inset-0 bg-graphite/40"
      />
      <aside className="animate-slide-in-left relative z-10 flex h-full w-[380px] max-w-[92vw] flex-col border-r border-rule bg-sheet shadow-[18px_0_50px_-24px_rgba(12,12,12,0.55)]">
        <div className="flex items-center justify-between border-b border-rule px-4 py-3.5">
          <div>
            <p className="text-[11px] font-medium uppercase tracking-[0.12em] text-teal">Source</p>
            <h2 className="text-[18px] leading-tight">Reference file</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close source pane"
            className="flex h-8 w-8 items-center justify-center rounded-full text-slate transition-all duration-200 hover:rotate-90 hover:bg-rose-wash hover:text-rose"
          >
            <X size={16} />
          </button>
        </div>
        <div className="border-b border-rule px-4 py-3">
          <label className="text-[12px] text-slate" htmlFor="source-selector">
            Source file
          </label>
          <select
            id="source-selector"
            value={active}
            onChange={(event) => setSelected(event.target.value)}
            className="mt-1 h-9 w-full rounded-full border border-rule bg-paper px-3 text-[13px] focus:border-baize focus:outline-none"
          >
            <option value="">Choose a source file</option>
            {files.map((file) => (
              <option key={file.id} value={file.id}>
                {file.filename}
              </option>
            ))}
          </select>
          {current ? (
            <p className="mt-2 inline-flex rounded-full bg-teal-wash px-2 py-0.5 text-[11px] font-medium text-teal">
              {current.status === "superseded" ? "Older version" : "Current"}
            </p>
          ) : null}
        </div>
        <div className="flex-1 overflow-y-auto bg-paper/50">
          {active ? (
            <SourceViewer fileId={active} cite={cite} filename={current?.filename} />
          ) : (
            <p className="p-4 text-[13px] text-slate">No source files on this case.</p>
          )}
        </div>
      </aside>
    </div>
  );
}
