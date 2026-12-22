"use client";

import { use, useState } from "react";

import { AssignMemberDialog } from "@/components/cases/assign-member-dialog";
import { Chip } from "@/components/ui/chip";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { Cell, Row, Table } from "@/components/ui/table";
import { useToast } from "@/components/ui/toaster";
import {
  useCaseInvitations,
  useCaseMembers,
  useChangeMemberRole,
  useCreateCaseInvitation,
  useRemoveMember,
  useRevokeCaseInvitation,
  useCase,
} from "@/lib/api/hooks/use-cases";
import { useCan } from "@/lib/auth/use-can";
import { useSession } from "@/lib/auth/session-provider";
import { InviteReviewerDialog } from "@/components/cases/invite-reviewer-dialog";

export default function TeamPage({ params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = use(params);
  const { me } = useSession();
  const { data: caseData } = useCase(caseId);
  const { data: membersData, isLoading } = useCaseMembers(caseId);
  const { data: invitationsData } = useCaseInvitations(caseId);
  const { can } = useCan(caseData?.allowed_actions);

  const changeRole = useChangeMemberRole(caseId);
  const removeMember = useRemoveMember(caseId);
  const { toast } = useToast();

  const members = membersData?.items ?? [];
  const invitations = invitationsData?.items ?? [];
  const canManage = can("case.manage_members");

  async function handleRoleChange(userId: string, role: string) {
    try {
      await changeRole.mutateAsync({ userId, role });
      toast("Role updated.", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not update role.", "error");
    }
  }

  async function handleRemove(userId: string, name: string) {
    if (!confirm(`${name} will lose access to this case immediately.`)) return;
    try {
      await removeMember.mutateAsync(userId);
      toast(`${name} removed from case.`, "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not remove member.", "error");
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-[18px] text-graphite">Team members</h2>
        {canManage ? (
          <div className="flex gap-2">
            <InviteReviewerDialog caseId={caseId} />
            <AssignMemberDialog caseId={caseId} />
          </div>
        ) : null}
      </div>

      {isLoading ? (
        <div className="mt-4 space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      ) : members.length === 0 ? (
        <div className="mt-4">
          <EmptyState message="No team members yet." />
        </div>
      ) : (
        <div className="mt-4">
          <Table head={["Name", "Firm role", "Case role", "Status", canManage ? "Actions" : ""]}>
            {members.map((member) => (
              <Row key={member.id}>
                <Cell>
                  <div>
                    <p className="text-[14px]">{member.name}</p>
                    <p className="text-[12px] text-slate">{member.email}</p>
                  </div>
                </Cell>
                <Cell>
                  <Chip tone={member.firm_role === "partner" ? "baize" : member.firm_role === "editor" ? "harbour" : "slate"}>
                    {member.firm_role === "guest" ? "reviewer" : member.firm_role}
                  </Chip>
                </Cell>
                <Cell>
                  {canManage && member.id !== me?.id ? (
                    <select
                      value={member.role}
                      onChange={(e) => handleRoleChange(member.id, e.target.value)}
                      className="h-8 rounded-full border border-rule bg-sheet px-3 text-[13px] text-graphite focus:border-baize focus:outline-none"
                    >
                      <option value="partner">partner</option>
                      <option value="editor">editor</option>
                      <option value="reviewer">reviewer</option>
                    </select>
                  ) : (
                    <Chip tone={member.role === "partner" ? "baize" : member.role === "editor" ? "harbour" : "slate"}>
                      {member.role}
                    </Chip>
                  )}
                </Cell>
                <Cell>
                  <Chip tone={member.status === "active" ? "baize" : "oxblood"}>
                    {member.status}
                  </Chip>
                </Cell>
                <Cell>
                  {canManage && member.id !== me?.id ? (
                    <button
                      type="button"
                      onClick={() => handleRemove(member.id, member.name)}
                      className="text-[13px] text-oxblood hover:underline"
                    >
                      Remove
                    </button>
                  ) : null}
                </Cell>
              </Row>
            ))}
          </Table>
        </div>
      )}

      {invitations.length > 0 ? (
        <div className="mt-8">
          <h2 className="text-[16px] text-graphite">Pending invitations</h2>
          <div className="mt-3">
            <Table head={["Email", "Role", "Status", "Expires", "Link", canManage ? "Actions" : ""]}>
              {invitations.map((inv) => (
                <InvitationRow key={inv.id} inv={inv} caseId={caseId} canManage={canManage} />
              ))}
            </Table>
          </div>
        </div>
      ) : null}
    </div>
  );
}

function InvitationRow({
  inv,
  caseId,
  canManage,
}: {
  inv: {
    id: string; email: string; role: string; expires_at: string; state: string;
    token?: string | null;
  };
  caseId: string;
  canManage: boolean;
}) {
  const revoke = useRevokeCaseInvitation(caseId);
  const { toast } = useToast();

  async function handleRevoke() {
    try {
      await revoke.mutateAsync(inv.id);
      toast("Invitation revoked.", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not revoke.", "error");
    }
  }

  const expires = new Date(inv.expires_at).toLocaleDateString("en-GB", {
    day: "numeric", month: "short", year: "numeric",
  });

  return (
    <Row>
      <Cell>{inv.email}</Cell>
      <Cell>{inv.role}</Cell>
      <Cell>
        <Chip tone={inv.state === "Pending" ? "ochre" : "slate"}>{inv.state}</Chip>
      </Cell>
      <Cell>{expires}</Cell>
      <Cell>
        {inv.state === "Pending" && inv.token ? (
          <InvitationLink token={inv.token} />
        ) : (
          <span className="text-[13px] text-slate">—</span>
        )}
      </Cell>
      <Cell>
        {canManage && inv.state === "Pending" ? (
          <button
            type="button"
            onClick={handleRevoke}
            className="text-[13px] text-oxblood hover:underline"
          >
            Revoke
          </button>
        ) : null}
      </Cell>
    </Row>
  );
}

function InvitationLink({ token }: { token: string }) {
  const { toast } = useToast();
  const link = typeof window !== "undefined"
    ? `${window.location.origin}/accept-invite/${token}`
    : `/accept-invite/${token}`;

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(link);
      toast("Invitation link copied.", "success");
    } catch {
      window.prompt("Copy this link:", link);
    }
  }

  return (
    <div className="flex items-center gap-2">
      <span className="max-w-[180px] truncate font-mono text-[11px] text-slate" title={link}>
        {link}
      </span>
      <button
        type="button"
        onClick={handleCopy}
        className="shrink-0 text-[13px] text-baize hover:underline"
      >
        Copy
      </button>
    </div>
  );
}
