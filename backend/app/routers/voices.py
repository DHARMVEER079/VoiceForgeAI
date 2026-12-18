import os
import uuid
import shutil
from typing import List, Dict, Any
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from ..config import VOICES_DIR
from ..engines.voice_analyzer import analyze_audio_file, analyze_multiple_audio_files, clean_and_extract_best_segment
from ..database import (
    db_save_voice_profile,
    db_get_voice_profiles,
    db_get_voice_profile,
    db_delete_voice_profile
)

router = APIRouter(prefix="/api", tags=["voices"])

VOICE_PERSONAS: List[Dict[str, Any]] = [
    # --- INDIAN HINDI & HINGLISH VOICES (26 VOICES) ---
    {
        "id": "persona_dev",
        "name": "Dev (देव)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Calm",
        "tone": "Soothing, Gentle, Poetic & Peaceful",
        "style": "Calm",
        "bestFor": "Meditations, Poetic Narration, Relaxation",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_dev.mp3",
        "avatarColor": "#6366f1",
        "tags": ["Male", "Hindi", "Calm", "Meditation", "Poetic", "Soothing"]
    },
    {
        "id": "persona_meera",
        "name": "Meera (मीरा)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Calm",
        "tone": "Soothing, Gentle & Soulful",
        "style": "Calm",
        "bestFor": "Meditations, Audiobooks, Relaxation, Poetry",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_meera.mp3",
        "avatarColor": "#14b8a6",
        "tags": ["Female", "Hindi", "Calm", "Meditation", "Poetic", "Audiobook"]
    },
    {
        "id": "persona_sameer",
        "name": "Sameer (समीर)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi / English Professional",
        "tone": "Smooth, Articulate, Confident & Professional",
        "style": "Professional",
        "bestFor": "Business Reports, Corporate Keynotes, Finance",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_sameer.mp3",
        "avatarColor": "#0284c7",
        "tags": ["Male", "Hindi", "Professional", "Business", "News", "Smooth"]
    },
    {
        "id": "persona_priya",
        "name": "Priya (प्रिया)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi / English Professional",
        "tone": "Smooth, Articulate & Authoritative",
        "style": "Professional News",
        "bestFor": "News Bulletins, Corporate Training, Finance, Explainers",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_priya.mp3",
        "avatarColor": "#10b981",
        "tags": ["Female", "Hindi", "Professional", "News", "Business", "Smooth"]
    },
    {
        "id": "persona_aarav",
        "name": "Aarav (आरव)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi / Hinglish",
        "tone": "Warm, Confident & Engaging",
        "style": "Conversational",
        "bestFor": "YouTube Intros, Tech Reviews, Podcasts",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_aarav.mp3",
        "avatarColor": "#8b5cf6",
        "tags": ["Male", "Hindi", "Hinglish", "Warm", "Tech", "YouTube"]
    },
    {
        "id": "persona_ananya",
        "name": "Ananya (अनन्या)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi / Hinglish",
        "tone": "Expressive, Natural & Clear",
        "style": "Conversational",
        "bestFor": "Storytelling, Daily Vlogs, Friendly Narration",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_ananya.mp3",
        "avatarColor": "#ec4899",
        "tags": ["Female", "Hindi", "Hinglish", "Expressive", "Vlogs", "Storytelling"]
    },
    {
        "id": "persona_rohan",
        "name": "Rohan (रोहन)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Casual",
        "tone": "Energetic, Fast-Paced & Youthful",
        "style": "Casual",
        "bestFor": "Shorts, Reels, Gaming, Social Media",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_rohan.mp3",
        "avatarColor": "#f97316",
        "tags": ["Male", "Hindi", "Casual", "Gaming", "Fast", "Youthful"]
    },
    {
        "id": "persona_diya",
        "name": "Diya (दिया)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Bright",
        "tone": "Sweet, Cheerful & Articulate",
        "style": "Educational",
        "bestFor": "Explainer Videos, E-Learning, Tutorials",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_diya.mp3",
        "avatarColor": "#06b6d4",
        "tags": ["Female", "Hindi", "Education", "Cheerful", "Explainer"]
    },
    {
        "id": "persona_vikram",
        "name": "Vikram (विक्रम)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Deep",
        "tone": "Deep, Cinematic & Commanding",
        "style": "Dramatic Narration",
        "bestFor": "Documentaries, History, Movie Trailers",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_vikram.mp3",
        "avatarColor": "#4338ca",
        "tags": ["Male", "Hindi", "Deep", "Cinematic", "Documentary", "Dramatic"]
    },
    {
        "id": "persona_kavya",
        "name": "Kavya (काव्या)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Storytelling",
        "tone": "Melodious, Emotional & Rich",
        "style": "Storytelling",
        "bestFor": "Audiobooks, Fairy Tales, Poetic Stories",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_kavya.mp3",
        "avatarColor": "#d946ef",
        "tags": ["Female", "Hindi", "Storytelling", "Poetic", "Melodious", "Audiobook"]
    },
    {
        "id": "persona_rishi",
        "name": "Rishi (ऋषि)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Meditative",
        "tone": "Wise, Grounded & Centered",
        "style": "Meditative",
        "bestFor": "Spiritual Guides, Philosophy, Mindfulness",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_rishi.mp3",
        "avatarColor": "#b45309",
        "tags": ["Male", "Hindi", "Spiritual", "Meditative", "Wise", "Calm"]
    },
    {
        "id": "persona_pooja",
        "name": "Pooja (पूजा)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Conversational",
        "tone": "Friendly, Warm & Approachable",
        "style": "Conversational",
        "bestFor": "Daily Conversations, Podcasts, Lifestyle",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_pooja.mp3",
        "avatarColor": "#f43f5e",
        "tags": ["Female", "Hindi", "Friendly", "Conversational", "Lifestyle"]
    },
    {
        "id": "persona_aditya",
        "name": "Aditya (आदित्य)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi / English Executive",
        "tone": "Charismatic, Dynamic & Executive",
        "style": "Keynote",
        "bestFor": "Keynotes, Product Launches, Host",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_aditya.mp3",
        "avatarColor": "#2563eb",
        "tags": ["Male", "Hindi", "Executive", "Keynote", "Dynamic", "Professional"]
    },
    {
        "id": "persona_tanvi",
        "name": "Tanvi (तन्वी)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Anchor",
        "tone": "Crisp, Clear & Professional",
        "style": "Anchor",
        "bestFor": "Documentary Anchor, Audio Guides, Business",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_tanvi.mp3",
        "avatarColor": "#059669",
        "tags": ["Female", "Hindi", "Anchor", "Crisp", "Professional", "News"]
    },
    {
        "id": "persona_ishaan",
        "name": "Ishaan (ईशान)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Creator",
        "tone": "Fresh, Relatable & Casual",
        "style": "Creator",
        "bestFor": "Tech Tutorials, Creator Vlogs, Social Media",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_ishaan.mp3",
        "avatarColor": "#eab308",
        "tags": ["Male", "Hindi", "Creator", "Tutorial", "Relatable", "Casual"]
    },
    {
        "id": "persona_sanjana",
        "name": "Sanjana (संजना)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Gentle",
        "tone": "Empathetic, Caring & Gentle",
        "style": "Counselor",
        "bestFor": "Wellness, Counseling, Audio Story",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_sanjana.mp3",
        "avatarColor": "#fb7185",
        "tags": ["Female", "Hindi", "Gentle", "Empathetic", "Counseling", "Calm"]
    },
    {
        "id": "persona_veer",
        "name": "Veer (वीर)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Heroic",
        "tone": "Bold, Inspiring & Cinematic",
        "style": "Motivational",
        "bestFor": "Motivational Speeches, Sports, Epic Trailers",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_veer.mp3",
        "avatarColor": "#dc2626",
        "tags": ["Male", "Hindi", "Motivational", "Deep", "Cinematic", "Bold"]
    },
    {
        "id": "persona_tara",
        "name": "Tara (तारा)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Poetic",
        "tone": "Silky, Lyrical & Dreamy",
        "style": "Poetic",
        "bestFor": "Hindi Poetry, Shayari, Romantic & Bedtime Stories",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_tara.mp3",
        "avatarColor": "#a855f7",
        "tags": ["Female", "Hindi", "Poetic", "Storytelling", "Soft", "Audiobook"]
    },
    {
        "id": "persona_karan",
        "name": "Karan (करण)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Podcast",
        "tone": "Warm Baritone, Natural & Thoughtful",
        "style": "Podcast",
        "bestFor": "Long-Form Podcasts, Interviews, Deep Talks",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_karan.mp3",
        "avatarColor": "#0ea5e9",
        "tags": ["Male", "Hindi", "Podcast", "Conversational", "Warm"]
    },
    {
        "id": "persona_nisha",
        "name": "Nisha (निशा)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian English Expressive HD",
        "tone": "Vibrant, Expressive & Animated",
        "style": "Storytelling",
        "bestFor": "Bilingual Storytelling, Expressive Ads, Reels",
        "voiceName": "en-IN-NeerjaExpressiveNeural",
        "sampleUrl": "/samples/persona_nisha.mp3",
        "avatarColor": "#f43f5e",
        "tags": ["Female", "Indian English", "Expressive", "Storytelling", "Commercial"]
    },
    {
        "id": "persona_siddharth",
        "name": "Siddharth (सिद्धार्थ)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Documentary",
        "tone": "Intellectual, Deep & Authoritative",
        "style": "Documentary",
        "bestFor": "Science Documentaries, History, Biographies",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_siddharth.mp3",
        "avatarColor": "#1d4ed8",
        "tags": ["Male", "Hindi", "Deep", "Documentary", "Professional"]
    },
    {
        "id": "persona_shreya",
        "name": "Shreya (श्रेया)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Educator",
        "tone": "Velvety, Clear & Encouraging",
        "style": "Educational",
        "bestFor": "Courses, Kids Stories, Soft Explainers",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_shreya.mp3",
        "avatarColor": "#ec4899",
        "tags": ["Female", "Hindi", "Educational", "Storytelling", "Gentle"]
    },
    {
        "id": "persona_pranav",
        "name": "Pranav (प्रणव)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Whisper Soft",
        "tone": "Whisper-Soft, Intimate & Soothing",
        "style": "Whisper",
        "bestFor": "Bedtime Stories, Sleep Meditation, Soft Poetry",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_pranav.mp3",
        "avatarColor": "#6366f1",
        "tags": ["Male", "Hindi", "Whisper", "Calm", "Poetic", "Bedtime"]
    },
    {
        "id": "persona_radhika",
        "name": "Radhika (राधिका)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Classical",
        "tone": "Graceful, Rich & Soulful",
        "style": "Poetic",
        "bestFor": "Mythology, Classic Literature, Cultural Narration",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_radhika.mp3",
        "avatarColor": "#be185d",
        "tags": ["Female", "Hindi", "Poetic", "Audiobook", "Storytelling"]
    },
    {
        "id": "persona_harsh",
        "name": "Harsh (हर्ष)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi Radio RJ",
        "tone": "Punchy, Energetic & Charismatic",
        "style": "Radio Host",
        "bestFor": "Radio Promos, Commercials, Announcements",
        "voiceName": "hi-IN-MadhurNeural",
        "sampleUrl": "/samples/persona_harsh.mp3",
        "avatarColor": "#ea580c",
        "tags": ["Male", "Hindi", "Commercial", "Radio", "Casual"]
    },
    {
        "id": "persona_nandini",
        "name": "Nandini (नंदिनी)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi Executive",
        "tone": "Poised, Warm & Leadership",
        "style": "Professional",
        "bestFor": "Corporate Keynotes, Brand Films, Leadership",
        "voiceName": "hi-IN-SwaraNeural",
        "sampleUrl": "/samples/persona_nandini.mp3",
        "avatarColor": "#0f766e",
        "tags": ["Female", "Hindi", "Professional", "Business", "News"]
    },

    # --- INDIAN ENGLISH & BILINGUAL (5 VOICES) ---
    {
        "id": "persona_kabir",
        "name": "Kabir (कबीर)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian English Corporate",
        "tone": "Authoritative, Polished & Grounded",
        "style": "Corporate",
        "bestFor": "Corporate Keynotes, Business Briefs",
        "voiceName": "en-IN-PrabhatNeural",
        "sampleUrl": "/samples/persona_kabir.mp3",
        "avatarColor": "#3b82f6",
        "tags": ["Male", "Indian English", "Corporate", "Business", "Professional"]
    },
    {
        "id": "persona_neha",
        "name": "Neha (नेहा)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian English Expressive",
        "tone": "Dynamic, Punchy & Enthusiastic",
        "style": "Commercial",
        "bestFor": "Commercials, Radio Ads, Product Launches",
        "voiceName": "en-IN-NeerjaNeural",
        "sampleUrl": "/samples/persona_neha.mp3",
        "avatarColor": "#e11d48",
        "tags": ["Female", "Indian English", "Commercial", "Enthusiastic"]
    },
    {
        "id": "persona_arjun",
        "name": "Arjun (अर्जुन)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian English Casual",
        "tone": "Modern, Relatable & Conversational",
        "style": "Casual",
        "bestFor": "Product Unboxings, Software Walkthroughs",
        "voiceName": "en-IN-PrabhatNeural",
        "sampleUrl": "/samples/persona_arjun.mp3",
        "avatarColor": "#84cc16",
        "tags": ["Male", "Indian English", "Casual", "Tech", "Conversational"]
    },
    {
        "id": "persona_vivek",
        "name": "Vivek (विवेक)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian English Deep",
        "tone": "Deep, Measured & Resonant",
        "style": "Documentary",
        "bestFor": "Documentaries, Tech Briefings, Audiobooks",
        "voiceName": "en-IN-PrabhatNeural",
        "sampleUrl": "/samples/persona_vivek.mp3",
        "avatarColor": "#1e40af",
        "tags": ["Male", "Indian English", "Deep", "Documentary", "Audiobook"]
    },
    {
        "id": "persona_meenakshi",
        "name": "Meenakshi (मीनाक्षी)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian English Warm HD",
        "tone": "Warm, Expressive & Articulate",
        "style": "Audiobook",
        "bestFor": "Audiobooks, Education, Soft Brand Stories",
        "voiceName": "en-IN-NeerjaExpressiveNeural",
        "sampleUrl": "/samples/persona_meenakshi.mp3",
        "avatarColor": "#9333ea",
        "tags": ["Female", "Indian English", "Audiobook", "Storytelling", "Warm"]
    },

    # --- ELEVENLABS / CHATGPT / GEMINI STYLE HD MULTILINGUAL & GLOBAL VOICES (20 VOICES) ---
    {
        "id": "persona_atlas",
        "name": "Atlas (ChatGPT Ember)",
        "gender": "male",
        "category": "global",
        "accent": "HD Multilingual (Hindi + Global)",
        "tone": "Rich, Conversational, Warm & Authentic",
        "style": "Conversational",
        "bestFor": "Podcasts, Interviews, Hindi & English Narration",
        "voiceName": "en-US-AndrewMultilingualNeural",
        "sampleUrl": "/samples/persona_atlas.mp3",
        "avatarColor": "#f59e0b",
        "tags": ["Male", "Global", "Multilingual", "ElevenLabs", "Conversational", "Hindi"]
    },
    {
        "id": "persona_nova",
        "name": "Nova (Gemini Breeze)",
        "gender": "female",
        "category": "global",
        "accent": "HD Multilingual (Hindi + Global)",
        "tone": "Radiant, Caring, Melodious & Modern",
        "style": "Assistant",
        "bestFor": "AI Assistants, Explainer Videos, Multilingual Stories",
        "voiceName": "en-US-AvaMultilingualNeural",
        "sampleUrl": "/samples/persona_nova.mp3",
        "avatarColor": "#06b6d4",
        "tags": ["Female", "Global", "Multilingual", "ElevenLabs", "Storytelling", "Hindi"]
    },
    {
        "id": "persona_orion",
        "name": "Orion (ChatGPT Cove)",
        "gender": "male",
        "category": "global",
        "accent": "HD Multilingual Deep",
        "tone": "Cinematic, Deep, Resonant & Calm",
        "style": "Cinematic",
        "bestFor": "Trailers, Science Documentaries, Meditations",
        "voiceName": "en-US-BrianMultilingualNeural",
        "sampleUrl": "/samples/persona_orion.mp3",
        "avatarColor": "#6366f1",
        "tags": ["Male", "Global", "Multilingual", "Deep", "Cinematic", "Hindi"]
    },
    {
        "id": "persona_luna",
        "name": "Luna (Gemini Sky)",
        "gender": "female",
        "category": "global",
        "accent": "HD Multilingual Smooth",
        "tone": "Articulate, Elegant, Calm & Poetic",
        "style": "Educational",
        "bestFor": "Audio Guides, Poetry, E-Learning, Presentations",
        "voiceName": "en-US-EmmaMultilingualNeural",
        "sampleUrl": "/samples/persona_luna.mp3",
        "avatarColor": "#14b8a6",
        "tags": ["Female", "Global", "Multilingual", "Poetic", "Calm", "Hindi"]
    },
    {
        "id": "persona_marcus",
        "name": "Marcus (ElevenLabs Adam Style)",
        "gender": "male",
        "category": "global",
        "accent": "HD Multilingual Deep",
        "tone": "Deep, Rich & Commanding Audiobook Baritone",
        "style": "Audiobook",
        "bestFor": "Audiobooks, Philosophy, Cinema Narration (Hindi & Global)",
        "voiceName": "en-US-AndrewMultilingualNeural",
        "sampleUrl": "/samples/persona_marcus.mp3",
        "avatarColor": "#4f46e5",
        "tags": ["Male", "Global", "Multilingual", "ElevenLabs", "Deep", "Audiobook"]
    },
    {
        "id": "persona_serena",
        "name": "Serena (ElevenLabs Rachel Style)",
        "gender": "female",
        "category": "global",
        "accent": "HD Multilingual Velvet",
        "tone": "Velvety, Intimate, Expressive Storyteller",
        "style": "Storytelling",
        "bestFor": "Fiction Audiobooks, Emotional Stories, Multilingual",
        "voiceName": "en-US-AvaMultilingualNeural",
        "sampleUrl": "/samples/persona_serena.mp3",
        "avatarColor": "#db2777",
        "tags": ["Female", "Global", "Multilingual", "ElevenLabs", "Storytelling", "Poetic"]
    },
    {
        "id": "persona_liam",
        "name": "Liam (Aussie Multilingual)",
        "gender": "male",
        "category": "global",
        "accent": "Australian Multilingual",
        "tone": "Smooth, Friendly & Charismatic Host",
        "style": "Podcast",
        "bestFor": "Podcasts, Travel Vlogs, Multilingual Explainers",
        "voiceName": "en-AU-WilliamMultilingualNeural",
        "sampleUrl": "/samples/persona_liam.mp3",
        "avatarColor": "#0284c7",
        "tags": ["Male", "Global", "Multilingual", "Podcast", "Conversational"]
    },
    {
        "id": "persona_elena",
        "name": "Elena (Whisper & Poetic HD)",
        "gender": "female",
        "category": "global",
        "accent": "HD Multilingual Soft",
        "tone": "Whisper-Soft, Lyrical & Breath-Intimate",
        "style": "Whisper",
        "bestFor": "Whisper Stories, Bedtime, Meditation, Poetic Readings",
        "voiceName": "en-US-EmmaMultilingualNeural",
        "sampleUrl": "/samples/persona_elena.mp3",
        "avatarColor": "#8b5cf6",
        "tags": ["Female", "Global", "Multilingual", "Whisper", "Poetic", "Calm"]
    },
    {
        "id": "persona_dante",
        "name": "Dante (Cinema Trailer Bass)",
        "gender": "male",
        "category": "global",
        "accent": "HD Multilingual Bass",
        "tone": "Ultra-Deep, Dramatic, Suspenseful Bass",
        "style": "Cinema Trailer",
        "bestFor": "Movie Trailers, Mystery, Dark Storytelling",
        "voiceName": "en-US-BrianMultilingualNeural",
        "sampleUrl": "/samples/persona_dante.mp3",
        "avatarColor": "#312e81",
        "tags": ["Male", "Global", "Multilingual", "Deep", "Dramatic", "Cinematic"]
    },
    {
        "id": "persona_leo",
        "name": "Leo (ChatGPT Sol)",
        "gender": "male",
        "category": "global",
        "accent": "US Casual",
        "tone": "Upbeat, Youthful, Fun & Engaging",
        "style": "Social Media",
        "bestFor": "Reels, Promo Ads, Gaming Streams",
        "voiceName": "en-US-ChristopherNeural",
        "sampleUrl": "/samples/persona_leo.mp3",
        "avatarColor": "#eab308",
        "tags": ["Male", "Global", "Youthful", "Casual", "Commercial"]
    },
    {
        "id": "persona_maya",
        "name": "Maya (Gemini Juniper)",
        "gender": "female",
        "category": "global",
        "accent": "US Warm",
        "tone": "Compassionate, Empathetic & Gentle",
        "style": "Wellness",
        "bestFor": "Customer Care, Wellness Apps, Meditation",
        "voiceName": "en-US-JennyNeural",
        "sampleUrl": "/samples/persona_maya.mp3",
        "avatarColor": "#d946ef",
        "tags": ["Female", "Global", "Calm", "Wellness", "Gentle"]
    },
    {
        "id": "persona_julian",
        "name": "Julian (British Gentleman)",
        "gender": "male",
        "category": "global",
        "accent": "British English",
        "tone": "Refined, Cultured & Classic British Baritone",
        "style": "Audiobook",
        "bestFor": "Classic Literature, History, Museum Guides",
        "voiceName": "en-GB-OliverNeural",
        "sampleUrl": "/samples/persona_julian.mp3",
        "avatarColor": "#0f766e",
        "tags": ["Male", "Global", "British", "Audiobook", "Professional"]
    },
    {
        "id": "persona_clara",
        "name": "Clara (Canadian Velvet)",
        "gender": "female",
        "category": "global",
        "accent": "Canadian English",
        "tone": "Velvety, Crisp & Natural Documentary",
        "style": "Documentary",
        "bestFor": "Nature Documentaries, Calm Explainers, Podcasts",
        "voiceName": "en-CA-ClaraNeural",
        "sampleUrl": "/samples/persona_clara.mp3",
        "avatarColor": "#0891b2",
        "tags": ["Female", "Global", "Documentary", "Calm", "Professional"]
    },
    {
        "id": "persona_ethan",
        "name": "Ethan (Fiction & Novel)",
        "gender": "male",
        "category": "global",
        "accent": "US Expressive",
        "tone": "Passionate, Expressive & Rich Novel Voice",
        "style": "Storytelling",
        "bestFor": "Fiction Audiobooks, Motivational Essays, Drama",
        "voiceName": "en-US-GuyNeural",
        "sampleUrl": "/samples/persona_ethan.mp3",
        "avatarColor": "#2563eb",
        "tags": ["Male", "Global", "Storytelling", "Audiobook", "Motivational"]
    },
    {
        "id": "persona_aria",
        "name": "Aria (Broadcast Studio)",
        "gender": "female",
        "category": "global",
        "accent": "US Studio Broadcast",
        "tone": "Confident, Vibrant & Studio Broadcast",
        "style": "News",
        "bestFor": "News, Brand Commercials, Keynotes",
        "voiceName": "en-US-AriaNeural",
        "sampleUrl": "/samples/persona_aria.mp3",
        "avatarColor": "#e11d48",
        "tags": ["Female", "Global", "News", "Professional", "Commercial"]
    },
    {
        "id": "persona_chloe",
        "name": "Chloe (British Storytelling)",
        "gender": "female",
        "category": "global",
        "accent": "British English",
        "tone": "Elegant, Charming & Poetic British",
        "style": "Poetic",
        "bestFor": "Fairy Tales, Poetry, British Audiobooks",
        "voiceName": "en-GB-HollieNeural",
        "sampleUrl": "/samples/persona_chloe.mp3",
        "avatarColor": "#c026d3",
        "tags": ["Female", "Global", "British", "Poetic", "Storytelling"]
    },
    {
        "id": "persona_noah",
        "name": "Noah (Tech & Science)",
        "gender": "male",
        "category": "global",
        "accent": "US Rational",
        "tone": "Sharp, Analytical & Crystal Clear",
        "style": "Educational",
        "bestFor": "Tech Reviews, Science Explainers, Tutorials",
        "voiceName": "en-US-SteffanNeural",
        "sampleUrl": "/samples/persona_noah.mp3",
        "avatarColor": "#3b82f6",
        "tags": ["Male", "Global", "Educational", "Professional", "Tech"]
    },
    {
        "id": "persona_grace",
        "name": "Grace (Bedtime Whisper)",
        "gender": "female",
        "category": "global",
        "accent": "US Soft Intimate",
        "tone": "Gentle, Whisper-Soft & Comforting",
        "style": "Bedtime Story",
        "bestFor": "Bedtime Stories, Sleep Casts, Mindfulness",
        "voiceName": "en-US-MichelleNeural",
        "sampleUrl": "/samples/persona_grace.mp3",
        "avatarColor": "#a855f7",
        "tags": ["Female", "Global", "Whisper", "Calm", "Bedtime"]
    },
    {
        "id": "persona_victor",
        "name": "Victor (Radio & Sports)",
        "gender": "male",
        "category": "global",
        "accent": "US Broadcast",
        "tone": "Lively, Punchy & Energetic Radio Host",
        "style": "Radio Host",
        "bestFor": "Radio Promos, Sports Highlights, Commercials",
        "voiceName": "en-US-RogerNeural",
        "sampleUrl": "/samples/persona_victor.mp3",
        "avatarColor": "#f97316",
        "tags": ["Male", "Global", "Commercial", "Radio", "Casual"]
    },
    {
        "id": "persona_harper",
        "name": "Harper (Aussie Creator)",
        "gender": "female",
        "category": "global",
        "accent": "Australian English",
        "tone": "Fresh, Natural & Approachable",
        "style": "Conversational",
        "bestFor": "YouTube Vlogs, Lifestyle Podcasts, Tutorials",
        "voiceName": "en-AU-NatashaNeural",
        "sampleUrl": "/samples/persona_harper.mp3",
        "avatarColor": "#10b981",
        "tags": ["Female", "Global", "Conversational", "Casual", "Podcast"]
    },

    # --- KOKORO-82M LOCAL OFFLINE NEURAL VOICES (100% ON-DEVICE) ---
    {
        "id": "persona_kokoro_heart",
        "name": "Heart (Kokoro Offline HD)",
        "gender": "female",
        "category": "global",
        "accent": "100% Offline Kokoro-82M",
        "tone": "Silky, Intimate, Lifelike ElevenLabs Style",
        "style": "Storytelling",
        "bestFor": "Offline Audiobooks, Emotional Narration, Poetry",
        "voiceName": "af_heart",
        "sampleUrl": "/samples/persona_kokoro_heart.mp3",
        "avatarColor": "#ec4899",
        "tags": ["Female", "Global", "ElevenLabs", "Kokoro Offline", "Storytelling", "Poetic"]
    },
    {
        "id": "persona_kokoro_bella",
        "name": "Bella (Kokoro Offline Velvet)",
        "gender": "female",
        "category": "global",
        "accent": "100% Offline Kokoro-82M",
        "tone": "Dreamy, Poetic & Breath-Soft",
        "style": "Poetic",
        "bestFor": "Bedtime Stories, Whisper Poetry, Fiction",
        "voiceName": "af_bella",
        "sampleUrl": "/samples/persona_kokoro_bella.mp3",
        "avatarColor": "#a855f7",
        "tags": ["Female", "Global", "ElevenLabs", "Kokoro Offline", "Poetic", "Whisper"]
    },
    {
        "id": "persona_kokoro_michael",
        "name": "Michael (Kokoro Offline Baritone)",
        "gender": "male",
        "category": "global",
        "accent": "100% Offline Kokoro-82M",
        "tone": "Warm, Rich, Natural Audiobook Narrator",
        "style": "Audiobook",
        "bestFor": "Offline Audiobooks, Podcasts, Storytelling",
        "voiceName": "am_michael",
        "sampleUrl": "/samples/persona_kokoro_michael.mp3",
        "avatarColor": "#3b82f6",
        "tags": ["Male", "Global", "ElevenLabs", "Kokoro Offline", "Audiobook", "Storytelling"]
    },
    {
        "id": "persona_kokoro_fenrir",
        "name": "Fenrir (Kokoro Offline Cinema)",
        "gender": "male",
        "category": "global",
        "accent": "100% Offline Kokoro-82M",
        "tone": "Deep, Dramatic, Commanding & Resonant",
        "style": "Cinema Trailer",
        "bestFor": "Trailers, Suspense, Documentaries",
        "voiceName": "am_fenrir",
        "sampleUrl": "/samples/persona_kokoro_fenrir.mp3",
        "avatarColor": "#4338ca",
        "tags": ["Male", "Global", "ElevenLabs", "Kokoro Offline", "Deep", "Cinematic"]
    },
    {
        "id": "persona_kokoro_george",
        "name": "George (Kokoro Offline British)",
        "gender": "male",
        "category": "global",
        "accent": "100% Offline British Kokoro",
        "tone": "Distinguished, Wise & Literary British",
        "style": "Audiobook",
        "bestFor": "Classic Literature, History, Documentaries",
        "voiceName": "bm_george",
        "sampleUrl": "/samples/persona_kokoro_george.mp3",
        "avatarColor": "#0f766e",
        "tags": ["Male", "Global", "Kokoro Offline", "Audiobook", "Professional"]
    },
    {
        "id": "persona_kokoro_emma",
        "name": "Emma (Kokoro Offline British)",
        "gender": "female",
        "category": "global",
        "accent": "100% Offline British Kokoro",
        "tone": "Graceful, Warm & Articulate British",
        "style": "Poetic",
        "bestFor": "Poetry, Storybooks, Calm Narration",
        "voiceName": "bf_emma",
        "sampleUrl": "/samples/persona_kokoro_emma.mp3",
        "avatarColor": "#c026d3",
        "tags": ["Female", "Global", "Kokoro Offline", "Poetic", "Storytelling"]
    },
    {
        "id": "persona_kokoro_asha",
        "name": "Asha (आशा — Kokoro Offline Hindi)",
        "gender": "female",
        "category": "indian",
        "accent": "Indian Hindi (100% Offline Kokoro)",
        "tone": "Warm, Soft & Natural Offline Hindi",
        "style": "Storytelling",
        "bestFor": "100% Offline Hindi Stories & Audiobooks",
        "voiceName": "hf_alpha",
        "sampleUrl": "/samples/persona_kokoro_asha.mp3",
        "avatarColor": "#f43f5e",
        "tags": ["Female", "Hindi", "Kokoro Offline", "Storytelling", "Poetic"]
    },
    {
        "id": "persona_kokoro_arnav",
        "name": "Arnav (अर्णव — Kokoro Offline Hindi)",
        "gender": "male",
        "category": "indian",
        "accent": "Indian Hindi (100% Offline Kokoro)",
        "tone": "Calm, Grounded & Natural Offline Hindi",
        "style": "Narration",
        "bestFor": "100% Offline Hindi Narration & Explainers",
        "voiceName": "hm_omega",
        "sampleUrl": "/samples/persona_kokoro_arnav.mp3",
        "avatarColor": "#6366f1",
        "tags": ["Male", "Hindi", "Kokoro Offline", "Audiobook", "Calm"]
    }
]


