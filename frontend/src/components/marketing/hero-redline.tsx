"use client";

import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";

import { Stamp } from "@/components/brand/stamp";
import { SyncStatus } from "@/components/editor/sync-status";

const STEPS = [
  { delay: 500, stage: 1 },
  { delay: 1300, stage: 2 },
  { delay: 2100, stage: 3 },
  { delay: 2800, stage: 4 },
];

export function HeroRedline() {
  const [stage, setStage] = useState(0);
  const [run, setRun] = useState(0);

  useEffect(() => {
    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setStage(4);
      return;
    }
    const timers = STEPS.map((step) =>
      setTimeout(() => setStage((current) => Math.max(current, step.stage)), step.delay),
    );
    return () => timers.forEach((timer) => clearTimeout(timer));
  }, [run]);

  function replay() {
    setStage(0);
    setRun((value) => value + 1);
  }

  return (
    <div>
      <div className="rounded-[20px] bg-sheet p-6 shadow-[0_1px_2px_rgba(12,12,12,.06),0_14px_36px_-16px_rgba(12,12,12,.22)] sm:p-7">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule pb-3">
          <span className="flex items-center gap-2 text-[12px] text-slate">
            <span className="h-2 w-2 rounded-full bg-teal" />
            Share purchase agreement · working draft
          </span>
          <SyncStatus
            state={stage >= 3 ? "conflict" : stage >= 1 ? "saving" : "saved"}
            savedAt="12:04"
          />
        </div>
        <div className="mt-4 rounded-2xl bg-plum-wash px-4 py-3">
          <p className="font-serif text-[20px] font-semibold text-graphite">2. Liability cap</p>
          <p className="mt-2 font-serif text-[17px] leading-[1.65] text-graphite">
            The Seller&apos;s aggregate liability shall not exceed{" "}
            <span className="rounded bg-rose-wash px-1 text-rose line-through">INR 3,000,000</span>
            {stage >= 1 ? (
              <>
                {" "}
                <ins
                  className="rounded bg-teal-wash px-1 no-underline"
                  style={{ color: "var(--teal)" }}
                  title="Arjun Mehta"
                >
                  INR 4,000,000
                </ins>
              </>
            ) : null}
            {stage >= 2 ? (
              <>
                {" "}
                <ins
                  className="rounded bg-ochre-wash px-1 no-underline"
                  style={{ color: "var(--ochre)" }}
                  title="Nisha Verma"
                >
                  (or INR 5,000,000)
                </ins>
              </>
            ) : null}
            .
            <sup className="ml-1 text-[11px] font-semibold text-plum">1</sup>
          </p>
        </div>
        <div className="mt-4 rounded-2xl border border-rule bg-sky-wash px-3.5 py-3 text-[13px]">
          <p className="flex items-center gap-2 font-medium text-graphite">
            <span className="h-6 w-6 rounded-full bg-sky text-center text-[10px] leading-6 text-white">
              KS
            </span>
            Reviewer note · Kabir Shah
          </p>
          <p className="mt-1.5 text-slate">
            &ldquo;Check which cap the client agreed to.&rdquo; Citation: Commercial terms, page 1.
          </p>
        </div>
        {stage >= 4 ? (
          <div className="animate-pop-in mt-4 flex flex-wrap items-center gap-4 border-t border-rule pt-4">
            <Stamp approverName="Maya Sen" resultHash="9f3c1a72" createdAt="2026-12-22" pressed />
            <p className="text-[13px] text-slate">
              Approved for these versions. Combined text{" "}
              <span className="rounded bg-baize-wash px-1 font-mono text-[12px] text-baize">9f3c1a72</span>.
            </p>
          </div>
        ) : null}
      </div>
      <button
        type="button"
        onClick={replay}
        className="group mt-3 inline-flex items-center gap-1.5 rounded-full border border-rule bg-sheet/80 px-3.5 py-1.5 text-[13px] font-medium text-slate transition-all duration-200 hover:border-plum hover:bg-plum-wash hover:text-plum"
      >
        <RefreshCw size={13} className="transition-transform duration-500 group-hover:rotate-180" />
        Replay the sequence
      </button>
    </div>
  );
}
