/**
 * Better Auth Server Configuration
 *
 * This module configures Better Auth for the Next.js frontend.
 */

import { betterAuth } from "better-auth";
import Database from "better-sqlite3";

export const auth = betterAuth({
  // Database for storing users and sessions
  database: new Database("./auth.db"),

  // Secret for signing JWTs - must match backend BETTER_AUTH_SECRET
  secret: process.env.BETTER_AUTH_SECRET || "development-secret-at-least-32-characters-long",

  // Base URL
  baseURL: process.env.BETTER_AUTH_URL || "http://localhost:3000",

  // Session configuration
  session: {
    expiresIn: 60 * 60 * 24 * 7, // 7 days
    updateAge: 60 * 60 * 24, // Update every 24 hours
  },

  // Email/Password authentication
  emailAndPassword: {
    enabled: true,
    minPasswordLength: 8,
  },

  // User fields
  user: {
    additionalFields: {
      name: {
        type: "string",
        required: false,
      },
    },
  },
});

export type Session = typeof auth.$Infer.Session;
