"""
ai_assistant.py — Google Gemini AI integration for healthcare application.

Provides:
  - configure_gemini()              : initialise and return() Gemini model
  - chat_with_patient_context()     : multi-turn chat with patient history injected
  - analyze_symptoms()              : structured symptom analysis
  - book_appointment_ai()           : AI-powered appointment booking assistance
"""
import os
import google.generativeai as genai
import streamlit as st
import database as db
import os
from typing import List, Dict

# Change to "gemini-2.0-flash" if you want the newer model (also free-tier)
GEMINI_MODEL = "gemini-2.5-flash"

SYSTEM_PROMPT = """You are a compassionate and knowledgeable AI medical assistant \
integrated into a patient healthcare portal.

Your responsibilities:
- Help patients understand their diagnoses, medications, and health conditions.
- Answer health and wellness questions clearly and empathetically.
- Provide general medical information and education.
- Guide patients on when to seek professional care.

Important rules:
- You provide GENERAL HEALTH INFORMATION only — NOT medical advice or diagnoses.
- Always recommend consulting a licensed healthcare provider for treatment decisions.
- When referencing the patient's records, be accurate and specific.
- Be concise, warm, and avoid unnecessary jargon.
- If symptoms sound severe or life-threatening, strongly advise emergency care.
"""


# ── Setup ──────────────────────────────────────────────────────────────────────

def configure_gemini():
    """Read API key from environment, configure Gemini, and return the model."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY not found.\n"
            "1. Create a free key at https://aistudio.google.com/app/apikey\n"
            "2. Add it to a .env file:  GEMINI_API_KEY=your_key_here"
        )
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=SYSTEM_PROMPT,
    )


# ── Helpers ────────────────────────────────────────────────────────────────────

def _build_patient_context(patient_id: int) -> str:
    """Build a compact plain-text summary of the patient's medical record."""
    patient   = db.get_patient(patient_id)
    diagnoses = db.get_patient_diagnoses(patient_id)

    if not patient:
        return "No patient record found."

    n = len(diagnoses)
    lines = [
        "=== PATIENT MEDICAL RECORD ===",
        f"Name       : {patient['name']}",
        f"Age/Gender : {patient['age']} years old, {patient['gender']}",
        f"Blood Type : {patient['blood_type']}",
        f"Allergies  : {patient['allergies']}",
        "",
        f"=== DIAGNOSIS HISTORY ({n} record{'s' if n != 1 else ''}) ===",
    ]

    if diagnoses:
        for d in diagnoses:
            lines += [
                f"  Date     : {d['date']}",
                f"  Condition: {d['diagnosis']}",
                f"  Doctor   : {d['doctor_name']}",
                f"  Meds     : {d['medications'] or 'None prescribed'}",
                f"  Notes    : {d['notes'] or 'None'}",
                "  " + "-" * 40,
            ]
    else:
        lines.append("  No diagnoses on record.")

    return "\n".join(lines)


# ── AI Functions ───────────────────────────────────────────────────────────────

def chat_with_patient_context(patient_id: int, question: str,
                               model, prev_messages: list) -> str:
    """
    Send a question to Gemini with the patient's full medical context.

    prev_messages  – list of {"role": "user"|"assistant", "content": "..."} 
                     representing turns BEFORE the current question.
    """
    ctx = _build_patient_context(patient_id)

    # Convert previous turns into Gemini's history format
    gemini_history = [
        {
            "role": "user" if m["role"] == "user" else "model",
            "parts": [m["content"]],
        }
        for m in prev_messages
    ]

    chat = model.start_chat(history=gemini_history)

    # Inject patient context with every new message so it's always fresh
    prompt = (
        f"[Patient Medical Context — use this to personalise your answer]\n"
        f"{ctx}\n\n"
        f"[Patient's Question]\n{question}"
    )
    return chat.send_message(prompt).text


