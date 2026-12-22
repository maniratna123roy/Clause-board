"use client";

import { notFound, useSearchParams } from "next/navigation";
import { Suspense, use } from "react";

import { DocumentEditor, DocumentEditorLoading } from "@/components/editor/document-editor";
import { useDocument } from "@/lib/api/hooks/use-documents";

function EditorInner({ caseId, docId }: { caseId: string; docId: string }) {
  const searchParams = useSearchParams();
  const branchParam = searchParams.get("branch") ?? undefined;
  const cite = searchParams.get("cite") ?? undefined;
  const { data: doc, isLoading, isError } = useDocument(docId, branchParam);

  if (isError) notFound();
  if (isLoading || !doc) return <DocumentEditorLoading />;
  const branchId = branchParam ?? doc.branch.id;
  return (
    <DocumentEditor
      key={branchId}
      caseId={caseId}
      docId={docId}
      branchId={branchId}
      doc={doc}
      cite={cite}
    />
  );
}

export default function DocumentPage({
  params,
}: {
  params: Promise<{ caseId: string; docId: string }>;
}) {
  const { caseId, docId } = use(params);
  return (
    <Suspense fallback={<DocumentEditorLoading />}>
      <EditorInner caseId={caseId} docId={docId} />
    </Suspense>
  );
}
