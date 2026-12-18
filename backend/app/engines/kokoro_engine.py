import os
import threading
import numpy as np
from pathlib import Path
from typing import Optional
from ..config import DATA_DIR, SAMPLE_RATE

MODELS_DIR = DATA_DIR / "models"
KOKORO_MODEL_PATH = MODELS_DIR / "kokoro-v1.0.int8.onnx"
KOKORO_VOICES_PATH = MODELS_DIR / "voices-v1.0.bin"

_kokoro_lock = threading.Lock()
_kokoro_instance = None


def is_kokoro_available() -> bool:
    return KOKORO_MODEL_PATH.exists() and KOKORO_VOICES_PATH.exists()


def _get_kokoro():
    global _kokoro_instance
    if _kokoro_instance is None:
        with _kokoro_lock:
            if _kokoro_instance is None:
                import onnxruntime as rt
                from kokoro_onnx import Kokoro
                opts = rt.SessionOptions()
                opts.intra_op_num_threads = 6
                opts.inter_op_num_threads = 1
                opts.graph_optimization_level = rt.GraphOptimizationLevel.ORT_ENABLE_ALL
                sess = rt.InferenceSession(
                    str(KOKORO_MODEL_PATH),
                    sess_options=opts,
                    providers=["CPUExecutionProvider"]
                )
                _kokoro_instance = Kokoro.from_session(sess, str(KOKORO_VOICES_PATH))
    return _kokoro_instance


def synthesize_with_kokoro(
    text: str,
    voice_name: str,
    lang: str = "en",
    speed: float = 1.0,
    blend_voice: Optional[str] = None,
    blend_weight: float = 0.25
) -> np.ndarray:
    """
    Generates 24kHz float32 audio locally on CPU using Kokoro-82M ONNX.
    Supports blending two 256-dim speaker style vectors for custom warmth/timbre tuning.
    """
    k = _get_kokoro()

    # Map app language code to Kokoro phonemizer language code
    lang_map = {
        "hi": "hi",
        "en": "en-gb" if voice_name.startswith(("bf_", "bm_")) else "en-us",
        "es": "es",
        "fr": "fr-fr",
        "it": "it",
        "ja": "ja",
        "pt": "pt-br"
    }
    kokoro_lang = lang_map.get(lang, "en-us")

    # Safely clamp speed for Kokoro (0.7 - 1.5)
    safe_speed = max(0.7, min(1.5, float(speed)))

    # Optional speaker embedding blend
    voice_param = voice_name
    if blend_voice and blend_voice in k.voices and voice_name in k.voices:
        v1 = k.get_voice_style(voice_name)
        v2 = k.get_voice_style(blend_voice)
        w = max(0.0, min(0.5, blend_weight))
        voice_param = (1.0 - w) * v1 + w * v2

    samples, sr = k.create(text, voice=voice_param, speed=safe_speed, lang=kokoro_lang)
    if sr != SAMPLE_RATE:
        import librosa
        samples = librosa.resample(samples.astype(np.float32), orig_sr=sr, target_sr=SAMPLE_RATE)

    return np.asarray(samples, dtype=np.float32)