def analyze_symptoms(symptoms: str, model, patient_id: int = None) -> str:
    """
    Analyse reported symptoms and return a structured, readable assessment.
    If a patient is selected their profile is included for personalised results.
    """
    patient_context = ""
    if patient_id:
        patient   = db.get_patient(patient_id)
        diagnoses = db.get_patient_diagnoses(patient_id)
        if patient:
            existing = (
                ", ".join(d["diagnosis"] for d in diagnoses)
                if diagnoses else "none recorded"
            )
            patient_context = (
                f"\nPatient Profile: {patient['age']}-year-old {patient['gender']}, "
                f"Blood type: {patient['blood_type']}, Allergies: {patient['allergies']}\n"
                f"Existing conditions: {existing}\n"
            )

    prompt = f"""A patient has reported the following symptoms:

Symptoms: {symptoms}
{patient_context}
Please provide a structured response with these sections:

## 🔎 Possible Conditions
List 3–5 possible conditions ranked from most to least likely.
For each, give a one-sentence explanation of why it fits these symptoms.

## 🚨 Warning Signs — Seek Emergency Care If…
List specific red-flag symptoms requiring immediate emergency attention.

## 💊 General Self-Care Tips
Safe, practical home-care suggestions for symptom relief.

## 📋 Recommended Next Steps
Clear guidance on the appropriate level of care (self-care / GP / urgent care / ER).

---
End with a brief disclaimer reminding the patient this is not a diagnosis \
and they should consult a qualified healthcare professional.
"""
    return model.generate_content(prompt).text


def book_appointment_ai(patient_id: int, doctor_name: str, specialty: str,
                      date: str, time: str, duration: int, 
                      reason: str, notes: str, model) -> str:
    """
    AI-powered appointment booking that provides intelligent suggestions
    and books the appointment with AI assistance.
    """
    patient = db.get_patient(patient_id)
    diagnoses = db.get_patient_diagnoses(patient_id)
    
    # Build patient context
    existing_conditions = ", ".join(d["diagnosis"] for d in diagnoses) if diagnoses else "none"
    
    prompt = f"""You are an AI healthcare assistant helping to book an appointment. 

PATIENT PROFILE:
- Name: {patient['name']}
- Age: {patient['age']} years old
- Gender: {patient['gender']}
- Blood Type: {patient['blood_type']}
- Allergies: {patient['allergies']}
- Existing Conditions: {existing_conditions}

APPOINTMENT DETAILS:
- Doctor: {doctor_name} ({specialty})
- Date: {date}
- Time: {time}
- Duration: {duration} minutes
- Reason: {reason}
- Notes: {notes}

Please provide:
1. A confirmation that this appointment is appropriate for the patient's needs
2. Any preparation needed based on their medical history
3. Suggestions for questions to ask the doctor
4. Any timing considerations based on the reason and specialty
5. A brief summary of the appointment

Keep it concise and practical. End with a reminder that this is AI assistance 
and they should follow up with the healthcare provider directly if needed.
"""
    
    # First get AI recommendations
    ai_response = model.generate_content(prompt).text
    
    # Book the appointment
    db.add_appointment(
        patient_id, doctor_name, specialty, date, time, duration, reason, notes
    )
    
    return ai_response


