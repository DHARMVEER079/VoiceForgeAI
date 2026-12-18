import re
import uuid
from typing import List, Dict, Any, Optional


def parse_pause_string(text: str) -> int:
    """Parses pause strings like '300ms', '1s', '1.5s' into milliseconds."""
    text_clean = text.strip().lower()
    if text_clean.endswith("ms"):
        try:
            return int(text_clean[:-2])
        except ValueError:
            return 300
    elif text_clean.endswith("s"):
        try:
            return int(float(text_clean[:-1]) * 1000)
        except ValueError:
            return 1000
    try:
        return int(text_clean)
    except ValueError:
        return 350


def _strip_emojis_and_decor(text: str) -> str:
    """Removes decorative emojis/symbols so title/sentence checks and TTS don't misread '⭐' as 'star'."""
    emoji_pattern = re.compile(
        "["
        "\U0001F300-\U0001FAFF"
        "\u2600-\u27BF"
        "\uFE0F"
        "]+",
        flags=re.UNICODE
    )
    return emoji_pattern.sub("", text).strip()


def _split_sentences_respecting_quotes(chunk: str) -> List[str]:
    """
    Splits a paragraph into natural spoken units without breaking inside open quotes
    (e.g., keeping '"काश! मैं भी तुम्हारी तरह ऊँचा उड़ पाती।"' together as one emotional breath),
    while cleanly separating narrative lead-ins ('...whispered, "..."' or '...बोली, "..."')
    from spoken dialogue so each gets tailored ElevenLabs-style expression.
    """
    sentences: List[str] = []
    buf: List[str] = []
    in_quote = False
    n = len(chunk)
    i = 0

    while i < n:
        ch = chunk[i]
        buf.append(ch)

        if ch in ['"', '“', '”']:
            if ch == '“':
                in_quote = True
            elif ch == '”':
                in_quote = False
            else:
                in_quote = not in_quote

        if ch in ['.', '?', '!', '।']:
            j = i + 1
            while j < n and chunk[j] in ['.', '?', '!', '।', '"', '”', "'", ')']:
                buf.append(chunk[j])
                if chunk[j] in ['"', '”']:
                    in_quote = False
                j += 1

            if not in_quote or j >= n:
                seg = "".join(buf).strip()
                if seg and any(c.isalnum() for c in seg):
                    sentences.append(seg)
                buf = []
                i = j
                continue
            else:
                i = j
                continue

        i += 1

    rem = "".join(buf).strip()
    if rem and any(c.isalnum() for c in rem):
        sentences.append(rem)

    refined: List[str] = []
    quote_split_pattern = re.compile(
        r'^(.*?(?:बोली|बोला|कहा|पूछा|चहचहाई|फुसफुसाया|फुसफुसाई|said|asked|replied|whispered|murmured|shouted|exclaimed|cried)\s*[,:]?)\s+([\"“].*[\"”].*)$',
        re.IGNORECASE
    )

    for s in sentences:
        m = quote_split_pattern.match(s)
        if m and len(m.group(1).strip()) >= 4 and len(m.group(2).strip()) >= 4:
            refined.append(m.group(1).strip())
            refined.append(m.group(2).strip())
        else:
            refined.append(s)

    return refined if refined else [chunk]


