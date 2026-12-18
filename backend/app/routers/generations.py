import os
import io
import uuid
import shutil
import zipfile
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from ..config import AUDIO_DIR, TEMP_DIR
from ..models.schemas import GenerationRequest, RegenerateSegmentRequest
from ..engines.prosody_planner import segment_script_into_speech_units
from ..engines.translation_engine import translate_text
from ..engines.voice_cloner import cloner_engine
from ..engines.audio_processor import concatenate_speech_segments, extract_waveform_peaks, convert_to_mp3
from ..database import (
    db_get_voice_profile,
    db_get_pronunciations,
    db_save_generation,
    db_get_generations,
    db_get_generation,
    db_delete_generation
)

router = APIRouter(prefix="/api/generations", tags=["generations"])
_GENERATION_JOBS: dict = {}


async def _run_generation_pipeline(req: GenerationRequest, on_progress=None) -> dict:
    """
    Complete speech generation pipeline:
    Input Text -> Translation/Transliteration -> Prosody & Pause Segmentation ->
    Neural Synthesis per Segment -> Silence Splicing -> Audio Mastering -> Database Save.
    """
    effective_voice_id = req.voiceId if req.voiceId else "persona_dev"
    if on_progress:
        on_progress(1, 0, 1)

    # 1. Voice profile lookup
    voice_profile = db_get_voice_profile(effective_voice_id) if not effective_voice_id.startswith("persona_") and effective_voice_id != "default" else None
    if not voice_profile:
        voice_profile = {"id": effective_voice_id, "name": effective_voice_id}

    # 2. Translation & Script Understanding
    if req.targetText and req.targetText.strip():
        final_text = req.targetText.strip()
        understood_script = final_text
    else:
        trans_res = translate_text(
            text=req.inputText,
            source_lang=req.sourceLanguage,
            target_lang=req.targetLanguage,
            mode=req.mode,
            style=req.translationStyle
        )
        final_text = trans_res["translatedText"]
        understood_script = trans_res["understoodScript"]

    if on_progress:
        on_progress(2, 0, 1)

    # 3. Pronunciation Dictionary
    pronunciations = db_get_pronunciations()

    # 4. Segment into Speech Units with Pauses, Multi-Speaker Casting & Narrative Beat Hints
    if req.segments and len(req.segments) > 0:
        segments = [s.dict() for s in req.segments]
    else:
        segments = segment_script_into_speech_units(
            final_text,
            pronunciations=pronunciations,
            style=req.speakingStyle,
            naturalness=req.naturalness,
            multi_speaker=req.multiSpeaker,
            base_voice_id=effective_voice_id,
            target_language=req.targetLanguage
        )

    if not segments:
        raise HTTPException(status_code=400, detail="No speech text provided.")

    total_segs = len(segments)
    if on_progress:
        on_progress(3, 0, total_segs)

    gen_id = f"gen_{uuid.uuid4().hex[:10]}"
    gen_dir = AUDIO_DIR / gen_id
    gen_dir.mkdir(parents=True, exist_ok=True)

    # 5. Generate audio for all segments concurrently (bounded pool to prevent TTS rate-limiting & RAM spikes)
    sem = asyncio.Semaphore(2)
    completed_count = 0

    async def synth_one(idx: int, seg: dict):
        nonlocal completed_count
        seg_id = seg.get("id", f"seg_{idx}")
        seg_file = str(gen_dir / f"{seg_id}.wav")
        seg_text = seg.get("text", "").strip()
        seg_speed = seg.get("speed") or req.speed
        seg_emotion = seg.get("emotion") or req.emotion
        seg_voice_id = seg.get("voiceId") or effective_voice_id
        seg_voice_profile = voice_profile if seg_voice_id == effective_voice_id else (
            db_get_voice_profile(seg_voice_id) if not seg_voice_id.startswith("persona_") and seg_voice_id != "default" else {"id": seg_voice_id, "name": seg_voice_id}
        )

        async with sem:
            dur = await cloner_engine.generate_segment(
                text=seg_text,
                voice_profile=seg_voice_profile,
                language=req.targetLanguage,
                speed=seg_speed,
                pitch=req.pitch,
                emotion=seg_emotion,
                style=req.speakingStyle,
                output_path=seg_file,
                voice_id=seg_voice_id,
                emotion_intensity=req.emotionIntensity,
                naturalness=req.naturalness,
                rate_delta=int(seg.get("rateDelta") or 0),
                pitch_delta=int(seg.get("pitchDelta") or 0),
                gain_db=float(seg.get("gainDb") or 0.0),
                is_whisper=(seg.get("role") == "whisper")
            )

        completed_count += 1
        if on_progress:
            on_progress(4, completed_count, total_segs)

        seg["duration"] = dur
        seg["audioPath"] = f"/audio/{gen_id}/{seg_id}.wav"
        return seg_file, seg.get("pauseAfterMs", 300)

    if on_progress:
        on_progress(4, 0, total_segs)

    results = await asyncio.gather(*[synth_one(idx, seg) for idx, seg in enumerate(segments)])
    segment_files = [r[0] for r in results]
    pauses_after = [r[1] for r in results]

    if on_progress:
        on_progress(5, total_segs, total_segs)

    # 6. Concatenate & Master Final Audio
    final_wav_path = str(gen_dir / "output.wav")
    final_mp3_path = str(gen_dir / "output.mp3")

    total_duration = concatenate_speech_segments(
        segment_files=segment_files,
        pauses_after_ms=pauses_after,
        output_path=final_wav_path,
        background_ambience=req.backgroundAmbience,
        ambience_volume=req.ambienceVolume
    )

    convert_to_mp3(final_wav_path, final_mp3_path)
    waveform_data = extract_waveform_peaks(final_wav_path, num_points=120)

    first_few_words = " ".join(final_text.split()[:4])
    title = f"{first_few_words}..." if len(final_text.split()) > 4 else (first_few_words or "Generation")

    db_save_generation(
        gen_id=gen_id,
        title=title,
        voice_id=effective_voice_id,
        input_text=req.inputText,
        understood_script=understood_script,
        final_text=final_text,
        source_lang=req.sourceLanguage,
        target_lang=req.targetLanguage,
        mode=req.mode,
        style=req.speakingStyle,
        emotion=req.emotion,
        emotion_intensity=req.emotionIntensity,
        speed=req.speed,
        pitch=req.pitch,
        naturalness=req.naturalness,
        segments=segments,
        audio_path=f"/audio/{gen_id}/output.mp3",
        duration=total_duration,
        waveform_data=waveform_data
    )

    return db_get_generation(gen_id)


