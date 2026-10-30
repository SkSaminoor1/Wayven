import React from "react";
import Link from "next/link";
import { Compass, ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="container mx-auto px-4 max-w-xl py-20 text-center space-y-4">
      <div className="w-12 h-12 rounded-2xl bg-[#E7F0E8] text-[#176B52] flex items-center justify-center mx-auto shadow-xs">
        <Compass className="w-6 h-6 animate-spin-slow" />
      </div>
      <h1 className="text-2xl font-black text-[#202923]">404 - Road Not Found</h1>
      <p className="text-[#66736A] text-xs">
        The highway route you are looking for does not exist or has moved.
      </p>
      <Link href="/">
        <Button variant="default" size="sm" className="gap-2">
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Return to Wayven Home</span>
        </Button>
      </Link>
    </div>
  );
}
