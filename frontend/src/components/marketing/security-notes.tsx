import { ShieldCheck, TriangleAlert } from "lucide-react";

export function SecurityNotes() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <div className="hover-lift rounded-2xl border border-teal bg-teal-wash p-5">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal text-white">
          <ShieldCheck size={17} strokeWidth={1.75} />
        </span>
        <h3 className="mt-3 font-serif text-[22px]">What we protect</h3>
        <ul className="mt-3 space-y-2.5 text-[14px] leading-[1.6] text-graphite">
          <li>· Permission checks run on the server every time, in one function.</li>
          <li>· Files are encrypted at rest with a key per file.</li>
          <li>· Actions are recorded with the person, case and version.</li>
          <li>· Document text is kept out of logs; logs carry IDs and hashes.</li>
        </ul>
      </div>
      <div className="hover-lift rounded-2xl border border-rose bg-rose-wash p-5">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-rose text-white">
          <TriangleAlert size={17} strokeWidth={1.75} />
        </span>
        <h3 className="mt-3 font-serif text-[22px]">What we can&apos;t</h3>
        <ul className="mt-3 space-y-2.5 text-[14px] leading-[1.6] text-graphite">
          <li>
            · Removing access cannot erase a file someone already downloaded or text
            already on their screen.
          </li>
          <li>· This prototype runs locally and is not hardened for production use.</li>
        </ul>
      </div>
    </div>
  );
}
