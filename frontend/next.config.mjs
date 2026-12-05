/** @type {import('next').NextConfig} */
const nextConfig = (phase) => ({
  reactStrictMode: true,
  distDir: phase === "phase-development-server" ? ".next" : ".next-production",
});
export default nextConfig;
