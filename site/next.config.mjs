// A static export: plain HTML, CSS and JSON, no server (PB-DEC 042).
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "export",
  // GitHub Pages serves the site under /pub-benchmark; the Pages workflow sets this. Local and CI builds leave it empty.
  basePath: process.env.NEXT_BASE_PATH || "",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;
