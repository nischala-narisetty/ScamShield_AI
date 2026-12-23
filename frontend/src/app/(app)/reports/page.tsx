"use client";

import * as React from "react";
import Link from "next/link";
import { Bookmark, Eye, FileDown, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/misc";
import { RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { printAnalysisReport } from "@/lib/export";
import { formatDate } from "@/lib/utils";
import { toast } from "@/hooks/use-toast";
import type { SavedReport } from "@/types";

export default function ReportsPage() {
  const { user, authMode, accessToken } = useAuth();
  const [reports, setReports] = React.useState<SavedReport[]>([]);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    if (!user?.id) {
      setLoading(false);
      return;
    }
    if (authMode === "local") {
      if (!accessToken) {
        setLoading(false);
        return;
      }
      api
        .getSavedReports(accessToken)
        .then((res) => setReports(res.reports || []))
        .catch((err) =>
          toast({
            title: "Could not load saved reports",
            description: err instanceof Error ? err.message : undefined,
            variant: "destructive",
          })
        )
        .finally(() => setLoading(false));
      return;
    }
    const supabase = createClient();
    supabase
      .from("saved_reports")
      .select("*, scans(*)")
      .eq("user_id", user.id)
      .order("created_at", { ascending: false })
      .then(({ data, error }) => {
        if (error) {
          toast({ title: "Could not load saved reports", description: error.message, variant: "destructive" });
        } else {
          setReports((data as unknown as SavedReport[]) || []);
        }
        setLoading(false);
      });
  }, [authMode, accessToken, user?.id]);

  const handleRemove = async (id: string) => {
    if (!user?.id) return;
    try {
      if (authMode === "local" && accessToken) {
        await api.deleteSavedReport(accessToken, id);
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("saved_reports").delete().eq("id", id).eq("user_id", user.id);
        if (error) throw new Error(error.message);
      }
      setReports((prev) => prev.filter((r) => r.id !== id));
      toast({ title: "Report removed", variant: "success" });
    } catch (err) {
      toast({
        title: "Could not remove report",
        description: err instanceof Error ? err.message : undefined,
        variant: "destructive",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Saved Reports</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Bookmarked scam analysis reports for future reference or cybercrime reporting.
        </p>
      </div>

      {loading ? (
        <div className="space-y-3">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-24" />)}</div>
      ) : !reports.length ? (
        <Card>
          <CardContent className="p-10 text-center space-y-3">
            <Bookmark className="h-9 w-9 text-cyan-400 mx-auto" />
            <p className="font-semibold">No saved reports yet</p>
            <p className="text-xs text-muted-foreground">
              Click &ldquo;Save Report&rdquo; after analyzing a message or from any item in your Scan History.
            </p>
            <Button asChild size="sm">
              <Link href="/scanner">Open Scanner</Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {reports.map((rep) => (
            <Card key={rep.id}>
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-2">
                  <CardTitle className="text-base">{rep.report_title}</CardTitle>
                  {rep.scans && <RiskBadge level={rep.scans.risk_level} />}
                </div>
                <CardDescription className="text-xs">
                  Saved {formatDate(rep.created_at)}
                </CardDescription>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                <Button asChild variant="outline" size="sm">
                  <Link href={`/history/${rep.scan_id}`}>
                    <Eye className="h-3.5 w-3.5" />
                    View Scan
                  </Link>
                </Button>
                {rep.scans && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      printAnalysisReport(rep.report_title, [
                        { heading: "Report Summary", body: `${rep.report_title}\nCategory: ${rep.scans!.scam_category}\nRisk Score: ${rep.scans!.risk_score}/100` },
                        { heading: "Explanation", body: rep.scans!.explanation },
                        { heading: "Recommended Action", body: rep.scans!.recommended_action },
                      ])
                    }
                  >
                    <FileDown className="h-3.5 w-3.5" />
                    Export PDF
                  </Button>
                )}
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-red-400"
                  onClick={() => handleRemove(rep.id)}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
