import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { decodeJwtRole, isAdminRole } from "@/utils/authStorage";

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
  const userRole = request.cookies.get("userRole")?.value;

  const hasSession = Boolean(accessToken || refreshToken);
  const role = userRole || decodeJwtRole(accessToken) || decodeJwtRole(refreshToken);
  const isAdmin = hasSession && isAdminRole(role);

  const isPublicPath = PUBLIC_PATHS.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`)
  );

  // If a session exists but the account is not an admin, clear the session and reject
  if (hasSession && !isAdmin) {
    if (isPublicPath) {
      // Allow visiting public path (like /login) but clear invalid cookies
      const response = NextResponse.next();
      response.cookies.delete("accessToken");
      response.cookies.delete("refreshToken");
      response.cookies.delete("userRole");
      response.cookies.delete("token");
      return response;
    }
    // Attempting to access protected dashboard routes -> redirect to login with error
    const redirectRes = NextResponse.redirect(new URL("/login?error=unauthorized", request.url));
    redirectRes.cookies.delete("accessToken");
    redirectRes.cookies.delete("refreshToken");
    redirectRes.cookies.delete("userRole");
    redirectRes.cookies.delete("token");
    return redirectRes;
  }

  // No session -> every protected page funnels back to /login.
  if (!isAdmin && !isPublicPath) {
    return NextResponse.redirect(new URL("/login", request.url));
  }

  // Signed in as admin -> auth screens (except explicit access-denied) send them to dashboard.
  if (isAdmin && isPublicPath && pathname !== "/access-denied") {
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
