import sqlite3
import json
import uuid
import time
from typing import List, Optional, Dict, Any
from .config import DB_PATH

def get_connection():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Voice Profiles
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS voice_profiles (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        reference_paths TEXT NOT NULL,
        quality_score REAL NOT NULL,
        metrics_json TEXT NOT NULL,
        consent_given INTEGER DEFAULT 1,
        is_default INTEGER DEFAULT 0,
        created_at REAL NOT NULL
    )
    """)
    
    # Generations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS generations (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        voice_id TEXT NOT NULL,
        input_text TEXT NOT NULL,
        understood_script TEXT,
        final_text TEXT NOT NULL,
        source_language TEXT NOT NULL,
        target_language TEXT NOT NULL,
        mode TEXT NOT NULL,
        style TEXT NOT NULL,
        emotion TEXT NOT NULL,
        emotion_intensity REAL NOT NULL,
        speed REAL NOT NULL,
        pitch REAL NOT NULL,
        naturalness REAL NOT NULL,
        segments_json TEXT NOT NULL,
        audio_path TEXT NOT NULL,
        duration REAL NOT NULL,
        waveform_data TEXT,
        created_at REAL NOT NULL
    )
    """)
    
    # Pronunciations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pronunciations (
        id TEXT PRIMARY KEY,
        word TEXT NOT NULL UNIQUE,
        spoken_as TEXT NOT NULL,
        language TEXT DEFAULT 'all',
        created_at REAL NOT NULL
    )
    """)
    
    # Segment Cache
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cached_segments (
        segment_hash TEXT PRIMARY KEY,
        audio_path TEXT NOT NULL,
        duration REAL NOT NULL,
        created_at REAL NOT NULL
    )
    """)
    
    conn.commit()
    conn.close()

# Helper DB operations
def db_save_voice_profile(voice_id: str, name: str, reference_paths: List[str], quality_score: float, metrics: Dict[str, Any], consent: bool = True, is_default: bool = False):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO voice_profiles (id, name, reference_paths, quality_score, metrics_json, consent_given, is_default, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        voice_id,
        name,
        json.dumps(reference_paths),
        quality_score,
        json.dumps(metrics),
        1 if consent else 0,
        1 if is_default else 0,
        time.time()
    ))
    conn.commit()
    conn.close()

def db_get_voice_profiles() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM voice_profiles ORDER BY created_at DESC")
    rows = cursor.fetchall()
    voices = []
    for r in rows:
        voices.append({
            "id": r["id"],
            "name": r["name"],
            "referencePaths": json.loads(r["reference_paths"]),
            "qualityScore": r["quality_score"],
            "metrics": json.loads(r["metrics_json"]),
            "consentGiven": bool(r["consent_given"]),
            "isDefault": bool(r["is_default"]),
            "createdAt": r["created_at"]
        })
    conn.close()
    return voices

