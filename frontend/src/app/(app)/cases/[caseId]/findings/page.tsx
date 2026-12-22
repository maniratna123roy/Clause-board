"use client";

import { use, useState } from "react";

import { FindingsTable } from "@/components/evidence/findings-table";
import { ReferenceReport } from "@/components/evidence/reference-report";
import { Banner } from "@/components/ui/banner";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import { useCase, useCaseTree } from "@/lib/api/hooks/use-cases";
import {
  useConfirmFinding,
  useCorrectFinding,
  useExtractFindings,
  useFindings,
  useReferenceCheck,
} from "@/lib/api/hooks/use-evidence";
import { useCan } from "@/lib/auth/use-can";

export default function FindingsPage({ params }: { params: Promise<{ caseId: string }> }) {
  const { caseId } = use(params);
  const { toast } = useToast();
  const { data: caseData } = useCase(caseId);
  const { can } = useCan(caseData?.allowed_actions);
  const { data, isLoading } = useFindings(caseId);
  const { data: tree } = useCaseTree(caseId);
  const extract = useExtractFindings(caseId);
  const correct = useCorrectFinding(caseId);
  const confirm = useConfirmFinding(caseId);
  const [sourceFile, setSourceFile] = useState("");
  const { data: report } = useReferenceCheck(caseId, sourceFile, Boolean(sourceFile));
  const files = tree?.files ?? [];

  async function runExtract() {
    try {
      const result = await extract.mutateAsync();
      toast(`Extraction found ${result.inserted} new rows.`);
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not run extraction.", "error");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-[18px] text-graphite">Findings</h2>
          <p className="mt-1 text-[13px] text-slate">
            Every date, amount and term keeps the sentence it came from and the version of
            the source file.
          </p>
        </div>
        {can("doc.edit") ? (
          <Button type="button" variant="secondary" onClick={runExtract} loading={extract.isPending}>
            Extract findings
          </Button>
        ) : null}
      </div>

      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-4/5" />
        </div>
      ) : (
        <FindingsTable
          caseId={caseId}
          caseData={caseData}
          fields={data?.fields ?? []}
          busy={correct.isPending}
          onCorrect={async (row, value, reason) => {
            try {
              await correct.mutateAsync({
                findingId: row.id,
                value_raw: value,
                reason,
                field_key: row.field_key,
              });
              toast("Correction saved.");
            } catch (error) {
              toast(error instanceof Error ? error.message : "Could not save the correction.", "error");
            }
          }}
          onConfirm={async (findingId) => {
            try {
              await confirm.mutateAsync(findingId);
              toast("Finding confirmed.");
            } catch (error) {
              toast(error instanceof Error ? error.message : "Could not confirm this finding.", "error");
            }
          }}
        />
      )}

      <div className="border-t border-rule pt-4">
        <label className="text-[13px] font-medium text-graphite" htmlFor="reference-source">
          Check comments and citations against a source version
        </label>
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <select
            id="reference-source"
            value={sourceFile}
            onChange={(event) => setSourceFile(event.target.value)}
            className="h-9 rounded-full border border-rule bg-sheet px-4 text-[13px]"
          >
            <option value="">Choose a source file</option>
            {files.map((file) => (
              <option key={file.id} value={file.id}>
                {file.filename}
              </option>
            ))}
          </select>
          {report ? (
            <span className="text-[12px] text-slate">
              {report.items.length} {report.items.length === 1 ? "reference" : "references"} checked
            </span>
          ) : null}
        </div>
        {sourceFile ? (
          <div className="mt-3">
            <ReferenceReport report={report ?? null} />
          </div>
        ) : (
          <div className="mt-3">
            <Banner
              tone="harbour"
              message="Choose a source revision to see which comments and citations still point to the right sentence."
            />
          </div>
        )}
      </div>
    </div>
  );
}
