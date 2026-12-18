'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Sparkles } from 'lucide-react';
import { fetchCurrentUser } from '../lib/api';

export default function HomeRedirect() {
  const router = useRouter();

  useEffect(() => {
    let active = true;
    fetchCurrentUser()
      .then((user) => {
        if (!active) return;
        router.replace(user ? '/app' : '/login');
      })
      .catch(() => {
        if (active) router.replace('/login');
      });
    return () => {
      active = false;
    };
  }, [router]);

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
      <div style={{ textAlign: 'center' }}>
        <Sparkles size={28} color="var(--accent-violet)" style={{ marginBottom: 10 }} />
        <div>Opening VoiceForge AI...</div>
      </div>
    </div>
  );
}
