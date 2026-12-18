import os
import uuid
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from .config import AUDIO_DIR, VOICES_DIR, SAMPLES_DIR, TEMP_DIR
from .database import init_db
from .routers import voices, translation, generations, pronunciation, system, auth
from .engines.voice_cloner import cloner_engine
from .engines.audio_processor import convert_to_mp3

app = FastAPI(
    title="VoiceForge AI API",
    description="Free, Local, Multilingual Voice Cloning + Hinglish-to-Speech Studio",
    version="1.0.0"
)

# Enable CORS for Next.js frontend (supports cookies + Bearer tokens across localhost/Render)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"Speech engine error: {str(exc)}"}
    )

# Initialize Database
init_db()

# On-demand persona sample generator + cache (ensures Play Sample works on fresh Render containers)
@app.get("/samples/{sample_file}")
async def get_or_generate_sample(sample_file: str):
    safe_name = Path(sample_file).name
    if not safe_name.endswith(".mp3"):
        raise HTTPException(status_code=404, detail="Sample not found")

    target_mp3 = SAMPLES_DIR / safe_name
    if target_mp3.exists() and target_mp3.stat().st_size > 200:
        return FileResponse(str(target_mp3), media_type="audio/mpeg")

    persona_id = Path(safe_name).stem
    persona = next((p for p in voices.VOICE_PERSONAS if p["id"] == persona_id), None)
    if not persona:
        raise HTTPException(status_code=404, detail="Voice persona not found")

    sample_text = None
    try:
        import generate_refined_samples
        sample_text = generate_refined_samples.SAMPLE_TEXTS.get(persona_id)
    except Exception:
        sample_text = None

    lang = "hi" if persona.get("category") == "indian" and "English" not in persona.get("accent", "") else "en"
    if not sample_text:
        sample_text = (
            "नमस्ते! यह वॉइसफोर्ज एआई स्टूडियो का एक सैंपल है।"
            if lang == "hi"
            else f"Hello! This is {persona.get('name', 'VoiceForge')} speaking on VoiceForge AI Studio."
        )

    style_val = str(persona.get("style", "conversational")).lower()
    tmp_wav = TEMP_DIR / f"sample_{persona_id}_{uuid.uuid4().hex[:6]}.wav"
    try:
        await cloner_engine.generate_segment(
            text=sample_text,
            voice_profile={"id": persona_id},
            language=lang,
            speed=1.0,
            pitch=1.0,
            emotion="warm",
            style=style_val,
            output_path=str(tmp_wav),
            voice_id=persona_id,
            emotion_intensity=0.7,
            naturalness=0.85,
            is_whisper=("whisper" in style_val),
        )
        convert_to_mp3(str(tmp_wav), str(target_mp3))
    finally:
        if tmp_wav.exists():
            try:
                tmp_wav.unlink()
            except Exception:
                pass

    if not target_mp3.exists():
        raise HTTPException(status_code=500, detail="Failed to synthesize sample")
    return FileResponse(str(target_mp3), media_type="audio/mpeg")


# Mount static audio and voice file directories
app.mount("/audio", StaticFiles(directory=str(AUDIO_DIR)), name="audio")
app.mount("/voices", StaticFiles(directory=str(VOICES_DIR)), name="voices")
app.mount("/samples", StaticFiles(directory=str(SAMPLES_DIR)), name="samples")

# Include Routers
app.include_router(auth.router)
app.include_router(voices.router)
app.include_router(translation.router)
app.include_router(generations.router)
app.include_router(pronunciation.router)
app.include_router(system.router)

@app.get("/")
async def root():
    return {
        "app": "VoiceForge AI",
        "status": "online",
        "description": "Free, Local, Multilingual Voice Cloning + Hinglish-to-Speech Studio"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}
