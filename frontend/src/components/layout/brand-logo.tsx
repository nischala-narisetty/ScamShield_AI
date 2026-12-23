"use client";

import * as React from "react";
import { ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";

export function BrandLogo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <div className={cn("inline-flex items-center gap-2.5 select-none", className)}>
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 via-teal-500 to-indigo-500 p-[1.5px] shadow-lg shadow-cyan-500/20">
        <div className="flex h-full w-full items-center justify-center rounded-[10px] bg-navy-950">
          <ShieldCheck className="h-5 w-5 text-cyan-400" strokeWidth={2.2} />
        </div>
      </div>
      {!compact && (
        <div className="flex flex-col leading-none">
          <span className="text-[15px] font-bold tracking-tight">
            ScamShield <span className="text-cyan-400">AI</span>
          </span>
          <span className="text-[10px] font-medium uppercase tracking-widest text-muted-foreground mt-0.5">
            Cyber Intelligence
          </span>
        </div>
      )}
    </div>
  );
}
