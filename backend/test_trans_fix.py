import re
import unicodedata

# 1. High-Frequency Multi-word Hinglish Phrase Mappings
PHRASE_MAPPINGS = [
    (r"\bhello\s+dosto[n]?\b", "नमस्ते दोस्तों"),
    (r"\bhello\s+everyone\b", "नमस्ते दोस्तों"),
    (r"\bkese\s+hai[n]?\s+a[a]?p\s+sab\b", "आप सब कैसे हैं"),
    (r"\bkaise\s+hai[n]?\s+a[a]?p\s+sab\b", "आप सब कैसे हैं"),
    (r"\ba[a]?p\s+sab\s+kese\s+hai[n]?\b", "आप सब कैसे हैं"),
    (r"\ba[a]?p\s+sab\s+kaise\s+hai[n]?\b", "आप सब कैसे हैं"),
    (r"\bumme?e?d\s+karta\s+h(oon|u|un)\b", "उम्मीद करता हूँ"),
    (r"\bumme?e?d\s+karti\s+h(oon|u|un)\b", "उम्मीद करती हूँ"),
    (r"\ba[c]?ch[h]?e\s+hi\s+honge\b", "अच्छे ही होंगे"),
    (r"\ba[c]?ch[h]?e\s+hoge\b", "अच्छे होंगे"),
    (r"\ba[c]?ch[h]?e\s+hongey\b", "अच्छे होंगे"),
    (r"\ba[a]?j\s+hum\b", "आज हम"),
    (r"\bbaat\s+karenge\b", "बात करेंगे"),
    (r"\bsamjhau[n]?ga\b", "समझाऊँगा"),
    (r"\bseekhne\s+wale\b", "सीखने वाले"),
    (r"\bkaise\s+kaam\s+karti\s+hai\b", "कैसे काम करती है"),
    (r"\bkese\s+kaam\s+karti\s+hai\b", "कैसे काम करती है"),
    (r"\bsimple\s+language\s+mein\b", "सरल भाषा में"),
    (r"\bwelcome\s+back\b", "स्वागत है"),
    (r"\bshuru\s+karte\s+hai[n]?\b", "शुरू करते हैं"),
    (r"\blets\s+begin\b", "चलिए शुरू करते हैं")
]

# 2. Comprehensive Word-level Dictionary
WORD_MAPPINGS = {
    "hello": "नमस्ते", "namaste": "नमस्ते", "namaskar": "नमस्कार", "pranam": "प्रणाम",
    "dost": "दोस्त", "dosto": "दोस्तों", "doston": "दोस्तों", "dostoon": "दोस्तों", "mitro": "मित्रों",
    "kese": "कैसे", "kaise": "कैसे", "kaisa": "कैसा", "kesa": "कैसा", "kaisi": "कैसी", "kesi": "कैसी",
    "hai": "है", "hain": "हैं", "hn": "हैं", "tha": "था", "the": "थे", "thi": "थी",
    "app": "आप", "aap": "आप", "ap": "आप", "aapko": "आपको", "apko": "आपको", "aapka": "आपका", "apka": "आपका",
    "aapki": "आपकी", "apki": "आपकी", "aapke": "आपके", "apke": "आपके", "tum": "तुम", "tumhe": "तुम्हें",
    "sab": "सब", "sb": "सब", "sabhi": "सभी", "sablog": "सब लोग", "sabka": "सबका", "sbka": "सबका",
    "ummed": "उम्मीद", "umeed": "उम्मीद", "ummeed": "उम्मीद", "asha": "आशा",
    "karta": "करता", "karti": "करती", "karte": "करते", "karenge": "करेंगे", "karein": "करें", "karo": "करो",
    "hoon": "हूँ", "hu": "हूँ", "hun": "हूँ", "h": "हैं",
    "achhe": "अच्छे", "acche": "अच्छे", "achha": "अच्छा", "accha": "अच्छा", "achhi": "अच्छी", "acchi": "अच्छी",
    "theek": "ठीक", "thik": "ठीक", "badiya": "बढ़िया", "badhiya": "बढ़िया",
    "hi": "ही", "bhi": "भी", "to": "तो", "toh": "तो",
    "honge": "होंगे", "hoge": "होंगे", "hongey": "होंगे", "hoga": "होगा", "hogi": "होगी",
    "aaj": "आज", "aj": "आज", "kal": "कल", "parso": "परसों",
    "hum": "हम", "hm": "हम", "main": "मैं", "mein": "में", "me": "में",
    "mera": "मेरा", "meri": "मेरी", "mere": "मेरे", "mujhe": "मुझे",
    "artificial": "आर्टिफिशियल", "intelligence": "इंटेलिजेंस", "ai": "एआई",
    "technology": "तकनीक", "interesting": "दिलचस्प", "important": "महत्वपूर्ण",
    "simple": "सरल", "language": "भाषा", "video": "वीडियो", "channel": "चैनल",
    "topic": "विषय", "start": "शुरू", "shuru": "शुरू", "future": "भविष्य",
    "aur": "और", "or": "और", "lekin": "लेकिन", "kyunki": "क्योंकि", "isliye": "इसलिए",
    "kya": "क्या", "kyu": "क्यों", "kyun": "क्यों", "kab": "कब", "kahan": "कहाँ", "kaun": "कौन",
    "ye": "यह", "yeh": "यह", "wo": "वह", "woh": "वह", "is": "इस", "us": "उस", "in": "इन", "un": "उन",
    "baat": "बात", "baare": "बारे", "kaam": "काम", "naam": "नाम",
    "bataunga": "बताऊँगा", "bataungi": "बताऊँगी", "batao": "बताओ", "bataiye": "बताइए",
    "samjhaunga": "समझाऊँगा", "samjhenge": "समझेंगे", "samjhane": "समझाने",
    "seekhne": "सीखने", "seekhenge": "सीखेंगे", "seekho": "सीखो",
    "chalo": "चलो", "chaliye": "चलिए", "aao": "आओ", "aaiye": "आइए",
    "like": "लाइक", "share": "शेयर", "subscribe": "सब्सक्राइब", "comment": "कमेंट",
    "dekhte": "देखते", "dekho": "देखो", "dekhna": "देखना", "bhai": "भाई", "bhaiya": "भैया"
}

