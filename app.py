import streamlit as st
from PIL import Image
import os
import base64

# Import internal modules
from database import init_db, save_patient_record, get_all_patients, get_patient_by_id
from ai_engine import get_medical_analysis, init_chat_session, send_chat_message
from pdf_generator import generate_medical_report
from translations import UI_TEXT

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="MedAssist AI",
    page_icon="⚕️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- LOAD CSS ---
def load_css():
    try:
        with open("assets/style.css") as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except FileNotFoundError:
        pass

load_css()

# --- INITIALIZE DATABASE ---
init_db()

# --- SESSION STATE INITIALIZATION ---
if "lang" not in st.session_state:
    st.session_state.lang = "en"
if "chat_session" not in st.session_state:
    st.session_state.chat_session = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "current_patient_data" not in st.session_state:
    st.session_state.current_patient_data = None

# Helper function to get text based on language
def t(key):
    return UI_TEXT[st.session_state.lang].get(key, key)

# --- SIDEBAR & NAVIGATION ---
with st.sidebar:
    st.title(f"⚕️ {t('sidebar_title')}")
    
    # Language Selection
    lang_option = st.radio(t('language_select'), ["English", "తెలుగు (Telugu)"], index=0 if st.session_state.lang == "en" else 1)
    if "English" in lang_option:
        new_lang = "en"
    else:
        new_lang = "te"
        
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        # Re-initialize chat if language changes
        st.session_state.chat_session = init_chat_session(language=new_lang)
        st.session_state.chat_history = []
        st.rerun()

    st.markdown("---")
    
    # Navigation
    menu = [t('home'), t('patient_eval'), t('patient_history'), t('chat_assist'), t('about')]
    choice = st.radio("Menu", menu, label_visibility="collapsed")
    
    st.markdown("---")
    st.markdown(f'<div class="disclaimer">{t("disclaimer")}</div>', unsafe_allow_html=True)

# --- MAIN CONTENT AREA ---

if choice == t('home'):
    st.title(t('app_title'))
    st.markdown(f"### {t('about_text')}")
    
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="med-card">
            <h3>📋 Smart Form</h3>
            <p>Input patient details and medical history for comprehensive analysis.</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown("""
        <div class="med-card">
            <h3>🖼️ Image Analysis</h3>
            <p>Upload X-rays or reports. Powered by Gemini Vision.</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown("""
        <div class="med-card">
            <h3>💬 Follow-up Chat</h3>
            <p>Ask our AI assistant about medicines, recovery, and more.</p>
        </div>
        """, unsafe_allow_html=True)

elif choice == t('patient_eval'):
    st.title(t('patient_eval'))
    
    # Using tabs for form vs image upload
    tab1, tab2 = st.tabs(["📝 " + t('patient_info_title'), "🖼️ " + t('upload_image_title')])
    
    patient_data = {}
    uploaded_image = None
    
    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            patient_data['patient_name'] = st.text_input(t('patient_name'))
            patient_data['age'] = st.text_input(t('age'))
            patient_data['gender'] = st.selectbox(t('gender'), t('gender_options'))
        with col2:
            patient_data['symptoms'] = st.text_area(t('symptoms'), height=100)
            
        patient_data['medical_history'] = st.text_area(t('medical_history'))
        patient_data['vital_signs'] = st.text_input(t('vital_signs'))
        
    with tab2:
        st.info(t('upload_image_help'))
        
        # Privacy notice for uploaded medical data
        st.markdown('''
            <div class="privacy-notice">
                🔒 <strong>Privacy Notice for Uploaded Medical Data:</strong><br>
                Images and reports uploaded here are processed securely for immediate analysis and are <strong>not</strong> stored permanently or used to train public AI models. Please ensure any Personally Identifiable Information (PII) is removed before uploading.
            </div>
        ''', unsafe_allow_html=True)
        
        uploaded_file = st.file_uploader("Upload Image", label_visibility="collapsed", type=['jpg', 'jpeg', 'png'])
        if uploaded_file is not None:
            uploaded_image = Image.open(uploaded_file)
            st.image(uploaded_image, caption='Uploaded Image', use_column_width=True)
            
    # Analysis Button
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button(t('analyze_btn'), type="primary", use_container_width=True):
        if not patient_data['patient_name'] or not patient_data['age'] or not patient_data['symptoms']:
            st.warning(t('warning_empty_fields'))
        else:
            with st.spinner('Analyzing using Gemini 2.5 Flash...'):
                # Call AI Engine
                result = get_medical_analysis(patient_data, uploaded_image, language=st.session_state.lang)
                
                if "error" in result:
                    st.error(result["error"])
                else:
                    st.session_state.analysis_result = result
                    st.session_state.current_patient_data = patient_data
                    
                    # Save to database
                    record_id = save_patient_record(patient_data, result)
                    st.success(f"Analysis complete. Record saved (ID: {record_id})")

    # Display Results if available
    if st.session_state.analysis_result:
        res = st.session_state.analysis_result
        st.markdown("---")
        st.subheader(t('results_title'))
        
        # Severity Meter
        severity = res.get('severity', 'Unknown').upper()
        if severity == 'HIGH':
            st.markdown(f'<div class="alert-high">🚨 Severity: {severity}</div>', unsafe_allow_html=True)
            progress = 90
        elif severity == 'MEDIUM':
            st.markdown(f'<div class="alert-medium">⚠️ Severity: {severity}</div>', unsafe_allow_html=True)
            progress = 50
        else:
            st.markdown(f'<div class="alert-low">✅ Severity: {severity}</div>', unsafe_allow_html=True)
            progress = 20
            
        st.progress(progress)
        
        # Emergency Warning
        emergency = res.get('emergency', '')
        if emergency and emergency.lower() not in ['none', 'n/a', '']:
            st.error(f"**EMERGENCY WARNING:** {emergency}")
            
        # Result Cards
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            <div class="med-card">
                <h3>🔍 Possible Condition</h3>
                <p>{res.get('condition', 'N/A')}</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="med-card">
                <h3>🛡️ Precautions</h3>
                <p>{res.get('precautions', 'N/A')}</p>
            </div>
            """, unsafe_allow_html=True)
            
        with col2:
            st.markdown(f"""
            <div class="med-card">
                <h3>👨‍⚕️ Recommended Specialist</h3>
                <p>{res.get('specialist', 'N/A')}</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="med-card">
                <h3>🧪 Suggested Tests</h3>
                <p>{res.get('tests', 'N/A')}</p>
            </div>
            """, unsafe_allow_html=True)

        # PDF Download
        pdf_path = generate_medical_report(st.session_state.current_patient_data, res)
        with open(pdf_path, "rb") as pdf_file:
            st.download_button(
                label=f"📄 {t('download_pdf')}",
                data=pdf_file,
                file_name=pdf_path.split("/")[-1],
                mime="application/pdf",
                use_container_width=True
            )

