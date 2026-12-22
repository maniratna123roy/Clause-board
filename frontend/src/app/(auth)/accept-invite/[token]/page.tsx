"use client";

import { use, useState, type FormEvent } from "react";

import { Logo } from "@/components/brand/logo";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAcceptInvitation, useInvitationDetails } from "@/lib/api/hooks/use-invitations";

export default function AcceptInvitePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const { data, isLoading, isError } = useInvitationDetails(token);
  const accept = useAcceptInvitation(token);

  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      await accept.mutateAsync(
        data?.needs_account ? { name, password } : undefined,
      );
      // Full reload so the new session is picked up with no stale user cache.
      window.location.href = "/dashboard";
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not accept invitation.");
    }
  }

  if (isLoading) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center gap-6 px-6">
        <Logo light />
        <div className="w-full max-w-md space-y-3 rounded-[26px] border border-rule bg-sheet p-6 sm:p-8">
          <Skeleton className="h-6 w-64" />
          <Skeleton className="h-4 w-48" />
        </div>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center gap-6 px-6">
        <Logo light />
        <div className="w-full max-w-md rounded-[26px] border border-rule bg-sheet p-6 text-center sm:p-8">
          <p className="text-[22px] text-graphite">
            This link is invalid, expired or already used.
          </p>
          <p className="mt-3 text-[14px] text-slate">
            If you already accepted it, sign in to continue. Otherwise ask the person
            who invited you to send a new link.
          </p>
          <a
            href="/login"
            className="mt-6 inline-block text-[14px] text-baize underline underline-offset-4"
          >
            Go to sign in
          </a>
        </div>
      </div>
    );
  }

  const contextLabel = data.kind === "firm"
    ? `${data.firm_name} as ${data.role}`
    : `${data.case_name} (${data.firm_name}) as ${data.role}`;

  return (
    <div className="flex min-h-dvh flex-col items-center justify-center gap-6 px-6 py-10">
      <Logo light />
      <div className="w-full max-w-md rounded-[26px] border border-rule bg-sheet p-6 text-graphite shadow-[0_24px_70px_-42px_rgba(0,0,0,0.6)] sm:p-8">
        <h1 className="text-[28px] text-graphite">Accept invitation</h1>
        <p className="mt-2 text-[14px] text-slate">
          You have been invited to join {contextLabel}.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-4">
          {data.needs_account ? (
            <>
              <Field label="Your name">
                <Input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Your full name"
                />
              </Field>
              <Field label="Create a password">
                <Input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </Field>
            </>
          ) : (
            <p className="text-[14px] text-slate">
              You already have an account with <strong>{data.email}</strong>. Click accept to join.
            </p>
          )}

          {error ? (
            <p role="alert" className="text-[13px] text-oxblood">{error}</p>
          ) : null}

          <Button
            type="submit"
            className="w-full"
            loading={accept.isPending}
            disabled={accept.isPending || (data.needs_account && (!name || password.length < 8))}
          >
            Accept invitation
          </Button>
        </form>
      </div>
    </div>
  );
}
