from fastapi import APIRouter
from ..models.schemas import TranslationRequest
from ..engines.translation_engine import translate_text, generate_script_from_instruction

router = APIRouter(prefix="/api", tags=["translation"])

@router.post("/translate")
async def translate_endpoint(req: TranslationRequest):
    """
    Debounced live translation & Hinglish transliteration endpoint.
    """
    result = translate_text(
        text=req.text,
        source_lang=req.sourceLanguage,
        target_lang=req.targetLanguage,
        mode=req.mode,
        style=req.style
    )
    return {"success": True, **result}

@router.post("/script/generate")
async def generate_script_endpoint(req: TranslationRequest):
    """
    Generates a natural spoken script from an instruction prompt.
    """
    script = generate_script_from_instruction(
        instruction=req.text,
        target_lang=req.targetLanguage,
        style=req.style
    )
    return {
        "success": True,
        "understoodScript": script,
        "targetLanguage": req.targetLanguage
    }
