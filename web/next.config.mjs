// When GITHUB_PAGES=true we build a fully static site served from a repo
// sub-path (e.g. /Room2Move-AI). Otherwise we build the standalone server
// used by Docker/Vercel. NEXT_PUBLIC_BASE_PATH is read by the app for assets.
const isPages = process.env.GITHUB_PAGES === "true";
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: isPages ? "export" : "standalone",
  basePath: isPages ? basePath : undefined,
  assetPrefix: isPages && basePath ? `${basePath}/` : undefined,
  images: { unoptimized: true }, // required for static export
};

export default nextConfig;
