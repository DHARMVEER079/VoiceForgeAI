import { VoiceProfile, VoicePersona, Generation, PronunciationRule, HardwareInfo, ModelInfo, LanguageOption } from './types';

const API_BASE = '';

function getBackendBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, '');
  }
  if (typeof window !== 'undefined') {
    const h = window.location.hostname;
    if (h === 'localhost' || h === '127.0.0.1') {
      return 'http://127.0.0.1:8000';
    }
  }
  return '';
}

const DIRECT_BACKEND_BASE = getBackendBase();

export interface AuthUser {
  id: string;
  email: string;
  name: string;
}

function getStoredToken(): string | null {
  if (typeof window === 'undefined') return null;
  try {
    return localStorage.getItem('vf_auth_token');
  } catch {
    return null;
  }
}

function setStoredToken(token: string | null) {
  if (typeof window === 'undefined') return;
  try {
    if (token) localStorage.setItem('vf_auth_token', token);
    else localStorage.removeItem('vf_auth_token');
  } catch {}
}

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const token = getStoredToken();
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

async function parseJsonSafe(res: Response, fallbackError: string): Promise<any> {
  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    throw new Error(res.ok ? fallbackError : `${fallbackError}: ${text || res.statusText}`);
  }
  if (!res.ok) {
    throw new Error(data?.detail || data?.message || fallbackError);
  }
  return data;
}

// --- Stateless Auth API ---
export async function loginUser(email: string, password: string): Promise<AuthUser> {
  const res = await fetch(`${DIRECT_BACKEND_BASE || API_BASE}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ email, password }),
  });
  const data = await parseJsonSafe(res, 'Sign in failed');
  if (data.token) setStoredToken(data.token);
  return data.user;
}

export async function registerUser(email: string, password: string, name?: string): Promise<AuthUser> {
  const res = await fetch(`${DIRECT_BACKEND_BASE || API_BASE}/api/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ email, password, name }),
  });
  const data = await parseJsonSafe(res, 'Registration failed');
  if (data.token) setStoredToken(data.token);
  return data.user;
}

export async function logoutUser(): Promise<void> {
  setStoredToken(null);
  try {
    await fetch(`${DIRECT_BACKEND_BASE || API_BASE}/api/auth/logout`, {
      method: 'POST',
      credentials: 'include',
    });
  } catch {}
}

