'use client';

import React, { useEffect, useState } from 'react';
import { Mic, Sliders, History, Cpu, BookOpen, Sparkles, Volume2, Users, LogOut, Smartphone } from 'lucide-react';
import { VoiceProfile, HardwareInfo, VoicePersona } from '../lib/types';
import { AuthUser } from '../lib/api';

interface HeaderProps {
  voices: VoiceProfile[];
  personas: VoicePersona[];
  activeVoiceId: string;
  onSelectVoice: (id: string) => void;
  onOpenRecorder: () => void;
  onOpenPersonaModal: () => void;
  onOpenVoiceLibrary: () => void;
  onOpenHistory: () => void;
  onOpenHardware: () => void;
  onOpenPronunciation: () => void;
  isAdvancedMode: boolean;
  onToggleAdvancedMode: () => void;
  hardware: HardwareInfo | null;
  user?: AuthUser | null;
  onLogout?: () => void;
}

export default function Header({
  voices,
  personas,
  activeVoiceId,
  onSelectVoice,
  onOpenRecorder,
  onOpenPersonaModal,
  onOpenVoiceLibrary,
  onOpenHistory,
  onOpenHardware,
  onOpenPronunciation,
  isAdvancedMode,
  onToggleAdvancedMode,
  hardware,
  user,
  onLogout
}: HeaderProps) {
  const [canInstallPwa, setCanInstallPwa] = useState(false);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    if ((window as any).__vfDeferredPrompt) {
      setCanInstallPwa(true);
    }
    const onInstallable = () => setCanInstallPwa(true);
    window.addEventListener('vf-pwa-installable', onInstallable);
    return () => window.removeEventListener('vf-pwa-installable', onInstallable);
  }, []);

  const handleInstallPwa = async () => {
    const promptEvent = (window as any).__vfDeferredPrompt;
    if (!promptEvent) return;
    promptEvent.prompt();
    try {
      await promptEvent.userChoice;
    } catch {
      // ignore prompt dismissal
    }
    (window as any).__vfDeferredPrompt = null;
    setCanInstallPwa(false);
  };

  const currentPersona = personas.find(p => p.id === activeVoiceId);
  const currentCustom = voices.find(v => v.id === activeVoiceId);
  const activeVoiceName = currentPersona ? currentPersona.name : (currentCustom ? currentCustom.name : 'Aarav (आरव)');

  return (
    <header className="vf-header" style={{
      borderBottom: '1px solid var(--border-glass)',
      background: 'rgba(7, 9, 14, 0.85)',
      backdropFilter: 'blur(20px)',
      position: 'sticky',
      top: 0,
      zIndex: 100,
      padding: '14px 24px'
    }}>
      <div style={{
        maxWidth: 1400,
        margin: '0 auto',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: 12
      }}>
        {/* Brand & Mode */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: 38,
              height: 38,
              borderRadius: 10,
              background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 0 20px rgba(139, 92, 246, 0.4)'
            }}>
              <Volume2 size={20} color="#ffffff" />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontSize: '1.25rem', fontWeight: 800, letterSpacing: '-0.03em' }}>
                  VoiceForge <span style={{ color: 'var(--accent-cyan)' }}>AI</span>
                </span>
                <span className="badge badge-emerald" style={{ fontSize: '0.65rem' }}>
                  ₹0 Local Engine
                </span>
              </div>
              <p style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                Multilingual Voice Cloning + Hinglish Studio
              </p>
            </div>
          </div>

          {/* Mode Switcher */}
          <div style={{
            display: 'flex',
            background: 'rgba(255, 255, 255, 0.05)',
            padding: 3,
            borderRadius: 10,
            border: '1px solid var(--border-glass)'
          }}>
            <button
              onClick={() => isAdvancedMode && onToggleAdvancedMode()}
              style={{
                padding: '6px 14px',
                borderRadius: 8,
                border: 'none',
                background: !isAdvancedMode ? 'var(--accent-violet)' : 'transparent',
                color: !isAdvancedMode ? '#fff' : 'var(--text-secondary)',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                display: 'flex',
                alignItems: 'center',
                gap: 6
              }}
            >
              <Sparkles size={14} /> Simple Mode
            </button>
            <button
              onClick={() => !isAdvancedMode && onToggleAdvancedMode()}
              style={{
                padding: '6px 14px',
                borderRadius: 8,
                border: 'none',
                background: isAdvancedMode ? 'var(--accent-violet)' : 'transparent',
                color: isAdvancedMode ? '#fff' : 'var(--text-secondary)',
                fontSize: '0.8rem',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                display: 'flex',
                alignItems: 'center',
                gap: 6
              }}
            >
              <Sliders size={14} /> Studio Mode
            </button>
          </div>
        </div>

        {/* Action Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
          {/* AI Voice Personas Gallery Button */}
          <button
            onClick={onOpenPersonaModal}
            className="btn-primary"
            style={{
              fontSize: '0.85rem',
              padding: '8px 16px',
              background: 'linear-gradient(135deg, #06b6d4, #0284c7)',
              boxShadow: '0 0 20px rgba(6, 182, 212, 0.3)'
            }}
          >
            <Volume2 size={16} />
            <span>AI Voices ({personas.length})</span>
          </button>

          {/* Quick Voice Bar */}
          <button
            onClick={onOpenPersonaModal}
            className="btn-secondary"
            style={{ fontSize: '0.85rem', padding: '8px 14px' }}
          >
            <span style={{ fontSize: '0.9rem' }}>{currentPersona?.gender === 'female' ? '👩' : '👨'}</span>
            <span>Voice: <strong style={{ color: '#fff' }}>{activeVoiceName}</strong></span>
          </button>

          {/* Create Cloned Voice Button */}
          <button
            onClick={onOpenRecorder}
            className="btn-primary"
            style={{ fontSize: '0.85rem', padding: '8px 16px', background: 'linear-gradient(135deg, #10b981, #059669)' }}
          >
            <Mic size={15} /> Clone My Voice
          </button>

          <button
            onClick={onOpenHistory}
            className="btn-secondary"
            title="Generations History"
            style={{ padding: '8px 12px' }}
          >
            <History size={16} />
          </button>

          <button
            onClick={onOpenPronunciation}
            className="btn-secondary"
            title="Pronunciation Rules"
            style={{ padding: '8px 12px' }}
          >
            <BookOpen size={16} />
          </button>

          <button
            onClick={onOpenHardware}
            className="btn-secondary"
            title="Hardware & AI Models"
            style={{ padding: '8px 12px', borderColor: 'rgba(6, 182, 212, 0.3)' }}
          >
            <Cpu size={16} color="var(--accent-cyan)" />
            <span style={{ fontSize: '0.75rem', color: 'var(--accent-cyan)' }}>
              {hardware?.performanceTier.split(' ')[0] || 'CPU'}
            </span>
          </button>

          {canInstallPwa && (
            <button
              onClick={handleInstallPwa}
              className="btn-secondary"
              title="Install VoiceForge AI App on Mobile/Desktop"
              style={{ padding: '8px 12px', borderColor: 'rgba(139, 92, 246, 0.45)', fontSize: '0.8rem' }}
            >
              <Smartphone size={15} color="var(--accent-violet)" />
              <span>Install App</span>
            </button>
          )}

          {user && onLogout && (
            <button
              onClick={onLogout}
              className="btn-secondary"
              title={`Signed in as ${user.email} — Click to Sign Out`}
              style={{ padding: '8px 12px', borderColor: 'rgba(244, 63, 94, 0.35)', fontSize: '0.8rem' }}
            >
              <LogOut size={15} color="var(--accent-rose)" />
              <span style={{ color: '#fda4af' }}>Sign Out</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
