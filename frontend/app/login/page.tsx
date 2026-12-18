'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Volume2, Lock, Mail, ArrowRight, Sparkles, ShieldCheck } from 'lucide-react';
import { loginUser, fetchCurrentUser } from '../../lib/api';

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    fetchCurrentUser().then((user) => {
      if (user) router.replace('/app');
    });
  }, [router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setIsLoading(true);
    try {
      await loginUser(email.trim(), password);
      router.replace('/app');
    } catch (err: any) {
      setErrorMsg(err.message || 'Sign in failed.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDemoFill = async () => {
    setEmail('demo@voiceforge.ai');
    setPassword('voiceforge123');
    setErrorMsg(null);
    setIsLoading(true);
    try {
      await loginUser('demo@voiceforge.ai', 'voiceforge123');
      router.replace('/app');
    } catch (err: any) {
      setErrorMsg(err.message || 'Quick login failed.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px 16px'
    }}>
      <div className="glass-card" style={{ maxWidth: 440, width: '100%', padding: 32 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 22 }}>
          <div style={{
            width: 44,
            height: 44,
            borderRadius: 12,
            background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '0 0 24px rgba(139, 92, 246, 0.45)'
          }}>
            <Volume2 size={22} color="#fff" />
          </div>
          <div>
            <h1 style={{ fontSize: '1.45rem', fontWeight: 800 }}>
              VoiceForge <span style={{ color: 'var(--accent-cyan)' }}>AI</span>
            </h1>
            <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
              Sign in to open your Voice Cloning & Storytelling Studio
            </p>
          </div>
        </div>

        {errorMsg && (
          <div style={{
            background: 'rgba(244, 63, 94, 0.14)',
            border: '1px solid rgba(244, 63, 94, 0.4)',
            color: '#fda4af',
            padding: '10px 14px',
            borderRadius: 10,
            fontSize: '0.82rem',
            marginBottom: 16
          }}>
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 6 }}>
              Email Address
            </label>
            <div style={{ position: 'relative' }}>
              <Mail size={15} color="var(--text-muted)" style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="email"
                required
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                style={{ width: '100%', paddingLeft: 38 }}
              />
            </div>
          </div>

          <div>
            <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 6 }}>
              Password
            </label>
            <div style={{ position: 'relative' }}>
              <Lock size={15} color="var(--text-muted)" style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="password"
                required
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                style={{ width: '100%', paddingLeft: 38 }}
              />
            </div>
          </div>

          <button type="submit" disabled={isLoading} className="btn-primary" style={{ marginTop: 6, width: '100%' }}>
            <span>{isLoading ? 'Signing in...' : 'Sign In to Studio'}</span>
            <ArrowRight size={16} />
          </button>
        </form>

        <div style={{ marginTop: 14 }}>
          <button
            type="button"
            onClick={handleDemoFill}
            disabled={isLoading}
            className="btn-secondary"
            style={{ width: '100%', justifyContent: 'center', fontSize: '0.82rem', borderColor: 'rgba(6, 182, 212, 0.35)' }}
          >
            <Sparkles size={14} color="var(--accent-cyan)" />
            <span>Quick Local Demo Login (demo@voiceforge.ai)</span>
          </button>
        </div>

        <div style={{
          marginTop: 20,
          paddingTop: 16,
          borderTop: '1px solid var(--border-glass)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '0.8rem',
          color: 'var(--text-secondary)',
          flexWrap: 'wrap',
          gap: 8
        }}>
          <span>New here?</span>
          <Link href="/register" style={{ color: 'var(--accent-cyan)', fontWeight: 600, textDecoration: 'none' }}>
            Create a Free Account →
          </Link>
        </div>

        <div style={{ marginTop: 14, display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.72rem', color: 'var(--text-muted)' }}>
          <ShieldCheck size={13} color="var(--accent-emerald)" />
          <span>Stateless HMAC-SHA256 session • Installable Mobile PWA</span>
        </div>
      </div>
    </div>
  );
}
