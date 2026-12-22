"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";

export function CommentComposer({
  quote,
  busy,
  onCancel,
  onSubmit,
}: {
  quote: string;
  busy?: boolean;
  onCancel: () => void;
  onSubmit: (body: string) => void;
}) {
  const [body, setBody] = useState("");
  const [error, setError] = useState("");

  function submit() {
    if (!body.trim()) {
      setError("Write a comment first.");
      return;
    }
    setError("");
    onSubmit(body.trim());
  }

  return (
    <div className="border border-rule bg-sheet p-3">
      <p className="text-[12px] text-slate">Comment on</p>
      <p className="mt-0.5 border-l-2 border-baize pl-2 font-serif text-[13px]">{quote}</p>
      <label className="mt-2 block text-[12px] text-slate" htmlFor="comment-body">
        Your comment
      </label>
      <Textarea
        id="comment-body"
        value={body}
        onChange={(event) => setBody(event.target.value)}
        className="mt-1 text-[14px]"
      />
      {error ? (
        <p role="alert" className="mt-1 text-[12px] text-oxblood">
          {error}
        </p>
      ) : null}
      <div className="mt-2 flex gap-2">
        <Button type="button" onClick={submit} loading={busy} className="h-8 px-4 text-[13px]">
          Add comment
        </Button>
        <Button variant="secondary" type="button" onClick={onCancel} className="h-8 px-4 text-[13px]">
          Cancel
        </Button>
      </div>
    </div>
  );
}
