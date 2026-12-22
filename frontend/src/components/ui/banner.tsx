import { cn } from "@/lib/utils/cn";

type Tone = "baize" | "oxblood" | "ochre" | "harbour";

const toneStyles: Record<Tone, string> = {
  baize: "border-baize bg-baize-wash text-baize",
  oxblood: "border-oxblood bg-oxblood-wash text-oxblood",
  ochre: "border-ochre bg-ochre-wash text-ochre",
  harbour: "border-harbour bg-harbour-wash text-harbour",
};

export function Banner({
  tone,
  message,
  action,
}: {
  tone: Tone;
  message: string;
  action?: { label: string; onClick: () => void };
}) {
  return (
    <div
      className={cn(
        "flex w-full items-center justify-between gap-4 border-l-[3px] px-4 py-3 text-[14px]",
        toneStyles[tone],
      )}
    >
      <span>{message}</span>
      {action ? (
        <button
          type="button"
          onClick={action.onClick}
          className="shrink-0 font-medium underline underline-offset-4"
        >
          {action.label}
        </button>
      ) : null}
    </div>
  );
}
