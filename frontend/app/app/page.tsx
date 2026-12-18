'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Mic, Sparkles, Volume2 } from 'lucide-react';
import Header from '../../components/Header';
import VoiceRecorderModal from '../../components/VoiceRecorderModal';
import VoicePersonaModal from '../../components/VoicePersonaModal';
import DualScriptEditor from '../../components/DualScriptEditor';
import VoiceControls from '../../components/VoiceControls';
import PreGenReviewModal from '../../components/PreGenReviewModal';
import GenerationProgress from '../../components/GenerationProgress';
import AudioTimelinePlayer from '../../components/AudioTimelinePlayer';
import VoiceLibraryModal from '../../components/VoiceLibraryModal';
import GenerationHistoryDrawer from '../../components/GenerationHistoryDrawer';
import HardwareModal from '../../components/HardwareModal';
import PronunciationModal from '../../components/PronunciationModal';

import {
  AuthUser,
  fetchCurrentUser,
  logoutUser,
  fetchVoices,
  fetchPersonas,
  fetchGenerations,
  fetchLanguages,
  fetchHardware,
  fetchModels,
  fetchPronunciations,
  generateSpeech
} from '../../lib/api';
import { VoiceProfile, VoicePersona, Generation, LanguageOption, HardwareInfo, ModelInfo, PronunciationRule } from '../../lib/types';

