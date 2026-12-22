"use client";

import { useRouter } from "next/navigation";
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
import { useFirmClients } from "@/lib/api/hooks/use-firm";
import { useCreateCase } from "@/lib/api/hooks/use-cases";

export function CreateCaseDialog() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [clientId, setClientId] = useState("");
  const [newClientName, setNewClientName] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState("");

  const { data: clientsData } = useFirmClients();
  const createCase = useCreateCase();
  const { toast } = useToast();

  const clients = clientsData?.items ?? [];

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (!clientId && !newClientName.trim()) {
      setError("Choose an existing client or enter a new client name.");
      return;
    }
    try {
      const result = await createCase.mutateAsync({
        name,
        client_id: clientId || undefined,
        new_client_name: newClientName.trim() || undefined,
        code: code.trim() || undefined,
      });
      toast("Case created.", "success");
      setOpen(false);
      resetForm();
      router.push(`/cases/${result.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create case.");
    }
  }

  function resetForm() {
    setName("");
    setClientId("");
    setNewClientName("");
    setCode("");
    setError("");
  }

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) resetForm(); setOpen(v); }}>
      <DialogTrigger asChild>
        <Button>New case</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New case</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit}>
          <div className="space-y-4 px-6 pb-4">
            <p className="text-[13px] text-slate">
              Only the people you add can see this case.
            </p>
            <Field label="Case name">
              <Input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Sahyadri acquisition"
              />
            </Field>
            <Field label="Client">
              <select
                value={clientId}
                onChange={(e) => { setClientId(e.target.value); if (e.target.value) setNewClientName(""); }}
                className="h-9 w-full rounded-full border border-rule bg-sheet px-4 text-[15px] text-graphite focus:border-baize focus:outline-none"
              >
                <option value="">New client…</option>
                {clients.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </Field>
            {!clientId ? (
              <Field label="New client name">
                <Input
                  value={newClientName}
                  onChange={(e) => setNewClientName(e.target.value)}
                  placeholder="Client or company name"
                />
              </Field>
            ) : null}
            <Field label="Case code (optional)">
              <Input
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="e.g. MR-0003"
              />
            </Field>
            {error ? (
              <p role="alert" className="text-[13px] text-oxblood">{error}</p>
            ) : null}
          </div>
          <DialogFooter>
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              type="submit"
              loading={createCase.isPending}
              disabled={!name || createCase.isPending}
            >
              Create case
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
