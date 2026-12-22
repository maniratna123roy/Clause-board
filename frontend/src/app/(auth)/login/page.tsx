"use client";

import { ArrowRight, KeyRound, Mail } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";

import { AuthVisual } from "@/components/auth/auth-visual";
import { Logo } from "@/components/brand/logo";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useDemoAccounts } from "@/lib/api/hooks/use-demo-accounts";
import { useLogin } from "@/lib/api/hooks/use-session";
import { cn } from "@/lib/utils/cn";

type RoleChoice = "partner" | "editor" | "reviewer";

const roleHelp: Record<RoleChoice, string> = {
  partner: "A partner registers the firm and controls cases, people and approvals.",
  editor: "An editor is invited by a partner and works on the cases assigned to them.",
  reviewer: "An invited reviewer reads and comments on the cases assigned to them.",
};

const roleTones: Record<RoleChoice, string> = {
  partner: "border-plum/30 bg-plum-wash text-plum",
  editor: "border-teal/30 bg-teal-wash text-teal",
  reviewer: "border-ochre/30 bg-ochre-wash text-ochre",
};

function LoginCard() {
  const router = useRouter();
  const params = useSearchParams();
  const login = useLogin();
  const demo = useDemoAccounts(true);
  const [role, setRole] = useState<RoleChoice>("partner");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const me = await login.mutateAsync({ email, password });
      if (me.role !== role) {
        setError(
          "This account isn't registered as that role. Choose the sign-in type that matches your role.",
        );
        return;
      }
      router.replace(params.get("next") || "/dashboard");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Email or password is incorrect.");
    }
  }

  const accounts = (demo.data?.items ?? []).filter((item) => item.role === role);

  return (
    <div className="grid min-h-dvh lg:grid-cols-12">
      <section className="hidden p-4 lg:col-span-5 lg:flex">
        <AuthVisual
          eyebrow="Welcome back"
          title="Every change is attributed. Every approval names its versions."
          points={[
            "Draft and review together in real time.",
            "Comments stay tied to their source.",
            "Nothing merges without a bound partner approval.",
          ]}
        />
      </section>
      <section className="relative flex items-center justify-center px-5 py-10 lg:col-span-7">
        <Link
          href="/"
          className="absolute left-5 top-5 text-[13px] font-medium text-field-muted transition-colors hover:text-gold"
        >
          ← Back to home
        </Link>
        <div className="animate-fade-up w-full max-w-md">
          <div className="mb-6 lg:hidden">
            <Logo light />
          </div>
          <div className="rounded-[26px] border border-rule bg-sheet p-6 text-graphite shadow-[0_24px_70px_-42px_rgba(0,0,0,0.6)] sm:p-8">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-wash px-3 py-1 text-[12px] font-medium text-teal">
              Sign in
            </span>
            <h1 className="mt-3 text-[32px] leading-tight">Sign in</h1>
            <div className="mt-5 flex flex-wrap gap-2" role="radiogroup" aria-label="Sign-in type">
              {(Object.keys(roleHelp) as RoleChoice[]).map((choice) => (
                <button
                  key={choice}
                  type="button"
                  role="radio"
                  aria-checked={role === choice}
                  onClick={() => setRole(choice)}
                  className={cn(
                    "rounded-full border px-4 py-1.5 text-[13px] font-medium transition-all duration-200",
                    role === choice
                      ? roleTones[choice]
                      : "border-rule bg-sheet text-slate hover:-translate-y-0.5 hover:border-rule-strong hover:text-graphite",
                  )}
                >
                  {choice === "reviewer" ? "Invited reviewer" : choice[0].toUpperCase() + choice.slice(1)}
                </button>
              ))}
            </div>
            <p className="mt-3 text-[13px] text-slate">{roleHelp[role]}</p>
            <form onSubmit={submit} className="mt-5 space-y-4">
              <Field label="Email">
                <div className="relative">
                  <Mail size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-sky" />
                  <Input
                    type="email"
                    required
                    autoComplete="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    className="pl-10"
                  />
                </div>
              </Field>
              <Field label="Password">
                <div className="relative">
                  <KeyRound size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-plum" />
                  <Input
                    type="password"
                    required
                    autoComplete="current-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    className="pl-10"
                  />
                </div>
              </Field>
              {error ? (
                <p role="alert" className="rounded-xl bg-oxblood-wash px-3 py-2 text-[13px] text-oxblood">
                  {error}
                </p>
              ) : null}
              <Button type="submit" loading={login.isPending} className="group w-full gap-2">
                Sign in
                <ArrowRight size={16} className="transition-transform duration-200 group-hover:translate-x-1" />
              </Button>
            </form>
            {accounts.length > 0 ? (
              <div className="mt-6 rounded-2xl border border-rule bg-paper p-3.5">
                <p className="text-[12px] font-medium uppercase tracking-[0.08em] text-slate">
                  Demo accounts
                </p>
                <ul className="mt-2 flex flex-wrap gap-2">
                  {accounts.map((account) => (
                    <li key={account.email}>
                      <button
                        type="button"
                        className="rounded-full border border-rule bg-sheet px-3 py-1.5 text-[13px] font-medium text-baize transition-all duration-200 hover:-translate-y-0.5 hover:border-baize hover:bg-baize-wash"
                        onClick={() => {
                          setEmail(account.email);
                          setPassword(account.password);
                        }}
                      >
                        Sign in as {account.name}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            <p className="mt-6 border-t border-rule pt-4 text-center text-[14px] text-slate">
              New firm?{" "}
              <Link href="/register" className="font-medium text-baize underline underline-offset-4 hover:text-plum">
                Register a firm
              </Link>
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginCard />
    </Suspense>
  );
}
