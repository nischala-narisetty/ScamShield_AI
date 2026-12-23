"use client";

import * as React from "react";
import { CheckCircle2, Info, X, AlertTriangle } from "lucide-react";
import { dismissToast, useToasts } from "@/hooks/use-toast";
import { cn } from "@/lib/utils";

export function ToastProvider() {
  const items = useToasts();
  if (!items.length) return null;

  return (
    <div
      className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 w-full max-w-sm px-4 sm:px-0 pointer-events-none"
      aria-live="polite"
    >
      {items.map((item) => (
        <div
          key={item.id}
          className={cn(
            "pointer-events-auto flex items-start gap-3 rounded-xl border p-3.5 shadow-xl backdrop-blur-xl transition-all",
            item.variant === "destructive"
              ? "bg-red-950/90 border-red-500/40 text-red-50"
              : item.variant === "success"
              ? "bg-emerald-950/90 border-emerald-500/40 text-emerald-50"
              : "bg-card/95 border-border text-foreground"
          )}
        >
          {item.variant === "destructive" ? (
            <AlertTriangle className="h-4 w-4 text-red-400 shrink-0 mt-0.5" />
          ) : item.variant === "success" ? (
            <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
          ) : (
            <Info className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
          )}
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold leading-snug">{item.title}</p>
            {item.description && (
              <p className="text-xs opacity-80 mt-0.5 leading-relaxed">{item.description}</p>
            )}
          </div>
          <button
            type="button"
            onClick={() => dismissToast(item.id)}
            className="opacity-60 hover:opacity-100 transition-opacity"
            aria-label="Dismiss notification"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      ))}
    </div>
  );
}
