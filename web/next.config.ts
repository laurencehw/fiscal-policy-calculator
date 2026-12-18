import path from "node:path";
import type { NextConfig } from "next";

// Browser features the site never uses, denied to it and to anything it frames.
const PERMISSIONS_POLICY = [
  "camera=()",
  "microphone=()",
  "geolocation=()",
  "payment=()",
  "usb=()",
].join(", ");

// The site's content security policy. Everything is same-origin: the engine and Ask are
// reached through this site's own /api routes, and the pages load no analytics script.
// 'unsafe-inline' stays on script-src because Next's bootstrap
// and the theme script are inline and a static header cannot carry per-request nonces; the
// policy still blocks scripts, frames, plugins and form posts from any other origin, and
// pins <base>. vercel.live is Vercel's preview-deployment toolbar. Next's dev server needs eval.
const DEV = process.env.NODE_ENV === "development";
const CONTENT_SECURITY_POLICY = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${DEV ? " 'unsafe-eval'" : ""} https://vercel.live`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  "connect-src 'self' https://vercel.live wss://ws-us3.pusher.com",
  "frame-src https://vercel.live",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'self'",
].join("; ");

// Pages read ../site_data (written nightly by scripts/export_static.py) at build
// time, so the repository root must be in the tracing root.
const config: NextConfig = {
  outputFileTracingRoot: path.join(__dirname, ".."),
  async redirects() {
    return [
      {
        source: "/methodology",
        destination: "/methods",
        permanent: true,
      },
    ];
  },
  // "/" and "/compare" are pre-rendered (site review quick win 11). Their query
  // strings still work, with or without JavaScript: these rewrites send
  // "/?vs=<id>" and "/compare?ids=<a,b>" to routes that are built ahead or
  // cached on first request, while the address bar keeps the original URL.
  // beforeFiles, because "/" and "/compare" are themselves pages. The third
  // rewrite sends "/explore/<id>?v=<ref>" to "/explore/<id>/at/<ref>" so an old
  // share link replays the frozen snapshot instead of today's figures, the
  // fourth does the same for "/build?v=<ref>" (app/build/at/[v]), and the fifth
  // pins "/classroom/lab?v=<ref>" to a snapshot (app/classroom/lab/at/[v]). Links
  // whose v names the latest snapshot or no snapshot render today's preset body
  // unchanged.
  async rewrites() {
    return {
      beforeFiles: [
        {
          source: "/",
          has: [{ type: "query", key: "vs", value: "(?<vs>[a-z0-9-]{1,80})" }],
          destination: "/home/:vs",
        },
        {
          source: "/compare",
          has: [{ type: "query", key: "ids", value: "(?<ids>[a-z0-9,-]{1,300})" }],
          destination: "/compare/:ids",
        },
        {
          source: "/explore/:id",
          has: [{ type: "query", key: "v", value: "(?<v>\\d{4}-\\d{2}-\\d{2}(?:-[0-9a-f]{12})?)" }],
          destination: "/explore/:id/at/:v",
        },
        {
          // An old Build link reopens the package as cited (review task 07).
          source: "/build",
          has: [{ type: "query", key: "v", value: "(?<v>\\d{4}-\\d{2}-\\d{2}(?:-[0-9a-f]{12})?)" }],
          destination: "/build/at/:v",
        },
        {
          // A pinned lab link replays the guided lab on a frozen snapshot.
          source: "/classroom/lab",
          has: [{ type: "query", key: "v", value: "(?<v>\\d{4}-\\d{2}-\\d{2}(?:-[0-9a-f]{12})?)" }],
          destination: "/classroom/lab/at/:v",
        },
      ],
      afterFiles: [],
      fallback: [],
    };
  },
  async headers() {
    return [
      {
        // The read-only data API (documented at /data) is open to any origin.
        source: "/api/v1/:path*",
        headers: [
          { key: "Access-Control-Allow-Origin", value: "*" },
          { key: "Access-Control-Allow-Methods", value: "GET, HEAD, OPTIONS" },
        ],
      },
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: CONTENT_SECURITY_POLICY },
          { key: "X-Frame-Options", value: "SAMEORIGIN" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: PERMISSIONS_POLICY },
        ],
      },
    ];
  },
};

export default config;
