"use client";

import Link from "next/link";

import { CreateCaseDialog } from "@/components/cases/create-case-dialog";
import { Chip } from "@/components/ui/chip";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { Cell, Row, Table } from "@/components/ui/table";
import { useCases } from "@/lib/api/hooks/use-cases";
import { useSession } from "@/lib/auth/session-provider";

export default function CasesPage() {
  const { me } = useSession();
  const { data, isLoading } = useCases();
  const cases = data?.items ?? [];
  const isPartner = me?.role === "partner";

  return (
    <div>
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-[28px]">Cases</h1>
        {isPartner ? <CreateCaseDialog /> : null}
      </div>
      <p className="mt-2 text-[14px] text-slate">
        Only the people added to a case can see it.
      </p>

      {isLoading ? (
        <div className="mt-6 space-y-3">
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-4/5" />
        </div>
      ) : cases.length === 0 ? (
        <div className="mt-6">
          <EmptyState message="No cases are visible to you yet." />
        </div>
      ) : (
        <div className="mt-6">
          <Table head={["Case", "Client", "My role", "Firm"]}>
            {cases.map((item) => (
              <Row key={item.id}>
                <Cell>
                  <Link
                    href={`/cases/${item.id}`}
                    className="text-baize underline underline-offset-4"
                  >
                    {item.code} · {item.name}
                  </Link>
                </Cell>
                <Cell>{item.client_name}</Cell>
                <Cell>
                  <Chip tone={item.my_role === "partner" ? "baize" : item.my_role === "editor" ? "harbour" : "slate"}>
                    {item.my_role}
                  </Chip>
                </Cell>
                <Cell>{item.firm_name}</Cell>
              </Row>
            ))}
          </Table>
        </div>
      )}
    </div>
  );
}
