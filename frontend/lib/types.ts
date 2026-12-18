export interface VoiceProfile {
  id: string;
  name: string;
  referencePaths: string[];
  qualityScore: number;
  metrics: {
    qualityScore: number;
    speechClarity: string;
    backgroundNoise: string;
    volume: string;
    recordingLength: string;
    speakerConsistency: string;
    sampleCount?: number;
    totalDuration?: number;
    technical?: {
      durationSec: number;
      sampleRate: number;
      rmsDbfs: number;
      peakDbfs: number;
      clippingCount: number;
      snrDb: number;
      silencePercent: number;
      speechRatio: number;
      meanF0Hz: number;
      pitchStability: number;
    };
  };
  consentGiven: boolean;
  isDefault: boolean;
  createdAt: number;
}

export interface VoicePersona {
  id: string;
  name: string;
  gender: 'male' | 'female';
  category?: string;
  style?: string;
  accent: string;
  tone: string;
  bestFor: string;
  voiceName: string;
  sampleUrl: string;
  avatarColor: string;
  tags: string[];
}

export interface SpeechSegment {
  id: string;
  text: string;
  pauseBeforeMs: number;
  pauseAfterMs: number;
  emphasis: 'none' | 'light' | 'medium' | 'strong';
  emotion?: string;
  speed?: number;
  role?: string;
  voiceId?: string;
  speakerLabel?: string;
  audioPath?: string;
  duration?: number;
}

export interface Generation {
  id: string;
  title: string;
  voiceId: string;
  inputText: string;
  understoodScript?: string;
  finalText: string;
  sourceLanguage: string;
  targetLanguage: string;
  mode: 'direct' | 'script';
  style: string;
  emotion: string;
  emotionIntensity: number;
  speed: number;
  pitch: number;
  naturalness: number;
  segments: SpeechSegment[];
  audioPath: string;
  duration: number;
  waveformData: number[];
  createdAt: number;
}

export interface PronunciationRule {
  id: string;
  word: string;
  spokenAs: string;
  language: string;
}

export interface HardwareInfo {
  os: string;
  cpu: string;
  cpuCores: number;
  logicalCores: number;
  ramTotalGb: number;
  ramAvailableGb: number;
  gpu: string;
  hasGpu: boolean;
  vramGb: number;
  diskFreeGb: number;
  performanceTier: string;
  recommendedModes: {
    voiceCloning: boolean;
    hindiTTS: boolean;
    translation: boolean;
    chatterboxV3: boolean;
    indicF5: boolean;
  };
}

export interface ModelInfo {
  id: string;
  name: string;
  type: string;
  status: string;
  engine: string;
  sizeMb: number;
  languages: number | string;
}

export interface LanguageOption {
  code: string;
  name: string;
  flag: string;
  engine: string;
}
