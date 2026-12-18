'use client';

import React, { useState } from 'react';
import { X, Mic, Trash2, CheckCircle2, Play, Pause, AlertTriangle, Plus } from 'lucide-react';
import { VoiceProfile } from '../lib/types';
import { deleteVoiceProfile } from '../lib/api';

interface VoiceLibraryModalProps {
  isOpen: boolean;
  onClose: () => void;
  voices: VoiceProfile[];
  activeVoiceId: string;
  onSelectVoice: (id: string) => void;
  onOpenRecorder: () => void;
  onVoiceDeleted: (id: string) => void;
}

export default function VoiceLibraryModal({
  isOpen,
  onClose,
  voices,
  activeVoiceId,
  onSelectVoice,
  onOpenRecorder,
  onVoiceDeleted
}: VoiceLibraryModalProps) {
  const [playingPath, setPlayingPath] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  if (!isOpen) return null;

  const togglePlayReference = (path: string) => {
    if (playingPath === path) {
      setPlayingPath(null);
    } else {
      setPlayingPath(path);
      const audio = new Audio(path.startsWith('/') ? path : `/${path}`);
      audio.play().catch(console.error);
      audio.onended = () => setPlayingPath(null);
    }
  };

  const handleDelete = async (voiceId: string) => {
    if (!confirm('Are you sure you want to permanently delete this voice profile and its reference audio files from your disk?')) return;
    setDeletingId(voiceId);
    try {
      await deleteVoiceProfile(voiceId);
      onVoiceDeleted(voiceId);
    } catch (err: any) {
      alert(err.message || 'Failed to delete voice');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 640, padding: 26 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Mic size={20} color="var(--accent-violet)" />
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>Local Voice Library</h3>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 20 }}>
          Manage your saved cloned voice profiles. All vocal references and acoustic embeddings reside strictly on this device.
        </p>

        {/* Voices list */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginBottom: 20 }}>
          {voices.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 30, color: 'var(--text-muted)' }}>
              No custom voices recorded yet. Click below to create your first voice!
            </div>
          ) : (
            voices.map((v) => {
              const isSelected = v.id === activeVoiceId;

              return (
                <div
                  key={v.id}
                  className="glass-card"
                  style={{
                    padding: 16,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    borderColor: isSelected ? 'var(--accent-violet)' : 'var(--border-glass)',
                    background: isSelected ? 'rgba(139, 92, 246, 0.08)' : 'var(--bg-card)'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{
                      width: 40,
                      height: 40,
                      borderRadius: 10,
                      background: 'rgba(139, 92, 246, 0.2)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center'
                    }}>
                      <Mic size={18} color="var(--accent-violet)" />
                    </div>

                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span style={{ fontWeight: 700, fontSize: '0.95rem' }}>{v.name}</span>
                        {isSelected && (
                          <span className="badge badge-violet" style={{ fontSize: '0.65rem' }}>Active</span>
                        )}
                      </div>
                      <div style={{ display: 'flex', gap: 8, fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                        <span>Quality: <strong style={{ color: 'var(--accent-emerald)' }}>{v.qualityScore}%</strong></span>
                        <span>•</span>
                        <span>Clarity: {v.metrics?.speechClarity || 'Good'}</span>
                        <span>•</span>
                        <span>Noise: {v.metrics?.backgroundNoise || 'Low'}</span>
                      </div>
                    </div>
                  </div>

                  {/* Actions */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    {!isSelected && (
                      <button
                        onClick={() => {
                          onSelectVoice(v.id);
                          onClose();
                        }}
                        className="btn-secondary"
                        style={{ fontSize: '0.75rem', padding: '6px 12px' }}
                      >
                        Select
                      </button>
                    )}

                    <button
                      onClick={() => handleDelete(v.id)}
                      disabled={deletingId === v.id}
                      className="btn-secondary"
                      style={{ fontSize: '0.75rem', padding: '6px 8px', color: 'var(--accent-rose)' }}
                      title="Permanently Delete Voice"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Add New Voice Button */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Total voices: {voices.length}
          </span>
          <button
            onClick={() => {
              onClose();
              onOpenRecorder();
            }}
            className="btn-primary"
            style={{ fontSize: '0.85rem' }}
          >
            <Plus size={15} /> Record New Voice Sample
          </button>
        </div>
      </div>
    </div>
  );
}
