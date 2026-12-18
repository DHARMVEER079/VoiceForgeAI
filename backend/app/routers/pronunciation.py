import os
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..config import AUDIO_DIR
from ..models.schemas import PronunciationRequest
from ..engines.voice_cloner import cloner_engine
from ..engines.audio_processor import convert_to_mp3
from ..database import db_get_pronunciations, db_save_pronunciation, db_delete_pronunciation

router = APIRouter(prefix="/api/pronunciations", tags=["pronunciations"])


class PronunciationTestRequest(BaseModel):
    spokenAs: str
    voiceId: str = "persona_kavya"
    language: str = "hi"


@router.get("")
async def get_pronunciations():
    rules = db_get_pronunciations()
    return {"success": True, "rules": rules}


@router.post("")
async def add_pronunciation(req: PronunciationRequest):
    if not req.word or not req.spokenAs:
        raise HTTPException(status_code=400, detail="Word and spoken pronunciation are required.")
    rule = db_save_pronunciation(req.word, req.spokenAs, req.language)
    return {"success": True, "rule": rule}


@router.post("/test")
async def test_pronunciation(req: PronunciationTestRequest):
    """Synthesizes a short live audio clip to test a custom 'Say As' pronunciation rule."""
    text = (req.spokenAs or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Spoken text is required.")

    test_dir = AUDIO_DIR / "_pron_tests"
    test_dir.mkdir(parents=True, exist_ok=True)
    clip_id = uuid.uuid4().hex[:8]
    wav_path = str(test_dir / f"{clip_id}.wav")
    mp3_path = str(test_dir / f"{clip_id}.mp3")

    await cloner_engine.generate_segment(
        text=text,
        voice_profile={"id": req.voiceId},
        language=req.language,
        speed=1.0,
        pitch=1.0,
        emotion="natural",
        style="conversational",
        output_path=wav_path,
        voice_id=req.voiceId,
    )
    convert_to_mp3(wav_path, mp3_path)
    if os.path.exists(wav_path):
        try:
            os.remove(wav_path)
        except Exception:
            pass
    return {"success": True, "audioUrl": f"/audio/_pron_tests/{clip_id}.mp3"}


@router.delete("/{rule_id}")
async def delete_pronunciation(rule_id: str):
    success = db_delete_pronunciation(rule_id)
    if not success:
        raise HTTPException(status_code=404, detail="Pronunciation rule not found.")
    return {"success": True, "message": "Rule deleted."}
