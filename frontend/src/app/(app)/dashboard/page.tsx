"use client";

import { Skeleton } from "@/components/ui/skeleton";
import EditorDashboard from "@/app/(app)/dashboard/editor/page";
import PartnerDashboard from "@/app/(app)/dashboard/partner/page";
import ReviewerDashboard from "@/app/(app)/dashboard/reviewer/page";
import { useSession } from "@/lib/auth/session-provider";

/**
 * /dashboard renders the signed-in person's role dashboard directly.
 * No redirect, no navigation — the content swaps based on the session role.
 */
export default function DashboardPage() {
  const { me, isLoading } = useSession();

  if (isLoading || !me) {
    return (
      <div className="space-y-6">
        <div className="animate-pulse rounded-[26px] border border-rule bg-plum-wash p-8">
          <Skeleton className="h-6 w-32 rounded-full" />
          <Skeleton className="mt-4 h-9 w-80" />
          <Skeleton className="mt-3 h-4 w-96" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[0, 1, 2, 3].map((item) => (
            <Skeleton key={item} className="h-[132px] rounded-2xl" />
          ))}
        </div>
      </div>
    );
  }

  if (me.role === "partner") return <PartnerDashboard />;
  if (me.role === "editor") return <EditorDashboard />;
  return <ReviewerDashboard />;
}
