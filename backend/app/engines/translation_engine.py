import re
import time
import urllib.parse
import requests
from typing import Dict, Any, Tuple, List

# Pure Roman-Hindi / Hinglish tokens (never confused with normal English words like 'the', 'me', 'in', 'or', 'hi')
PURE_HINGLISH_MARKERS = {
    "namaste", "namaskar", "pranam",
    "dost", "dosto", "doston", "dostoon", "mitro", "mitron", "bhai", "bhaiya", "yaar",
    "main", "mein", "mai", "mera", "meri", "mere", "mujhe", "mujhko",
    "hum", "hume", "humko", "hamara", "hamari", "hamare",
    "aap", "app", "ap", "aapka", "aapki", "aapke", "apka", "aapko", "apko", "aaplog",
    "tum", "tumhe", "tumhara", "tumhari", "tumhare", "tumko",
    "woh", "unka", "unki", "unke", "unko", "unhe", "yeh", "iska", "iski", "iske", "isko", "ise",
    "sabhi", "sablog", "sabka", "sabko", "kisi", "kisko", "kisne", "kiske",
    "kese", "kaise", "kaisa", "kesa", "kaisi", "kesi", "kya", "kyu", "kyun", "kyon",
    "kab", "kahan", "kaha", "kidhar", "kaun", "kon",
    "hai", "hain", "tha", "thi", "hoga", "hogi", "honge", "hoge", "hongey",
    "hoon", "hun", "hu", "karta", "karti", "karte", "karna", "krna", "karenge", "karein", "karo", "kijiye", "krte",
    "kiya", "kiye", "ummed", "umeed", "ummeed", "asha",
    "achhe", "acche", "achha", "accha", "achhi", "acchi", "theek", "thik", "badhiya", "badiya", "mast",
    "aur", "lekin", "parantu", "magar", "kyunki", "kyuki", "isliye", "islye",
    "toh", "abhi", "tabhi", "kabhi", "jabki", "yahan", "yaha", "wahan", "waha",
    "bahut", "bhot", "bohot", "zyada", "jyada", "thoda", "sabse", "pehla", "pehli", "pehle", "doosra", "doosri", "sirf",
    "baat", "baatein", "baare", "kaam", "naam",
    "samjhaunga", "samjhaungi", "samjhenge", "samjhane", "samajh",
    "bataunga", "bataungi", "batao", "bataiye", "bataun",
    "seekhne", "seekhenge", "seekho", "seekhna",
    "chalo", "chaliye", "aao", "aaiye", "jaao", "jaiye", "dekhte", "dekho", "dekhna", "sunte", "suno", "sunna",
    "shuru", "khatam", "kripya", "dhanyawad", "swagat",
    "jisme", "jismein", "jismei", "jisse", "banao", "banaiye", "likho", "chahiye",
    "aaj", "kal", "parso", "subah", "shaam", "raat", "zindagi", "kahani", "kissa",
    "khushi", "waqt", "samay", "ghar", "paani", "phool", "raasta", "dosti", "pyaar", "saath",
    "raha", "rahi", "rahe", "gaya", "gayi", "gaye", "diya", "diye", "liya", "liye",
    "hua", "hui", "hue", "hota", "hoti", "hote", "sakta", "sakti", "sakte",
    "bola", "boli", "suna", "dekha", "socha", "samjha", "apna", "apni", "apne",
    "kaafi", "bilkul", "zaroor", "shayed", "shayad", "matlab", "wale", "wali", "wala"
}