def db_get_voice_profile(voice_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM voice_profiles WHERE id = ?", (voice_id,))
    r = cursor.fetchone()
    conn.close()
    if not r:
        return None
    return {
        "id": r["id"],
        "name": r["name"],
        "referencePaths": json.loads(r["reference_paths"]),
        "qualityScore": r["quality_score"],
        "metrics": json.loads(r["metrics_json"]),
        "consentGiven": bool(r["consent_given"]),
        "isDefault": bool(r["is_default"]),
        "createdAt": r["created_at"]
    }

def db_delete_voice_profile(voice_id: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM voice_profiles WHERE id = ?", (voice_id,))
    affected = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return affected

def db_save_generation(gen_id: str, title: str, voice_id: str, input_text: str, understood_script: str, final_text: str,
                       source_lang: str, target_lang: str, mode: str, style: str, emotion: str,
                       emotion_intensity: float, speed: float, pitch: float, naturalness: float,
                       segments: List[Dict[str, Any]], audio_path: str, duration: float, waveform_data: List[float]):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT OR REPLACE INTO generations (
        id, title, voice_id, input_text, understood_script, final_text,
        source_language, target_language, mode, style, emotion, emotion_intensity,
        speed, pitch, naturalness, segments_json, audio_path, duration, waveform_data, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        gen_id, title, voice_id, input_text, understood_script, final_text,
        source_lang, target_lang, mode, style, emotion, emotion_intensity,
        speed, pitch, naturalness, json.dumps(segments), audio_path, duration,
        json.dumps(waveform_data), time.time()
    ))
    conn.commit()
    conn.close()

def db_get_generations() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM generations ORDER BY created_at DESC")
    rows = cursor.fetchall()
    gens = []
    for r in rows:
        gens.append({
            "id": r["id"],
            "title": r["title"],
            "voiceId": r["voice_id"],
            "inputText": r["input_text"],
            "understoodScript": r["understood_script"],
            "finalText": r["final_text"],
            "sourceLanguage": r["source_language"],
            "targetLanguage": r["target_language"],
            "mode": r["mode"],
            "style": r["style"],
            "emotion": r["emotion"],
            "emotionIntensity": r["emotion_intensity"],
            "speed": r["speed"],
            "pitch": r["pitch"],
            "naturalness": r["naturalness"],
            "segments": json.loads(r["segments_json"]),
            "audioPath": r["audio_path"],
            "duration": r["duration"],
            "waveformData": json.loads(r["waveform_data"]) if r["waveform_data"] else [],
            "createdAt": r["created_at"]
        })
    conn.close()
    return gens

def db_get_generation(gen_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM generations WHERE id = ?", (gen_id,))
    r = cursor.fetchone()
    conn.close()
    if not r:
        return None
    return {
        "id": r["id"],
        "title": r["title"],
        "voiceId": r["voice_id"],
        "inputText": r["input_text"],
        "understoodScript": r["understood_script"],
        "finalText": r["final_text"],
        "sourceLanguage": r["source_language"],
        "targetLanguage": r["target_language"],
        "mode": r["mode"],
        "style": r["style"],
        "emotion": r["emotion"],
        "emotionIntensity": r["emotion_intensity"],
        "speed": r["speed"],
        "pitch": r["pitch"],
        "naturalness": r["naturalness"],
        "segments": json.loads(r["segments_json"]),
        "audioPath": r["audio_path"],
        "duration": r["duration"],
        "waveformData": json.loads(r["waveform_data"]) if r["waveform_data"] else [],
        "createdAt": r["created_at"]
    }

def db_delete_generation(gen_id: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM generations WHERE id = ?", (gen_id,))
    affected = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return affected

def db_get_pronunciations() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pronunciations ORDER BY created_at DESC")
    rows = cursor.fetchall()
    rules = [{"id": r["id"], "word": r["word"], "spokenAs": r["spoken_as"], "language": r["language"]} for r in rows]
    conn.close()
    return rules

def db_save_pronunciation(word: str, spoken_as: str, language: str = "all") -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    rule_id = str(uuid.uuid4())[:8]
    cursor.execute("""
    INSERT OR REPLACE INTO pronunciations (id, word, spoken_as, language, created_at)
    VALUES (?, ?, ?, ?, ?)
    """, (rule_id, word.strip(), spoken_as.strip(), language, time.time()))
    conn.commit()
    conn.close()
    return {"id": rule_id, "word": word.strip(), "spokenAs": spoken_as.strip(), "language": language}

def db_delete_pronunciation(rule_id: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM pronunciations WHERE id = ?", (rule_id,))
    affected = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return affected

def db_get_cached_segment(segment_hash: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cached_segments WHERE segment_hash = ?", (segment_hash,))
    r = cursor.fetchone()
    conn.close()
    if r:
        return {"segmentHash": r["segment_hash"], "audioPath": r["audio_path"], "duration": r["duration"]}
    return None

def db_save_cached_segment(segment_hash: str, audio_path: str, duration: float):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO cached_segments VALUES (?, ?, ?, ?)",
                   (segment_hash, audio_path, duration, time.time()))
    conn.commit()
    conn.close()
