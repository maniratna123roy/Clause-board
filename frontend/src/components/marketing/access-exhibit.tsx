import { Building2, LockKeyhole, UsersRound } from "lucide-react";

const firms = [
  {
    name: "Mehta & Rao Legal",
    tone: "bg-teal-wash",
    tile: "bg-teal",
    border: "hover:border-teal",
    cases: [
      { name: "Sahyadri acquisition", people: "Maya Sen, Arjun Rao, Nisha Verma (not Kabir)" },
      { name: "Aravali Pharma licence", people: "Maya Sen, Nisha Verma only" },
    ],
  },
  {
    name: "Iyer & Menon Associates",
    tone: "bg-plum-wash",
    tile: "bg-plum",
    border: "hover:border-plum",
    cases: [{ name: "Malabar Foods distribution", people: "Leena Iyer only" }],
  },
];

export function AccessExhibit() {
  return (
    <div className="hover-lift overflow-hidden rounded-[26px] border border-rule bg-sheet shadow-[0_24px_60px_-42px_rgba(0,0,0,0.55)]">
      <div className="grid md:grid-cols-2">
        {firms.map((firm, index) => (
          <section
            key={firm.name}
            className={`${firm.tone} p-5 ${index === 0 ? "border-b border-rule md:border-b-0 md:border-r" : ""}`}
          >
            <div className="flex items-center gap-2.5">
              <span className={`flex h-9 w-9 items-center justify-center rounded-xl ${firm.tile} text-white shadow-[0_8px_18px_-10px_rgba(12,12,12,0.7)]`}>
                <Building2 size={16} strokeWidth={1.75} />
              </span>
              <h3 className="font-serif text-[19px] text-graphite">{firm.name}</h3>
            </div>
            <ul className="mt-4 space-y-2.5">
              {firm.cases.map((item) => (
                <li
                  key={item.name}
                  className={`group rounded-xl border border-rule bg-sheet p-3 transition-all duration-200 hover:-translate-y-0.5 ${firm.border}`}
                >
                  <p className="flex items-center gap-1.5 text-[14px] font-medium text-graphite">
                    <LockKeyhole size={13} className="text-teal" />
                    {item.name}
                  </p>
                  <p className="mt-1 flex items-start gap-1.5 text-[12px] leading-relaxed text-slate">
                    <UsersRound size={12} className="mt-0.5 shrink-0" />
                    {item.people}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <p className="border-t border-rule bg-rose-wash px-5 py-3.5 text-[13px] text-slate">
        Anyone else gets the same &ldquo;not found&rdquo; as a document that doesn&rsquo;t exist.
      </p>
    </div>
  );
}