# Full colloquial Hinglish -> Devanagari vocabulary (only applied when text is detected as Hinglish!)
HINGLISH_VOCAB = {
    "hello": "नमस्ते", "namaste": "नमस्ते", "namaskar": "नमस्कार", "pranam": "प्रणाम", "hey": "हे", "hi": "ही",
    "dost": "दोस्त", "dosto": "दोस्तों", "doston": "दोस्तों", "dostoon": "दोस्तों", "mitro": "मित्रों", "mitron": "मित्रों",
    "bhai": "भाई", "bhaiya": "भैया", "bro": "भाई", "yaar": "यार", "guyz": "दोस्तों", "guys": "दोस्तों",
    "main": "मैं", "mein": "में", "me": "में", "mai": "मैं", "mera": "मेरा", "meri": "मेरी", "mere": "मेरे",
    "mujhe": "मुझे", "mujhko": "मुझको",
    "hum": "हम", "hume": "हमें", "humko": "हमको", "hamara": "हमारा", "hamari": "हमारी", "hamare": "हमारे",
    "aap": "आप", "app": "आप", "ap": "आप", "aapka": "आपका", "aapki": "आपकी", "aapke": "आपके", "apka": "आपका",
    "aapko": "आपको", "apko": "आपको", "aaplog": "आप लोग", "aplog": "आप लोग",
    "tum": "तुम", "tumhe": "तुम्हें", "tumhara": "तुम्हारा", "tumhari": "तुम्हारी", "tumhare": "तुम्हारे", "tumko": "तुमको",
    "woh": "वह", "wo": "वह", "unka": "उनका", "unki": "उनकी", "unke": "उनके", "unko": "उनको", "unhe": "उन्हें",
    "yeh": "यह", "ye": "यह", "iska": "इसका", "iski": "इसकी", "iske": "इसके", "isko": "इसको", "ise": "इसे",
    "sab": "सब", "sb": "सब", "sabhi": "सभी", "sablog": "सब लोग", "sabka": "सबका", "sabko": "सबको",
    "kisi": "किसी", "kisko": "किसको", "kisne": "किसने", "kiske": "किसके",
    "kese": "कैसे", "kaise": "कैसे", "kaisa": "कैसा", "kesa": "कैसा", "kaisi": "कैसी", "kesi": "कैसी",
    "kya": "क्या", "kyu": "क्यों", "kyun": "क्यों", "kyon": "क्यों",
    "kab": "कब", "kahan": "कहाँ", "kaha": "कहाँ", "kidhar": "किधर", "kaun": "कौन", "kon": "कौन",
    "hai": "है", "hain": "हैं", "hn": "हैं", "h": "हैं",
    "tha": "था", "the": "थे", "thi": "थी",
    "hoga": "होगा", "hogi": "होगी", "honge": "होंगे", "hoge": "होंगे", "hongey": "होंगे",
    "hoon": "हूँ", "hu": "हूँ", "hun": "हूँ",
    "karta": "करता", "karti": "करती", "karte": "करते", "karna": "करना", "krna": "करना",
    "karenge": "करेंगे", "karein": "करें", "karo": "करो", "kijiye": "कीजिए", "krte": "करते",
    "kiya": "किया", "kiye": "किए", "kar": "कर", "kr": "कर",
    "ummed": "उम्मीद", "umeed": "उम्मीद", "ummeed": "उम्मीद", "asha": "आशा", "hope": "उम्मीद",
    "achhe": "अच्छे", "acche": "अच्छे", "achha": "अच्छा", "accha": "अच्छा", "achhi": "अच्छी", "acchi": "अच्छी",
    "theek": "ठीक", "thik": "ठीक", "badhiya": "बढ़िया", "badiya": "बढ़िया", "sahi": "सही", "mast": "मस्त",
    "aur": "और", "or": "और", "and": "और",
    "lekin": "लेकिन", "parantu": "परन्तु", "magar": "मगर", "but": "लेकिन",
    "kyunki": "क्योंकि", "kyuki": "क्योंकि", "isliye": "इसलिए", "islye": "इसलिए", "so": "इसलिए",
    "par": "पर", "pe": "पे", "se": "से", "ko": "को", "ke": "के", "ki": "कि", "ka": "का",
    "bhi": "भी", "to": "तो", "toh": "तो",
    "ab": "अब", "abhi": "अभी", "tab": "तब", "tabhi": "तभी", "kabhi": "कभी", "jab": "जब", "jabki": "जबकि",
    "yahan": "यहाँ", "yaha": "यहाँ", "wahan": "वहाँ", "waha": "वहाँ",
    "bahut": "बहुत", "bhot": "बहुत", "bohot": "बहुत", "zyada": "ज़्यादा", "jyada": "ज़्यादा", "kam": "कम", "thoda": "थोड़ा",
    "sabse": "सबसे", "pehla": "पहला", "pehli": "पहली", "pehle": "पहले", "doosra": "दूसरा", "doosri": "दूसरी",
    "sirf": "सिर्फ", "matra": "मात्र", "only": "सिर्फ",
    "baat": "बात", "baatein": "बातें", "baare": "बारे", "kaam": "काम", "naam": "नाम",
    "samjhaunga": "समझाऊँगा", "samjhaungi": "समझाऊँगी", "samjhenge": "समझेंगे", "samjhane": "समझाने", "samajh": "समझ",
    "bataunga": "बताऊँगा", "bataungi": "बताऊँगी", "batao": "बताओ", "bataiye": "बताइए", "bataun": "बताऊँ",
    "seekhne": "सीखने", "seekhenge": "सीखेंगे", "seekho": "सीखो", "seekhna": "सीखना",
    "chalo": "चलो", "chaliye": "चलिए", "aao": "आओ", "aaiye": "आइए", "jaao": "जाओ", "jaiye": "जाइए",
    "dekhte": "देखते", "dekho": "देखो", "dekhna": "देखना", "sunte": "सुनते", "suno": "सुनो", "sunna": "सुनना",
    "start": "शुरू", "shuru": "शुरू", "khatam": "खत्म", "ant": "अंत",
    "video": "वीडियो", "channel": "चैनल", "topic": "विषय", "language": "भाषा", "future": "भविष्य",
    "technology": "तकनीक", "artificial": "आर्टिफिशियल", "intelligence": "इंटेलिजेंस", "ai": "एआई",
    "simple": "सरल", "interesting": "दिलचस्प", "important": "महत्वपूर्ण", "detail": "विस्तार", "easy": "आसान",
    "welcome": "स्वागत", "swagat": "स्वागत", "back": "है",
    "subscribe": "सब्सक्राइब", "like": "लाइक", "share": "शेयर", "comment": "कमेंट",
    "please": "कृपया", "kripya": "कृपया", "dhanyawad": "धन्यवाद", "thanks": "धन्यवाद",
    "audience": "दर्शकों", "intro": "परिचय", "introduction": "परिचय", "energetic": "ऊर्जावान",
    "motivation": "प्रेरणा", "motivational": "प्रेरक", "success": "सफलता", "programming": "प्रोग्रामिंग", "coding": "कोडिंग",
    "jisme": "जिसमें", "jismein": "जिसमें", "jismei": "जिसमें", "jisse": "जिससे",
    "aaj": "आज", "kal": "कल", "ek": "एक", "do": "दो", "teen": "तीन", "kahani": "कहानी", "kissa": "किस्सा",
    "zindagi": "ज़िंदगी", "khushi": "ख़ुशी", "duniya": "दुनिया", "log": "लोग", "waqt": "वक़्त", "samay": "समय",
    "ghar": "घर", "paani": "पानी", "phool": "फूल", "ped": "पेड़", "raasta": "रास्ता", "dil": "दिल",
    "aankh": "आँख", "aankhon": "आँखों", "baad": "बाद", "fir": "फिर", "phir": "फिर", "agar": "अगर",
    "har": "हर", "roz": "रोज़", "din": "दिन", "raat": "रात", "subah": "सुबह", "shaam": "शाम",
    "bura": "बुरा", "bada": "बड़ा", "chhota": "छोटा", "naya": "नया", "purana": "पुराना",
    "sach": "सच", "jhooth": "झूठ", "pyaar": "प्यार", "dosti": "दोस्ती", "saath": "साथ",
    "paas": "पास", "door": "दूर", "upar": "ऊपर", "neeche": "नीचे", "andar": "अंदर", "bahar": "बाहर",
    "aage": "आगे", "peeche": "पीछे", "seekh": "सीख", "matlab": "मतलब",
    "karne": "करने", "wale": "वाले", "wali": "वाली", "wala": "वाला",
    "raha": "रहा", "rahi": "रही", "rahe": "रहे", "gaya": "गया", "gayi": "गयी", "gaye": "गये",
    "diya": "दिया", "diye": "दिये", "liya": "लिया", "liye": "लिए", "hua": "हुआ", "hui": "हुई", "hue": "हुए",
    "hota": "होता", "hoti": "होती", "hote": "होते", "sakta": "सकता", "sakti": "सकती", "sakte": "सकते",
    "bola": "बोला", "boli": "बोली", "kaha": "कहा", "suna": "सुना", "dekha": "देखा", "socha": "सोचा",
    "samjha": "समझा", "jaanta": "जानता", "jaanti": "जानती", "rehta": "रहता", "rehti": "रहती", "rehte": "रहते",
    "aata": "आता", "aati": "आती", "aate": "आते", "jaata": "जाता", "jaati": "जाती", "jaate": "जाते",
    "apna": "अपना", "apni": "अपनी", "apne": "अपने", "unhi": "उन्हीं", "unhone": "उन्होंने", "isne": "इसने",
    "usne": "उसने", "isse": "इससे", "usse": "उससे", "ne": "ने", "tak": "तक", "kaafi": "काफ़ी"
}

