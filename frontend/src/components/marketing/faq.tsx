import { ChevronDown } from "lucide-react";

const questions: [string, string][] = [
  [
    "Can anyone see another client's case?",
    "No. Visibility follows case membership. A non-member gets the same not found response as for a case that doesn't exist.",
  ],
  [
    "What happens if access is removed while someone is typing?",
    "The open editor closes its connection, shows a banner, and does not send the unsent changes. The count of unsaved changes is shown.",
  ],
  [
    "Does an old approval still count after the draft changes?",
    "No. An approval names the exact two versions and the combined text hash. If either branch or the combined text changes, the approval is marked superseded.",
  ],
  [
    "Can the AI change an agreement by itself?",
    "No. AI output is a proposal. It changes nothing until a person accepts it, and a reply that arrives after the text changed is discarded.",
  ],
  [
    "Which Word formatting is kept?",
    "Headings, lists, bold, italic and Hindi text survive import and export. Comments, approvals and tracked changes stay in Clauseboard.",
  ],
];

export function Faq() {
  return (
    <div className="space-y-2.5">
      {questions.map(([question, answer]) => (
        <details
          key={question}
          className="group rounded-2xl border border-rule bg-sheet px-4 py-3 transition-all duration-200 open:border-plum open:bg-plum-wash hover:border-plum"
        >
          <summary className="flex cursor-pointer list-none items-center justify-between gap-3 text-[15px] font-medium text-graphite">
            {question}
            <ChevronDown
              size={16}
              className="shrink-0 text-slate transition-transform duration-300 group-open:rotate-180 group-open:text-plum"
            />
          </summary>
          <p className="mt-2 max-w-[72ch] text-[14px] leading-[1.65] text-slate">{answer}</p>
        </details>
      ))}
    </div>
  );
}
