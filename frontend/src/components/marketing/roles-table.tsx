import { Check, X } from "lucide-react";

import { Table } from "@/components/ui/table";

const rows: [string, boolean, boolean, boolean][] = [
  ["Read documents and sources", true, true, true],
  ["Comment and resolve comments", true, true, true],
  ["Edit text, upload files, create branches", true, true, false],
  ["Request review and resolve differences", true, true, false],
  ["Use AI suggestions", true, true, false],
  ["Approve", true, false, false],
  ["Merge", true, false, false],
  ["Manage case members", true, false, false],
];

function Mark({ allowed }: { allowed: boolean }) {
  return allowed ? (
    <span className="inline-flex items-center gap-1.5 text-teal">
      <Check size={15} strokeWidth={2} />
      Yes
    </span>
  ) : (
    <span className="inline-flex items-center gap-1.5 text-slate">
      <X size={15} strokeWidth={2} />
      No
    </span>
  );
}

export function RolesTable() {
  return (
    <Table head={["Action", "Partner", "Editor", "Invited reviewer"]}>
      {rows.map(([label, partner, editor, reviewer]) => (
        <tr
          key={label}
          className={`border-b border-rule/70 transition-colors last:border-b-0 hover:bg-teal-wash/30 ${label === "Approve" || label === "Merge" ? "bg-plum-wash/30" : ""}`}
        >
          <td className="px-4 py-3">
            <span className={label === "Approve" || label === "Merge" ? "font-semibold text-graphite" : "text-graphite"}>
              {label}
            </span>
          </td>
          <td className="px-4 py-3"><Mark allowed={partner} /></td>
          <td className="px-4 py-3"><Mark allowed={editor} /></td>
          <td className="px-4 py-3"><Mark allowed={reviewer} /></td>
        </tr>
      ))}
    </Table>
  );
}
