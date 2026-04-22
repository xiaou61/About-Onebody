/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  devIndicators: false,
  allowedDevOrigins: ["127.0.0.1"],
  watchOptions: {
    pollIntervalMs: 1000,
  },
  experimental: {
    // 规避当前 Windows 开发环境下 segment explorer 导致的 dev bundler 异常。
    devtoolSegmentExplorer: false,
  },
  webpack: (config, { dev }) => {
    if (dev) {
      config.watchOptions = {
        ...config.watchOptions,
        ignored: [
          "**/.git/**",
          "**/.next/**",
          "**/node_modules/**",
          "F:/System Volume Information/**",
        ],
      };
    }

    return config;
  },
};

export default nextConfig;
