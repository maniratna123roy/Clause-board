import { CloudOff, Radio, Sparkles } from "lucide-react";

import { SyncStatus } from "@/components/editor/sync-status";

const states = [
  { state: "saved" as const, pending: 0, label: "saved", tone: "border-teal/30 bg-teal-wash/40" },
  { state: "saving" as const, pending: 0, label: "saving", tone: "border-sky/30 bg-sky-wash/40" },
  { state: "offline" as const, pending: 2, label: "offline", tone: "border-ochre/30 bg-ochre-wash/40" },
  { state: "conflict" as const, pending: 0, label: "conflict", tone: "border-rose/30 bg-rose-wash/40" },
  { state: "access-removed" as const, pending: 0, label: "removed", tone: "border-oxblood/30 bg-oxblood-wash/50" },
];

export function EditingExhibit() {
  return (
    <div className="hover-lift overflow-hidden rounded-[26px] border border-rule bg-sheet shadow-[0_24px_60px_-42px_rgba(12,12,12,0.55)]">
      <div className="flex items-center gap-2.5 border-b border-rule bg-sky-wash px-5 py-3">
        <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-sky text-white">
          <Radio size={15} strokeWidth={1.75} />
        </span>
        <p className="text-[13px] font-medium text-graphite">Connection and save states</p>
      </div>
      <div className="space-y-4 p-5">
        <ul className="grid gap-2.5 sm:grid-cols-2">
          {states.map((item) => (
            <li
              key={item.label}
              className={`rounded-xl border px-3 py-2.5 transition-transform duration-200 hover:-translate-y-0.5 ${item.tone}`}
            >
              <SyncStatus state={item.state} pendingCount={item.pending} savedAt="12:04" unsavedCount={2} />
            </li>
          ))}
        </ul>
        <div className="rounded-2xl border border-rule bg-ochre-wash p-4">
          <p className="flex items-center gap-1.5 text-[12px] font-medium uppercase tracking-[0.08em] text-slate">
            <CloudOff size={13} className="text-ochre" />
            Waiting changes in the outbox
          </p>
          <ul className="mt-2.5 space-y-2 font-serif text-[15px]">
            <li className="rounded-xl border-l-4 border-ochre bg-sheet/80 px-3 py-1.5">
              Clause 2: &ldquo;shall not exceed INR 4,000,000&rdquo;
            </li>
            <li className="rounded-xl border-l-4 border-ochre bg-sheet/80 px-3 py-1.5">
              Clause 3: &ldquo;notice period of 30 days&rdquo;
            </li>
          </ul>
          <p className="mt-2 flex items-center gap-1.5 text-[12px] text-slate">
            <Sparkles size={12} className="text-plum" />
            Sent in order when the connection returns.
          </p>
        </div>
      </div>
    </div>
  );
}