@router.post("")
async def generate_speech(req: GenerationRequest):
    saved_gen = await _run_generation_pipeline(req)
    return {"success": True, "generation": saved_gen}


@router.post("/jobs")
async def start_generation_job(req: GenerationRequest):
    """Starts non-blocking background speech synthesis so long scripts never hit HTTP proxy timeouts."""
    if len(_GENERATION_JOBS) > 40:
        for old_key in list(_GENERATION_JOBS.keys())[:-20]:
            _GENERATION_JOBS.pop(old_key, None)

    job_id = f"job_{uuid.uuid4().hex[:10]}"
    _GENERATION_JOBS[job_id] = {
        "jobId": job_id,
        "status": "running",
        "step": 1,
        "completedSegments": 0,
        "totalSegments": 1,
        "generation": None,
        "error": None,
    }

    def _update(step: int, completed: int, total: int):
        if job_id in _GENERATION_JOBS:
            _GENERATION_JOBS[job_id].update({
                "step": step,
                "completedSegments": completed,
                "totalSegments": total,
            })

    async def _runner():
        try:
            saved_gen = await _run_generation_pipeline(req, on_progress=_update)
            _GENERATION_JOBS[job_id].update({
                "status": "done",
                "step": 5,
                "generation": saved_gen,
            })
        except Exception as exc:
            _GENERATION_JOBS[job_id].update({
                "status": "error",
                "error": str(exc) or "Speech synthesis failed",
            })

    asyncio.create_task(_runner())
    return {"success": True, "jobId": job_id}


@router.get("/jobs/{job_id}")
async def get_generation_job(job_id: str):
    job = _GENERATION_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Generation job not found.")
    return job

