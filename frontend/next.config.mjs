/** @type {import('next').NextConfig} */

// `next dev` sets NODE_ENV=development; `next build` sets it to production. We
// only attach the dev proxy rewrites in development so the static-export build
// stays warning-free (rewrites are ignored by output: 'export' anyway).
const isDev = process.env.NODE_ENV === 'development';

const nextConfig = {
  // Static export — the build output (out/) is copied into the backend's static/ dir
  // and served by FastAPI. No Node server at runtime.
  output: 'export',
  // Emit index.html per route so plain static hosting resolves paths.
  trailingSlash: true,
  images: {
    // next/image optimization requires a server; disable for static export.
    unoptimized: true,
  },
  eslint: {
    // The static export build must never fail on lint. Keeps the DevOps build
    // deterministic; lint separately in CI if desired.
    ignoreDuringBuilds: true,
  },
  // In dev only, proxy /api and /api/stream to the FastAPI backend on :8000 so
  // the SPA hits relative /api/* paths exactly as it will in the container.
  ...(isDev
    ? {
        async rewrites() {
          return [
            {
              source: '/api/:path*',
              destination: 'http://localhost:8000/api/:path*',
            },
          ];
        },
      }
    : {}),
};

export default nextConfig;