elif choice == t('patient_history'):
    st.title(t('history_title'))
    
    if st.button(f"🔄 {t('refresh_btn')}"):
        st.rerun()
        
    records = get_all_patients()
    
    if not records:
        st.info(t('no_history'))
    else:
        for r in records:
            with st.expander(f"{r['patient_name']} - {r['created_at']} (Severity: {r['severity']})"):
                st.write(f"**Age/Gender:** {r['age']} / {r['gender']}")
                st.write(f"**Symptoms:** {r['symptoms']}")
                st.write(f"**Diagnosis:** {r['ai_diagnosis']}")
                st.write(f"**Precautions:** {r['precautions']}")

elif choice == t('chat_assist'):
    st.title(f"💬 {t('chat_title')}")
    st.markdown("<p style='color:#666;'>Engage in a text-based symptom conversation with our AI. Responses are bounded by safety guidelines.</p>", unsafe_allow_html=True)
    st.markdown("---")
    
    if st.session_state.chat_session is None:
        st.session_state.chat_session = init_chat_session(language=st.session_state.lang)
        
    if st.session_state.chat_session is None:
        st.error("API Key not configured properly. Cannot start chat.")
    else:
        # Display chat history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                
        # Chat input
        user_input = st.chat_input(t('chat_placeholder'))
        
        if user_input:
            # Display user msg
            with st.chat_message("user"):
                st.markdown(user_input)
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            
            # Get response
            with st.chat_message("assistant"):
                with st.spinner("Typing..."):
                    response = send_chat_message(st.session_state.chat_session, user_input)
                    st.markdown(response)
            st.session_state.chat_history.append({"role": "assistant", "content": response})

elif choice == t('about'):
    st.title(t('about'))
    st.markdown(f"### {t('app_title')}")
    st.markdown(f"{t('about_text')}")
    st.markdown("#### Technologies Used:")
    st.markdown("- Python & Streamlit\n- Google Gemini 2.5 Flash API\n- SQLite Database\n- FPDF for Reports")
    st.info("Developed as a professional healthcare support tool.")

