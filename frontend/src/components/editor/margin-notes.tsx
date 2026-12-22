"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import type { Comment } from "@/lib/api/client";
import { formatTime } from "@/lib/utils/format";

function locationTone(status: string) {
  if (status === "ok") return "baize" as const;
  if (status === "moved") return "harbour" as const;
  if (status === "text_changed") return "ochre" as const;
  return "oxblood" as const;
}

function locationLabel(status: string) {
  if (status === "ok") return "Anchored";
  if (status === "moved") return "Moved";
  if (status === "text_changed") return "Text changed, needs another look";
  return "Location unresolved";
}

export function MarginNotes({
  comments,
  canComment,
  onResolve,
  onReopen,
  onReply,
}: {
  comments: Comment[];
  canComment: boolean;
  onResolve: (commentId: string) => void;
  onReopen: (commentId: string) => void;
  onReply: (commentId: string, body: string) => void;
}) {
  const [replyFor, setReplyFor] = useState<string | null>(null);
  const [replyBody, setReplyBody] = useState("");
  const roots = comments.filter((comment) => !comment.parent_id);
  const replies = (parentId: string) => comments.filter((item) => item.parent_id === parentId);

  if (roots.length === 0) {
    return (
      <p className="text-[13px] text-slate">
        No comments on this paragraph yet. Select text in the sheet to add one.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {roots.map((comment) => (
        <article key={comment.id} className="border-l-2 border-rule pl-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[13px] font-medium text-graphite">
              {comment.author_name ?? "Someone"}
            </span>
            <span className="text-[12px] text-slate">{formatTime(comment.created_at)}</span>
            <Chip tone={locationTone(comment.location_status)}>
              {locationLabel(comment.location_status)}
            </Chip>
            {comment.status === "resolved" ? <Chip tone="slate">Resolved</Chip> : null}
          </div>
          <p className="mt-1 border-l-2 border-baize pl-2 font-serif text-[13px] text-slate">
            {comment.anchor_quote}
          </p>
          <p className="mt-1.5 text-[14px] text-graphite">{comment.body}</p>
          {replies(comment.id).map((reply) => (
            <div key={reply.id} className="mt-2 border-l border-rule pl-2">
              <p className="text-[12px] text-slate">
                {reply.author_name ?? "Someone"} · {formatTime(reply.created_at)}
              </p>
              <p className="text-[13px] text-graphite">{reply.body}</p>
            </div>
          ))}
          {canComment ? (
            <div className="mt-2 flex flex-wrap items-center gap-2">
              {comment.status === "open" ? (
                <Button variant="ghost" type="button" className="h-7 px-2 text-[13px]" onClick={() => onResolve(comment.id)}>
                  Resolve
                </Button>
              ) : (
                <Button variant="ghost" type="button" className="h-7 px-2 text-[13px]" onClick={() => onReopen(comment.id)}>
                  Reopen
                </Button>
              )}
              <Button
                variant="ghost"
                type="button"
                className="h-7 px-2 text-[13px]"
                onClick={() => setReplyFor(replyFor === comment.id ? null : comment.id)}
              >
                Reply
              </Button>
            </div>
          ) : null}
          {replyFor === comment.id ? (
            <form
              className="mt-2 flex gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                if (!replyBody.trim()) return;
                onReply(comment.id, replyBody.trim());
                setReplyBody("");
                setReplyFor(null);
              }}
            >
              <input
                aria-label="Reply"
                value={replyBody}
                onChange={(event) => setReplyBody(event.target.value)}
                className="h-8 min-w-0 flex-1 rounded-full border border-rule bg-sheet px-3 text-[13px]"
                placeholder="Write a reply"
              />
              <Button type="submit" className="h-8 px-3 text-[13px]">
                Send
              </Button>
            </form>
          ) : null}
        </article>
      ))}
    </div>
  );
}