export async function fetchCurrentUser(): Promise<AuthUser | null> {
  try {
    const res = await fetch(`${DIRECT_BACKEND_BASE || API_BASE}/api/auth/me`, {
      headers: authHeaders(),
      credentials: 'include',
      cache: 'no-store',
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.user || null;
  } catch {
    return null;
  }
}

export async function fetchHardware(): Promise<HardwareInfo> {
  const res = await fetch(`${API_BASE}/api/hardware`);
  const data = await res.json();
  return data.hardware;
}

export async function fetchModels(): Promise<ModelInfo[]> {
  const res = await fetch(`${API_BASE}/api/models`);
  const data = await res.json();
  return data.models;
}

export async function fetchLanguages(): Promise<LanguageOption[]> {
  const res = await fetch(`${API_BASE}/api/languages`);
  const data = await res.json();
  return data.languages;
}

export async function fetchVoices(): Promise<VoiceProfile[]> {
  const res = await fetch(`${API_BASE}/api/voices`);
  const data = await res.json();
  return data.voices;
}

export async function fetchPersonas(): Promise<VoicePersona[]> {
  const res = await fetch(`${API_BASE}/api/personas`);
  const data = await res.json();
  return data.personas;
}

export async function analyzeVoiceRecording(blobs: Blob[]): Promise<any> {
  const formData = new FormData();
  blobs.forEach((b, idx) => {
    const fname = (b as File)?.name || `sample_${idx + 1}.wav`;
    formData.append('files', b, fname);
  });
  const res = await fetch(`${DIRECT_BACKEND_BASE}/api/voices/analyze`, {
    method: 'POST',
    body: formData,
  });
  const data = await parseJsonSafe(res, 'Voice analysis failed');
  return data.analysis;
}

export async function createVoiceProfile(
  name: string,
  consent: boolean,
  blobs: Blob[],
  cleanAudio: boolean = false
): Promise<VoiceProfile> {
  const formData = new FormData();
  formData.append('name', name);
  formData.append('consent', consent ? 'true' : 'false');
  formData.append('cleanAudio', cleanAudio ? 'true' : 'false');
  blobs.forEach((b, idx) => {
    const fname = (b as File)?.name || `sample_${idx + 1}.wav`;
    formData.append('files', b, fname);
  });
  const res = await fetch(`${DIRECT_BACKEND_BASE}/api/voices`, {
    method: 'POST',
    body: formData,
  });
  const data = await parseJsonSafe(res, 'Failed to create voice profile');
  return data.profile;
}

export async function deleteVoiceProfile(voiceId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/voices/${voiceId}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    const data = await parseJsonSafe(res, 'Failed to delete voice');
    throw new Error(data.detail || 'Failed to delete voice');
  }
}

export async function translateText(
  text: string,
  sourceLang: string = 'auto',
  targetLang: string = 'hi',
  mode: string = 'direct',
  style: string = 'natural'
): Promise<any> {
  const res = await fetch(`${DIRECT_BACKEND_BASE}/api/translate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text,
      sourceLanguage: sourceLang,
      targetLanguage: targetLang,
      mode,
      style,
    }),
  });
  return parseJsonSafe(res, 'Translation failed');
}

export async function generateSpeech(
  payload: any,
  onProgress?: (step: number, completedSegments: number, totalSegments: number) => void
): Promise<Generation> {
  const startRes = await fetch(`${DIRECT_BACKEND_BASE}/api/generations/jobs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const startData = await parseJsonSafe(startRes, 'Speech generation failed');
  const jobId = startData.jobId;
  if (!jobId) {
    throw new Error('Speech generation failed to start job');
  }

  for (let i = 0; i < 240; i++) {
    await new Promise((r) => setTimeout(r, 900));
    const pollRes = await fetch(`${DIRECT_BACKEND_BASE}/api/generations/jobs/${jobId}`, {
      cache: 'no-store',
    });
    const job = await parseJsonSafe(pollRes, 'Speech generation failed');
    if (onProgress) {
      onProgress(job.step || 1, job.completedSegments || 0, job.totalSegments || 1);
    }
    if (job.status === 'done' && job.generation) {
      return job.generation;
    }
    if (job.status === 'error') {
      throw new Error(job.error || 'Speech generation failed');
    }
  }
  throw new Error('Speech generation timed out.');
}

export async function regenerateSegment(
  generationId: string,
  segmentId: string,
  updates: { newText?: string; pauseAfterMs?: number; speed?: number; emotion?: string; voiceId?: string }
): Promise<Generation> {
  const res = await fetch(`${DIRECT_BACKEND_BASE}/api/generations/${generationId}/regenerate-segment`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      generationId,
      segmentId,
      ...updates,
    }),
  });
  const data = await parseJsonSafe(res, 'Segment regeneration failed');
  return data.generation;
}

export async function exportMultiDubZip(generationId: string): Promise<void> {
  const res = await fetch(`${DIRECT_BACKEND_BASE}/api/generations/${generationId}/export-dub-zip`, {
    method: 'POST',
  });
  if (!res.ok) {
    throw new Error('Failed to export multi-language dubbing pack.');
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `VoiceForge_MultiDub_${generationId}.zip`;
  a.click();
  URL.revokeObjectURL(url);
}

export async function fetchGenerations(): Promise<Generation[]> {
  const res = await fetch(`${API_BASE}/api/generations`);
  const data = await res.json();
  return data.generations;
}

export async function deleteGeneration(genId: string): Promise<void> {
  await fetch(`${API_BASE}/api/generations/${genId}`, {
    method: 'DELETE',
  });
}

export async function fetchPronunciations(): Promise<PronunciationRule[]> {
  const res = await fetch(`${API_BASE}/api/pronunciations`);
  const data = await res.json();
  return data.rules;
}

export async function savePronunciation(word: string, spokenAs: string): Promise<PronunciationRule> {
  const res = await fetch(`${API_BASE}/api/pronunciations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ word, spokenAs }),
  });
  const data = await parseJsonSafe(res, 'Failed to save rule');
  return data.rule;
}

export async function testPronunciation(spokenAs: string, voiceId: string = 'persona_kavya', language: string = 'hi'): Promise<string> {
  const res = await fetch(`${DIRECT_BACKEND_BASE}/api/pronunciations/test`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ spokenAs, voiceId, language }),
  });
  const data = await parseJsonSafe(res, 'Failed to test pronunciation');
  return data.audioUrl;
}

export async function deletePronunciation(ruleId: string): Promise<void> {
  await fetch(`${API_BASE}/api/pronunciations/${ruleId}`, {
    method: 'DELETE',
  });
}
