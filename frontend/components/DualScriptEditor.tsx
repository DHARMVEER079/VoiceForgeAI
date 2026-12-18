'use client';

import React, { useState, useEffect, useRef } from 'react';
import { ArrowRight, Clock, RefreshCw, Globe, Edit3, ArrowLeftRight, Copy, Check, Undo2, Redo2, Highlighter } from 'lucide-react';
import { translateText } from '../lib/api';
import { LanguageOption } from '../lib/types';
import PausePickerModal from './PausePickerModal';

interface DualScriptEditorProps {
  inputText: string;
  onChangeInputText: (text: string) => void;
  targetLanguage: string;
  onChangeTargetLanguage: (lang: string) => void;
  languages: LanguageOption[];
  mode: 'direct' | 'script';
  onChangeMode: (m: 'direct' | 'script') => void;
  translationStyle: string;
  onChangeTranslationStyle: (style: string) => void;
  translatedText: string;
  onChangeTranslatedText: (text: string) => void;
  detectedLanguage: string;
  onSetDetectedLanguage: (lang: string) => void;
  onTranslatingChange?: (translating: boolean) => void;
  draftSaved?: boolean;
}

export default function DualScriptEditor({
  inputText,
  onChangeInputText,
  targetLanguage,
  onChangeTargetLanguage,
  languages,
  mode,
  onChangeMode,
  translationStyle,
  onChangeTranslationStyle,
  translatedText,
  onChangeTranslatedText,
  detectedLanguage,
  onSetDetectedLanguage,
  onTranslatingChange,
  draftSaved
}: DualScriptEditorProps) {
  const [isTranslating, setIsTranslating] = useState(false);
  const [isPauseModalOpen, setIsPauseModalOpen] = useState(false);
  const [copiedOutput, setCopiedOutput] = useState(false);
  const [undoStack, setUndoStack] = useState<string[]>([]);
  const [redoStack, setRedoStack] = useState<string[]>([]);
  const debounceTimerRef = useRef<any>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  const updateInputWithHistory = (nextVal: string) => {
    if (nextVal !== inputText) {
      setUndoStack(prev => [...prev.slice(-29), inputText]);
      setRedoStack([]);
    }
    onChangeInputText(nextVal);
  };

  const handleUndo = () => {
    if (undoStack.length === 0) return;
    const prevVal = undoStack[undoStack.length - 1];
    setUndoStack(prev => prev.slice(0, -1));
    setRedoStack(prev => [...prev, inputText]);
    onChangeInputText(prevVal);
  };

  const handleRedo = () => {
    if (redoStack.length === 0) return;
    const nextVal = redoStack[redoStack.length - 1];
    setRedoStack(prev => prev.slice(0, -1));
    setUndoStack(prev => [...prev, inputText]);
    onChangeInputText(nextVal);
  };

  const applyEmphasisToSelection = () => {
    const ta = inputRef.current;
    if (!ta) return;
    const start = ta.selectionStart ?? 0;
    const end = ta.selectionEnd ?? 0;
    if (start === end) {
      updateInputWithHistory(`${inputText}${inputText ? ' ' : ''}**important**`);
      return;
    }
    const selected = inputText.slice(start, end);
    const wrapped = selected.startsWith('**') && selected.endsWith('**')
      ? selected.slice(2, -2)
      : `**${selected}**`;
    updateInputWithHistory(inputText.slice(0, start) + wrapped + inputText.slice(end));
  };

  const handleSwapPanels = () => {
    if (!translatedText.trim()) return;
    const prevRight = translatedText;
    onChangeInputText(prevRight);
    onTranslatingChange?.(true);
  };

  const handleCopyOutput = async () => {
    if (!translatedText.trim()) return;
    try {
      await navigator.clipboard.writeText(translatedText);
      setCopiedOutput(true);
      setTimeout(() => setCopiedOutput(false), 1500);
    } catch {}
  };

  // Debounced translation & Hinglish transliteration on typing (400ms)
  useEffect(() => {
    if (!inputText.trim()) {
      onChangeTranslatedText('');
      setIsTranslating(false);
      onTranslatingChange?.(false);
      return;
    }

    setIsTranslating(true);
    onTranslatingChange?.(true);
    clearTimeout(debounceTimerRef.current);

    debounceTimerRef.current = setTimeout(async () => {
      try {
        const res = await translateText(inputText, 'auto', targetLanguage, mode, translationStyle);
        if (res.success) {
          onSetDetectedLanguage(res.detectedLanguage);
          onChangeTranslatedText(res.translatedText);
        }
      } catch (err) {
        console.error('Translation error:', err);
      } finally {
        setIsTranslating(false);
        onTranslatingChange?.(false);
      }
    }, 450);

    return () => clearTimeout(debounceTimerRef.current);
  }, [inputText, targetLanguage, mode, translationStyle]);

  const insertPauseAtCursor = (pauseTag: string) => {
    const textarea = inputRef.current;
    if (!textarea) {
      onChangeInputText(inputText ? `${inputText} ${pauseTag}` : pauseTag);
      return;
    }

    const start = textarea.selectionStart || inputText.length;
    const end = textarea.selectionEnd || inputText.length;
    const before = inputText.substring(0, start);
    const after = inputText.substring(end);
    const newText = `${before} ${pauseTag} ${after}`.trim();
    onChangeInputText(newText);
  };

  const currentLangObj = languages.find(l => l.code === targetLanguage) || languages[0];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Visual Journey Stepper */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        flexWrap: 'wrap',
        gap: 10,
        background: 'rgba(255, 255, 255, 0.02)',
        padding: '10px 14px',
        borderRadius: 12,
        border: '1px solid var(--border-glass)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.8rem', fontWeight: 600 }}>
          <span className="badge badge-violet" style={{ fontSize: '0.68rem' }}>Step 1</span>
          <span>Your Natural Input</span>
          <span className="badge badge-cyan" style={{ fontSize: '0.65rem' }}>{detectedLanguage}</span>
        </div>

        <ArrowRight size={14} color="var(--text-muted)" />

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.8rem', fontWeight: 600 }}>
          <span className="badge badge-amber" style={{ fontSize: '0.68rem' }}>Step 2</span>
          <span>{mode === 'script' ? 'AI Script Generator' : 'Semantic Transliteration'}</span>
        </div>

        <ArrowRight size={14} color="var(--text-muted)" />

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.8rem', fontWeight: 600 }}>
          <span className="badge badge-emerald" style={{ fontSize: '0.68rem' }}>Step 3</span>
          <span>Target Speech ({currentLangObj?.name.split(' ')[0] || 'Hindi'})</span>
        </div>
      </div>

      {/* Two-Panel Dual Editor */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 320px), 1fr))', gap: 16 }}>
        {/* Left Panel: Natural Input */}
        <div className="glass-card" style={{ padding: 18, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          {/* Header & Mode Toggle */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ fontWeight: 700, fontSize: '0.9rem' }}>What do you want to say?</span>
              <span className="badge badge-violet" style={{ fontSize: '0.68rem' }}>
                {detectedLanguage}
              </span>
            </div>

            {/* Mode selector */}
            <div style={{ display: 'flex', background: 'rgba(0,0,0,0.3)', borderRadius: 8, padding: 2 }}>
              <button
                onClick={() => onChangeMode('direct')}
                style={{
                  padding: '4px 10px',
                  borderRadius: 6,
                  border: 'none',
                  background: mode === 'direct' ? 'var(--accent-violet)' : 'transparent',
                  color: mode === 'direct' ? '#fff' : 'var(--text-secondary)',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                Speak My Text
              </button>
              <button
                onClick={() => onChangeMode('script')}
                style={{
                  padding: '4px 10px',
                  borderRadius: 6,
                  border: 'none',
                  background: mode === 'script' ? 'var(--accent-violet)' : 'transparent',
                  color: mode === 'script' ? '#fff' : 'var(--text-secondary)',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                Create Script
              </button>
            </div>
          </div>

          {/* Text Area */}
          <textarea
            ref={inputRef}
            value={inputText}
            onChange={(e) => updateInputWithHistory(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
                e.preventDefault();
                if (e.shiftKey) handleRedo();
                else handleUndo();
              }
            }}
            placeholder={
              mode === 'script'
                ? "e.g. Mujhe ek energetic YouTube intro chahiye about AI jisme audience ko welcome karun..."
                : "Type naturally in Hinglish, English, Hindi, or use 'Host:' / 'Guest:' dialogue lines..."
            }
            style={{
              width: '100%',
              minHeight: 180,
              resize: 'vertical',
              lineHeight: 1.6,
              fontSize: '0.95rem',
              marginBottom: 10
            }}
          />

          {/* Editor Footer Tools */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 'auto', paddingTop: 8, flexWrap: 'wrap', gap: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
              <button
                type="button"
                onClick={() => setIsPauseModalOpen(true)}
                className="btn-secondary"
                style={{ fontSize: '0.78rem', padding: '6px 12px', borderColor: 'rgba(245, 158, 11, 0.4)' }}
              >
                <Clock size={13} color="var(--accent-amber)" />
                <span>+ Insert Pause</span>
              </button>

              <button
                type="button"
                onClick={applyEmphasisToSelection}
                className="btn-secondary"
                style={{ fontSize: '0.75rem', padding: '6px 10px', borderColor: 'rgba(139, 92, 246, 0.35)' }}
                title="Select text and click to emphasize it when spoken"
              >
                <Highlighter size={13} color="var(--accent-violet)" />
                <span>Emphasize</span>
              </button>

              <button
                type="button"
                onClick={handleUndo}
                disabled={undoStack.length === 0}
                className="btn-secondary"
                style={{ fontSize: '0.75rem', padding: '6px 8px', opacity: undoStack.length === 0 ? 0.45 : 1 }}
                title="Undo (Ctrl+Z)"
              >
                <Undo2 size={13} />
              </button>

              <button
                type="button"
                onClick={handleRedo}
                disabled={redoStack.length === 0}
                className="btn-secondary"
                style={{ fontSize: '0.75rem', padding: '6px 8px', opacity: redoStack.length === 0 ? 0.45 : 1 }}
                title="Redo (Ctrl+Shift+Z)"
              >
                <Redo2 size={13} />
              </button>

              {!inputText.trim() ? (
                <button
                  type="button"
                  onClick={() => updateInputWithHistory('Aaj hum artificial intelligence ke baare mein baat karenge. Ye technology bahut interesting hai.')}
                  className="btn-secondary"
                  style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                >
                  Load Example
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    updateInputWithHistory('');
                    onChangeTranslatedText('');
                  }}
                  className="btn-secondary"
                  style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                >
                  Clear
                </button>
              )}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              {draftSaved && (
                <span style={{ fontSize: '0.7rem', color: 'var(--accent-emerald)', fontWeight: 600 }}>
                  ✓ Draft Saved
                </span>
              )}
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                {inputText.length} characters • ~{inputText.trim() ? Math.max(1, Math.round(inputText.split(/\s+/).filter(Boolean).length / 2.5)) : 0}s spoken
              </span>
            </div>
          </div>
        </div>

        {/* Right Panel: Live Target Preview */}
        <div className="glass-card" style={{ padding: 18, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          {/* Target Language Header */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <Globe size={15} color="var(--accent-cyan)" />
              <span style={{ fontWeight: 700, fontSize: '0.9rem' }}>Live Target Speech Preview</span>
              {isTranslating && (
                <RefreshCw size={13} className="wave-bar-anim" color="var(--accent-cyan)" />
              )}
            </div>

            {/* Target Language Dropdown */}
            <div style={{ display: 'flex', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
              <select
                value={targetLanguage}
                onChange={(e) => onChangeTargetLanguage(e.target.value)}
                style={{ padding: '4px 8px', fontSize: '0.78rem', borderRadius: 8 }}
              >
                {languages.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.flag} {l.name}
                  </option>
                ))}
              </select>

              <select
                value={translationStyle}
                onChange={(e) => onChangeTranslationStyle(e.target.value)}
                style={{ padding: '4px 8px', fontSize: '0.78rem', borderRadius: 8 }}
              >
                <option value="natural">Natural Style</option>
                <option value="professional">Professional</option>
                <option value="casual">Casual / Conversational</option>
                <option value="literal">Literal</option>
              </select>

              <button
                type="button"
                onClick={handleSwapPanels}
                disabled={!translatedText.trim()}
                className="btn-secondary"
                style={{ padding: '5px 8px', fontSize: '0.72rem' }}
                title="Move translated output to left input"
              >
                <ArrowLeftRight size={13} />
              </button>

              <button
                type="button"
                onClick={handleCopyOutput}
                disabled={!translatedText.trim()}
                className="btn-secondary"
                style={{ padding: '5px 8px', fontSize: '0.72rem' }}
                title="Copy translated script"
              >
                {copiedOutput ? <Check size={13} color="var(--accent-emerald)" /> : <Copy size={13} />}
              </button>
            </div>
          </div>

          {/* Live Output Text Area (Editable) */}
          <textarea
            value={translatedText}
            onChange={(e) => onChangeTranslatedText(e.target.value)}
            placeholder="Live translated / transliterated speech script will appear here in real-time..."
            style={{
              width: '100%',
              minHeight: 180,
              resize: 'vertical',
              lineHeight: 1.7,
              fontSize: '1rem',
              marginBottom: 10,
              background: 'rgba(6, 182, 212, 0.03)',
              borderColor: 'rgba(6, 182, 212, 0.2)'
            }}
          />

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 'auto', paddingTop: 8 }}>
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
              <Edit3 size={11} style={{ display: 'inline', marginRight: 4 }} />
              Live editable • Engine: {currentLangObj?.engine || 'Indic / Chatterbox'}
            </span>
            <span className="badge badge-cyan" style={{ fontSize: '0.68rem' }}>
              ✓ Ready for Synthesis
            </span>
          </div>
        </div>
      </div>

      <PausePickerModal
        isOpen={isPauseModalOpen}
        onClose={() => setIsPauseModalOpen(false)}
        onSelectPause={insertPauseAtCursor}
      />
    </div>
  );
}
