"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  CalendarCheck,
  FileDown,
  ListChecks,
  Moon,
  Sun,
  Target,
} from "lucide-react";
import { Button, Card } from "@/components/ui/primitives";
import { useTheme } from "@/components/theme/ThemeProvider";

export default function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  return (
    <div className="flex min-h-screen flex-col bg-bg-primary text-text-main">
      {/* Clean Header */}
      <header className="sticky top-0 z-40 border-b border-border-subtle bg-bg-primary/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-accent-primary to-accent-secondary text-white">
              <Target className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">MISSION X</span>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            <Button
              variant="ghost"
              size="sm"
              aria-label="Toggle theme"
              onClick={toggleTheme}
            >
              {theme === "dark" ? (
                <Sun className="h-4 w-4 text-accent-warning" />
              ) : (
                <Moon className="h-4 w-4 text-accent-primary" />
              )}
            </Button>
            <Link href="/dashboard">
              <Button variant="ghost" size="sm">
                Dashboard
              </Button>
            </Link>
            <Link href="/missions/new">
              <Button size="sm">
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Clean Hero */}
      <main className="relative flex flex-1 flex-col items-center justify-center overflow-hidden px-4 py-20 sm:px-6">
        <div className="pointer-events-none absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_top,_rgba(139,92,246,0.14),_transparent_60%)]" />

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="mx-auto max-w-3xl text-center"
        >
          <h1 className="text-4xl font-extrabold tracking-tight sm:text-6xl">
            Plan Your Event in{" "}
            <span className="bg-gradient-to-r from-accent-primary to-accent-secondary bg-clip-text text-transparent">
              One Prompt.
            </span>
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-base text-text-muted sm:text-lg">
            Describe your event or goal once — get a complete step-by-step action plan,
            schedule, checklist, and a clean downloadable PDF.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link href="/missions/new">
              <Button size="lg">
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link href="/dashboard">
              <Button size="lg" variant="outline">
                Open Dashboard
              </Button>
            </Link>
          </div>
        </motion.div>

        {/* Minimal 3-Card Highlights */}
        <div className="mx-auto mt-16 grid w-full max-w-4xl gap-4 sm:grid-cols-3">
          <Card className="p-5">
            <ListChecks className="mb-3 h-5 w-5 text-accent-primary" />
            <h2 className="text-sm font-semibold">Clear Requirements</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-text-muted">
              Every task, dependency, and preparation checklist organized automatically.
            </p>
          </Card>
          <Card className="p-5">
            <CalendarCheck className="mb-3 h-5 w-5 text-accent-secondary" />
            <h2 className="text-sm font-semibold">Event Schedule &amp; Flow</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-text-muted">
              Day-by-day timelines, registration drafts, and end-to-end event flow.
            </p>
          </Card>
          <Card className="p-5">
            <FileDown className="mb-3 h-5 w-5 text-accent-success" />
            <h2 className="text-sm font-semibold">Ready-to-Share PDF</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-text-muted">
              Export your complete event plan and summary as a clean PDF in one click.
            </p>
          </Card>
        </div>
      </main>
    </div>
  );
}