def _classify_narrative_beat(
    text: str,
    prev_text: str,
    seg_index: int,
    total_paragraphs: int,
    is_first_paragraph: bool,
    style: str = "conversational",
    naturalness: float = 0.75
) -> Dict[str, Any]:
    """
    Infers expressive human delivery parameters (rateDelta %, pitchDelta Hz, gainDb, whisper)
    from narrative context, dialogue emotion cues, style, and punctuation.
    """
    t = _strip_emojis_and_decor(text)
    t_lower = t.lower()
    prev_lower = _strip_emojis_and_decor(prev_text).lower()
    combined_ctx = f"{prev_lower} {t_lower}"

    role = "narration"
    rate_delta = 0
    pitch_delta = 0
    gain_db = 0.0

    is_expressive_style = style.lower() in [
        "narration", "storytelling", "poetic", "audiobook", "bedtime story",
        "dramatic", "podcast", "conversational", "documentary", "motivational", "whisper"
    ]
    scale = max(0.35, min(1.25, naturalness)) if is_expressive_style else 0.45

    # 1. Title detection (works even when user had an emoji like ⭐ on the title!)
    if seg_index == 0 and is_first_paragraph and total_paragraphs > 1 and len(t) < 70 and not t.endswith(('।', '.', '?', '!')):
        return {
            "role": "title",
            "rateDelta": int(-6 * scale),
            "pitchDelta": int(-1 * scale),
            "gainDb": 0.4,
            "pauseHintMs": 680
        }

    # 2. Moral / Takeaway detection
    if re.match(r'^(सीख|निष्कर्ष|संदेश|moral|lesson|note)\s*[:\-]', t_lower):
        return {
            "role": "moral",
            "rateDelta": int(-5 * scale),
            "pitchDelta": int(-2 * scale),
            "gainDb": 0.5,
            "pauseHintMs": 500
        }

    # 3. Dialogue attribution lead-in ('...whispered,', '...उदास होकर बोली,')
    if re.search(r'(बोली|बोला|कहा|पूछा|चहचहाई|फुसफुसाया|फुसफुसाई|said|asked|replied|whispered|murmured|shouted|exclaimed|cried)\s*[,:]?$', t_lower):
        if any(k in t_lower for k in ["whisper", "murmur", "softly", "फुसफुसा", "धीरे से", "हौले से"]):
            rate_delta = int(-6 * scale)
            pitch_delta = int(-2 * scale)
            return {
                "role": "attribution_soft",
                "rateDelta": rate_delta,
                "pitchDelta": pitch_delta,
                "gainDb": -0.6,
                "pauseHintMs": 170
            }
        if any(k in t_lower for k in ["उदास", "रो", "थक", "sad", "soft", "quiet", "cry"]):
            rate_delta = int(-4 * scale)
            pitch_delta = int(-2 * scale)
        elif any(k in t_lower for k in ["खुशी", "चहचहा", "मुस्कुरा", "happy", "smil", "excit"]):
            rate_delta = int(2 * scale)
            pitch_delta = int(2 * scale)
        return {
            "role": "attribution",
            "rateDelta": rate_delta,
            "pitchDelta": pitch_delta,
            "gainDb": 0.0,
            "pauseHintMs": 150
        }

    # 4. Quoted or emotional dialogue inflection (including Whisper!)
    is_quote = text.strip().startswith(('"', '“', "'")) or text.strip().endswith(('"', '”', "'"))
    if is_quote:
        if any(k in prev_lower for k in ["whisper", "murmur", "softly", "फुसफुसा", "धीरे से", "हौले से"]):
            return {
                "role": "whisper",
                "rateDelta": int(-8 * scale),
                "pitchDelta": int(-2 * scale),
                "gainDb": round(-2.4 * scale, 2),
                "pauseHintMs": 480
            }
        if any(k in combined_ctx for k in ["उदास", "काश", "आँसू", "रो", "दर्द", "दुख", "थक", "sad", "wish", "sigh", "cry", "alone"]):
            role = "emotional_soft"
            rate_delta = int(-6 * scale)
            pitch_delta = int(-3 * scale)
            gain_db = -1.3 * scale
        elif any(k in combined_ctx for k in ["खुशी", "चहचहा", "जीत", "वाह", "शाबाश", "beautiful", "happy", "joy", "won", "hurray", "bright"]):
            role = "joyful"
            rate_delta = int(2 * scale)
            pitch_delta = int(4 * scale)
            gain_db = 0.7 * scale
        elif any(k in combined_ctx for k in ["बाज", "मुस्कुराया", "समझाया", "फर्क", "कोशिश", "smiled", "calm", "wise"]):
            role = "wise_calm"
            rate_delta = int(-4 * scale)
            pitch_delta = int(-4 * scale)
            gain_db = 0.4 * scale
        else:
            role = "dialogue"
            rate_delta = int(-1 * scale)
            pitch_delta = int(2 * scale)
            gain_db = 0.2 * scale
        return {
            "role": role,
            "rateDelta": rate_delta,
            "pitchDelta": pitch_delta,
            "gainDb": round(gain_db, 2),
            "pauseHintMs": None
        }

    # 5. Poetic / Sad / Joyful / Reflective beats in narration
    if "?" in t:
        role = "question"
        pitch_delta = int(2 * scale)
        rate_delta = int(-1 * scale)
    elif "!" in t:
        role = "exclamation"
        pitch_delta = int(3 * scale)
        rate_delta = int(2 * scale)
        gain_db = 0.5 * scale
    elif any(k in t_lower for k in ["crying", "alone", "darkness", "sad", "उदास", "गिर जाती", "थककर", "आँसू"]):
        role = "emotional_soft"
        rate_delta = int(-5 * scale)
        pitch_delta = int(-3 * scale)
        gain_db = -0.8 * scale
    elif any(k in t_lower for k in ["happy", "shine", "bright", "smiled", "खुशी", "पहुँच चुकी थी", "समझ आ गई", "छोड़ दिया"]):
        role = "uplifted" if any(k in t_lower for k in ["happy", "shine", "bright", "smiled", "खुशी"]) else "reflective"
        rate_delta = int(1 * scale) if role == "uplifted" else int(-4 * scale)
        pitch_delta = int(3 * scale) if role == "uplifted" else int(-2 * scale)
    elif len(t) < 46:
        role = "reflective"
        rate_delta = int(-4 * scale)
        pitch_delta = int(-1 * scale)
    else:
        word_count = len(t.split())
        if word_count > 16:
            rate_delta = int(1 * scale)
        elif seg_index % 2 == 1:
            rate_delta = int(-2 * scale)
            pitch_delta = int(1 * scale)

    # Extra poetic cadence slowdown when user selects Poetic / Bedtime / Meditative
    if style.lower() in ["poetic", "bedtime story", "meditative"]:
        rate_delta -= int(3 * scale)

    return {
        "role": role,
        "rateDelta": rate_delta,
        "pitchDelta": pitch_delta,
        "gainDb": round(gain_db, 2),
        "pauseHintMs": None
    }


