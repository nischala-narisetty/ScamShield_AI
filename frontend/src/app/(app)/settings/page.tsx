"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useTheme } from "next-themes";
import { Download, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { Modal, Select } from "@/components/ui/misc";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { exportScansToCsv } from "@/lib/export";
import { toast } from "@/hooks/use-toast";
import type { Profile, ScanRecord } from "@/types";

export default function SettingsPage() {
  const router = useRouter();
  const { theme, setTheme } = useTheme();
  const { user, profile, accessToken, authMode, refreshProfile, signOut } = useAuth();
  const [storeRaw, setStoreRaw] = React.useState(true);
  const [emailNotif, setEmailNotif] = React.useState(true);
  const [safetyAlerts, setSafetyAlerts] = React.useState(true);
  const [clearOpen, setClearOpen] = React.useState(false);
  const [deleteOpen, setDeleteOpen] = React.useState(false);

  React.useEffect(() => {
    if (profile) {
      setStoreRaw(profile.store_raw_messages);
      setEmailNotif(profile.email_notifications);
      setSafetyAlerts(profile.safety_alerts);
    }
  }, [profile]);

  const updatePref = async (field: keyof Profile, value: boolean | string) => {
    if (!user?.id) {
      toast({ title: "Sign in to save preferences", variant: "destructive" });
      return;
    }
    try {
      if (authMode === "local" && accessToken) {
        await api.updateProfile(accessToken, { [field]: value } as Partial<Profile>);
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("profiles").update({ [field]: value }).eq("id", user.id);
        if (error) throw new Error(error.message);
      }
      await refreshProfile();
      toast({ title: "Setting saved", variant: "success" });
    } catch (err) {
      toast({
        title: "Could not save setting",
        description: err instanceof Error ? err.message : undefined,
        variant: "destructive",
      });
    }
  };

  const handleExport = async () => {
    if (!user?.id) {
      toast({ title: "Sign in to export scan history" });
      return;
    }
    try {
      let rows: ScanRecord[] = [];
      if (authMode === "local" && accessToken) {
        const res = await api.getHistory(accessToken);
        rows = res.scans || [];
      } else {
        const supabase = createClient();
        const { data, error } = await supabase
          .from("scans")
          .select("*")
          .eq("user_id", user.id)
          .order("created_at", { ascending: false });
        if (error) throw new Error(error.message);
        rows = (data as ScanRecord[]) || [];
      }
      if (!rows.length) {
        toast({ title: "No scan history to export" });
        return;
      }
      exportScansToCsv(rows);
      toast({ title: "CSV exported", variant: "success" });
    } catch (err) {
      toast({ title: "Export failed", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  };

  const handleClearHistory = async () => {
    if (!user?.id) return;
    try {
      if (authMode === "local" && accessToken) {
        await api.deleteAllScans(accessToken);
      } else {
        const supabase = createClient();
        const { error } = await supabase.from("scans").delete().eq("user_id", user.id);
        if (error) throw new Error(error.message);
      }
      setClearOpen(false);
      toast({ title: "All scan history deleted", variant: "success" });
    } catch (err) {
      toast({ title: "Could not delete history", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  };

  const handleDeleteAccount = async () => {
    if (!accessToken) {
      toast({ title: "Sign in required", variant: "destructive" });
      return;
    }
    try {
      await api.deleteAccount(accessToken);
      await signOut();
      setDeleteOpen(false);
      toast({ title: "Account deleted", variant: "success" });
      router.push("/");
    } catch (err) {
      toast({
        title: "Account deletion unavailable",
        description: err instanceof Error ? err.message : "Backend admin configuration is required for permanent account deletion.",
        variant: "destructive",
      });
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Settings &amp; Privacy</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Control how ScamShield AI displays themes, sends notifications, and retains your scan history.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Appearance</CardTitle>
          <CardDescription className="text-xs">Choose your preferred interface theme</CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between gap-4">
          <span className="text-sm">Color theme</span>
          <Select
            value={theme || "dark"}
            onChange={(e) => {
              setTheme(e.target.value);
              if (user) updatePref("theme", e.target.value);
            }}
            className="w-40"
          >
            <option value="dark">Dark (Default)</option>
            <option value="light">Light</option>
            <option value="system">System</option>
          </Select>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Privacy Controls</CardTitle>
          <CardDescription className="text-xs">
            Your private scan history is never used for ML training without explicit consent.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium">Store raw message text in history</p>
              <p className="text-xs text-muted-foreground">
                When turned off, only risk scores, categories, tactics, and explanations are saved.
              </p>
            </div>
            <Switch
              checked={storeRaw}
              onCheckedChange={(v) => {
                setStoreRaw(v);
                updatePref("store_raw_messages", v);
              }}
            />
          </div>
          <div className="flex items-center justify-between gap-4 border-t border-border/60 pt-4">
            <div>
              <p className="text-sm font-medium">Email safety updates</p>
              <p className="text-xs text-muted-foreground">Receive optional security digests.</p>
            </div>
            <Switch
              checked={emailNotif}
              onCheckedChange={(v) => {
                setEmailNotif(v);
                updatePref("email_notifications", v);
              }}
            />
          </div>
          <div className="flex items-center justify-between gap-4 border-t border-border/60 pt-4">
            <div>
              <p className="text-sm font-medium">High-risk alert banners</p>
              <p className="text-xs text-muted-foreground">Show prominent warnings on high-risk scans.</p>
            </div>
            <Switch
              checked={safetyAlerts}
              onCheckedChange={(v) => {
                setSafetyAlerts(v);
                updatePref("safety_alerts", v);
              }}
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Data Export &amp; Danger Zone</CardTitle>
          <CardDescription className="text-xs">Download or permanently erase your personal data</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button variant="outline" size="sm" onClick={handleExport}>
            <Download className="h-4 w-4" />
            Export History (CSV)
          </Button>
          <Button variant="outline" size="sm" className="text-amber-500 border-amber-500/30" onClick={() => setClearOpen(true)}>
            <Trash2 className="h-4 w-4" />
            Delete Scan History
          </Button>
          <Button variant="destructive" size="sm" onClick={() => setDeleteOpen(true)}>
            <Trash2 className="h-4 w-4" />
            Delete Account
          </Button>
        </CardContent>
      </Card>

      <Modal
        open={clearOpen}
        onClose={() => setClearOpen(false)}
        title="Delete all scan history?"
        description="This permanently deletes all saved scans from your account."
      >
        <div className="flex justify-end gap-2">
          <Button variant="outline" size="sm" onClick={() => setClearOpen(false)}>Cancel</Button>
          <Button variant="destructive" size="sm" onClick={handleClearHistory}>Delete History</Button>
        </div>
      </Modal>

      <Modal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="Permanently delete your account?"
        description="Your profile, scans, saved reports, and chat history will be permanently removed. This action cannot be undone."
      >
        <div className="flex justify-end gap-2">
          <Button variant="outline" size="sm" onClick={() => setDeleteOpen(false)}>Cancel</Button>
          <Button variant="destructive" size="sm" onClick={handleDeleteAccount}>Confirm Delete</Button>
        </div>
      </Modal>
    </div>
  );
}
