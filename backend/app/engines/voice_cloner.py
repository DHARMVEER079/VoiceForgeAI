import os
import re
import asyncio
import hashlib
import subprocess
import numpy as np
import soundfile as sf
import edge_tts
from typing import List, Dict, Any, Optional
from ..config import SAMPLE_RATE, TEMP_DIR
from .base import TTSEngine
from .prosody_planner import get_prosody_params, _strip_emojis_and_decor
from .audio_processor import apply_persona_timbre, apply_spectral_voice_match, FFMPEG_PATH
from .kokoro_engine import is_kokoro_available, synthesize_with_kokoro
from ..database import db_get_cached_segment, db_save_cached_segment

CACHE_VERSION = "v8_clean_studio"

# Supported Neural Language Voice Mappings
LANGUAGE_VOICE_MAP = {
    "hi": {"male": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural", "default": "hi-IN-MadhurNeural"},
    "en": {"male": "en-US-AndrewMultilingualNeural", "female": "en-US-AvaMultilingualNeural", "default": "en-US-AndrewMultilingualNeural"},
    "es": {"male": "es-ES-AlvaroNeural", "female": "es-ES-ElviraNeural", "default": "es-ES-AlvaroNeural"},
    "fr": {"male": "fr-FR-HenriNeural", "female": "fr-FR-DeniseNeural", "default": "fr-FR-HenriNeural"},
    "de": {"male": "de-DE-ConradNeural", "female": "de-DE-KatjaNeural", "default": "de-DE-ConradNeural"},
    "ta": {"male": "ta-IN-ValluvarNeural", "female": "ta-IN-PallaviNeural", "default": "ta-IN-ValluvarNeural"},
    "te": {"male": "te-IN-MohanNeural", "female": "te-IN-ShrutiNeural", "default": "te-IN-MohanNeural"},
    "mr": {"male": "mr-IN-ManoharNeural", "female": "mr-IN-AarohiNeural", "default": "mr-IN-ManoharNeural"},
    "gu": {"male": "gu-IN-NiranjanNeural", "female": "gu-IN-DhwaniNeural", "default": "gu-IN-NiranjanNeural"},
    "bn": {"male": "bn-IN-BashkarNeural", "female": "bn-IN-TanishaaNeural", "default": "bn-IN-BashkarNeural"},
    "pa": {"male": "pa-IN-OjasNeural", "female": "pa-IN-GurpreetNeural", "default": "pa-IN-OjasNeural"},
    "kn": {"male": "kn-IN-GaganNeural", "female": "kn-IN-SapnaNeural", "default": "kn-IN-GaganNeural"},
    "ml": {"male": "ml-IN-MidhunNeural", "female": "ml-IN-SobhanaNeural", "default": "ml-IN-MidhunNeural"},
    "ja": {"male": "ja-JP-KeitaNeural", "female": "ja-JP-NanamiNeural", "default": "ja-JP-KeitaNeural"},
    "ko": {"male": "ko-KR-InJoonNeural", "female": "ko-KR-SunHiNeural", "default": "ko-KR-InJoonNeural"},
    "pt": {"male": "pt-BR-AntonioNeural", "female": "pt-BR-FranciscaNeural", "default": "pt-BR-AntonioNeural"},
    "it": {"male": "it-IT-DiegoNeural", "female": "it-IT-ElsaNeural", "default": "it-IT-DiegoNeural"},
    "ar": {"male": "ar-SA-HamedNeural", "female": "ar-SA-ZariyahNeural", "default": "ar-SA-HamedNeural"}
}

# Complete 51-Persona Voice Model, Tone & Acoustic Timbre Map
PERSONA_VOICE_MAP = {
    # --- INDIAN HINDI & HINGLISH (26 VOICES) ---
    "persona_dev": {"voice": "hi-IN-MadhurNeural", "rateOffset": -5, "pitchOffset": -4, "timbre": "warm_baritone"},
    "persona_meera": {"voice": "hi-IN-SwaraNeural", "rateOffset": -4, "pitchOffset": -4, "timbre": "velvet_soft"},
    "persona_sameer": {"voice": "hi-IN-MadhurNeural", "rateOffset": 1, "pitchOffset": 0, "timbre": "balanced"},
    "persona_priya": {"voice": "hi-IN-SwaraNeural", "rateOffset": 1, "pitchOffset": 0, "timbre": "bright_crisp"},
    "persona_aarav": {"voice": "hi-IN-MadhurNeural", "rateOffset": 0, "pitchOffset": 0, "timbre": "balanced"},
    "persona_ananya": {"voice": "hi-IN-SwaraNeural", "rateOffset": 0, "pitchOffset": 0, "timbre": "balanced"},
    "persona_rohan": {"voice": "hi-IN-MadhurNeural", "rateOffset": 7, "pitchOffset": 6, "timbre": "radio_punch"},
    "persona_diya": {"voice": "hi-IN-SwaraNeural", "rateOffset": 4, "pitchOffset": 8, "timbre": "bright_crisp"},
    "persona_vikram": {"voice": "hi-IN-MadhurNeural", "rateOffset": -5, "pitchOffset": -9, "timbre": "deep_cinema"},
    "persona_kavya": {"voice": "hi-IN-SwaraNeural", "rateOffset": -2, "pitchOffset": -2, "timbre": "poetic_air"},
    "persona_rishi": {"voice": "hi-IN-MadhurNeural", "rateOffset": -6, "pitchOffset": -5, "timbre": "warm_baritone"},
    "persona_pooja": {"voice": "hi-IN-SwaraNeural", "rateOffset": 2, "pitchOffset": 2, "timbre": "velvet_soft"},
    "persona_aditya": {"voice": "hi-IN-MadhurNeural", "rateOffset": 2, "pitchOffset": 1, "timbre": "radio_punch"},
    "persona_tanvi": {"voice": "hi-IN-SwaraNeural", "rateOffset": 1, "pitchOffset": 1, "timbre": "bright_crisp"},
    "persona_ishaan": {"voice": "hi-IN-MadhurNeural", "rateOffset": 4, "pitchOffset": 3, "timbre": "balanced"},
    "persona_sanjana": {"voice": "hi-IN-SwaraNeural", "rateOffset": -3, "pitchOffset": -1, "timbre": "velvet_soft"},
    "persona_veer": {"voice": "hi-IN-MadhurNeural", "rateOffset": -2, "pitchOffset": -6, "timbre": "deep_cinema"},
    "persona_tara": {"voice": "hi-IN-SwaraNeural", "rateOffset": -6, "pitchOffset": -3, "timbre": "poetic_air"},
    "persona_karan": {"voice": "hi-IN-MadhurNeural", "rateOffset": 1, "pitchOffset": -2, "timbre": "warm_baritone"},
    "persona_nisha": {"voice": "en-IN-NeerjaExpressiveNeural", "rateOffset": 0, "pitchOffset": 2, "timbre": "bright_crisp"},
    "persona_siddharth": {"voice": "hi-IN-MadhurNeural", "rateOffset": -4, "pitchOffset": -7, "timbre": "deep_cinema"},
    "persona_shreya": {"voice": "hi-IN-SwaraNeural", "rateOffset": -1, "pitchOffset": 3, "timbre": "velvet_soft"},
    "persona_pranav": {"voice": "hi-IN-MadhurNeural", "rateOffset": -7, "pitchOffset": -3, "timbre": "whisper_intimate"},
    "persona_radhika": {"voice": "hi-IN-SwaraNeural", "rateOffset": -5, "pitchOffset": -5, "timbre": "poetic_air"},
    "persona_harsh": {"voice": "hi-IN-MadhurNeural", "rateOffset": 5, "pitchOffset": 2, "timbre": "radio_punch"},
    "persona_nandini": {"voice": "hi-IN-SwaraNeural", "rateOffset": -1, "pitchOffset": -2, "timbre": "warm_baritone"},

    # --- INDIAN ENGLISH & BILINGUAL (5 VOICES) ---
    "persona_kabir": {"voice": "en-IN-PrabhatNeural", "rateOffset": -2, "pitchOffset": -2, "timbre": "warm_baritone"},
    "persona_neha": {"voice": "en-IN-NeerjaNeural", "rateOffset": 5, "pitchOffset": 6, "timbre": "bright_crisp"},
    "persona_arjun": {"voice": "en-IN-PrabhatNeural", "rateOffset": 4, "pitchOffset": 3, "timbre": "balanced"},
    "persona_vivek": {"voice": "en-IN-PrabhatNeural", "rateOffset": -5, "pitchOffset": -6, "timbre": "deep_cinema"},
    "persona_meenakshi": {"voice": "en-IN-NeerjaExpressiveNeural", "rateOffset": -2, "pitchOffset": 0, "timbre": "velvet_soft"},

    # --- ELEVENLABS / CHATGPT / GEMINI STYLE HD MULTILINGUAL & GLOBAL VOICES (20 VOICES) ---
    "persona_atlas": {"voice": "en-US-AndrewMultilingualNeural", "rateOffset": 0, "pitchOffset": 0, "timbre": "warm_baritone"},
    "persona_nova": {"voice": "en-US-AvaMultilingualNeural", "rateOffset": 0, "pitchOffset": 1, "timbre": "velvet_soft"},
    "persona_orion": {"voice": "en-US-BrianMultilingualNeural", "rateOffset": -4, "pitchOffset": -5, "timbre": "deep_cinema"},
    "persona_luna": {"voice": "en-US-EmmaMultilingualNeural", "rateOffset": 0, "pitchOffset": 0, "timbre": "poetic_air"},
    "persona_leo": {"voice": "en-US-ChristopherNeural", "rateOffset": 5, "pitchOffset": 3, "timbre": "radio_punch"},
    "persona_maya": {"voice": "en-US-JennyNeural", "rateOffset": -1, "pitchOffset": 0, "timbre": "velvet_soft"},
    "persona_marcus": {"voice": "en-US-AndrewMultilingualNeural", "rateOffset": -5, "pitchOffset": -6, "timbre": "deep_cinema"},
    "persona_serena": {"voice": "en-US-AvaMultilingualNeural", "rateOffset": -3, "pitchOffset": -2, "timbre": "poetic_air"},
    "persona_liam": {"voice": "en-AU-WilliamMultilingualNeural", "rateOffset": 0, "pitchOffset": 0, "timbre": "warm_baritone"},
    "persona_elena": {"voice": "en-US-EmmaMultilingualNeural", "rateOffset": -5, "pitchOffset": -2, "timbre": "whisper_intimate"},
    "persona_dante": {"voice": "en-US-BrianMultilingualNeural", "rateOffset": -7, "pitchOffset": -9, "timbre": "deep_cinema"},
    "persona_julian": {"voice": "en-GB-OliverNeural", "rateOffset": -3, "pitchOffset": -3, "timbre": "warm_baritone"},
    "persona_clara": {"voice": "en-CA-ClaraNeural", "rateOffset": -2, "pitchOffset": 0, "timbre": "velvet_soft"},
    "persona_ethan": {"voice": "en-US-GuyNeural", "rateOffset": -2, "pitchOffset": -2, "timbre": "warm_baritone"},
    "persona_aria": {"voice": "en-US-AriaNeural", "rateOffset": 1, "pitchOffset": 1, "timbre": "bright_crisp"},
    "persona_chloe": {"voice": "en-GB-HollieNeural", "rateOffset": -1, "pitchOffset": 1, "timbre": "poetic_air"},
    "persona_noah": {"voice": "en-US-SteffanNeural", "rateOffset": 0, "pitchOffset": -2, "timbre": "balanced"},
    "persona_grace": {"voice": "en-US-MichelleNeural", "rateOffset": -6, "pitchOffset": -2, "timbre": "whisper_intimate"},
    "persona_victor": {"voice": "en-US-RogerNeural", "rateOffset": 3, "pitchOffset": 0, "timbre": "radio_punch"},
    "persona_harper": {"voice": "en-AU-NatashaNeural", "rateOffset": 2, "pitchOffset": 2, "timbre": "bright_crisp"},

    # --- KOKORO-82M LOCAL OFFLINE NEURAL VOICES (8 STUDIO VOICES) ---
    "persona_kokoro_heart": {"engine": "kokoro", "voice": "af_heart", "blend": "af_bella", "rateOffset": 0, "pitchOffset": 0, "timbre": "velvet_soft"},
    "persona_kokoro_bella": {"engine": "kokoro", "voice": "af_bella", "blend": "af_sky", "rateOffset": -2, "pitchOffset": 0, "timbre": "poetic_air"},
    "persona_kokoro_michael": {"engine": "kokoro", "voice": "am_michael", "blend": "am_adam", "rateOffset": 0, "pitchOffset": 0, "timbre": "warm_baritone"},
    "persona_kokoro_fenrir": {"engine": "kokoro", "voice": "am_fenrir", "blend": "am_onyx", "rateOffset": -3, "pitchOffset": 0, "timbre": "deep_cinema"},
    "persona_kokoro_george": {"engine": "kokoro", "voice": "bm_george", "blend": "bm_lewis", "rateOffset": -2, "pitchOffset": 0, "timbre": "warm_baritone"},
    "persona_kokoro_emma": {"engine": "kokoro", "voice": "bf_emma", "blend": "bf_isabella", "rateOffset": -1, "pitchOffset": 0, "timbre": "poetic_air"},
    "persona_kokoro_asha": {"engine": "kokoro", "voice": "hf_alpha", "blend": "hf_beta", "rateOffset": -2, "pitchOffset": 0, "timbre": "velvet_soft"},
    "persona_kokoro_arnav": {"engine": "kokoro", "voice": "hm_omega", "blend": "hm_psi", "rateOffset": -2, "pitchOffset": 0, "timbre": "warm_baritone"},
}


def _prepare_spoken_text(text: str) -> str:
    """
    Prepares natural text for neural TTS synthesis without altering displayed UI segments:
    - Strips decorative emojis ('⭐', '✨', etc.) so 'The Little Star ⭐' isn't read as 'star star'
    - Removes literal quote marks that cause artificial TTS hesitations
    - Softens heading colons ('Moral:', 'सीख:') into phrasing pauses
    - Expands ellipses into clean phrasing pauses
    """
    cleaned = _strip_emojis_and_decor(text)
    cleaned = cleaned.replace('"', '').replace('“', '').replace('”', '')
    cleaned = re.sub(r'^(सीख|निष्कर्ष|संदेश|Moral|Lesson|Note)\s*:\s*', r'\1... ', cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace('...', ', ')
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


def _trim_tts_dead_silence(y: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    """
    Trims EdgeTTS's ~200-350ms built-in leading and trailing dead silence,
    keeping a tight natural acoustic onset/decay cushion with smooth edge fades.
    """
    if len(y) < int(0.08 * sr):
        return y

    peak = float(np.max(np.abs(y)))
    if peak < 1e-5:
        return y

    thresh = max(peak * 0.01, 1e-4)
    active = np.where(np.abs(y) > thresh)[0]
    if len(active) == 0:
        return y

    pre_pad = int(0.020 * sr)
    post_pad = int(0.045 * sr)
    start = max(0, int(active[0]) - pre_pad)
    end = min(len(y), int(active[-1]) + post_pad)
    trimmed = y[start:end].astype(np.float32)

    fade_in = min(int(0.008 * sr), len(trimmed) // 4)
    fade_out = min(int(0.012 * sr), len(trimmed) // 4)
    if fade_in > 1:
        trimmed[:fade_in] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade_in, dtype=np.float32)))
    if fade_out > 1:
        trimmed[-fade_out:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_out, dtype=np.float32)))

    return trimmed


