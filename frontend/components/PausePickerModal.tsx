'use client';

import React, { useState } from 'react';
import { X, Clock, Plus } from 'lucide-react';

interface PausePickerModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSelectPause: (pauseTag: string) => void;
}

const PRESET_PAUSES = [
  { label: '300ms', value: '[pause 300ms]', desc: 'Short comma breath' },
  { label: '500ms', value: '[pause 500ms]', desc: 'Natural sentence pause' },
  { label: '800ms', value: '[pause 800ms]', desc: 'Emphasis / hesitation' },
  { label: '1s', value: '[pause 1s]', desc: 'Paragraph / dramatic pause' },
  { label: '1.5s', value: '[pause 1.5s]', desc: 'Long suspense pause' },
  { label: '2s', value: '[pause 2s]', desc: 'Extended section break' },
];

export default function PausePickerModal({ isOpen, onClose, onSelectPause }: PausePickerModalProps) {
  const [customMs, setCustomMs] = useState(600);

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 440, padding: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Clock size={18} color="var(--accent-amber)" />
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>Insert Natural Silence / Pause</h3>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 16 }}>
          Choose a silence interval or specify a custom duration. The audio generator will insert genuine acoustic silence at this exact location.
        </p>

        {/* Presets */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 10, marginBottom: 18 }}>
          {PRESET_PAUSES.map((p) => (
            <button
              key={p.value}
              onClick={() => {
                onSelectPause(p.value);
                onClose();
              }}
              className="glass-card"
              style={{
                padding: '12px 14px',
                textAlign: 'left',
                border: '1px solid rgba(245, 158, 11, 0.25)',
                background: 'rgba(245, 158, 11, 0.06)',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--accent-amber)', marginBottom: 2 }}>
                {p.label}
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                {p.desc}
              </div>
            </button>
          ))}
        </div>

        {/* Custom Duration */}
        <div style={{
          background: 'rgba(0,0,0,0.3)',
          padding: 14,
          borderRadius: 12,
          border: '1px solid var(--border-glass)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 12
        }}>
          <div>
            <span style={{ fontSize: '0.8rem', fontWeight: 600, display: 'block' }}>Custom Duration</span>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{customMs} milliseconds</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <input
              type="number"
              min="100"
              max="5000"
              step="100"
              value={customMs}
              onChange={(e) => setCustomMs(Number(e.target.value))}
              style={{ width: 85, padding: '6px 8px', textAlign: 'center', fontSize: '0.85rem' }}
            />
            <button
              onClick={() => {
                onSelectPause(`[pause ${customMs}ms]`);
                onClose();
              }}
              className="btn-primary"
              style={{
                padding: '8px 14px',
                fontSize: '0.8rem',
                background: 'linear-gradient(135deg, #f59e0b, #d97706)'
              }}
            >
              <Plus size={14} /> Insert
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
