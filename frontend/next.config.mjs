/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  output: "standalone",
  // Compression would buffer the event stream.
  compress: false,
  typedRoutes: true,
  // proxy.ts makes Next.js cut bodies at 10 MB, the size limit of a document:
  // leave room for the form around the file. The API enforces the real limit.
  experimental: { proxyClientMaxBodySize: "11mb" },
};

export default nextConfig;
