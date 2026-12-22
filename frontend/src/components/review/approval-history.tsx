import { Chip } from "@/components/ui/chip";
import { Cell, Row, Table } from "@/components/ui/table";
import type { Approval, ReviewEvent } from "@/lib/api/client";
import { formatTime, shortHash } from "@/lib/utils/format";

export function ApprovalHistory({
  approvals,
  events,
}: {
  approvals: Approval[];
  events: ReviewEvent[];
}) {
  return (
    <section className="border-t border-rule pt-4">
      <h2 className="text-[18px]">History</h2>
      {approvals.length > 0 ? (
        <div className="mt-3">
          <Table head={["Approver", "Status", "Result", "When"]}>
            {approvals.map((approval) => (
              <Row key={approval.id}>
                <Cell>
                  <span className="text-[13px]">{approval.approver_name ?? "Partner"}</span>
                </Cell>
                <Cell>
                  <Chip tone={approval.status === "active" ? "baize" : "slate"}>
                    {approval.status === "active"
                      ? "Active"
                      : approval.status === "superseded"
                        ? "Superseded"
                        : "Used"}
                  </Chip>
                  {approval.superseded_reason ? (
                    <span className="block text-[11px] text-slate">
                      {approval.superseded_reason}
                    </span>
                  ) : null}
                </Cell>
                <Cell>
                  <span className="font-mono text-[12px]">
                    {shortHash(approval.result_hash)}
                  </span>
                </Cell>
                <Cell>
                  <span className="text-[12px] text-slate">
                    {formatTime(approval.created_at)}
                  </span>
                </Cell>
              </Row>
            ))}
          </Table>
        </div>
      ) : null}
      <ol className="mt-3 space-y-1.5 text-[13px]">
        {[...events].reverse().map((event) => (
          <li key={event.id} className="text-slate">
            <span className="text-graphite">{event.kind}</span> ·{" "}
            {event.actor_name ?? "System"} · {formatTime(event.created_at)}
          </li>
        ))}
      </ol>
    </section>
  );
}
