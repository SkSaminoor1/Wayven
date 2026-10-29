import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/shared/Navbar";

export const metadata: Metadata = {
  title: "WayVen | India-First Road-Trip Planner for Cars & Motorcycles",
  description:
    "Intelligent rule-based road-trip planner tailored for Indian highways, motorcycle saddle times, expressway restrictions, ghat sections, and transit staging stays.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col font-sans antialiased text-stone-900 bg-stone-50/50">
        <Navbar />
        <main className="flex-1">{children}</main>
        <footer className="border-t border-stone-200 bg-white py-8 text-center text-xs text-stone-500">
          <div className="container mx-auto px-4 space-y-2">
            <p className="font-semibold text-stone-700">
              WayVen India &bull; Engineered for Cars &amp; Motorcycles
            </p>
            <p>
              100% Mock Mode Capable &bull; Zero Initial API Spending &bull; All Staging Stay Data is Simulated for Demonstration.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}

