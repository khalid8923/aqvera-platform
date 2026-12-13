import type { Metadata } from "next";
import { Inter, Crimson_Text } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/components/AuthContext";
import { LangDirection } from "@/components/LangDirection";
import { ThemeProvider } from "@/components/ThemeProvider";
import { ToastProvider } from "@/components/Toast";

export const dynamic = "force-dynamic";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

const editorial = Crimson_Text({
  variable: "--font-editorial",
  weight: ["400", "600"],
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "AQVERA — Academic Learning Platform",
  description: "Your learning deserves more than another AI chat.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${inter.variable} ${editorial.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-background text-ink">
        <AuthProvider>
          <LangDirection />
          <ThemeProvider>
            <ToastProvider>{children}</ToastProvider>
          </ThemeProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
