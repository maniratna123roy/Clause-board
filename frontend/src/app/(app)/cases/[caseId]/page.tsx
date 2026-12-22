"use client";

import Link from "next/link";
import { File, Folder } from "lucide-react";
import { use, useState } from "react";

import { PreviewDrawer } from "@/components/cases/preview-drawer";
import { UploadDialog } from "@/components/cases/upload-dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useToast } from "@/components/ui/toaster";
import { useCase, useCaseSearch, useCaseTree } from "@/lib/api/hooks/use-cases";
import { useDocuments, useImportAsDocument } from "@/lib/api/hooks/use-documents";
import { useCan } from "@/lib/auth/use-can";
import type { FileItem, FolderItem } from "@/lib/api/client";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

type PreviewFile = { id: string; filename: string; mime?: string; size?: number };

export default function DocumentsPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);
  const [query, setQuery] = useState("");
  const [preview, setPreview] = useState<PreviewFile | null>(null);
  const { data: caseData } = useCase(caseId);
  const { data: treeData, isLoading } = useCaseTree(caseId);
  const { data: docsData, isLoading: docsLoading } = useDocuments(caseId);
  const { data: searchData, isLoading: searchLoading } = useCaseSearch(caseId, query);
  const importDoc = useImportAsDocument(caseId);
  const { toast } = useToast();
  const { can } = useCan(caseData?.allowed_actions);

  const isSearching = query.trim().length > 1;
  const folders: FolderItem[] = treeData?.folders ?? [];
  const files: FileItem[] = treeData?.files ?? [];
  const documents = docsData?.items ?? [];
  const isEmpty = !isLoading && folders.length === 0 && files.length === 0;

  async function importFile(file: FileItem) {
    try {
      const result = await importDoc.mutateAsync({ fileId: file.id });
      window.location.href = `/cases/${caseId}/docs/${result.document_id}`;
    } catch (error) {
      toast(error instanceof Error ? error.message : "Could not import this file.", "error");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-[18px] text-graphite">Documents</h2>
        {docsLoading ? (
          <Skeleton className="mt-3 h-10 w-full" />
        ) : documents.length === 0 ? (
          <p className="mt-2 text-[14px] text-slate">
            No documents yet. Import a Word file from the source list below to start
            drafting.
          </p>
        ) : (
          <ul className="mt-3 divide-y divide-rule border-y border-rule">
            {documents.map((doc) => (
              <li key={doc.id} className="flex items-center justify-between gap-3 py-2.5">
                <Link
                  href={`/cases/${caseId}/docs/${doc.id}`}
                  className="text-[15px] font-medium text-baize underline underline-offset-4"
                >
                  {doc.title}
                </Link>
                <span className="text-[12px] text-slate">
                  {doc.revision_count} {doc.revision_count === 1 ? "version" : "versions"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="flex items-center justify-between gap-4 border-t border-rule pt-4">
        <Input
          type="search"
          placeholder="Search source files…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="max-w-sm"
        />
        {can("file.upload") ? <UploadDialog caseId={caseId} /> : null}
      </div>

      {isSearching ? (
        <div>
          {searchLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-3 w-full" />
              <Skeleton className="h-3 w-4/5" />
            </div>
          ) : searchData && searchData.items.length > 0 ? (
            <ul className="divide-y divide-rule border-y border-rule">
              {searchData.items.map((result) => (
                <li key={result.file_id} className="flex items-start gap-3 px-1 py-3">
                  <File size={16} className="mt-0.5 shrink-0 text-slate" />
                  <div className="min-w-0 flex-1">
                    <button
                      type="button"
                      onClick={() => setPreview({ id: result.file_id, filename: result.filename })}
                      className="text-[14px] font-medium text-baize underline underline-offset-4"
                    >
                      {result.filename}
                    </button>
                    <p className="mt-0.5 text-[13px] text-slate">{result.snippet}</p>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              illustration="nomatch"
              message="No documents matched your search."
            />
          )}
        </div>
      ) : isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-4/5" />
        </div>
      ) : isEmpty ? (
        <EmptyState message="No documents yet. Upload an agreement or create a folder to begin." />
      ) : (
        <ul className="divide-y divide-rule border-y border-rule">
          {folders.map((folder) => (
            <li key={folder.id} className="flex items-center gap-3 px-1 py-2.5">
              <Folder size={16} className="shrink-0 text-ochre" />
              <span className="text-[14px] font-medium text-graphite">{folder.name}</span>
            </li>
          ))}
          {files.map((file) => (
            <li key={file.id} className="flex flex-wrap items-center gap-3 px-1 py-2.5">
              <File size={16} className="shrink-0 text-slate" />
              <button
                type="button"
                onClick={() => setPreview({ id: file.id, filename: file.filename, size: file.size })}
                className="min-w-0 flex-1 truncate text-left text-[14px] text-baize underline underline-offset-4"
              >
                {file.filename}
              </button>
              {file.status === "superseded" ? (
                <span className="text-[12px] text-ochre">Older version</span>
              ) : null}
              <Link
                href={`/cases/${caseId}/sources/${file.id}`}
                className="text-[13px] text-slate underline underline-offset-4 hover:text-graphite"
              >
                Source
              </Link>
              {can("doc.edit") && file.filename.toLowerCase().endsWith(".docx") ? (
                <button
                  type="button"
                  onClick={() => importFile(file)}
                  className="text-[13px] text-baize underline underline-offset-4"
                >
                  Import as document
                </button>
              ) : null}
              <span className="shrink-0 text-[13px] text-slate">{formatBytes(file.size)}</span>
            </li>
          ))}
        </ul>
      )}

      <PreviewDrawer caseId={caseId} file={preview} onClose={() => setPreview(null)} />
    </div>
  );
}
