"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { LogOut, Moon, Sun } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/auth/AuthProvider";
import { useTheme } from "@/components/theme/ThemeProvider";
import { Button, Card } from "@/components/ui/primitives";

export default function SettingsPage() {
  const router = useRouter();
  const { user, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const handleSignOut = async () => {
    await signOut();
    router.push("/login");
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
          <p className="mt-1 text-sm text-text-muted">
            Manage interface appearance and account details.
          </p>
        </div>

        <Card className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold">Interface Theme</h2>
            <p className="text-xs text-text-muted">
              Switch between MISSION X Dark Mode and Light Mode.
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={toggleTheme}>
            {theme === "dark" ? (
              <>
                <Sun className="h-4 w-4 text-accent-warning" />
                Switch to Light
              </>
            ) : (
              <>
                <Moon className="h-4 w-4 text-accent-primary" />
                Switch to Dark
              </>
            )}
          </Button>
        </Card>

        <Card className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1 text-xs">
            <h2 className="text-sm font-semibold">Active Account</h2>
            <p className="text-text-muted">UID: {user?.uid}</p>
            <p className="text-text-muted">Email: {user?.email}</p>
          </div>
          <Button variant="outline" size="sm" onClick={handleSignOut}>
            <LogOut className="h-4 w-4" />
            Sign Out
          </Button>
        </Card>
      </div>
    </AppShell>
  );
}
