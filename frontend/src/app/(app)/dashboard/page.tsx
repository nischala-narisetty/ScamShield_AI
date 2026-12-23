"use client";

import * as React from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  History,
  Lightbulb,
  Link2,
  MessageSquareText,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/misc";
import { RiskBadge, DisclaimerBanner } from "@/components/common/status-badge";
import { PersonalStatsCharts } from "@/components/charts/personal-stats-charts";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { toast } from "@/hooks/use-toast";
import { createClient } from "@/lib/supabase/client";
import { SAFETY_TIPS } from "@/lib/constants";
import { formatDate, truncate } from "@/lib/utils";
import type { ScanRecord } from "@/types";

export default function DashboardPage() {
  const { user, profile, authMode, accessToken } = useAuth();
  const [scans, setScans] = React.useState<ScanRecord[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [tipIndex, setTipIndex] = React.useState(0);

  React.useEffect(() => {
    setTipIndex(new Date().getDate() % SAFETY_TIPS.length);
  }, []);

  React.useEffect(() => {
    if (!user?.id) {
      setScans([]);
      setLoading(false);
      return;
    }
    if (authMode === "local") {
      if (!accessToken) {
        setLoading(false);
        return;
      }
      api
        .getHistory(accessToken)
        .then((res) => setScans(res.scans || []))
        .catch((err) =>
          toast({
            title: "Failed to load scans",
            description: err instanceof Error ? err.message : undefined,
            variant: "destructive",
          })
        )
        .finally(() => setLoading(false));
      return;
    }
    const supabase = createClient();
    supabase
      .from("scans")
      .select("*")
      .eq("user_id", user.id)
      .order("created_at", { ascending: false })
      .limit(200)
      .then(({ data, error }) => {
        if (error) {
          toast({ title: "Failed to load scans", description: error.message, variant: "destructive" });
        } else {
          setScans((data as ScanRecord[]) || []);
        }
        setLoading(false);
      });
  }, [authMode, accessToken, user?.id]);

  const totalScans = scans.length;
  const potentialScams = scans.filter((s) => s.risk_level === "HIGH RISK" || s.risk_level === "SUSPICIOUS").length;
  const suspiciousLinks = scans.filter(
    (s) => (s.scan_type === "url" || s.scan_type === "combined") && s.risk_level !== "LOW RISK"
  ).length;
  const recent7d = scans.filter((s) => {
    const dt = new Date(s.created_at).getTime();
    return Date.now() - dt <= 7 * 24 * 60 * 60 * 1000;
  }).length;

  const displayName = profile?.full_name || user?.email?.split("@")[0] || "there";
  const tip = SAFETY_TIPS[tipIndex];

  return (
    <div className="space-y-6">
      {/* A. Welcome */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Welcome back, <span className="text-gradient">{displayName}</span>
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Your digital safety overview — statistics below reflect your real stored scans only.
          </p>
        </div>
        <Button asChild>
          <Link href="/scanner">
            <ScanSearch className="h-4 w-4" />
            New Message Scan
          </Link>
        </Button>
      </div>

      {/* B. Quick Actions */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { href: "/scanner", title: "Scan a Message", desc: "Analyze Telugu, Roman TE & EN", icon: ScanSearch, color: "text-cyan-400 bg-cyan-500/10" },
          { href: "/link-analyzer", title: "Analyze a Link", desc: "Check lookalikes & reputation", icon: Link2, color: "text-violet-400 bg-violet-500/10" },
          { href: "/assistant", title: "Ask Cyber Safety AI", desc: "Get guided protection steps", icon: MessageSquareText, color: "text-teal-400 bg-teal-500/10" },
          { href: "/history", title: "View Scan History", desc: "Search, export, or delete", icon: History, color: "text-amber-400 bg-amber-500/10" },
        ].map((action) => (
          <Link key={action.href} href={action.href} className="group">
            <Card className="h-full hover:border-cyan-500/40 transition-all group-hover:-translate-y-0.5">
              <CardContent className="p-4 flex items-center gap-3.5">
                <div className={`h-11 w-11 rounded-xl flex items-center justify-center shrink-0 ${action.color}`}>
                  <action.icon className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold group-hover:text-cyan-400 transition-colors">
                    {action.title}
                  </p>
                  <p className="text-xs text-muted-foreground truncate">{action.desc}</p>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>

      {/* C. Real Database Statistics */}
      {loading ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-28" />)}
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: "Total Messages Scanned", value: totalScans, icon: ScanSearch, accent: "text-cyan-400" },
            { label: "Potential Scams Detected", value: potentialScams, icon: ShieldAlert, accent: "text-red-400" },
            { label: "Suspicious Links Identified", value: suspiciousLinks, icon: Link2, accent: "text-amber-400" },
            { label: "Activity (Last 7 Days)", value: recent7d, icon: Activity, accent: "text-emerald-400" },
          ].map((stat) => (
            <Card key={stat.label}>
              <CardContent className="p-5 flex items-start justify-between">
                <div>
                  <p className="text-xs font-medium text-muted-foreground">{stat.label}</p>
                  <p className="text-3xl font-bold tabular-nums mt-2">{stat.value}</p>
                </div>
                <stat.icon className={`h-5 w-5 ${stat.accent}`} />
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* E. Threat Overview Charts */}
      {!loading && <PersonalStatsCharts scans={scans} />}

      <div className="grid lg:grid-cols-3 gap-5">
        {/* D. Recent Scans */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <div>
              <CardTitle className="text-base">Recent Scans</CardTitle>
              <CardDescription className="text-xs">Your latest analyzed messages and URLs</CardDescription>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link href="/history">
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((i) => <Skeleton key={i} className="h-14" />)}
              </div>
            ) : !scans.length ? (
              <div className="rounded-xl border border-dashed border-border p-8 text-center space-y-3">
                <ShieldCheck className="h-9 w-9 text-cyan-400 mx-auto" />
                <div>
                  <p className="font-semibold text-sm">No scans yet — start protecting yourself</p>
                  <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
                    Try scanning a Telugu, Roman Telugu, or English message in the AI Message Scanner
                    to see live explainable risk analysis and build your personal history.
                  </p>
                </div>
                <Button asChild size="sm">
                  <Link href="/scanner">Scan your first message</Link>
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-border/70">
                {scans.slice(0, 6).map((scan) => (
                  <div key={scan.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-telugu truncate">
                        {truncate(scan.message_text || scan.url, 80)}
                      </p>
                      <div className="flex items-center gap-2 mt-1 text-xs text-muted-foreground">
                        <span className="capitalize">{scan.scan_type}</span>
                        <span>·</span>
                        <span>{scan.scam_category}</span>
                        <span>·</span>
                        <span>{formatDate(scan.created_at)}</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <RiskBadge level={scan.risk_level} />
                      <Button asChild variant="outline" size="sm">
                        <Link href={`/history/${scan.id}`}>Details</Link>
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* F. Rotating Safety Insight */}
        <Card className="glass-panel cyber-glow">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="inline-flex items-center gap-2 text-cyan-400 text-xs font-semibold uppercase tracking-wider">
                <Lightbulb className="h-4 w-4" />
                Safety Insight
              </div>
              <button
                type="button"
                onClick={() => setTipIndex((i) => (i + 1) % SAFETY_TIPS.length)}
                className="text-xs text-muted-foreground hover:text-cyan-400 transition-colors"
              >
                Next tip →
              </button>
            </div>
            <CardTitle className="text-base pt-2">{tip.title}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-sm text-muted-foreground leading-relaxed">{tip.body}</p>
            <div className="rounded-xl bg-secondary/40 border border-border/60 p-3 text-xs font-telugu leading-relaxed">
              {tip.te}
            </div>
          </CardContent>
        </Card>
      </div>

      <DisclaimerBanner compact />
    </div>
  );
}
