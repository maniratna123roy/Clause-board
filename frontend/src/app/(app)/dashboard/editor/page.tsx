"use client";

import { ArrowRight, FileText, FolderOpen, GitBranch, PencilLine, Send, UserRound } from "lucide-react";
import Link from "next/link";

import { DashboardHero, StatCard, type Tone } from "@/components/dashboard/dashboard-hero";
import { CaseCard, InfoCard } from "@/components/dashboard/dashboard-ui";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/lib/api/hooks/use-dashboard";
import { useSession } from "@/lib/auth/session-provider";

const cardTones: Tone[] = ["sky", "teal", "plum", "ochre"];

const steps = [
  { icon: GitBranch, label: "Start a branch", body: "Keep your draft separate from main." },
  { icon: PencilLine, label: "Edit with your team", body: "Changes save as you type and merge live." },
  { icon: Send, label: "Request review", body: "A partner approves the exact versions." },
];

export default function EditorDashboard() {
  const { me } = useSession();
  const { data, isLoading } = useDashboard();

  const sentence = data?.sentences[0] ?? "";
  const metrics = data?.metrics ?? {};
  const cases = data?.cases ?? [];
  const firstName = me?.name.split(" ")[0];
  const cards = [
    { key: "cases", label: "Cases", icon: FolderOpen },
    { key: "files", label: "Files", icon: FileText },
  ].filter((item) => metrics[item.key] !== undefined);

  return (
    <div className="space-y-6">
      <DashboardHero
        eyebrow="Editor desk"
        title={firstName ? `${firstName}'s worklist.` : "Your worklist."}
        description={
          sentence ||
          "You can edit documents on the cases a partner assigned to you."
        }
        tone="sky"
        icon={UserRound}
      >
        <Link
          href="/cases"
          className="group inline-flex h-9 items-center gap-1.5 rounded-full bg-teal px-4 text-[13px] font-medium text-white shadow-[0_10px_24px_-12px_rgba(155,57,34,0.9)] transition-all duration-200 hover:bg-baize"
        >
          Open my cases
          <ArrowRight size={14} className="transition-transform duration-200 group-hover:translate-x-1" />
        </Link>
      </DashboardHero>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {isLoading
          ? cardTones.slice(0, 2).map((tone) => (
              <Skeleton key={tone} className="h-[132px] w-full rounded-2xl" />
            ))
          : cards.map((item, index) => (
              <StatCard
                key={item.key}
                label={item.label}
                value={metrics[item.key]}
                icon={item.icon}
                tone={cardTones[index % cardTones.length]}
                index={index}
              />
            ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-[20px] text-graphite">Assigned cases</h2>
            <span className="rounded-full bg-sky-wash px-2.5 py-0.5 text-[12px] font-medium text-sky">
              {cases.length} {cases.length === 1 ? "case" : "cases"}
            </span>
          </div>
          {isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-28 w-full rounded-2xl" />
              <Skeleton className="h-28 w-full rounded-2xl" />
            </div>
          ) : cases.length === 0 ? (
            <EmptyState message="No cases are assigned to you yet." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {cases.map((c, index) => (
                <CaseCard
                  key={c.id}
                  id={c.id}
                  code={c.code}
                  name={c.name}
                  tone={cardTones[index % cardTones.length]}
                  index={index}
                />
              ))}
            </div>
          )}
        </section>

        <aside className="space-y-4">
          <InfoCard title="How your work flows" icon={Send} tone="plum">
            <ol className="space-y-3">
              {steps.map((step, index) => {
                const Icon = step.icon;
                return (
                  <li key={step.label} className="flex gap-2.5">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-plum-wash text-[11px] font-semibold text-plum">
                      {index + 1}
                    </span>
                    <span>
                      <span className="flex items-center gap-1.5 font-medium text-graphite">
                        <Icon size={13} strokeWidth={1.75} />
                        {step.label}
                      </span>
                      <span className="block text-[12px] text-slate">{step.body}</span>
                    </span>
                  </li>
                );
              })}
            </ol>
          </InfoCard>
          <InfoCard title="Your permissions" icon={PencilLine} tone="teal">
            <p>You can edit text, upload files, create branches, comment and ask AI for suggestions.</p>
            <p className="mt-2">Approving and merging stay with a partner on each case.</p>
          </InfoCard>
        </aside>
      </div>
    </div>
  );
}
