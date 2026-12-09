"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import {
  onAuthStateChanged,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  signOut as fbSignOut,
  type User as FirebaseUser,
} from "firebase/auth";
import { auth, googleProvider, isFirebaseClientConfigured } from "@/lib/firebase";
import { ApiClient } from "@/lib/api";

export interface AuthUser {
  uid: string;
  email: string | null;
  displayName: string | null;
  isDevUser: boolean;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  firebaseConfigured: boolean;
  api: ApiClient;
  getToken: () => Promise<string | null>;
  signInWithGoogle: () => Promise<void>;
  signInEmail: (email: string, password: string) => Promise<void>;
  signUpEmail: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const DEV_USER: AuthUser = {
  uid: "dev-user-local",
  email: "commander@missionx.local",
  displayName: "Local Commander",
  isDevUser: true,
};

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [fbUser, setFbUser] = useState<FirebaseUser | null>(null);
  const [user, setUser] = useState<AuthUser | null>(
    isFirebaseClientConfigured ? null : DEV_USER
  );
  const [loading, setLoading] = useState<boolean>(isFirebaseClientConfigured);

  useEffect(() => {
    if (!isFirebaseClientConfigured || !auth) {
      setUser(DEV_USER);
      setLoading(false);
      return;
    }

    const unsub = onAuthStateChanged(auth, (nextUser) => {
      setFbUser(nextUser);
      if (nextUser) {
        setUser({
          uid: nextUser.uid,
          email: nextUser.email,
          displayName: nextUser.displayName || nextUser.email,
          isDevUser: false,
        });
      } else {
        setUser(null);
      }
      setLoading(false);
    });

    return () => unsub();
  }, []);

  const getToken = async (): Promise<string | null> => {
    if (fbUser) {
      return fbUser.getIdToken();
    }
    if (!isFirebaseClientConfigured) {
      return "dev-local-token";
    }
    return null;
  };

  const api = useMemo(() => new ApiClient(getToken), [fbUser]);

  const signInWithGoogle = async () => {
    if (!auth) throw new Error("Firebase client is not configured.");
    await signInWithPopup(auth, googleProvider);
  };

  const signInEmail = async (email: string, password: string) => {
    if (!auth) throw new Error("Firebase client is not configured.");
    await signInWithEmailAndPassword(auth, email, password);
  };

  const signUpEmail = async (email: string, password: string) => {
    if (!auth) throw new Error("Firebase client is not configured.");
    await createUserWithEmailAndPassword(auth, email, password);
  };

  const signOut = async () => {
    if (auth) {
      await fbSignOut(auth);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        firebaseConfigured: isFirebaseClientConfigured,
        api,
        getToken,
        signInWithGoogle,
        signInEmail,
        signUpEmail,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

