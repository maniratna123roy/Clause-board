"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toaster";
import { useCreateCaseInvitation } from "@/lib/api/hooks/use-cases";

export function InviteReviewerDialog({ caseId }: { caseId: string }) {
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const { toast } = useToast();
  const createInvitation = useCreateCaseInvitation(caseId);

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
      const result = await createInvitation.mutateAsync({ email, role: "reviewer" });
      setToken((result as unknown as { token: string }).token ?? "");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create invitation.", "error");
    }
  }

  function handleClose() {
    setOpen(false);
    setEmail("");
    setToken("");
  }

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) handleClose(); else setOpen(true); }}>
      <DialogTrigger asChild>
        <Button variant="secondary">Invite reviewer</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Invite reviewer</DialogTitle>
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
              Share this link with {email}. It expires in 48 hours and can only be used once.
            </p>
            <DialogFooter>
              <Button variant="secondary" onClick={handleCopy}>Copy link</Button>
              <Button onClick={handleClose}>Done</Button>
            </DialogFooter>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            <div className="space-y-4 px-6 pb-4">
              <p className="text-[13px] text-slate">
                The reviewer will get a one-time link. They can read and comment on the case.
              </p>
              <Field label="Email address">
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="reviewer@example.com"
                />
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
