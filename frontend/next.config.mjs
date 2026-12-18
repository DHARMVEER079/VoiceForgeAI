/** @type {import('next').NextConfig} */
const backendTarget = (process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');

const nextConfig = {
  reactStrictMode: true,
  experimental: {
    proxyTimeout: 120000,
  },
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${backendTarget}/api/:path*`,
      },
      {
        source: '/audio/:path*',
        destination: `${backendTarget}/audio/:path*`,
      },
      {
        source: '/voices/:path*',
        destination: `${backendTarget}/voices/:path*`,
      },
      {
        source: '/samples/:path*',
        destination: `${backendTarget}/samples/:path*`,
      }
    ];
  },
};

export default nextConfig;
