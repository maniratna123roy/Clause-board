"use client";

import { FileUp } from "lucide-react";
import { useRef, useState, type ChangeEvent, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { useUploadFile } from "@/lib/api/hooks/use-cases";
import { useToast } from "@/components/ui/toaster";

const MAX_BYTES = 10 * 1024 * 1024;
const ALLOWED = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];

export function UploadDialog({ caseId }: { caseId: string }) {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [validationError, setValidationError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const upload = useUploadFile(caseId);
  const { toast } = useToast();

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0] ?? null;
    setValidationError("");
    if (!selected) {
      setFile(null);
      return;
    }
    if (!ALLOWED.includes(selected.type)) {
      setValidationError("Only .docx and .pdf files up to 10 MB can be uploaded.");
      setFile(null);
      return;
    }
    if (selected.size > MAX_BYTES) {
      setValidationError("Only .docx and .pdf files up to 10 MB can be uploaded.");
      setFile(null);
      return;
    }
    setFile(selected);
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      await upload.mutateAsync(formData);
      toast("File uploaded.", "success");
      setOpen(false);
      setFile(null);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Upload failed.", "error");
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="primary">
          <FileUp size={15} className="mr-1.5" />
          Upload
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Upload document</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit}>
          <div className="px-6 pb-4">
            <p className="mb-4 text-[13px] text-slate">
              Only .docx and .pdf files up to 10 MB can be uploaded.
            </p>
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.docx"
              onChange={handleFileChange}
              className="block w-full text-[14px] text-graphite file:mr-3 file:rounded-full file:border file:border-rule file:bg-paper file:px-4 file:py-1.5 file:text-[13px] file:text-graphite"
            />
            {validationError ? (
              <p role="alert" className="mt-2 text-[13px] text-oxblood">
                {validationError}
              </p>
            ) : file ? (
              <p className="mt-2 text-[13px] text-slate">
                {file.name} ({(file.size / 1024).toFixed(0)} KB)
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
              disabled={!file || upload.isPending}
              loading={upload.isPending}
            >
              Upload
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
