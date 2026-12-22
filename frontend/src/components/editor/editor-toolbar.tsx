"use client";

import {
  FileText,
  GitBranch,
  History,
  MessageSquare,
  RefreshCw,
  Save,
  Sparkles,
} from "lucide-react";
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
import { Input } from "@/components/ui/input";
import type { Branch } from "@/lib/api/client";
import { useSaveVersion } from "@/lib/api/hooks/use-documents";
import { useToast } from "@/components/ui/toaster";
import { PresenceStack } from "@/components/editor/presence-stack";
import { SyncStatus } from "@/components/editor/sync-status";
import type { PresenceEntry, SyncState } from "@/lib/realtime/use-document-socket";
import { ExportMenu } from "@/components/editor/export-menu";
import { cn } from "@/lib/utils/cn";

function ToggleButton({
  active,
  label,
  onClick,
  icon: Icon,
}: {
  active: boolean;
  label: string;
  onClick: () => void;
  icon: typeof FileText;
}) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onClick={onClick}
      className={cn(
        "inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-[13px] font-medium transition-all duration-200",
        active
          ? "bg-plum text-white shadow-[0_8px_18px_-10px_rgba(111,42,27,0.9)]"
          : "text-slate hover:bg-plum-wash hover:text-plum",
      )}
    >
      <Icon size={14} strokeWidth={1.75} />
      {label}
    </button>
  );
}

export function EditorToolbar({
  docId,
  caseId,
  title,
  branchId,
  branches,
  canEdit,
  syncState,
  pendingCount,
  unsavedCount,
  savedAt,
  presence,
  currentUserId,
  showSource,
  showNotes,
  showAi,
  onSwitchBranch,
  onOpenHistory,
  onRestoreHead,
  onRefresh,
  onToggleSource,
  onToggleNotes,
  onToggleAi,
}: {
  docId: string;
  caseId: string;
  title: string;
  branchId: string;
  branches: Branch[];
  canEdit: boolean;
  syncState: SyncState;
  pendingCount: number;
  unsavedCount: number;
  savedAt: string;
  presence: PresenceEntry[];
  currentUserId: string;
  showSource: boolean;
  showNotes: boolean;
  showAi: boolean;
  onSwitchBranch: (branchId: string) => void;
  onOpenHistory: () => void;
  onRestoreHead: (revisionId: string) => void;
  onRefresh: () => void;
  onToggleSource: () => void;
  onToggleNotes: () => void;
  onToggleAi: () => void;
}) {
  const [saveOpen, setSaveOpen] = useState(false);
  const [note, setNote] = useState("");
  const saveVersion = useSaveVersion(docId);
  const { toast } = useToast();

  async function save() {
    try {
      const result = await saveVersion.mutateAsync({ branchId, note: note.trim() || undefined });
      toast("Saved a new version.");
      onRestoreHead(result.revision_id);
      setSaveOpen(false);
      setNote("");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not save this version.", "error");
    }
  }

  return (
    <div className="rounded-2xl border border-rule bg-sheet px-4 py-3.5 shadow-[0_18px_44px_-32px_rgba(12,12,12,0.7)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <a
            href={`/cases/${caseId}`}
            className="text-[12px] font-medium text-baize transition-colors hover:text-plum"
          >
            Documents
          </a>
          <span className="ml-1.5 text-[12px] text-slate">/ editor</span>
          <h1 className="mt-0.5 truncate text-[24px] leading-tight">{title}</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <SyncStatus
            state={syncState}
            pendingCount={pendingCount}
            savedAt={savedAt}
            unsavedCount={unsavedCount}
          />
          <button
            type="button"
            onClick={onRefresh}
            title="Load the latest version from the server"
            className="group inline-flex h-8 items-center gap-1.5 rounded-full border border-rule bg-sheet px-3 text-[13px] font-medium text-graphite transition-all duration-200 hover:-translate-y-0.5 hover:border-baize hover:bg-baize-wash hover:text-baize"
          >
            <RefreshCw
              size={14}
              strokeWidth={1.75}
              className="transition-transform duration-300 group-hover:rotate-180"
            />
            Refresh
          </button>
          <PresenceStack presence={presence} currentUserId={currentUserId} />
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-rule/70 pt-3">
        <div className="flex h-8 items-center gap-1.5 rounded-full border border-rule bg-paper px-3">
          <GitBranch size={14} className="text-slate" />
          <label className="sr-only" htmlFor="branch-switcher">
            Branch
          </label>
          <select
            id="branch-switcher"
            value={branchId}
            onChange={(event) => onSwitchBranch(event.target.value)}
            className="bg-transparent text-[13px] font-medium text-graphite focus:outline-none"
          >
            {branches.map((branch) => (
              <option key={branch.id} value={branch.id}>
                {branch.name}
              </option>
            ))}
          </select>
        </div>
        {canEdit ? (
          <>
            <Button
              variant="secondary"
              type="button"
              className="h-8 gap-1.5 px-3 text-[13px]"
              onClick={() => setSaveOpen(true)}
            >
              <Save size={14} strokeWidth={1.75} />
              Save version
            </Button>
            <button
              type="button"
              onClick={onOpenHistory}
              className="inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-[13px] font-medium text-slate transition-colors hover:bg-baize-wash hover:text-baize"
            >
              <History size={14} strokeWidth={1.75} />
              History
            </button>
          </>
        ) : (
          <span className="text-[13px] text-slate">
            You can read and comment. Editing is off for your role.
          </span>
        )}
        <ExportMenu docId={docId} revisionId={undefined} approved={false} />
        <div className="ml-auto flex items-center gap-1 rounded-full border border-rule bg-paper/70 p-1">
          <ToggleButton active={showSource} label="Source" icon={FileText} onClick={onToggleSource} />
          <ToggleButton active={showNotes} label="Notes" icon={MessageSquare} onClick={onToggleNotes} />
          <ToggleButton active={showAi} label="AI" icon={Sparkles} onClick={onToggleAi} />
        </div>
      </div>

      <Dialog open={saveOpen} onOpenChange={setSaveOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Save version</DialogTitle>
          </DialogHeader>
          <div className="px-6 pb-4">
            <Field label="Note" help="A short label for history. Optional.">
              <Input value={note} onChange={(event) => setNote(event.target.value)} />
            </Field>
          </div>
          <DialogFooter>
            <Button variant="secondary" type="button" onClick={() => setSaveOpen(false)}>
              Cancel
            </Button>
            <Button type="button" onClick={save} loading={saveVersion.isPending}>
              Save version
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
