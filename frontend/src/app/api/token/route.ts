/**
 * JWT Token Endpoint
 *
 * Validates the Better Auth session and returns a JWT
 * signed with BETTER_AUTH_SECRET for backend API calls.
 */

import { auth } from "@/lib/auth";
import { SignJWT } from "jose";
import { headers } from "next/headers";

const SECRET = new TextEncoder().encode(
  process.env.BETTER_AUTH_SECRET || "development-secret-at-least-32-characters-long"
);

export async function GET() {
  const session = await auth.api.getSession({
    headers: await headers(),
  });

  if (!session) {
    return Response.json({ error: "Not authenticated" }, { status: 401 });
  }

  const token = await new SignJWT({
    sub: session.user.id,
    email: session.user.email,
  })
    .setProtectedHeader({ alg: "HS256" })
    .setIssuedAt()
    .setExpirationTime("1h")
    .sign(SECRET);

  return Response.json({ token });
}
