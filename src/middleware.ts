import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

/** Pages reachable without a session. */
const PUBLIC_PATHS = [
  "/login",
  "/forgot-password",
  "/reset-password",
  "/verify-otp",
  "/access-denied",
];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Written by `src/utils/authStorage.ts` after a successful signin/reset.
  const accessToken = request.cookies.get("accessToken")?.value;
  const refreshToken = request.cookies.get("refreshToken")?.value;

  // A refresh token alone is enough to get back in — the RTK Query base query
  // swaps it for a fresh access token on the first 401.
  const isAuthenticated = Boolean(accessToken || refreshToken);

  const isPublicPath = PUBLIC_PATHS.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`)
  );

  // No session -> every protected page funnels back to /login.
  if (!isAuthenticated && !isPublicPath) {
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // Signed in -> the auth screens are pointless, send them to the dashboard.
  if (isAuthenticated && isPublicPath) {
    return NextResponse.redirect(new URL("/", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    /*
     * Match all request paths except for:
     * - api routes
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico and common static media assets
     */
    "/((?!api|_next/static|_next/image|favicon.ico|.*\.(?:svg|png|jpg|jpeg|gif|webp|ico)$).*)",
  ],
};