# Simple translation cache to keep debounced previews instant
_TRANSLATION_CACHE: Dict[Tuple[str, str, str], str] = {}


def detect_language(text: str) -> Tuple[str, float]:
    """Accurately detects Hindi (Devanagari), Hinglish, English, or Other scripts."""
    text_clean = text.strip()
    if not text_clean:
        return "English", 1.0

    # 1. Check Devanagari Unicode range
    devanagari_chars = len(re.findall(r'[\u0900-\u097F]', text_clean))
    total_chars = len(re.findall(r'\w', text_clean))
    if total_chars > 0 and (devanagari_chars / total_chars) > 0.25:
        return "Hindi", 0.98

    # 2. Check other Indic / CJK / Arabic scripts
    if re.search(r'[\u0B80-\u0BFF]', text_clean):
        return "Tamil", 0.95
    if re.search(r'[\u0C00-\u0C7F]', text_clean):
        return "Telugu", 0.95
    if re.search(r'[\u0980-\u09FF]', text_clean):
        return "Bengali", 0.95
    if re.search(r'[\u0600-\u06FF]', text_clean):
        return "Arabic", 0.95
    if re.search(r'[\u3040-\u30FF\u4E00-\u9FFF]', text_clean):
        return "Japanese", 0.95
    if re.search(r'[\uAC00-\uD7AF]', text_clean):
        return "Korean", 0.95

    # 3. Check pure Roman-Hindi markers (ignoring ambiguous English words!)
    words = re.findall(r"[a-zA-Z]+", text_clean.lower())
    if not words:
        return "English", 0.85

    pure_hinglish_count = sum(1 for w in words if w in PURE_HINGLISH_MARKERS)
    ratio = pure_hinglish_count / max(len(words), 1)

    if pure_hinglish_count >= 2 and ratio >= 0.14:
        return "Hinglish", min(0.99, 0.72 + (ratio * 0.3))
    if len(words) <= 5 and pure_hinglish_count >= 1:
        return "Hinglish", 0.82

    return "English", 0.96


