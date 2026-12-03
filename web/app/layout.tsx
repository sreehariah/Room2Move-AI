import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Room2Move-AI — Instant moving inventory",
  description:
    "Turn a room photo into an itemised moving inventory with volumes in m³ and disassembly needs.",
  robots: { index: true, follow: true },
  referrer: "strict-origin-when-cross-origin",
};

// Build a Content-Security-Policy that allows the app to talk only to itself
// and the configured API origin. Inlined at build time (static export has no
// server to set real headers — see docs/SECURITY.md for header-at-the-edge
// guidance on hosts that support it).
function buildCsp(): string {
  const api = process.env.NEXT_PUBLIC_API_BASE;
  let apiOrigin = "";
  try {
    if (api && /^https?:\/\//.test(api)) apiOrigin = new URL(api).origin;
  } catch {
    /* ignore malformed */
  }
  const connect = ["'self'", apiOrigin].filter(Boolean).join(" ");
  return [
    "default-src 'self'",
    "base-uri 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
    "form-action 'self'",
    "img-src 'self' data: blob:",
    "style-src 'self' 'unsafe-inline'",
    // Next's static runtime needs inline bootstrap scripts.
    "script-src 'self' 'unsafe-inline'",
    "font-src 'self'",
    `connect-src ${connect}`,
  ].join("; ");
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta httpEquiv="Content-Security-Policy" content={buildCsp()} />
        <meta httpEquiv="X-Content-Type-Options" content="nosniff" />
        <meta name="color-scheme" content="dark" />
      </head>
      <body>{children}</body>
    </html>
  );
}
