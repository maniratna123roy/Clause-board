"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Field } from "@/components/ui/field";
import { Input, Textarea } from "@/components/ui/input";
import type { FindingRowView } from "@/lib/api/client";
import { useSession } from "@/lib/auth/session-provider";

export function CorrectionDialog({
  finding,
  busy,
  onClose,
  onSubmit,
}: {
  finding: FindingRowView | null;
  busy?: boolean;
  onClose: () => void;
  onSubmit: (valueRaw: string, reason: string) => void;
}) {
  const { me } = useSession();
  const [value, setValue] = useState(finding?.value_raw ?? "");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  if (!finding) return null;

  function submit() {
    if (!value.trim()) {
      setError("Write the corrected value.");
      return;
    }
    if (!reason.trim()) {
      setError("Give a short reason for this correction.");
      return;
    }
    setError("");
    onSubmit(value.trim(), reason.trim());
  }

  return (
    <Dialog open={Boolean(finding)} onOpenChange={(open) => { if (!open) onClose(); }}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Correct this value</DialogTitle>
        </DialogHeader>
        <div className="space-y-3 px-6 pb-4">
          <p className="text-[13px] text-slate">
            Lawyer correction by {me?.name ?? "you"}. Not partner approval.
          </p>
          <Field label="Corrected value">
            <Input value={value} onChange={(event) => setValue(event.target.value)} />
          </Field>
          <Field label="Reason">
            <Textarea
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              className="text-[14px]"
              placeholder="Why the extracted value is wrong"
            />
          </Field>
          {error ? (
            <p role="alert" className="text-[13px] text-oxblood">
              {error}
            </p>
          ) : null}
        </div>
        <DialogFooter>
          <Button variant="secondary" type="button" onClick={onClose}>
            Cancel
          </Button>
          <Button type="button" onClick={submit} loading={busy}>
            Save correction
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
