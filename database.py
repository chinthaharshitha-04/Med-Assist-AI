import sqlite3
import os
from datetime import datetime

DB_FILE = 'medassist.db'

def init_db():
    """Initializes the database and creates the patients table if it doesn't exist."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Create table for patient records
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            age TEXT NOT NULL,
            gender TEXT,
            symptoms TEXT NOT NULL,
            medical_history TEXT,
            vital_signs TEXT,
            ai_diagnosis TEXT,
            severity TEXT,
            precautions TEXT,
            recommended_specialist TEXT,
            tests_suggested TEXT,
            emergency_warning TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_patient_record(patient_data, ai_response):
    """Saves a new patient record along with AI analysis results."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute('''
        INSERT INTO patient_records (
            patient_name, age, gender, symptoms, medical_history, vital_signs,
            ai_diagnosis, severity, precautions, recommended_specialist, tests_suggested, emergency_warning, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        patient_data.get('patient_name', ''),
        patient_data.get('age', ''),
        patient_data.get('gender', ''),
        patient_data.get('symptoms', ''),
        patient_data.get('medical_history', ''),
        patient_data.get('vital_signs', ''),
        ai_response.get('condition', ''),
        ai_response.get('severity', ''),
        ai_response.get('precautions', ''),
        ai_response.get('specialist', ''),
        ai_response.get('tests', ''),
        ai_response.get('emergency', ''),
        current_time
    ))
    
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return record_id

def get_all_patients():
    """Retrieves all patient records from the database, ordered by creation date."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM patient_records ORDER BY created_at DESC')
    rows = cursor.fetchall()
    conn.close()
    
    # Convert sqlite3.Row objects to dictionaries for easier handling
    return [dict(row) for row in rows]

def get_patient_by_id(record_id):
    """Retrieves a specific patient record by its ID."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM patient_records WHERE id = ?', (record_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None
