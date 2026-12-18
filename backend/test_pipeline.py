import asyncio
import os
import numpy as np
import soundfile as sf
from app.config import DATA_DIR, VOICES_DIR, SAMPLE_RATE
from app.engines.voice_analyzer import analyze_audio_file
from app.engines.translation_engine import detect_language, translate_text, generate_script_from_instruction
from app.engines.prosody_planner import segment_script_into_speech_units, get_prosody_params
from app.engines.voice_cloner import cloner_engine
from app.engines.audio_processor import concatenate_speech_segments, extract_waveform_peaks
from app.database import init_db, db_save_voice_profile, db_get_voice_profiles

async def main():
    print("=== Testing VoiceForge AI Core Pipeline ===")
    init_db()

    # 1. Generate a sample reference audio for test
    t = np.linspace(0, 4.0, int(SAMPLE_RATE * 4.0), endpoint=False)
    # Fundamental + harmonics to simulate vocal tone
    f0 = 145.0
    sig = 0.5 * np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * 2 * f0 * t) + 0.15 * np.sin(2 * np.pi * 3 * f0 * t)
    test_ref_wav = str(VOICES_DIR / "test_dharmveer_ref.wav")
    sf.write(test_ref_wav, sig.astype(np.float32), SAMPLE_RATE)
    print(f"✓ Created test reference voice at {test_ref_wav}")

    # 2. Test Voice Quality Analyzer
    analysis = analyze_audio_file(test_ref_wav)
    print(f"✓ Voice Quality Analyzer Score: {analysis['qualityScore']}% | Clarity: {analysis['speechClarity']} | Volume: {analysis['volume']}")
    assert analysis["qualityScore"] > 40

    # Save to DB
    db_save_voice_profile("voice_test_1", "Dharmveer Voice", [test_ref_wav], analysis["qualityScore"], analysis, consent=True, is_default=True)
    profiles = db_get_voice_profiles()
    print(f"✓ Voice profiles in DB: {len(profiles)}")

    # 3. Test Hinglish Detection & Transliteration
    hinglish_sample = "Aaj hum artificial intelligence ke baare mein baat karenge. Ye technology bahut interesting hai."
    lang, conf = detect_language(hinglish_sample)
    print(f"✓ Language Detection for '{hinglish_sample[:35]}...': {lang} (Confidence: {conf:.2f})")
    assert lang == "Hinglish"

    trans_result = translate_text(hinglish_sample, source_lang="auto", target_lang="hi")
    print(f"✓ Hindi Transliteration/Translation:\n  {trans_result['translatedText']}")
    assert "आज" in trans_result["translatedText"] or "हम" in trans_result["translatedText"]

    # 4. Test Script Instruction Mode
    instruction_prompt = "Mujhe ek energetic YouTube intro chahiye about AI"
    script = generate_script_from_instruction(instruction_prompt, target_lang="hi")
    print(f"✓ Script generated from instruction:\n  {script}")
    assert len(script) > 20

    # 5. Test Prosody & Pause Segmentation
    script_with_pause = "नमस्ते दोस्तों! आज का टॉपिक बहुत ख़ास है। [pause 500ms] चलिए शुरू करते हैं।"
    segments = segment_script_into_speech_units(script_with_pause)
    print(f"✓ Segmented into {len(segments)} speech units with pause markers.")
    assert len(segments) >= 2

    # 6. Test Zero-Shot Neural Voice Synthesis
    print("✓ Synthesizing speech segments via neural voice engine...")
    test_seg_path = str(DATA_DIR / "test_seg1.wav")
    dur = await cloner_engine.generate_segment(
        text="नमस्ते दोस्तों!",
        voice_profile=profiles[0],
        language="hi",
        speed=1.05,
        pitch=1.0,
        emotion="excited",
        style="youtube",
        output_path=test_seg_path
    )
    print(f"✓ Synthesized Segment 1 (Duration: {dur}s)")
    assert os.path.exists(test_seg_path) and dur > 0.3

    # 7. Test Waveform Extraction
    peaks = extract_waveform_peaks(test_seg_path, num_points=120)
    print(f"✓ Extracted {len(peaks)} waveform visualizer points (sample peak: {peaks[10]})")
    assert len(peaks) == 120

    print("\n🎉 ALL CORE PIPELINE TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(main())