def analyze_medical_report(report_text: str, patient_id: int, model) -> dict:
    """
    AI-powered medical report analysis that creates a comprehensive summary
    with key findings, medication schedules, medical term definitions, and follow-up actions.
    """
    patient = db.get_patient(patient_id)
    diagnoses = db.get_patient_diagnoses(patient_id)
    
    # Build patient context
    existing_conditions = ", ".join(d["diagnosis"] for d in diagnoses) if diagnoses else "none"
    
    prompt = f"""You are an AI medical assistant analyzing a medical report for a patient.

PATIENT CONTEXT:
- Name: {patient['name']}
- Age: {patient['age']} years old
- Gender: {patient['gender']}
- Blood Type: {patient['blood_type']}
- Allergies: {patient['allergies']}
- Existing Conditions: {existing_conditions}

MEDICAL REPORT TEXT:
{report_text}

Please analyze this medical report and provide the following structured information:

## 📋 EXECUTIVE SUMMARY
A brief, easy-to-understand summary (2-3 sentences) of the most important findings.

## 🔍 KEY FINDINGS
List the most important medical findings in bullet points, ranked by importance.
Include any abnormal values, diagnoses, or significant observations.

## 💊 MEDICATION INFORMATION
Extract all medications mentioned with:
- Medication name
- Dosage
- Frequency/timing
- Duration
- Special instructions

## 📚 MEDICAL TERMS DEFINED
List medical terms found in the report with simple, patient-friendly definitions.
Focus on technical terms that patients might not understand.

## 📅 FOLLOW-UP ACTIONS
Clear action items for the patient including:
- When to take medications
- When to schedule follow-up appointments
- Lifestyle changes recommended
- When to seek immediate care

## ⚠️ IMPORTANT WARNINGS
Any red flags, side effects to watch for, or symptoms requiring immediate attention.

Format your response clearly with the exact section headers shown above. 
Be thorough but keep explanations simple and actionable for the patient.
"""
    
    response = model.generate_content(prompt).text
    
    # Parse the structured response
    sections = {
        'ai_summary': '',
        'key_findings': '',
        'medications': '',
        'medical_terms': '',
        'follow_up': ''
    }
    
    # Extract each section
    current_section = None
    lines = response.split('\n')
    
    for line in lines:
        line = line.strip()
        if line.startswith('## 📋 EXECUTIVE SUMMARY'):
            current_section = 'ai_summary'
        elif line.startswith('## 🔍 KEY FINDINGS'):
            current_section = 'key_findings'
        elif line.startswith('## 💊 MEDICATION INFORMATION'):
            current_section = 'medications'
        elif line.startswith('## 📚 MEDICAL TERMS DEFINED'):
            current_section = 'medical_terms'
        elif line.startswith('## 📅 FOLLOW-UP ACTIONS'):
            current_section = 'follow_up'
        elif line.startswith('## ⚠️ IMPORTANT WARNINGS'):
            # Add warnings to follow-up section
            current_section = 'follow_up'
        elif line and current_section and not line.startswith('##'):
            # Add content to current section
            if sections[current_section]:
                sections[current_section] += '\n' + line
            else:
                sections[current_section] = line
    
    return sections


def classify_emergency_severity(incident_type: str, description: str, patient_count: int, 
                           injuries: str, model) -> dict:
    """
    AI-powered emergency severity classification to prioritize incidents.
    """
    prompt = f"""You are an AI emergency dispatch assistant classifying the severity of a medical emergency.

INCIDENT DETAILS:
- Type: {incident_type}
- Description: {description}
- Patient Count: {patient_count}
- Injuries: {injuries}

Please classify this emergency and provide:

## SEVERITY LEVEL
Choose one: CRITICAL, URGENT, HIGH, MEDIUM, LOW

## SEVERITY SCORE (1-10)
Rate the severity: 1 (minor) to 10 (life-threatening)

## PRIORITY REASONING
Explain why you chose this severity level based on:
- Type of incident
- Number of patients
- Description of injuries
- Potential for deterioration

## RESOURCE REQUIREMENTS
Estimate needed resources:
- Number of ambulances needed
- Type of ambulance (basic, advanced, critical care)
- Hospital requirements (ER, trauma center, ICU)

## RESPONSE TIME TARGET
Recommended maximum response time in minutes.

Format your response clearly with the exact headers shown above.
Be conservative in severity assessment - prioritize patient safety.
"""
    
    response = model.generate_content(prompt).text
    
    # Parse the response
    result = {
        'severity': 'MEDIUM',
        'severity_score': 5,
        'reasoning': '',
        'resources_needed': '',
        'response_time_target': 15
    }
    
    lines = response.split('\n')
    current_section = None
    
    for line in lines:
        line = line.strip()
        if line.startswith('## SEVERITY LEVEL'):
            current_section = 'severity'
        elif line.startswith('## SEVERITY SCORE'):
            current_section = 'severity_score'
        elif line.startswith('## PRIORITY REASONING'):
            current_section = 'reasoning'
        elif line.startswith('## RESOURCE REQUIREMENTS'):
            current_section = 'resources_needed'
        elif line.startswith('## RESPONSE TIME TARGET'):
            current_section = 'response_time_target'
        elif line and current_section and not line.startswith('##'):
            if current_section == 'severity_score':
                try:
                    result['severity_score'] = int(line.split()[0])
                except:
                    pass
            elif current_section == 'response_time_target':
                try:
                    result['response_time_target'] = int(line.split()[0])
                except:
                    pass
            elif current_section in result:
                result[current_section] += ' ' + line if result[current_section] else line
    
    return result


