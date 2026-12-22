"use client";

import { use, useState } from "react";

import { BranchTable } from "@/components/cases/branch-table";
import { RevisionGraph } from "@/components/cases/revision-graph";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import { useCase } from "@/lib/api/hooks/use-cases";
import {
  useCreateBranch,
  useDocument,
  useDocuments,
  useRevisions,
} from "@/lib/api/hooks/use-documents";
import { useCan } from "@/lib/auth/use-can";

export default function BranchesPage({ params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = use(params);
  const { data: caseData } = useCase(caseId);
  const { can } = useCan(caseData?.allowed_actions);
  const { data: docsData, isLoading } = useDocuments(caseId);
  const documents = docsData?.items ?? [];
  const [selectedDocId, setSelectedDocId] = useState("");
  const activeDocId = selectedDocId || documents[0]?.id || "";
  const { data: doc } = useDocument(activeDocId);
  const { data: revisionsData } = useRevisions(activeDocId);
  const createBranch = useCreateBranch(activeDocId);
  const { toast } = useToast();
  const [name, setName] = useState("");
  const [fromRevision, setFromRevision] = useState("");
  const revisions = revisionsData?.items ?? [];
  const chosenFrom = fromRevision || revisions[0]?.id || "";

  async function create() {
    if (!name.trim() || !chosenFrom) {
      toast("Give the branch a name and choose a starting version.", "error");
      return;
    }
    try {
      await createBranch.mutateAsync({ name: name.trim(), from_revision_id: chosenFrom });
      toast("Branch created.");
      setName("");
      setFromRevision("");
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not create the branch.", "error");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-[18px] text-graphite">Branches</h2>
        <p className="mt-1 text-[13px] text-slate">
          Each branch starts from a saved version and keeps its own changes.
        </p>
      </div>
      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      ) : documents.length === 0 ? (
        <EmptyState message="No documents yet. Import a source file as a document first." />
      ) : (
        <>
          <BranchTable
            caseId={caseId}
            documents={documents}
            branches={doc?.branches ?? []}
            selectedDocId={activeDocId}
            onSelectDoc={setSelectedDocId}
          />
          {doc && revisions.length > 0 ? (
            <div className="border-t border-rule pt-4">
              <h3 className="text-[16px] text-graphite">Revision graph</h3>
              <div className="mt-3">
                <RevisionGraph branches={doc.branches} revisions={revisions} />
              </div>
            </div>
          ) : null}
          {can("branch.create") ? (
            <div className="border-t border-rule pt-4">
              <h3 className="text-[16px] text-graphite">Create branch</h3>
              <div className="mt-3 flex flex-wrap items-end gap-3">
                <Field label="Branch name">
                  <Input
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    placeholder="arjun-liability"
                    className="max-w-xs"
                  />
                </Field>
                <Field label="Starting version">
                  <select
                    value={chosenFrom}
                    onChange={(event) => setFromRevision(event.target.value)}
                    className="h-9 rounded-full border border-rule bg-sheet px-4 text-[14px]"
                  >
                    {revisions.map((revision) => (
                      <option key={revision.id} value={revision.id}>
                        {revision.branch_name} · {revision.note || revision.kind}
                      </option>
                    ))}
                  </select>
                </Field>
                <Button type="button" onClick={create} loading={createBranch.isPending}>
                  Create branch
                </Button>
              </div>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
