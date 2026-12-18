'use client';

import React from 'react';
import { Sparkles, CheckCircle2, Loader2, Music } from 'lucide-react';

interface GenerationProgressProps {
  currentStep: number;
  totalSegments: number;
  currentSegmentIndex: number;
}

export default function GenerationProgress({
  currentStep,
  totalSegments,
  currentSegmentIndex
}: GenerationProgressProps) {
  const steps = [
    { label: 'Preparing script & prosody planning', done: currentStep > 1, active: currentStep === 1 },
    { label: 'Processing language & phonetic alignment', done: currentStep > 2, active: currentStep === 2 },
    { label: 'Loading reference vocal profile', done: currentStep > 3, active: currentStep === 3 },
    {
      label: totalSegments > 0 ? `Synthesizing segment ${Math.min(totalSegments, currentSegmentIndex + 1)} of ${totalSegments}` : 'Synthesizing neural speech segments',
      done: currentStep > 4,
      active: currentStep === 4
    },
    { label: 'Applying pauses & audio mastering', done: currentStep > 5, active: currentStep === 5 }
  ];

  return (
    <div className="glass-card" style={{ padding: 24, textAlign: 'center', borderColor: 'rgba(139, 92, 246, 0.4)' }}>
      <div style={{
        width: 48,
        height: 48,
        borderRadius: 14,
        background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        marginBottom: 16,
        boxShadow: '0 0 30px rgba(139, 92, 246, 0.5)'
      }}>
        <Music size={24} color="#fff" />
      </div>

      <h3 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: 6 }}>
        Generating Your Voice
      </h3>
      <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 20 }}>
        Synthesizing high quality neural speech with your reference voice...
      </p>

      {/* Progress steps */}
      <div style={{ maxWidth: 440, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 10, textAlign: 'left' }}>
        {steps.map((st, idx) => (
          <div
            key={idx}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '10px 14px',
              borderRadius: 10,
              background: st.active ? 'rgba(139, 92, 246, 0.15)' : 'rgba(255,255,255,0.02)',
              border: st.active ? '1px solid rgba(139, 92, 246, 0.4)' : '1px solid var(--border-glass)'
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: '0.85rem' }}>
              {st.done ? (
                <CheckCircle2 size={16} color="var(--accent-emerald)" />
              ) : st.active ? (
                <Loader2 size={16} color="var(--accent-cyan)" className="wave-bar-anim" />
              ) : (
                <span style={{ width: 16, height: 16, borderRadius: '50%', border: '1px solid var(--text-muted)' }} />
              )}
              <span style={{ color: st.active ? '#fff' : st.done ? 'var(--text-secondary)' : 'var(--text-muted)', fontWeight: st.active ? 600 : 400 }}>
                {st.label}
              </span>
            </div>

            {st.done && (
              <span className="badge badge-emerald" style={{ fontSize: '0.65rem' }}>Done</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
