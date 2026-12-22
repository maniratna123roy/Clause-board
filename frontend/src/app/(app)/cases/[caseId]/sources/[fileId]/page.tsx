"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, use } from "react";

import { SourceViewer } from "@/components/evidence/source-viewer";
import { Banner } from "@/components/ui/banner";
import { useCaseTree } from "@/lib/api/hooks/use-cases";

function SourceInner({ caseId, fileId }: { caseId: string; fileId: string }) {
  const searchParams = useSearchParams();
  const block = searchParams.get("block") ?? undefined;
  const cite = searchParams.get("cite") ?? undefined;
  const { data, isLoading } = useCaseTree(caseId);
  const file = (data?.files ?? []).find((item) => item.id === fileId);
  return (
    <div className="space-y-4">
      <p className="text-[13px]">
        <Link
          href={`/cases/${caseId}/findings`}
          className="text-baize underline underline-offset-4"
        >
          Findings
        </Link>{" "}
        <span className="text-slate">/ source</span>
      </p>
      <h1 className="text-[24px]">
        {isLoading ? "Loading source…" : file ? file.filename : "Source unavailable"}
      </h1>
      {file?.status === "superseded" ? (
        <Banner
          tone="ochre"
          message="Older version. This file is kept for the record; a newer revision replaced it."
        />
      ) : null}
      {!isLoading && !file ? (
        <Banner
          tone="oxblood"
          message="Source unavailable. The file is missing or you don't have access to it."
        />
      ) : null}
      <div className="border border-rule bg-sheet">
        <SourceViewer fileId={fileId} cite={cite} blockId={block} filename={file?.filename} />
      </div>
    </div>
  );
}

export default function SourcePage({
  params,
}: {
  params: Promise<{ caseId: string; fileId: string }>;
}) {
  const { caseId, fileId } = use(params);
  return (
    <Suspense fallback={<p className="text-[13px] text-slate">Loading source…</p>}>
      <SourceInner caseId={caseId} fileId={fileId} />
    </Suspense>
  );
}