def is_instruction_prompt(text: str) -> bool:
    """Identifies if text is a short instruction/request to generate a script rather than an already-written story/speech."""
    text_lower = text.strip().lower()
    word_count = len(text_lower.split())

    instruction_triggers = [
        "banao", "bana do", "banaiye", "bana dijiye", "chahiye", "write a", "write an",
        "create a", "create an", "generate a", "make a", "likho", "likh do",
        "script banao", "intro chahiye", "speech banao", "mujhe ek", "mere liye ek",
        "story about", "poem about", "speech about"
    ]
    # Only treat as an instruction if it explicitly matches triggers AND isn't a long already-written multi-paragraph story
    has_trigger = any(trigger in text_lower for trigger in instruction_triggers)
    if not has_trigger:
        return False
    if word_count > 65 and text.count("\n") >= 2:
        return False
    return True


def _translate_via_nmt(text: str, source_lang: str = "auto", target_lang: str = "hi") -> str:
    """
    Zero-cost neural machine translation across all 18 languages, preserving paragraphs and [pause ...] markers.
    Falls back cleanly if offline.
    """
    if not text or not text.strip():
        return ""

    cache_key = (text, source_lang, target_lang)
    if cache_key in _TRANSLATION_CACHE:
        return _TRANSLATION_CACHE[cache_key]

    # Protect [pause ...] tags with placeholders
    pause_tags: List[str] = []
    def _save_tag(m):
        pause_tags.append(m.group(0))
        return f" __PAUSE_{len(pause_tags)-1}__ "

    protected = re.sub(r'\[pause\s+[\w.]+\]', _save_tag, text, flags=re.IGNORECASE)

    # Translate paragraph by paragraph in batches (< 1800 chars per call)
    paragraphs = protected.split("\n")
    translated_paragraphs: List[str] = []

    # Group paragraphs into chunks to minimize HTTP roundtrips
    chunks: List[List[str]] = []
    cur_chunk: List[str] = []
    cur_len = 0
    for p in paragraphs:
        if cur_len + len(p) > 1500 and cur_chunk:
            chunks.append(cur_chunk)
            cur_chunk = [p]
            cur_len = len(p)
        else:
            cur_chunk.append(p)
            cur_len += len(p) + 1
    if cur_chunk:
        chunks.append(cur_chunk)

    sl = "en" if source_lang == "English" else ("hi" if source_lang in ["Hindi", "Hinglish"] else "auto")

    try:
        for ch in chunks:
            joined = "\n".join(ch)
            if not joined.strip():
                translated_paragraphs.extend(ch)
                continue

            resp = requests.get(
                "https://translate.googleapis.com/translate_a/single",
                params={
                    "client": "gtx",
                    "sl": sl,
                    "tl": target_lang,
                    "dt": "t",
                    "q": joined
                },
                timeout=8
            )
            if resp.status_code == 200:
                data = resp.json()
                translated_chunk = "".join(seg[0] for seg in data[0] if seg and seg[0])
                translated_paragraphs.extend(translated_chunk.split("\n"))
            else:
                translated_paragraphs.extend(ch)

        result = "\n".join(translated_paragraphs)

        # Restore [pause ...] tags
        for idx, tag in enumerate(pause_tags):
            result = re.sub(rf'__PAUSE_{idx}__', tag, result, flags=re.IGNORECASE)

        result = _polish_for_spoken_speech(result, target_lang)

        if len(_TRANSLATION_CACHE) > 500:
            _TRANSLATION_CACHE.clear()
        _TRANSLATION_CACHE[cache_key] = result
        return result
    except Exception:
        return text


