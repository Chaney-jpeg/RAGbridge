import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RAGBridge",
  description:
    "Ask questions about your course documents and see where each answer comes from.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
