"use client";

import Link from "next/link";
import { useState } from "react";

import { Chip } from "@/components/ui/chip";
import { EmptyState } from "@/components/ui/empty-state";
import { Cell, Row, Table } from "@/components/ui/table";
import {
  reviewStateLabel,
  reviewStateTone,
} from "@/components/review/review-header";
import type { ReviewSummary } from "@/lib/api/client";
import { formatTime } from "@/lib/utils/format";

const FILTERS = ["All", "In Review", "Changes Requested", "Approved", "Merged"];

export function ReviewList({
  caseId,
  reviews,
}: {
  caseId: string;
  reviews: ReviewSummary[];
}) {
  const [filter, setFilter] = useState("All");
  const shown = reviews.filter((review) => filter === "All" || review.state === filter);
  return (
    <div>
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Review state filter">
        {FILTERS.map((name) => (
          <button
            key={name}
            type="button"
            role="tab"
            aria-selected={filter === name}
            onClick={() => setFilter(name)}
            className={
              filter === name
                ? "rounded-[2px] border border-baize bg-baize-wash px-3 py-1 text-[12px] text-baize"
                : "rounded-[2px] border border-rule px-3 py-1 text-[12px] text-slate hover:text-graphite"
            }
          >
            {name === "All" ? "All" : reviewStateLabel(name)}
          </button>
        ))}
      </div>
      {shown.length === 0 ? (
        <div className="mt-4">
          <EmptyState message="No reviews in this view. Request a review from two branches to begin." />
        </div>
      ) : (
        <div className="mt-4">
          <Table head={["Document", "Branches", "Requested by", "Updated", "State", ""]}>
            {shown.map((review) => (
              <Row key={review.id}>
                <Cell>
                  <span className="font-medium text-graphite">{review.document_title}</span>
                </Cell>
                <Cell>
                  <span className="text-[13px] text-slate">
                    {review.source_branch_name} → {review.target_branch_name}
                  </span>
                </Cell>
                <Cell>
                  <span className="text-[13px]">{review.requested_by_name ?? "—"}</span>
                </Cell>
                <Cell>
                  <span className="text-[12px] text-slate">{formatTime(review.updated_at)}</span>
                </Cell>
                <Cell>
                  <Chip tone={reviewStateTone(review.state)}>
                    {reviewStateLabel(review.state)}
                  </Chip>
                </Cell>
                <Cell>
                  <Link
                    href={`/cases/${caseId}/reviews/${review.id}`}
                    className="text-[13px] text-baize underline underline-offset-4"
                  >
                    Open
                  </Link>
                </Cell>
              </Row>
            ))}
          </Table>
        </div>
      )}
    </div>
  );
}
