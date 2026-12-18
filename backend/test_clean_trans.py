import re

# Comprehensive dictionary of Hinglish words and variants
HINGLISH_VOCAB = {
    # Greetings
    "hello": "नमस्ते", "namaste": "नमस्ते", "namaskar": "नमस्कार", "pranam": "प्रणाम", "hey": "हे", "hi": "नमस्ते",
    
    # People & Pronouns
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

    # Question words
    "kese": "कैसे", "kaise": "कैसे", "kaisa": "कैसा", "kesa": "कैसा", "kaisi": "कैसी", "kesi": "कैसी",
    "kya": "क्या", "kyu": "क्यों", "kyun": "क्यों", "kyon": "क्यों",
    "kab": "कब", "kahan": "कहाँ", "kaha": "कहाँ", "kidhar": "किधर", "kaun": "कौन", "kon": "कौन",

    # Verbs & States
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

    # Connectors & Prepositions
    "aur": "और", "or": "और", "and": "और",
    "lekin": "लेकिन", "parantu": "परन्तु", "magar": "मगर", "but": "लेकिन",
    "kyunki": "क्योंकि", "kyuki": "क्योंकि", "isliye": "इसलिए", "islye": "इसलिए", "so": "इसलिए",
    "par": "पर", "pe": "पे", "se": "से", "ko": "को", "ke": "के", "ki": "कि", "ka": "का",
    "hi": "ही", "bhi": "भी", "to": "तो", "toh": "तो",
    "ab": "अब", "abhi": "अभी", "tab": "तब", "tabhi": "तभी", "kabhi": "कभी", "jab": "जब", "jabki": "जबकि",
    "yahan": "यहाँ", "yaha": "यहाँ", "wahan": "वहाँ", "waha": "वहाँ",
    "bahut": "बहुत", "bhot": "बहुत", "bohot": "बहुत", "zyada": "ज़्यादा", "jyada": "ज़्यादा", "kam": "कम", "thoda": "थोड़ा",
    "sabse": "सबसे", "pehla": "पहला", "pehli": "पहली", "pehle": "पहले", "doosra": "दूसरा", "doosri": "दूसरी",
    "sirf": "सिर्फ", "matra": "मात्र", "only": "सिर्फ",

    # Speech / Action concepts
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
    "motivation": "प्रेरणा", "motivational": "प्रेरक", "success": "सफलता", "programming": "प्रोग्रामिंग", "coding": "कोडिंग"
}

def translate_hinglish_to_hindi(text: str) -> str:
    """Translates Hinglish into pure, natural Devanagari Hindi."""
    if not text or not text.strip():
        return ""

    lines = text.split("\n")
    processed_lines = []

    for line in lines:
        if not line.strip():
            processed_lines.append("")
            continue

        # Extract tokens including punctuation and whitespace
        tokens = re.findall(r"[a-zA-Z0-9']+|[.,!?;:।?]+|\s+", line)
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
            elif t_lower in HINGLISH_VOCAB:
                out_tokens.append(HINGLISH_VOCAB[t_lower])
            else:
                # If word not in dictionary, check if already Hindi or keep readable
                out_tokens.append(token)

        processed_line = "".join(out_tokens)
        
        # Post-processing: cleanup spaces before punctuation and ensure clean Devanagari flow
        processed_line = re.sub(r'\s+([,।?!;:])', r'\1', processed_line)
        processed_lines.append(processed_line.strip())

    return "\n\n".join([pl for pl in processed_lines if pl.strip()])

# Test with User's Exact sentence
user_test = "Hello doston kese hai app sab , ummed karta hoon achhe hi honge"
print("Original:", user_test)
res = translate_hinglish_to_hindi(user_test)
print("Hindi   :", res)
