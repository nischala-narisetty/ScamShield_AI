"use client";

import * as React from "react";
import { BarChart3, BookOpen, Languages, Link2, Lock, ShieldCheck, Smartphone } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { PersonalStatsCharts } from "@/components/charts/personal-stats-charts";
import { DisclaimerBanner } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { toast } from "@/hooks/use-toast";
import { createClient } from "@/lib/supabase/client";
import { DEMO_MESSAGES, SAFETY_TIPS } from "@/lib/constants";
import type { ScanRecord } from "@/types";

export default function IntelligencePage() {
  const { user, authMode, accessToken } = useAuth();
  const [scans, setScans] = React.useState<ScanRecord[]>([]);

  React.useEffect(() => {
    if (!user?.id) return;
    if (authMode === "local") {
      if (!accessToken) return;
      api
        .getHistory(accessToken)
        .then((res) => setScans(res.scans || []))
        .catch((err) =>
          toast({
            title: "Could not load analytics",
            description: err instanceof Error ? err.message : undefined,
            variant: "destructive",
          })
        );
      return;
    }
    const supabase = createClient();
    supabase
      .from("scans")
      .select("*")
      .eq("user_id", user.id)
      .order("created_at", { ascending: false })
      .limit(300)
      .then(({ data, error }) => {
        if (error) {
          toast({ title: "Could not load analytics", description: error.message, variant: "destructive" });
        } else {
          setScans((data as ScanRecord[]) || []);
        }
      });
  }, [authMode, accessToken, user?.id]);

  const langCounts = React.useMemo(() => {
    const map: Record<string, number> = {};
    scans.forEach((s) => {
      const k = s.detected_language || "Unknown";
      map[k] = (map[k] || 0) + 1;
    });
    return Object.entries(map).sort((a, b) => b[1] - a[1]);
  }, [scans]);

  return (
    <div className="space-y-6">
      <div>
        <Badge className="mb-2">
          <BarChart3 className="h-3 w-3 mr-1" />
          Personal Statistics (No Fabricated Global Metrics)
        </Badge>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
          Scam Intelligence &amp; Safety Hub
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Analytics below are derived solely from your own saved scans, paired with regional cyber safety education.
        </p>
      </div>

      {/* Personal Stats */}
      <PersonalStatsCharts scans={scans} />

      {langCounts.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Languages className="h-4 w-4 text-cyan-400" />
              Language Distribution (Personal)
            </CardTitle>
          </CardHeader>
          <CardContent className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {langCounts.map(([lang, count]) => (
              <div key={lang} className="rounded-xl border border-border bg-secondary/30 p-3.5">
                <p className="text-xs text-muted-foreground truncate">{lang}</p>
                <p className="text-2xl font-bold mt-1 tabular-nums">{count}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Educational Section */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <BookOpen className="h-5 w-5 text-cyan-400" />
          <h2 className="text-xl font-bold">Regional Cyber Safety Guide</h2>
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            { icon: Lock, title: "OTP Safety Guidance", text: "Banks, UPI apps, TRAI, and police never ask for OTPs on calls or SMS. Read the SMS text before sharing any code — it always states what the OTP authorizes." },
            { icon: Smartphone, title: "UPI Fraud Awareness", text: "A UPI PIN is ONLY needed to send money from your account. Never scan a QR code or approve a collect request to receive refunds, lottery prizes, or OLX advances." },
            { icon: Link2, title: "Link Verification Tips", text: "Check the actual registered domain immediately before the first '/'. Beware deceptive subdomains (sbi.co.in.fake.com), shorteners (bit.ly), and raw IP URLs." },
            { icon: ShieldCheck, title: "Banking Fraud Prevention", text: "When warned about KYC expiry or account suspension, close the SMS and open your official banking app directly or call the number on the back of your card." },
            ...SAFETY_TIPS.slice(0, 2).map((t) => ({ icon: BookOpen, title: t.title, text: t.body })),
          ].map((card, i) => (
            <Card key={i}>
              <CardHeader>
                <card.icon className="h-5 w-5 text-cyan-400 mb-1" />
                <CardTitle className="text-base">{card.title}</CardTitle>
                <CardDescription className="text-xs">{card.text}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </div>
      </div>

      {/* Curated Telugu & Code-Mixed Examples */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Sample / Demo Telugu &amp; Code-Mixed Patterns</CardTitle>
          <CardDescription className="text-xs">
            Curated educational examples illustrating common regional scam structures
          </CardDescription>
        </CardHeader>
        <CardContent className="grid md:grid-cols-2 gap-3">
          {DEMO_MESSAGES.filter((e) => e.kind === "Scam Example").map((ex) => (
            <div key={ex.id} className="rounded-xl border border-red-500/20 bg-red-500/5 p-3.5 space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-red-400">{ex.label}</span>
                <Badge variant="outline" className="text-[10px]">{ex.language}</Badge>
              </div>
              <p className="text-xs font-telugu leading-relaxed text-foreground/90">{ex.message}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      <DisclaimerBanner compact />
    </div>
  );
}
