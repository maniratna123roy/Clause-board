"use client";

import { notFound } from "next/navigation";
import { use, type ReactNode } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import { Tabs } from "@/components/ui/tabs";
import { useCase } from "@/lib/api/hooks/use-cases";

export default function CaseLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);
  const { data: caseData, isLoading, isError } = useCase(caseId);

  if (isError) {
    notFound();
  }

  const tabs = [
    { label: "Documents", href: `/cases/${caseId}` },
    { label: "Team", href: `/cases/${caseId}/team` },
    { label: "Branches", href: `/cases/${caseId}/branches` },
    { label: "Reviews", href: `/cases/${caseId}/reviews` },
    { label: "Findings", href: `/cases/${caseId}/findings` },
    { label: "Context", href: `/cases/${caseId}/context` },
    { label: "Activity", href: `/cases/${caseId}/activity` },
  ];

  return (
    <div>
      {isLoading ? (
        <div className="space-y-2">
          <Skeleton className="h-4 w-64" />
          <Skeleton className="h-3 w-40" />
        </div>
      ) : caseData ? (
        <div>
          <h1 className="text-[28px]">{caseData.name}</h1>
          <p className="mt-1 text-[13px] text-slate">
            {caseData.code} · {caseData.client_name}
          </p>
        </div>
      ) : null}
      <div className="mt-4">
        <Tabs tabs={tabs} />
      </div>
      <div className="mt-6">{children}</div>
    </div>
  );
}
