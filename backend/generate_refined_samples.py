import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.engines.voice_cloner import cloner_engine
from app.routers.voices import VOICE_PERSONAS

DATA_SAMPLES_DIR = Path(__file__).resolve().parent / "data" / "samples"
DATA_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_TEXTS = {
    # Indian Hindi
    "persona_dev": "एक गहरी साँस लीजिए और अपने मन को पूरी तरह शांत महसूस कीजिए। जीवन के इस खूबसूरत सफ़र में आपका स्वागत है।",
    "persona_meera": "अपने मन को शांत कीजिए और इस सुकून भरे पल का आनंद लीजिए। ज़िंदगी की हर बात में एक नया अहसास है।",
    "persona_sameer": "नमस्ते! आज की मुख्य बिजनेस रिपोर्ट में आपका स्वागत है। बाज़ार के ताज़ा आंकड़ों को विस्तार से समझते हैं।",
    "persona_priya": "नमस्कार! आज के मुख्य समाचार और तकनीकी विश्लेषण में आप सभी का स्वागत है। आइए जानते हैं आज की बड़ी खबरें।",
    "persona_aarav": "नमस्ते दोस्तों! आज हम एक बहुत ही दिलचस्प और नए विषय पर बात करेंगे। पूरा वीडियो ध्यान से देखें!",
    "persona_ananya": "हेलो एवरीवन! आपका बहुत-बहुत स्वागत है आज के इस बेहद ख़ास और दिलचस्प एपिसोड में।",
    "persona_rohan": "व्हाट्स अप दोस्तों! आज का वीडियो बहुत ही ज़बरदस्त होने वाला है, तो चलिए शुरू करते हैं बिना किसी देरी के!",
    "persona_diya": "नमस्ते! आज हम बड़ी आसानी से समझेंगे कि यह कॉन्सेप्ट कैसे काम करता है और आपके कैसे काम आ सकता है।",
    "persona_vikram": "इतिहास गवाह है कि बड़े बदलाव कभी आसान नहीं होते। आइए जानते हैं उस अनसुनी कहानी की पूरी सच्चाई।",
    "persona_kavya": "कहानियाँ सिर्फ़ शब्द नहीं होतीं, वो दिल का एक आईना होती हैं। आइए सुनते हैं एक प्यारी सी दास्तान।",
    "persona_rishi": "सच्ची शांति हमारे भीतर ही छिपी है। जब हम वर्तमान क्षण में जीते हैं, तो हर उलझन सुलझ जाती है।",
    "persona_pooja": "हाय फ्रेंड्स! उम्मीद है आप सब बहुत अच्छे होंगे। आज हम कुछ बहुत ही ख़ास बातों पर चर्चा करेंगे।",
    "persona_aditya": "नमस्कार! आज का दिन हमारे लिए एक नई शुरुआत लेकर आया है। चलिए जानते हैं इस नए विज़न की पूरी रूपरेखा।",
    "persona_tanvi": "शुभ दिन! आज के इस विशेष बुलेटिन में हम उन सभी प्रमुख पहलुओं की समीक्षा करेंगे जो आपके काम आ सकें।",
    "persona_ishaan": "हेलो दोस्तों! अगर आप भी अपने कंटेंट को नेक्स्ट लेवल ले जाना चाहते हैं, तो यह तरीका आपके बहुत काम आएगा।",
    "persona_sanjana": "याद रखिए, हर दिन एक नया अवसर होता है। खुद पर भरोसा रखिए और अपने सपनों की ओर कदम बढ़ाते रहिए।",
    "persona_veer": "हर बड़ी जीत की शुरुआत एक छोटे से साहस से होती है। आज अपने डर को पीछे छोड़िए और आगे बढ़िए!",
    "persona_tara": "चाँदनी रात में खामोशियाँ भी कुछ कहती हैं... आइए सुनते हैं दिल को छू जाने वाली एक प्यारी सी कविता।",
    "persona_karan": "नमस्ते और स्वागत है आज के पॉडकास्ट में। आज हम उन विचारों पर गहराई से बात करेंगे जो सच में मायने रखते हैं।",
    "persona_nisha": "Hello everyone! Get ready for vibrant, expressive storytelling that brings every character to life!",
    "persona_siddharth": "ब्रह्मांड के अनसुलझे रहस्यों को समझने की यह यात्रा हमें समय और विज्ञान की गहराइयों में ले जाती है।",
    "persona_shreya": "आइए आज एक नए विषय को बिल्कुल सरल और मज़ेदार अंदाज़ में सीखते हैं। आप तैयार हैं न?",
    "persona_pranav": "रात के सन्नाटे में, एक नन्हा तारा धीरे से मुस्कुराया और बोला, आज सब कुछ शांत और सुंदर है।",
    "persona_radhika": "प्राचीन कथाओं की यह मधुर धारा हमें हमारे संस्कारों और ज्ञान से जोड़ती है। सुनिए यह अनमोल कथा।",
    "persona_harsh": "ब्रेकिंग अपडेट! आपके शहर के सबसे बड़े शो में आपका स्वागत है, जुड़े रहिए हमारे साथ!",
    "persona_nandini": "सुप्रभात! आज की इस लीडरशिप समिट में हम भविष्य के नवाचार और रणनीति पर चर्चा करेंगे।",

    # Indian English
    "persona_kabir": "Good morning and welcome. In today's strategic review, we will explore key innovation benchmarks.",
    "persona_neha": "Get ready to experience the ultimate audio revolution with VoiceForge AI!",
    "persona_arjun": "Hey everyone! In this walkthrough, I will guide you through all the essential features.",
    "persona_vivek": "Across centuries of human curiosity, one question has driven every great discovery.",
    "persona_meenakshi": "Welcome to today's story. Settle in and listen as every scene unfolds naturally around you.",

    # Global & Multilingual HD
    "persona_atlas": "Hey there! Ready to turn your words into lifelike human speech? Let's dive right in together.",
    "persona_nova": "Hello! I can narrate your stories across Hindi, English, and global languages with effortless warmth.",
    "persona_orion": "In a world of boundless curiosity, discovery begins when we listen closely to the universe.",
    "persona_luna": "Welcome to this interactive guide. Follow along gently as we explore every detail together.",
    "persona_marcus": "Once upon a time, beneath a quiet sky, a single spark changed everything forever.",
    "persona_serena": "Close your eyes and listen closely... sometimes the softest voice tells the most powerful story.",
    "persona_liam": "G'day everyone! Welcome back to the show — today we've got something genuinely exciting to unpack.",
    "persona_elena": "She looked up at the night sky and whispered softly... what a beautiful star.",
    "persona_dante": "In the shadows of a forgotten world, only one voice dared to speak the truth.",
    "persona_leo": "What's going on everyone! We just unlocked next-level studio audio right on your computer!",
    "persona_maya": "Take a slow breath and know that you are exactly where you need to be right now.",
    "persona_julian": "Good evening, and welcome to chapter one. Allow me to guide you through this timeless tale.",
    "persona_clara": "High above the northern forests, winter brings a silence that speaks louder than words.",
    "persona_ethan": "He stood at the edge of the cliff, heart racing, knowing there was no turning back now.",
    "persona_aria": "Welcome to tonight's special report, bringing you clarity, insight, and studio precision.",
    "persona_chloe": "Underneath the lantern light, every page of this storybook comes wonderfully alive.",
    "persona_noah": "Let's break down the core architecture step by step so every concept clicks immediately.",
    "persona_grace": "Rest your eyes now... the stars are shining gently, and tomorrow holds new light.",
    "persona_victor": "Live from studio one, bringing you nonstop energy, sharp commentary, and headline moments!",
    "persona_harper": "Hey guys! Welcome back to the channel — let's jump straight into today's creative session!",

    # Kokoro-82M Offline Studio Voices
    "persona_kokoro_heart": "Close your eyes and breathe... sometimes the softest story carries the brightest light.",
    "persona_kokoro_bella": "Underneath a velvet sky, the little star whispered softly into the quiet night.",
    "persona_kokoro_michael": "Once upon a time, in a quiet little town, one small decision changed everything.",
    "persona_kokoro_fenrir": "In the silence before the storm, only the bravest voices dare to rise.",
    "persona_kokoro_george": "Good evening, and welcome to chapter one. Allow me to guide you through this timeless tale.",
    "persona_kokoro_emma": "Through golden autumn leaves, the winding path led straight to the forgotten library.",
    "persona_kokoro_asha": "एक छोटे से गाँव में एक नन्ही चिड़िया रहती थी। उसका सपना था कि वह आसमान में सबसे ऊँचा उड़े।",
    "persona_kokoro_arnav": "सफलता एक दिन में नहीं मिलती, लेकिन हर दिन की छोटी कोशिश हमें अपने सपने के करीब ले जाती है।",
}


