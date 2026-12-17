import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
# Default to Gemini 2.5 Flash model ID
MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "models/gemini-2.5-flash")

if not API_KEY:
    print("API Key not found.")
else:
    try:
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel(model_name=MODEL_NAME)
        response = model.generate_content("Hello")
        if response.text:
            print("VALID")
        else:
            print("INVALID: Empty response")
    except Exception as e:
        msg = str(e)
        if "quota" in msg.lower() or "429" in msg:
            print("INVALID: Gemini API quota exceeded. Check billing/project quota or use a different model.")
            print(msg)
        else:
            print(f"INVALID: {msg}")
