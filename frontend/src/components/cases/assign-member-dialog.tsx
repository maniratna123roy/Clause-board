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
import { useAssignablePeople, useAssignMember } from "@/lib/api/hooks/use-cases";
import { useToast } from "@/components/ui/toaster";
import type { AssignablePerson } from "@/lib/api/client";

export function AssignMemberDialog({ caseId }: { caseId: string }) {
  const [open, setOpen] = useState(false);
  const [selectedPerson, setSelectedPerson] = useState<AssignablePerson | null>(null);
  const [role, setRole] = useState("");
  const [error, setError] = useState("");

  const { data, isLoading } = useAssignablePeople(caseId);
  const assignMember = useAssignMember(caseId);
  const { toast } = useToast();

  const people = data?.items ?? [];

  function handlePersonChange(id: string) {
    const person = people.find((p) => p.id === id) ?? null;
    setSelectedPerson(person);
    setRole(person?.allowed_roles[0] ?? "");
    setError("");
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!selectedPerson || !role) return;
    setError("");
    try {
      await assignMember.mutateAsync({ userId: selectedPerson.id, role });
      toast("Team member added.", "success");
      setOpen(false);
      setSelectedPerson(null);
      setRole("");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to add member.";
      if (msg.toLowerCase().includes("firm role")) {
        setError("Editors can't be partners on a case. Change their firm role first.");
      } else {
        setError(msg);
      }
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="secondary">Add to case</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add team member</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit}>
          <div className="space-y-4 px-6 pb-4">
            <p className="text-[13px] text-slate">
              Only the people added to a case can see it.
            </p>
            <Field label="Person">
              <select
                required
                value={selectedPerson?.id ?? ""}
                onChange={(e) => handlePersonChange(e.target.value)}
                className="h-9 w-full rounded-full border border-rule bg-sheet px-4 text-[15px] text-graphite focus:border-baize focus:outline-none"
                disabled={isLoading}
              >
                <option value="">Select a person…</option>
                {people.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.email})
                  </option>
                ))}
              </select>
            </Field>
            {selectedPerson ? (
              <Field label="Role on this case">
                <select
                  required
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="h-9 w-full rounded-full border border-rule bg-sheet px-4 text-[15px] text-graphite focus:border-baize focus:outline-none"
                >
                  {selectedPerson.allowed_roles.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </Field>
            ) : null}
            {error ? (
              <p role="alert" className="text-[13px] text-oxblood">
                {error}
              </p>
            ) : null}
          </div>
          <DialogFooter>
            <Button
              type="button"
              variant="secondary"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={!selectedPerson || !role || assignMember.isPending}
              loading={assignMember.isPending}
            >
              Add to case
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
