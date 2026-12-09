"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { Target, AlertCircle } from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";
import { Button, Card, Input } from "@/components/ui/primitives";

export default function LoginPage() {
  const router = useRouter();
  const { firebaseConfigured, signInWithGoogle, signInEmail, signUpEmail } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSignUp, setIsSignUp] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleEmailAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (isSignUp) {
        await signUpEmail(email, password);
      } else {
        await signInEmail(email, password);
      }
      router.push("/dashboard");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg-primary p-4">
      <Card className="w-full max-w-md p-7">
        <div className="mb-6 flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-accent-primary to-accent-secondary text-white">
            <Target className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold">MISSION X</h1>
            <p className="text-xs text-text-muted">Autonomous Multi-Agent Workspace</p>
          </div>
        </div>

        {!firebaseConfigured ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-accent-warning/40 bg-accent-warning/10 p-3 text-xs text-accent-warning">
              Firebase client keys are not configured in <code>frontend/.env.local</code>.
              Running in Local Commander Dev Mode.
            </div>
            <Button className="w-full" onClick={() => router.push("/dashboard")}>
              Continue to Local Workspace
            </Button>
          </div>
        ) : (
          <>
            {error && (
              <div className="mb-4 flex items-center gap-2 rounded-xl border border-accent-danger/40 bg-accent-danger/10 p-3 text-xs text-accent-danger">
                <AlertCircle className="h-4 w-4 shrink-0" />
                {error}
              </div>
            )}

            <form onSubmit={handleEmailAuth} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-text-muted">Email</label>
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="commander@domain.com"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-text-muted">Password</label>
                <Input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                />
              </div>
              <Button type="submit" className="w-full" disabled={busy}>
                {isSignUp ? "Create Account" : "Sign In"}
              </Button>
            </form>

            <div className="my-4 flex items-center gap-2 text-xs text-text-muted">
              <div className="h-px flex-1 bg-border-subtle" />
              <span>or</span>
              <div className="h-px flex-1 bg-border-subtle" />
            </div>

            <Button
              variant="outline"
              className="w-full"
              disabled={busy}
              onClick={async () => {
                setError(null);
                setBusy(true);
                try {
                  await signInWithGoogle();
                  router.push("/dashboard");
                } catch (err: unknown) {
                  setError(err instanceof Error ? err.message : "Google sign-in failed");
                } finally {
                  setBusy(false);
                }
              }}
            >
              Continue with Google
            </Button>

            <button
              type="button"
              onClick={() => setIsSignUp(!isSignUp)}
              className="mt-4 w-full text-center text-xs text-text-muted hover:text-text-main"
            >
              {isSignUp ? "Already have an account? Sign in" : "Need an account? Create one"}
            </button>
          </>
        )}
      </Card>
    </div>
  );
}

