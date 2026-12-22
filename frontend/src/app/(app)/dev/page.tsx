"use client";

import { useState } from "react";

import { ReferenceReport } from "@/components/evidence/reference-report";
import { Banner } from "@/components/ui/banner";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import { useDemoAccounts, useDevActions } from "@/lib/api/hooks/use-demo-accounts";
import {
  useCaseMembers,
  useCases,
  useRemoveMember,
} from "@/lib/api/hooks/use-cases";
import { useDocument, useDocuments } from "@/lib/api/hooks/use-documents";
import { useSaveVersion } from "@/lib/api/hooks/use-documents";
import { useAiRequests, useContextList, useDeleteContext } from "@/lib/api/hooks/use-ai";
import type { ReferenceItem } from "@/lib/api/client";
import { formatTime, shortHash } from "@/lib/utils/format";

export default function DevPage() {
  const { toast } = useToast();
  const demo = useDemoAccounts(true);
  const dev = useDevActions();
  const { data: casesData } = useCases();
  const cases = casesData?.items ?? [];
  const [caseId, setCaseId] = useState("");
  const activeCase = caseId || cases[0]?.id || "";
  const { data: membersData } = useCaseMembers(activeCase);
  const { data: docsData } = useDocuments(activeCase);
  const docs = docsData?.items ?? [];
  const [docId, setDocId] = useState("");
  const activeDocId = docId || docs[0]?.id || "";
  const { data: doc } = useDocument(activeDocId);
  const branches = doc?.branches ?? [];
  const [branchId, setBranchId] = useState("");
  const activeBranch = branchId || branches[0]?.id || "";
  const blocks = doc?.blocks ?? [];
  const context = useContextList(activeCase);
  const ai = useAiRequests(activeCase);
  const saveVersion = useSaveVersion(activeDocId);
  const deleteContext = useDeleteContext(activeCase);
  const removeMember = useRemoveMember(activeCase);
  const [references, setReferences] = useState<ReferenceItem[] | null>(null);
  const [invariantResult, setInvariantResult] = useState<string>("");
  const [offline, setOffline] = useState(false);

  if (demo.isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-8 w-56" />
        <Skeleton className="h-24 w-full" />
      </div>
    );
  }
  if (demo.isError) {
    return (
      <Banner
        tone="oxblood"
        message="Dev tools are off. Set DEV_TOOLS=1 on the backend to use this page."
      />
    );
  }

  const nisha = (membersData?.items ?? []).find((member) =>
    member.name.toLowerCase().includes("nisha"),
  );

  function setOfflineFlag(value: boolean) {
    setOffline(value);
    window.localStorage.setItem("clauseboard:simulate-offline", value ? "1" : "0");
    window.dispatchEvent(
      new StorageEvent("storage", {
        key: "clauseboard:simulate-offline",
        newValue: value ? "1" : "0",
      }),
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-[26px]">Dev tools</h1>
        <p className="mt-1 text-[13px] text-slate">
          These controls call the same endpoints the product uses. They are visible only
          while the backend has dev tools enabled.
        </p>
      </div>

      <section className="flex flex-wrap items-end gap-3 border-y border-rule py-4">
        <label className="text-[13px] text-graphite">
          Case
          <select
            value={activeCase}
            onChange={(event) => {
              setCaseId(event.target.value);
              setDocId("");
              setBranchId("");
            }}
            className="ml-2 h-9 rounded-full border border-rule bg-sheet px-3 text-[13px]"
          >
            {cases.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <Button
          type="button"
          variant="danger"
          onClick={() => {
            if (window.confirm("Reset the database to seed data? All local work is lost.")) {
              dev.reset.mutate();
            }
          }}
          loading={dev.reset.isPending}
        >
          Reset to seed data
        </Button>
        <Button
          type="button"
          variant="secondary"
          onClick={async () => {
            try {
              const result = await dev.importReplacement.mutateAsync();
              setReferences(result.references);
              toast("Replacement agreement imported.");
            } catch (error) {
              toast(error instanceof Error ? error.message : "Import failed.", "error");
            }
          }}
          loading={dev.importReplacement.isPending}
        >
          Import replacement agreement
        </Button>
        <Button
          type="button"
          variant="secondary"
          disabled={!nisha}
          onClick={async () => {
            if (!nisha) return;
            try {
              await removeMember.mutateAsync(nisha.id);
              toast(`${nisha.name} removed from this case.`);
            } catch (error) {
              toast(error instanceof Error ? error.message : "Removal failed.", "error");
            }
          }}
        >
          Remove Nisha from the selected case
        </Button>
        <Button
          type="button"
          variant="secondary"
          onClick={async () => {
            try {
              const result = await dev.invariants.mutateAsync();
              setInvariantResult(
                result.ok ? "All invariants hold." : result.issues.join(" · "),
              );
            } catch (error) {
              setInvariantResult(error instanceof Error ? error.message : "Check failed.");
            }
          }}
          loading={dev.invariants.isPending}
        >
          Run invariants
        </Button>
        <Button
          type="button"
          variant="secondary"
          onClick={async () => {
            try {
              await dev.armFault.mutateAsync("merge_before_commit");
              toast("Crash armed for the next merge commit.");
            } catch (error) {
              toast(error instanceof Error ? error.message : "Could not arm the crash.", "error");
            }
          }}
        >
          Arm crash during merge
        </Button>
      </section>

      {invariantResult ? (
        <Banner
          tone={invariantResult === "All invariants hold." ? "baize" : "oxblood"}
          message={invariantResult}
        />
      ) : null}

      <section className="grid gap-4 md:grid-cols-2">
        <div className="space-y-3 border border-rule bg-sheet p-4">
          <h2 className="text-[18px]">Editor scenarios</h2>
          <label className="block text-[13px] text-graphite">
            Document
            <select
              value={activeDocId}
              onChange={(event) => {
                setDocId(event.target.value);
                setBranchId("");
              }}
              className="mt-1 h-9 w-full rounded-full border border-rule bg-sheet px-3 text-[13px]"
            >
              {docs.length === 0 ? <option value="">No documents</option> : null}
              {docs.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-[13px] text-graphite">
            Branch
            <select
              value={activeBranch}
              onChange={(event) => setBranchId(event.target.value)}
              className="mt-1 h-9 w-full rounded-full border border-rule bg-sheet px-3 text-[13px]"
            >
              {branches.map((branch) => (
                <option key={branch.id} value={branch.id}>
                  {branch.name}
                </option>
              ))}
            </select>
          </label>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="secondary"
              disabled={!activeDocId || !activeBranch}
              onClick={async () => {
                try {
                  const result = await dev.simulateConflict.mutateAsync({
                    document_id: activeDocId,
                    branch_id: activeBranch,
                  });
                  toast(
                    `Conflict created${result.conflict_id ? ` (${shortHash(result.conflict_id)})` : ""}. Open the editor on this branch.`,
                  );
                } catch (error) {
                  toast(error instanceof Error ? error.message : "Simulation failed.", "error");
                }
              }}
            >
              Simulate conflicting edit
            </Button>
            <Button
              type="button"
              variant="secondary"
              disabled={!activeBranch}
              onClick={async () => {
                try {
                  const result = await saveVersion.mutateAsync({
                    branchId: activeBranch,
                    note: "Dev: new saved version",
                  });
                  toast(`Saved version ${shortHash(result.revision_id)}.`);
                } catch (error) {
                  toast(error instanceof Error ? error.message : "Save failed.", "error");
                }
              }}
              loading={saveVersion.isPending}
            >
              Make a new saved version on this branch
            </Button>
            <label className="flex items-center gap-2 text-[13px] text-graphite">
              <input
                type="checkbox"
                checked={offline}
                onChange={(event) => setOfflineFlag(event.target.checked)}
              />
              Simulate offline in the editor
            </label>
          </div>
          {blocks.length > 0 ? (
            <p className="text-[12px] text-slate">
              Simulated conflict picks the first paragraph of the selected document when no
              paragraph is chosen.
            </p>
          ) : null}
        </div>

        <div className="space-y-3 border border-rule bg-sheet p-4">
          <h2 className="text-[18px]">AI scenarios</h2>
          <label className="flex items-center gap-2 text-[13px] text-graphite">
            <input
              type="checkbox"
              onChange={async (event) => {
                await dev.aiHold.mutateAsync(event.target.checked);
                toast(event.target.checked ? "All AI replies are held." : "AI replies release normally.");
              }}
            />
            Hold all new AI replies
          </label>
          {(ai.data?.items ?? []).length === 0 ? (
            <p className="text-[13px] text-slate">
              No AI requests on this case yet. Open the editor and ask for a rewrite.
            </p>
          ) : (
            <ul className="space-y-2">
              {ai.data?.items.map((request) => (
                <li key={request.id} className="border-t border-rule pt-2 text-[13px]">
                  <p className="text-graphite">
                    <span className="font-medium">{request.status}</span> ·{" "}
                    {request.instruction}
                  </p>
                  <p className="text-[12px] text-slate">
                    {formatTime(request.created_at)} · scenario {request.scenario ?? "NORMAL"}
                  </p>
                  <div className="mt-1 flex flex-wrap gap-2">
                    <Button
                      type="button"
                      variant="ghost"
                      className="h-7 px-2 text-[13px]"
                      onClick={async () => {
                        try {
                          await dev.aiRelease.mutateAsync({ requestId: request.id, duplicate: false });
                          toast("Held reply released.");
                        } catch (error) {
                          toast(error instanceof Error ? error.message : "No held reply.", "error");
                        }
                      }}
                    >
                      Release held reply
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      className="h-7 px-2 text-[13px]"
                      onClick={async () => {
                        try {
                          await dev.aiRelease.mutateAsync({ requestId: request.id, duplicate: true });
                          toast("Reply delivered twice; second copy ignored.");
                        } catch (error) {
                          toast(error instanceof Error ? error.message : "No held reply.", "error");
                        }
                      }}
                    >
                      Deliver the same reply twice
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
          <h3 className="border-t border-rule pt-3 text-[15px]">Case context items</h3>
          {(context.data?.items ?? []).length === 0 ? (
            <p className="text-[13px] text-slate">No context items on this case.</p>
          ) : (
            <ul className="space-y-1">
              {context.data?.items.map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-2 text-[13px]">
                  <span>{item.body}</span>
                  <Button
                    type="button"
                    variant="ghost"
                    className="h-7 shrink-0 px-2 text-[13px]"
                    onClick={async () => {
                      await deleteContext.mutateAsync(item.id);
                      toast("Context item removed.");
                    }}
                  >
                    Remove
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      {references ? <ReferenceReport report={{ source_file_id: "", items: references }} /> : null}
    </div>
  );
}