def _polish_for_spoken_speech(text: str, target_lang: str) -> str:
    """
    Turns stiff literal translations into warm, natural spoken storytelling phrasing
    (especially replacing bookish Hindi words with how real narrators speak).
    """
    if target_lang != "hi" or not text.strip():
        return text

    replacements = [
        (r'\bइसे हमेशा दुख होता था\b', 'वह हमेशा उदास रहता था'),
        (r'\bअन्य सितारों\b', 'बाकी तारों'),
        (r'\bअन्य तारों\b', 'बाकी तारों'),
        (r'\bअन्य\b', 'बाकी'),
        (r'\bपरंतु\b', 'लेकिन'),
        (r'\bतत्पश्चात\b', 'उसके बाद'),
        (r'\bप्रारंभ\b', 'शुरू'),
        (r'\bआरंभ\b', 'शुरू'),
        (r'\bअत्यधिक\b', 'बहुत ज़्यादा'),
        (r'\bकदाचित\b', 'शायद'),
        (r'\bयद्यपि\b', 'हालाँकि'),
        (r'\bतथापि\b', 'फिर भी'),
        (r'\bनिवास करता था\b', 'रहता था'),
        (r'\bनिवास करती थी\b', 'रहती थी'),
        (r'\bकेवल शब्द\b', 'सिर्फ़ शब्द'),
    ]
    out = text
    for pat, rep in replacements:
        out = re.sub(pat, rep, out)
    return out


