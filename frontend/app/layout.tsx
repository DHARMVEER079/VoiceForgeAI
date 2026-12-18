import './globals.css';
import type { Metadata, Viewport } from 'next';
import PwaRegister from '../components/PwaRegister';

export const metadata: Metadata = {
  title: 'VoiceForge AI - Free Local Multilingual Voice Cloning Studio',
  description: 'Zero-cost local voice cloning, Hinglish-to-speech, and expressive AI audiobook studio.',
  manifest: '/manifest.webmanifest',
  appleWebApp: {
    capable: true,
    statusBarStyle: 'black-translucent',
    title: 'VoiceForge AI',
  },
  icons: {
    icon: '/icon-192.png',
    apple: '/icon-192.png',
  },
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  maximumScale: 5,
  viewportFit: 'cover',
  themeColor: '#8b5cf6',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <PwaRegister />
        {children}
      </body>
    </html>
  );
}
