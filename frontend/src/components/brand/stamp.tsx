"use client";

import { useEffect, useId, useState } from "react";

import { cn } from "@/lib/utils/cn";
import { formatDate, shortHash } from "@/lib/utils/format";

export function Stamp({
  approverName,
  resultHash,
  createdAt,
  superseded = false,
  caption,
  pressed = false,
}: {
  approverName: string;
  resultHash: string;
  createdAt?: string | null;
  superseded?: boolean;
  caption?: string;
  pressed?: boolean;
}) {
  const pathId = useId().replace(/:/g, "");
  const [animating, setAnimating] = useState(false);

  useEffect(() => {
    if (!pressed || superseded) return;
    setAnimating(true);
    const timer = setTimeout(() => setAnimating(false), 240);
    return () => clearTimeout(timer);
  }, [pressed, superseded]);

  const stroke = superseded ? "var(--slate)" : "var(--baize)";
  return (
    <figure className="inline-flex flex-col items-center">
      <svg
        width="176"
        height="176"
        viewBox="0 0 176 176"
        role="img"
        aria-label={
          superseded
            ? "Superseded approval stamp"
            : `Approved for these versions by ${approverName}`
        }
        className={cn(
          "origin-center",
          animating && "motion-safe:animate-[stamp-press_200ms_ease-out]",
        )}
      >
        <defs>
          <path
            id={pathId}
            d="M 26 88 A 62 62 0 1 1 150 88 A 62 62 0 1 1 26 88"
            fill="none"
          />
        </defs>
        <circle cx="88" cy="88" r="82" fill="none" stroke={stroke} strokeWidth="1.25" />
        <circle cx="88" cy="88" r="76" fill="none" stroke={stroke} strokeWidth="1.25" />
        <circle cx="88" cy="88" r="52" fill="none" stroke={stroke} strokeWidth="1" />
        <text
          fill={stroke}
          fontSize="10.5"
          letterSpacing="1.4"
          fontFamily="var(--font-sans)"
        >
          <textPath href={`#${pathId}`} startOffset="50%" textAnchor="middle">
            APPROVED FOR THESE VERSIONS
          </textPath>
        </text>
        <text
          x="88"
          y="78"
          textAnchor="middle"
          fill={stroke}
          fontSize="13"
          fontFamily="var(--font-sans)"
          fontWeight="600"
        >
          {approverName}
        </text>
        <text
          x="88"
          y="96"
          textAnchor="middle"
          fill={stroke}
          fontSize="11"
          fontFamily="var(--font-sans)"
        >
          {formatDate(createdAt)}
        </text>
        <text
          x="88"
          y="114"
          textAnchor="middle"
          fill={stroke}
          fontSize="10"
          fontFamily="ui-monospace, monospace"
        >
          {shortHash(resultHash)}
        </text>
        {superseded ? (
          <line
            x1="30"
            y1="146"
            x2="146"
            y2="30"
            stroke="var(--slate)"
            strokeWidth="2.5"
          />
        ) : null}
      </svg>
      {superseded ? (
        <figcaption className="mt-1 text-[12px] text-slate">
          {caption ?? "Superseded: branch changed"}
        </figcaption>
      ) : null}
    </figure>
  );
}