@router.post("/{gen_id}/regenerate-segment")
async def regenerate_single_segment(gen_id: str, req: RegenerateSegmentRequest):
    """
    Sub-second sentence level regeneration:
    Re-synthesizes ONLY the modified sentence segment and re-splices the timeline.
    """
    gen = db_get_generation(gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generation not found.")

    segments = gen["segments"]
    target_seg_idx = -1
    for idx, s in enumerate(segments):
        if s["id"] == req.segmentId:
            target_seg_idx = idx
            break

    if target_seg_idx == -1:
        raise HTTPException(status_code=404, detail="Segment not found.")

    target_seg = segments[target_seg_idx]

    # Update fields if provided
    if req.newText is not None:
        target_seg["text"] = req.newText
    if req.pauseAfterMs is not None:
        target_seg["pauseAfterMs"] = req.pauseAfterMs
    if req.speed is not None:
        target_seg["speed"] = req.speed
    if req.emotion is not None:
        target_seg["emotion"] = req.emotion
    if req.voiceId is not None:
        target_seg["voiceId"] = req.voiceId

    gen_dir = AUDIO_DIR / gen_id
    seg_file = str(gen_dir / f"{req.segmentId}.wav")

    voice_id = gen["voiceId"]
    voice_profile = db_get_voice_profile(voice_id) if not voice_id.startswith("persona_") and voice_id != "default" else None
    if not voice_profile:
        voice_profile = {"id": voice_id, "name": voice_id}

    seg_voice_id = target_seg.get("voiceId") or voice_id
    seg_voice_profile = voice_profile if seg_voice_id == voice_id else (
        db_get_voice_profile(seg_voice_id) if not seg_voice_id.startswith("persona_") and seg_voice_id != "default" else {"id": seg_voice_id, "name": seg_voice_id}
    )

    # Re-synthesize ONLY this segment
    dur = await cloner_engine.generate_segment(
        text=target_seg["text"],
        voice_profile=seg_voice_profile,
        language=gen["targetLanguage"],
        speed=target_seg.get("speed", gen["speed"]),
        pitch=gen["pitch"],
        emotion=target_seg.get("emotion", gen["emotion"]),
        style=gen["style"],
        output_path=seg_file,
        voice_id=seg_voice_id,
        emotion_intensity=gen.get("emotionIntensity", 0.6),
        naturalness=gen.get("naturalness", 0.75),
        rate_delta=int(target_seg.get("rateDelta") or 0),
        pitch_delta=int(target_seg.get("pitchDelta") or 0),
        gain_db=float(target_seg.get("gainDb") or 0.0),
        is_whisper=(target_seg.get("role") == "whisper")
    )

    target_seg["duration"] = dur
    segments[target_seg_idx] = target_seg

    # Re-concatenate all segments
    segment_files = [str(gen_dir / f"{s['id']}.wav") for s in segments]
    pauses_after = [s.get("pauseAfterMs", 300) for s in segments]
    final_wav_path = str(gen_dir / "output.wav")
    final_mp3_path = str(gen_dir / "output.mp3")

    total_duration = concatenate_speech_segments(
        segment_files=segment_files,
        pauses_after_ms=pauses_after,
        output_path=final_wav_path
    )

    convert_to_mp3(final_wav_path, final_mp3_path)
    waveform_data = extract_waveform_peaks(final_wav_path, num_points=120)

    # Rebuild final full text
    final_text = " ".join([s["text"] for s in segments])

    db_save_generation(
        gen_id=gen_id,
        title=gen["title"],
        voice_id=gen["voiceId"],
        input_text=gen["inputText"],
        understood_script=gen.get("understoodScript"),
        final_text=final_text,
        source_lang=gen["sourceLanguage"],
        target_lang=gen["targetLanguage"],
        mode=gen["mode"],
        style=gen["style"],
        emotion=gen["emotion"],
        emotion_intensity=gen["emotionIntensity"],
        speed=gen["speed"],
        pitch=gen["pitch"],
        naturalness=gen["naturalness"],
        segments=segments,
        audio_path=f"/audio/{gen_id}/output.mp3",
        duration=total_duration,
        waveform_data=waveform_data
    )

    updated_gen = db_get_generation(gen_id)
    return {"success": True, "generation": updated_gen}

@router.post("/{gen_id}/export-dub-zip")
async def export_multi_language_dub_zip(gen_id: str):
    """
    Generates a multi-language dubbing pack (.zip) containing Hindi, English, and Spanish
    MP3 audio tracks plus synced .srt & .vtt subtitles for this generation.
    """
    gen = db_get_generation(gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generation not found.")

    source_text = gen.get("inputText") or gen.get("finalText") or ""
    if not source_text.strip():
        raise HTTPException(status_code=400, detail="No text found to dub.")

    dub_langs = ["hi", "en", "es"]
    zip_buf = io.BytesIO()
    temp_dub_dir = TEMP_DIR / f"dub_{gen_id}_{uuid.uuid4().hex[:6]}"
    temp_dub_dir.mkdir(parents=True, exist_ok=True)

    def _fmt_srt(sec: float) -> str:
        ms = int(round((sec % 1) * 1000))
        tot = int(sec)
        return f"{tot // 3600:02d}:{(tot % 3600) // 60:02d}:{tot % 60:02d},{ms:03d}"

    try:
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for lang in dub_langs:
                tr = translate_text(source_text, source_lang="auto", target_lang=lang, mode="direct", style="natural")
                txt = tr["translatedText"]
                segs = segment_script_into_speech_units(
                    txt,
                    style=gen.get("style", "storytelling"),
                    naturalness=gen.get("naturalness", 0.8),
                    base_voice_id=gen.get("voiceId", "persona_kavya"),
                    target_language=lang,
                )
                seg_files = []
                pauses = []
                srt_lines = []
                vtt_lines = ["WEBVTT", ""]
                cursor = 0.0

                for i, s in enumerate(segs):
                    sf_path = str(temp_dub_dir / f"{lang}_{i}.wav")
                    dur = await cloner_engine.generate_segment(
                        text=s["text"],
                        voice_profile={"id": gen["voiceId"]},
                        language=lang,
                        speed=gen.get("speed", 1.0),
                        pitch=gen.get("pitch", 1.0),
                        emotion=gen.get("emotion", "warm"),
                        style=gen.get("style", "storytelling"),
                        output_path=sf_path,
                        voice_id=gen["voiceId"],
                    )
                    seg_files.append(sf_path)
                    p_ms = s.get("pauseAfterMs", 250)
                    pauses.append(p_ms)
                    srt_lines.extend([str(i + 1), f"{_fmt_srt(cursor)} --> {_fmt_srt(cursor + dur)}", s["text"], ""])
                    vtt_start = _fmt_srt(cursor).replace(",", ".")
                    vtt_end = _fmt_srt(cursor + dur).replace(",", ".")
                    vtt_lines.extend([f"{vtt_start} --> {vtt_end}", s["text"], ""])
                    cursor += dur + (p_ms / 1000.0)

                wav_out = str(temp_dub_dir / f"dub_{lang}.wav")
                mp3_out = str(temp_dub_dir / f"dub_{lang}.mp3")
                concatenate_speech_segments(seg_files, pauses, wav_out)
                convert_to_mp3(wav_out, mp3_out)
                if os.path.exists(mp3_out):
                    zf.write(mp3_out, arcname=f"VoiceForge_{lang.upper()}.mp3")
                zf.writestr(f"VoiceForge_{lang.upper()}.srt", "\n".join(srt_lines))
                zf.writestr(f"VoiceForge_{lang.upper()}.vtt", "\n".join(vtt_lines))
    finally:
        shutil.rmtree(temp_dub_dir, ignore_errors=True)

    zip_buf.seek(0)
    return StreamingResponse(
        zip_buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="VoiceForge_MultiDub_{gen_id}.zip"'},
    )


@router.get("")
async def get_all_generations():
    """Retrieves all past generations."""
    gens = db_get_generations()
    return {"success": True, "generations": gens}

@router.get("/{gen_id}")
async def get_single_generation(gen_id: str):
    """Retrieves a single generation by ID."""
    gen = db_get_generation(gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generation not found.")
    return {"success": True, "generation": gen}

@router.delete("/{gen_id}")
async def delete_single_generation(gen_id: str):
    """Deletes a generation and its audio files."""
    gen = db_get_generation(gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generation not found.")

    gen_dir = AUDIO_DIR / gen_id
    if gen_dir.exists():
        shutil.rmtree(gen_dir, ignore_errors=True)

    db_delete_generation(gen_id)
    return {"success": True, "message": "Generation deleted."}