def find_best_ambulance_dispatch(incident_lat: float, incident_lng: float, 
                             severity: str, patient_count: int, 
                             resources_needed: str) -> dict:
    """
    Intelligent ambulance dispatch algorithm that finds the optimal ambulance.
    """
    available_ambulances = db.get_available_ambulances()
    hospitals = db.get_all_hospitals()
    
    if not available_ambulances:
        return {'success': False, 'message': 'No ambulances available'}
    
    # Calculate distances and scores for each ambulance
    best_ambulance = None
    best_hospital = None
    best_score = -1
    
    for ambulance in available_ambulances:
        # Calculate distance from ambulance to incident
        distance = calculate_distance(
            ambulance['lat'], ambulance['lng'], 
            incident_lat, incident_lng
        )
        
        # Score based on distance, ambulance type, and severity
        score = 100
        
        # Distance score (closer is better)
        if distance < 5:
            score += 50
        elif distance < 10:
            score += 30
        elif distance < 20:
            score += 10
        
        # Ambulance type score
        if 'critical' in resources_needed.lower() and ambulance['type'] == 'critical':
            score += 30
        elif 'advanced' in resources_needed.lower() and ambulance['type'] == 'advanced':
            score += 20
        
        # Severity multiplier
        if severity in ['CRITICAL', 'URGENT']:
            score *= 1.5
        elif severity == 'HIGH':
            score *= 1.2
        
        if score > best_score:
            best_score = score
            best_ambulance = ambulance
            
            # Find best hospital for this ambulance
            for hospital in hospitals:
                if hospital['available_beds'] >= patient_count:
                    hospital_distance = calculate_distance(
                        incident_lat, incident_lng,
                        hospital['lat'], hospital['lng']
                    )
                    
                    if not best_hospital or hospital_distance < best_hospital['distance']:
                        best_hospital = {
                            **hospital,
                            'distance': hospital_distance
                        }
    
    if best_ambulance and best_hospital:
        return {
            'success': True,
            'ambulance': best_ambulance,
            'hospital': best_hospital,
            'estimated_eta': calculate_eta(best_ambulance, incident_lat, incident_lng),
            'score': best_score
        }
    else:
        return {
            'success': False, 
            'message': 'No suitable hospital with available beds found'
        }


def calculate_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance between two coordinates using Haversine formula."""
    import math
    
    # Convert latitude and longitude to radians
    lat1_rad = math.radians(lat1)
    lng1_rad = math.radians(lng1)
    lat2_rad = math.radians(lat2)
    lng2_rad = math.radians(lng2)
    
    # Haversine formula
    dlat = lat2_rad - lat1_rad
    dlng = lng2_rad - lng1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlng/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    # Earth's radius in kilometers
    r = 6371
    
    distance = r * c
    return distance


def calculate_eta(ambulance: dict, incident_lat: float, incident_lng: float) -> int:
    """Calculate estimated time of arrival in minutes."""
    distance = calculate_distance(
        ambulance['lat'], ambulance['lng'],
        incident_lat, incident_lng
    )
    
    # Average speed in city: 30 km/h
    # Convert to minutes
    eta_minutes = int((distance / 30) * 60)
    
    # Add 2 minutes for dispatch preparation
    return eta_minutes + 2


def get_all_ambulances():
    """Get all ambulances in fleet."""
    import database as db
    with db._db() as conn:
        return conn.execute(
            "SELECT * FROM ambulances ORDER BY vehicle_number",
        ).fetchall()


# ── AI Doctor & Hospital Recommendations ─────────────────────────────────────────────

def recommend_doctors_and_hospitals(patient_id: int, condition: str, 
                                  patient_lat: float = None, patient_lng: float = None,
                                  max_distance: float = 50.0, model=None) -> dict:
    """
    AI-powered recommendation system for doctors and hospitals based on condition and location.
    """
    patient = db.get_patient(patient_id)
    
    # Use patient's location if not provided
    if not patient_lat or not patient_lng:
        patient_lat = patient['lat'] if patient['lat'] != 0 else 40.7128
        patient_lng = patient['lng'] if patient['lng'] != 0 else -74.0060
    
    # Get nearby doctors and hospitals
    nearby_doctors = db.find_nearby_doctors(patient_lat, patient_lng, max_distance=max_distance)
    nearby_hospitals = db.find_nearby_hospitals(patient_lat, patient_lng, max_distance=max_distance)
    
    # Build context for AI
    patient_context = f"""
