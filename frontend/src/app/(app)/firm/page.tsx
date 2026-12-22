"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Cell, Row, Table } from "@/components/ui/table";
import { useToast } from "@/components/ui/toaster";
import {
  useChangeFirmMemberRole,
  useCreateFirmClient,
  useCreateFirmInvitation,
  useDeactivateFirmMember,
  useFirmClients,
  useFirmDirectory,
} from "@/lib/api/hooks/use-firm";
import { useSession } from "@/lib/auth/session-provider";

export default function FirmPage() {
  const { me } = useSession();
  const { data, isLoading } = useFirmDirectory();
  const { data: clientsData } = useFirmClients();

  const isPartner = me?.role === "partner";
  const members = data?.members ?? [];
  const clients = clientsData?.items ?? [];
  const pending = data?.pending ?? [];

  return (
    <div className="max-w-[860px]">
      <h1 className="text-[28px]">{data?.firm_name ?? "People"}</h1>
      <p className="mt-2 text-[14px] text-slate">
        Firm members, roles and clients.
      </p>

      <section className="mt-8">
        <div className="flex items-center justify-between gap-4">
          <h2 className="text-[18px] text-graphite">People</h2>
          {isPartner ? <InviteStaffDialog /> : null}
        </div>

        {isLoading ? (
          <div className="mt-4 space-y-3">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : members.length === 0 ? (
          <div className="mt-4">
            <EmptyState message="No people yet." />
          </div>
        ) : (
          <div className="mt-4">
            <Table head={["Name", "Role", "Cases", "Status", isPartner ? "Actions" : ""]}>
              {members.map((member) => (
                <MemberRow
                  key={member.id}
                  member={member}
                  isPartner={isPartner}
                  isMe={member.id === me?.id}
                />
              ))}
            </Table>
          </div>
        )}

        {pending.length > 0 ? (
          <div className="mt-6">
            <h3 className="text-[15px] text-graphite">Pending invitations</h3>
            <div className="mt-3">
              <Table head={["Email", "Role", "Status", "Expires", "Link"]}>
                {pending.map((inv) => (
                  <Row key={inv.id}>
                    <Cell>{inv.email}</Cell>
                    <Cell>{inv.role}</Cell>
                    <Cell>
                      <Chip tone={inv.state === "Pending" ? "ochre" : "slate"}>
                        {inv.state}
                      </Chip>
                    </Cell>
                    <Cell>
                      <span className="text-[13px] text-slate">
                        {new Date(inv.expires_at).toLocaleDateString("en-GB", {
                          day: "numeric", month: "short", year: "numeric",
                        })}
                      </span>
                    </Cell>
                    <Cell>
                      {inv.state === "Pending" && inv.token ? (
                        <InvitationLink token={inv.token} />
                      ) : (
                        <span className="text-[13px] text-slate">—</span>
                      )}
                    </Cell>
                  </Row>
                ))}
              </Table>
            </div>
          </div>
        ) : null}
      </section>

      <section className="mt-10">
        <div className="flex items-center justify-between gap-4">
          <h2 className="text-[18px] text-graphite">Clients</h2>
          {isPartner ? <AddClientDialog /> : null}
        </div>
        {clients.length === 0 ? (
          <div className="mt-4">
            <EmptyState message="No clients yet." />
          </div>
        ) : (
          <ul className="mt-4 divide-y divide-rule rounded-xl border border-rule">
            {clients.map((client) => (
              <li key={client.id} className="px-4 py-2.5 text-[14px] text-graphite">
                {client.name}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function MemberRow({
  member,
  isPartner,
  isMe,
}: {
  member: { id: string; name: string; email: string; role: string; status: string; cases: number };
  isPartner: boolean;
  isMe: boolean;
}) {
  const changeRole = useChangeFirmMemberRole();
  const deactivate = useDeactivateFirmMember();
  const { toast } = useToast();

  async function handleRoleChange(role: string) {
    try {
      await changeRole.mutateAsync({ uid: member.id, role });
      toast("Role updated.", "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not update role.", "error");
    }
  }

  async function handleDeactivate() {
    if (!confirm(`${member.name}'s access to every case in this firm ends immediately.`)) return;
    try {
      await deactivate.mutateAsync(member.id);
      toast(`${member.name} deactivated.`, "success");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not deactivate.", "error");
    }
  }

  return (
    <Row>
      <Cell>
        <div>
          <p className="text-[14px]">{member.name}{isMe ? " (you)" : ""}</p>
          <p className="text-[12px] text-slate">{member.email}</p>
        </div>
      </Cell>
      <Cell>
        {isPartner && !isMe ? (
          <select
            value={member.role}
            onChange={(e) => handleRoleChange(e.target.value)}
            className="h-8 rounded-full border border-rule bg-sheet px-3 text-[13px] text-graphite focus:border-baize focus:outline-none"
          >
            <option value="partner">partner</option>
            <option value="editor">editor</option>
            <option value="guest">guest</option>
          </select>
        ) : (
          <Chip tone={member.role === "partner" ? "baize" : member.role === "editor" ? "harbour" : "slate"}>
            {member.role}
          </Chip>
        )}
      </Cell>
      <Cell>
        <span className="tabular-nums text-[14px]">{member.cases}</span>
      </Cell>
      <Cell>
        <Chip tone={member.status === "active" ? "baize" : "slate"}>
          {member.status}
        </Chip>
      </Cell>
      <Cell>
        {isPartner && !isMe && member.status === "active" ? (
          <button
            type="button"
            onClick={handleDeactivate}
            className="text-[13px] text-oxblood hover:underline"
          >
            Deactivate
          </button>
        ) : null}
      </Cell>
    </Row>
  );
}

function InviteStaffDialog() {
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("editor");
  const [token, setToken] = useState("");
  const createInvitation = useCreateFirmInvitation();
  const { toast } = useToast();

  async function handleCopy() {
    const link = `${window.location.origin}/accept-invite/${token}`;
    try {
      await navigator.clipboard.writeText(link);
      toast("Invitation link copied.", "success");
    } catch {
      window.prompt("Copy this link:", link);
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      const result = await createInvitation.mutateAsync({ email, role });
      setToken((result as unknown as { token: string }).token ?? "");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create invitation.", "error");
    }
  }

  function handleClose() {
    setOpen(false);
    setEmail("");
    setRole("editor");
    setToken("");
  }

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) handleClose(); else setOpen(true); }}>
      <DialogTrigger asChild>
        <Button variant="secondary">Invite to firm</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Invite to firm</DialogTitle>
        </DialogHeader>
        {token ? (
          <div className="px-6 pb-4">
            <p className="text-[14px] text-graphite">
              Invitation link created. It works once and expires in 48 hours.
            </p>
            <div className="mt-4 rounded-xl border border-rule bg-paper p-3">
              <p className="break-all font-mono text-[12px] text-graphite">
                {typeof window !== "undefined"
                  ? `${window.location.origin}/accept-invite/${token}`
                  : `/accept-invite/${token}`}
              </p>
            </div>
            <p className="mt-3 text-[13px] text-slate">
              Share this link with {email}.
            </p>
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="secondary" onClick={handleCopy}>Copy link</Button>
              <Button onClick={handleClose}>Done</Button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            <div className="space-y-4 px-6 pb-4">
              <Field label="Email address">
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="colleague@firm.example"
                />
              </Field>
              <Field label="Role">
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="h-9 w-full rounded-full border border-rule bg-sheet px-4 text-[15px] text-graphite focus:border-baize focus:outline-none"
                >
                  <option value="partner">Partner</option>
                  <option value="editor">Editor</option>
                </select>
              </Field>
            </div>
            <DialogFooter>
              <Button type="button" variant="secondary" onClick={handleClose}>
                Cancel
              </Button>
              <Button
                type="submit"
                loading={createInvitation.isPending}
                disabled={!email || createInvitation.isPending}
              >
                Create invitation link
              </Button>
            </DialogFooter>
          </form>
        )}
      </DialogContent>
    </Dialog>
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

function AddClientDialog() {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const createClient = useCreateFirmClient();
  const { toast } = useToast();

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    try {
      await createClient.mutateAsync(name);
      toast("Client added.", "success");
      setOpen(false);
      setName("");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not add client.", "error");
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="secondary">Add client</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add client</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit}>
          <div className="px-6 pb-4">
            <Field label="Client name">
              <Input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Acme Ltd"
              />
            </Field>
          </div>
          <DialogFooter>
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              type="submit"
              loading={createClient.isPending}
              disabled={!name || createClient.isPending}
            >
              Add client
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
