/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone", // production image runs `node server.js` without node_modules
  poweredByHeader: false,
};

export default nextConfig;
