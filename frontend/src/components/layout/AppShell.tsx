"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Plus,
  Rocket,
  Settings,
  Sun,
  Target,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/components/auth/AuthProvider";
import { useTheme } from "@/components/theme/ThemeProvider";
import { Badge, Button } from "@/components/ui/primitives";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/missions/new", label: "New Mission", icon: Plus },
  { href: "/activity", label: "Activity Center", icon: Activity },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, firebaseConfigured, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg-primary">
        <div className="flex flex-col items-center gap-3">
          <div className="h-10 w-10 animate-spin rounded-full border-2 border-accent-primary border-t-transparent" />
          <p className="text-sm text-text-muted">Initializing MISSION X...</p>
        </div>
      </div>
    );
  }

  if (firebaseConfigured && !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg-primary p-6">
        <div className="max-w-md rounded-2xl border border-border-subtle bg-bg-card p-8 text-center">
          <Rocket className="mx-auto mb-4 h-10 w-10 text-accent-primary" />
          <h2 className="text-xl font-semibold">Authentication Required</h2>
          <p className="mt-2 text-sm text-text-muted">
            Sign in with your Firebase account to access your autonomous missions and deliverables.
          </p>
          <Button className="mt-6 w-full" onClick={() => router.push("/login")}>
            Go to Sign In
          </Button>
        </div>
      </div>
    );
  }

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <Link href="/" className="mb-8 flex items-center gap-2.5 px-2 py-1">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-accent-primary to-accent-secondary text-white shadow-md shadow-accent-primary/25">
            <Target className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-bold tracking-tight">MISSION X</span>
            <span className="block text-[10px] font-medium uppercase tracking-widest text-accent-secondary">
              ADK Orchestrator
            </span>
          </div>
        </Link>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              pathname === item.href ||
              (item.href !== "/dashboard" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                  active
                    ? "bg-accent-primary/15 text-accent-primary border border-accent-primary/25"
                    : "text-text-muted hover:bg-bg-elevated/60 hover:text-text-main"
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="space-y-3 border-t border-border-subtle pt-4">
        <Button
          variant="outline"
          size="sm"
          className="w-full justify-between"
          onClick={toggleTheme}
        >
          <span>{theme === "dark" ? "Dark Mode" : "Light Mode"}</span>
          {theme === "dark" ? <Sun className="h-4 w-4 text-accent-warning" /> : <Moon className="h-4 w-4 text-accent-primary" />}
        </Button>

        <div className="rounded-xl border border-border-subtle bg-bg-secondary p-3">
          <div className="flex items-center justify-between">
            <span className="truncate text-xs font-medium text-text-main">
              {user?.displayName || "Commander"}
            </span>
            <Badge variant={user?.isDevUser ? "warning" : "success"}>
              {user?.isDevUser ? "Local Dev" : "Verified"}
            </Badge>
          </div>
          <p className="mt-1 truncate text-[11px] text-text-muted">{user?.email}</p>
        </div>

        {firebaseConfigured && user && !user.isDevUser && (
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start"
            onClick={async () => {
              await signOut();
              router.push("/login");
            }}
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </Button>
        )}
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-bg-primary text-text-main">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-border-subtle bg-bg-secondary/60 lg:block">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64 border-r border-border-subtle bg-bg-secondary">
            <button
              aria-label="Close navigation"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-text-muted hover:bg-bg-elevated"
            >
              <X className="h-5 w-5" />
            </button>
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-border-subtle bg-bg-primary/85 px-4 py-3 backdrop-blur-md lg:hidden">
          <button
            aria-label="Open navigation"
            onClick={() => setMobileOpen(true)}
            className="rounded-lg p-2 text-text-muted hover:bg-bg-elevated"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="font-bold tracking-tight">MISSION X</span>
          <Link href="/missions/new">
            <Button size="sm">
              <Plus className="h-4 w-4" />
              New
            </Button>
          </Link>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}

