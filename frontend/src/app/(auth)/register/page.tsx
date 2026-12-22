"use client";

import { ArrowRight, Building2, LockKeyhole, Mail, User } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type ChangeEvent, type FormEvent } from "react";

import { AuthVisual } from "@/components/auth/auth-visual";
import { Logo } from "@/components/brand/logo";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useRegisterFirm } from "@/lib/api/hooks/use-session";

const strengthLabels = ["Too short", "Weak", "Fair", "Good", "Strong"];
const strengthColors = ["bg-rule", "bg-rose", "bg-ochre", "bg-sky", "bg-teal"];

function passwordScore(password: string) {
  if (password.length === 0) return 0;
  return [
    password.length >= 8,
    password.length >= 12,
    /[A-Z]/.test(password) && /[a-z]/.test(password),
    /\d/.test(password) || /[^A-Za-z0-9]/.test(password),
  ].filter(Boolean).length;
}

export default function RegisterFirmPage() {
  const router = useRouter();
  const register = useRegisterFirm();
  const [form, setForm] = useState({ firm_name: "", name: "", email: "", password: "" });
  const [error, setError] = useState("");

  function update(key: keyof typeof form) {
    return (event: ChangeEvent<HTMLInputElement>) =>
      setForm((current) => ({ ...current, [key]: event.target.value }));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await register.mutateAsync(form);
      router.replace("/dashboard");
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not register the firm.");
    }
  }

  const score = passwordScore(form.password);

  return (
    <div className="grid min-h-dvh lg:grid-cols-12">
      <section className="hidden p-4 lg:col-span-5 lg:flex">
        <AuthVisual
          eyebrow="Set up your firm"
          title="A private workspace for every agreement."
          points={[
            "You become the first partner of your firm.",
            "Only people you add can open a case.",
            "Every change, approval and merge is attributed.",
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
              New firm
            </span>
            <h1 className="mt-3 text-[32px] leading-tight">Register your firm</h1>
            <p className="mt-2 text-[14px] leading-relaxed text-slate">
              You become the firm&apos;s first partner. Only the people you add can see its
              cases.
            </p>

            <form onSubmit={submit} className="mt-6 space-y-4">
              <Field label="Firm name">
                <div className="relative">
                  <Building2 size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-teal" />
                  <Input
                    required
                    autoComplete="organization"
                    value={form.firm_name}
                    onChange={update("firm_name")}
                    placeholder="Mehta & Rao Legal"
                    className="pl-10"
                  />
                </div>
              </Field>
              <Field label="Your name">
                <div className="relative">
                  <User size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-plum" />
                  <Input
                    required
                    autoComplete="name"
                    value={form.name}
                    onChange={update("name")}
                    placeholder="Maya Sen"
                    className="pl-10"
                  />
                </div>
              </Field>
              <Field label="Email">
                <div className="relative">
                  <Mail size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-sky" />
                  <Input
                    type="email"
                    required
                    autoComplete="email"
                    value={form.email}
                    onChange={update("email")}
                    placeholder="you@firm.example"
                    className="pl-10"
                  />
                </div>
              </Field>
              <Field label="Password" help="At least 8 characters.">
                <div className="relative">
                  <LockKeyhole size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-rose" />
                  <Input
                    type="password"
                    required
                    minLength={8}
                    autoComplete="new-password"
                    value={form.password}
                    onChange={update("password")}
                    className="pl-10"
                  />
                </div>
              </Field>
              {form.password ? (
                <div>
                  <div className="flex gap-1.5">
                    {[1, 2, 3, 4].map((step) => (
                      <span
                        key={step}
                        className={`h-1.5 flex-1 rounded-full transition-colors duration-300 ${
                          step <= score ? strengthColors[score] : "bg-rule"
                        }`}
                      />
                    ))}
                  </div>
                  <p className="mt-1.5 text-[12px] text-slate">{strengthLabels[score]}</p>
                </div>
              ) : null}
              {error ? (
                <p role="alert" className="rounded-xl bg-oxblood-wash px-3 py-2 text-[13px] text-oxblood">
                  {error}
                </p>
              ) : null}
              <Button
                type="submit"
                loading={register.isPending}
                className="group w-full gap-2"
              >
                Register a firm
                <ArrowRight size={16} className="transition-transform duration-200 group-hover:translate-x-1" />
              </Button>
            </form>

            <p className="mt-6 border-t border-rule pt-4 text-center text-[14px] text-slate">
              Already registered?{" "}
              <Link href="/login" className="font-medium text-baize underline underline-offset-4 hover:text-plum">
                Sign in
              </Link>
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
