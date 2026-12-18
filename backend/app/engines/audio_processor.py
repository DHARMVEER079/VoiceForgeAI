import os
import subprocess
import numpy as np
import soundfile as sf
from scipy import signal
from typing import List
from ..config import SAMPLE_RATE

FFMPEG_PATH = r"C:\ProgramData\chocolatey\bin\ffmpeg.exe"
if not os.path.exists(FFMPEG_PATH):
    FFMPEG_PATH = "ffmpeg"


def create_silence(duration_ms: int, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Generates silence array for the given duration in ms."""
    num_samples = int((duration_ms / 1000.0) * sr)
    if num_samples <= 0:
        return np.zeros(0, dtype=np.float32)
    return np.zeros(num_samples, dtype=np.float32)


def apply_spectral_voice_match(y: np.ndarray, target_envelope: List[float], sr: int = SAMPLE_RATE) -> np.ndarray:
    """
    Zero-phase spectral vocal-timbre transfer: smoothly shapes the generated voice's
    frequency balance to match the uploaded speaker's 16-band LTAS vocal fingerprint.
    """
    if not target_envelope or len(target_envelope) != 16 or len(y) < 512:
        return y
    try:
        import librosa
        S = np.abs(librosa.stft(y, n_fft=1024, hop_length=256))
        mel = librosa.feature.melspectrogram(S=S**2, sr=sr, n_mels=16, fmin=80.0, fmax=7500.0)
        src_log = np.log10(np.mean(mel, axis=1) + 1e-8)
        src_log = src_log - np.mean(src_log)

        tgt_log = np.asarray(target_envelope, dtype=np.float64)
        # Delta in dB (10 * log10 power -> amplitude ratio = 10**(delta*10/20))
        delta_db = np.clip((tgt_log - src_log) * 8.0, -4.5, 4.5)

        mel_freqs = librosa.mel_frequencies(n_mels=16, fmin=80.0, fmax=7500.0)
        n_fft = len(y)
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
        curve_db = np.interp(freqs, mel_freqs, delta_db, left=delta_db[0], right=delta_db[-1] * 0.5)
        gain_lin = 10.0 ** (curve_db / 20.0)

        spec = np.fft.rfft(y.astype(np.float64))
        matched = np.fft.irfft(spec * gain_lin, n=n_fft)
        return matched.astype(np.float32)
    except Exception:
        return y


def highpass_filter(y: np.ndarray, sr: int = SAMPLE_RATE, cutoff: float = 68.0) -> np.ndarray:
    """Applies a Butterworth high-pass filter to remove sub-bass rumble."""
    if len(y) < 100:
        return y
    sos = signal.butter(4, cutoff, 'hp', fs=sr, output='sos')
    return signal.sosfilt(sos, y).astype(np.float32)


def _peaking_eq_coeffs(freq: float, gain_db: float, q: float, sr: int):
    """Computes second-order peaking EQ filter coefficients (b, a)."""
    a0_amp = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * freq / sr
    alpha = np.sin(w0) / (2.0 * q)

    b0 = 1.0 + alpha * a0_amp
    b1 = -2.0 * np.cos(w0)
    b2 = 1.0 - alpha * a0_amp
    a0 = 1.0 + alpha / a0_amp
    a1 = -2.0 * np.cos(w0)
    a2 = 1.0 - alpha / a0_amp

    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return b, a


def apply_persona_timbre(y: np.ndarray, timbre: str = "balanced", whisper_mode: bool = False, sr: int = SAMPLE_RATE) -> np.ndarray:
    """
    Applies clean, artifact-free spectral vocal character shaping per persona
    and optional close-mic whisper intimacy (without phase-vocoder metallic distortion).
    """
    if len(y) < 256:
        return y

    x = y.astype(np.float64)

    if timbre == "deep_cinema":
        b1, a1 = _peaking_eq_coeffs(145.0, 3.2, 0.8, sr)
        b2, a2 = _peaking_eq_coeffs(2600.0, -1.5, 1.2, sr)
        x = signal.lfilter(b1, a1, x)
        x = signal.lfilter(b2, a2, x)
    elif timbre == "warm_baritone":
        b1, a1 = _peaking_eq_coeffs(180.0, 2.5, 0.85, sr)
        b2, a2 = _peaking_eq_coeffs(4200.0, -1.2, 1.3, sr)
        x = signal.lfilter(b1, a1, x)
        x = signal.lfilter(b2, a2, x)
    elif timbre == "velvet_soft":
        b1, a1 = _peaking_eq_coeffs(230.0, 2.2, 0.8, sr)
        b2, a2 = _peaking_eq_coeffs(3600.0, -2.0, 1.2, sr)
        b3, a3 = _peaking_eq_coeffs(7200.0, 1.4, 0.7, sr)
        x = signal.lfilter(b1, a1, x)
        x = signal.lfilter(b2, a2, x)
        x = signal.lfilter(b3, a3, x)
    elif timbre == "poetic_air":
        b1, a1 = _peaking_eq_coeffs(250.0, 1.6, 0.8, sr)
        b2, a2 = _peaking_eq_coeffs(6200.0, 2.0, 0.8, sr)
        b3, a3 = _peaking_eq_coeffs(3200.0, -1.4, 1.4, sr)
        x = signal.lfilter(b1, a1, x)
        x = signal.lfilter(b2, a2, x)
        x = signal.lfilter(b3, a3, x)
    elif timbre == "bright_crisp":
        b1, a1 = _peaking_eq_coeffs(2800.0, 1.4, 1.0, sr)
        b2, a2 = _peaking_eq_coeffs(6800.0, 1.8, 0.8, sr)
        x = signal.lfilter(b1, a1, x)
        x = signal.lfilter(b2, a2, x)
    elif timbre == "radio_punch":
        b1, a1 = _peaking_eq_coeffs(160.0, 2.4, 0.9, sr)
        b2, a2 = _peaking_eq_coeffs(3000.0, 1.6, 1.1, sr)
        x = signal.lfilter(b1, a1, x)
        x = signal.lfilter(b2, a2, x)
        x = np.tanh(x * 1.25) / 1.25
    elif timbre == "whisper_intimate":
        whisper_mode = True

    if whisper_mode:
        # Close-mic airy whisper treatment: gentle warm proximity + soft breath air + tame mid bite
        bw1, aw1 = _peaking_eq_coeffs(210.0, 2.0, 0.85, sr)
        bw2, aw2 = _peaking_eq_coeffs(2200.0, -3.0, 1.0, sr)
        bw3, aw3 = _peaking_eq_coeffs(5800.0, 2.8, 0.75, sr)
        x = signal.lfilter(bw1, aw1, x)
        x = signal.lfilter(bw2, aw2, x)
        x = signal.lfilter(bw3, aw3, x)

    return x.astype(np.float32)


def apply_natural_studio_warmth(y: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    """
    Applies broadcast condenser-mic vocal warmth, de-harshes metallic upper-mid TTS resonance,
    adds ultra-subtle close-mic studio early reflections (~3.5% wet, zero audible echo)
    plus an imperceptible room-air floor (-66 dBFS) and gentle soft-knee vocal compression.
    """
    if len(y) < 256:
        return y

    x = y.astype(np.float64)

    # 1. Warm chest/body presence (+2.2 dB @ 190 Hz)
    b_warm, a_warm = _peaking_eq_coeffs(freq=190.0, gain_db=2.2, q=0.8, sr=sr)
    x = signal.lfilter(b_warm, a_warm, x)

    # 2. De-harsh metallic/buzzy synthetic TTS upper-mids (-2.4 dB @ 3750 Hz)
    b_deharsh, a_deharsh = _peaking_eq_coeffs(freq=3750.0, gain_db=-2.4, q=1.35, sr=sr)
    x = signal.lfilter(b_deharsh, a_deharsh, x)

    # 3. Silky breath/air clarity (+1.0 dB @ 7800 Hz)
    b_air, a_air = _peaking_eq_coeffs(freq=7800.0, gain_db=1.0, q=0.7, sr=sr)
    x = signal.lfilter(b_air, a_air, x)

    # 4. Ultra-subtle close-mic booth early reflections (14ms & 26ms warm taps at -28 dB)
    # Eliminates bone-dry 'AI in a vacuum' signature with zero audible echo
    tap1 = int(0.014 * sr)
    tap2 = int(0.026 * sr)
    if len(x) > tap2 + 64:
        ref = np.zeros_like(x)
        ref[tap1:] += 0.028 * x[:-tap1]
        ref[tap2:] += 0.018 * x[:-tap2]
        sos_ref = signal.butter(1, 2800.0, 'lp', fs=sr, output='sos')
        x = x + signal.sosfilt(sos_ref, ref)

    # 5. Soft-knee broadcast vocal compression & analog saturation
    x = np.tanh(x * 1.18) / 1.18

    return x.astype(np.float32)


def normalize_audio(y: np.ndarray, target_peak_db: float = -1.2) -> np.ndarray:
    """Normalizes audio to target peak dBFS without clipping."""
    peak = np.max(np.abs(y))
    if peak <= 1e-6:
        return y
    target_amp = 10.0 ** (target_peak_db / 20.0)
    return (y * (target_amp / peak)).astype(np.float32)


def generate_ambient_soundbed(ambience_type: str, num_samples: int, sr: int = SAMPLE_RATE) -> np.ndarray:
    """
    Synthesizes warm, musical, copyright-free studio ambient soundscapes procedurally
    for storytelling, meditation, bedtime, and cinematic narration.
    """
    if num_samples <= 0 or ambience_type == "none":
        return np.zeros(max(0, num_samples), dtype=np.float32)

    t = np.arange(num_samples, dtype=np.float64) / sr
    amb = np.zeros(num_samples, dtype=np.float64)

    if ambience_type == "soft_piano":
        # Gentle felt-piano chord progression: Cmaj7 -> Am7 -> Fmaj7 -> G6 (4s per chord)
        chords = [
            [261.63, 329.63, 392.00, 493.88],
            [220.00, 261.63, 329.63, 392.00],
            [174.61, 220.00, 261.63, 329.63],
            [196.00, 246.94, 293.66, 329.63],
        ]
        chord_len = 4.0
        for idx in range(int(np.ceil((num_samples / sr) / chord_len))):
            start_s = int(idx * chord_len * sr)
            end_s = min(num_samples, int((idx + 1) * chord_len * sr))
            seg_len = end_s - start_s
            if seg_len <= 10:
                continue
            local_t = np.arange(seg_len, dtype=np.float64) / sr
            notes = chords[idx % len(chords)]
            block = np.zeros(seg_len, dtype=np.float64)
            for n_i, freq in enumerate(notes):
                onset = n_i * 0.14
                note_t = np.maximum(0.0, local_t - onset)
                env = np.where(local_t >= onset, np.exp(-note_t * 0.85) * (1.0 - np.exp(-note_t * 45.0)), 0.0)
                tone = np.sin(2.0 * np.pi * freq * note_t) + 0.18 * np.sin(4.0 * np.pi * freq * note_t)
                block += tone * env * 0.22
            amb[start_s:end_s] += block
        sos_lp = signal.butter(2, 1600.0, 'lp', fs=sr, output='sos')
        amb = signal.sosfilt(sos_lp, amb)

    elif ambience_type == "warm_lofi":
        # Cozy Rhodes electric-piano pad + subtle analog warmth
        chords = [
            [196.00, 246.94, 293.66, 369.99],
            [164.81, 196.00, 246.94, 293.66],
            [146.83, 174.61, 220.00, 261.63],
            [174.61, 220.00, 261.63, 329.63],
        ]
        chord_len = 3.6
        for idx in range(int(np.ceil((num_samples / sr) / chord_len))):
            start_s = int(idx * chord_len * sr)
            end_s = min(num_samples, int((idx + 1) * chord_len * sr))
            seg_len = end_s - start_s
            if seg_len <= 10:
                continue
            local_t = np.arange(seg_len, dtype=np.float64) / sr
            env = np.sin(np.pi * (local_t / chord_len)) ** 0.4
            wobble = 1.0 + 0.0018 * np.sin(2.0 * np.pi * 0.45 * local_t)
            block = np.zeros(seg_len, dtype=np.float64)
            for freq in chords[idx % len(chords)]:
                block += (np.sin(2.0 * np.pi * freq * wobble * local_t) + 0.12 * np.sin(6.0 * np.pi * freq * local_t)) * 0.20
            amb[start_s:end_s] += block * env
        sos_lp = signal.butter(2, 1300.0, 'lp', fs=sr, output='sos')
        amb = signal.sosfilt(sos_lp, amb)

    elif ambience_type == "night_rain":
        # Calming soft rainfall + distant warm low-frequency breeze
        rng = np.random.default_rng(101)
        white = rng.standard_normal(num_samples)
        sos_rain = signal.butter(2, [250.0, 2800.0], 'bp', fs=sr, output='sos')
        rain = signal.sosfilt(sos_rain, white)
        swell = 0.78 + 0.22 * np.sin(2.0 * np.pi * 0.12 * t)
        amb = rain * swell

    elif ambience_type == "cinematic_pad":
        # Deep emotional harmonic pad (D minor 9th slow swell)
        freqs = [73.42, 110.00, 146.83, 174.61, 220.00, 329.63]
        for idx, f in enumerate(freqs):
            lfo = 0.75 + 0.25 * np.sin(2.0 * np.pi * (0.08 + 0.02 * idx) * t + idx)
            amb += np.sin(2.0 * np.pi * f * t) * lfo * (0.28 / (1.0 + 0.25 * idx))
        sos_lp = signal.butter(2, 1100.0, 'lp', fs=sr, output='sos')
        amb = signal.sosfilt(sos_lp, amb)

    # Normalize soundbed smoothly and apply gentle start/end fade
    rms = float(np.sqrt(np.mean(amb ** 2))) + 1e-9
    amb = amb / rms * 0.25
    fade_in = min(int(0.8 * sr), num_samples // 4)
    fade_out = min(int(1.6 * sr), num_samples // 3)
    if fade_in > 1:
        amb[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    if fade_out > 1:
        amb[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    return amb.astype(np.float32)


def mix_ambience_with_ducking(
    voice_audio: np.ndarray,
    ambience_type: str,
    ambience_volume: float = 0.18,
    sr: int = SAMPLE_RATE
) -> np.ndarray:
    """
    Mixes a background soundbed under speech with automatic sidechain ducking:
    lowers music smoothly while speaking and swells during pauses + adds a 1.4s tail.
    """
    if not ambience_type or ambience_type == "none":
        return voice_audio

    tail_samples = int(1.4 * sr)
    padded_voice = np.concatenate([voice_audio, np.zeros(tail_samples, dtype=np.float32)])
    bed = generate_ambient_soundbed(ambience_type, len(padded_voice), sr=sr)

    # Smooth sidechain speech activity envelope (O(N log N) fftconvolve over ~450ms)
    abs_v = np.abs(padded_voice.astype(np.float64))
    win = max(1, int(0.45 * sr))
    kernel = np.ones(win, dtype=np.float64) / win
    speech_env = signal.fftconvolve(abs_v, kernel, mode='same')
    speech_active = np.clip((speech_env - 0.008) / 0.035, 0.0, 1.0)

    # Duck down to 30% of user ambience_volume during speech, swell to 100% in pauses
    vol = max(0.04, min(0.50, float(ambience_volume))) * 0.55
    duck_curve = vol * (1.0 - 0.72 * speech_active)

    mixed = padded_voice.astype(np.float64) + bed.astype(np.float64) * duck_curve
    return mixed.astype(np.float32)


def concatenate_speech_segments(
    segment_files: List[str],
    pauses_after_ms: List[int],
    output_path: str,
    sr: int = SAMPLE_RATE,
    background_ambience: str = "none",
    ambience_volume: float = 0.18
) -> float:
    """
    Concatenates a list of audio segment files with clean pauses,
    vocal warmth mastering, and optional auto-ducked ambience.
    """
    audio_blocks = []

    for i, file_path in enumerate(segment_files):
        if os.path.exists(file_path):
            try:
                y, file_sr = sf.read(file_path, dtype="float32")
                if y.ndim > 1:
                    y = np.mean(y, axis=1)
                if file_sr != sr:
                    import librosa
                    y = librosa.resample(y, orig_sr=file_sr, target_sr=sr)
            except Exception:
                import librosa
                y, _ = librosa.load(file_path, sr=sr, mono=True)
            audio_blocks.append(y.astype(np.float32))

        if i < len(pauses_after_ms) and i < len(segment_files) - 1:
            pause_ms = pauses_after_ms[i]
            if pause_ms > 0:
                audio_blocks.append(create_silence(pause_ms, sr=sr))

    if not audio_blocks:
        combined = create_silence(1000, sr=sr)
    else:
        combined = np.concatenate(audio_blocks)

    mastered = highpass_filter(combined, sr=sr)
    mastered = apply_natural_studio_warmth(mastered, sr=sr)
    if background_ambience and background_ambience != "none":
        mastered = mix_ambience_with_ducking(
            mastered,
            ambience_type=background_ambience,
            ambience_volume=ambience_volume,
            sr=sr
        )
    mastered = normalize_audio(mastered, target_peak_db=-1.2)

    sf.write(output_path, mastered, sr, subtype='PCM_16')
    duration = float(len(mastered) / sr)
    return round(duration, 2)


def extract_waveform_peaks(audio_path: str, num_points: int = 120) -> List[float]:
    """
    Extracts normalized amplitude peaks (0.05 to 1.0) across the file for interactive UI waveform rendering.
    """
    if not os.path.exists(audio_path):
        return [0.1] * num_points

    try:
        try:
            y, _ = sf.read(audio_path, dtype="float32")
            if y.ndim > 1:
                y = np.mean(y, axis=1)
        except Exception:
            import librosa
            y, _ = librosa.load(audio_path, sr=8000, mono=True)
        if len(y) < num_points:
            return [0.3] * num_points

        chunk_size = len(y) // num_points
        peaks = []
        for i in range(num_points):
            start = i * chunk_size
            end = min(start + chunk_size, len(y))
            chunk = y[start:end]
            val = float(np.max(np.abs(chunk))) if len(chunk) > 0 else 0.05
            peaks.append(val)

        max_p = max(peaks) if max(peaks) > 0 else 1.0
        normalized = [round(max(0.08, min(1.0, p / max_p)), 3) for p in peaks]
        return normalized
    except Exception:
        return [0.2] * num_points


def convert_to_mp3(wav_path: str, mp3_path: str) -> bool:
    """Converts WAV to 192kbps MP3 via FFmpeg."""
    if not os.path.exists(wav_path):
        return False
    try:
        cmd = [
            FFMPEG_PATH, "-y",
            "-i", wav_path,
            "-codec:a", "libmp3lame",
            "-b:a", "192k",
            mp3_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return os.path.exists(mp3_path)
    except Exception:
        return False
