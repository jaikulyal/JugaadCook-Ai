import streamlit as st
import re
import json
import hashlib
from streamlit_mic_recorder import mic_recorder
from gtts import gTTS
import tempfile

# ---------- Session State Init ----------
"""if "voice_text" not in st.session_state:
    st.session_state.voice_text = ""

if "auto_generate" not in st.session_state:
    st.session_state.auto_generate = False

if "last_audio_hash" not in st.session_state:
    st.session_state.last_audio_hash = None"""

# ---------- Utility ----------
def extract_json(text):
    try:
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if match:
            return json.loads(match.group())
    except:
        return None

def clean_text(text):
    return re.sub(r'<.*?>', '', str(text)).strip()

def speak_text(text, lang="en"):
    try:
        tts = gTTS(text=text, lang=lang)
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tts.save(tmp_file.name)
        return tmp_file.name
    except:
        return None


def run_recipe(client):

    if "voice_text" not in st.session_state:
        st.session_state.voice_text = ""

    if "auto_generate" not in st.session_state:
        st.session_state.auto_generate = False

    if "last_audio_hash" not in st.session_state:
        st.session_state.last_audio_hash = None
    st.title("🍳 JugaadCook 👨‍🍳 - Tumara AI Recipe Assistant")
    st.write("Cook smart with what you have!")

    # ---------- Voice + Text ----------
    st.markdown("### 🎤 Speak or Type Ingredients")

    audio = mic_recorder(
        start_prompt="🎙️ Start Recording",
        stop_prompt="⏹️ Stop",
        key="mic_main"
    )

    #ingredients = st.text_area("Or type ingredients:", key="text_input_main")

    ingredients = st.text_area(
        "Or type ingredients:",
        value=st.session_state.get("voice_text", ""),
        key="text_input_main"
    ) or ""
    def speech_to_text(audio):
        try:
            transcription = client.audio.transcriptions.create(
                file=("audio.wav", audio["bytes"]),
                model="whisper-large-v3"
            )
            return transcription.text
        except:
            st.warning("Voice not supported on this setup")
            return ""

    voice_text = ""

    if audio and "bytes" in audio:

        current_audio_hash = hashlib.md5(audio["bytes"]).hexdigest()
        # ✅ Only process NEW audio
        if current_audio_hash != st.session_state.last_audio_hash:
            st.session_state.last_audio_hash = current_audio_hash
            
            voice_text = speech_to_text(audio)
            
            if voice_text:
                st.session_state.voice_text = voice_text
                st.session_state.auto_generate = True   

                st.success(f"🎤 You said: {voice_text}")

                st.rerun() 
            
            
             # 🔥 trigger auto generation
            
    st.write("ING:", ingredients)
    st.write("VOICE:", st.session_state.voice_text)
    # ---------- Language ----------
    language = st.selectbox(
        "🌐 Choose Language",
        ["English", "Hindi", "Telugu"]
    )

    if language == "Hindi":
        tts_lang = "hi"
    elif language == "Telugu":
        tts_lang = "te"
    else:
        tts_lang = "en"

    if language == "Hindi":
        lang_instruction = "Generate the entire response in Hindi."
    elif language == "Telugu":
        lang_instruction = "Generate the entire response in Telugu."
    elif language == "English":
        lang_instruction = "Generate the entire response in English, Do not use Hindi or Hinglish."
    else:
        lang_instruction = "Generate the response in English only, Never use Hindi or Hinglish."

    # ---------- Button ----------
    generate = st.button(" Khana Banao! 🍽️ ", use_container_width=True)

    trigger = generate or st.session_state.auto_generate
    # 🔥 FIX: sync ingredients with voice input
    if st.session_state.voice_text:
        ingredients = st.session_state.voice_text

    if trigger:
        st.session_state.auto_generate = False
        if not ingredients or not ingredients.strip():
            st.warning("Please enter ingredients.")
            st.stop()
        #st.session_state.auto_generate = False

        with st.spinner("Cooking ideas... 👨‍🍳"):

            prompt = f"""
You are an expert AI Indian Chef.
{lang_instruction}
User Ingredients:
{ingredients}

Generate EXACTLY 3 recipes.

STRICT RULES:
- Return ONLY valid JSON
- No HTML tags
- No explanation
- Always return EXACTLY 3 recipes
- Keep keys in English, but values in selected language
- Every recipe MUST include ALL fields:
  title, level, time, complexity, taste, ingredients, steps

LEVEL DEFINITIONS:
- Level 1 → complexity: Easy, taste: Simple & Clean(Strict: user ingredients only)
- Level 2 → complexity: Moderate, taste: Balanced & Flavorful
- Level 3 → complexity: Hard, taste: Rich & Delicious
Note: You can add extra ingredients beyond user input, but keep the core user ingredients in every recipe.

FORMAT:
[
  {{
    "title": "",
    "level": "Level 1",
    "time": "",
    "complexity": "",
    "taste": "",
    "ingredients": {{
      "from_user": [],
      "additional": []
    }},
    "steps": []
  }},
  {{
    "title": "",
    "level": "Level 2",
    "time": "",
    "complexity": "",
    "taste": "",
    "ingredients": {{
      "from_user": [],
      "additional": []
    }},
    "steps": []
  }},
  {{
    "title": "",
    "level": "Level 3",
    "time": "",
    "complexity": "",
    "taste": "",
    "ingredients": {{
      "from_user": [],
      "additional": []
    }},
    "steps": []
  }}
]
"""

            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )

            result = response.choices[0].message.content

            recipes = extract_json(result)

            if not recipes:
                st.error("❌ Failed to parse recipes")
                st.code(result)
                st.stop()

            if len(recipes) != 3:
                st.warning("⚠️ Model did not return exactly 3 recipes")

            for recipe in recipes:

                with st.container():

                    st.markdown(f"### 🍽️ {clean_text(recipe.get('title'))}")
                    st.caption(f"{clean_text(recipe.get('level'))} • ⏱ {clean_text(recipe.get('time'))}")

                    # 🔊 Convert recipe to speech
                    recipe_text = f"""
                        {recipe.get('title')}.
                        Time: {recipe.get('time')}.
                        Complexity: {recipe.get('complexity')}.
                        Taste: {recipe.get('taste')}.

                    Ingredients: {', '.join(recipe.get('ingredients', {}).get('from_user', []))}.

                    Steps:
                    """

                    for i, step in enumerate(recipe.get("steps", []), 1):
                        recipe_text += f"{i}. {step}. "

                    audio_file = speak_text(recipe_text, lang=tts_lang)

                    if audio_file:
                            st.audio(audio_file)

                    complexity = recipe.get('complexity') or "Not specified"
                    taste = recipe.get('taste') or "Not specified"
                    time = recipe.get('time') or "Not specified"

                    st.markdown("**⚙ Complexity:** " + clean_text(complexity))
                    st.markdown("**😋 Taste:** " + clean_text(taste))

                    st.markdown("#### 🥕 Ingredients")
                    st.write(", ".join([clean_text(i) for i in recipe.get("ingredients", {}).get("from_user", [])]))

                    extra = recipe.get("ingredients", {}).get("additional", [])
                    if extra:
                        st.markdown("#### ➕ Extra")
                        st.write(", ".join([clean_text(i) for i in extra]))

                    st.markdown("#### 👨‍🍳 Steps")
                    for i, step in enumerate(recipe.get("steps", []), 1):
                        st.markdown(f"{i}. {clean_text(step)}")

                    st.markdown("---")