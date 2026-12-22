"use client";

import { ArrowRight, BriefcaseBusiness, FileText, FolderOpen, Mail, ShieldAlert, ShieldCheck, Users } from "lucide-react";
import Link from "next/link";

import { DashboardHero, StatCard, type Tone } from "@/components/dashboard/dashboard-hero";
import { CaseCard, InfoCard, QuickLink } from "@/components/dashboard/dashboard-ui";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboard } from "@/lib/api/hooks/use-dashboard";
import { useSession } from "@/lib/auth/session-provider";

const cardTones: Tone[] = ["plum", "teal", "sky", "ochre"];

export default function PartnerDashboard() {
  const { me } = useSession();
  const { data, isLoading } = useDashboard();

  const sentence = data?.sentences[0] ?? "";
  const metrics = data?.metrics ?? {};
  const cases = data?.cases ?? [];
  const alerts = data?.alerts ?? [];
  const cards = [
    { key: "cases", label: "Cases", icon: FolderOpen },
    { key: "files", label: "Files", icon: FileText },
    { key: "people", label: "People", icon: Users },
    { key: "pending_invitations", label: "Pending invitations", icon: Mail },
  ].filter((item) => metrics[item.key] !== undefined);

  return (
    <div className="space-y-6">
      <DashboardHero
        eyebrow="Partner desk"
        title={`Your docket at ${me?.firm_name ?? "your firm"}.`}
        description={sentence || "Here is the state of your firm, cases and people."}
        tone="plum"
        icon={BriefcaseBusiness}
      >
        <Link
          href="/cases"
          className="group inline-flex h-9 items-center gap-1.5 rounded-full bg-teal px-4 text-[13px] font-medium text-white shadow-[0_10px_24px_-12px_rgba(155,57,34,0.9)] transition-all duration-200 hover:bg-baize"
        >
          Open cases
          <ArrowRight size={14} className="transition-transform duration-200 group-hover:translate-x-1" />
        </Link>
        <Link
          href="/firm"
          className="inline-flex h-9 items-center gap-1.5 rounded-full border border-rule-strong bg-sheet px-4 text-[13px] font-medium text-graphite transition-all duration-200 hover:border-plum hover:bg-plum-wash hover:text-plum"
        >
          People &amp; invites
        </Link>
      </DashboardHero>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {cardTones.map((tone) => (
            <Skeleton key={tone} className="h-[132px] w-full rounded-2xl" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {cards.map((item, index) => (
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
      )}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-[20px] text-graphite">Your cases</h2>
            <span className="rounded-full bg-baize-wash px-2.5 py-0.5 text-[12px] font-medium text-baize">
              {cases.length} {cases.length === 1 ? "case" : "cases"}
            </span>
          </div>
          {isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-28 w-full rounded-2xl" />
              <Skeleton className="h-28 w-full rounded-2xl" />
            </div>
          ) : cases.length === 0 ? (
            <EmptyState message="No cases yet. Cases you create appear only for the people you add." />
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
          <InfoCard title="Partner controls" icon={ShieldCheck} tone="teal">
            <ul className="space-y-1.5">
              <li>· Create cases and add clients.</li>
              <li>· Invite partners and editors to the firm.</li>
              <li>· Approve and merge reviewed versions.</li>
              <li>· Deactivate a member and cut access at once.</li>
            </ul>
          </InfoCard>
          <QuickLink
            href="/firm"
            label="Manage people"
            description="Roles, invitations and clients."
            icon={Users}
            tone="sky"
          />
          {alerts.length > 0 ? (
            <InfoCard title="Access alerts" icon={ShieldAlert} tone="rose">
              <p>
                {alerts.length} denied access {alerts.length === 1 ? "attempt was" : "attempts were"}{" "}
                recorded on your account. Nothing outside your cases was shown.
              </p>
            </InfoCard>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
