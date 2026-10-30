import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/shared/Navbar";
import { WayvenLogo } from "@/components/shared/WayvenLogo";

export const metadata: Metadata = {
  title: "Wayven — Find your own way | India-First Road-Trip Planner",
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
      <body className="min-h-screen flex flex-col font-sans antialiased text-[#202923] bg-[#FAFAF6]">
        <Navbar />
        <main className="flex-1">{children}</main>
        <footer className="border-t border-[#DCE5DC] bg-white py-10 text-center text-xs text-[#66736A]">
          <div className="container mx-auto px-4 space-y-4">
            <div className="flex justify-center">
              <WayvenLogo variant="full" iconSize={36} />
            </div>
            <p className="font-medium text-[#202923]">
              Wayven India &bull; Engineered for Cars &amp; Motorcycles
            </p>
            <p className="max-w-xl mx-auto text-[11px] leading-relaxed text-[#66736A]">
              100% Mock Mode Capable &bull; Zero Initial API Spending &bull; All Staging Stay Data is Simulated for Demonstration.
            </p>
            <p className="text-[11px] text-[#66736A]/75">
              &copy; {new Date().getFullYear()} Wayven. Find your own way.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
