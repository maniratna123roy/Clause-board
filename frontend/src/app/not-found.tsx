import { Logo } from "@/components/brand/logo";
import { SealedBinder } from "@/components/brand/illustrations";

export default function NotFound() {
  return (
    <div className="flex min-h-dvh flex-col items-center justify-center gap-6 bg-field px-6 text-center">
      <Logo light />
      <div className="rounded-3xl bg-sheet p-5">
        <SealedBinder />
      </div>
      <p className="max-w-md text-[15px] text-field-muted">
        This page doesn&apos;t exist, or you don&apos;t have access to it.
      </p>
    </div>
  );
}
