import { createRequire } from 'module';

const require = createRequire(import.meta.url);
/**
 * The backend is served over plain HTTP. A page on Vercel is served over HTTPS,
 * and browsers block HTTP requests from an HTTPS page (mixed content), so the
 * browser never talks to the backend directly. Instead every API call goes to
 * this app's own origin under /api/proxy/* and Next forwards it server-side.
 *
 * Side benefit: same-origin requests, so CORS never applies.
 */
const API_UPSTREAM = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"
).replace(/\/$/, "");

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  reactStrictMode: true,
  distDir: process.env.NODE_ENV === "production" ? ".next" : ".next-dev",
  async rewrites() {
    return [
      {
        source: "/api/proxy/:path*",
        destination: `${API_UPSTREAM}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
