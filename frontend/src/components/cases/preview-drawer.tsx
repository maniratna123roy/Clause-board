"use client";

import { X } from "lucide-react";
import { useEffect, useRef } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api/client";

function useSourceBlocks(caseId: string, fileId: string, enabled: boolean) {
  return useQuery({
    queryKey: ["cases", caseId, "files", fileId, "blocks"],
    queryFn: () => api.sourceBlocks(caseId, fileId),
    enabled,
    retry: false,
  });
}

export function PreviewDrawer({
  caseId,
  file,
  onClose,
}: {
  caseId: string;
  file: { id: string; filename: string; mime?: string; size?: number } | null;
  onClose: () => void;
}) {
  const overlayRef = useRef<HTMLDivElement>(null);
  const isPdf = file?.mime === "application/pdf" || file?.filename.endsWith(".pdf");
  const isDocx = !isPdf;

  const { data: blocksData, isLoading: blocksLoading } = useSourceBlocks(
    caseId,
    file?.id ?? "",
    Boolean(file && isDocx),
  );

  // Close on Escape
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!file) return null;

  const previewUrl = `/api/cases/${caseId}/files/${file.id}/preview`;

  return (
    <>
      {/* Backdrop */}
      <div
        ref={overlayRef}
        className="fixed inset-0 z-40 bg-graphite/30"
        onClick={onClose}
        aria-hidden
      />

      {/* Drawer */}
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Preview: ${file.filename}`}
        className="fixed bottom-0 right-0 top-0 z-50 flex w-full max-w-2xl flex-col bg-sheet shadow-[0_0_48px_rgba(12,12,12,0.2)]"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-rule px-6 py-4">
          <div className="min-w-0">
            <p className="truncate text-[15px] font-medium text-graphite">{file.filename}</p>
            {file.size ? (
              <p className="text-[12px] text-slate">{formatBytes(file.size)}</p>
            ) : null}
          </div>
          <button
            type="button"
            aria-label="Close preview"
            onClick={onClose}
            className="ml-4 shrink-0 rounded-full p-1.5 text-slate transition-colors hover:bg-baize-wash hover:text-graphite focus-visible:outline-2 focus-visible:outline-baize"
          >
            <X size={16} />
          </button>
        </div>

        {/* Content */}
        <div className="min-h-0 flex-1 overflow-y-auto">
          {isPdf ? (
            <iframe
              src={previewUrl}
              title={file.filename}
              className="h-full w-full"
              style={{ minHeight: "calc(100vh - 72px)" }}
            />
          ) : blocksLoading ? (
            <div className="space-y-3 p-6">
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-5/6" />
              <Skeleton className="h-4 w-4/6" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-3/4" />
            </div>
          ) : (
            <div className="px-8 py-6 font-serif text-[16px] leading-relaxed text-graphite"
                 style={{ lineHeight: "1.65" }}>
              {(blocksData?.items ?? []).map((block, i) => (
                <DocxBlock key={i} block={block} />
              ))}
              {(!blocksData?.items || blocksData.items.length === 0) ? (
                <p className="text-[14px] text-slate">No text content could be extracted from this file.</p>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </>
  );
}

function DocxBlock({ block }: { block: { type: string; text: string; page?: number | null } }) {
  const { type, text } = block;
  if (!text.trim()) return null;

  if (type === "heading") {
    return (
      <h2 className="mb-3 mt-6 text-[15px] font-semibold text-graphite first:mt-0">
        {text}
      </h2>
    );
  }
  if (type === "list_item") {
    return (
      <p className="mb-2 pl-4 text-[15px] before:mr-2 before:content-['·']">{text}</p>
    );
  }
  return <p className="mb-3 text-[15px]">{text}</p>;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
