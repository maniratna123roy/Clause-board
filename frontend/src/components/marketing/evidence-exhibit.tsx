import { FileSearch } from "lucide-react";

import { Chip } from "@/components/ui/chip";

export function EvidenceExhibit() {
  return (
    <div className="hover-lift overflow-hidden rounded-[26px] border border-rule bg-sheet shadow-[0_24px_60px_-42px_rgba(12,12,12,0.55)]">
      <div className="flex items-center gap-2.5 border-b border-rule bg-ochre-wash px-5 py-3">
        <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-ochre text-white">
          <FileSearch size={15} strokeWidth={1.75} />
        </span>
        <p className="text-[13px] font-medium text-graphite">Evidence table · effective date and notice</p>
      </div>
      <div className="p-5">
        <div className="overflow-hidden rounded-2xl border border-rule">
          <table className="w-full border-collapse text-[13px]">
            <thead>
              <tr className="bg-paper/70 text-left text-[11px] uppercase tracking-[0.08em] text-slate">
                <th className="px-3 py-2 font-medium">Field</th>
                <th className="px-3 py-2 font-medium">Value</th>
                <th className="px-3 py-2 font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-rule transition-colors hover:bg-ochre-wash/40">
                <td className="px-3 py-2.5">Effective date</td>
                <td className="px-3 py-2.5 font-medium">15 June 2027</td>
                <td className="px-3 py-2.5">
                  <Chip tone="ochre">Different values</Chip>
                </td>
              </tr>
              <tr className="border-t border-rule transition-colors hover:bg-ochre-wash/40">
                <td className="px-3 py-2.5">Effective date</td>
                <td className="px-3 py-2.5 font-medium">1 July 2027</td>
                <td className="px-3 py-2.5">
                  <Chip tone="ochre">Different values</Chip>
                </td>
              </tr>
              <tr className="border-t border-rule transition-colors hover:bg-paper/60">
                <td className="px-3 py-2.5">Notice period</td>
                <td className="px-3 py-2.5 font-medium">Unknown</td>
                <td className="px-3 py-2.5">
                  <Chip tone="slate">Unknown</Chip>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div className="mt-4 rounded-2xl border-l-4 border-baize bg-baize-wash px-4 py-3">
          <p className="font-serif text-[15px] leading-[1.65]">
            This agreement takes effect on{" "}
            <mark className="rounded bg-ochre-wash px-1 font-semibold text-graphite">
              15 June 2027
            </mark>
            .
          </p>
          <p className="mt-2 font-serif text-[15px] leading-[1.65]">
            सूचना की अवधि अभी तय नहीं हुई है।
          </p>
          <p className="mt-2 flex flex-wrap items-center gap-2 text-[12px] text-slate">
            Commercial terms · revision 1
            <span className="rounded-full bg-sheet px-2 py-0.5 font-mono text-[11px] text-teal">
              15 June 2027
            </span>
          </p>
        </div>
      </div>
    </div>
  );
}
