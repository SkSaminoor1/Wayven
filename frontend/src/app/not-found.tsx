import React from "react";
import Link from "next/link";
import { Compass, ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="container mx-auto px-4 max-w-xl py-20 text-center space-y-4">
      <div className="w-12 h-12 rounded-2xl bg-orange-100 text-orange-600 flex items-center justify-center mx-auto">
        <Compass className="w-6 h-6" />
      </div>
      <h1 className="text-2xl font-black text-stone-900">404 - Road Not Found</h1>
      <p className="text-stone-600 text-xs">
        The highway route you are looking for does not exist or has moved.
      </p>
      <Link href="/">
        <Button variant="default" size="sm" className="gap-2">
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Return to WayVen Home</span>
        </Button>
      </Link>
    </div>
  );
}

