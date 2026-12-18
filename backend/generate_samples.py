import asyncio
import os
import edge_tts
from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent / "app" / "storage" / "samples"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

# Also ensure backend/data/samples exists
DATA_SAMPLES_DIR = Path(__file__).resolve().parent / "data" / "samples"
DATA_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

VOICE_PERSONAS = [
    {
        "id": "persona_aarav",
        "name": "Aarav (आरव)",
        "gender": "male",
        "accent": "Indian Hindi / Hinglish",
        "tone": "Warm, Confident & Engaging",
        "bestFor": "YouTube, Podcasts, Tech",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleText": "नमस्ते दोस्तों! आज हम एक बहुत ही दिलचस्प और नए विषय पर बात करेंगे।",
        "avatarColor": "#8b5cf6",
        "rate": "+0%",
        "pitch": "+0Hz"
    },
    {
        "id": "persona_ananya",
        "name": "Ananya (अनन्या)",
        "gender": "female",
        "accent": "Indian Hindi / Hinglish",
        "tone": "Expressive, Natural & Clear",
        "bestFor": "Storytelling, Conversations",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleText": "हेलो एवरीवन! आपका बहुत-बहुत स्वागत है आज के इस खास एपिसोड में।",
        "avatarColor": "#ec4899",
        "rate": "+0%",
        "pitch": "+0Hz"
    },
    {
        "id": "persona_kabir",
        "name": "Kabir (कबीर)",
        "gender": "male",
        "accent": "Indian Expressive",
        "tone": "Deep, Authoritative & Grounded",
        "bestFor": "Narration, Documentaries",
        "voiceName": "en-IN-PrabhatNeural",
        "sampleText": "Hello and welcome. In today's discussion, we explore the future of innovation.",
        "avatarColor": "#3b82f6",
        "rate": "-3%",
        "pitch": "-4Hz"
    },
    {
        "id": "persona_priya",
        "name": "Priya (प्रिया)",
        "gender": "female",
        "accent": "Indian Polished",
        "tone": "Smooth, Articulate & Professional",
        "bestFor": "News, Business, Audiobooks",
        "voiceName": "en-IN-NeerjaNeural",
        "sampleText": "Good evening. Here are the top insights shaping the global tech landscape today.",
        "avatarColor": "#10b981",
        "rate": "+0%",
        "pitch": "+0Hz"
    },
    {
        "id": "persona_atlas",
        "name": "Atlas (ChatGPT Style)",
        "gender": "male",
        "accent": "Multilingual Global",
        "tone": "Rich, Conversational & Dynamic",
        "bestFor": "Modern Vlogs, Commercials",
        "voiceName": "en-US-AndrewMultilingualNeural",
        "sampleText": "Hey there! Ready to bring your ideas to life with voice technology? Let's dive in.",
        "avatarColor": "#f59e0b",
        "rate": "+2%",
        "pitch": "+0Hz"
    },
    {
        "id": "persona_nova",
        "name": "Nova (Gemini Style)",
        "gender": "female",
        "accent": "Multilingual Global",
        "tone": "Bright, Warm & Melodious",
        "bestFor": "Assistants, Explainer Videos",
        "voiceName": "en-US-AvaMultilingualNeural",
        "sampleText": "Welcome! I'm here to help you turn your thoughts into natural, expressive speech.",
        "avatarColor": "#06b6d4",
        "rate": "+0%",
        "pitch": "+2Hz"
    },
    {
        "id": "persona_orion",
        "name": "Orion",
        "gender": "male",
        "accent": "Multilingual Deep",
        "tone": "Resonant, Cinematic & Calm",
        "bestFor": "Storytelling, Meditations",
        "voiceName": "en-US-BrianMultilingualNeural",
        "sampleText": "Take a moment to listen. Great stories begin with authentic voices.",
        "avatarColor": "#6366f1",
        "rate": "-4%",
        "pitch": "-5Hz"
    },
    {
        "id": "persona_luna",
        "name": "Luna",
        "gender": "female",
        "accent": "Multilingual Smooth",
        "tone": "Articulate, Elegant & Friendly",
        "bestFor": "E-Learning, Audio Guides",
        "voiceName": "en-US-EmmaMultilingualNeural",
        "sampleText": "Learning made simple and engaging. Let us explore every concept step by step.",
        "avatarColor": "#14b8a6",
        "rate": "+0%",
        "pitch": "+0Hz"
    }
]

async def generate_samples():
    print("Generating persona voice samples...")
    for p in VOICE_PERSONAS:
        out_path = DATA_SAMPLES_DIR / f"{p['id']}.mp3"
        print(f"Generating sample for {p['name']} ({p['voiceName']})...")
        communicate = edge_tts.Communicate(
            text=p["sampleText"],
            voice=p["voiceName"],
            rate=p["rate"],
            pitch=p["pitch"]
        )
        await communicate.save(str(out_path))
        print(f"✓ Saved {out_path.name}")
    print("All persona samples generated successfully!")

if __name__ == "__main__":
    asyncio.run(generate_samples())
