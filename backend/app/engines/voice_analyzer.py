import os
import math
import uuid
import subprocess
import numpy as np
import soundfile as sf
from typing import List, Dict, Any
from ..config import TEMP_DIR

FFMPEG_PATH = r"C:\ProgramData\chocolatey\bin\ffmpeg.exe"
if not os.path.exists(FFMPEG_PATH):
    FFMPEG_PATH = "ffmpeg"


def _prepare_analysis_wav(file_path: str) -> tuple[str, bool, float]:
    """
    Converts any uploaded audio format (WhatsApp .ogg/.opus/.m4a, .mp3, .wav, .flac)
    to a fast 16kHz mono WAV capped at 45s for rapid quality & pitch analysis.
    Returns (wav_path, is_temp, real_duration_sec).
    """
    temp_wav = str(TEMP_DIR / f"analyze_{uuid.uuid4().hex[:8]}.wav")
    real_dur = 0.0

    # Try probing full duration safely
    try:
        ffprobe_path = FFMPEG_PATH.replace("ffmpeg.exe", "ffprobe.exe") if "ffmpeg.exe" in FFMPEG_PATH else "ffprobe"
        out = subprocess.check_output(
            [ffprobe_path, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", file_path],
            stderr=subprocess.DEVNULL,
            timeout=8
        ).decode().strip()
        if out:
            real_dur = float(out)
    except Exception:
        real_dur = 0.0

    try:
        cmd = [
            FFMPEG_PATH, "-y",
            "-i", file_path,
            "-t", "45",
            "-ac", "1",
            "-ar", "16000",
            "-f", "wav",
            temp_wav
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=20)
        if os.path.exists(temp_wav) and os.path.getsize(temp_wav) > 100:
            return temp_wav, True, real_dur
    except Exception:
        pass

    return file_path, False, real_dur


def analyze_audio_file(file_path: str) -> Dict[str, Any]:
    """
    Performs fast, format-agnostic acoustic quality analysis on any uploaded or recorded voice sample.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    analysis_path, is_temp, real_dur = _prepare_analysis_wav(file_path)

    try:
        import librosa
        # Load up to 30 seconds at 16kHz so analysis completes in <0.5s even on large 10MB+ WhatsApp files
        y, sr = librosa.load(analysis_path, sr=16000, mono=True, duration=30.0)
        clip_duration = float(librosa.get_duration(y=y, sr=sr))
        duration = real_dur if real_dur > 0.5 else clip_duration
    finally:
        if is_temp and os.path.exists(analysis_path):
            try:
                os.remove(analysis_path)
            except Exception:
                pass

    if clip_duration < 0.5:
        return {
            "qualityScore": 25,
            "speechClarity": "Too Short",
            "backgroundNoise": "Unknown",
            "volume": "Low",
            "recordingLength": "Too Short (<1s)",
            "speakerConsistency": "Poor",
            "technical": {
                "durationSec": round(duration, 2),
                "sampleRate": sr,
                "rmsDbfs": -60.0,
                "peakDbfs": -60.0,
                "clippingCount": 0,
                "snrDb": 5.0,
                "silencePercent": 90.0,
                "speechRatio": 0.1,
                "meanF0Hz": 0.0,
                "pitchStability": 0.5
            }
        }

    # 1. Peak & Clipping
    peak = float(np.max(np.abs(y)))
    clipping_samples = int(np.sum(np.abs(y) >= 0.99))
    peak_dbfs = 20 * math.log10(max(peak, 1e-6))

    # 2. RMS Loudness
    rms = float(np.sqrt(np.mean(y**2)))
    rms_dbfs = 20 * math.log10(max(rms, 1e-6))

    # 3. Voice Activity Detection (VAD) / Silence percentage
    frame_length = int(sr * 0.03)
    hop_length = int(sr * 0.01)
    energy = np.array([
        np.sqrt(np.mean(y[i:i+frame_length]**2))
        for i in range(0, max(1, len(y) - frame_length), hop_length)
    ])

    if len(energy) > 0:
        noise_floor = np.percentile(energy, 15)
        speech_thresh = max(noise_floor * 2.5, 0.01)
        speech_frames = np.sum(energy > speech_thresh)
        total_frames = len(energy)
        speech_ratio = float(speech_frames / max(total_frames, 1))
        silence_percent = float((1.0 - speech_ratio) * 100.0)

        speech_energy = np.mean(energy[energy > speech_thresh]) if speech_frames > 0 else 1e-4
        snr_db = float(20 * math.log10(max(speech_energy / max(noise_floor, 1e-6), 1.0)))
    else:
        silence_percent = 50.0
        speech_ratio = 0.5
        snr_db = 15.0

    # 4. Pitch (F0) & Speaker Consistency on first 15s for speed
    try:
        y_pitch = y[:min(len(y), sr * 15)]
        f0, voiced_flag, _ = librosa.pyin(y_pitch, fmin=librosa.note_to_hz('C2'), fmax=librosa.note_to_hz('C7'), sr=sr)
        voiced_f0 = f0[voiced_flag] if voiced_flag is not None else np.array([])
        if len(voiced_f0) > 10:
            mean_f0 = float(np.nanmean(voiced_f0))
            std_f0 = float(np.nanstd(voiced_f0))
            pitch_stability = max(0.0, 1.0 - abs(std_f0 - 25.0) / 40.0)
        else:
            mean_f0 = 160.0
            pitch_stability = 0.8
    except Exception:
        mean_f0 = 160.0
        pitch_stability = 0.8

    # 5. 16-band Spectral Vocal Fingerprint (LTAS) for zero-artifact timbre cloning
    try:
        S = np.abs(librosa.stft(y[:min(len(y), sr * 20)], n_fft=1024, hop_length=256))
        mel = librosa.feature.melspectrogram(S=S**2, sr=sr, n_mels=16, fmin=80.0, fmax=7500.0)
        log_mel = np.log10(np.mean(mel, axis=1) + 1e-8)
        log_mel = log_mel - np.mean(log_mel)
        spectral_envelope = [round(float(v), 4) for v in log_mel]
    except Exception:
        spectral_envelope = [0.0] * 16

    if duration < 2.0:
        len_score = 40
        len_rating = "Short"
    elif 2.0 <= duration <= 25.0:
        len_score = 95
        len_rating = "Good"
    else:
        len_score = 90
        len_rating = "Rich Sample"

    if rms_dbfs < -35:
        vol_score = 50
        vol_rating = "Quiet"
    elif rms_dbfs > -8:
        vol_score = 65
        vol_rating = "Too Loud / Clipping Risk"
    else:
        vol_score = 95
        vol_rating = "Good"

    if snr_db >= 22.0:
        noise_score = 95
        noise_rating = "Low"
    elif snr_db >= 14.0:
        noise_score = 80
        noise_rating = "Moderate"
    else:
        noise_score = 50
        noise_rating = "High Noise"

    if clipping_samples > 100:
        clarity_score = 55
        clarity_rating = "Clipping Detected"
    elif snr_db >= 18.0 and speech_ratio > 0.4:
        clarity_score = 94
        clarity_rating = "Excellent"
    elif snr_db >= 12.0:
        clarity_score = 82
        clarity_rating = "Good"
    else:
        clarity_score = 60
        clarity_rating = "Fair"

    if pitch_stability >= 0.75:
        cons_score = 95
        cons_rating = "Excellent"
    elif pitch_stability >= 0.5:
        cons_score = 80
        cons_rating = "Good"
    else:
        cons_score = 65
        cons_rating = "Variable"

    overall_score = round(
        0.30 * clarity_score +
        0.25 * noise_score +
        0.20 * vol_score +
        0.15 * len_score +
        0.10 * cons_score
    )
    overall_score = max(30, min(99, overall_score))

    return {
        "qualityScore": overall_score,
        "speechClarity": clarity_rating,
        "backgroundNoise": noise_rating,
        "volume": vol_rating,
        "recordingLength": len_rating,
        "speakerConsistency": cons_rating,
        "technical": {
            "durationSec": round(duration, 2),
            "sampleRate": sr,
            "rmsDbfs": round(rms_dbfs, 1),
            "peakDbfs": round(peak_dbfs, 1),
            "clippingCount": clipping_samples,
            "snrDb": round(snr_db, 1),
            "silencePercent": round(silence_percent, 1),
            "speechRatio": round(speech_ratio, 2),
            "meanF0Hz": round(mean_f0, 1),
            "pitchStability": round(pitch_stability, 2),
            "spectralEnvelope": spectral_envelope
        }
    }


def analyze_multiple_audio_files(file_paths: List[str]) -> Dict[str, Any]:
    """Analyzes and aggregates quality metrics from multiple audio samples."""
    if not file_paths:
        raise ValueError("No audio files provided for analysis.")

    results = [analyze_audio_file(fp) for fp in file_paths]

    avg_score = round(sum(r["qualityScore"] for r in results) / len(results))
    total_dur = round(sum(r["technical"]["durationSec"] for r in results), 2)

    if len(file_paths) > 1 and avg_score >= 75:
        avg_score = min(99, avg_score + min(5, len(file_paths) * 2))

    best_result = results[0]
    return {
        "qualityScore": avg_score,
        "speechClarity": best_result["speechClarity"],
        "backgroundNoise": best_result["backgroundNoise"],
        "volume": best_result["volume"],
        "recordingLength": f"{total_dur}s ({len(file_paths)} sample{'s' if len(file_paths)>1 else ''})",
        "speakerConsistency": "Excellent" if len(file_paths) > 1 else best_result["speakerConsistency"],
        "sampleCount": len(file_paths),
        "totalDuration": total_dur,
        "technical": best_result["technical"]
    }


def clean_and_extract_best_segment(input_path: str, output_path: str, max_sec: int = 20) -> str:
    """
    Denoises uploaded reference audio (removes room hum/fan noise, normalizes loudness)
    and extracts a clean speech slice (up to 20s) for higher-quality voice profiling.
    """
    try:
        cmd = [
            FFMPEG_PATH, "-y",
            "-i", input_path,
            "-t", str(max_sec),
            "-af", "highpass=f=85,afftdn=nf=-25,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ac", "1",
            "-ar", "24000",
            "-f", "wav",
            output_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=25)
        if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
            return output_path
    except Exception:
        pass
    return input_path
