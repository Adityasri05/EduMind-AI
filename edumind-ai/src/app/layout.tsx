import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "EduMind AI | The World's First Adaptive Learning Intelligence Platform",
  description: "EduMind AI is the world's first AI-native adaptive learning intelligence platform, acting as a personal learning companion that detects knowledge gaps and adapts dynamically to how you learn best.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col font-sans">{children}</body>
    </html>
  );
}
