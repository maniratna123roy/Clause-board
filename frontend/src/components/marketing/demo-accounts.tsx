"use client";

import { ArrowRight } from "lucide-react";
import { useRouter } from "next/navigation";

import { Chip } from "@/components/ui/chip";
import { useDemoAccounts } from "@/lib/api/hooks/use-demo-accounts";
import { useLogin } from "@/lib/api/hooks/use-session";

const roleTone = {
  partner: "plum",
  editor: "teal",
  reviewer: "ochre",
} as const;

function toneFor(role: string) {
  return roleTone[role as keyof typeof roleTone] ?? "slate";
}

function initials(name: string) {
  return name.split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase() ?? "").join("");
}

export function DemoAccounts() {
  const { data, isLoading, isError } = useDemoAccounts(true);
  const login = useLogin();
  const router = useRouter();
  const accounts = data?.items ?? [];

  if (isError) {
    return (
      <p className="text-[14px] text-slate">
        Demo accounts are listed on the sign-in page when dev tools are on.
      </p>
    );
  }
  if (isLoading) {
    return <p className="text-[14px] text-slate">Loading demo accounts…</p>;
  }
  return (
    <div>
      <div className="grid gap-3 md:grid-cols-2">
        {accounts.map((account) => (
          <article
            key={account.email}
            className="hover-lift flex flex-wrap items-center gap-3 rounded-2xl border border-rule bg-paper p-3.5 hover:border-teal"
          >
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal text-[12px] font-semibold text-white">
              {initials(account.name)}
            </span>
            <div className="min-w-0 flex-1">
              <p className="flex flex-wrap items-center gap-2 text-[14px] font-medium text-graphite">
                {account.name}
                <Chip tone={toneFor(account.role)}>{account.role}</Chip>
              </p>
              <p className="mt-0.5 text-[12px] text-slate">
                {account.firm} · {account.cases.join(", ") || "no cases"}
              </p>
            </div>
            <button
              type="button"
              disabled={login.isPending}
              onClick={async () => {
                await login.mutateAsync({ email: account.email, password: account.password });
                router.push("/dashboard");
              }}
              className="group inline-flex h-8 items-center gap-1.5 rounded-full border border-rule bg-sheet px-3 text-[12px] font-medium text-baize transition-all duration-200 hover:border-baize hover:bg-baize-wash disabled:opacity-50"
            >
              Sign in
              <ArrowRight size={12} className="transition-transform duration-200 group-hover:translate-x-0.5" />
            </button>
          </article>
        ))}
      </div>
      <p className="mt-3 text-[13px] text-slate">Local demo accounts with fictional data.</p>
    </div>
  );
}
