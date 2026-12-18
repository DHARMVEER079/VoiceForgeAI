'use client';

import React, { useState } from 'react';
import { X, Play, Pause, Trash2, Download, ExternalLink, Calendar, Clock, Globe } from 'lucide-react';
import { Generation } from '../lib/types';
import { deleteGeneration } from '../lib/api';

interface GenerationHistoryDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  generations: Generation[];
  onSelectGeneration: (gen: Generation) => void;
  onDeleteGeneration: (id: string) => void;
}

export default function GenerationHistoryDrawer({
  isOpen,
  onClose,
  generations,
  onSelectGeneration,
  onDeleteGeneration
}: GenerationHistoryDrawerProps) {
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [audioElem, setAudioElem] = useState<HTMLAudioElement | null>(null);

  if (!isOpen) return null;

  const togglePlay = (gen: Generation) => {
    if (playingId === gen.id) {
      audioElem?.pause();
      setPlayingId(null);
    } else {
      audioElem?.pause();
      const a = new Audio(gen.audioPath);
      a.play().catch(console.error);
      a.onended = () => setPlayingId(null);
      setAudioElem(a);
      setPlayingId(gen.id);
    }
  };

  const handleDelete = async (genId: string) => {
    if (!confirm('Delete this generation?')) return;
    try {
      await deleteGeneration(genId);
      onDeleteGeneration(genId);
    } catch (err: any) {
      alert(err.message || 'Failed to delete');
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 680, padding: 26 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Clock size={20} color="var(--accent-cyan)" />
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>Past Generated Speeches</h3>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 18 }}>
          Stored locally in SQLite database. You can replay, load into studio, regenerate segments, or download.
        </p>

        {/* List */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: '60vh', overflowY: 'auto' }}>
          {generations.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 30, color: 'var(--text-muted)' }}>
              No past generations yet. Click 'Generate Voice' in the studio to make one!
            </div>
          ) : (
            generations.map((g) => (
              <div
                key={g.id}
                className="glass-card"
                style={{
                  padding: 14,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 12
                }}
              >
                {/* Play Button */}
                <button
                  onClick={() => togglePlay(g)}
                  className="btn-primary"
                  style={{
                    width: 36,
                    height: 36,
                    borderRadius: '50%',
                    padding: 0,
                    flexShrink: 0
                  }}
                >
                  {playingId === g.id ? <Pause size={16} /> : <Play size={16} style={{ marginLeft: 2 }} />}
                </button>

                {/* Info */}
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontWeight: 700, fontSize: '0.9rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {g.title}
                    </span>
                    <span className="badge badge-cyan" style={{ fontSize: '0.65rem' }}>
                      {g.targetLanguage.toUpperCase()}
                    </span>
                  </div>

                  <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 2, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                    {g.finalText}
                  </p>

                  <div style={{ display: 'flex', gap: 10, fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 4 }}>
                    <span>Duration: ~{g.duration}s</span>
                    <span>•</span>
                    <span>Style: {g.style}</span>
                    <span>•</span>
                    <span>{new Date(g.createdAt * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                  </div>
                </div>

                {/* Actions */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                  <button
                    onClick={() => {
                      onSelectGeneration(g);
                      onClose();
                    }}
                    className="btn-secondary"
                    style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                    title="Open in Timeline Studio"
                  >
                    Open Studio
                  </button>

                  <a
                    href={g.audioPath}
                    download={`VoiceForge_${g.id}.mp3`}
                    className="btn-secondary"
                    style={{ fontSize: '0.75rem', padding: '6px 8px' }}
                    title="Download Audio"
                  >
                    <Download size={13} />
                  </a>

                  <button
                    onClick={() => handleDelete(g.id)}
                    className="btn-secondary"
                    style={{ fontSize: '0.75rem', padding: '6px 8px', color: 'var(--accent-rose)' }}
                    title="Delete"
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
