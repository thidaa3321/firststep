import type { Metadata } from "next";
import { connection } from "next/server";
import "./globals.css";

export const metadata: Metadata = {
  title: "FirstSteps",
  description: "One approval, one birth certificate",
};

export default async function RootLayout({ children }: LayoutProps<"/">) {
  // Render per request so scripts get the CSP nonce from src/proxy.ts.
  await connection();
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
