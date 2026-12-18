import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from .config import AUDIO_DIR, VOICES_DIR, SAMPLES_DIR
from .database import init_db
from .routers import voices, translation, generations, pronunciation, system, auth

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
