import * as React from "react";
import { AlertTriangle, Info, ShieldAlert, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { RiskLevel } from "@/types";

export function RiskBadge({ level }: { level: RiskLevel | string }) {
  if (level === "HIGH RISK") {
    return (
      <Badge variant="danger" className="gap-1.5 font-semibold">
        <ShieldAlert className="h-3.5 w-3.5" />
        HIGH RISK
      </Badge>
    );
  }
  if (level === "SUSPICIOUS") {
    return (
      <Badge variant="warning" className="gap-1.5 font-semibold">
        <AlertTriangle className="h-3.5 w-3.5" />
        SUSPICIOUS
      </Badge>
    );
  }
  return (
    <Badge variant="safe" className="gap-1.5 font-semibold">
      <ShieldCheck className="h-3.5 w-3.5" />
      LOW RISK
    </Badge>
  );
}

export function DisclaimerBanner({ compact = false }: { compact?: boolean }) {
  return (
    <div
      className={`flex items-start gap-2.5 rounded-xl border border-cyan-500/20 bg-cyan-500/5 text-xs text-muted-foreground ${
        compact ? "px-3 py-2" : "px-4 py-3"
      }`}
    >
      <Info className="h-4 w-4 text-cyan-400 shrink-0 mt-0.5" />
      <p className="leading-relaxed">
        ScamShield AI is an assistance tool and cannot guarantee that every message or URL is
        completely safe. For active financial fraud in India, contact your bank immediately, call{" "}
        <strong className="text-foreground">1930</strong>, or report at{" "}
        <strong className="text-foreground">cybercrime.gov.in</strong>.
      </p>
    </div>
  );
}

export function EnvNotice() {
  return (
    <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-900 dark:text-amber-100">
      <div className="flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
        <div>
          <p className="font-semibold">Supabase authentication is not yet configured</p>
          <p className="text-xs mt-1 opacity-85 leading-relaxed">
            Copy <code className="font-mono">.env.example</code> to{" "}
            <code className="font-mono">frontend/.env.local</code> and add{" "}
            <code className="font-mono">NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
            <code className="font-mono">NEXT_PUBLIC_SUPABASE_ANON_KEY</code> to enable real
            accounts, scan history, and profile persistence. Message, URL, and chatbot analysis
            still run directly against the FastAPI backend.
          </p>
        </div>
      </div>
    </div>
  );
}
