"use client";

import * as React from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Select } from "@/components/ui/misc";
import { useAuth } from "@/hooks/use-auth";
import { api } from "@/lib/api";
import { createClient } from "@/lib/supabase/client";
import { AGE_RANGES, LANGUAGE_OPTIONS, OCCUPATIONS } from "@/lib/constants";
import { profileSchema } from "@/lib/validation";
import { formatDate, getInitials } from "@/lib/utils";
import { toast } from "@/hooks/use-toast";

type ProfileForm = z.infer<typeof profileSchema>;

export default function ProfilePage() {
  const { user, profile, authMode, accessToken, refreshProfile } = useAuth();
  const [saving, setSaving] = React.useState(false);
  const [stats, setStats] = React.useState({ total: 0, scams: 0, links: 0, reports: 0 });

  const { register, handleSubmit, reset, formState: { errors } } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: profile?.full_name || "",
      preferred_language: profile?.preferred_language || "auto",
      age_range: profile?.age_range || "",
      occupation_category: profile?.occupation_category || "",
      avatar_url: profile?.avatar_url || "",
    },
  });

  React.useEffect(() => {
    if (profile) {
      reset({
        full_name: profile.full_name || "",
        preferred_language: profile.preferred_language || "auto",
        age_range: profile.age_range || "",
        occupation_category: profile.occupation_category || "",
        avatar_url: profile.avatar_url || "",
      });
    }
  }, [profile, reset]);

  React.useEffect(() => {
    if (!user?.id) return;
    if (authMode === "local") {
      if (!accessToken) return;
      Promise.all([api.getHistory(accessToken), api.getSavedReports(accessToken)])
        .then(([scansRes, repRes]) => {
          const rows = scansRes.scans || [];
          setStats({
            total: rows.length,
            scams: rows.filter((r) => r.risk_level !== "LOW RISK").length,
            links: rows.filter((r) => r.scan_type === "url" || r.scan_type === "combined").length,
            reports: repRes.count || 0,
          });
        })
        .catch(() => {});
      return;
    }
    const supabase = createClient();
    Promise.all([
      supabase.from("scans").select("scan_type, risk_level").eq("user_id", user.id),
      supabase.from("saved_reports").select("id", { count: "exact", head: true }).eq("user_id", user.id),
    ]).then(([scansRes, repRes]) => {
      if (scansRes.error || repRes.error) {
        toast({
          title: "Could not load profile statistics",
          description: scansRes.error?.message || repRes.error?.message,
          variant: "destructive",
        });
        return;
      }
      const rows = scansRes.data || [];
      setStats({
        total: rows.length,
        scams: rows.filter((r) => r.risk_level !== "LOW RISK").length,
        links: rows.filter((r) => r.scan_type === "url" || r.scan_type === "combined").length,
        reports: repRes.count || 0,
      });
    });
  }, [authMode, accessToken, user?.id]);

  const onSubmit = async (values: ProfileForm) => {
    if (!user?.id) {
      toast({ title: "Sign in required", description: "Sign in to save profile changes.", variant: "destructive" });
      return;
    }
    setSaving(true);
    try {
      if (authMode === "local" && accessToken) {
        await api.updateProfile(accessToken, {
          full_name: values.full_name,
          preferred_language: values.preferred_language,
          age_range: values.age_range || null,
          occupation_category: values.occupation_category || null,
          avatar_url: values.avatar_url || null,
        });
      } else {
        const supabase = createClient();
        const { error } = await supabase
          .from("profiles")
          .update({
            full_name: values.full_name,
            preferred_language: values.preferred_language,
            age_range: values.age_range || null,
            occupation_category: values.occupation_category || null,
            avatar_url: values.avatar_url || null,
          })
          .eq("id", user.id);
        if (error) throw new Error(error.message);
      }
      await refreshProfile();
      toast({ title: "Profile updated", variant: "success" });
    } catch (err) {
      toast({
        title: "Update failed",
        description: err instanceof Error ? err.message : undefined,
        variant: "destructive",
      });
    } finally {
      setSaving(false);
    }
  };

  const displayName = profile?.full_name || user?.email?.split("@")[0] || "User";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">My Profile</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Manage your non-sensitive preferences. Your data is strictly isolated to your account.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="glass-panel">
          <CardContent className="p-6 flex flex-col items-center text-center space-y-4">
            {profile?.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={profile.avatar_url}
                alt={displayName}
                className="h-20 w-20 rounded-full object-cover border-2 border-cyan-400/50"
              />
            ) : (
              <div className="h-20 w-20 rounded-full bg-gradient-to-br from-cyan-500 to-indigo-500 flex items-center justify-center text-2xl font-bold text-slate-950">
                {getInitials(displayName)}
              </div>
            )}
            <div>
              <h2 className="text-lg font-bold">{displayName}</h2>
              <p className="text-xs text-muted-foreground">{user?.email || "Not signed in"}</p>
              <p className="text-[11px] text-muted-foreground mt-1">
                Member since {formatDate(profile?.created_at || user?.created_at)}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-3 w-full pt-2">
              {[
                { label: "Total Scans", value: stats.total },
                { label: "Risky Found", value: stats.scams },
                { label: "Links Checked", value: stats.links },
                { label: "Saved Reports", value: stats.reports },
              ].map((s) => (
                <div key={s.label} className="rounded-xl bg-secondary/40 p-3">
                  <p className="text-xl font-bold tabular-nums">{s.value}</p>
                  <p className="text-[10px] text-muted-foreground">{s.label}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Edit Profile Details</CardTitle>
            <CardDescription className="text-xs">
              We never collect bank account numbers, OTPs, passwords, or Aadhaar details.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label htmlFor="p-name">Display name</Label>
                  <Input id="p-name" {...register("full_name")} />
                  {errors.full_name && <p className="text-xs text-red-400">{errors.full_name.message}</p>}
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="p-lang">Preferred language</Label>
                  <Select id="p-lang" {...register("preferred_language")}>
                    {LANGUAGE_OPTIONS.map((o) => (
                      <option key={o.value} value={o.value}>{o.label}</option>
                    ))}
                  </Select>
                </div>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="p-avatar">Profile image URL (optional)</Label>
                <Input id="p-avatar" placeholder="https://..." {...register("avatar_url")} />
                {errors.avatar_url && <p className="text-xs text-red-400">{errors.avatar_url.message}</p>}
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label htmlFor="p-age">Age range (optional)</Label>
                  <Select id="p-age" {...register("age_range")}>
                    <option value="">Prefer not to say</option>
                    {AGE_RANGES.map((r) => <option key={r} value={r}>{r}</option>)}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="p-occ">Occupation category (optional)</Label>
                  <Select id="p-occ" {...register("occupation_category")}>
                    <option value="">Prefer not to say</option>
                    {OCCUPATIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </Select>
                </div>
              </div>
              <Button type="submit" disabled={saving || !user}>
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
                Save Changes
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
