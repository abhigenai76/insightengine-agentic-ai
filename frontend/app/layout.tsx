import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "InsightEngine — Enterprise Decision Intelligence Platform",
  description:
    "InsightEngine (StrategOS AI) is an enterprise decision-intelligence platform powered by Agentic AI and Retrieval-Augmented Generation (RAG). Analyze business scenarios with traceable, evidence-backed recommendations.",
  keywords: [
    "enterprise decision intelligence",
    "agentic AI",
    "retrieval-augmented generation",
    "RAG",
    "business intelligence",
    "strategic planning",
    "StrategOS AI",
  ],
  authors: [{ name: "InsightEngine Team" }],
  robots: "noindex, nofollow", // Development phase — remove for public deployment
};

import { AuthProvider } from "@/components/AuthContext";

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={inter.variable}>
      <body>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
