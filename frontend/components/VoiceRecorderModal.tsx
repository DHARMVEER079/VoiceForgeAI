'use client';

import React, { useState, useRef, useEffect } from 'react';
import { X, Mic, Upload, Square, Play, Pause, RotateCcw, CheckCircle2, AlertTriangle, ShieldCheck, ChevronDown, ChevronUp, Plus, Sparkles, FileAudio, Trash2 } from 'lucide-react';
import { analyzeVoiceRecording, createVoiceProfile } from '../lib/api';
import { VoiceProfile } from '../lib/types';

interface VoiceRecorderModalProps {
  isOpen: boolean;
  onClose: () => void;
  onVoiceCreated: (voice: VoiceProfile) => void;
}

const SAMPLE_SCRIPTS = [
  '"Hello everyone, my name is Dharmveer, and today I am going to tell you something very interesting."',
  '"Aaj hum artificial intelligence ke baare mein baat karenge aur seekhenge ki ye kaise kaam karti hai."',
  '"Welcome to my channel! Make sure to like and subscribe for more high quality content."'
];

export default function VoiceRecorderModal({ isOpen, onClose, onVoiceCreated }: VoiceRecorderModalProps) {
  const [activeTab, setActiveTab] = useState<'record' | 'upload'>('record');
  const [selectedPromptIndex, setSelectedPromptIndex] = useState(0);
  const [customVoiceName, setCustomVoiceName] = useState('My Voice');
  const [consentGiven, setConsentGiven] = useState(true);
  const [cleanAudio, setCleanAudio] = useState(true);

  // Recording & Uploaded Audio State
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [recordedBlobs, setRecordedBlobs] = useState<Blob[]>([]);
  const [audioUrls, setAudioUrls] = useState<string[]>([]);
  const [fileNames, setFileNames] = useState<string[]>([]);
  const [playingIndex, setPlayingIndex] = useState<number | null>(null);

  // Mic level & Visualizer
  const [micLevel, setMicLevel] = useState(0);
  const [noiseLevel, setNoiseLevel] = useState<'Low' | 'Moderate' | 'High'>('Low');
  const [isDragging, setIsDragging] = useState(false);

  // Analysis Result
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<any>(null);
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Refs
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<any>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const animFrameRef = useRef<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const currentAudioElemRef = useRef<HTMLAudioElement | null>(null);

  // Initialize Microphone & Live Level Meter
  useEffect(() => {
    if (!isOpen) {
      cleanupAudio();
      return;
    }
    if (activeTab === 'record') {
      initMicMonitor();
    }
    return () => cleanupAudio();
  }, [isOpen, activeTab]);

  const initMicMonitor = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const audioCtx = new (window.AudioContext || (window as any).webkitAudioContext)();
      audioContextRef.current = audioCtx;
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;

      const source = audioCtx.createMediaStreamSource(stream);
      source.connect(analyser);

      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      const monitorLevel = () => {
        analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < bufferLength; i++) {
          sum += dataArray[i];
        }
        const avg = sum / bufferLength;
        const normalized = Math.min(100, Math.round((avg / 128) * 100));
        setMicLevel(normalized);

        // Noise estimation
        if (normalized < 8) setNoiseLevel('Low');
        else if (normalized < 20) setNoiseLevel('Moderate');
        else setNoiseLevel('High');

        drawWave(dataArray);
        animFrameRef.current = requestAnimationFrame(monitorLevel);
      };

      monitorLevel();
    } catch (err: any) {
      console.warn('Mic access error or denied:', err);
    }
  };

  const drawWave = (dataArray: Uint8Array) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const barWidth = (canvas.width / dataArray.length) * 2;
    let x = 0;

    for (let i = 0; i < dataArray.length / 2; i++) {
      const barHeight = (dataArray[i] / 255) * canvas.height;
      const gradient = ctx.createLinearGradient(0, canvas.height, 0, 0);
      gradient.addColorStop(0, '#8b5cf6');
      gradient.addColorStop(1, '#06b6d4');

      ctx.fillStyle = gradient;
      ctx.fillRect(x, canvas.height - barHeight, barWidth - 1, barHeight);
      x += barWidth;
    }
  };

  const cleanupAudio = () => {
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
    if (streamRef.current) streamRef.current.getTracks().forEach(t => t.stop());
    if (audioContextRef.current) audioContextRef.current.close();
    clearInterval(timerRef.current);
    if (currentAudioElemRef.current) {
      currentAudioElemRef.current.pause();
    }
  };

  const startRecording = async () => {
    setErrorMsg(null);
    try {
      const stream = streamRef.current || await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      const chunks: Blob[] = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(chunks, { type: 'audio/wav' });
        const newBlobs = [...recordedBlobs, audioBlob];
        setRecordedBlobs(newBlobs);

        const newUrls = [...audioUrls, URL.createObjectURL(audioBlob)];
        setAudioUrls(newUrls);

        setFileNames([...fileNames, `Recording Sample ${newBlobs.length}`]);

        // Run Voice Quality Analysis
        setIsAnalyzing(true);
        try {
          const analysis = await analyzeVoiceRecording(newBlobs);
          setAnalysisResult(analysis);
        } catch (err: any) {
          setErrorMsg(err.message || 'Analysis failed');
        } finally {
          setIsAnalyzing(false);
        }
      };

      mediaRecorder.start(100);
      setIsRecording(true);
      setRecordingSeconds(0);

      timerRef.current = setInterval(() => {
        setRecordingSeconds(prev => prev + 1);
      }, 1000);
    } catch (err: any) {
      setErrorMsg('Microphone access is required to record voice.');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      clearInterval(timerRef.current);
    }
  };

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setErrorMsg(null);

    const newBlobs: Blob[] = [...recordedBlobs];
    const newUrls: string[] = [...audioUrls];
    const newNames: string[] = [...fileNames];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      newBlobs.push(file);
      newUrls.push(URL.createObjectURL(file));
      newNames.push(file.name);
    }

    setRecordedBlobs(newBlobs);
    setAudioUrls(newUrls);
    setFileNames(newNames);

    // Auto-name if first upload
    if (customVoiceName === 'My Voice' && files[0]) {
      const cleanName = files[0].name.replace(/\.[^/.]+$/, '').replace(/[_-]/g, ' ');
      setCustomVoiceName(cleanName.charAt(0).toUpperCase() + cleanName.slice(1));
    }

    // Run Quality Analysis
    setIsAnalyzing(true);
    try {
      const analysis = await analyzeVoiceRecording(newBlobs);
      setAnalysisResult(analysis);
    } catch (err: any) {
      setErrorMsg(err.message || 'Audio analysis failed.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const togglePlaySample = (index: number) => {
    if (playingIndex === index) {
      currentAudioElemRef.current?.pause();
      setPlayingIndex(null);
    } else {
      currentAudioElemRef.current?.pause();
      const audio = new Audio(audioUrls[index]);
      audio.play().catch(console.error);
      audio.onended = () => setPlayingIndex(null);
      currentAudioElemRef.current = audio;
      setPlayingIndex(index);
    }
  };

  const removeSample = async (index: number) => {
    const newBlobs = recordedBlobs.filter((_, i) => i !== index);
    URL.revokeObjectURL(audioUrls[index]);
    const newUrls = audioUrls.filter((_, i) => i !== index);
    const newNames = fileNames.filter((_, i) => i !== index);

    setRecordedBlobs(newBlobs);
    setAudioUrls(newUrls);
    setFileNames(newNames);

    if (newBlobs.length > 0) {
      setIsAnalyzing(true);
      try {
        const analysis = await analyzeVoiceRecording(newBlobs);
        setAnalysisResult(analysis);
      } catch (err) {
        console.error(err);
      } finally {
        setIsAnalyzing(false);
      }
    } else {
      setAnalysisResult(null);
    }
  };

  const resetRecordings = () => {
    setRecordedBlobs([]);
    audioUrls.forEach(u => URL.revokeObjectURL(u));
    setAudioUrls([]);
    setFileNames([]);
    setAnalysisResult(null);
    setErrorMsg(null);
  };

  const handleSaveVoice = async () => {
    if (!consentGiven) {
      setErrorMsg('Please confirm voice ownership or permission consent.');
      return;
    }
    if (recordedBlobs.length === 0) {
      setErrorMsg('Please record or upload at least one audio sample.');
      return;
    }

    setIsSaving(true);
    setErrorMsg(null);
    try {
      const profile = await createVoiceProfile(customVoiceName, consentGiven, recordedBlobs, cleanAudio);
      onVoiceCreated(profile);
      onClose();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to save voice profile.');
    } finally {
      setIsSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()} style={{ padding: 28 }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: 38,
              height: 38,
              borderRadius: 10,
              background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 0 20px rgba(139, 92, 246, 0.3)'
            }}>
              <Mic size={20} color="#fff" />
            </div>
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Create Your Voice Profile</h2>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                Record Live with Microphone or Upload an Existing Audio File (WAV, MP3, M4A)
              </p>
            </div>
          </div>
          <button onClick={onClose} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>
            <X size={20} />
          </button>
        </div>

        {/* Tab Switcher: Record vs Upload */}
        <div style={{
          display: 'flex',
          background: 'rgba(0,0,0,0.3)',
          padding: 4,
          borderRadius: 12,
          border: '1px solid var(--border-glass)',
          marginBottom: 20
        }}>
          <button
            onClick={() => setActiveTab('record')}
            style={{
              flex: 1,
              padding: '10px 16px',
              borderRadius: 8,
              border: 'none',
              background: activeTab === 'record' ? 'var(--accent-violet)' : 'transparent',
              color: activeTab === 'record' ? '#fff' : 'var(--text-secondary)',
              fontWeight: 600,
              fontSize: '0.85rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8,
              transition: 'all 0.2s ease'
            }}
          >
            <Mic size={16} /> Record with Microphone
          </button>

          <button
            onClick={() => setActiveTab('upload')}
            style={{
              flex: 1,
              padding: '10px 16px',
              borderRadius: 8,
              border: 'none',
              background: activeTab === 'upload' ? 'var(--accent-violet)' : 'transparent',
              color: activeTab === 'upload' ? '#fff' : 'var(--text-secondary)',
              fontWeight: 600,
              fontSize: '0.85rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8,
              transition: 'all 0.2s ease'
            }}
          >
            <Upload size={16} /> Upload Audio File (WAV / MP3)
          </button>
        </div>

        {errorMsg && (
          <div style={{
            background: 'rgba(244, 63, 94, 0.15)',
            border: '1px solid rgba(244, 63, 94, 0.3)',
            borderRadius: 10,
            padding: '10px 14px',
            marginBottom: 16,
            color: '#fda4af',
            fontSize: '0.85rem',
            display: 'flex',
            alignItems: 'center',
            gap: 8
          }}>
            <AlertTriangle size={16} />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* TAB 1: RECORD WITH MIC */}
        {activeTab === 'record' && (
          <>
            {/* Prompt Reader Box */}
            <div className="glass-card" style={{ padding: 18, marginBottom: 18, background: 'rgba(15, 23, 42, 0.6)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--accent-cyan)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                  🎙 Read this sentence naturally
                </span>
                <div style={{ display: 'flex', gap: 6 }}>
                  {SAMPLE_SCRIPTS.map((_, idx) => (
                    <button
                      key={idx}
                      onClick={() => setSelectedPromptIndex(idx)}
                      style={{
                        padding: '2px 8px',
                        borderRadius: 4,
                        fontSize: '0.7rem',
                        border: '1px solid var(--border-glass)',
                        background: selectedPromptIndex === idx ? 'var(--accent-violet)' : 'transparent',
                        color: '#fff',
                        cursor: 'pointer'
                      }}
                    >
                      Sample {idx + 1}
                    </button>
                  ))}
                </div>
              </div>

              <p style={{
                fontSize: '1.05rem',
                lineHeight: 1.6,
                fontWeight: 500,
                color: '#f8fafc',
                background: 'rgba(0, 0, 0, 0.25)',
                padding: '12px 16px',
                borderRadius: 10,
                border: '1px solid rgba(255, 255, 255, 0.05)'
              }}>
                {SAMPLE_SCRIPTS[selectedPromptIndex]}
              </p>
            </div>

            {/* Live Mic Level & Waveform */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 18 }}>
              <div style={{ flex: 1, height: 45, background: 'rgba(0,0,0,0.3)', borderRadius: 10, overflow: 'hidden', position: 'relative' }}>
                <canvas ref={canvasRef} width={400} height={45} style={{ width: '100%', height: '100%' }} />
              </div>

              <div style={{ width: 130, display: 'flex', flexDirection: 'column', gap: 4 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: 'var(--text-secondary)' }}>
                  <span>Mic Level</span>
                  <span style={{ color: micLevel > 70 ? 'var(--accent-rose)' : 'var(--accent-emerald)' }}>{micLevel}%</span>
                </div>
                <div style={{ height: 6, background: 'rgba(255,255,255,0.1)', borderRadius: 999, overflow: 'hidden' }}>
                  <div style={{
                    height: '100%',
                    width: `${micLevel}%`,
                    background: micLevel > 70 ? 'var(--accent-rose)' : 'linear-gradient(90deg, #10b981, #06b6d4)',
                    transition: 'width 0.1s ease'
                  }} />
                </div>
                <span style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>
                  Noise: <strong style={{ color: noiseLevel === 'Low' ? 'var(--accent-emerald)' : 'var(--accent-amber)' }}>{noiseLevel}</strong>
                </span>
              </div>
            </div>

            {/* Record / Stop Action Button */}
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, marginBottom: 20 }}>
              {!isRecording ? (
                <button
                  onClick={startRecording}
                  className="btn-primary"
                  style={{
                    padding: '12px 32px',
                    borderRadius: 999,
                    fontSize: '1rem',
                    background: 'linear-gradient(135deg, #ef4444, #dc2626)',
                    boxShadow: '0 0 25px rgba(239, 68, 68, 0.4)'
                  }}
                >
                  <Mic size={18} />
                  <span>{recordedBlobs.length > 0 ? '+ Record Another Sample' : 'Start Recording'}</span>
                </button>
              ) : (
                <button
                  onClick={stopRecording}
                  className="btn-primary"
                  style={{
                    padding: '12px 32px',
                    borderRadius: 999,
                    fontSize: '1rem',
                    background: '#475569'
                  }}
                >
                  <Square size={16} fill="#fff" />
                  <span>Stop Recording ({recordingSeconds}s)</span>
                </button>
              )}

              {isRecording && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: '#f87171', fontSize: '0.82rem' }}>
                  <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#ef4444', animation: 'pulse 1s infinite' }} />
                  Speak naturally into your microphone...
                </div>
              )}
            </div>
          </>
        )}

        {/* TAB 2: UPLOAD AUDIO FILE */}
        {activeTab === 'upload' && (
          <div style={{ marginBottom: 20 }}>
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*,.wav,.mp3,.m4a,.ogg,.flac,.aac"
              multiple
              style={{ display: 'none' }}
              onChange={(e) => handleFileUpload(e.target.files)}
            />

            {/* Drag and Drop Zone */}
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                handleFileUpload(e.dataTransfer.files);
              }}
              onClick={() => fileInputRef.current?.click()}
              style={{
                border: isDragging ? '2px dashed var(--accent-cyan)' : '2px dashed rgba(139, 92, 246, 0.4)',
                borderRadius: 16,
                padding: '36px 20px',
                textAlign: 'center',
                background: isDragging ? 'rgba(6, 182, 212, 0.08)' : 'rgba(139, 92, 246, 0.04)',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: 12
              }}
            >
              <div style={{
                width: 52,
                height: 52,
                borderRadius: 14,
                background: 'rgba(139, 92, 246, 0.15)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}>
                <Upload size={26} color="var(--accent-violet)" />
              </div>

              <div>
                <p style={{ fontSize: '1rem', fontWeight: 600, color: '#f8fafc', marginBottom: 4 }}>
                  Drop your audio file here, or <span style={{ color: 'var(--accent-cyan)', textDecoration: 'underline' }}>Browse files</span>
                </p>
                <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                  Supports WAV, MP3, M4A, FLAC, OGG (Recommended length: 5 to 30 seconds)
                </p>
              </div>

              <button
                type="button"
                className="btn-secondary"
                style={{ fontSize: '0.8rem', padding: '8px 16px', pointerEvents: 'none' }}
              >
                <FileAudio size={15} /> Select Audio Files
              </button>
            </div>
          </div>
        )}

        {/* Selected / Recorded Audio Samples List */}
        {recordedBlobs.length > 0 && (
          <div style={{ marginBottom: 18 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
              <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--accent-cyan)' }}>
                🎙️ Audio Reference Samples ({recordedBlobs.length})
              </span>
              <button onClick={resetRecordings} style={{ background: 'transparent', border: 'none', color: 'var(--accent-rose)', fontSize: '0.75rem', cursor: 'pointer' }}>
                Clear all
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 130, overflowY: 'auto' }}>
              {recordedBlobs.map((blob, idx) => (
                <div
                  key={idx}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '8px 12px',
                    borderRadius: 8,
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid var(--border-glass)'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <button
                      onClick={() => togglePlaySample(idx)}
                      className="btn-primary"
                      style={{ width: 28, height: 28, borderRadius: '50%', padding: 0 }}
                    >
                      {playingIndex === idx ? <Pause size={12} /> : <Play size={12} style={{ marginLeft: 1 }} />}
                    </button>
                    <span style={{ fontSize: '0.82rem', color: '#f8fafc', maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {fileNames[idx] || `Audio Sample ${idx + 1}`}
                    </span>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                      ({(blob.size / 1024).toFixed(0)} KB)
                    </span>
                  </div>

                  <button
                    onClick={() => removeSample(idx)}
                    style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Voice Quality Analysis Card */}
        {isAnalyzing && (
          <div style={{ textAlign: 'center', padding: 18, color: 'var(--accent-cyan)', fontSize: '0.88rem' }}>
            <Sparkles size={20} className="wave-bar-anim" style={{ display: 'inline-block', marginBottom: 6 }} />
            <p>Analyzing voice clarity, background noise, and acoustic timbre...</p>
          </div>
        )}

        {analysisResult && !isAnalyzing && (
          <div className="glass-card" style={{ padding: 18, marginBottom: 18, borderColor: 'rgba(16, 185, 129, 0.3)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <CheckCircle2 size={18} color="var(--accent-emerald)" />
                <span style={{ fontWeight: 700, fontSize: '0.9rem' }}>VOICE QUALITY ANALYSIS</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--accent-emerald)' }}>
                  {analysisResult.qualityScore}%
                </span>
                <span className="badge badge-emerald">Ready for Synthesis</span>
              </div>
            </div>

            {/* Score Bar */}
            <div style={{ height: 8, background: 'rgba(255,255,255,0.08)', borderRadius: 999, marginBottom: 14, overflow: 'hidden' }}>
              <div style={{
                height: '100%',
                width: `${analysisResult.qualityScore}%`,
                background: 'linear-gradient(90deg, #10b981, #06b6d4)'
              }} />
            </div>

            {/* Metric Grid */}
            <div className="vf-two-col" style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 8, fontSize: '0.8rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)' }}>
                <span>Speech clarity:</span>
                <strong style={{ color: '#fff' }}>{analysisResult.speechClarity}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)' }}>
                <span>Background noise:</span>
                <strong style={{ color: '#fff' }}>{analysisResult.backgroundNoise}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)' }}>
                <span>Volume level:</span>
                <strong style={{ color: '#fff' }}>{analysisResult.volume}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)' }}>
                <span>Recording length:</span>
                <strong style={{ color: '#fff' }}>{analysisResult.recordingLength}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)' }}>
                <span>Speaker consistency:</span>
                <strong style={{ color: '#fff' }}>{analysisResult.speakerConsistency}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)' }}>
                <span>Samples aggregated:</span>
                <strong style={{ color: 'var(--accent-cyan)' }}>{recordedBlobs.length} file(s)</strong>
              </div>
            </div>

            {/* Collapsible Technical Details */}
            <div style={{ marginTop: 12, borderTop: '1px solid var(--border-glass)', paddingTop: 8 }}>
              <button
                onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--accent-violet)',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4
                }}
              >
                {showTechnicalDetails ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                {showTechnicalDetails ? 'Hide acoustic parameters' : 'Show acoustic parameters'}
              </button>

              {showTechnicalDetails && analysisResult.technical && (
                <div className="vf-two-col" style={{
                  marginTop: 8,
                  background: 'rgba(0, 0, 0, 0.3)',
                  padding: 10,
                  borderRadius: 8,
                  fontFamily: 'var(--font-mono)',
                  fontSize: '0.72rem',
                  display: 'grid',
                  gridTemplateColumns: 'repeat(2, 1fr)',
                  gap: 6,
                  color: 'var(--text-secondary)'
                }}>
                  <div>RMS Loudness: <span style={{ color: '#fff' }}>{analysisResult.technical.rmsDbfs} dBFS</span></div>
                  <div>Peak Level: <span style={{ color: '#fff' }}>{analysisResult.technical.peakDbfs} dBFS</span></div>
                  <div>SNR (Noise): <span style={{ color: '#fff' }}>{analysisResult.technical.snrDb} dB</span></div>
                  <div>Silence %: <span style={{ color: '#fff' }}>{analysisResult.technical.silencePercent}%</span></div>
                  <div>Fundamental F0: <span style={{ color: '#fff' }}>{analysisResult.technical.meanF0Hz} Hz</span></div>
                  <div>Pitch Stability: <span style={{ color: '#fff' }}>{analysisResult.technical.pitchStability}</span></div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Profile Name & Consent Footer */}
        {recordedBlobs.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div>
              <label style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'block', marginBottom: 6 }}>
                Voice Profile Name
              </label>
              <input
                type="text"
                value={customVoiceName}
                onChange={(e) => setCustomVoiceName(e.target.value)}
                placeholder="e.g. My Voice / Dharmveer"
                style={{ width: '100%' }}
              />
            </div>

            {/* Auto-Clean Audio Option */}
            <label style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              fontSize: '0.76rem',
              color: 'var(--text-secondary)',
              cursor: 'pointer',
              background: 'rgba(6, 182, 212, 0.06)',
              border: '1px solid rgba(6, 182, 212, 0.2)',
              padding: 10,
              borderRadius: 8
            }}>
              <input
                type="checkbox"
                checked={cleanAudio}
                onChange={(e) => setCleanAudio(e.target.checked)}
              />
              <span>
                <strong style={{ color: '#e2e8f0' }}>Auto-Clean & Extract Best 20s:</strong> Denoise room/fan hum and normalize loudness before cloning.
              </span>
            </label>

            {/* Consent Checkbox */}
            <label style={{
              display: 'flex',
              alignItems: 'flex-start',
              gap: 10,
              fontSize: '0.76rem',
              color: 'var(--text-secondary)',
              cursor: 'pointer',
              background: 'rgba(255,255,255,0.03)',
              padding: 10,
              borderRadius: 8
            }}>
              <input
                type="checkbox"
                checked={consentGiven}
                onChange={(e) => setConsentGiven(e.target.checked)}
                style={{ marginTop: 2 }}
              />
              <span>
                <ShieldCheck size={14} color="var(--accent-emerald)" style={{ display: 'inline', marginRight: 4 }} />
                <strong>Responsible AI Consent:</strong> I confirm that I own this voice or have explicit authorization to clone it. All audio stays 100% local on this machine.
              </span>
            </label>

            {/* Action Buttons */}
            <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
              <button onClick={resetRecordings} className="btn-secondary" style={{ fontSize: '0.85rem' }}>
                <RotateCcw size={14} /> Clear Samples
              </button>
              <button
                onClick={handleSaveVoice}
                disabled={isSaving || !consentGiven}
                className="btn-primary"
                style={{ fontSize: '0.85rem' }}
              >
                <CheckCircle2 size={16} />
                {isSaving ? 'Creating Profile...' : 'Use This Voice Profile'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
