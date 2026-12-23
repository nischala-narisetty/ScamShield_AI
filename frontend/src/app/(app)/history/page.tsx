"use client";

import * as React from "react";
import Link from "next/link";
import { Download, Eye, Search, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal, Select, Skeleton } from "@/components/ui/misc";
import { RiskBadge } from "@/components/common/status-badge";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { exportScansToCsv } from "@/lib/export";
import { formatDate, truncate } from "@/lib/utils";
import { toast } from "@/hooks/use-toast";
import type { ScanRecord } from "@/types";

export default function HistoryPage() {
  const { user, accessToken, authMode } = useAuth();
  const [scans, setScans] = React.useState<ScanRecord[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [search, setSearch] = React.useState("");
  const [riskFilter, setRiskFilter] = React.useState("ALL");
  const [typeFilter, setTypeFilter] = React.useState("ALL");
  const [langFilter, setLangFilter] = React.useState("ALL");
  const [sortOrder, setSortOrder] = React.useState<"desc" | "asc">("desc");
  const [clearModalOpen, setClearModalOpen] = React.useState(false);

  const loadScans = React.useCallback(async () => {
    if (!user?.id) {
      setScans([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    if (authMode === "local") {
      if (!accessToken) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.getHistory(accessToken);
        setScans(res.scans || []);
      } catch (err) {
        toast({
          title: "Failed to load scan history",
          description: err instanceof Error ? err.message : undefined,
          variant: "destructive",
        });
      }
      setLoading(false);
      return;
    }
    const supabase = createClient();
    const { data, error } = await supabase
      .from("scans")
      .select("*")
      .eq("user_id", user.id)
      .order("created_at", { ascending: false })
      .limit(500);
    if (error) {
      toast({ title: "Failed to load scan history", description: error.message, variant: "destructive" });
    } else if (data) {
      setScans(data as ScanRecord[]);
    }
    setLoading(false);
  }, [authMode, accessToken, user?.id]);

  React.useEffect(() => {
    loadScans();
  }, [loadScans]);

  const languages = React.useMemo(
    () => Array.from(new Set(scans.map((s) => s.detected_language))).filter(Boolean),
    [scans]
  );

  const filtered = React.useMemo(() => {
    const q = search.trim().toLowerCase();
    return scans
      .filter((s) => (riskFilter === "ALL" ? true : s.risk_level === riskFilter))
      .filter((s) => (typeFilter === "ALL" ? true : s.scan_type === typeFilter))
      .filter((s) => (langFilter === "ALL" ? true : s.detected_language === langFilter))
      .filter((s) => {
        if (!q) return true;
        return (
          (s.message_text || "").toLowerCase().includes(q) ||
          (s.url || "").toLowerCase().includes(q) ||
          (s.scam_category || "").toLowerCase().includes(q) ||
          (s.classification || "").toLowerCase().includes(q)
        );
      })
      .sort((a, b) =>
        sortOrder === "desc"
          ? new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
          : new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
      );
  }, [scans, search, riskFilter, typeFilter, langFilter, sortOrder]);

  const handleDeleteOne = async (id: string) => {
    if (!user?.id) return;
    try {
      if (accessToken) {
        await api.deleteScan(accessToken, id);
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("scans").delete().eq("id", id).eq("user_id", user.id);
        if (error) throw new Error(error.message);
      }
      setScans((prev) => prev.filter((s) => s.id !== id));
      toast({ title: "Scan deleted", variant: "success" });
    } catch (err) {
      toast({
        title: "Could not delete scan",
        description: err instanceof Error ? err.message : "Database error.",
        variant: "destructive",
      });
    }
  };

  const handleClearAll = async () => {
    if (!user?.id) return;
    try {
      if (authMode === "local" && accessToken) {
        await api.deleteAllScans(accessToken);
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("scans").delete().eq("user_id", user.id);
        if (error) throw new Error(error.message);
      }
      setScans([]);
      setClearModalOpen(false);
      toast({ title: "Scan history cleared", variant: "success" });
    } catch (err) {
      toast({
        title: "Could not clear history",
        description: err instanceof Error ? err.message : undefined,
        variant: "destructive",
      });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Scan History</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Private, Row-Level-Security protected log of your analyses ({filtered.length} shown).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={!filtered.length}
            onClick={() => exportScansToCsv(filtered)}
          >
            <Download className="h-4 w-4" />
            Export CSV
          </Button>
          <Button
            variant="destructive"
            size="sm"
            disabled={!scans.length}
            onClick={() => setClearModalOpen(true)}
          >
            <Trash2 className="h-4 w-4" />
            Clear All
          </Button>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4 grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="relative lg:col-span-2">
            <Search className="h-4 w-4 text-muted-foreground absolute left-3 top-3" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search messages, URLs, or categories..."
              className="pl-9"
            />
          </div>
          <Select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)}>
            <option value="ALL">All Risk Levels</option>
            <option value="HIGH RISK">HIGH RISK</option>
            <option value="SUSPICIOUS">SUSPICIOUS</option>
            <option value="LOW RISK">LOW RISK</option>
          </Select>
          <Select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            <option value="ALL">All Scan Types</option>
            <option value="message">Message</option>
            <option value="url">URL</option>
            <option value="combined">Combined</option>
          </Select>
          <div className="flex gap-2">
            <Select value={langFilter} onChange={(e) => setLangFilter(e.target.value)}>
              <option value="ALL">All Langs</option>
              {languages.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </Select>
            <Select value={sortOrder} onChange={(e) => setSortOrder(e.target.value as "desc" | "asc")} className="w-28 shrink-0">
              <option value="desc">Newest</option>
              <option value="asc">Oldest</option>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* List */}
      {loading ? (
        <div className="space-y-3">{[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-20" />)}</div>
      ) : !filtered.length ? (
        <Card>
          <CardContent className="p-10 text-center space-y-3">
            <p className="font-semibold">No matching scans found</p>
            <p className="text-xs text-muted-foreground">
              {scans.length ? "Try clearing your search or filters." : "Run a scan to populate your private history."}
            </p>
            <Button asChild size="sm">
              <Link href="/scanner">Go to Message Scanner</Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {filtered.map((scan) => (
            <Card key={scan.id} className="hover:border-cyan-500/35 transition-colors">
              <CardContent className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <RiskBadge level={scan.risk_level} />
                    <span className="text-xs font-mono text-muted-foreground uppercase">{scan.scan_type}</span>
                    <span className="text-xs text-muted-foreground">· {scan.scam_category}</span>
                    <span className="text-xs text-muted-foreground">· {scan.detected_language}</span>
                  </div>
                  <p className="text-sm font-telugu truncate">
                    {truncate(scan.message_text || scan.url, 110)}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {formatDate(scan.created_at)} · Score {Math.round(scan.risk_score)}/100 · Model {scan.model_version}
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Button asChild variant="outline" size="sm">
                    <Link href={`/history/${scan.id}`}>
                      <Eye className="h-3.5 w-3.5" />
                      Open
                    </Link>
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="text-muted-foreground hover:text-red-400"
                    onClick={() => handleDeleteOne(scan.id)}
                    aria-label="Delete scan"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={clearModalOpen}
        onClose={() => setClearModalOpen(false)}
        title="Delete all scan history?"
        description="This permanently removes every scan record from your account and cannot be undone."
      >
        <div className="flex justify-end gap-2">
          <Button variant="outline" size="sm" onClick={() => setClearModalOpen(false)}>Cancel</Button>
          <Button variant="destructive" size="sm" onClick={handleClearAll}>Delete All</Button>
        </div>
      </Modal>
    </div>
  );
}
