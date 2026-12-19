import type { MetadataRoute } from "next";

/**
 * Web app manifest (ADR-010): what makes the site installable to the home screen.
 * Served at /manifest.webmanifest. The splash uses the graphite background (DESIGN.md) with
 * the Volt icon; a manifest takes one color, and the app itself follows the phone's theme.
 */
export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/",
    name: "No Huddle",
    short_name: "No Huddle",
    description:
      "Fast, sure fantasy football calls: start/sit, matchup odds and projections that explain themselves.",
    start_url: "/",
    scope: "/",
    display: "standalone",
    orientation: "portrait",
    background_color: "#101210",
    theme_color: "#101210",
    categories: ["sports"],
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      // Full-bleed, logo inside the safe zone: Android crops it to the phone's icon shape.
      { src: "/icons/maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" },
    ],
    // Long-press the home-screen icon for quick links.
    shortcuts: [
      { name: "My lineup", short_name: "Lineup", url: "/lineup" },
      { name: "Matchup", short_name: "Matchup", url: "/matchup" },
    ],
  };
}
