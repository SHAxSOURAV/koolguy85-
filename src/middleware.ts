import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Check for token in cookies or Authorization header
  const token =
    request.cookies.get("token")?.value ||
    request.cookies.get("accessToken")?.value ||
    request.cookies.get("auth_token")?.value ||
    request.cookies.get("admin_token")?.value ||
    request.headers.get("authorization");

  // Public paths that do not require authentication token
  const isPublicPath =
    pathname.startsWith("/login") ||
    pathname.startsWith("/forgot-password") ||
    pathname.startsWith("/reset-password") ||
    pathname.startsWith("/verify-otp") ||
    pathname.startsWith("/access-denied");

  // If there is no token and trying to access a protected page (like root / or dashboard pages)
  if (!token && !isPublicPath) {
    // Redirect to login page
    const loginUrl = new URL("/login", request.url);
    return NextResponse.redirect(loginUrl);
  }

  // If token exists and trying to visit /login page, redirect to root dashboard
  if (token && pathname === "/login") {
    const dashboardUrl = new URL("/", request.url);
    return NextResponse.redirect(dashboardUrl);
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
    "/((?!api|_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp|ico)$).*)",
  ],
};