# 3. Fallback Roman-to-Devanagari Phonetic Syllable Transliteration
CONSONANTS = {
    'k': 'क', 'kh': 'ख', 'g': 'ग', 'gh': 'घ',
    'ch': 'च', 'chh': 'छ', 'j': 'ज', 'jh': 'झ',
    't': 'ट', 'th': 'ठ', 'd': 'ड', 'dh': 'ढ',
    'n': 'न', 'p': 'प', 'ph': 'फ', 'f': 'फ', 'b': 'ब', 'bh': 'भ', 'm': 'म',
    'y': 'य', 'r': 'र', 'l': 'ल', 'v': 'व', 'w': 'व',
    'sh': 'श', 'shh': 'ष', 's': 'स', 'h': 'ह'
}

def transliterate_token_phonetic(word: str) -> str:
    """Translates arbitrary Roman words (like names, places, verbs) to Devanagari phonetically."""
    w = word.lower().strip()
    if not w:
        return ""
    if w in WORD_MAPPINGS:
        return WORD_MAPPINGS[w]

    # Handle common prefixes / suffixes
    res = []
    i = 0
    while i < len(w):
        # Match 3-char, 2-char, then 1-char
        matched = False
        for l in [3, 2, 1]:
            if i + l <= len(w):
                chunk = w[i:i+l]
                if chunk in CONSONANTS:
                    res.append(CONSONANTS[chunk])
                    i += l
                    matched = True
                    # Check next vowel
                    if i < len(w):
                        if w[i:i+2] in ['aa', 'ee', 'oo', 'ai', 'au']:
                            v = w[i:i+2]
                            v_map = {'aa': 'ा', 'ee': 'ी', 'oo': 'ू', 'ai': 'ै', 'au': 'ौ'}
                            res.append(v_map[v])
                            i += 2
                        elif w[i] in ['a', 'e', 'i', 'o', 'u']:
                            v = w[i]
                            v_map = {'a': 'ा', 'e': 'े', 'i': 'ि', 'o': 'ो', 'u': 'ु'}
                            if v != 'a' or i + 1 < len(w): # Don't always add aa matra for trailing 'a'
                                res.append(v_map[v])
                            i += 1
                    break
        if not matched:
            # Vowels at start
            if w[i:i+2] in ['aa', 'ee', 'oo', 'ai', 'au']:
                v_init = {'aa': 'आ', 'ee': 'ई', 'oo': 'ऊ', 'ai': 'ऐ', 'au': 'औ'}
                res.append(v_init[w[i:i+2]])
                i += 2
            elif w[i] in ['a', 'e', 'i', 'o', 'u']:
                v_init = {'a': 'अ', 'e': 'ए', 'i': 'इ', 'o': 'ओ', 'u': 'उ'}
                res.append(v_init[w[i]])
                i += 1
            else:
                res.append(w[i])
                i += 1

    return "".join(res)

def full_hinglish_to_hindi_translate(text: str) -> str:
    """End-to-end robust Hinglish to Hindi translator."""
    if not text.strip():
        return ""

    processed = text
    # 1. Apply multi-word phrase patterns
    for pat, rep in PHRASE_MAPPINGS:
        processed = re.sub(pat, rep, processed, flags=re.IGNORECASE)

    # 2. Tokenize and map remaining tokens
    lines = processed.split("\n")
    final_lines = []

    for line in lines:
        if not line.strip():
            final_lines.append("")
            continue

        tokens = re.findall(r"[\w']+|[.,!?;:।?]|\s+", line)
        out_tokens = []
        for token in tokens:
            t_strip = token.strip()
            t_lower = t_strip.lower()
            if not t_strip:
                out_tokens.append(token)
            elif token in [".", ",", "!", "?", ";", ":", "।"]:
                if token == ".":
                    out_tokens.append("।")
                else:
                    out_tokens.append(token)
            elif t_lower in WORD_MAPPINGS:
                out_tokens.append(WORD_MAPPINGS[t_lower])
            elif re.match(r'^[a-zA-Z]+$', t_strip):
                # Fallback phonetic transliteration for any unlisted word
                out_tokens.append(transliterate_token_phonetic(t_strip))
            else:
                out_tokens.append(token)

        final_lines.append("".join(out_tokens))

    result = "\n\n".join([l.strip() for l in final_lines if l.strip()])
    return result

# Test
test_sentence = "Hello doston kese hai app sab , ummed karta hoon achhe hi honge"
print("Input :", test_sentence)
print("Output:", full_hinglish_to_hindi_translate(test_sentence))
