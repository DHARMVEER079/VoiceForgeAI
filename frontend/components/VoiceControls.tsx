'use client';

import React from 'react';
import { Volume2, Music, Users } from 'lucide-react';
import { VoiceProfile, VoicePersona } from '../lib/types';

interface VoiceControlsProps {
  voices: VoiceProfile[];
  personas: VoicePersona[];
  selectedVoiceId: string;
  onSelectVoiceId: (id: string) => void;
  onOpenRecorder: () => void;
  onOpenPersonaModal: () => void;
  speakingStyle: string;
  onChangeSpeakingStyle: (s: string) => void;
  emotion: string;
  onChangeEmotion: (e: string) => void;
  emotionIntensity: number;
  onChangeEmotionIntensity: (val: number) => void;
  speed: number;
  onChangeSpeed: (val: number) => void;
  pitch: number;
  onChangePitch: (val: number) => void;
  naturalness: number;
  onChangeNaturalness: (val: number) => void;
  multiSpeaker: boolean;
  onChangeMultiSpeaker: (val: boolean) => void;
  backgroundAmbience: string;
  onChangeBackgroundAmbience: (val: string) => void;
  ambienceVolume: number;
  onChangeAmbienceVolume: (val: number) => void;
  isAdvancedMode: boolean;
}

const SPEAKING_STYLES = [
  'Conversational',
  'Storytelling',
  'Poetic',
  'Audiobook',
  'Whisper',
  'Documentary',
  'Motivational',
  'Cinema Trailer',
  'Bedtime Story',
  'Meditative',
  'Podcast',
  'YouTube',
  'Narration',
  'News',
  'Educational',
  'Radio Host',
  'Dramatic',
  'Casual',
  'Professional'
];

const EMOTIONS = [
  'Natural',
  'Warm',
  'Emotional',
  'Whispering',
  'Poetic',
  'Happy',
  'Excited',
  'Inspirational',
  'Sad',
  'Melancholic',
  'Calm',
  'Gentle',
  'Dramatic',
  'Mysterious',
  'Triumphant',
  'Playful',
  'Serious',
  'Angry',
  'Professional'
];

