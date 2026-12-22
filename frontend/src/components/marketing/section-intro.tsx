import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

type Tone = "teal" | "plum" | "ochre" | "rose" | "sky" | "baize";

const eyebrowTones: Record<Tone, string> = {
  teal: "bg-teal-wash text-teal",
  plum: "bg-plum-wash text-plum",
  ochre: "bg-ochre-wash text-ochre",
  rose: "bg-rose-wash text-rose",
  sky: "bg-sky-wash text-sky",
  baize: "bg-baize-wash text-baize",
};

export function SectionIntro({
  id,
  eyebrow,
  title,
  tone = "teal",
  icon: Icon,
  children,
}: {
  id?: string;
  eyebrow: string;
  title: string;
  tone?: Tone;
  icon: LucideIcon;
  children?: ReactNode;
}) {
  return (
    <div className="max-w-[60ch]">
      <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12px] font-medium ${eyebrowTones[tone]}`}>
        <Icon size={13} strokeWidth={1.75} />
        {eyebrow}
      </span>
      <h2 id={id} className="mt-3 text-[32px] leading-[1.15] lg:text-[40px]">
        {title}
      </h2>
      {children ? (
        <div className="mt-3 space-y-2 text-[15px] leading-[1.65] text-field-muted">{children}</div>
      ) : null}
    </div>
  );
}
