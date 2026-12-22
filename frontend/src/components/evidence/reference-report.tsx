import { Chip } from "@/components/ui/chip";
import type { ReferenceReport as Report } from "@/lib/api/client";

export function ReferenceReport({
  report,
  title = "Comment and citation check",
}: {
  report: Report | null;
  title?: string;
}) {
  if (!report) return null;
  const items = report.items;
  return (
    <section className="border-t border-rule pt-4">
      <h2 className="text-[18px]">{title}</h2>
      {items.length === 0 ? (
        <p className="mt-2 text-[13px] text-slate">
          No comments or citations point at older sources for this case yet.
        </p>
      ) : (
        <ul className="mt-2 divide-y divide-rule border-y border-rule">
          {items.map((item) => (
            <li key={`${item.kind}-${item.id}`} className="px-1 py-2.5">
              <div className="flex flex-wrap items-center gap-2">
                <Chip
                  tone={
                    item.status === "Still valid"
                      ? "baize"
                      : item.status === "Needs another look"
                        ? "ochre"
                        : "oxblood"
                  }
                >
                  {item.status}
                </Chip>
                <span className="text-[12px] text-slate">
                  {item.kind.startsWith("citation") ? "Citation" : "Comment"}
                  {item.where ? ` · found in ${item.where}` : ""}
                </span>
              </div>
              <p className="mt-1 border-l-2 border-rule pl-2 font-serif text-[14px]">
                {item.quote}
              </p>
              <p className="mt-1 text-[12px] text-slate">{item.note}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