def transliterate_hinglish_to_hindi(text: str) -> str:
    """
    Converts Roman Hinglish text into natural Devanagari Hindi while preserving
    existing Devanagari text, commas, question marks, and [pause ...] markers.
    """
    if not text or not text.strip():
        return ""

    lines = text.split("\n")
    processed_lines = []

    for line in lines:
        if not line.strip():
            processed_lines.append("")
            continue

        tokens = re.findall(r"\[pause\s+[\w.]+\]|[a-zA-Z0-9']+|[.,!?;:।]+|\s+|[^\sa-zA-Z0-9'.,!?;:।]+", line)
        out_tokens = []

        for token in tokens:
            t_strip = token.strip()
            t_lower = t_strip.lower()

            if not t_strip:
                out_tokens.append(token)
            elif token.lower().startswith("[pause"):
                out_tokens.append(token)
            elif token in [".", ",", "!", "?", ";", ":", "।"]:
                out_tokens.append("।" if token == "." else token)
            elif t_lower in HINGLISH_VOCAB:
                out_tokens.append(HINGLISH_VOCAB[t_lower])
            else:
                out_tokens.append(token)

        processed_line = "".join(out_tokens)
        processed_line = re.sub(r'\s+([,।?!;:])', r'\1', processed_line)
        if processed_line and processed_line[-1] not in ["।", "?", "!", ".", '"', "”", "'"]:
            processed_line += "।"

        processed_lines.append(processed_line.strip())

    return "\n\n".join([pl for pl in processed_lines if pl.strip()])


def _try_ollama_generate(prompt: str) -> str:
    """
    Attempts zero-cost local script generation via Ollama (if running on 127.0.0.1:11434).
    Fast 0.8s probe so it never slows down requests when Ollama isn't running.
    """
    try:
        tags = requests.get("http://127.0.0.1:11434/api/tags", timeout=0.8)
        if tags.status_code != 200:
            return ""
        models = [m.get("name") for m in tags.json().get("models", []) if m.get("name")]
        if not models:
            return ""
        chosen = next((m for m in models if any(k in m.lower() for k in ["qwen", "llama", "gemma", "mistral"])), models[0])
        res = requests.post(
            "http://127.0.0.1:11434/api/generate",
            json={"model": chosen, "prompt": prompt, "stream": False},
            timeout=15
        )
        if res.status_code == 200:
            return (res.json().get("response") or "").strip()
    except Exception:
        pass
    return ""