def _pick_cast_voice(
    speaker_hint: str,
    base_voice_id: str,
    target_language: str
) -> tuple[str, str]:
    """
    Chooses a complementary character voice for Multi-Voice Dialogue Mode
    based on speaker cues (Boy/Girl/Eagle/Host/Guest) and target language.
    """
    hint = speaker_hint.lower()
    is_hi = (target_language == "hi")

    if any(k in hint for k in ["narrator", "सूत्रधार", "storyteller"]):
        return base_voice_id, "Narrator"

    if any(k in hint for k in ["host", "anchor", "interviewer"]):
        return ("persona_aarav" if is_hi else "persona_atlas"), "Host"
    if any(k in hint for k in ["guest", "expert"]):
        return ("persona_ananya" if is_hi else "persona_nova"), "Guest"

    if any(k in hint for k in ["eagle", "बाज", "father", "king", "wise", "mentor", "old man", "बाबा"]):
        return ("persona_vikram" if is_hi else "persona_orion"), "Wise Character"
    if any(k in hint for k in ["boy", "लड़का", "बच्चा", "child", "kid", "son", "he "]):
        return ("persona_ishaan" if is_hi else "persona_leo"), "Young Voice"
    if any(k in hint for k in ["bird", "चिड़िया", "girl", "लड़की", "she ", "princess", "lady", "mother", "माँ"]):
        return ("persona_diya" if is_hi else "persona_serena"), "Character"
    if any(k in hint for k in ["man", "आदमी", "भाई"]):
        return ("persona_dev" if is_hi else "persona_marcus"), "Male Character"

    # Default complementary contrast voice to narrator
    female_bases = {"persona_meera", "persona_priya", "persona_ananya", "persona_diya", "persona_kavya", "persona_pooja", "persona_tanvi", "persona_sanjana", "persona_tara", "persona_nisha", "persona_shreya", "persona_radhika", "persona_nandini", "persona_neha", "persona_meenakshi", "persona_nova", "persona_luna", "persona_serena", "persona_elena", "persona_maya", "persona_clara", "persona_aria", "persona_chloe", "persona_grace", "persona_harper", "persona_kokoro_heart", "persona_kokoro_bella", "persona_kokoro_emma", "persona_kokoro_asha"}
    if base_voice_id in female_bases:
        return ("persona_dev" if is_hi else "persona_marcus"), "Dialogue Voice"
    return ("persona_kavya" if is_hi else "persona_serena"), "Dialogue Voice"


