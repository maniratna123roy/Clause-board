export function SealedBinder({ className = "" }: { className?: string }) {
  return (
    <svg
      width="88"
      height="72"
      viewBox="0 0 88 72"
      fill="none"
      aria-hidden
      className={className}
    >
      <rect x="8" y="10" width="70" height="54" rx="2" stroke="var(--slate)" strokeWidth="1.25" />
      <path d="M24 10v54" stroke="var(--slate)" strokeWidth="1.25" />
      <path d="M44 10v54" stroke="var(--slate)" strokeWidth="1.25" />
      <path d="M36 32h28" stroke="var(--slate)" strokeWidth="1.25" strokeLinecap="round" />
      <circle cx="50" cy="32" r="7" fill="var(--baize-wash)" stroke="var(--baize)" strokeWidth="1.25" />
      <path d="M50 27v10M45 32h10" stroke="var(--baize)" strokeWidth="1.25" />
    </svg>
  );
}

export function EmptyTray() {
  return (
    <svg width="64" height="48" viewBox="0 0 64 48" fill="none" aria-hidden>
      <path
        d="M10 18h44l-4 22H14L10 18Z"
        fill="var(--paper)"
        stroke="var(--slate)"
        strokeWidth="1.25"
      />
      <path d="M18 18l4-10h20l4 10" stroke="var(--slate)" strokeWidth="1.25" />
      <path d="M22 28h20" stroke="var(--slate)" strokeWidth="1.25" strokeLinecap="round" />
    </svg>
  );
}

export function NoMatch() {
  return (
    <svg width="64" height="52" viewBox="0 0 64 52" fill="none" aria-hidden>
      <rect x="8" y="6" width="36" height="42" rx="2" stroke="var(--slate)" strokeWidth="1.25" />
      <path d="M16 16h18M16 24h14M16 32h10" stroke="var(--slate)" strokeWidth="1.25" strokeLinecap="round" />
      <circle cx="42" cy="34" r="9" fill="var(--sheet)" stroke="var(--graphite)" strokeWidth="1.25" />
      <path d="M49 41l8 7" stroke="var(--graphite)" strokeWidth="1.25" strokeLinecap="round" />
    </svg>
  );
}
