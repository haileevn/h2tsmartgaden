import type { NextConfig } from "next";
const config: NextConfig = {
  output: "standalone",
  async headers() {
    return [
      {
        source: "/:path(flash|setup|firmware)",
        headers: [{ key: "Permissions-Policy", value: "serial=(self)" }],
      },
      {
        source: "/api/v1/firmware/:path*",
        headers: [
          { key: "Cache-Control", value: "private, no-store" },
          { key: "X-Content-Type-Options", value: "nosniff" },
        ],
      },
    ];
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.API_INTERNAL_URL || "http://127.0.0.1:8000"}/api/:path*`,
      },
    ];
  },
};
export default config;
