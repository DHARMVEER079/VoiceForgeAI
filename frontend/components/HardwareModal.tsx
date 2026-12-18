'use client';

import React from 'react';
import { X, Cpu, HardDrive, Zap, CheckCircle2, ShieldCheck, Server } from 'lucide-react';
import { HardwareInfo, ModelInfo } from '../lib/types';

interface HardwareModalProps {
  isOpen: boolean;
  onClose: () => void;
  hardware: HardwareInfo | null;
  models: ModelInfo[];
}

export default function HardwareModal({ isOpen, onClose, hardware, models }: HardwareModalProps) {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 660, padding: 26 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Cpu size={20} color="var(--accent-cyan)" />
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>Local System & AI Models</h3>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        {/* Hardware Status Card */}
        <div className="glass-card" style={{ padding: 18, marginBottom: 20, borderColor: 'rgba(6, 182, 212, 0.3)' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--accent-cyan)' }}>
              DETECTED HARDWARE CAPABILITY
            </span>
            <span className="badge badge-cyan">
              {hardware?.performanceTier || 'Optimized Local'}
            </span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12, fontSize: '0.82rem' }}>
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Processor:</span>
              <strong style={{ color: '#fff' }}>{hardware?.cpuCores} Cores ({hardware?.logicalCores} Threads)</strong>
            </div>
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>System RAM:</span>
              <strong style={{ color: '#fff' }}>{hardware?.ramTotalGb} GB ({hardware?.ramAvailableGb} GB Available)</strong>
            </div>
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Graphics Accelerator:</span>
              <strong style={{ color: '#fff' }}>{hardware?.gpu}</strong>
            </div>
            <div>
              <span style={{ color: 'var(--text-muted)', display: 'block' }}>Free Local Storage:</span>
              <strong style={{ color: 'var(--accent-emerald)' }}>{hardware?.diskFreeGb} GB Free</strong>
            </div>
          </div>
        </div>

        {/* Installed AI Models */}
        <div style={{ marginBottom: 16 }}>
          <h4 style={{ fontSize: '0.92rem', fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Server size={15} color="var(--accent-violet)" />
            <span>Installed Open-Source AI Engines (₹0 Cost)</span>
          </h4>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {models.map((m) => (
              <div
                key={m.id}
                style={{
                  padding: 12,
                  borderRadius: 10,
                  background: 'rgba(255, 255, 255, 0.02)',
                  border: '1px solid var(--border-glass)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between'
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <strong style={{ fontSize: '0.88rem', color: '#fff' }}>{m.name}</strong>
                    <span className="badge badge-emerald" style={{ fontSize: '0.65rem' }}>{m.status}</span>
                  </div>
                  <p style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                    {m.type} • Engine: {m.engine}
                  </p>
                </div>

                <div style={{ textAlign: 'right', fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                  <div>{m.languages} language(s)</div>
                  <div>~{m.sizeMb} MB</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Privacy Note */}
        <div style={{
          background: 'rgba(16, 185, 129, 0.08)',
          border: '1px solid rgba(16, 185, 129, 0.25)',
          borderRadius: 10,
          padding: '10px 14px',
          fontSize: '0.78rem',
          color: '#a7f3d0',
          display: 'flex',
          alignItems: 'center',
          gap: 8
        }}>
          <ShieldCheck size={16} color="var(--accent-emerald)" />
          <span><strong>100% Local Privacy:</strong> VoiceForge AI operates completely on your machine. No voice recordings or text are sent to external servers.</span>
        </div>
      </div>
    </div>
  );
}