export default function VoiceControls({
  voices,
  personas,
  selectedVoiceId,
  onSelectVoiceId,
  onOpenPersonaModal,
  speakingStyle,
  onChangeSpeakingStyle,
  emotion,
  onChangeEmotion,
  emotionIntensity,
  onChangeEmotionIntensity,
  speed,
  onChangeSpeed,
  pitch,
  onChangePitch,
  naturalness,
  onChangeNaturalness,
  multiSpeaker,
  onChangeMultiSpeaker,
  backgroundAmbience,
  onChangeBackgroundAmbience,
  ambienceVolume,
  onChangeAmbienceVolume,
  isAdvancedMode
}: VoiceControlsProps) {
  return (
    <div className="glass-card" style={{ padding: 20, display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Row 1: Spacious Voice Selector + Speaking Style + Emotion */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 240px), 1fr))',
        gap: 16,
        alignItems: 'end'
      }}>
        {/* Voice Persona Selector (generous width, never overlaps neighbor) */}
        <div style={{ minWidth: 0 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8, gap: 10, flexWrap: 'wrap' }}>
            <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
              AI Voice Persona
            </label>
            <button
              type="button"
              onClick={onOpenPersonaModal}
              style={{
                background: 'rgba(6, 182, 212, 0.1)',
                border: '1px solid rgba(6, 182, 212, 0.25)',
                borderRadius: 999,
                padding: '2px 10px',
                color: 'var(--accent-cyan)',
                fontSize: '0.72rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: 5,
                whiteSpace: 'nowrap'
              }}
            >
              <Volume2 size={12} /> Browse All ({personas.length})
            </button>
          </div>

          <div style={{ display: 'flex', gap: 8, minWidth: 0 }}>
            <select
              value={selectedVoiceId}
              onChange={(e) => onSelectVoiceId(e.target.value)}
              style={{ flex: 1, minWidth: 0, width: '100%', fontWeight: 500, height: 42 }}
            >
              <optgroup label="🌟 AI Voice Personas (Hindi, English & Multilingual)">
                {personas.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.gender === 'male' ? '👨' : '👩'} {p.name} — {p.tone.split('&')[0]}
                  </option>
                ))}
              </optgroup>

              {voices.length > 0 && (
                <optgroup label="🎙️ My Cloned Voices">
                  {voices.map((v) => (
                    <option key={v.id} value={v.id}>
                      🎙️ {v.name} ({v.qualityScore}% Quality)
                    </option>
                  ))}
                </optgroup>
              )}
            </select>

            <button
              type="button"
              onClick={onOpenPersonaModal}
              className="btn-secondary"
              style={{ fontSize: '0.78rem', padding: '0 14px', height: 42, whiteSpace: 'nowrap', borderColor: 'rgba(6, 182, 212, 0.35)' }}
              title="Preview all voices with audio samples"
            >
              <Volume2 size={14} color="var(--accent-cyan)" /> Samples
            </button>
          </div>
        </div>

        {/* Speaking Style */}
        <div style={{ minWidth: 0 }}>
          <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: 8 }}>
            Speaking Style
          </label>
          <select
            value={speakingStyle}
            onChange={(e) => onChangeSpeakingStyle(e.target.value)}
            style={{ width: '100%', height: 42 }}
          >
            {SPEAKING_STYLES.map((st) => (
              <option key={st} value={st.toLowerCase()}>
                {st}
              </option>
            ))}
          </select>
        </div>

        {/* Emotion */}
        <div style={{ minWidth: 0 }}>
          <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'block', marginBottom: 8 }}>
            Emotion & Expression
          </label>
          <select
            value={emotion}
            onChange={(e) => onChangeEmotion(e.target.value)}
            style={{ width: '100%', height: 42 }}
          >
            {EMOTIONS.map((em) => (
              <option key={em} value={em.toLowerCase()}>
                {em}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Row 2: Dedicated Prosody Sliders */}
      <div style={{
        borderTop: '1px solid var(--border-glass)',
        paddingTop: 16,
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 200px), 1fr))',
        gap: 16
      }}>
        {/* Speed */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
              Speed
            </label>
            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--accent-cyan)' }}>
              {speed.toFixed(2)}x
            </span>
          </div>
          <input
            type="range"
            min="0.6"
            max="1.8"
            step="0.05"
            value={speed}
            onChange={(e) => onChangeSpeed(Number(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent-cyan)' }}
          />
        </div>

        {isAdvancedMode && (
          <>
            {/* Emotion Intensity */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                  Emotion Intensity
                </label>
                <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--accent-violet)' }}>
                  {Math.round(emotionIntensity * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0.1"
                max="1.0"
                step="0.05"
                value={emotionIntensity}
                onChange={(e) => onChangeEmotionIntensity(Number(e.target.value))}
                style={{ width: '100%', accentColor: 'var(--accent-violet)' }}
              />
            </div>

            {/* Pitch */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                  Vocal Pitch
                </label>
                <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--accent-amber)' }}>
                  {pitch > 1.0 ? `+${Math.round((pitch - 1) * 100)}%` : pitch < 1.0 ? `-${Math.round((1 - pitch) * 100)}%` : 'Standard'}
                </span>
              </div>
              <input
                type="range"
                min="0.8"
                max="1.3"
                step="0.02"
                value={pitch}
                onChange={(e) => onChangePitch(Number(e.target.value))}
                style={{ width: '100%', accentColor: 'var(--accent-amber)' }}
              />
            </div>

            {/* Naturalness / Cadence */}
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                  Natural Speech Cadence
                </label>
                <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--accent-emerald)' }}>
                  {Math.round(naturalness * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0.2"
                max="1.0"
                step="0.05"
                value={naturalness}
                onChange={(e) => onChangeNaturalness(Number(e.target.value))}
                style={{ width: '100%', accentColor: 'var(--accent-emerald)' }}
              />
            </div>
          </>
        )}
      </div>

      {/* Row 3 (Studio Mode): Multi-Speaker Casting & Background Ambience Mixer */}
      {isAdvancedMode && (
        <div style={{
          borderTop: '1px solid var(--border-glass)',
          paddingTop: 16,
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 220px), 1fr))',
          gap: 16,
          alignItems: 'center'
        }}>
          {/* Multi-Speaker Dialogue Casting */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: multiSpeaker ? 'rgba(139, 92, 246, 0.12)' : 'rgba(255,255,255,0.02)',
            border: multiSpeaker ? '1px solid rgba(139, 92, 246, 0.45)' : '1px solid var(--border-glass)',
            borderRadius: 10,
            padding: '10px 14px',
            gap: 12
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Users size={16} color={multiSpeaker ? 'var(--accent-violet)' : 'var(--text-secondary)'} />
              <div>
                <div style={{ fontSize: '0.8rem', fontWeight: 600, color: '#fff' }}>
                  Multi-Voice Dialogue Mode
                </div>
                <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                  Auto-cast characters & Host/Guest lines
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => onChangeMultiSpeaker(!multiSpeaker)}
              style={{
                padding: '5px 12px',
                borderRadius: 999,
                border: 'none',
                background: multiSpeaker ? 'var(--accent-violet)' : 'rgba(255,255,255,0.1)',
                color: '#fff',
                fontSize: '0.74rem',
                fontWeight: 700,
                cursor: 'pointer'
              }}
            >
              {multiSpeaker ? 'ON' : 'OFF'}
            </button>
          </div>

          {/* Background Ambience Selector */}
          <div>
            <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
              <Music size={13} color="var(--accent-cyan)" /> Background Sound Bed (Auto-Ducked)
            </label>
            <select
              value={backgroundAmbience}
              onChange={(e) => onChangeBackgroundAmbience(e.target.value)}
              style={{ width: '100%', height: 40 }}
            >
              <option value="none">None (Clean Dry Studio Voice)</option>
              <option value="soft_piano">🎹 Soft Felt Piano (Stories & Poetry)</option>
              <option value="warm_lofi">🎧 Warm Lo-Fi Pad (Podcast & Vlogs)</option>
              <option value="night_rain">🌧️ Night Rain & Breeze (Bedtime & Calm)</option>
              <option value="cinematic_pad">🎬 Cinematic Strings Pad (Trailers & Motivation)</option>
            </select>
          </div>

          {/* Ambience Volume */}
          <div style={{ opacity: backgroundAmbience === 'none' ? 0.45 : 1 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
              <label style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                Music Bed Level
              </label>
              <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--accent-cyan)' }}>
                {Math.round(ambienceVolume * 100)}%
              </span>
            </div>
            <input
              type="range"
              min="0.05"
              max="0.45"
              step="0.02"
              disabled={backgroundAmbience === 'none'}
              value={ambienceVolume}
              onChange={(e) => onChangeAmbienceVolume(Number(e.target.value))}
              style={{ width: '100%', accentColor: 'var(--accent-cyan)' }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
