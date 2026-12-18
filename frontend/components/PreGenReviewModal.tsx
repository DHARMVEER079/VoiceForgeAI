'use client';

import React from 'react';
import { X, Mic, Globe, Clock, Sparkles, CheckCircle2, Volume2 } from 'lucide-react';
import { VoiceProfile, LanguageOption } from '../lib/types';

interface PreGenReviewModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  voice?: VoiceProfile | null;
  voiceName?: string;
  targetLang: string;
  languages: LanguageOption[];
  emotion: string;
  speed: number;
  style: string;
  text: string;
  estimatedSeconds: number;
}

export default function PreGenReviewModal({
  isOpen,
  onClose,
  onConfirm,
  voice,
  voiceName,
  targetLang,
  languages,
  emotion,
  speed,
  style,
  text,
  estimatedSeconds
}: PreGenReviewModalProps) {
  if (!isOpen) return null;

  const currentLang = languages.find(l => l.code === targetLang) || languages[0];
  const displayName = voiceName || voice?.name || 'Aarav (आरव)';

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 520, padding: 26 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: 36,
              height: 36,
              borderRadius: 10,
              background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <Sparkles size={18} color="#fff" />
            </div>
            <div>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>Ready to Generate Speech</h2>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Pre-flight synthesis summary</p>
            </div>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginBottom: 20 }}>
          <div style={{
            background: 'rgba(0,0,0,0.3)',
            padding: 12,
            borderRadius: 10,
            fontSize: '0.8rem',
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: 10
          }}>
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Voice Profile:</span>
              <strong style={{ color: '#fff', display: 'flex', alignItems: 'center', gap: 4, marginTop: 2 }}>
                <Volume2 size={13} color="var(--accent-cyan)" /> {displayName}
              </strong>
            </div>

            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Target Language:</span>
              <strong style={{ color: '#fff', display: 'flex', alignItems: 'center', gap: 4, marginTop: 2 }}>
                <Globe size={13} color="var(--accent-cyan)" /> {currentLang ? `${currentLang.flag} ${currentLang.name}` : targetLang}
              </strong>
            </div>

            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Speaking Style & Emotion:</span>
              <strong style={{ color: '#fff', textTransform: 'capitalize', marginTop: 2, display: 'block' }}>
                {style} • {emotion}
              </strong>
            </div>

            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Speed & Estimated Length:</span>
              <strong style={{ color: '#fff', display: 'flex', alignItems: 'center', gap: 4, marginTop: 2 }}>
                <Clock size={13} color="var(--accent-amber)" /> {speed.toFixed(2)}x (~{estimatedSeconds}s audio)
              </strong>
            </div>
          </div>

          <div>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 4 }}>
              Target Script to Synthesize:
            </span>
            <p style={{
              fontSize: '0.88rem',
              lineHeight: 1.5,
              color: '#f8fafc',
              background: 'rgba(255,255,255,0.03)',
              padding: 12,
              borderRadius: 8,
              border: '1px solid var(--border-glass)',
              maxHeight: 120,
              overflowY: 'auto'
            }}>
              {text || 'No text provided.'}
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
          <button onClick={onClose} className="btn-secondary" style={{ fontSize: '0.85rem' }}>
            Cancel
          </button>
          <button onClick={onConfirm} className="btn-primary" style={{ fontSize: '0.85rem' }}>
            <CheckCircle2 size={16} /> Confirm & Generate Speech
          </button>
        </div>
      </div>
    </div>
  );
}
