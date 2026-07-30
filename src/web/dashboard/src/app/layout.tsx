import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
  display: "swap",
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "Ecuador FireRisk — Sistema de Monitoreo de Incendios Forestales",
  description:
    "Dashboard interactivo para el análisis histórico y predicción de incendios forestales en Ecuador usando Machine Learning.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="es"
      className={`${geistSans.variable} ${geistMono.variable}`}
    >
      <body className="bg-[#030303] text-neutral-100 antialiased overflow-hidden h-screen">
        {children}
      </body>
    </html>
  );
}
