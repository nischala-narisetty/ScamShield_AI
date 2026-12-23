"use client";

import * as React from "react";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Globe2,
  Link2,
  Loader2,
  Lock,
  LockOpen,
  ShieldAlert,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { RiskMeter } from "@/components/scanner/risk-meter";
import { DisclaimerBanner, RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { DEMO_URLS } from "@/lib/constants";
import { toast } from "@/hooks/use-toast";
import type { URLAnalyzeResponse } from "@/types";

export default function LinkAnalyzerPage() {
  const { accessToken, setLatestScanContext } = useAuth();
  const [url, setUrl] = React.useState("");
  const [loading, setLoading] = React.useState(false);
  const [result, setResult] = React.useState<URLAnalyzeResponse | null>(null);

  const handleAnalyze = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const cleaned = url.trim();
    if (cleaned.length < 4) {
      toast({ title: "Enter a valid URL or domain", variant: "destructive" });
      return;
    }
    setLoading(true);
    try {
      const res = await api.analyzeUrl(
        { url: cleaned, store_history: Boolean(accessToken) },
        accessToken
      );
      setResult(res);
      setLatestScanContext({
        classification: res.risk_level,
        risk_level: res.risk_level,
        risk_score: res.risk_score,
        actual_domain: res.actual_domain,
        reputation_status: res.reputation_status,
        explanation: res.explanation,
        recommended_action: res.recommended_action,
      });
    } catch (err) {
      toast({
        title: "URL analysis failed",
        description: err instanceof Error ? err.message : "Could not reach backend.",
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <Badge className="mb-2">Safe Static Inspection · No Auto-Navigation</Badge>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Link Trust Intelligence</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Safely dissect suspicious URLs to reveal the true registered domain, lookalike tricks, and reputation status without opening them.
        </p>
      </div>

      <Card className="glass-panel">
        <CardContent className="p-5 sm:p-6">
          <form onSubmit={handleAnalyze} className="space-y-4">
            <Label htmlFor="url-input">Paste URL to inspect</Label>
            <div className="flex flex-col sm:flex-row gap-3">
              <Input
                id="url-input"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://sbi.co.in.fake-login.com/update"
                className="font-mono text-sm h-11"
              />
              <Button type="submit" size="lg" className="h-11 shrink-0" disabled={loading}>
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Link2 className="h-4 w-4" />}
                Analyze URL
              </Button>
            </div>
            <div className="flex flex-wrap gap-2 pt-1">
              <span className="text-xs text-muted-foreground mr-1 self-center">Examples:</span>
              {DEMO_URLS.map((ex) => (
                <button
                  key={ex.url}
                  type="button"
                  onClick={() => {
                    setUrl(ex.url);
                    setResult(null);
                  }}
                  className="rounded-full border border-border bg-secondary/40 hover:border-cyan-500/40 px-3 py-1 text-xs transition-colors"
                >
                  {ex.label}
                </button>
              ))}
            </div>
          </form>
        </CardContent>
      </Card>

      {result && (
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-5">
          {result.risk_level === "HIGH RISK" && (
            <div className="rounded-2xl border border-red-500/40 bg-red-500/10 p-4 flex items-start gap-3">
              <ShieldAlert className="h-6 w-6 text-red-400 shrink-0 mt-0.5" />
              <div className="text-sm">
                <p className="font-bold text-red-400">Do NOT open this link</p>
                <p className="text-xs text-muted-foreground mt-0.5">
                  ScamShield never navigates your browser to suspicious URLs. Verify through the organization&apos;s official app or typed domain.
                </p>
              </div>
            </div>
          )}

          <Card className="glass-panel cyber-glow">
            <CardContent className="p-6 grid md:grid-cols-3 gap-6 items-center">
              <RiskMeter score={result.risk_score} level={result.risk_level} />
              <div className="md:col-span-2 space-y-4">
                <div className="flex flex-wrap items-center gap-2">
                  <RiskBadge level={result.risk_level} />
                  <Badge variant={result.is_https ? "safe" : "warning"} className="gap-1">
                    {result.is_https ? <Lock className="h-3 w-3" /> : <LockOpen className="h-3 w-3" />}
                    {result.scheme.toUpperCase()}
                  </Badge>
                  <Badge variant="outline">Reputation: {result.reputation_status}</Badge>
                </div>

                <div className="rounded-xl bg-navy-950/90 border border-border p-4 font-mono text-xs space-y-1.5">
                  <div className="flex flex-wrap justify-between gap-2">
                    <span className="text-muted-foreground">Actual Registered Domain:</span>
                    <span className="text-cyan-300 font-bold text-sm">{result.actual_domain}</span>
                  </div>
                  {result.subdomain && (
                    <div className="flex flex-wrap justify-between gap-2">
                      <span className="text-muted-foreground">Subdomain prefix:</span>
                      <span className="text-amber-300">{result.subdomain}</span>
                    </div>
                  )}
                  <div className="flex flex-wrap justify-between gap-2">
                    <span className="text-muted-foreground">Provider:</span>
                    <span>{result.reputation_provider}</span>
                  </div>
                </div>

                <p className="text-sm leading-relaxed">{result.explanation}</p>
                <p className="text-xs text-muted-foreground font-telugu leading-relaxed">
                  {result.explanation_te}
                </p>
              </div>
            </CardContent>
          </Card>

          <div className="grid lg:grid-cols-2 gap-5">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Detected Indicators</CardTitle>
                <CardDescription className="text-xs">
                  Structural, homograph, shortener, and lookalike analysis
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {result.indicator_details.length === 0 ? (
                  <div className="flex items-center gap-2 text-sm text-emerald-400">
                    <CheckCircle2 className="h-4 w-4" />
                    No major structural phishing indicators detected.
                  </div>
                ) : (
                  result.indicator_details.map((ind, idx) => (
                    <div key={idx} className="rounded-xl border border-border/70 p-3 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold flex items-center gap-1.5">
                          <AlertTriangle className="h-4 w-4 text-amber-400" />
                          {ind.label}
                        </span>
                        <Badge
                          variant={
                            ind.severity === "high"
                              ? "danger"
                              : ind.severity === "medium"
                              ? "warning"
                              : "default"
                          }
                        >
                          {ind.severity}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground leading-relaxed">{ind.detail}</p>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">HTTPS &amp; Safe Action</CardTitle>
                <CardDescription className="text-xs">
                  Important verification guidance
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="rounded-xl bg-secondary/40 p-4 text-xs leading-relaxed">
                  <div className="font-semibold text-foreground mb-1 flex items-center gap-1.5">
                    <Globe2 className="h-4 w-4 text-cyan-400" />
                    About HTTPS Encryption
                  </div>
                  <p className="text-muted-foreground">{result.https_note}</p>
                </div>
                {result.reputation_details && (
                  <div className="rounded-xl border border-border p-4 text-xs text-muted-foreground">
                    <strong className="text-foreground">Reputation Lookup Note: </strong>
                    {result.reputation_details}
                  </div>
                )}
                <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-4 text-xs leading-relaxed">
                  <strong className="text-emerald-400 block mb-1">Recommended Action</strong>
                  <p>{result.recommended_action}</p>
                  <p className="font-telugu text-muted-foreground mt-2">{result.recommended_action_te}</p>
                </div>
              </CardContent>
            </Card>
          </div>
        </motion.div>
      )}

      <DisclaimerBanner compact />
    </div>
  );
}