Patient Profile:
- Name: {patient['name']}
- Age: {patient['age']} years old
- Gender: {patient['gender']}
- Blood Type: {patient['blood_type']}
- Allergies: {patient['allergies']}
- Location: {patient.get('city', 'Unknown')}

Medical Condition: {condition}
"""
    
    # Format doctors for AI analysis
    doctors_text = ""
    for i, doctor in enumerate(nearby_doctors[:10], 1):  # Limit to top 10
        doctors_text += f"""
{i}. Dr. {doctor['name']} - {doctor['specialty']}
   Hospital: {doctor.get('hospital_name', 'Independent Practice')}
   Experience: {doctor['experience_years']} years
   Rating: {doctor['rating']}/5.0
   Consultation Fee: ${doctor['consultation_fee']}
   Distance: {doctor.get('distance', 'N/A'):.1f} km
   Phone: {doctor['phone']}
"""
    
    # Format hospitals for AI analysis
    hospitals_text = ""
    for i, hospital in enumerate(nearby_hospitals[:10], 1):  # Limit to top 10
        hospitals_text += f"""
{i}. {hospital['name']}
   Address: {hospital['address']}
   Specialties: {hospital['specialties']}
   Capacity: {hospital['capacity']} beds
   Emergency Beds: {hospital['emergency_beds']}
   Distance: {hospital.get('distance', 'N/A'):.1f} km
   Phone: {hospital['contact_phone']}
"""
    
    prompt = f"""You are an AI healthcare assistant helping to find the best doctors and hospitals for a patient.

{patient_context}

AVAILABLE NEARBY DOCTORS:
{doctors_text if doctors_text else "No doctors found in the specified area."}

AVAILABLE NEARBY HOSPITALS:
{hospitals_text if hospitals_text else "No hospitals found in the specified area."}

Please provide personalized recommendations with the following sections:

## 🏥 TOP DOCTOR RECOMMENDATIONS
List the 3 best doctors for this condition, considering:
- Specialty relevance to the condition
- Experience and ratings
- Distance from patient
- Consultation fees
For each doctor, explain why they're recommended and provide next steps.

## 🏢 TOP HOSPITAL RECOMMENDATIONS  
List the 2 best hospitals for this condition, considering:
- Relevant specialties and facilities
- Distance from patient
- Capacity and emergency services
For each hospital, explain why it's recommended and what services they offer.

## 📋 NEXT STEPS
Clear action items for the patient including:
- How to book appointments
- What to prepare for the visit
- When to seek emergency care vs regular appointment
- Insurance considerations (if applicable)

## ⚠️ IMPORTANT NOTES
Any warnings or special considerations based on the condition and patient profile.

Format your response clearly with the exact section headers shown above. 
Be thorough but keep explanations practical and actionable for the patient.
"""
    
    response = model.generate_content(prompt).text
    
    # Parse and structure the response
    recommendations = {
        'patient_info': {
            'name': patient['name'],
            'condition': condition,
            'location': f"{patient.get('city', 'Unknown')}, {patient.get('state', '')}"
        },
        'doctors': nearby_doctors[:5],  # Return top 5 for UI
        'hospitals': nearby_hospitals[:5],  # Return top 5 for UI
        'ai_recommendations': response,
        'search_radius': max_distance
    }
    
    return recommendations


def get_doctor_availability_slots(doctor_id: int, date: str) -> list:
    """Get available time slots for a doctor on a specific date."""
    try:
        return db.get_doctor_availability(doctor_id, date)
    except Exception as e:
        print(f"Error getting availability: {e}")
        return []


def book_recommended_appointment(patient_id: int, doctor_id: int, date: str, 
                                time: str, reason: str, notes: str = '') -> bool:
    """Book an appointment with a recommended doctor."""
    try:
        db.add_appointment_with_doctor(
            patient_id, doctor_id, date, time, 30, reason, notes
        )
        return True
    except Exception as e:
        print(f"Error booking appointment: {e}")
        return False
