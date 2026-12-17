import os
import google.generativeai as genai
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

# Configure Gemini API
API_KEY = os.getenv("GEMINI_API_KEY")
# Default to Gemini 2.5 Flash model if not specified in environment
MODEL_NAME = os.getenv("GEMINI_MODEL_NAME", "models/gemini-2.5-flash")
if API_KEY:
    genai.configure(api_key=API_KEY)


def _normalize_response_text(response):
    response_text = response.text
    if response_text.startswith("```json"):
        response_text = response_text[7:]
    if response_text.endswith("```"):
        response_text = response_text[:-3]
    return response_text.strip()


def get_medical_analysis(patient_data, image_file=None, language="en"):
    """
    Sends patient data (and optionally an image) to Gemini API for analysis.
    Returns a dictionary containing the structured analysis.
    """
    if not API_KEY:
        return {"error": "API Key not found. Please check your .env file."}

    # Prepare the model
    model = genai.GenerativeModel(model_name=MODEL_NAME)
    
    # Construct the prompt
    lang_instruction = "Respond in English." if language == "en" else "Respond in Telugu."
    
    prompt = f"""
    You are an expert AI Medical Assistant. Analyze the following patient information and provide a structured preliminary medical assessment.
    {lang_instruction}
    
    IMPORTANT SAFETY GUIDELINES:
    - Provide patient-friendly explanations in simple, easy-to-understand language.
    - Prioritize patient safety. Handle uncertainty gracefully by stating when you do not know.
    - Emphasize that your analysis is for educational purposes and not a substitute for a qualified doctor.
    - If there are emergency red flags, clearly detect and highlight them.
    
    Patient Information:
    - Name: {patient_data.get('patient_name', 'N/A')}
    - Age: {patient_data.get('age', 'N/A')}
    - Gender: {patient_data.get('gender', 'N/A')}
    - Symptoms: {patient_data.get('symptoms', 'N/A')}
    - Medical History: {patient_data.get('medical_history', 'N/A')}
    - Vital Signs: {patient_data.get('vital_signs', 'N/A')}
    
    Provide your response in a strict JSON format with the following keys:
    "condition": "Possible medical condition(s) explained in simple language",
    "severity": "Low, Medium, or High",
    "precautions": "Suggested precautions or immediate safe steps",
    "specialist": "Recommended specialist doctor (e.g., Cardiologist, Dermatologist)",
    "tests": "Suggested medical tests or scans",
    "emergency": "Any emergency warning/red-flag detection if symptoms appear dangerous. Otherwise 'None'."
    
    Ensure the output is valid JSON and nothing else.
    """
    
    contents = [prompt]
    
    if image_file:
        contents.append(image_file)
        
    try:
        response = model.generate_content(contents)
        response_text = _normalize_response_text(response)
        result = json.loads(response_text)
        return result
    except Exception as e:
        error_msg = str(e)
        if "quota" in error_msg.lower() or "429" in error_msg:
            return {
                "error": "Gemini API quota exceeded. Please check your Google Cloud project quota or billing settings, or try a different Gemini model.",
                "details": error_msg,
            }
        return {"error": f"Failed to generate analysis: {error_msg}"}

def init_chat_session(language="en"):
    """
    Initializes a chat session with the Gemini model for follow-up questions.
    """
    if not API_KEY:
        return None
        
    model = genai.GenerativeModel(model_name=MODEL_NAME)
    lang_instruction = "Respond in English." if language == "en" else "Respond in Telugu."
    
    chat = model.start_chat(history=[
        {"role": "user", "parts": [f"You are a helpful and responsible AI Medical Assistant. You will engage in a text-based symptom conversation with safe response boundaries. Provide patient-friendly explanations in simple language. Prioritize patient safety, handle uncertainty by admitting if you do not know, and detect any emergency red-flags. Always remind the user you are not a substitute for a qualified doctor. {lang_instruction}"]},
        {"role": "model", "parts": ["Understood. I am ready to assist you safely with simple, patient-friendly explanations."]}
    ])
    return chat

def send_chat_message(chat_session, message):
    """
    Sends a message to the active chat session.
    """
    if not chat_session:
        return "Chat session not initialized. Please check API Key."
        
    try:
        response = chat_session.send_message(message)
        return response.text
    except Exception as e:
        return f"Error communicating with AI: {str(e)}"
