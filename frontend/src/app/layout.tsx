import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RAGBridge",
  description: "A modular foundation for document intelligence and retrieval.",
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
