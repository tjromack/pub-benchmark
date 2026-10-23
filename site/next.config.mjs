// A static export: plain HTML, CSS and JSON, no server (PB-DEC 042).
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;
