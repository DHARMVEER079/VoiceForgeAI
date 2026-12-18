'use client';

import React, { useState } from 'react';
import { X, BookOpen, Plus, Trash2, Play } from 'lucide-react';
import { PronunciationRule } from '../lib/types';
import { savePronunciation, deletePronunciation, testPronunciation } from '../lib/api';

interface PronunciationModalProps {
  isOpen: boolean;
  onClose: () => void;
  rules: PronunciationRule[];
  onRuleAdded: (rule: PronunciationRule) => void;
  onRuleDeleted: (id: string) => void;
  voiceId?: string;
  language?: string;
}

export default function PronunciationModal({
  isOpen,
  onClose,
  rules,
  onRuleAdded,
  onRuleDeleted,
  voiceId,
  language
}: PronunciationModalProps) {
  const [word, setWord] = useState('');
  const [spokenAs, setSpokenAs] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [isTesting, setIsTesting] = useState(false);

  if (!isOpen) return null;

  const handleAdd = async () => {
    if (!word.trim() || !spokenAs.trim()) return;
    setIsSaving(true);
    try {
      const created = await savePronunciation(word.trim(), spokenAs.trim());
      onRuleAdded(created);
      setWord('');
      setSpokenAs('');
    } catch (err: any) {
      alert(err.message || 'Failed to add rule');
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deletePronunciation(id);
      onRuleDeleted(id);
    } catch (err: any) {
      alert(err.message || 'Failed to delete');
    }
  };

  const handleTestPronunciation = async () => {
    const sample = spokenAs.trim() || word.trim();
    if (!sample) return;
    setIsTesting(true);
    try {
      const audioUrl = await testPronunciation(sample, voiceId, language);
      const audio = new Audio(`${audioUrl}?t=${Date.now()}`);
      audio.play().catch(console.error);
    } catch (err: any) {
      alert(err.message || 'Test audio failed');
    } finally {
      setIsTesting(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 540, padding: 26 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BookOpen size={20} color="var(--accent-violet)" />
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>Custom Pronunciation Rules</h3>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={18} />
          </button>
        </div>

        <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 16 }}>
          Define custom phonetic substitutions for technical terms or acronyms before speech synthesis (e.g. <code>AI</code> ➔ <code>A.I.</code>, <code>SQL</code> ➔ <code>S-Q-L</code>).
        </p>

        {/* Add rule form */}
        <div style={{ display: 'flex', gap: 10, marginBottom: 20, flexWrap: 'wrap' }}>
          <input
            type="text"
            placeholder="Word (e.g. AI)"
            value={word}
            onChange={(e) => setWord(e.target.value)}
            style={{ flex: 1, minWidth: 120 }}
          />
          <input
            type="text"
            placeholder="Say As (e.g. A.I.)"
            value={spokenAs}
            onChange={(e) => setSpokenAs(e.target.value)}
            style={{ flex: 1, minWidth: 120 }}
          />
          <button
            type="button"
            onClick={handleTestPronunciation}
            disabled={isTesting || (!spokenAs.trim() && !word.trim())}
            className="btn-secondary"
            style={{ padding: '8px 12px', fontSize: '0.82rem' }}
            title="Preview how 'Say As' sounds"
          >
            <Play size={14} /> {isTesting ? 'Testing...' : 'Test'}
          </button>
          <button
            onClick={handleAdd}
            disabled={isSaving || !word || !spokenAs}
            className="btn-primary"
            style={{ padding: '8px 16px', fontSize: '0.82rem' }}
          >
            <Plus size={15} /> Add
          </button>
        </div>

        {/* Rules list */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: '45vh', overflowY: 'auto' }}>
          {rules.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 20, color: 'var(--text-muted)', fontSize: '0.85rem' }}>
              No custom rules added yet.
            </div>
          ) : (
            rules.map((r) => (
              <div
                key={r.id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '8px 14px',
                  borderRadius: 8,
                  background: 'rgba(255,255,255,0.03)',
                  border: '1px solid var(--border-glass)'
                }}
              >
                <div style={{ fontSize: '0.88rem' }}>
                  <strong>{r.word}</strong> <span style={{ color: 'var(--text-muted)' }}>➔</span> <span style={{ color: 'var(--accent-cyan)' }}>{r.spokenAs}</span>
                </div>
                <button
                  onClick={() => handleDelete(r.id)}
                  style={{ background: 'transparent', border: 'none', color: 'var(--accent-rose)', cursor: 'pointer' }}
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