class VoiceForgeCloner(TTSEngine):
    def __init__(self):
        self._id = "voiceforge_multilingual_v3"
        self._name = "Chatterbox Multilingual V3 & Indic Neural Engine"

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    def get_supported_languages(self) -> List[Dict[str, str]]:
        return [
            {"code": "hi", "name": "Hindi (हिन्दी)", "flag": "🇮🇳", "engine": "Indic Neural / Chatterbox"},
            {"code": "en", "name": "English", "flag": "🇺🇸", "engine": "Chatterbox Multilingual"},
            {"code": "ta", "name": "Tamil (தமிழ்)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "te", "name": "Telugu (తెలుగు)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "mr", "name": "Marathi (मराठी)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "gu", "name": "Gujarati (ગુજરાતી)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "bn", "name": "Bengali (বাংলা)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "pa", "name": "Punjabi (ਪੰਜਾਬੀ)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "kn", "name": "Kannada (ಕನ್ನಡ)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "ml", "name": "Malayalam (മലയാളം)", "flag": "🇮🇳", "engine": "Indic Neural"},
            {"code": "es", "name": "Spanish (Español)", "flag": "🇪🇸", "engine": "Chatterbox Multilingual"},
            {"code": "fr", "name": "French (Français)", "flag": "🇫🇷", "engine": "Chatterbox Multilingual"},
            {"code": "de", "name": "German (Deutsch)", "flag": "🇩🇪", "engine": "Chatterbox Multilingual"},
            {"code": "ja", "name": "Japanese (日本語)", "flag": "🇯🇵", "engine": "Chatterbox Multilingual"},
            {"code": "ko", "name": "Korean (한국어)", "flag": "🇰🇷", "engine": "Chatterbox Multilingual"},
            {"code": "pt", "name": "Portuguese (Português)", "flag": "🇧🇷", "engine": "Chatterbox Multilingual"},
            {"code": "it", "name": "Italian (Italiano)", "flag": "🇮🇹", "engine": "Chatterbox Multilingual"},
            {"code": "ar", "name": "Arabic (العربية)", "flag": "🇸🇦", "engine": "Chatterbox Multilingual"}
        ]

    async def analyze_reference(self, audio_paths: List[str]) -> Dict[str, Any]:
        from .voice_analyzer import analyze_multiple_audio_files
        return analyze_multiple_audio_files(audio_paths)

    def _determine_voice_gender(self, voice_profile: Optional[Dict[str, Any]]) -> str:
        if not voice_profile:
            return "male"
        metrics = voice_profile.get("metrics", {})
        tech = metrics.get("technical", {})
        mean_f0 = tech.get("meanF0Hz", 160.0)
        return "female" if mean_f0 > 175.0 else "male"

    def _compute_segment_hash(
        self,
        text: str,
        voice_id: str,
        lang: str,
        speed: float,
        pitch: float,
        emotion: str,
        style: str = "conversational",
        emotion_intensity: float = 0.6,
        naturalness: float = 0.75,
        rate_delta: int = 0,
        pitch_delta: int = 0,
        gain_db: float = 0.0,
        is_whisper: bool = False
    ) -> str:
        content = (
            f"{CACHE_VERSION}_{text}_{voice_id}_{lang}_{speed:.2f}_{pitch:.2f}_"
            f"{emotion}_{style}_{emotion_intensity:.2f}_{naturalness:.2f}_"
            f"{rate_delta}_{pitch_delta}_{gain_db:.2f}_{int(is_whisper)}"
        ).encode("utf-8")
        return hashlib.md5(content).hexdigest()

    async def generate_segment(
        self,
        text: str,
        voice_profile: Optional[Dict[str, Any]],
        language: str,
        speed: float,
        pitch: float,
        emotion: str,
        style: str,
        output_path: str,
        voice_id: Optional[str] = None,
        emotion_intensity: float = 0.6,
        naturalness: float = 0.75,
        rate_delta: int = 0,
        pitch_delta: int = 0,
        gain_db: float = 0.0,
        is_whisper: bool = False
    ) -> float:
        """
        Synthesizes a single segment with ElevenLabs-grade expressive storytelling prosody,
        per-persona acoustic timbre shaping, whisper intimacy, and clean breath trimming.
        """
        spoken_text = _prepare_spoken_text(text)
        if not spoken_text or not any(ch.isalnum() for ch in spoken_text):
            silent = np.zeros(int(SAMPLE_RATE * 0.2), dtype=np.float32)
            sf.write(output_path, silent, SAMPLE_RATE)
            return 0.2

        eff_voice_id = voice_id or (voice_profile.get("id", "default") if voice_profile else "default")
        seg_hash = self._compute_segment_hash(
            spoken_text, eff_voice_id, language, speed, pitch, emotion,
            style=style, emotion_intensity=emotion_intensity, naturalness=naturalness,
            rate_delta=rate_delta, pitch_delta=pitch_delta, gain_db=gain_db, is_whisper=is_whisper
        )

        cached = db_get_cached_segment(seg_hash)
        if cached and os.path.exists(cached["audioPath"]):
            y, sr = sf.read(cached["audioPath"])
            sf.write(output_path, y, sr)
            return float(cached["duration"])

        persona_rate_offset = 0
        persona_pitch_offset = 0
        persona_timbre = "balanced"
        use_kokoro = False
        kokoro_blend = None
        spectral_envelope = None

        if eff_voice_id in PERSONA_VOICE_MAP:
            p_info = PERSONA_VOICE_MAP[eff_voice_id]
            voice_name = p_info["voice"]
            persona_rate_offset = p_info["rateOffset"]
            persona_pitch_offset = p_info["pitchOffset"]
            persona_timbre = p_info.get("timbre", "balanced")
            if p_info.get("engine") == "kokoro" and is_kokoro_available():
                use_kokoro = True
                kokoro_blend = p_info.get("blend")
            else:
                if p_info.get("engine") == "kokoro":
                    # Cloud/Render fallback when local 114MB Kokoro ONNX model isn't bundled
                    kokoro_fallback_map = {
                        "af_": "en-US-AvaMultilingualNeural",
                        "am_": "en-US-AndrewMultilingualNeural",
                        "bf_": "en-GB-SoniaNeural",
                        "bm_": "en-GB-RyanNeural",
                        "hf_": "hi-IN-SwaraNeural",
                        "hm_": "hi-IN-MadhurNeural",
                    }
                    voice_name = next((v for prefix, v in kokoro_fallback_map.items() if voice_name.startswith(prefix)), "en-US-AndrewMultilingualNeural")

                # Smart cross-language compatibility: ensure non-multilingual voices never sound stiff or fail on foreign scripts
                is_multilingual_edge = "Multilingual" in voice_name
                is_female_voice = any(tok in voice_name for tok in ["Swara", "Neerja", "Ava", "Emma", "Jenny", "Aria", "Michelle", "Clara", "Hollie", "Natasha", "Sonia", "Pallavi", "Shruti", "Aarohi", "Dhwani", "Tanishaa", "Gurpreet", "Sapna", "Sobhana", "Elvira", "Denise", "Katja"])
                gender_key = "female" if is_female_voice else "male"

                if language == "hi" and not (voice_name.startswith("hi-IN") or is_multilingual_edge):
                    voice_name = LANGUAGE_VOICE_MAP["hi"][gender_key]
                elif language == "en" and voice_name.startswith("hi-IN"):
                    # Use expressive Indian English or HD Multilingual so English text sounds genuinely natural!
                    voice_name = "en-IN-NeerjaExpressiveNeural" if is_female_voice else "en-IN-PrabhatNeural"
                elif language not in ("hi", "en") and not is_multilingual_edge and not voice_name.startswith(f"{language}-"):
                    lang_cfg = LANGUAGE_VOICE_MAP.get(language, LANGUAGE_VOICE_MAP["en"])
                    voice_name = lang_cfg.get(gender_key, lang_cfg["default"])
        else:
            gender = self._determine_voice_gender(voice_profile)
            lang_config = LANGUAGE_VOICE_MAP.get(language, LANGUAGE_VOICE_MAP["hi"])
            voice_name = lang_config.get(gender, lang_config.get("default", "hi-IN-MadhurNeural"))

            # Real speaker pitch & spectral vocal-timbre transfer from uploaded reference profile
            tech = (voice_profile or {}).get("metrics", {}).get("technical", {})
            user_f0 = float(tech.get("meanF0Hz") or 0.0)
            if user_f0 > 60.0:
                base_f0 = 200.0 if gender == "female" else 128.0
                persona_pitch_offset = int(max(-14, min(14, (user_f0 - base_f0) * 0.28)))
            spectral_envelope = tech.get("spectralEnvelope")

        prosody = get_prosody_params(
            emotion=emotion,
            emotion_intensity=emotion_intensity,
            style=style,
            speed=speed,
            pitch=pitch,
            naturalness=naturalness
        )

        total_rate_pct = max(-35, min(50, prosody["ratePct"] + persona_rate_offset + rate_delta))
        rate_str = f"{'+' if total_rate_pct >= 0 else ''}{total_rate_pct}%"

        total_pitch_hz = max(-22, min(22, prosody["pitchHz"] + persona_pitch_offset + pitch_delta))
        pitch_str = f"{'+' if total_pitch_hz >= 0 else ''}{total_pitch_hz}Hz"

        temp_raw_path = str(TEMP_DIR / f"raw_{seg_hash}.mp3")

        if use_kokoro and language in ["en", "hi", "es", "fr", "it", "ja", "pt"]:
            kokoro_speed = max(0.75, min(1.45, 1.0 + (total_rate_pct / 100.0)))
            y = await asyncio.to_thread(
                synthesize_with_kokoro,
                spoken_text,
                voice_name,
                language,
                kokoro_speed,
                kokoro_blend,
                0.25
            )
            y = _trim_tts_dead_silence(y, sr=SAMPLE_RATE)
        else:
            last_err = None
            for attempt in range(3):
                try:
                    communicate = edge_tts.Communicate(
                        text=spoken_text,
                        voice=voice_name,
                        rate=rate_str,
                        pitch=pitch_str,
                        connect_timeout=8,
                        receive_timeout=18,
                        max_retries=1,
                        retry_delay=0.5
                    )
                    await communicate.save(temp_raw_path)
                    last_err = None
                    break
                except Exception as exc:
                    last_err = exc
                    if attempt < 2:
                        await asyncio.sleep(0.4 * (attempt + 1))
            if last_err is not None:
                raise last_err

            temp_decode_wav = f"{temp_raw_path}.wav"
            try:
                subprocess.run(
                    [FFMPEG_PATH, "-y", "-i", temp_raw_path, "-ar", str(SAMPLE_RATE), "-ac", "1", "-f", "wav", temp_decode_wav],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True,
                    timeout=15
                )
                y, _ = sf.read(temp_decode_wav, dtype="float32")
            except Exception:
                import librosa
                y, _ = librosa.load(temp_raw_path, sr=SAMPLE_RATE, mono=True)
            finally:
                for p in (temp_raw_path, temp_decode_wav):
                    if os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass
            y = _trim_tts_dead_silence(y, sr=SAMPLE_RATE)

        # Apply persona-specific acoustic timbre + optional whisper breath intimacy
        whisper_active = bool(is_whisper or prosody.get("whisperMode", False))
        y = apply_persona_timbre(y, timbre=persona_timbre, whisper_mode=whisper_active, sr=SAMPLE_RATE)

        # Apply user's uploaded spectral vocal fingerprint if using a cloned voice profile
        if spectral_envelope:
            y = apply_spectral_voice_match(y, spectral_envelope, sr=SAMPLE_RATE)

        rms = float(np.sqrt(np.mean(y ** 2))) if len(y) > 0 else 0.0
        if rms > 1e-4:
            target_rms = 0.14
            level_gain = min(2.2, max(0.5, target_rms / rms))
            y = y * level_gain

        total_gain_db = prosody["gainDb"] + gain_db
        if abs(total_gain_db) > 0.05:
            y = y * (10.0 ** (total_gain_db / 20.0))

        peak = float(np.max(np.abs(y))) if len(y) > 0 else 0.0
        if peak > 0.92:
            y = y * (0.92 / peak)

        sf.write(output_path, y.astype(np.float32), SAMPLE_RATE, subtype='PCM_16')
        duration = float(len(y) / SAMPLE_RATE)

        db_save_cached_segment(seg_hash, output_path, duration)

        if os.path.exists(temp_raw_path):
            try:
                os.remove(temp_raw_path)
            except Exception:
                pass

        return round(duration, 2)

# Global singleton
cloner_engine = VoiceForgeCloner()
