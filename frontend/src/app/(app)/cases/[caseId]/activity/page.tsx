"use client";

import { use } from "react";

import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { Cell, Row, Table } from "@/components/ui/table";
import { useCaseActivity } from "@/lib/api/hooks/use-cases";

function formatAction(action: string): string {
  return action.replace(/\./g, " › ").replace(/_/g, " ");
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function ActivityPage({ params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = use(params);
  const { data, isLoading } = useCaseActivity(caseId);
  const events = data?.items ?? [];

  return (
    <div>
      <h2 className="text-[18px] text-graphite">Activity</h2>
      <p className="mt-1 text-[13px] text-slate">
        Every action on this case, most recent first.
      </p>

      {isLoading ? (
        <div className="mt-4 space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-4/5" />
        </div>
      ) : events.length === 0 ? (
        <div className="mt-4">
          <EmptyState message="No activity recorded yet." />
        </div>
      ) : (
        <div className="mt-4">
          <Table head={["Time", "Person", "Action", "Object"]}>
            {[...events].reverse().map((event) => (
              <Row key={event.id}>
                <Cell>
                  <span className="whitespace-nowrap text-[13px] text-slate">
                    {formatTime(event.created_at)}
                  </span>
                </Cell>
                <Cell>{event.actor_name}</Cell>
                <Cell>
                  <span className="font-mono text-[12px] text-graphite">
                    {formatAction(event.action)}
                  </span>
                </Cell>
                <Cell>
                  <span className="text-[13px] text-slate">
                    {event.object_type}
                    {event.object_id ? ` · ${event.object_id.slice(0, 8)}` : ""}
                  </span>
                </Cell>
              </Row>
            ))}
          </Table>
        </div>
      )}
    </div>
  );
}
