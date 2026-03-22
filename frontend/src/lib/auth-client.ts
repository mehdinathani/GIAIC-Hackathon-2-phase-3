/**
 * Better Auth Client Configuration
 *
 * Client-side authentication utilities for React components.
 */

import { createAuthClient } from "better-auth/react";

export const authClient = createAuthClient({
  baseURL: process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000",
});

// Export hooks for components
export const {
  signIn,
  signUp,
  signOut,
  useSession,
  getSession,
} = authClient;

// Type for session data
export type AuthSession = Awaited<ReturnType<typeof getSession>>;
