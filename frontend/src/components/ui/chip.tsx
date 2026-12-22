import { cn } from "@/lib/utils/cn";

type Tone = "baize" | "ochre" | "oxblood" | "harbour" | "slate" | "plum" | "rose" | "teal" | "sky";

const tones: Record<Tone, string> = {
  baize: "border-baize/30 bg-baize-wash text-baize",
  ochre: "border-ochre/30 bg-ochre-wash text-ochre",
  oxblood: "border-oxblood/30 bg-oxblood-wash text-oxblood",
  harbour: "border-harbour/30 bg-harbour-wash text-harbour",
  slate: "border-rule-strong bg-paper text-slate",
  plum: "border-plum/30 bg-plum-wash text-plum",
  rose: "border-rose/30 bg-rose-wash text-rose",
  teal: "border-teal/30 bg-teal-wash text-teal",
  sky: "border-sky/30 bg-sky-wash text-sky",
};

export function Chip({
  tone = "slate",
  children,
}: {
  tone?: Tone;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2 py-0.5 text-[12px] font-medium transition-colors",
        tones[tone],
      )}
    >
      {children}
    </span>
  );
}
