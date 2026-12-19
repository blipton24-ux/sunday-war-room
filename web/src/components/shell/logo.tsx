/** No Huddle mark (ADR-111): two heavy arrowheads leaning forward, ink on a Volt tile.
 * Paths are design/logo/no-huddle-icon.svg; the icon files are generated from src/app/icon.svg. */
export function Logo({
  size = 28,
  className,
}: {
  size?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role="img"
      aria-label="No Huddle"
      className={className}
    >
      <rect width="64" height="64" rx="14" fill="#C8F031" />
      <path
        d="M13.49 14.00 L28.49 14.00 L40.92 32.00 L19.51 50.00 L4.51 50.00 L25.92 32.00 Z"
        fill="#12140F"
      />
      <path
        d="M31.59 14.00 L46.59 14.00 L59.02 32.00 L37.61 50.00 L22.61 50.00 L44.02 32.00 Z"
        fill="#12140F"
      />
    </svg>
  );
}

/** The name, upright Schibsted Grotesk 800 (DESIGN.md: never italic). */
export function Wordmark({ className }: { className?: string }) {
  return (
    <span
      className={`whitespace-nowrap font-display text-[1.05rem] font-extrabold tracking-tight ${className ?? ""}`}
    >
      No Huddle
    </span>
  );
}
