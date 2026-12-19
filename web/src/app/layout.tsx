import type { Metadata, Viewport } from "next";
import { Schibsted_Grotesk, Source_Sans_3 } from "next/font/google";

import { Providers } from "@/components/providers";

import "./globals.css";

// DESIGN.md (ADR-109): Source Sans 3 for text and numbers, Schibsted Grotesk for display.
// Self-hosted at build by next/font: no request to Google at runtime.
const sourceSans = Source_Sans_3({ subsets: ["latin"], variable: "--font-source-sans", display: "swap" });
const schibsted = Schibsted_Grotesk({ subsets: ["latin"], variable: "--font-schibsted", display: "swap" });

export const metadata: Metadata = {
  title: { default: "No Huddle", template: "%s · No Huddle" },
  description: "Fast, sure fantasy football calls: start/sit, matchup odds and projections that explain themselves.",
  applicationName: "No Huddle",
  // iPhone home-screen app: full screen, status bar takes the page color (the header adds the
  // safe-area padding). Icons come from src/app/icon.svg and apple-icon.png.
  appleWebApp: { capable: true, title: "No Huddle", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#101210" },
    { media: "(prefers-color-scheme: light)", color: "#eef0ea" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // next-themes sets data-theme before paint; suppress the expected attribute mismatch.
    <html lang="en" suppressHydrationWarning className={`${sourceSans.variable} ${schibsted.variable}`}>
      <body className="font-sans">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
