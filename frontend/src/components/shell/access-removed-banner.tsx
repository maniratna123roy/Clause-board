"use client";

import { Banner } from "@/components/ui/banner";

export function AccessRemovedBanner({
  unsavedCount,
}: {
  unsavedCount: number;
}) {
  if (unsavedCount <= 0) return null;
  return (
    <div className="mb-4">
      <Banner
        tone="oxblood"
        message={`Your access to this case was removed. ${unsavedCount} unsent ${
          unsavedCount === 1 ? "change was" : "changes were"
        } not saved.`}
      />
    </div>
  );
}
