import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Room2Move-AI — Instant moving inventory",
  description:
    "Turn a room photo into an itemised moving inventory with volumes in m³ and disassembly needs.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
