"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import { useCaseTree } from "@/lib/api/hooks/use-cases";
import {
  useCreateContext,
  useDeleteContext,
  useContextList,
  useUpdateContext,
} from "@/lib/api/hooks/use-ai";
import { formatTime } from "@/lib/utils/format";

export function ContextManager({
  caseId,
  canManage,
}: {
  caseId: string;
  canManage: boolean;
}) {
  const { data, isLoading } = useContextList(caseId);
  const { data: tree } = useCaseTree(caseId);
  const create = useCreateContext(caseId);
  const update = useUpdateContext(caseId);
  const remove = useDeleteContext(caseId);
  const { toast } = useToast();
  const [body, setBody] = useState("");
  const [sourceFile, setSourceFile] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editBody, setEditBody] = useState("");
  const items = data?.items ?? [];

  async function add() {
    if (!body.trim()) {
      toast("Write the instruction first.", "error");
      return;
    }
    try {
      await create.mutateAsync({
        body: body.trim(),
        source_file_id: sourceFile || null,
        source_block_id: null,
      });
      setBody("");
      toast("Context item added.");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not add the item.", "error");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-[18px] text-graphite">Case context</h2>
        <p className="mt-1 text-[13px] text-slate">
          Instructions here are offered to AI requests on this case. Editing or removing one
          discards any reply that was asked with the old version.
        </p>
      </div>
      {canManage ? (
        <div className="space-y-2 border-y border-rule py-4">
          <label className="text-[13px] font-medium text-graphite" htmlFor="context-body">
            New instruction
          </label>
          <Textarea
            id="context-body"
            value={body}
            onChange={(event) => setBody(event.target.value)}
            className="text-[14px]"
            placeholder="Prefer plain English in the liability clause"
          />
          <div className="flex flex-wrap items-center gap-3">
            <label className="text-[12px] text-slate" htmlFor="context-source">
              Source file
            </label>
            <select
              id="context-source"
              value={sourceFile}
              onChange={(event) => setSourceFile(event.target.value)}
              className="h-9 rounded-full border border-rule bg-sheet px-4 text-[13px]"
            >
              <option value="">No source file</option>
              {(tree?.files ?? []).map((file) => (
                <option key={file.id} value={file.id}>
                  {file.filename}
                </option>
              ))}
            </select>
            <Button type="button" onClick={add} loading={create.isPending}>
              Add instruction
            </Button>
          </div>
        </div>
      ) : null}
      {isLoading ? (
        <div className="space-y-2">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-4/5" />
        </div>
      ) : items.length === 0 ? (
        <EmptyState message="No case context yet. Add an instruction so AI requests can use it." />
      ) : (
        <ul className="divide-y divide-rule border-y border-rule">
          {items.map((item) => (
            <li key={item.id} className="px-1 py-3">
              {editingId === item.id ? (
                <div className="space-y-2">
                  <Textarea
                    aria-label="Edit instruction"
                    value={editBody}
                    onChange={(event) => setEditBody(event.target.value)}
                    className="text-[14px]"
                  />
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      className="h-8 px-3 text-[13px]"
                      onClick={async () => {
                        try {
                          await update.mutateAsync({ contextId: item.id, body: editBody.trim() });
                          setEditingId(null);
                          toast("Context updated. It is now version " + (item.version + 1) + ".");
                        } catch (error) {
                          toast(error instanceof Error ? error.message : "Could not update.", "error");
                        }
                      }}
                    >
                      Save
                    </Button>
                    <Button
                      type="button"
                      variant="secondary"
                      className="h-8 px-3 text-[13px]"
                      onClick={() => setEditingId(null)}
                    >
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : (
                <>
                  <p className="text-[14px] text-graphite">{item.body}</p>
                  <p className="mt-1 text-[12px] text-slate">
                    Version {item.version} · {item.created_by_name ?? "Someone"} ·{" "}
                    {formatTime(item.updated_at)}
                    {item.source_filename ? ` · source ${item.source_filename}` : ""}
                  </p>
                  {canManage ? (
                    <div className="mt-2 flex gap-2">
                      <Button
                        type="button"
                        variant="ghost"
                        className="h-7 px-2 text-[13px]"
                        onClick={() => {
                          setEditingId(item.id);
                          setEditBody(item.body);
                        }}
                      >
                        Edit
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        className="h-7 px-2 text-[13px]"
                        onClick={async () => {
                          try {
                            await remove.mutateAsync(item.id);
                            toast("Context item removed.");
                          } catch (error) {
                            toast(error instanceof Error ? error.message : "Could not remove.", "error");
                          }
                        }}
                      >
                        Delete
                      </Button>
                    </div>
                  ) : null}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
