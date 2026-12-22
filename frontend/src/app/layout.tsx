import type { Metadata } from "next";

import "@fontsource/instrument-serif/400-italic.css";
import "@fontsource/instrument-sans/400.css";
import "@fontsource/instrument-sans/500.css";
import "@fontsource/noto-serif-devanagari/400.css";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "Clauseboard",
  description:
    "A private workspace where law firms draft, review and merge agreements.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
