import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Mirador", template: "%s | Mirador" },
  description:
    "Describe an AI system in plain English. Five agents search MITRE ATLAS, arXiv and NVD, then write a threat report that cites its sources.",
};

export const viewport: Viewport = { themeColor: "#ff9440" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col">{children}</body>
    </html>
  );
}