async def generate_all_samples():
    print(f"Generating studio samples for {len(VOICE_PERSONAS)} personas...")
    sem = asyncio.Semaphore(5)

    async def gen_one(idx: int, p: dict):
        pid = p["id"]
        out_mp3 = DATA_SAMPLES_DIR / f"{pid}.mp3"
        out_wav = DATA_SAMPLES_DIR / f"tmp_{pid}.wav"
        txt = SAMPLE_TEXTS.get(pid, "Hello! Welcome to VoiceForge AI Studio.")
        lang = "hi" if p.get("category") == "indian" and "English" not in p.get("accent", "") else "en"
        style_val = p.get("style", "conversational").lower()
        async with sem:
            try:
                await cloner_engine.generate_segment(
                    text=txt,
                    voice_profile={"id": pid},
                    language=lang,
                    speed=1.0,
                    pitch=1.0,
                    emotion="warm",
                    style=style_val,
                    output_path=str(out_wav),
                    voice_id=pid,
                    emotion_intensity=0.7,
                    naturalness=0.85,
                    is_whisper=("whisper" in style_val)
                )
                from app.engines.audio_processor import convert_to_mp3
                convert_to_mp3(str(out_wav), str(out_mp3))
                if out_wav.exists():
                    out_wav.unlink()
                print(f"[{idx+1}/{len(VOICE_PERSONAS)}] ✓ {pid}")
            except Exception as e:
                print(f"[{idx+1}/{len(VOICE_PERSONAS)}] ✗ {pid}: {e}")

    await asyncio.gather(*[gen_one(i, p) for i, p in enumerate(VOICE_PERSONAS)])
    print("Done generating all 51 persona samples!")


if __name__ == "__main__":
    asyncio.run(generate_all_samples())
