"use client";

import * as React from "react";
import type { Session, User } from "@supabase/supabase-js";
import { createClient, isSupabaseBrowserConfigured } from "@/lib/supabase/client";
import { api } from "@/lib/api";
import type { LanguageOption, Profile } from "@/types";

const LOCAL_TOKEN_KEY = "scamshield_local_token";

export interface AuthUserLite {
  id: string;
  email?: string | null;
  created_at?: string;
}

interface AuthContextValue {
  user: AuthUserLite | null;
  session: Session | null;
  profile: Profile | null;
  accessToken: string | null;
  loading: boolean;
  authMode: "supabase" | "local";
  supabaseConfigured: boolean;
  refreshProfile: () => Promise<void>;
  signInLocal: (email: string, password: string) => Promise<void>;
  registerLocal: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: LanguageOption;
    age_range?: string | null;
    occupation_category?: string | null;
  }) => Promise<void>;
  signOut: () => Promise<void>;
  latestScanContext: Record<string, unknown> | null;
  setLatestScanContext: (ctx: Record<string, unknown> | null) => void;
}

const AuthContext = React.createContext<AuthContextValue>({
  user: null,
  session: null,
  profile: null,
  accessToken: null,
  loading: true,
  authMode: "local",
  supabaseConfigured: false,
  refreshProfile: async () => {},
  signInLocal: async () => {},
  registerLocal: async () => {},
  signOut: async () => {},
  latestScanContext: null,
  setLatestScanContext: () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const configured = React.useMemo(() => isSupabaseBrowserConfigured(), []);
  const authMode: "supabase" | "local" = configured ? "supabase" : "local";
  const supabase = React.useMemo(() => createClient(), []);

  const [user, setUser] = React.useState<AuthUserLite | null>(null);
  const [session, setSession] = React.useState<Session | null>(null);
  const [localToken, setLocalToken] = React.useState<string | null>(null);
  const [profile, setProfile] = React.useState<Profile | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [latestScanContext, setLatestScanContext] = React.useState<Record<string, unknown> | null>(
    null
  );

  const loadSupabaseProfile = React.useCallback(
    async (authUser: User) => {
      if (!configured) return;
      const { data, error } = await supabase
        .from("profiles")
        .select("*")
        .eq("id", authUser.id)
        .single();
      if (!error && data) {
        setProfile({ ...(data as Profile), email: authUser.email ?? null });
        return;
      }
      if (error?.code === "PGRST116") {
        const meta = authUser.user_metadata || {};
        const { data: created } = await supabase
          .from("profiles")
          .insert({
            id: authUser.id,
            full_name: meta.full_name || authUser.email?.split("@")[0] || "User",
            preferred_language: meta.preferred_language || "auto",
          })
          .select("*")
          .single();
        if (created) {
          setProfile({ ...(created as Profile), email: authUser.email ?? null });
        }
      }
    },
    [configured, supabase]
  );

  const refreshProfile = React.useCallback(async () => {
    if (authMode === "local") {
      if (!localToken) return;
      try {
        const p = await api.getProfile(localToken);
        setProfile(p);
      } catch {
        // ignore transient refresh failure
      }
      return;
    }
    if (session?.user) {
      await loadSupabaseProfile(session.user);
    }
  }, [authMode, localToken, session, loadSupabaseProfile]);

  React.useEffect(() => {
    let mounted = true;

    if (authMode === "local") {
      const saved =
        typeof window !== "undefined" ? window.localStorage.getItem(LOCAL_TOKEN_KEY) : null;
      if (!saved) {
        setLoading(false);
        return;
      }
      api
        .authMe(saved)
        .then((res) => {
          if (!mounted) return;
          setLocalToken(saved);
          setUser(res.user);
          setProfile(res.profile);
        })
        .catch(() => {
          if (typeof window !== "undefined") {
            window.localStorage.removeItem(LOCAL_TOKEN_KEY);
          }
        })
        .finally(() => {
          if (mounted) setLoading(false);
        });
      return () => {
        mounted = false;
      };
    }

    supabase.auth.getSession().then(({ data }) => {
      if (!mounted) return;
      setSession(data.session);
      setUser(
        data.session?.user
          ? {
              id: data.session.user.id,
              email: data.session.user.email,
              created_at: data.session.user.created_at,
            }
          : null
      );
      if (data.session?.user) {
        loadSupabaseProfile(data.session.user).finally(() => {
          if (mounted) setLoading(false);
        });
      } else {
        setLoading(false);
      }
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession);
      setUser(
        nextSession?.user
          ? {
              id: nextSession.user.id,
              email: nextSession.user.email,
              created_at: nextSession.user.created_at,
            }
          : null
      );
      if (nextSession?.user) {
        loadSupabaseProfile(nextSession.user);
      } else {
        setProfile(null);
      }
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [authMode, supabase, loadSupabaseProfile]);

  const signInLocal = React.useCallback(async (email: string, password: string) => {
    const res = await api.authLogin({ email, password });
    window.localStorage.setItem(LOCAL_TOKEN_KEY, res.access_token);
    setLocalToken(res.access_token);
    setUser(res.user);
    setProfile(res.profile);
  }, []);

  const registerLocal = React.useCallback(
    async (payload: {
      full_name: string;
      email: string;
      password: string;
      preferred_language: LanguageOption;
      age_range?: string | null;
      occupation_category?: string | null;
    }) => {
      const res = await api.authRegister(payload);
      window.localStorage.setItem(LOCAL_TOKEN_KEY, res.access_token);
      setLocalToken(res.access_token);
      setUser(res.user);
      setProfile(res.profile);
    },
    []
  );

  const signOut = React.useCallback(async () => {
    if (authMode === "local") {
      if (localToken) {
        try {
          await api.authLogout(localToken);
        } catch {
          // ignore logout network error
        }
      }
      if (typeof window !== "undefined") {
        window.localStorage.removeItem(LOCAL_TOKEN_KEY);
      }
      setLocalToken(null);
    } else {
      await supabase.auth.signOut();
      setSession(null);
    }
    setUser(null);
    setProfile(null);
    setLatestScanContext(null);
  }, [authMode, localToken, supabase]);

  return (
    <AuthContext.Provider
      value={{
        user,
        session,
        profile,
        accessToken: authMode === "local" ? localToken : session?.access_token ?? null,
        loading,
        authMode,
        supabaseConfigured: configured,
        refreshProfile,
        signInLocal,
        registerLocal,
        signOut,
        latestScanContext,
        setLatestScanContext,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return React.useContext(AuthContext);
}
