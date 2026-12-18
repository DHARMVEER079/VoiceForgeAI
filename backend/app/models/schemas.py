from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class SpeechSegment(BaseModel):
    id: str
    text: str
    pauseBeforeMs: int = 0
    pauseAfterMs: int = 230
    emphasis: str = "none" # none, light, medium, strong
    emotion: Optional[str] = None
    speed: Optional[float] = None
    role: Optional[str] = None
    voiceId: Optional[str] = None
    speakerLabel: Optional[str] = None
    rateDelta: Optional[int] = 0
    pitchDelta: Optional[int] = 0
    gainDb: Optional[float] = 0.0
    audioPath: Optional[str] = None
    duration: Optional[float] = None

class GenerationRequest(BaseModel):
    voiceId: str
    inputText: str
    targetText: Optional[str] = None
    sourceLanguage: str = "auto"
    targetLanguage: str = "hi"
    mode: str = "direct" # direct, script
    translationStyle: str = "natural" # natural, literal, professional, casual
    emotion: str = "natural"
    emotionIntensity: float = 0.5
    speakingStyle: str = "conversational"
    speed: float = 1.0
    pitch: float = 1.0
    naturalness: float = 0.6
    multiSpeaker: bool = False
    backgroundAmbience: str = "none"
    ambienceVolume: float = 0.18
    segments: Optional[List[SpeechSegment]] = None

class RegenerateSegmentRequest(BaseModel):
    generationId: str
    segmentId: str
    newText: Optional[str] = None
    pauseBeforeMs: Optional[int] = None
    pauseAfterMs: Optional[int] = None
    emphasis: Optional[str] = None
    speed: Optional[float] = None
    emotion: Optional[str] = None
    voiceId: Optional[str] = None

class TranslationRequest(BaseModel):
    text: str
    sourceLanguage: str = "auto"
    targetLanguage: str = "hi"
    mode: str = "direct" # direct, script
    style: str = "natural"

class PronunciationRequest(BaseModel):
    word: str
    spokenAs: str
    language: str = "all"