@router.get("/personas")
async def get_personas():
    """Retrieves all 59 professional AI voice personas with preview samples."""
    return {"success": True, "personas": VOICE_PERSONAS}


@router.post("/voices/analyze")
async def analyze_voice(files: List[UploadFile] = File(...)):
    """Analyzes one or more voice recordings and returns quality metrics."""
    if not files:
        raise HTTPException(status_code=400, detail="No audio files uploaded.")

    temp_paths = []
    try:
        for f in files:
            ext = os.path.splitext(f.filename or "sample.wav")[1] or ".wav"
            temp_file = str(VOICES_DIR / f"temp_{uuid.uuid4().hex[:8]}{ext}")
            with open(temp_file, "wb") as buffer:
                shutil.copyfileobj(f.file, buffer)
            temp_paths.append(temp_file)

        analysis = analyze_multiple_audio_files(temp_paths)
        return {"success": True, "analysis": analysis, "tempPaths": temp_paths}
    except Exception as e:
        for tp in temp_paths:
            if os.path.exists(tp):
                os.remove(tp)
        raise HTTPException(status_code=500, detail=f"Voice analysis failed: {str(e)}")


@router.post("/voices")
async def create_voice_profile(
    name: str = Form(...),
    consent: bool = Form(True),
    cleanAudio: bool = Form(False),
    files: List[UploadFile] = File(...)
):
    """Creates a persistent local voice profile with reference audio files (and optional FFmpeg noise cleanup)."""
    if not consent:
        raise HTTPException(status_code=400, detail="Voice ownership/permission consent is required.")

    if not files:
        raise HTTPException(status_code=400, detail="Reference audio files are required.")

    voice_id = f"voice_{uuid.uuid4().hex[:10]}"
    voice_folder = VOICES_DIR / voice_id
    voice_folder.mkdir(parents=True, exist_ok=True)

    saved_paths = []
    try:
        for idx, f in enumerate(files):
            ext = os.path.splitext(f.filename or "sample.wav")[1] or ".wav"
            raw_file = str(voice_folder / f"raw_{idx+1}{ext}")
            with open(raw_file, "wb") as buffer:
                shutil.copyfileobj(f.file, buffer)
            if cleanAudio:
                clean_wav = str(voice_folder / f"sample_{idx+1}.wav")
                out_p = clean_and_extract_best_segment(raw_file, clean_wav, max_sec=20)
                if out_p == clean_wav and os.path.exists(raw_file):
                    os.remove(raw_file)
                saved_paths.append(out_p)
            else:
                target_file = str(voice_folder / f"sample_{idx+1}{ext}")
                os.replace(raw_file, target_file)
                saved_paths.append(target_file)

        metrics = analyze_multiple_audio_files(saved_paths)
        quality_score = metrics["qualityScore"]

        existing = db_get_voice_profiles()
        is_default = (len(existing) == 0)

        db_save_voice_profile(
            voice_id=voice_id,
            name=name.strip(),
            reference_paths=saved_paths,
            quality_score=quality_score,
            metrics=metrics,
            consent=consent,
            is_default=is_default
        )

        created_profile = db_get_voice_profile(voice_id)
        return {"success": True, "profile": created_profile}
    except Exception as e:
        if voice_folder.exists():
            shutil.rmtree(voice_folder, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Failed to create voice profile: {str(e)}")


@router.get("/voices")
async def get_all_voices():
    """Retrieves all local voice profiles."""
    profiles = db_get_voice_profiles()
    return {"success": True, "voices": profiles}


@router.get("/voices/{voice_id}")
async def get_voice(voice_id: str):
    """Retrieves a single voice profile."""
    profile = db_get_voice_profile(voice_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Voice profile not found.")
    return {"success": True, "profile": profile}


@router.delete("/voices/{voice_id}")
async def delete_voice(voice_id: str):
    """Permanently deletes a voice profile and its physical reference audio files."""
    profile = db_get_voice_profile(voice_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Voice profile not found.")

    voice_folder = VOICES_DIR / voice_id
    if voice_folder.exists():
        shutil.rmtree(voice_folder, ignore_errors=True)

    db_delete_voice_profile(voice_id)
    return {"success": True, "message": "Voice profile permanently deleted."}