export default function StudioAppPage() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [authChecked, setAuthChecked] = useState<boolean>(false);

  // App Data State
  const [voices, setVoices] = useState<VoiceProfile[]>([]);
  const [personas, setPersonas] = useState<VoicePersona[]>([]);
  const [activeVoiceId, setActiveVoiceId] = useState<string>('persona_aarav');
  const [generations, setGenerations] = useState<Generation[]>([]);
  const [activeGeneration, setActiveGeneration] = useState<Generation | null>(null);
  const [languages, setLanguages] = useState<LanguageOption[]>([]);
  const [hardware, setHardware] = useState<HardwareInfo | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [pronunciations, setPronunciations] = useState<PronunciationRule[]>([]);

  // Studio Inputs
  const [inputText, setInputText] = useState<string>('');
  const [detectedLanguage, setDetectedLanguage] = useState<string>('Auto Detect');
  const [targetLanguage, setTargetLanguage] = useState<string>('hi');
  const [translatedText, setTranslatedText] = useState<string>('');
  const [mode, setMode] = useState<'direct' | 'script'>('direct');
  const [translationStyle, setTranslationStyle] = useState<string>('natural');

  // Voice Tuning (warm, expressive storytelling defaults out of the box)
  const [speakingStyle, setSpeakingStyle] = useState<string>('storytelling');
  const [emotion, setEmotion] = useState<string>('warm');
  const [emotionIntensity, setEmotionIntensity] = useState<number>(0.7);
  const [speed, setSpeed] = useState<number>(1.0);
  const [pitch, setPitch] = useState<number>(1.0);
  const [naturalness, setNaturalness] = useState<number>(0.85);
  const [multiSpeaker, setMultiSpeaker] = useState<boolean>(false);
  const [backgroundAmbience, setBackgroundAmbience] = useState<string>('none');
  const [ambienceVolume, setAmbienceVolume] = useState<number>(0.18);
  const [draftSaved, setDraftSaved] = useState<boolean>(false);

  // UI Modes & Modals
  const [isAdvancedMode, setIsAdvancedMode] = useState<boolean>(true);
  const [isPersonaModalOpen, setIsPersonaModalOpen] = useState<boolean>(false);
  const [isRecorderOpen, setIsRecorderOpen] = useState<boolean>(false);
  const [isVoiceLibraryOpen, setIsVoiceLibraryOpen] = useState<boolean>(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState<boolean>(false);
  const [isHardwareOpen, setIsHardwareOpen] = useState<boolean>(false);
  const [isPronunciationOpen, setIsPronunciationOpen] = useState<boolean>(false);
  const [isPreGenOpen, setIsPreGenOpen] = useState<boolean>(false);

  // Generation Progress
  const [isTargetTranslating, setIsTargetTranslating] = useState<boolean>(false);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [currentStep, setCurrentStep] = useState<number>(1);
  const [totalSegments, setTotalSegments] = useState<number>(3);
  const [currentSegmentIndex, setCurrentSegmentIndex] = useState<number>(0);

  // Verify session on mount before loading Studio
  useEffect(() => {
    let active = true;
    fetchCurrentUser()
      .then((u) => {
        if (!active) return;
        if (!u) {
          router.replace('/login');
          return;
        }
        setUser(u);
        setAuthChecked(true);
        try {
          const saved = localStorage.getItem('voiceforge_draft_v1');
          if (saved) {
            const d = JSON.parse(saved);
            if (typeof d.inputText === 'string') setInputText(d.inputText);
            if (typeof d.translatedText === 'string') setTranslatedText(d.translatedText);
            if (typeof d.targetLanguage === 'string') setTargetLanguage(d.targetLanguage);
            if (typeof d.speakingStyle === 'string') setSpeakingStyle(d.speakingStyle);
            if (typeof d.emotion === 'string') setEmotion(d.emotion);
            if (typeof d.activeVoiceId === 'string') setActiveVoiceId(d.activeVoiceId);
            if (typeof d.multiSpeaker === 'boolean') setMultiSpeaker(d.multiSpeaker);
            if (typeof d.backgroundAmbience === 'string') setBackgroundAmbience(d.backgroundAmbience);
            if (typeof d.ambienceVolume === 'number') setAmbienceVolume(d.ambienceVolume);
          }
        } catch {}
        loadInitialData();
      })
      .catch(() => {
        if (active) router.replace('/login');
      });
    return () => {
      active = false;
    };
  }, [router]);

  // Auto-save Draft to localStorage
  useEffect(() => {
    const t = setTimeout(() => {
      try {
        localStorage.setItem('voiceforge_draft_v1', JSON.stringify({
          inputText,
          translatedText,
          targetLanguage,
          speakingStyle,
          emotion,
          activeVoiceId,
          multiSpeaker,
          backgroundAmbience,
          ambienceVolume
        }));
        if (inputText.trim() || translatedText.trim()) {
          setDraftSaved(true);
        }
      } catch {}
    }, 600);
    return () => clearTimeout(t);
  }, [inputText, translatedText, targetLanguage, speakingStyle, emotion, activeVoiceId, multiSpeaker, backgroundAmbience, ambienceVolume]);

  // Keyboard shortcut: Ctrl/Cmd + Enter to trigger generate
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        if (!isGenerating && (inputText.trim() || translatedText.trim())) {
          handleStartGeneration();
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [
    isGenerating, inputText, translatedText, isTargetTranslating,
    activeVoiceId, targetLanguage, mode, translationStyle,
    emotion, emotionIntensity, speakingStyle, speed, pitch, naturalness,
    multiSpeaker, backgroundAmbience, ambienceVolume
  ]);

  const loadInitialData = async () => {
    try {
      const [v, pers, g, l, h, m, p] = await Promise.all([
        fetchVoices(),
        fetchPersonas(),
        fetchGenerations(),
        fetchLanguages(),
        fetchHardware(),
        fetchModels(),
        fetchPronunciations()
      ]);

      setVoices(v);
      setPersonas(pers);
      const savedDraft = (() => {
        try { return JSON.parse(localStorage.getItem('voiceforge_draft_v1') || '{}'); } catch { return {}; }
      })();
      if (savedDraft?.activeVoiceId && (pers.some(item => item.id === savedDraft.activeVoiceId) || v.some(item => item.id === savedDraft.activeVoiceId))) {
        setActiveVoiceId(savedDraft.activeVoiceId);
      } else if (pers.length > 0) {
        setActiveVoiceId(pers[0].id);
      } else if (v.length > 0) {
        const def = v.find(item => item.isDefault) || v[0];
        setActiveVoiceId(def.id);
      }

      setGenerations(g);
      setLanguages(l);
      setHardware(h);
      setModels(m);
      setPronunciations(p);
    } catch (err) {
      console.error('Failed to load initial data:', err);
    }
  };

  const handleLogout = async () => {
    await logoutUser();
    router.replace('/login');
  };

  const handleStartGeneration = async () => {
    setIsPreGenOpen(false);
    setIsGenerating(true);
    setCurrentStep(1);
    setCurrentSegmentIndex(0);
    setTotalSegments(1);

    try {
      const targetScriptToSynthesize = (!isTargetTranslating && translatedText.trim())
        ? translatedText.trim()
        : undefined;

      const res = await generateSpeech(
        {
          voiceId: activeVoiceId,
          inputText: inputText.trim() ? inputText : (translatedText || ''),
          targetText: targetScriptToSynthesize,
          sourceLanguage: 'auto',
          targetLanguage,
          mode,
          translationStyle,
          emotion,
          emotionIntensity,
          speakingStyle,
          speed,
          pitch,
          naturalness,
          multiSpeaker,
          backgroundAmbience,
          ambienceVolume
        },
        (step, completed, total) => {
          setCurrentStep(step);
          setCurrentSegmentIndex(completed);
          setTotalSegments(Math.max(1, total));
        }
      );

      setCurrentStep(5);
      setTimeout(() => {
        setIsGenerating(false);
        setActiveGeneration(res);
        setGenerations(prev => [res, ...prev.filter(x => x.id !== res.id)]);
      }, 300);
    } catch (err: any) {
      setIsGenerating(false);
      alert(err.message || 'Generation failed.');
    }
  };

  if (!authChecked) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
        <div style={{ textAlign: 'center' }}>
          <Sparkles size={28} color="var(--accent-violet)" style={{ marginBottom: 10 }} />
          <div>Loading VoiceForge Studio...</div>
        </div>
      </div>
    );
  }

  const currentPersona = personas.find(p => p.id === activeVoiceId);
  const currentCustom = voices.find(v => v.id === activeVoiceId);
  const activeVoiceName = currentPersona ? currentPersona.name : (currentCustom ? currentCustom.name : 'Aarav (आरव)');
  const effectiveScriptText = (!isTargetTranslating && translatedText.trim()) ? translatedText.trim() : inputText.trim();
  const estimatedSeconds = Math.max(1, Math.round(effectiveScriptText.split(/\s+/).filter(Boolean).length / 2.5));

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Header
        voices={voices}
        personas={personas}
        activeVoiceId={activeVoiceId}
        onSelectVoice={setActiveVoiceId}
        onOpenRecorder={() => setIsRecorderOpen(true)}
        onOpenPersonaModal={() => setIsPersonaModalOpen(true)}
        onOpenVoiceLibrary={() => setIsVoiceLibraryOpen(true)}
        onOpenHistory={() => setIsHistoryOpen(true)}
        onOpenHardware={() => setIsHardwareOpen(true)}
        onOpenPronunciation={() => setIsPronunciationOpen(true)}
        isAdvancedMode={isAdvancedMode}
        onToggleAdvancedMode={() => setIsAdvancedMode(!isAdvancedMode)}
        hardware={hardware}
        user={user}
        onLogout={handleLogout}
      />

      {/* Main Studio Content */}
      <main className="vf-main" style={{ maxWidth: 1400, margin: '0 auto', padding: '24px 20px', width: '100%', display: 'flex', flexDirection: 'column', gap: 20 }}>
        {/* Active Voice Info Bar */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'rgba(255,255,255,0.02)',
          padding: '12px 18px',
          borderRadius: 12,
          border: '1px solid var(--border-glass)',
          flexWrap: 'wrap',
          gap: 12
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{
              width: 36,
              height: 36,
              borderRadius: 10,
              background: currentPersona?.avatarColor || 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
              fontSize: '1rem',
              fontWeight: 700
            }}>
              {currentPersona ? currentPersona.name.charAt(0) : <Mic size={18} />}
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontWeight: 700, fontSize: '0.95rem' }}>
                  {activeVoiceName}
                </span>
                {currentPersona && (
                  <span className={`badge ${currentPersona.gender === 'male' ? 'badge-cyan' : 'badge-violet'}`} style={{ fontSize: '0.68rem' }}>
                    {currentPersona.gender === 'male' ? 'Male' : 'Female'} • {currentPersona.accent}
                  </span>
                )}
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                {currentPersona ? `Tone: ${currentPersona.tone} • Best for: ${currentPersona.bestFor}` : 'Custom Cloned Profile'}
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              onClick={() => setIsPersonaModalOpen(true)}
              className="btn-primary"
              style={{ fontSize: '0.78rem', padding: '6px 14px', background: 'linear-gradient(135deg, #06b6d4, #0284c7)' }}
            >
              <Volume2 size={14} /> Browse Voices ({personas.length})
            </button>
            <button
              onClick={() => setIsRecorderOpen(true)}
              className="btn-secondary"
              style={{ fontSize: '0.78rem', padding: '6px 12px' }}
            >
              + Clone My Voice
            </button>
          </div>
        </div>

        {/* Dual Script Editor (Left: Hinglish/English Input | Right: Live Target Preview) */}
        <DualScriptEditor
          inputText={inputText}
          onChangeInputText={(text) => {
            setInputText(text);
            if (text.trim()) setIsTargetTranslating(true);
          }}
          targetLanguage={targetLanguage}
          onChangeTargetLanguage={setTargetLanguage}
          languages={languages}
          mode={mode}
          onChangeMode={setMode}
          translationStyle={translationStyle}
          onChangeTranslationStyle={setTranslationStyle}
          translatedText={translatedText}
          onChangeTranslatedText={(text) => {
            setTranslatedText(text);
            setIsTargetTranslating(false);
          }}
          detectedLanguage={detectedLanguage}
          onSetDetectedLanguage={setDetectedLanguage}
          onTranslatingChange={setIsTargetTranslating}
          draftSaved={draftSaved}
        />

        {/* Voice Emotion & Prosody Controls */}
        <VoiceControls
          voices={voices}
          personas={personas}
          selectedVoiceId={activeVoiceId}
          onSelectVoiceId={setActiveVoiceId}
          onOpenRecorder={() => setIsRecorderOpen(true)}
          onOpenPersonaModal={() => setIsPersonaModalOpen(true)}
          speakingStyle={speakingStyle}
          onChangeSpeakingStyle={setSpeakingStyle}
          emotion={emotion}
          onChangeEmotion={setEmotion}
          emotionIntensity={emotionIntensity}
          onChangeEmotionIntensity={setEmotionIntensity}
          speed={speed}
          onChangeSpeed={setSpeed}
          pitch={pitch}
          onChangePitch={setPitch}
          naturalness={naturalness}
          onChangeNaturalness={setNaturalness}
          multiSpeaker={multiSpeaker}
          onChangeMultiSpeaker={setMultiSpeaker}
          backgroundAmbience={backgroundAmbience}
          onChangeBackgroundAmbience={setBackgroundAmbience}
          ambienceVolume={ambienceVolume}
          onChangeAmbienceVolume={setAmbienceVolume}
          isAdvancedMode={isAdvancedMode}
        />

        {/* Preflight Review Modal */}
        <PreGenReviewModal
          isOpen={isPreGenOpen}
          onClose={() => setIsPreGenOpen(false)}
          onConfirm={handleStartGeneration}
          voiceName={activeVoiceName}
          targetLang={targetLanguage}
          languages={languages}
          emotion={emotion}
          speed={speed}
          style={speakingStyle}
          text={effectiveScriptText}
          estimatedSeconds={estimatedSeconds}
        />

        {/* Generation Progress Overlay */}
        {isGenerating && (
          <GenerationProgress
            currentStep={currentStep}
            totalSegments={totalSegments}
            currentSegmentIndex={currentSegmentIndex}
          />
        )}

        {/* Action Button: Generate Voice */}
        <div style={{ display: 'flex', justifyContent: 'center', margin: '10px 0' }}>
          <button
            onClick={() => setIsPreGenOpen(true)}
            disabled={isGenerating || (!inputText && !translatedText)}
            className="btn-primary vf-generate-btn"
            style={{
              padding: '16px 44px',
              fontSize: '1.15rem',
              borderRadius: 999,
              background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              boxShadow: '0 0 35px rgba(139, 92, 246, 0.5)',
              display: 'flex',
              alignItems: 'center',
              gap: 12
            }}
          >
            <Sparkles size={22} />
            <span>GENERATE VOICE</span>
            <span className="vf-hide-mobile" style={{ fontSize: '0.75rem', opacity: 0.8, background: 'rgba(0,0,0,0.25)', padding: '2px 8px', borderRadius: 6 }}>
              Ctrl + Enter
            </span>
          </button>
        </div>

        {/* Audio Timeline Player & Sentence-Level Regeneration */}
        {activeGeneration && (
          <AudioTimelinePlayer
            generation={activeGeneration}
            personas={personas}
            onUpdateGeneration={(updated) => {
              setActiveGeneration(updated);
              setGenerations(prev => prev.map(g => g.id === updated.id ? updated : g));
            }}
          />
        )}
      </main>

      {/* Modals & Drawers */}
      <VoicePersonaModal
        isOpen={isPersonaModalOpen}
        onClose={() => setIsPersonaModalOpen(false)}
        personas={personas}
        activeVoiceId={activeVoiceId}
        onSelectVoice={(id) => setActiveVoiceId(id)}
        customVoices={voices}
      />

      <VoiceRecorderModal
        isOpen={isRecorderOpen}
        onClose={() => setIsRecorderOpen(false)}
        onVoiceCreated={(newProfile) => {
          setVoices(prev => [newProfile, ...prev]);
          setActiveVoiceId(newProfile.id);
        }}
      />

      <VoiceLibraryModal
        isOpen={isVoiceLibraryOpen}
        onClose={() => setIsVoiceLibraryOpen(false)}
        voices={voices}
        activeVoiceId={activeVoiceId}
        onSelectVoice={(id) => setActiveVoiceId(id)}
        onOpenRecorder={() => setIsRecorderOpen(true)}
        onVoiceDeleted={(delId) => {
          setVoices(prev => prev.filter(v => v.id !== delId));
          if (activeVoiceId === delId && personas.length > 0) {
            setActiveVoiceId(personas[0].id);
          }
        }}
      />

      <GenerationHistoryDrawer
        isOpen={isHistoryOpen}
        onClose={() => setIsHistoryOpen(false)}
        generations={generations}
        onSelectGeneration={(gen) => {
          setActiveGeneration(gen);
          setInputText(gen.inputText);
          setTranslatedText(gen.finalText);
          setTargetLanguage(gen.targetLanguage);
          setActiveVoiceId(gen.voiceId);
        }}
        onDeleteGeneration={(genId) => {
          setGenerations(prev => prev.filter(g => g.id !== genId));
          if (activeGeneration?.id === genId) setActiveGeneration(null);
        }}
      />

      <HardwareModal
        isOpen={isHardwareOpen}
        onClose={() => setIsHardwareOpen(false)}
        hardware={hardware}
        models={models}
      />

      <PronunciationModal
        isOpen={isPronunciationOpen}
        onClose={() => setIsPronunciationOpen(false)}
        rules={pronunciations}
        voiceId={activeVoiceId}
        language={targetLanguage}
        onRuleAdded={(r) => setPronunciations(prev => [r, ...prev])}
        onRuleDeleted={(id) => setPronunciations(prev => prev.filter(x => x.id !== id))}
      />
    </div>
  );
}
