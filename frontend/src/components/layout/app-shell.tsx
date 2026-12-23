"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bookmark,
  History,
  LayoutDashboard,
  Link2,
  LogOut,
  Menu,
  MessageSquareText,
  ScanSearch,
  Settings,
  ShieldAlert,
  User,
  X,
} from "lucide-react";
import { cn, getInitials } from "@/lib/utils";
import { BrandLogo } from "@/components/layout/brand-logo";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/scanner", label: "Message Scanner", icon: ScanSearch },
  { href: "/link-analyzer", label: "Link Analyzer", icon: Link2 },
  { href: "/ask-before-click", label: "Ask Before You Click", icon: ShieldAlert },
  { href: "/assistant", label: "Cyber Safety Assistant", icon: MessageSquareText },
  { href: "/intelligence", label: "Threat Intelligence", icon: BarChart3 },
  { href: "/history", label: "Scan History", icon: History },
  { href: "/reports", label: "Saved Reports", icon: Bookmark },
  { href: "/profile", label: "My Profile", icon: User },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, profile, signOut, authMode } = useAuth();
  const [mobileOpen, setMobileOpen] = React.useState(false);

  const displayName = profile?.full_name || user?.email?.split("@")[0] || "Guest";

  const handleLogout = async () => {
    await signOut();
    router.push("/login");
  };

  const renderLinks = (onNavigate?: () => void) => (
    <nav className="flex flex-col gap-1 px-3 py-4">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        const active = pathname === item.href || pathname.startsWith(item.href + "/");
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            className={cn(
              "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all",
              active
                ? "bg-gradient-to-r from-cyan-500/15 to-teal-500/10 text-cyan-600 dark:text-cyan-300 border border-cyan-500/25"
                : "text-muted-foreground hover:bg-secondary/70 hover:text-foreground border border-transparent"
            )}
          >
            <Icon className={cn("h-4 w-4 shrink-0", active && "text-cyan-400")} />
            <span className="truncate">{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen flex bg-background bg-mesh-dark">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-border/70 bg-card/65 backdrop-blur-xl z-30">
        <div className="h-16 flex items-center px-5 border-b border-border/70">
          <Link href="/" className="hover:opacity-90 transition-opacity">
            <BrandLogo />
          </Link>
        </div>
        <div className="flex-1 overflow-y-auto">{renderLinks()}</div>
        <div className="p-3 border-t border-border/70">
          <div className="flex items-center gap-3 rounded-xl bg-secondary/40 p-2.5 mb-2">
            <div className="h-9 w-9 rounded-full bg-gradient-to-br from-cyan-500 to-indigo-500 flex items-center justify-center text-xs font-bold text-slate-950 shrink-0">
              {getInitials(displayName)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold truncate">{displayName}</p>
              <p className="text-xs text-muted-foreground truncate">
                {user?.email || "Not signed in"}
              </p>
            </div>
          </div>
          {user ? (
            <Button
              variant="ghost"
              size="sm"
              className="w-full justify-start text-muted-foreground hover:text-red-400"
              onClick={handleLogout}
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </Button>
          ) : (
            <Button asChild size="sm" className="w-full">
              <Link href="/login">Sign in</Link>
            </Button>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/65 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] flex flex-col bg-card border-r border-border shadow-2xl">
            <div className="h-16 flex items-center justify-between px-4 border-b border-border/70">
              <Link href="/" onClick={() => setMobileOpen(false)}>
                <BrandLogo />
              </Link>
              <Button variant="ghost" size="icon" onClick={() => setMobileOpen(false)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <div className="flex-1 overflow-y-auto">{renderLinks(() => setMobileOpen(false))}</div>
            {user && (
              <div className="p-3 border-t border-border/70">
                <Button
                  variant="ghost"
                  size="sm"
                  className="w-full justify-start text-red-400"
                  onClick={handleLogout}
                >
                  <LogOut className="h-4 w-4" />
                  Sign out
                </Button>
              </div>
            )}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col lg:pl-64 min-w-0">
        <header className="sticky top-0 z-20 h-16 flex items-center justify-between gap-4 border-b border-border/70 bg-background/80 backdrop-blur-xl px-4 sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </Button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-muted-foreground">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              {authMode === "local"
                ? "Local SQLite DB · Telugu & Code-Mixed AI"
                : "Supabase Cloud · Telugu & Code-Mixed AI"}
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <ThemeToggle />
            <Button asChild size="sm" variant="outline" className="hidden sm:inline-flex">
              <Link href="/scanner">
                <ScanSearch className="h-4 w-4" />
                Quick Scan
              </Link>
            </Button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
          {children}
        </main>
      </div>
    </div>
  );
}
