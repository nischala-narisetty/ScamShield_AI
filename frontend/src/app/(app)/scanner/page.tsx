"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  Bookmark,
  Check,
  ClipboardPaste,
  Copy,
  FileDown,
  Globe2,
  Languages,
  Link2,
  Loader2,
  MessageSquareText,
  ScanSearch,
  ShieldAlert,
  Sparkles,
  ThumbsUp,
  Trash2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label, Textarea } from "@/components/ui/input";
import { Modal, Select } from "@/components/ui/misc";
import { RiskMeter } from "@/components/scanner/risk-meter";
import { HighlightedMessage } from "@/components/scanner/highlight-text";
import { DisclaimerBanner, RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { DEMO_MESSAGES, LANGUAGE_OPTIONS } from "@/lib/constants";
import { printAnalysisReport } from "@/lib/export";
import { toast } from "@/hooks/use-toast";
import type { LanguageOption, MessageAnalyzeResponse } from "@/types";

export default function ScannerPage() {
  const router = useRouter();
  const { accessToken, user, setLatestScanContext } = useAuth();

  const [message, setMessage] = React.useState("");
  const [language, setLanguage] = React.useState<LanguageOption>("auto");
  const [analyzing, setAnalyzing] = React.useState(false);
  const [result, setResult] = React.useState<MessageAnalyzeResponse | null>(null);
  const [showTelugu, setShowTelugu] = React.useState(false);
  const [copied, setCopied] = React.useState(false);
  const [savedReport, setSavedReport] = React.useState(false);
  const [feedbackOpen, setFeedbackOpen] = React.useState(false);
  const [feedbackType, setFeedbackType] = React.useState<"helpful" | "false_positive" | "false_negative">("helpful");
  const [feedbackComment, setFeedbackComment] = React.useState("");

  const handleAnalyze = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const trimmed = message.trim();
    if (trimmed.length < 3) {
      toast({
        title: "Message too short",
        description: "Please paste a message with at least 3 characters.",
        variant: "destructive",
      });
      return;
    }

    setAnalyzing(true);
    setSavedReport(false);
    try {
      const res = await api.analyzeMessage(
        { message: trimmed, language, store_history: Boolean(accessToken) },
        accessToken
      );
      setResult(res);
      setLatestScanContext({
        classification: res.classification,
        risk_level: res.risk_level,
        risk_score: res.risk_score,
        scam_category: res.scam_category,
        tactics: res.tactics,
        explanation: res.explanation,
        recommended_action: res.recommended_action,
      });
      toast({
        title: `Analysis complete: ${res.risk_level}`,
        description: res.saved_to_history
          ? "Result saved to your private scan history."
          : "Sign in to save analyses to your history.",
        variant: res.risk_level === "HIGH RISK" ? "destructive" : "success",
      });
    } catch (err) {
      toast({
        title: "Backend analysis failed",
        description:
          err instanceof Error
            ? `${err.message}. Ensure the FastAPI backend is running on ${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}.`
            : "Could not reach analysis backend.",
        variant: "destructive",
      });
    } finally {
      setAnalyzing(false);
    }
  };

  const handlePaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) setMessage(text.slice(0, 4000));
    } catch {
      toast({
        title: "Clipboard permission unavailable",
        description: "Please press Ctrl+V inside the message box.",
      });
    }
  };

  const buildReportText = (r: MessageAnalyzeResponse) =>
    [
      `ScamShield AI — Message Analysis Report`,
      `Classification: ${r.classification}`,
      `Risk Level: ${r.risk_level} (${r.risk_score}/100)`,
      `Detected Language: ${r.detected_language}`,
      `Category: ${r.scam_category}`,
      `Tactics: ${r.tactics.join(", ") || "None"}`,
      `Explanation: ${r.explanation}`,
      `Telugu Explanation: ${r.explanation_te}`,
      `Recommended Action: ${r.recommended_action}`,
      `Analysis Mode: ${r.analysis_mode}`,
      `Disclaimer: ${r.disclaimer}`,
    ].join("\n");

  const handleCopyReport = async () => {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(buildReportText(result));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      toast({ title: "Report copied to clipboard", variant: "success" });
    } catch {
      toast({
        title: "Copy failed",
        description: "Clipboard access was blocked by your browser.",
        variant: "destructive",
      });
    }
  };

  const handleExportPdf = () => {
    if (!result) return;
    const ok = printAnalysisReport("ScamShield AI Message Report", [
      { heading: "Assessment Summary", body: `${result.classification} — ${result.risk_level} (${result.risk_score}/100)\nLanguage: ${result.detected_language}\nPrimary Category: ${result.scam_category}\nModel Mode: ${result.analysis_mode}` },
      { heading: "Analyzed Message", body: message },
      { heading: "Evidence & Indicators", body: result.indicators.length ? result.indicators.map((i) => `• "${i.phrase}" → ${i.tactic}: ${i.reason}`).join("\n") : "No major scam indicators detected." },
      { heading: "Explanation (English)", body: result.explanation },
      { heading: "వివరణ (Telugu)", body: result.explanation_te },
      { heading: "Recommended Safe Action", body: result.recommended_action },
    ]);
    if (!ok) toast({ title: "Pop-up blocked", description: "Allow pop-ups to print/export PDF." });
  };

  const handleSaveReport = async () => {
    if (!accessToken || !result?.scan_id) {
      toast({
        title: "Sign in required",
        description: "Sign in and save this scan to history to bookmark it as a report.",
      });
      return;
    }
    try {
      await api.saveReport(accessToken, {
        scan_id: result.scan_id,
        report_title: `${result.scam_category} (${result.risk_level})`,
      });
      setSavedReport(true);
      toast({ title: "Saved to Reports", variant: "success" });
    } catch (err) {
      toast({ title: "Could not save report", description: err instanceof Error ? err.message : undefined });
    }
  };

  const handleSubmitFeedback = async () => {
    if (!accessToken) {
      toast({ title: "Sign in to submit feedback" });
      return;
    }
    try {
      await api.submitFeedback(accessToken, {
        scan_id: result?.scan_id ?? null,
        feedback_type: feedbackType,
        comment: feedbackComment.trim() || undefined,
      });
      setFeedbackOpen(false);
      setFeedbackComment("");
      toast({ title: "Thank you for your feedback!", variant: "success" });
    } catch (err) {
      toast({ title: "Feedback failed", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <Badge className="mb-2">
            <Sparkles className="h-3 w-3 mr-1" />
            English · Telugu · Roman Telugu · Code-Mixed
          </Badge>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            AI Scam Message Intelligence
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Paste any SMS, WhatsApp, or email text to detect intent, manipulation tactics, and suspicious links.
          </p>
        </div>
      </div>

      {/* Input Card */}
      <Card className="glass-panel">
        <CardContent className="p-5 sm:p-6">
          <form onSubmit={handleAnalyze} className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <Label htmlFor="scan-message">Message text</Label>
              <div className="flex items-center gap-2">
                <Label htmlFor="scan-lang" className="text-xs text-muted-foreground whitespace-nowrap">
                  Language:
                </Label>
                <Select
                  id="scan-lang"
                  value={language}
                  onChange={(e) => setLanguage(e.target.value as LanguageOption)}
                  className="h-8 w-44 text-xs"
                >
                  {LANGUAGE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </Select>
              </div>
            </div>

            <Textarea
              id="scan-message"
              value={message}
              onChange={(e) => setMessage(e.target.value.slice(0, 4000))}
              placeholder="Paste a suspicious message here (e.g., 'Mee bank account ivala block avuthundi...' or Telugu script)..."
              className="min-h-[150px] font-telugu text-[15px]"
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs font-mono text-muted-foreground">
                {message.length} / 4000 characters
              </span>
              <div className="flex flex-wrap gap-2">
                <Button type="button" variant="outline" size="sm" onClick={handlePaste}>
                  <ClipboardPaste className="h-4 w-4" />
                  Paste
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setMessage("");
                    setResult(null);
                  }}
                >
                  <Trash2 className="h-4 w-4" />
                  Clear
                </Button>
                <Button type="submit" disabled={analyzing}>
                  {analyzing ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <ScanSearch className="h-4 w-4" />
                  )}
                  {analyzing ? "Analyzing..." : "Analyze Message"}
                </Button>
              </div>
            </div>

            {/* Demo examples */}
            <div className="pt-3 border-t border-border/60 space-y-2">
              <p className="text-xs font-medium text-muted-foreground">
                Demo examples (click to populate):
              </p>
              <div className="flex flex-wrap gap-2">
                {DEMO_MESSAGES.map((ex) => (
                  <button
                    key={ex.id}
                    type="button"
                    onClick={() => {
                      setMessage(ex.message);
                      setLanguage(ex.language);
                      setResult(null);
                    }}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                      ex.kind === "Scam Example"
                        ? "border-red-500/25 bg-red-500/5 hover:bg-red-500/15 text-red-600 dark:text-red-300"
                        : "border-emerald-500/25 bg-emerald-500/5 hover:bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                    }`}
                  >
                    {ex.label}
                  </button>
                ))}
              </div>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Result Section */}
      {result && (
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-5"
        >
          {/* High-risk alert banner */}
          {result.risk_level === "HIGH RISK" && (
            <div className="flex items-start gap-3 rounded-2xl border border-red-500/40 bg-red-500/10 p-4 text-sm">
              <ShieldAlert className="h-6 w-6 text-red-400 shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-red-500 dark:text-red-300">
                  Warning: High-risk scam indicators detected
                </p>
                <p className="text-xs text-muted-foreground mt-0.5">
                  Do NOT click embedded links, share OTP/UPI PIN/CVV, or send money before verifying
                  independently through your official bank app.
                </p>
              </div>
            </div>
          )}

          {/* Primary Overview Card */}
          <Card className="glass-panel cyber-glow">
            <CardContent className="p-6 grid md:grid-cols-3 gap-6 items-center">
              <RiskMeter score={result.risk_score} level={result.risk_level} />
              <div className="md:col-span-2 space-y-4">
                <div className="flex flex-wrap items-center gap-2.5">
                  <RiskBadge level={result.risk_level} />
                  <Badge variant="outline" className="gap-1">
                    <Globe2 className="h-3 w-3" />
                    {result.detected_language}
                  </Badge>
                  {result.confidence !== null && result.confidence !== undefined && (
                    <Badge variant="violet">
                      ML confidence: {Math.round(result.confidence * 100)}%
                    </Badge>
                  )}
                </div>

                <div>
                  <h2 className="text-2xl font-bold">{result.classification}</h2>
                  <p className="text-sm text-muted-foreground mt-1">
                    Primary Category:{" "}
                    <strong className="text-foreground">{result.scam_category}</strong>
                  </p>
                </div>

                {result.tactics.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {result.tactics.map((t) => (
                      <Badge key={t} variant="warning">
                        {t}
                      </Badge>
                    ))}
                  </div>
                )}

                <p className="text-[11px] font-mono text-muted-foreground">
                  Mode: {result.analysis_mode} · Model: {result.model_version}
                </p>

                <div className="flex flex-wrap gap-2 pt-1">
                  <Button variant="outline" size="sm" onClick={handleCopyReport}>
                    {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                    Copy Report
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleExportPdf}>
                    <FileDown className="h-3.5 w-3.5" />
                    Export PDF
                  </Button>
                  {user && (
                    <Button variant="outline" size="sm" onClick={handleSaveReport} disabled={savedReport}>
                      <Bookmark className="h-3.5 w-3.5" />
                      {savedReport ? "Saved" : "Save Report"}
                    </Button>
                  )}
                  <Button variant="secondary" size="sm" onClick={() => router.push("/assistant")}>
                    <MessageSquareText className="h-3.5 w-3.5" />
                    Ask Cyber Safety AI
                  </Button>
                  {user && (
                    <Button variant="ghost" size="sm" onClick={() => setFeedbackOpen(true)}>
                      <ThumbsUp className="h-3.5 w-3.5" />
                      Feedback
                    </Button>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          <div className="grid lg:grid-cols-2 gap-5">
            {/* Highlighted Evidence */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Suspicious Phrase Highlights</CardTitle>
                <CardDescription className="text-xs">
                  Evidence quoted directly from your submitted message
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="rounded-xl bg-secondary/40 border border-border p-4">
                  <HighlightedMessage text={message} indicators={result.indicators} />
                </div>

                {result.indicators.length > 0 ? (
                  <div className="space-y-2.5">
                    {result.indicators.map((ind, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-border/70 bg-background/50 p-3 text-xs space-y-1"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-semibold text-foreground font-telugu">
                            &ldquo;{ind.phrase}&rdquo;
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
                            {ind.tactic}
                          </Badge>
                        </div>
                        <p className="text-muted-foreground leading-relaxed font-telugu">
                          {showTelugu && ind.reason_te ? ind.reason_te : ind.reason}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    No high-risk keyword or credential-theft phrases were matched.
                  </p>
                )}
              </CardContent>
            </Card>

            {/* Explanation & Recommendations */}
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0">
                <div>
                  <CardTitle className="text-base">AI Explanation &amp; Guidance</CardTitle>
                  <CardDescription className="text-xs">
                    Switch between English and Telugu explanations
                  </CardDescription>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setShowTelugu((v) => !v)}
                  className="gap-1.5"
                >
                  <Languages className="h-3.5 w-3.5" />
                  {showTelugu ? "English" : "తెలుగు"}
                </Button>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="rounded-xl bg-secondary/40 p-4 space-y-1.5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                    {showTelugu ? "వివరణ" : "Why it was flagged"}
                  </p>
                  <p className="text-sm leading-relaxed font-telugu">
                    {showTelugu ? result.explanation_te : result.explanation}
                  </p>
                </div>
                <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/5 p-4 space-y-1.5">
                  <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                    {showTelugu ? "సురక్షిత చర్య" : "Recommended Safe Action"}
                  </p>
                  <p className="text-sm leading-relaxed font-telugu">
                    {showTelugu ? result.recommended_action_te : result.recommended_action}
                  </p>
                </div>

                {result.extracted_urls.length > 0 && (
                  <div className="space-y-2 pt-2">
                    <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <Link2 className="h-3.5 w-3.5" />
                      Extracted Links Analyzed ({result.extracted_urls.length})
                    </p>
                    {result.extracted_urls.map((u, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-border p-3 text-xs space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono font-semibold truncate">{u.actual_domain}</span>
                          <RiskBadge level={u.risk_level} />
                        </div>
                        <p className="font-mono text-[11px] text-muted-foreground break-all">
                          {u.original_url}
                        </p>
                        <p className="text-muted-foreground">
                          Reputation: <strong className="text-foreground">{u.reputation_status}</strong>
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </motion.div>
      )}

      <DisclaimerBanner compact />

      <Modal
        open={feedbackOpen}
        onClose={() => setFeedbackOpen(false)}
        title="Send Analysis Feedback"
        description="Your private feedback is never used for model training without explicit consent."
      >
        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label>Feedback type</Label>
            <Select
              value={feedbackType}
              onChange={(e) => setFeedbackType(e.target.value as typeof feedbackType)}
            >
              <option value="helpful">Analysis was helpful</option>
              <option value="false_positive">Legitimate message flagged as risky</option>
              <option value="false_negative">Scam message missed</option>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label>Optional comment</Label>
            <Textarea
              value={feedbackComment}
              onChange={(e) => setFeedbackComment(e.target.value)}
              placeholder="Do not include OTPs or personal credentials..."
              className="min-h-[80px]"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" size="sm" onClick={() => setFeedbackOpen(false)}>
              Cancel
            </Button>
            <Button size="sm" onClick={handleSubmitFeedback}>
              Submit Feedback
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
