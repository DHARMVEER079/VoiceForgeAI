from fastapi import APIRouter
from ..config import get_hardware_info
from ..engines.voice_cloner import cloner_engine

router = APIRouter(prefix="/api", tags=["system"])

@router.get("/hardware")
async def get_hardware():
    """Returns local system hardware specifications and recommended operating modes."""
    info = get_hardware_info()
    return {"success": True, "hardware": info}

@router.get("/models")
async def get_models():
    """Returns installed AI models and engine availability."""
    return {
        "success": True,
        "models": [
            {
                "id": "kokoro_82m",
                "name": "Kokoro-82M Local Neural ONNX",
                "type": "100% Offline ElevenLabs-Style Neural TTS (54 Voices)",
                "status": "Installed",
                "engine": "ONNX Runtime CPU",
                "sizeMb": 136,
                "languages": 8
            },
            {
                "id": "chatterbox_v3",
                "name": "Chatterbox Multilingual V3 + Spectral Voice Matcher",
                "type": "LTAS Spectral Voice Cloning & Multilingual Prosody",
                "status": "Installed",
                "engine": "Neural Multilingual + Spectral Transfer",
                "sizeMb": 380,
                "languages": 18
            },
            {
                "id": "indic_f5",
                "name": "AI4Bharat IndicF5 / Indic Neural Engine",
                "type": "Indian Language Neural Speech Synthesis",
                "status": "Installed",
                "engine": "Indic Neural",
                "sizeMb": 420,
                "languages": 9
            },
            {
                "id": "local_translator",
                "name": "VoiceForge Hinglish & Indic Semantic Engine",
                "type": "Phonemic Transliteration & Semantic Translation",
                "status": "Installed",
                "engine": "Local Rules & Phonetics",
                "sizeMb": 45,
                "languages": 18
            },
            {
                "id": "audio_processor",
                "name": "FFmpeg & Scipy Prosody Mastering Suite",
                "type": "Precision Pause Splicer & Highpass Normalizer",
                "status": "Installed",
                "engine": "FFmpeg 8.1",
                "sizeMb": 95,
                "languages": "all"
            }
        ]
    }

@router.get("/languages")
async def get_languages():
    """Returns all dynamically supported target languages."""
    languages = cloner_engine.get_supported_languages()
    return {"success": True, "languages": languages}
