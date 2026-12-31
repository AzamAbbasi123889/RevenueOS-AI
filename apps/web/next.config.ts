import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async redirects() {
    return [{ source: "/login", destination: "/app/dashboard", permanent: false }];
  },
  poweredByHeader: false,
  reactStrictMode: true,
  output: "standalone",
  experimental: { optimizePackageImports: ["lucide-react", "recharts"] },
};

export default nextConfig;
