"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Database, Loader2, ShieldCheck } from "lucide-react";
import { BrandLogo } from "@/components/layout/brand-logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Select } from "@/components/ui/misc";
import { createClient } from "@/lib/supabase/client";
import { AGE_RANGES, LANGUAGE_OPTIONS, OCCUPATIONS } from "@/lib/constants";
import { registerSchema } from "@/lib/validation";
import { useAuth } from "@/hooks/use-auth";
import { toast } from "@/hooks/use-toast";

type RegisterForm = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const router = useRouter();
  const { authMode, registerLocal } = useAuth();
  const [submitting, setSubmitting] = React.useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { preferred_language: "auto" },
  });

  const onSubmit = async (values: RegisterForm) => {
    setSubmitting(true);
    try {
      if (authMode === "local") {
        await registerLocal({
          full_name: values.full_name,
          email: values.email,
          password: values.password,
          preferred_language: values.preferred_language,
          age_range: values.age_range || null,
          occupation_category: values.occupation_category || null,
        });
        toast({
          title: "Account created!",
          description: "Saved locally in SQLite. Welcome to ScamShield AI.",
          variant: "success",
        });
        router.push("/dashboard");
        router.refresh();
        return;
      }

      const supabase = createClient();
      const { data, error } = await supabase.auth.signUp({
        email: values.email,
        password: values.password,
        options: {
          emailRedirectTo: `${window.location.origin}/auth/callback?next=/dashboard`,
          data: {
            full_name: values.full_name,
            preferred_language: values.preferred_language,
            age_range: values.age_range || null,
            occupation_category: values.occupation_category || null,
          },
        },
      });
      if (error) {
        toast({ title: "Registration failed", description: error.message, variant: "destructive" });
        return;
      }
      if (data.session) {
        toast({ title: "Account created!", description: "Welcome to ScamShield AI.", variant: "success" });
        router.push("/dashboard");
        router.refresh();
      } else {
        toast({
          title: "Verify your email",
          description: "Check your inbox for a confirmation link before signing in.",
          variant: "success",
        });
        router.push("/login");
      }
    } catch (err) {
      toast({
        title: "Registration failed",
        description: err instanceof Error ? err.message : "Could not create account.",
        variant: "destructive",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 py-10 bg-background bg-mesh-dark">
      <div className="w-full max-w-lg space-y-5">
        <div className="flex flex-col items-center gap-2">
          <Link href="/">
            <BrandLogo />
          </Link>
          {authMode === "local" && (
            <Badge variant="safe" className="gap-1.5 text-[11px]">
              <Database className="h-3 w-3" />
              Local SQLite Mode — No Supabase Required
            </Badge>
          )}
        </div>

        <Card className="glass-panel">
          <CardHeader>
            <CardTitle className="text-2xl">Create your account</CardTitle>
            <CardDescription>
              We only collect minimal preferences — never bank details, OTPs, or Aadhaar numbers.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="full_name">Full name</Label>
                <Input id="full_name" placeholder="Ravi Kumar" {...register("full_name")} />
                {errors.full_name && <p className="text-xs text-red-400">{errors.full_name.message}</p>}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" placeholder="you@example.com" {...register("email")} />
                {errors.email && <p className="text-xs text-red-400">{errors.email.message}</p>}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="password">Password</Label>
                <Input id="password" type="password" placeholder="Min 8 chars, letters & numbers" {...register("password")} />
                {errors.password && <p className="text-xs text-red-400">{errors.password.message}</p>}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="preferred_language">Preferred language</Label>
                <Select id="preferred_language" {...register("preferred_language")}>
                  {LANGUAGE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label htmlFor="age_range">Age range (optional)</Label>
                  <Select id="age_range" {...register("age_range")}>
                    <option value="">Prefer not to say</option>
                    {AGE_RANGES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="occupation_category">Occupation (optional)</Label>
                  <Select id="occupation_category" {...register("occupation_category")}>
                    <option value="">Prefer not to say</option>
                    {OCCUPATIONS.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
                Create free account
              </Button>
            </form>
            <p className="mt-5 text-center text-sm text-muted-foreground">
              Already have an account?{" "}
              <Link href="/login" className="text-cyan-400 font-medium hover:underline">
                Sign in
              </Link>
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
