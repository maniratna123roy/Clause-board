"use client";

import { ArrowRight, BookOpenCheck, Eye, FileText, FolderOpen, MessageSquareText, ShieldCheck } from "lucide-react";
import Link from "next/link";

import { DashboardHero, StatCard, type Tone } from "@/components/dashboard/dashboard-hero";
import { CaseCard, InfoCard } from "@/components/dashboard/dashboard-ui";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/lib/api/hooks/use-dashboard";
import { useSession } from "@/lib/auth/session-provider";

const cardTones: Tone[] = ["ochre", "rose", "plum", "sky"];

export default function ReviewerDashboard() {
  const { me } = useSession();
  const { data, isLoading } = useDashboard();

  const sentence = data?.sentences[0] ?? "";
  const metrics = data?.metrics ?? {};
  const cases = data?.cases ?? [];
  const firstName = me?.name.split(" ")[0] ?? "";
  const cards = [
    { key: "cases", label: "Shared cases", icon: FolderOpen },
    { key: "files", label: "Files to read", icon: FileText },
  ].filter((item) => metrics[item.key] !== undefined);

  return (
    <div className="space-y-6">
      <DashboardHero
        eyebrow="Reviewer desk"
        title="Your reading desk."
        description={
          sentence ||
          (firstName
            ? `${firstName}, you can read and comment, and ask for changes. You can't edit, download or approve.`
            : "You can read and comment, and ask for changes.")
        }
        tone="ochre"
        icon={BookOpenCheck}
      >
        <Link
          href="/cases"
          className="group inline-flex h-9 items-center gap-1.5 rounded-full bg-teal px-4 text-[13px] font-medium text-white shadow-[0_10px_24px_-12px_rgba(155,57,34,0.9)] transition-all duration-200 hover:bg-baize"
        >
          Open shared cases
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
            <h2 className="text-[20px] text-graphite">Cases shared with you</h2>
            <span className="rounded-full bg-ochre-wash px-2.5 py-0.5 text-[12px] font-medium text-ochre">
              {cases.length} {cases.length === 1 ? "case" : "cases"}
            </span>
          </div>
          {isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-28 w-full rounded-2xl" />
              <Skeleton className="h-28 w-full rounded-2xl" />
            </div>
          ) : cases.length === 0 ? (
            <EmptyState message="No cases are shared with you yet." />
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
          <InfoCard title="What you can do" icon={MessageSquareText} tone="rose">
            <ul className="space-y-1.5">
              <li>· Read documents and their source files.</li>
              <li>· Leave comments on selected text.</li>
              <li>· Reply, resolve and ask for changes.</li>
            </ul>
          </InfoCard>
          <InfoCard title="Read-only by design" icon={ShieldCheck} tone="teal">
            <p className="flex items-start gap-2">
              <Eye size={14} className="mt-0.5 shrink-0" />
              Editing, downloads and approvals stay off for invited reviewers.
            </p>
          </InfoCard>
        </aside>
      </div>
    </div>
  );
}
