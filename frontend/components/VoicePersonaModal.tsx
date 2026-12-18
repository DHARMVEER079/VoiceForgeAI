'use client';

import React, { useState, useRef, useEffect } from 'react';
import { X, Play, Pause, CheckCircle2, Sparkles, User, Volume2, Globe, Heart, Radio, Search, Filter, Mic } from 'lucide-react';
import { VoicePersona, VoiceProfile } from '../lib/types';

interface VoicePersonaModalProps {
  isOpen: boolean;
  onClose: () => void;
  personas: VoicePersona[];
  activeVoiceId: string;
  onSelectVoice: (id: string, name: string) => void;
  customVoices: VoiceProfile[];
}

export default function VoicePersonaModal({
  isOpen,
  onClose,
  personas,
  activeVoiceId,
  onSelectVoice,
  customVoices
}: VoicePersonaModalProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [filterGender, setFilterGender] = useState<'all' | 'male' | 'female'>('all');
  const [filterCategory, setFilterCategory] = useState<'all' | 'indian' | 'global' | 'regional'>('all');
  const [selectedStyleTag, setSelectedStyleTag] = useState<string>('all');
  const [playingPersonaId, setPlayingPersonaId] = useState<string | null>(null);

  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
      }
    };
  }, []);

  if (!isOpen) return null;

  const togglePlaySample = (p: VoicePersona) => {
    if (playingPersonaId === p.id) {
      audioRef.current?.pause();
      setPlayingPersonaId(null);
    } else {
      audioRef.current?.pause();
      const a = new Audio(p.sampleUrl);
      a.onended = () => setPlayingPersonaId(null);
      a.onerror = () => setPlayingPersonaId(null);
      a.play().catch((err) => {
        console.error(err);
        setPlayingPersonaId(null);
      });
      audioRef.current = a;
      setPlayingPersonaId(p.id);
    }
  };

  const filteredPersonas = personas.filter(p => {
    // Search query
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const match = p.name.toLowerCase().includes(q) ||
                    p.accent.toLowerCase().includes(q) ||
                    p.tone.toLowerCase().includes(q) ||
                    p.bestFor.toLowerCase().includes(q) ||
                    p.tags.some(t => t.toLowerCase().includes(q));
      if (!match) return false;
    }

    // Gender
    if (filterGender !== 'all' && p.gender !== filterGender) return false;

    // Category
    if (filterCategory === 'indian') {
      if (!p.accent.toLowerCase().includes('indian') && !p.accent.toLowerCase().includes('hindi') && !p.accent.toLowerCase().includes('urdu')) return false;
    } else if (filterCategory === 'global') {
      if (p.category !== 'global' && !p.tags.some(t => t.toLowerCase().includes('global') || t.toLowerCase().includes('elevenlabs') || t.toLowerCase().includes('multilingual'))) return false;
    }

    // Style tag
    if (selectedStyleTag !== 'all') {
      const st = selectedStyleTag.toLowerCase();
      const matchStyle = p.tags.some(t => t.toLowerCase().includes(st)) || p.bestFor.toLowerCase().includes(st) || p.tone.toLowerCase().includes(st);
      if (!matchStyle) return false;
    }

    return true;
  });

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 980, maxHeight: '90vh', padding: 28, display: 'flex', flexDirection: 'column' }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{
              width: 44,
              height: 44,
              borderRadius: 14,
              background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 0 25px rgba(139, 92, 246, 0.4)'
            }}>
              <Volume2 size={24} color="#fff" />
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <h2 style={{ fontSize: '1.35rem', fontWeight: 800 }}>AI Voice Persona Studio</h2>
                <span className="badge badge-emerald" style={{ fontSize: '0.7rem' }}>
                  {personas.length} Realistic Voices
                </span>
              </div>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                ElevenLabs, ChatGPT & Gemini grade expressive voices for Audiobooks, Poetry, Whisper, Podcasts & Hindi/Global Narration
              </p>
            </div>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={22} />
          </button>
        </div>

        {/* Search Bar */}
        <div style={{ position: 'relative', marginBottom: 14 }}>
          <Search size={16} color="var(--text-muted)" style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)' }} />
          <input
            type="text"
            placeholder="Search voice by name (e.g. Aarav, Ananya, Atlas), accent, tone, or style..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{ width: '100%', paddingLeft: 40, fontSize: '0.88rem' }}
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              style={{ position: 'absolute', right: 12, top: '50%', transform: 'translateY(-50%)', background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}
            >
              <X size={15} />
            </button>
          )}
        </div>

        {/* Primary Filter Tabs */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10, marginBottom: 12 }}>
          {/* Gender Filter */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, background: 'rgba(0,0,0,0.3)', padding: 3, borderRadius: 10, border: '1px solid var(--border-glass)' }}>
            <button
              onClick={() => setFilterGender('all')}
              style={{
                padding: '6px 14px',
                borderRadius: 8,
                border: 'none',
                background: filterGender === 'all' ? 'var(--accent-violet)' : 'transparent',
                color: filterGender === 'all' ? '#fff' : 'var(--text-secondary)',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              All ({personas.length})
            </button>
            <button
              onClick={() => setFilterGender('male')}
              style={{
                padding: '6px 14px',
                borderRadius: 8,
                border: 'none',
                background: filterGender === 'male' ? 'var(--accent-violet)' : 'transparent',
                color: filterGender === 'male' ? '#fff' : 'var(--text-secondary)',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              👨 Male ({personas.filter(p => p.gender === 'male').length})
            </button>
            <button
              onClick={() => setFilterGender('female')}
              style={{
                padding: '6px 14px',
                borderRadius: 8,
                border: 'none',
                background: filterGender === 'female' ? 'var(--accent-violet)' : 'transparent',
                color: filterGender === 'female' ? '#fff' : 'var(--text-secondary)',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              👩 Female ({personas.filter(p => p.gender === 'female').length})
            </button>
          </div>

          {/* Category Filter */}
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            <button
              onClick={() => setFilterCategory('all')}
              className="btn-secondary"
              style={{
                fontSize: '0.75rem',
                padding: '6px 12px',
                borderColor: filterCategory === 'all' ? 'var(--accent-cyan)' : 'var(--border-glass)',
                color: filterCategory === 'all' ? '#fff' : 'var(--text-secondary)'
              }}
            >
              All Categories
            </button>
            <button
              onClick={() => setFilterCategory('indian')}
              className="btn-secondary"
              style={{
                fontSize: '0.75rem',
                padding: '6px 12px',
                borderColor: filterCategory === 'indian' ? 'var(--accent-cyan)' : 'var(--border-glass)',
                color: filterCategory === 'indian' ? '#fff' : 'var(--text-secondary)'
              }}
            >
              🇮🇳 Indian / Hindi ({personas.filter(p => p.accent.toLowerCase().includes('indian') || p.accent.toLowerCase().includes('hindi') || p.accent.toLowerCase().includes('urdu')).length})
            </button>
            <button
              onClick={() => setFilterCategory('global')}
              className="btn-secondary"
              style={{
                fontSize: '0.75rem',
                padding: '6px 12px',
                borderColor: filterCategory === 'global' ? 'var(--accent-cyan)' : 'var(--border-glass)',
                color: filterCategory === 'global' ? '#fff' : 'var(--text-secondary)'
              }}
            >
              🌐 Global & ElevenLabs HD ({personas.filter(p => p.category === 'global').length})
            </button>
          </div>
        </div>

        {/* Style Tag Filter Chips */}
        <div style={{ display: 'flex', gap: 6, overflowX: 'auto', paddingBottom: 6, marginBottom: 16 }}>
          {[
            { id: 'all', label: 'All Styles' },
            { id: 'kokoro', label: '⚡ Offline Kokoro-82M' },
            { id: 'elevenlabs', label: '✨ ElevenLabs HD' },
            { id: 'poetic', label: '🪶 Poetic' },
            { id: 'audiobook', label: '📚 Audiobook' },
            { id: 'whisper', label: '🤫 Whisper & Soft' },
            { id: 'storytelling', label: '📖 Storytelling' },
            { id: 'motivational', label: '🔥 Motivational' },
            { id: 'podcast', label: '🎙️ Podcast' },
            { id: 'conversational', label: '💬 Conversational' },
            { id: 'deep', label: '🎬 Deep & Cinematic' },
            { id: 'professional', label: '💼 Professional' },
            { id: 'calm', label: '🧘 Calm & Meditation' },
            { id: 'news', label: '📰 News & Business' },
            { id: 'commercial', label: '📢 Commercial' }
          ].map((tag) => (
            <button
              key={tag.id}
              onClick={() => setSelectedStyleTag(tag.id)}
              style={{
                padding: '4px 10px',
                borderRadius: 999,
                fontSize: '0.72rem',
                border: selectedStyleTag === tag.id ? '1px solid var(--accent-violet)' : '1px solid rgba(255,255,255,0.08)',
                background: selectedStyleTag === tag.id ? 'rgba(139, 92, 246, 0.25)' : 'rgba(255,255,255,0.02)',
                color: selectedStyleTag === tag.id ? '#fff' : 'var(--text-muted)',
                cursor: 'pointer',
                whiteSpace: 'nowrap',
                transition: 'all 0.15s ease'
              }}
            >
              {tag.label}
            </button>
          ))}
        </div>

        {/* Voice Persona Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fill, minmax(min(100%, 300px), 1fr))',
          gap: 12,
          overflowY: 'auto',
          paddingRight: 2,
          flex: 1
        }}>
          {filteredPersonas.map((p) => {
            const isSelected = activeVoiceId === p.id;
            const isPlaying = playingPersonaId === p.id;

            return (
              <div
                key={p.id}
                className="glass-card"
                style={{
                  padding: 16,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 10,
                  borderColor: isSelected ? 'var(--accent-violet)' : 'var(--border-glass)',
                  background: isSelected ? 'rgba(139, 92, 246, 0.14)' : 'var(--bg-card)',
                  boxShadow: isSelected ? '0 0 25px rgba(139, 92, 246, 0.35)' : 'none',
                  transition: 'all 0.2s ease'
                }}
              >
                {/* Top: Avatar, Name, Gender Badge */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{
                      width: 44,
                      height: 44,
                      borderRadius: 12,
                      background: p.avatarColor || '#8b5cf6',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: '1.2rem',
                      fontWeight: 800,
                      color: '#fff',
                      boxShadow: `0 4px 15px ${p.avatarColor}55`,
                      flexShrink: 0
                    }}>
                      {p.name.charAt(0)}
                    </div>

                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span style={{ fontWeight: 700, fontSize: '0.96rem', color: '#fff' }}>
                          {p.name}
                        </span>
                        <span className={`badge ${p.gender === 'male' ? 'badge-cyan' : 'badge-violet'}`} style={{ fontSize: '0.62rem' }}>
                          {p.gender === 'male' ? 'Male' : 'Female'}
                        </span>
                      </div>
                      <p style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                        {p.accent}
                      </p>
                    </div>
                  </div>

                  {isSelected && (
                    <span className="badge badge-emerald" style={{ fontSize: '0.68rem' }}>
                      <CheckCircle2 size={12} /> Active
                    </span>
                  )}
                </div>

                {/* Persona Tone & Best For */}
                <div style={{
                  background: 'rgba(0,0,0,0.25)',
                  padding: '8px 12px',
                  borderRadius: 8,
                  fontSize: '0.76rem',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 3
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: 'var(--text-muted)' }}>Tone:</span>
                    <strong style={{ color: '#f8fafc' }}>{p.tone}</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: 'var(--text-muted)' }}>Best For:</span>
                    <span style={{ color: 'var(--accent-cyan)' }}>{p.bestFor}</span>
                  </div>
                </div>

                {/* Tags */}
                <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                  {p.tags.slice(0, 4).map((t, idx) => (
                    <span
                      key={idx}
                      style={{
                        fontSize: '0.66rem',
                        padding: '2px 6px',
                        borderRadius: 4,
                        background: 'rgba(255,255,255,0.04)',
                        color: 'var(--text-secondary)'
                      }}
                    >
                      {t}
                    </span>
                  ))}
                </div>

                {/* Bottom Bar: Play Sample Button & Select Button */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 'auto', paddingTop: 4 }}>
                  <button
                    onClick={() => togglePlaySample(p)}
                    className="btn-secondary"
                    style={{
                      fontSize: '0.78rem',
                      padding: '6px 14px',
                      borderColor: isPlaying ? 'var(--accent-cyan)' : 'var(--border-glass)',
                      background: isPlaying ? 'rgba(6, 182, 212, 0.18)' : 'rgba(255,255,255,0.05)',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6
                    }}
                  >
                    {isPlaying ? (
                      <>
                        <Pause size={13} color="var(--accent-cyan)" />
                        <span style={{ color: 'var(--accent-cyan)', fontWeight: 600 }}>Playing sample...</span>
                      </>
                    ) : (
                      <>
                        <Play size={13} fill="var(--text-secondary)" />
                        <span>Play Sample</span>
                      </>
                    )}
                  </button>

                  <button
                    onClick={() => {
                      onSelectVoice(p.id, p.name);
                      onClose();
                    }}
                    className={isSelected ? 'btn-secondary' : 'btn-primary'}
                    style={{ fontSize: '0.78rem', padding: '6px 16px' }}
                  >
                    {isSelected ? 'Selected' : 'Use This Voice'}
                  </button>
                </div>
              </div>
            );
          })}

          {filteredPersonas.length === 0 && (
            <div style={{ gridColumn: '1 / -1', textAlign: 'center', padding: '40px 20px', color: 'var(--text-muted)' }}>
              <p style={{ fontSize: '0.9rem' }}>No voice personas found matching "{searchQuery}".</p>
              <button
                onClick={() => { setSearchQuery(''); setFilterGender('all'); setFilterCategory('all'); setSelectedStyleTag('all'); }}
                className="btn-secondary"
                style={{ fontSize: '0.78rem', marginTop: 10 }}
              >
                Reset Filters
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