def segment_script_into_speech_units(
    text: str,
    default_pause_ms: int = 230,
    pronunciations: Optional[List[Dict[str, str]]] = None,
    style: str = "conversational",
    naturalness: float = 0.75,
    multi_speaker: bool = False,
    base_voice_id: str = "persona_kavya",
    target_language: str = "hi"
) -> List[Dict[str, Any]]:
    """
    Parses a script containing natural text and optional [pause ...] markup into discrete SpeechSegments
    with ElevenLabs-style human storytelling rhythm, quote-aware grouping, and expressive beat hints.
    """
    if not text or not text.strip():
        return []

    processed_text = text
    if pronunciations:
        for rule in pronunciations:
            w = rule.get("word", "").strip()
            spoken = rule.get("spokenAs", "").strip()
            if w and spoken:
                pattern = re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE)
                processed_text = pattern.sub(spoken, processed_text)

    pause_pattern = re.compile(r'\[pause\s+([\w.]+)\]', re.IGNORECASE)
    paragraphs = [p.strip() for p in processed_text.split("\n") if p.strip()]
    segments: List[Dict[str, Any]] = []
    prev_text = ""

    # Slightly longer lyrical breath pauses for poetic/bedtime/meditative/audiobook styles
    style_lower = style.lower()
    para_default_pause = 520 if style_lower in ["poetic", "bedtime story", "meditative", "cinema trailer"] else 420
    sent_default_pause = 300 if style_lower in ["poetic", "bedtime story", "meditative"] else default_pause_ms

    for p_idx, para in enumerate(paragraphs):
        parts = pause_pattern.split(para)
        i = 0
        while i < len(parts):
            chunk = parts[i].strip()
            if not chunk:
                i += 1
                continue

            explicit_pause = None
            if i + 1 < len(parts):
                pause_val_str = parts[i + 1].strip()
                explicit_pause = parse_pause_string(pause_val_str)
                i += 1

            para_pause = explicit_pause if explicit_pause is not None else (
                para_default_pause if p_idx < len(paragraphs) - 1 else 150
            )

            sub_chunks = _split_sentences_respecting_quotes(chunk)

            for s_idx, s in enumerate(sub_chunks):
                is_last_in_chunk = (s_idx == len(sub_chunks) - 1)

                emphasis = "none"
                clean_s = s
                if "**" in s:
                    emphasis = "strong"
                    clean_s = s.replace("**", "")
                elif "*" in s:
                    emphasis = "medium"
                    clean_s = s.replace("*", "")

                # Detect explicit speaker tag prefix ('Host: ...', 'Boy: ...', 'Guest: ...')
                explicit_speaker = None
                speaker_match = re.match(r'^([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s]{1,18})\s*:\s+(.+)$', clean_s)
                if speaker_match and speaker_match.group(1).strip().lower() not in ["moral", "lesson", "note", "सीख", "निष्कर्ष", "संदेश"]:
                    explicit_speaker = speaker_match.group(1).strip()
                    clean_s = speaker_match.group(2).strip()

                clean_s = clean_s.strip()
                beat = _classify_narrative_beat(
                    text=clean_s,
                    prev_text=prev_text,
                    seg_index=len(segments),
                    total_paragraphs=len(paragraphs),
                    is_first_paragraph=(p_idx == 0),
                    style=style,
                    naturalness=naturalness
                )

                # Apply real acoustic emphasis boost when user highlights **bold** or *italic*
                if emphasis == "strong":
                    beat["rateDelta"] -= 3
                    beat["pitchDelta"] += 3
                    beat["gainDb"] = round(beat["gainDb"] + 1.4, 2)
                elif emphasis == "medium":
                    beat["rateDelta"] -= 2
                    beat["pitchDelta"] += 2
                    beat["gainDb"] = round(beat["gainDb"] + 0.8, 2)

                # Multi-speaker dialogue casting when enabled or explicit speaker tag used
                seg_voice_id = base_voice_id
                speaker_label = None
                if explicit_speaker:
                    seg_voice_id, speaker_label = _pick_cast_voice(explicit_speaker, base_voice_id, target_language)
                    speaker_label = explicit_speaker
                elif multi_speaker and beat["role"] in ("whisper", "emotional_soft", "wise_calm", "joyful", "dialogue") and (
                    clean_s.startswith(('"', '“', "'")) or clean_s.endswith(('"', '”', "'"))
                ):
                    seg_voice_id, speaker_label = _pick_cast_voice(f"{prev_text} {clean_s}", base_voice_id, target_language)

                if explicit_pause is not None and is_last_in_chunk:
                    s_pause = explicit_pause
                elif beat.get("pauseHintMs") is not None:
                    s_pause = beat["pauseHintMs"]
                elif is_last_in_chunk:
                    s_pause = para_pause
                else:
                    s_pause = (sent_default_pause + 60) if ("?" in clean_s or "!" in clean_s) else sent_default_pause

                segments.append({
                    "id": f"seg_{uuid.uuid4().hex[:8]}",
                    "text": clean_s,
                    "pauseBeforeMs": 0,
                    "pauseAfterMs": s_pause,
                    "emphasis": emphasis,
                    "role": beat["role"],
                    "voiceId": seg_voice_id,
                    "speakerLabel": speaker_label,
                    "paragraphIdx": p_idx,
                    "rateDelta": beat["rateDelta"],
                    "pitchDelta": beat["pitchDelta"],
                    "gainDb": beat["gainDb"]
                })
                prev_text = clean_s

            i += 1

    # Merge consecutive non-quoted, non-attribution narration sentences within the SAME paragraph
    # so the neural model keeps continuous human pitch arc and natural breath flow across sentences!
    continuous_roles = {"narration", "reflective", "uplifted", "emotional_soft", "question", "exclamation"}
    merged: List[Dict[str, Any]] = []
    for seg in segments:
        can_merge = (
            merged
            and seg.get("paragraphIdx") == merged[-1].get("paragraphIdx")
            and seg.get("voiceId") == merged[-1].get("voiceId")
            and not seg.get("speakerLabel")
            and not merged[-1].get("speakerLabel")
            and seg["role"] in continuous_roles
            and merged[-1]["role"] in continuous_roles
            and not seg["text"].startswith(('"', '“', "'"))
            and not merged[-1]["text"].startswith(('"', '“', "'"))
            and merged[-1]["pauseAfterMs"] <= 380
            and len(merged[-1]["text"]) + len(seg["text"]) < 290
        )
        if can_merge:
            merged[-1]["text"] = f"{merged[-1]['text']} {seg['text']}"
            merged[-1]["pauseAfterMs"] = seg["pauseAfterMs"]
            # Blend prosody deltas gently
            merged[-1]["rateDelta"] = round((merged[-1]["rateDelta"] + seg["rateDelta"]) / 2)
            merged[-1]["pitchDelta"] = round((merged[-1]["pitchDelta"] + seg["pitchDelta"]) / 2)
        else:
            merged.append(seg)

    for s in merged:
        s.pop("paragraphIdx", None)

    return merged


