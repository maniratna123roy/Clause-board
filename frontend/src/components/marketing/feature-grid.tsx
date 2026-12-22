import {
  FileSearch,
  GitMerge,
  History,
  ShieldCheck,
  Sparkles,
  UsersRound,
} from "lucide-react";

const features = [
  {
    icon: ShieldCheck,
    title: "Private by case",
    body: "Firms never see each other's work. Inside a firm, only people added to a case can open it.",
    tone: "bg-teal-wash",
    tile: "bg-teal",
    border: "hover:border-teal",
    wide: true,
  },
  {
    icon: FileSearch,
    title: "Every value has a source",
    body: "Dates, amounts and terms show the sentence and version they came from.",
    tone: "bg-ochre-wash",
    tile: "bg-ochre",
    border: "hover:border-ochre",
  },
  {
    icon: GitMerge,
    title: "Merge with a bound approval",
    body: "A partner approves exact versions. Merge uses that approval once, in one transaction.",
    tone: "bg-plum-wash",
    tile: "bg-plum",
    border: "hover:border-plum",
  },
  {
    icon: Sparkles,
    title: "AI that only proposes",
    body: "Nothing changes until a person accepts. An answer that arrives late is discarded.",
    tone: "bg-rose-wash",
    tile: "bg-rose",
    border: "hover:border-rose",
  },
  {
    icon: UsersRound,
    title: "Roles enforced on the server",
    body: "Partner, editor and invited reviewer. Every read and write checks live membership.",
    tone: "bg-sky-wash",
    tile: "bg-sky",
    border: "hover:border-sky",
  },
  {
    icon: History,
    title: "A trace for every change",
    body: "Revisions stay immutable. Comments, approvals and access events carry the person and version.",
    tone: "bg-baize-wash",
    tile: "bg-baize",
    border: "hover:border-baize",
    wide: true,
  },
];

export function FeatureGrid() {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {features.map((feature, index) => {
        const Icon = feature.icon;
        return (
          <article
            key={feature.title}
            style={{ animationDelay: `${index * 60}ms` }}
            className={`hover-lift group relative overflow-hidden rounded-[24px] border border-rule ${feature.tone} p-6 ${feature.border} ${feature.wide ? "lg:col-span-2" : ""}`}
          >
            <div className="relative flex items-start justify-between gap-4">
              <span
                className={`flex h-11 w-11 items-center justify-center rounded-2xl ${feature.tile} text-white shadow-[0_10px_24px_-12px_rgba(12,12,12,0.7)] transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-110`}
              >
                <Icon size={20} strokeWidth={1.75} />
              </span>
              <span className="font-mono text-[11px] font-medium tracking-[0.12em] text-slate">
                0{index + 1}
              </span>
            </div>
            <h3 className="relative mt-4 text-[20px] leading-snug text-graphite">{feature.title}</h3>
            <p className="relative mt-1.5 max-w-[46ch] text-[14px] leading-relaxed text-slate">
              {feature.body}
            </p>
            <span
              className={`absolute inset-x-0 bottom-0 h-[3px] origin-left scale-x-0 ${feature.tile} transition-transform duration-300 group-hover:scale-x-100`}
            />
          </article>
        );
      })}
    </div>
  );
}
