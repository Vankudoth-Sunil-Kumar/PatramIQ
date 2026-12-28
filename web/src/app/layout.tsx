import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PatramIQ — The Visual Intelligence Layer for Documents",
  description:
    "Intelligent document understanding and multi-document retrieval powered by BharatGen Patram 1.5.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans antialiased bg-[#0B1120] text-[#F8FAFC]">{children}</body>
    </html>
  );
}
