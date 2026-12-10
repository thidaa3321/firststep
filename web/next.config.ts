import type { NextConfig } from "next";

// Read at build time. The defaults are the service names in docker-compose.yml.
const backend = process.env.BACKEND_URL ?? "http://backend:8000";
const commune = process.env.COMMUNE_URL ?? "http://commune:8000";

const nextConfig: NextConfig = {
  // cacheComponents stays off: it cannot be used with the per-request CSP nonce in src/proxy.ts.
  output: "standalone",
  poweredByHeader: false,
  async rewrites() {
    // Only /api paths. /institution routes must never be reachable from a browser.
    return [
      { source: "/api/:path*", destination: `${backend}/api/:path*` },
      { source: "/commune-api/:path*", destination: `${commune}/api/:path*` },
    ];
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
        ],
      },
    ];
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
