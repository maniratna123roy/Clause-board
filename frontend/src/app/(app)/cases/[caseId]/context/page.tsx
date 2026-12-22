"use client";

import { use } from "react";

import { ContextManager } from "@/components/ai/context-manager";
import { useCase } from "@/lib/api/hooks/use-cases";
import { useCan } from "@/lib/auth/use-can";

export default function ContextPage({ params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = use(params);
  const { data: caseData } = useCase(caseId);
  const { can } = useCan(caseData?.allowed_actions);
  return <ContextManager caseId={caseId} canManage={can("context.manage")} />;
}