def generate_script_from_instruction(instruction: str, target_lang: str = "hi", style: str = "natural") -> str:
    """Generates a rich spoken script from a user instruction prompt using local Ollama if available, or built-in templates."""
    inst_lower = instruction.strip().lower()

    ollama_out = _try_ollama_generate(
        f"Write a natural, expressive spoken voiceover script (no stage directions, no markdown asterisks) in target language code '{target_lang}' with '{style}' style for this request:\n{instruction}"
    )
    if ollama_out and len(ollama_out) > 25:
        return ollama_out

    if "youtube" in inst_lower or "intro" in inst_lower:
        if "ai" in inst_lower or "artificial intelligence" in inst_lower:
            base_en = (
                "Hello everyone, and welcome back to the channel!\n\n"
                "Today, we're going to explore the fascinating world of artificial intelligence.\n\n"
                "Let's break down how this technology works and how it's shaping our future in the simplest way possible."
            )
        elif "programming" in inst_lower or "coding" in inst_lower:
            base_en = (
                "Hello everyone! If you've been wanting to learn programming, you're in the right place.\n\n"
                "Today, we'll walk through the easiest steps to start coding from scratch.\n\n"
                "Watch closely till the end, and let's dive right in!"
            )
        else:
            base_en = (
                "Hello everyone, and welcome back!\n\n"
                "Today's topic is truly special, and we have something valuable to share with you.\n\n"
                "So without any delay, let's get started!"
            )
    elif "motivation" in inst_lower or "motivational" in inst_lower or "success" in inst_lower:
        base_en = (
            "Success doesn't arrive overnight; it is built quietly through your daily discipline.\n\n"
            "Every obstacle along the road is simply testing how deeply you believe in your dream.\n\n"
            "Keep showing up, stay patient, and trust the journey."
        )
    elif "podcast" in inst_lower:
        base_en = (
            "Welcome listeners to today's podcast episode!\n\n"
            "We have an insightful and thought-provoking conversation lined up for you today.\n\n"
            "Grab a coffee, settle in, and let's begin."
        )
    elif "poem" in inst_lower or "poetry" in inst_lower or "shayari" in inst_lower or "kavita" in inst_lower:
        base_en = (
            "Beneath the quiet silver moon, the night begins to glow,\n"
            "With gentle whispers of the wind where silent rivers flow.\n\n"
            "Hold onto hope, however small, for even one soft spark,\n"
            "Can turn the longest, coldest night into a morning arc."
        )
    else:
        # Generic rich narrative expansion around the prompt topic
        topic = re.sub(r'\b(write|create|generate|make|banao|bana do|likho|chahiye|mujhe ek|mere liye)\b', '', inst_lower).strip()
        topic = topic or "this inspiring topic"
        base_en = (
            f"Welcome! Today let's take a thoughtful look at {topic}.\n\n"
            f"When we slow down and truly understand {topic}, every small detail starts to make sense.\n\n"
            "Let's explore it together, step by step."
        )

    if target_lang == "en":
        return base_en
    return _translate_via_nmt(base_en, source_lang="English", target_lang=target_lang)


def translate_text(
    text: str,
    source_lang: str = "auto",
    target_lang: str = "hi",
    mode: str = "direct",
    style: str = "natural"
) -> Dict[str, Any]:
    """
    Accurately detects language and translates or transliterates text into any of the 18 supported target languages.
    - Pure English -> Hindi / Spanish / French / Tamil / etc. uses clean neural translation.
    - Hinglish -> Hindi uses phonetic Hinglish conversion (+ NMT cleanup if mixed English words exist).
    - Hindi -> English / Spanish / French / etc. uses clean neural translation.
    """
    if not text or not text.strip():
        return {
            "detectedLanguage": "Auto Detect",
            "confidence": 1.0,
            "isInstruction": False,
            "understoodScript": "",
            "targetLanguage": target_lang,
            "translatedText": ""
        }

    detected_lang, conf = detect_language(text)
    is_inst = is_instruction_prompt(text) if mode == "script" else False

    understood_script = text
    if is_inst:
        understood_script = generate_script_from_instruction(text, target_lang=target_lang, style=style)
        final_translation = understood_script
    else:
        # Check if input is already in target language
        if target_lang == "en" and detected_lang == "English":
            final_translation = text
        elif target_lang == "hi" and detected_lang == "Hindi":
            final_translation = text
        elif target_lang == "hi" and detected_lang == "Hinglish":
            # Convert pure Roman Hinglish tokens -> Devanagari, and if leftover ASCII words exist, refine via NMT
            hinglish_converted = transliterate_hinglish_to_hindi(text)
            remaining_ascii = re.findall(r'[a-zA-Z]{3,}', hinglish_converted)
            if len(remaining_ascii) >= 2:
                final_translation = _translate_via_nmt(hinglish_converted, source_lang="hi", target_lang="hi")
            else:
                final_translation = hinglish_converted
        elif detected_lang == "Hinglish" and target_lang != "hi":
            hindi_pivot = transliterate_hinglish_to_hindi(text)
            final_translation = _translate_via_nmt(hindi_pivot, source_lang="Hindi", target_lang=target_lang)
        else:
            # English -> Hindi/Spanish/Tamil/etc. OR Hindi -> English/French/etc.
            final_translation = _translate_via_nmt(text, source_lang=detected_lang, target_lang=target_lang)

    return {
        "detectedLanguage": detected_lang,
        "confidence": conf,
        "isInstruction": is_inst,
        "understoodScript": understood_script,
        "targetLanguage": target_lang,
        "translatedText": final_translation
    }
