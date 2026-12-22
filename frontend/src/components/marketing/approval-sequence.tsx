import { BadgeCheck, GitMerge, ListChecks, Send } from "lucide-react";

import { Stamp } from "@/components/brand/stamp";

const steps = [
  { icon: Send, title: "Request review", body: "Pick a source branch and a target branch.", tile: "bg-sky" },
  { icon: ListChecks, title: "Resolve differences", body: "Keep ours, keep theirs, or write the combined text.", tile: "bg-ochre" },
  { icon: BadgeCheck, title: "Partner approves two specific versions", body: "The approval is tied to the combined text hash.", tile: "bg-teal" },
  { icon: GitMerge, title: "Merge", body: "One transaction creates a merge version with two parents.", tile: "bg-plum" },
];

export function ApprovalSequence() {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <ol className="space-y-3 lg:col-span-6">
        {steps.map((step, index) => {
          const Icon = step.icon;
          return (
            <li
              key={step.title}
              className="hover-lift group flex gap-3.5 rounded-2xl border border-rule bg-sheet p-4 hover:border-teal/40"
            >
              <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${step.tile} text-white shadow-[0_8px_18px_-10px_rgba(12,12,12,0.7)] transition-transform duration-300 group-hover:-rotate-6`}>
                <Icon size={16} strokeWidth={1.75} />
              </span>
              <div>
                <p className="flex flex-wrap items-center gap-2 text-[15px] font-medium text-graphite">
                  <span className="font-mono text-[11px] text-slate">0{index + 1}</span>
                  {step.title}
                </p>
                <p className="mt-0.5 text-[13px] leading-relaxed text-slate">{step.body}</p>
              </div>
            </li>
          );
        })}
      </ol>
      <div className="grid gap-4 rounded-[26px] border border-rule bg-baize-wash p-5 sm:grid-cols-2 lg:col-span-6">
        <div className="flex flex-col items-center justify-center rounded-2xl border border-baize/20 bg-sheet/80 p-4 transition-transform duration-300 hover:-translate-y-1">
          <Stamp approverName="Maya Sen" resultHash="9f3c1a72" createdAt="2026-12-22" />
          <p className="mt-2 text-center text-[12px] text-slate">Approved for these versions</p>
        </div>
        <div className="flex flex-col items-center justify-center rounded-2xl border border-rule bg-sheet/70 p-4">
          <Stamp approverName="Superseded" resultHash="" superseded caption="Superseded: branch changed" />
          <p className="mt-2 text-center text-[12px] leading-relaxed text-slate">
            If either draft changes after approval, the approval stops applying.
          </p>
        </div>
      </div>
    </div>
  );
}
