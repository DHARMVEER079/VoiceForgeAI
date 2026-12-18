'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Play, Pause, RotateCcw, Download, Sparkles, RefreshCw, Volume2, Edit2, Check, FileText, Globe } from 'lucide-react';
import { Generation, SpeechSegment, VoicePersona } from '../lib/types';
import { regenerateSegment, exportMultiDubZip } from '../lib/api';

interface AudioTimelinePlayerProps {
  generation: Generation;
  onUpdateGeneration: (updated: Generation) => void;
  personas?: VoicePersona[];
}

export default function AudioTimelinePlayer({ generation, onUpdateGeneration, personas = [] }: AudioTimelinePlayerProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(generation.duration || 10);
  const [playbackRate, setPlaybackRate] = useState(1.0);
  const [zoomLevel, setZoomLevel] = useState(1.0);

  // Segment editing, playback & regeneration
  const [editingSegmentId, setEditingSegmentId] = useState<string | null>(null);
  const [editText, setEditText] = useState('');
  const [regeneratingSegId, setRegeneratingSegId] = useState<string | null>(null);
  const [playingSegId, setPlayingSegId] = useState<string | null>(null);
  const [isExportingZip, setIsExportingZip] = useState(false);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const segAudioRef = useRef<HTMLAudioElement | null>(null);
  const waveformCanvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    setDuration(generation.duration || 10);
    setCurrentTime(0);
    setIsPlaying(false);
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.load();
      audioRef.current.playbackRate = playbackRate;
    }
  }, [generation.id, generation.audioPath, generation.createdAt]);

  // Spacebar play/pause listener
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.code === 'Space' && (e.target as HTMLElement).tagName !== 'TEXTAREA' && (e.target as HTMLElement).tagName !== 'INPUT') {
        e.preventDefault();
        togglePlay();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isPlaying]);

  // Draw Waveform Canvas
  useEffect(() => {
    const canvas = waveformCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const peaks = generation.waveformData && generation.waveformData.length > 0
      ? generation.waveformData
      : Array.from({ length: 100 }, () => 0.15 + Math.random() * 0.7);

    const barWidth = (canvas.width / peaks.length) * 0.75;
    const gap = (canvas.width / peaks.length) * 0.25;
    const progressPct = duration > 0 ? currentTime / duration : 0;

    peaks.forEach((peak, i) => {
      const x = i * (barWidth + gap);
      const h = Math.max(4, peak * (canvas.height - 8));
      const y = (canvas.height - h) / 2;
      const isPast = (i / peaks.length) <= progressPct;

      if (isPast) {
        const gradient = ctx.createLinearGradient(0, y, 0, y + h);
        gradient.addColorStop(0, '#8b5cf6');
        gradient.addColorStop(1, '#06b6d4');
        ctx.fillStyle = gradient;
      } else {
        ctx.fillStyle = 'rgba(255, 255, 255, 0.18)';
      }

      ctx.beginPath();
      ctx.roundRect(x, y, barWidth, h, 3);
      ctx.fill();
    });
  }, [generation.waveformData, currentTime, duration]);

  const togglePlay = () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (isPlaying) {
      audio.pause();
      setIsPlaying(false);
    } else {
      audio.playbackRate = playbackRate;
      audio.play().then(() => setIsPlaying(true)).catch(console.error);
    }
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
    }
  };

  const handleSeek = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const pos = (e.clientX - rect.left) / rect.width;
    const seekTime = pos * duration;
    if (audioRef.current) {
      audioRef.current.currentTime = seekTime;
      setCurrentTime(seekTime);
    }
  };

  const handleRegenerateSegment = async (
    seg: SpeechSegment,
    overrides?: { pauseAfterMs?: number; emotion?: string; speed?: number; voiceId?: string }
  ) => {
    setRegeneratingSegId(seg.id);
    try {
      const updated = await regenerateSegment(generation.id, seg.id, {
        newText: editText.trim() && editingSegmentId === seg.id ? editText.trim() : seg.text,
        pauseAfterMs: overrides?.pauseAfterMs !== undefined ? overrides.pauseAfterMs : seg.pauseAfterMs,
        emotion: overrides?.emotion !== undefined ? overrides.emotion : seg.emotion,
        speed: overrides?.speed !== undefined ? overrides.speed : seg.speed,
        voiceId: overrides?.voiceId !== undefined ? overrides.voiceId : seg.voiceId,
      });
      onUpdateGeneration(updated);
      setEditingSegmentId(null);
    } catch (err: any) {
      alert(err.message || 'Failed to regenerate segment.');
    } finally {
      setRegeneratingSegId(null);
    }
  };

  const togglePlaySegment = (seg: SpeechSegment) => {
    if (!seg.audioPath) return;
    if (playingSegId === seg.id) {
      segAudioRef.current?.pause();
      setPlayingSegId(null);
      return;
    }
    segAudioRef.current?.pause();
    const a = new Audio(`${seg.audioPath}?t=${Date.now()}`);
    a.onended = () => setPlayingSegId(null);
    a.play().catch(console.error);
    segAudioRef.current = a;
    setPlayingSegId(seg.id);
  };

  const downloadSrtSubtitles = () => {
    const segs = generation.segments || [];
    const fmtSrt = (sec: number) => {
      const ms = Math.round((sec % 1) * 1000);
      const totalSec = Math.floor(sec);
      const h = Math.floor(totalSec / 3600);
      const m = Math.floor((totalSec % 3600) / 60);
      const s = totalSec % 60;
      const pad = (v: number, w = 2) => String(v).padStart(w, '0');
      return `${pad(h)}:${pad(m)}:${pad(s)},${pad(ms, 3)}`;
    };
    let cursor = 0.0;
    const lines: string[] = [];
    segs.forEach((seg, i) => {
      const dur = Math.max(0.4, Number(seg.duration || 1.5));
      lines.push(`${i + 1}`);
      lines.push(`${fmtSrt(cursor)} --> ${fmtSrt(cursor + dur)}`);
      lines.push(seg.text);
      lines.push('');
      cursor += dur + (Number(seg.pauseAfterMs || 0) / 1000.0);
    });
    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `VoiceForge_${generation.id}.srt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadVttSubtitles = () => {
    const segs = generation.segments || [];
    const fmtVtt = (sec: number) => {
      const ms = Math.round((sec % 1) * 1000);
      const totalSec = Math.floor(sec);
      const h = Math.floor(totalSec / 3600);
      const m = Math.floor((totalSec % 3600) / 60);
      const s = totalSec % 60;
      const pad = (v: number, w = 2) => String(v).padStart(w, '0');
      return `${pad(h)}:${pad(m)}:${pad(s)}.${pad(ms, 3)}`;
    };
    let cursor = 0.0;
    const lines: string[] = ['WEBVTT', ''];
    segs.forEach((seg) => {
      const dur = Math.max(0.4, Number(seg.duration || 1.5));
      lines.push(`${fmtVtt(cursor)} --> ${fmtVtt(cursor + dur)}`);
      lines.push(seg.text);
      lines.push('');
      cursor += dur + (Number(seg.pauseAfterMs || 0) / 1000.0);
    });
    const blob = new Blob([lines.join('\n')], { type: 'text/vtt;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `VoiceForge_${generation.id}.vtt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportDubZip = async () => {
    setIsExportingZip(true);
    try {
      await exportMultiDubZip(generation.id);
    } catch (err: any) {
      alert(err.message || 'Multi-language ZIP export failed.');
    } finally {
      setIsExportingZip(false);
    }
  };

  const formatTime = (secs: number) => {
    const m = Math.floor(secs / 60);
    const s = Math.floor(secs % 60);
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  return (
    <div className="glass-card" style={{ padding: 22, display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Hidden native audio element */}
      <audio
        ref={audioRef}
        src={`${generation.audioPath}?t=${generation.createdAt || Date.now()}`}
        onTimeUpdate={handleTimeUpdate}
        onEnded={() => setIsPlaying(false)}
        onLoadedMetadata={() => {
          if (audioRef.current) {
            setDuration(audioRef.current.duration);
            audioRef.current.playbackRate = playbackRate;
          }
        }}
      />

      {/* Header & Title */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>{generation.title}</h3>
            <span className="badge badge-emerald" style={{ fontSize: '0.68rem' }}>
              ✓ Generated Audio
            </span>
          </div>
          <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            Language: <strong style={{ color: '#fff' }}>{generation.targetLanguage.toUpperCase()}</strong> • Style: <strong style={{ color: '#fff' }}>{generation.style}</strong> • Emotion: <strong style={{ color: '#fff' }}>{generation.emotion}</strong>
          </p>
        </div>

        {/* Download buttons */}
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <a
            href={generation.audioPath}
            download={`VoiceForge_${generation.id}.mp3`}
            className="btn-secondary"
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            <Download size={14} /> Download MP3
          </a>
          <a
            href={generation.audioPath.replace('.mp3', '.wav')}
            download={`VoiceForge_${generation.id}.wav`}
            className="btn-secondary"
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            <Download size={14} /> Download WAV
          </a>
          <button
            type="button"
            onClick={downloadSrtSubtitles}
            className="btn-secondary"
            style={{ fontSize: '0.8rem', padding: '6px 12px', borderColor: 'rgba(6, 182, 212, 0.35)' }}
            title="Download synced .SRT captions for YouTube/Reels/Premiere"
          >
            <FileText size={14} color="var(--accent-cyan)" /> Download .SRT
          </button>
          <button
            type="button"
            onClick={downloadVttSubtitles}
            className="btn-secondary"
            style={{ fontSize: '0.8rem', padding: '6px 12px', borderColor: 'rgba(6, 182, 212, 0.35)' }}
            title="Download WebVTT (.vtt) captions for HTML5/Web video"
          >
            <FileText size={14} color="var(--accent-cyan)" /> Download .VTT
          </button>
          <button
            type="button"
            onClick={handleExportDubZip}
            disabled={isExportingZip}
            className="btn-secondary"
            style={{ fontSize: '0.8rem', padding: '6px 12px', borderColor: 'rgba(139, 92, 246, 0.4)' }}
            title="Generate & export Hindi + English + Spanish MP3 + SRT/VTT captions ZIP"
          >
            <Globe size={14} color="var(--accent-violet)" /> {isExportingZip ? 'Exporting Dubs...' : 'Batch Dub (.ZIP)'}
          </button>
        </div>
      </div>

      {/* Waveform Scrubber Box */}
      <div
        onClick={handleSeek}
        style={{
          background: 'rgba(0, 0, 0, 0.4)',
          borderRadius: 14,
          padding: '12px 16px',
          cursor: 'pointer',
          position: 'relative',
          border: '1px solid var(--border-glass)'
        }}
      >
        <canvas
          ref={waveformCanvasRef}
          width={800}
          height={65}
          style={{ width: '100%', height: 65, display: 'block' }}
        />

        {/* Playhead Time Badge */}
        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6, fontSize: '0.75rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
          <span>{formatTime(currentTime)}</span>
          <span>{formatTime(duration)}</span>
        </div>
      </div>

      {/* Primary Playback Bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <button
            onClick={togglePlay}
            className="btn-primary"
            style={{
              width: 44,
              height: 44,
              borderRadius: '50%',
              padding: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            {isPlaying ? <Pause size={20} /> : <Play size={20} style={{ marginLeft: 2 }} />}
          </button>

          <button
            onClick={() => {
              if (audioRef.current) audioRef.current.currentTime = 0;
            }}
            className="btn-secondary"
            style={{ padding: '8px 12px' }}
            title="Replay from start"
          >
            <RotateCcw size={15} />
          </button>

          <span className="vf-hide-mobile" style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
            Press <kbd style={{ background: 'rgba(255,255,255,0.1)', padding: '2px 6px', borderRadius: 4, color: '#fff' }}>Space</kbd> to Play / Pause
          </span>
        </div>

        {/* Playback rate & Zoom */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <select
            value={String(playbackRate)}
            onChange={(e) => {
              const rate = Number(e.target.value);
              setPlaybackRate(rate);
              if (audioRef.current) audioRef.current.playbackRate = rate;
            }}
            style={{ padding: '4px 8px', fontSize: '0.78rem' }}
          >
            <option value="0.75">0.75x</option>
            <option value="1">1.0x</option>
            <option value="1.25">1.25x</option>
            <option value="1.5">1.5x</option>
          </select>
        </div>
      </div>

      {/* Sentence-Level Multi-Segment Timeline */}
      <div style={{ marginTop: 10, borderTop: '1px solid var(--border-glass)', paddingTop: 16 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
          <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--accent-cyan)' }}>
            🎙️ Sentence-Level Timeline & Instant Regeneration
          </span>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            Edit or regenerate any individual sentence in ~1s without re-synthesizing the whole speech
          </span>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {generation.segments?.map((seg, idx) => {
            const isEditing = editingSegmentId === seg.id;
            const isRegenerating = regeneratingSegId === seg.id;

            return (
              <div
                key={seg.id || idx}
                className="vf-segment-row"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 12,
                  padding: '10px 14px',
                  borderRadius: 10,
                  background: 'rgba(255,255,255,0.02)',
                  border: isEditing ? '1px solid var(--accent-violet)' : '1px solid var(--border-glass)',
                  transition: 'all 0.2s ease'
                }}
              >
                {/* Sentence Number */}
                <span className="badge badge-violet" style={{ fontSize: '0.7rem', padding: '2px 8px' }}>
                  #{idx + 1}
                </span>

                {/* Sentence Content */}
                <div style={{ flex: 1 }}>
                  {isEditing ? (
                    <input
                      type="text"
                      value={editText}
                      onChange={(e) => setEditText(e.target.value)}
                      style={{ width: '100%', fontSize: '0.9rem' }}
                      autoFocus
                    />
                  ) : (
                    <div style={{ fontSize: '0.92rem', color: '#f8fafc', lineHeight: 1.5 }}>
                      {seg.text}
                    </div>
                  )}

                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4, fontSize: '0.72rem', color: 'var(--text-muted)', flexWrap: 'wrap' }}>
                    <span>Duration: ~{seg.duration || 1.5}s</span>
                    {seg.speakerLabel && (
                      <span className="badge badge-cyan" style={{ fontSize: '0.65rem', padding: '1px 7px' }}>
                        🎭 {seg.speakerLabel}
                      </span>
                    )}
                    <label style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      <span>Pause:</span>
                      <select
                        value={String(seg.pauseAfterMs ?? 300)}
                        disabled={isRegenerating}
                        onChange={(e) => handleRegenerateSegment(seg, { pauseAfterMs: Number(e.target.value) })}
                        style={{ padding: '1px 5px', fontSize: '0.68rem', borderRadius: 6 }}
                      >
                        <option value="140">140ms</option>
                        <option value="230">230ms</option>
                        <option value="300">300ms</option>
                        <option value="420">420ms</option>
                        <option value="520">520ms</option>
                        <option value="680">680ms</option>
                        <option value="1000">1.0s</option>
                        <option value="1500">1.5s</option>
                        <option value="2000">2.0s</option>
                      </select>
                    </label>
                    <label style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      <span>Emotion:</span>
                      <select
                        value={seg.emotion || generation.emotion || 'natural'}
                        disabled={isRegenerating}
                        onChange={(e) => handleRegenerateSegment(seg, { emotion: e.target.value })}
                        style={{ padding: '1px 5px', fontSize: '0.68rem', borderRadius: 6 }}
                      >
                        <option value="natural">Natural</option>
                        <option value="happy">Happy</option>
                        <option value="excited">Excited</option>
                        <option value="warm">Warm</option>
                        <option value="calm">Calm</option>
                        <option value="serious">Serious</option>
                        <option value="dramatic">Dramatic</option>
                        <option value="professional">Professional</option>
                        <option value="sad">Sad</option>
                        <option value="angry">Angry</option>
                      </select>
                    </label>
                    <label style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      <span>Speed:</span>
                      <select
                        value={String(seg.speed ?? generation.speed ?? 1.0)}
                        disabled={isRegenerating}
                        onChange={(e) => handleRegenerateSegment(seg, { speed: Number(e.target.value) })}
                        style={{ padding: '1px 5px', fontSize: '0.68rem', borderRadius: 6 }}
                      >
                        <option value="0.85">0.85x</option>
                        <option value="0.95">0.95x</option>
                        <option value="1">1.0x</option>
                        <option value="1.05">1.05x</option>
                        <option value="1.15">1.15x</option>
                        <option value="1.25">1.25x</option>
                      </select>
                    </label>
                    {personas.length > 0 && (
                      <label style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                        <span>Voice:</span>
                        <select
                          value={seg.voiceId || generation.voiceId}
                          disabled={isRegenerating}
                          onChange={(e) => handleRegenerateSegment(seg, { voiceId: e.target.value })}
                          style={{ padding: '1px 5px', fontSize: '0.68rem', borderRadius: 6, maxWidth: 130 }}
                        >
                          {personas.map((p) => (
                            <option key={p.id} value={p.id}>{p.name}</option>
                          ))}
                        </select>
                      </label>
                    )}
                  </div>
                </div>

                {/* Segment Controls */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  {isEditing ? (
                    <button
                      onClick={() => handleRegenerateSegment(seg)}
                      disabled={isRegenerating}
                      className="btn-primary"
                      style={{ fontSize: '0.75rem', padding: '6px 12px', background: 'linear-gradient(135deg, #10b981, #059669)' }}
                    >
                      {isRegenerating ? <RefreshCw size={12} className="wave-bar-anim" /> : <Check size={13} />}
                      <span>Save & Re-synthesize</span>
                    </button>
                  ) : (
                    <>
                      {seg.audioPath && (
                        <button
                          onClick={() => togglePlaySegment(seg)}
                          className="btn-secondary"
                          style={{
                            fontSize: '0.75rem',
                            padding: '6px 10px',
                            borderColor: playingSegId === seg.id ? 'var(--accent-cyan)' : undefined
                          }}
                          title="Play this sentence only"
                        >
                          {playingSegId === seg.id ? <Pause size={13} color="var(--accent-cyan)" /> : <Play size={13} />}
                        </button>
                      )}
                      <button
                        onClick={() => {
                          setEditingSegmentId(seg.id);
                          setEditText(seg.text);
                        }}
                        className="btn-secondary"
                        style={{ fontSize: '0.75rem', padding: '6px 10px' }}
                        title="Edit text"
                      >
                        <Edit2 size={13} />
                      </button>
                      <button
                        onClick={() => handleRegenerateSegment(seg)}
                        disabled={isRegenerating}
                        className="btn-secondary"
                        style={{ fontSize: '0.75rem', padding: '6px 10px', borderColor: 'rgba(139, 92, 246, 0.4)' }}
                        title="Regenerate this sentence"
                      >
                        {isRegenerating ? (
                          <RefreshCw size={13} className="wave-bar-anim" color="var(--accent-violet)" />
                        ) : (
                          <RefreshCw size={13} color="var(--accent-violet)" />
                        )}
                        <span style={{ color: 'var(--accent-violet)' }}>Regenerate</span>
                      </button>
                    </>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
