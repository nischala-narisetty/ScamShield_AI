"use client";

import * as React from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Bookmark, FileDown, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/misc";
import { RiskMeter } from "@/components/scanner/risk-meter";
import { RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { printAnalysisReport } from "@/lib/export";
import { formatDate } from "@/lib/utils";
import { toast } from "@/hooks/use-toast";
import type { ScanRecord } from "@/types";

export default function ScanDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { user, authMode, accessToken } = useAuth();
  const [scan, setScan] = React.useState<ScanRecord | null>(null);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    if (!user?.id || !id) {
      setLoading(false);
      return;
    }
    if (authMode === "local") {
      if (!accessToken) {
        setLoading(false);
        return;
      }
      api
        .getScanDetail(accessToken, id)
        .then((data) => setScan(data))
        .catch(() => setScan(null))
        .finally(() => setLoading(false));
      return;
    }
    const supabase = createClient();
    supabase
      .from("scans")
      .select("*")
      .eq("id", id)
      .eq("user_id", user.id)
      .single()
      .then(({ data }) => {
        setScan((data as ScanRecord) || null);
        setLoading(false);
      });
  }, [authMode, accessToken, user?.id, id]);

  const handleSaveReport = async () => {
    if (!scan || !user?.id) return;
    try {
      if (authMode === "local" && accessToken) {
        await api.saveReport(accessToken, {
          scan_id: scan.id,
          report_title: `${scan.scam_category} (${scan.risk_level})`,
        });
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("saved_reports").insert({
          user_id: user.id,
          scan_id: scan.id,
          report_title: `${scan.scam_category} (${scan.risk_level})`,
        });
        if (error) throw new Error(error.message);
      }
      toast({ title: "Saved to Reports", variant: "success" });
    } catch (err) {
      toast({ title: "Already saved or failed", description: err instanceof Error ? err.message : undefined });
    }
  };

  const handleDelete = async () => {
    if (!scan || !user?.id) return;
    try {
      if (authMode === "local" && accessToken) {
        await api.deleteScan(accessToken, scan.id);
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("scans").delete().eq("id", scan.id).eq("user_id", user.id);
        if (error) throw new Error(error.message);
      }
      toast({ title: "Scan deleted", variant: "success" });
      router.push("/history");
    } catch (err) {
      toast({
        title: "Could not delete scan",
        description: err instanceof Error ? err.message : undefined,
        variant: "destructive",
      });
    }
  };

  if (loading) return <Skeleton className="h-72 w-full" />;
  if (!scan) {
    return (
      <Card>
        <CardContent className="p-8 text-center space-y-3">
          <p className="font-semibold">Scan record not found</p>
          <Button asChild variant="outline" size="sm">
            <Link href="/history">Back to History</Link>
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button asChild variant="ghost" size="sm">
          <Link href="/history">
            <ArrowLeft className="h-4 w-4" />
            Back to History
          </Link>
        </Button>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={handleSaveReport}>
            <Bookmark className="h-4 w-4" />
            Save Report
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() =>
              printAnalysisReport("ScamShield Scan Detail", [
                { heading: "Summary", body: `${scan.classification} — ${scan.risk_level} (${scan.risk_score}/100)\nLanguage: ${scan.detected_language}\nCategory: ${scan.scam_category}\nDate: ${formatDate(scan.created_at)}` },
                { heading: "Analyzed Content", body: scan.raw_content_stored ? scan.message_text || scan.url || "N/A" : "Raw content not stored (privacy mode)." },
                { heading: "Explanation", body: scan.explanation },
                { heading: "Recommended Action", body: scan.recommended_action },
              ])
            }
          >
            <FileDown className="h-4 w-4" />
            Export PDF
          </Button>
          <Button variant="destructive" size="sm" onClick={handleDelete}>
            <Trash2 className="h-4 w-4" />
            Delete
          </Button>
        </div>
      </div>

      <Card className="glass-panel">
        <CardContent className="p-6 grid md:grid-cols-3 gap-6 items-center">
          <RiskMeter score={scan.risk_score} level={scan.risk_level} />
          <div className="md:col-span-2 space-y-3">
            <div className="flex flex-wrap gap-2">
              <RiskBadge level={scan.risk_level} />
              <Badge variant="outline">{scan.scan_type}</Badge>
              <Badge variant="outline">{scan.detected_language}</Badge>
            </div>
            <h1 className="text-2xl font-bold">{scan.classification}</h1>
            <p className="text-sm text-muted-foreground">
              Category: <strong className="text-foreground">{scan.scam_category}</strong> ·{" "}
              {formatDate(scan.created_at)}
            </p>
            <p className="text-xs font-mono text-muted-foreground">Model: {scan.model_version}</p>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base">Submitted Content</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm font-telugu leading-relaxed whitespace-pre-wrap rounded-xl bg-secondary/40 p-4">
            {scan.raw_content_stored
              ? scan.message_text || scan.url || "No content stored"
              : "Raw message text was not saved because your privacy setting is enabled."}
          </p>
        </CardContent>
      </Card>

      <div className="grid md:grid-cols-2 gap-5">
        <Card>
          <CardHeader><CardTitle className="text-base">Explanation</CardTitle></CardHeader>
          <CardContent className="space-y-3 text-sm leading-relaxed">
            <p>{scan.explanation}</p>
            {scan.explanation_te && (
              <p className="font-telugu text-muted-foreground border-t border-border pt-3">
                {scan.explanation_te}
              </p>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">Recommended Action</CardTitle></CardHeader>
          <CardContent className="space-y-3 text-sm leading-relaxed">
            <p>{scan.recommended_action}</p>
            {scan.recommended_action_te && (
              <p className="font-telugu text-muted-foreground border-t border-border pt-3">
                {scan.recommended_action_te}
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