def get_prosody_params(emotion: str = "natural", emotion_intensity: float = 0.5,
                       style: str = "conversational", speed: float = 1.0, pitch: float = 1.0,
                       naturalness: float = 0.6) -> Dict[str, Any]:
    """
    Computes synthesis acoustic parameters across 19 Emotions and 19 Speaking Styles.
    """
    base_speed = speed
    base_pitch = pitch
    gain_db = 0.0
    whisper_mode = False

    emo_lower = emotion.lower()
    intensity = max(0.0, min(1.0, emotion_intensity))

    # 19 Expressive Emotion Curves
    if emo_lower == "happy":
        base_pitch *= (1.0 + (0.08 * intensity))
        base_speed *= (1.0 + (0.04 * intensity))
        gain_db += (0.8 * intensity)
    elif emo_lower == "excited":
        base_pitch *= (1.0 + (0.12 * intensity))
        base_speed *= (1.0 + (0.09 * intensity))
        gain_db += (1.5 * intensity)
    elif emo_lower == "inspirational":
        base_pitch *= (1.0 + (0.05 * intensity))
        base_speed *= (1.0 + (0.02 * intensity))
        gain_db += (1.2 * intensity)
    elif emo_lower == "triumphant":
        base_pitch *= (1.0 + (0.09 * intensity))
        base_speed *= (1.0 + (0.03 * intensity))
        gain_db += (1.6 * intensity)
    elif emo_lower == "playful":
        base_pitch *= (1.0 + (0.10 * intensity))
        base_speed *= (1.0 + (0.06 * intensity))
        gain_db += (0.6 * intensity)
    elif emo_lower == "sad":
        base_pitch *= (1.0 - (0.08 * intensity))
        base_speed *= (1.0 - (0.09 * intensity))
        gain_db -= (1.5 * intensity)
    elif emo_lower == "melancholic":
        base_pitch *= (1.0 - (0.10 * intensity))
        base_speed *= (1.0 - (0.12 * intensity))
        gain_db -= (1.8 * intensity)
    elif emo_lower == "emotional":
        base_pitch *= (1.0 - (0.04 * intensity))
        base_speed *= (1.0 - (0.08 * intensity))
        gain_db -= (0.8 * intensity)
    elif emo_lower == "whispering":
        base_pitch *= (1.0 - (0.04 * intensity))
        base_speed *= (1.0 - (0.10 * intensity))
        gain_db -= (2.4 * intensity)
        whisper_mode = True
    elif emo_lower == "poetic":
        base_pitch *= (1.0 - (0.03 * intensity))
        base_speed *= (1.0 - (0.09 * intensity))
        gain_db -= (0.3 * intensity)
    elif emo_lower == "serious":
        base_pitch *= (1.0 - (0.05 * intensity))
        base_speed *= (1.0 - (0.05 * intensity))
    elif emo_lower == "mysterious":
        base_pitch *= (1.0 - (0.09 * intensity))
        base_speed *= (1.0 - (0.11 * intensity))
        gain_db -= (1.0 * intensity)
    elif emo_lower == "calm":
        base_pitch *= (1.0 - (0.03 * intensity))
        base_speed *= (1.0 - (0.07 * intensity))
        gain_db -= (0.8 * intensity)
    elif emo_lower == "gentle":
        base_pitch *= (1.0 - (0.02 * intensity))
        base_speed *= (1.0 - (0.06 * intensity))
        gain_db -= (0.6 * intensity)
    elif emo_lower == "dramatic":
        base_pitch *= (1.0 + (0.04 * intensity))
        base_speed *= (1.0 - (0.08 * intensity))
        gain_db += (1.2 * intensity)
    elif emo_lower == "angry":
        base_pitch *= (1.0 + (0.05 * intensity))
        base_speed *= (1.0 + (0.08 * intensity))
        gain_db += (2.0 * intensity)
    elif emo_lower == "warm":
        base_pitch *= (1.0 - (0.01 * intensity))
        base_speed *= (1.0 - (0.03 * intensity))
        gain_db += (0.3 * intensity)
    elif emo_lower == "professional":
        base_pitch *= (1.0 - (0.02 * intensity))
        base_speed *= (1.0 + (0.01 * intensity))

    # 19 Expressive Speaking Styles
    style_lower = style.lower()
    if style_lower == "youtube":
        base_speed *= 1.04
        gain_db += 0.8
    elif style_lower == "podcast":
        base_speed *= 0.97
    elif style_lower == "news":
        base_speed *= 1.02
    elif style_lower == "educational":
        base_speed *= 0.95
    elif style_lower == "narration":
        base_speed *= 0.96
    elif style_lower == "storytelling":
        base_speed *= 0.94
    elif style_lower == "poetic":
        base_speed *= 0.90
        base_pitch *= 0.98
    elif style_lower == "audiobook":
        base_speed *= 0.93
    elif style_lower == "whisper":
        base_speed *= 0.91
        base_pitch *= 0.98
        gain_db -= 2.2
        whisper_mode = True
    elif style_lower == "documentary":
        base_speed *= 0.94
        base_pitch *= 0.96
        gain_db += 0.4
    elif style_lower == "motivational":
        base_speed *= 1.02
        base_pitch *= 1.02
        gain_db += 1.2
    elif style_lower == "cinema trailer":
        base_speed *= 0.88
        base_pitch *= 0.92
        gain_db += 1.5
    elif style_lower == "bedtime story":
        base_speed *= 0.89
        base_pitch *= 0.97
        gain_db -= 1.0
    elif style_lower == "meditative":
        base_speed *= 0.87
        base_pitch *= 0.97
        gain_db -= 0.8
    elif style_lower == "radio host":
        base_speed *= 1.04
        gain_db += 1.0
    elif style_lower == "dramatic":
        base_speed *= 0.92
        gain_db += 0.8
    elif style_lower == "casual":
        base_speed *= 1.01

    pitch_hz = int((base_pitch - 1.0) * 40)
    pitch_str = f"{'+' if pitch_hz >= 0 else ''}{pitch_hz}Hz"

    rate_pct = int((base_speed - 1.0) * 100)
    rate_str = f"{'+' if rate_pct >= 0 else ''}{rate_pct}%"

    return {
        "speed": round(base_speed, 2),
        "pitch": round(base_pitch, 2),
        "pitchHz": pitch_hz,
        "ratePct": rate_pct,
        "pitchStr": pitch_str,
        "rateStr": rate_str,
        "gainDb": round(gain_db, 2),
        "whisperMode": whisper_mode,
        "naturalness": naturalness
    }
