"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Loader2, ShieldAlert, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Textarea } from "@/components/ui/input";
import { RiskMeter } from "@/components/scanner/risk-meter";
import { DisclaimerBanner, RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { DEMO_MESSAGES } from "@/lib/constants";
import { toast } from "@/hooks/use-toast";
import type { CombinedAnalyzeResponse } from "@/types";

export default function AskBeforeClickPage() {
  const { accessToken } = useAuth();
  const [message, setMessage] = React.useState("");
  const [url, setUrl] = React.useState("");
  const [loading, setLoading] = React.useState(false);
  const [result, setResult] = React.useState<CombinedAnalyzeResponse | null>(null);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim().length < 3) {
      toast({ title: "Enter the message text first", variant: "destructive" });
      return;
    }
    setLoading(true);
    try {
      const res = await api.analyzeCombined(
        {
          message: message.trim(),
          url: url.trim() || undefined,
          language: "auto",
          store_history: Boolean(accessToken),
        },
        accessToken
      );
      setResult(res);
    } catch (err) {
      toast({
        title: "Combined analysis failed",
        description: err instanceof Error ? err.message : "Backend unavailable.",
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <Badge variant="violet" className="mb-2">Combined Message + URL Risk Fusion</Badge>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Ask Before You Click</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Check both a suspicious message and its attached link together for a unified safety assessment.
        </p>
      </div>

      <Card className="glass-panel">
        <CardContent className="p-5 sm:p-6">
          <form onSubmit={handleAnalyze} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="abc-msg">Suspicious message</Label>
              <Textarea
                id="abc-msg"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Paste the SMS / WhatsApp message you received..."
                className="font-telugu"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="abc-url">Optional URL (auto-extracted if included in message)</Label>
              <Input
                id="abc-url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://sbi.co.in.fake-login.com"
                className="font-mono text-sm"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-2">
                {DEMO_MESSAGES.slice(0, 3).map((ex) => (
                  <button
                    key={ex.id}
                    type="button"
                    onClick={() => {
                      setMessage(ex.message);
                      setUrl(ex.url || "");
                      setResult(null);
                    }}
                    className="rounded-full border border-border bg-secondary/40 hover:border-cyan-500/40 px-3 py-1 text-xs"
                  >
                    {ex.label}
                  </button>
                ))}
              </div>
              <Button type="submit" disabled={loading}>
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldAlert className="h-4 w-4" />}
                {loading ? "Analyzing..." : "Check Before Clicking"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {result && (
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-5">
          {result.high_risk_warning && (
            <div className="rounded-2xl border-2 border-red-500/50 bg-red-500/15 p-5 flex items-start gap-3">
              <ShieldAlert className="h-7 w-7 text-red-400 shrink-0" />
              <div>
                <p className="text-base font-bold text-red-400">
                  HIGH RISK WARNING — Pause &amp; Do Not Click
                </p>
                <p className="text-sm text-foreground/90 mt-1">{result.explanation}</p>
              </div>
            </div>
          )}

          <div className="grid md:grid-cols-3 gap-5">
            <Card className="glass-panel cyber-glow">
              <CardHeader className="pb-2 text-center">
                <CardTitle className="text-sm text-muted-foreground">Overall Risk</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col items-center gap-2">
                <RiskMeter score={result.overall_score} level={result.overall_risk} label="Combined Score" />
                <RiskBadge level={result.overall_risk} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2 text-center">
                <CardTitle className="text-sm text-muted-foreground">Message Risk</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col items-center gap-2">
                <RiskMeter
                  score={result.message_analysis.risk_score}
                  level={result.message_analysis.risk_level}
                  label={result.message_analysis.scam_category}
                />
                <RiskBadge level={result.message_analysis.risk_level} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2 text-center">
                <CardTitle className="text-sm text-muted-foreground">Link Risk</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col items-center justify-center gap-2 h-[180px]">
                {result.url_analysis ? (
                  <>
                    <RiskMeter
                      score={result.url_analysis.risk_score}
                      level={result.url_analysis.risk_level}
                      label={result.url_analysis.actual_domain}
                    />
                    <RiskBadge level={result.url_analysis.risk_level} />
                  </>
                ) : (
                  <div className="text-center text-xs text-muted-foreground space-y-2">
                    <ShieldCheck className="h-8 w-8 mx-auto opacity-50" />
                    <p>No URL provided or extracted.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Combined Evidence &amp; Action Plan</CardTitle>
              <CardDescription className="text-xs">Tactics &amp; grounded indicators</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {result.combined_tactics.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {result.combined_tactics.map((t) => (
                    <Badge key={t} variant="warning">{t}</Badge>
                  ))}
                </div>
              )}
              {result.evidence_summary.length > 0 && (
                <ul className="space-y-1.5 text-sm font-telugu">
                  {result.evidence_summary.map((e, i) => (
                    <li key={i} className="rounded-lg bg-secondary/40 px-3 py-2 text-xs">
                      {e}
                    </li>
                  ))}
                </ul>
              )}
              <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-4 text-sm space-y-1.5">
                <p className="font-semibold text-emerald-400">Recommended Action</p>
                <p className="text-xs leading-relaxed">{result.recommended_action}</p>
                <p className="text-xs leading-relaxed font-telugu text-muted-foreground">
                  {result.recommended_action_te}
                </p>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      <DisclaimerBanner compact />
    </div>
  );
}
