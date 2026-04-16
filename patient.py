"""
app.py — AI Healthcare Assistant
Main Streamlit application.

Run with:  streamlit run app.py
"""
from datetime import date
import time

import streamlit as st
from dotenv import load_dotenv

import database as db
import ai_assistant as ai

load_dotenv()

# ── Page configuration ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Healthcare Assistant",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
        /* Diagnosis card */
        .diag-card {
            background: #fffbf0;
            border-left: 5px solid #f59e0b;
            border-radius: 8px;
            padding: 1.1rem 1.3rem;
            margin: .5rem 0;
        }
        /* Consultation card */
        .consult-card {
            background: #f0fdf4;
            border-left: 5px solid #22c55e;
            border-radius: 8px;
            padding: 1rem 1.2rem;
            margin: .4rem 0;
        }
        /* Soften metric numbers */
        [data-testid="stMetricValue"] { font-size: 1.6rem !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

patient_id = None
logged_in = False

query_params = st.query_params

if "id" in query_params:
    patient_id = query_params["id"]

if "logged_in" in query_params:
    logged_in = query_params["logged_in"]

# ── Session state defaults ────────────────────────────────────────────────────
if "patient_id" not in st.session_state:
    st.session_state.patient_id = None
if "chat_msgs" not in st.session_state:
    st.session_state.chat_msgs = []
if "model" not in st.session_state:
    st.session_state.model  = None
    st.session_state.ai_ok  = False
    st.session_state.ai_err = ""

if not logged_in:
    st.markdown("### Please login first. Redirecting to login page in 5 seconds...")

    time.sleep(5)

    st.switch_page("pages/login.py")

else:
    left, right = st.columns([7, 1])

    with right:
        if st.button("Log Out", type="primary", use_container_width=True):
            st.switch_page("app.py")

    # Load Gemini model once per session
    if not st.session_state.model:
        try:
            st.session_state.model = ai.configure_gemini()
            st.session_state.ai_ok = True
        except Exception as exc:
            st.session_state.ai_err = str(exc)

    # ── Sidebar ───────────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("## 🏥 AI Healthcare")
        st.divider()

        page = st.radio(
            "Navigation",
            [
                "👤 Patient Profile",
                "🤖 AI Assistant",
                "🔍 Symptom Checker",
                "🏥 Find Doctors",
                "📅 Appointments",
                "📋 Medical Reports"
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("**Active Patient**")

        st.session_state.patient_id = patient_id
        
        pat = db.get_patient(st.session_state.patient_id)
        st.success(f"👤 {pat['name']}")
        st.caption(f"Age {pat['age']} · {pat['gender']} · {pat['blood_type']}")
        
        st.divider()
        if st.session_state.ai_ok:
            st.markdown("**AI Status:** ✅ Ready")
        else:
            st.markdown("**AI Status:** ❌ Not configured")
            with st.expander("Setup help"):
                st.caption("Create a `.env` file in this folder with:")
                st.code("GEMINI_API_KEY=your_key_here", language="bash")
                st.caption("Free key → https://aistudio.google.com/app/apikey")
                if st.session_state.ai_err:
                    st.caption(f"Error: {st.session_state.ai_err}")


    # ── Guard helpers ──────────────────────────────────────────────────────────────
    def need_patient() -> bool:
        if not st.session_state.patient_id:
            st.warning("👈  Please select a patient from the sidebar to continue.")
            return False
        return True


    def need_ai() -> bool:
        if not st.session_state.ai_ok:
            st.error("AI is not configured. Add your Gemini API key to the `.env` file.")
            st.code("GEMINI_API_KEY=your_key_here", language="bash")
            st.markdown("Get a free key → https://aistudio.google.com/app/apikey")
            return False
        return True


    # ══════════════════════════════════════════════════════════════════════════════
    # PAGE: PATIENT PROFILE
    # ══════════════════════════════════════════════════════════════════════════════
    if page == "👤 Patient Profile":
        if need_patient():
            patient = db.get_patient(st.session_state.patient_id)

            # Header
            st.title(f"👤 {patient['name']}")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Age",        patient["age"])
            c2.metric("Gender",     patient["gender"])
            c3.metric("Blood Type", patient["blood_type"])
            allergy_display = patient["allergies"]
            c4.metric("Allergies",  allergy_display[:22] + ("…" if len(allergy_display) > 22 else ""))

            with st.container(border=True):
                st.caption(
                    f"📧 {patient['contact'] or 'No contact saved'}"
                    f"   •   📅 Patient since {patient['created_at'][:10]}"
                )

            st.divider()

            tab_hist, tab_add, tab_consult, tab_apt = st.tabs(
                ["📋 Medical History", "➕ Add Diagnosis", "💬 Assistant History", "🗓️ Recent Appointments"]
            )

            # ── Tab 1: Medical history ─────────────────────────────────────────────
            with tab_hist:
                diagnoses = db.get_patient_diagnoses(st.session_state.patient_id)
                if not diagnoses:
                    st.info("No diagnoses recorded yet. Use the **Add Diagnosis** tab to add one.")
                else:
                    for d in diagnoses:
                        with st.expander(
                            f"🗓️ {d['date']}  —  **{d['diagnosis']}**  ·  {d['doctor_name']}",
                            expanded=True,
                        ):
                            col_a, col_b = st.columns(2)
                            with col_a:
                                st.markdown(f"**Condition:** {d['diagnosis']}")
                                st.markdown(f"**Date:** {d['date']}")
                                st.markdown(f"**Doctor:** {d['doctor_name']}")
                            with col_b:
                                st.markdown("**Medications:**")
                                if d["medications"]:
                                    for med in d["medications"].split(","):
                                        st.markdown(f"• {med.strip()}")
                                else:
                                    st.caption("None prescribed")
                            if d["notes"]:
                                st.info(f"📝 **Notes:** {d['notes']}")

            # ── Tab 2: Add diagnosis ───────────────────────────────────────────────
            with tab_add:
                st.subheader("Record a New Diagnosis")
                with st.form("add_diagnosis_form", clear_on_submit=True):
                    fc1, fc2 = st.columns(2)
                    diag_date   = fc1.date_input("Date of Diagnosis",  value=date.today())
                    doctor_name = fc2.text_input("Doctor's Name *",     placeholder="Dr. Jane Smith")
                    diagnosis   = st.text_input(
                        "Diagnosis / Condition *",
                        placeholder="e.g., Type 2 Diabetes Mellitus",
                    )
                    medications = st.text_area(
                        "Medications",
                        placeholder="e.g., Metformin 500mg twice daily, Lisinopril 10mg once daily",
                        height=80,
                    )
                    notes = st.text_area(
                        "Clinical Notes",
                        placeholder="e.g., Follow-up in 3 months, monitor HbA1c",
                        height=80,
                    )
                    if st.form_submit_button("💾 Save Diagnosis", type="primary", use_container_width=True):
                        if not doctor_name.strip() or not diagnosis.strip():
                            st.error("Doctor's name and diagnosis are required.")
                        else:
                            db.add_diagnosis(
                                st.session_state.patient_id,
                                str(diag_date),
                                doctor_name.strip(),
                                diagnosis.strip(),
                                medications,
                                notes,
                            )
                            st.success("✅ Diagnosis recorded successfully!")
                            st.rerun()

            # ── Tab 3: Consultation history ────────────────────────────────────────
            with tab_consult:
                consultations = db.get_patient_consultations(st.session_state.patient_id)
                if not consultations:
                    st.info("No AI consultations yet. Try the **AI Assistant** or **Symptom Checker**!")
                else:
                    for c in consultations:
                        icon    = "🔍" if c["type"] == "symptom_check" else "🤖"
                        label   = "Symptom Check" if c["type"] == "symptom_check" else "AI Chat"
                        preview = c["query"][:65] + ("…" if len(c["query"]) > 65 else "")
                        with st.expander(f"{icon} {label}  ·  {c['timestamp'][:16]}  —  {preview}"):
                            st.markdown(f"**Query:**\n\n{c['query']}")
                            st.divider()
                            st.markdown(c["response"])

            # ── Tab 4: Recent Appointments ────────────────────────────────────────
            with tab_apt:
                st.subheader("🗓️ Recent & Upcoming Appointments")
                all_apts = db.get_patient_appointments(st.session_state.patient_id)
                
                if not all_apts:
                    st.info("No appointments found. Use the **📅 Appointments** page to book one.")
                else:
                    # Separate upcoming and past appointments
                    from datetime import datetime, date
                    today = date.today()
                    
                    upcoming = [apt for apt in all_apts if apt['date'] >= str(today) and apt['status'] == 'scheduled']
                    past = [apt for apt in all_apts if apt['date'] < str(today) or apt['status'] != 'scheduled']
                    
                    if upcoming:
                        st.markdown("### 📋 Upcoming Appointments")
                        for apt in upcoming:
                            with st.expander(
                                f"🗓️ {apt['date']} at {apt['time']}  —  **{apt['doctor_name']}** ({apt['specialty']})",
                                expanded=False,
                            ):
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown(f"**📅 Date:** {apt['date']}")
                                    st.markdown(f"**⏰ Time:** {apt['time']}")
                                    st.markdown(f"**👨‍⚕️ Doctor:** {apt['doctor_name']}")
                                with col2:
                                    st.markdown(f"**🏥 Specialty:** {apt['specialty']}")
                                    st.markdown(f"**⏱️ Duration:** {apt['duration']} minutes")
                                    st.markdown(f"**📊 Status:** {apt['status'].title()}")
                                
                                if apt['reason']:
                                    st.markdown(f"**🎯 Reason:** {apt['reason']}")
                                if apt['notes']:
                                    st.info(f"📝 **Notes:** {apt['notes']}")
                    
                    if past:
                        st.markdown("### 📚 Past Appointments")
                        for apt in past:
                            status_icon = {
                                'completed': '✅',
                                'cancelled': '❌',
                                'scheduled': '📋'
                            }.get(apt['status'], '📋')
                            
                            with st.expander(
                                f"{status_icon} {apt['date']} at {apt['time']}  —  **{apt['doctor_name']}** ({apt['status'].title()})",
                                expanded=False,
                            ):
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown(f"**📅 Date:** {apt['date']}")
                                    st.markdown(f"**⏰ Time:** {apt['time']}")
                                    st.markdown(f"**👨‍⚕️ Doctor:** {apt['doctor_name']}")
                                with col2:
                                    st.markdown(f"**🏥 Specialty:** {apt['specialty']}")
                                    st.markdown(f"**⏱️ Duration:** {apt['duration']} minutes")
                                    st.markdown(f"**📊 Status:** {apt['status'].title()}")
                                
                                if apt['reason']:
                                    st.markdown(f"**🎯 Reason:** {apt['reason']}")
                                if apt['notes']:
                                    st.info(f"📝 **Notes:** {apt['notes']}")


    # ══════════════════════════════════════════════════════════════════════════════
    # PAGE: AI ASSISTANT
    # ══════════════════════════════════════════════════════════════════════════════
    elif page == "🤖 AI Assistant":
        if need_patient() and need_ai():
            patient   = db.get_patient(st.session_state.patient_id)
            diagnoses = db.get_patient_diagnoses(st.session_state.patient_id)

            st.title("🤖 AI Health Assistant")
            st.markdown(
                f"Chatting in context of **{patient['name']}** "
                f"({patient['age']} y/o {patient['gender']})"
            )

            i1, i2, i3 = st.columns(3)
            i1.info(f"📋 {len(diagnoses)} diagnosis record{'s' if len(diagnoses) != 1 else ''}")
            i2.info(f"⚠️ Allergies: {patient['allergies']}")
            i3.info(f"🩸 Blood type: {patient['blood_type']}")

            st.divider()

            # Suggested questions based on existing diagnoses
            if diagnoses and not st.session_state.chat_msgs:
                conditions = [d["diagnosis"] for d in diagnoses[:3]]
                st.markdown("**💡 Suggested questions:**")
                sq_cols = st.columns(len(conditions))
                for idx, cond in enumerate(conditions):
                    suggestion = f"What should I know about managing {cond}?"
                    if sq_cols[idx].button(suggestion, key=f"sq_{idx}"):
                        st.session_state.chat_msgs.append(
                            {"role": "user", "content": suggestion}
                        )
                        with st.spinner("Thinking…"):
                            try:
                                resp = ai.chat_with_patient_context(
                                    st.session_state.patient_id,
                                    suggestion,
                                    st.session_state.model,
                                    [],
                                )
                                st.session_state.chat_msgs.append(
                                    {"role": "assistant", "content": resp}
                                )
                                db.save_consultation(
                                    st.session_state.patient_id, suggestion, resp, "chat"
                                )
                            except Exception as exc:
                                st.session_state.chat_msgs.append(
                                    {"role": "assistant", "content": f"⚠️ AI error: {exc}"}
                                )
                        st.rerun()
                st.divider()

            # Display chat history
            if not st.session_state.chat_msgs:
                with st.chat_message("assistant"):
                    st.markdown(
                        f"Hello! I'm your AI health assistant. I have access to "
                        f"**{patient['name']}'s** medical history, including their diagnoses "
                        f"and current medications. How can I help you today?"
                    )

            for msg in st.session_state.chat_msgs:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            # Chat input
            if user_input := st.chat_input("Ask about your health, medications, diagnoses…"):
                st.session_state.chat_msgs.append({"role": "user", "content": user_input})
                with st.chat_message("user"):
                    st.markdown(user_input)

                with st.chat_message("assistant"):
                    with st.spinner("Thinking…"):
                        try:
                            prev_msgs = st.session_state.chat_msgs[:-1]   # exclude current
                            resp = ai.chat_with_patient_context(
                                st.session_state.patient_id,
                                user_input,
                                st.session_state.model,
                                prev_msgs,
                            )
                            st.markdown(resp)
                            st.session_state.chat_msgs.append(
                                {"role": "assistant", "content": resp}
                            )
                            db.save_consultation(
                                st.session_state.patient_id, user_input, resp, "chat"
                            )
                        except Exception as exc:
                            err_msg = f"⚠️ AI error: {exc}"
                            st.error(err_msg)
                            st.session_state.chat_msgs.append(
                                {"role": "assistant", "content": err_msg}
                            )

            # Clear chat button
            if st.session_state.chat_msgs:
                if st.button("🗑️ Clear Chat"):
                    st.session_state.chat_msgs = []
                    st.rerun()


    # ══════════════════════════════════════════════════════════════════════════════
    # PAGE: SYMPTOM CHECKER
    # ══════════════════════════════════════════════════════════════════════════════
    elif page == "🔍 Symptom Checker":
        if need_ai():
            st.title("🔍 Symptom Checker")
            st.markdown(
                "Describe your symptoms and receive an AI-powered health assessment. "
                "Select a patient for a personalised analysis."
            )

            if st.session_state.patient_id:
                p = db.get_patient(st.session_state.patient_id)
                st.success(
                    f"Personalised for **{p['name']}** "
                    f"(Age {p['age']}, {p['gender']}) — medical history included."
                )
            else:
                st.info(
                    "No patient selected — analysis will be general. "
                    "Select a patient for personalised results."
                )

            st.divider()

            with st.form("symptom_form"):
                symptoms = st.text_area(
                    "Describe your symptoms *",
                    placeholder=(
                        "e.g., I have been experiencing a persistent headache for two days, "
                        "along with a mild fever (38 °C), fatigue, and stiff neck…"
                    ),
                    height=130,
                )
                sc1, sc2 = st.columns(2)
                duration = sc1.text_input("How long have you had these symptoms?",
                                        placeholder="e.g., 2 days, 1 week")
                severity = sc2.select_slider(
                    "Overall severity",
                    options=["Mild", "Moderate", "Severe"],
                    value="Moderate",
                )
                submitted = st.form_submit_button(
                    "🔍 Analyse Symptoms", type="primary", use_container_width=True
                )

            if submitted:
                if not symptoms.strip():
                    st.error("Please describe your symptoms before analysing.")
                else:
                    full_input = (
                        f"{symptoms}\n"
                        f"Duration: {duration or 'not specified'}\n"
                        f"Severity: {severity}"
                    )
                    with st.spinner("Analysing your symptoms…"):
                        try:
                            result = ai.analyze_symptoms(
                                full_input,
                                st.session_state.model,
                                st.session_state.patient_id,
                            )

                            st.subheader("📊 AI Analysis Results")
                            st.markdown(result)
                            st.warning(
                                "⚠️ **Disclaimer:** This is AI-generated health information, "
                                "not a medical diagnosis. Always consult a qualified healthcare "
                                "professional for proper evaluation and treatment."
                            )

                            if st.session_state.patient_id:
                                db.save_consultation(
                                    st.session_state.patient_id,
                                    full_input,
                                    result,
                                    "symptom_check",
                                )
                                st.caption("✅ Analysis saved to consultation history.")
                        except Exception as exc:
                            st.error(f"AI analysis error: {exc}")


    # ══════════════════════════════════════════════════════════════════════════════
    # PAGE: FIND DOCTORS & HOSPITALS
    # ══════════════════════════════════════════════════════════════════════════════
    elif page == "🏥 Find Doctors":
        if need_patient() and need_ai():
            patient = db.get_patient(st.session_state.patient_id)
            
            st.title("🏥 Find Doctors & Hospitals")
            st.markdown(f"AI-powered recommendations for **{patient['name']}**")
            
            # Check if patient has location set
            patient_lat = patient.get('lat', 0.0)
            patient_lng = patient.get('lng', 0.0)
            
            if patient_lat == 0.0 or patient_lng == 0.0:
                st.warning("📍 Your location is not set. Please update your profile with your location for better recommendations.")
                
                with st.expander("📍 Update Your Location"):
                    with st.form("update_location"):
                        col1, col2 = st.columns(2)
                        address = col1.text_input("Street Address", value=patient.get('address', ''))
                        city = col2.text_input("City", value=patient.get('city', ''))
                        state = st.text_input("State/Province", value=patient.get('state', ''))
                        
                        # For demo purposes, use NYC coordinates if location not set
                        lat = 40.7128
                        lng = -74.0060
                        
                        if st.form_submit_button("📍 Update Location"):
                            db.update_patient_location(st.session_state.patient_id, address, city, state, lat, lng)
                            st.success("✅ Location updated! Please refresh the page.")
                            st.rerun()
            
            st.divider()
            
            # Main recommendation form
            with st.form("recommendation_form"):
                col1, col2 = st.columns(2)
                
                condition = col1.text_input(
                    "Medical Condition/Symptoms *",
                    placeholder="e.g., diabetes, heart palpitations, severe headache",
                    help="Describe your condition or symptoms for personalized recommendations"
                )
                
                search_radius = col2.slider(
                    "Search Radius (km)",
                    min_value=5,
                    max_value=100,
                    value=50,
                    step=5,
                    help="Maximum distance to search for doctors and hospitals"
                )
                
                submitted = st.form_submit_button("🤖 Get AI Recommendations", type="primary", use_container_width=True)
            
            if submitted:
                if not condition.strip():
                    st.error("Please enter a medical condition or symptoms.")
                else:
                    with st.spinner("🤖 AI is analyzing your condition and finding the best options..."):
                        try:
                            recommendations = ai.recommend_doctors_and_hospitals(
                                st.session_state.patient_id, condition, 
                                patient_lat, patient_lng,
                                search_radius, st.session_state.model
                            )
                            

                            # Display AI recommendations
                            st.subheader("🤖 AI Analysis & Recommendations")
                            st.markdown(recommendations['ai_recommendations'])
                            

                            st.divider()
                            

                            # Display recommended doctors
                            if recommendations['doctors']:
                                st.subheader(f"👨‍⚕️ Nearby Doctors (within {search_radius} km)")
                                

                                for doctor in recommendations['doctors']:
                                    with st.expander(
                                        f"👨‍⚕️ Dr. {doctor['name']} - {doctor['specialty']} ⭐ {doctor['rating']}/5.0 ({doctor.get('distance', 'N/A'):.1f} km)",
                                        expanded=False
                                    ):
                                        col_info, col_action = st.columns([3, 1])
                                        
                                        with col_info:
                                            st.markdown(f"**Hospital:** {doctor.get('hospital_name', 'Independent Practice')}")
                                            st.markdown(f"**Experience:** {doctor['experience_years']} years")
                                            st.markdown(f"**Consultation Fee:** ${doctor['consultation_fee']}")
                                            st.markdown(f"**Phone:** {doctor['phone']}")
                                            

                                            # Show schedule
                                            schedule = db.get_doctor_schedule(doctor['id'])
                                            if schedule:
                                                days = []
                                                for s in schedule:
                                                    day_names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
                                                    days.append(day_names[s['day_of_week']])
                                                st.markdown(f"**Available:** {', '.join(days)}")
                                        
                                        with col_action:
                                            # Book appointment button
                                            if st.button(f"📅 Book", key=f"book_{doctor['id']}"):
                                                st.session_state.selected_doctor = doctor
                                                st.session_state.show_booking = True
                            else:
                                st.info("No doctors found in your area. Try increasing the search radius.")
                            

                            # Display recommended hospitals
                            if recommendations['hospitals']:
                                st.subheader(f"🏥 Nearby Hospitals (within {search_radius} km)")
                                

                                for hospital in recommendations['hospitals']:
                                    with st.expander(
                                        f"🏥 {hospital['name']} ({hospital.get('distance', 'N/A'):.1f} km)",
                                        expanded=False
                                    ):
                                        col1, col2 = st.columns(2)
                                        
                                        with col1:
                                            st.markdown(f"**Address:** {hospital['address']}")
                                            st.markdown(f"**Specialties:** {hospital['specialties']}")
                                            st.markdown(f"**Capacity:** {hospital['capacity']} beds")
                                            st.markdown(f"**Phone:** {hospital['contact_phone']}")
                                        
                                        with col2:
                                            st.markdown(f"**Emergency Beds:** {hospital['emergency_beds']}")
                                            

                                            # Emergency services indicator
                                            if "Emergency" in hospital['specialties']:
                                                st.success("🚑 Emergency Services Available")
                                            

                                            # Available beds
                                            available_beds = hospital['emergency_beds'] - hospital.get('current_occupancy', 0)
                                            if available_beds > 0:
                                                st.success(f"🛏️ {available_beds} emergency beds available")
                                            else:
                                                st.warning("⚠️ No emergency beds available")
                            

                            else:
                                st.info("No hospitals found in your area. Try increasing the search radius.")
                            

                        except Exception as e:
                            st.error(f"Error getting recommendations: {e}")
            
            # Appointment booking modal
            if 'show_booking' in st.session_state and st.session_state.show_booking:
                st.divider()
                st.subheader("📅 Book Appointment")
                
                if 'selected_doctor' in st.session_state:
                    doctor = st.session_state.selected_doctor
                    
                    with st.form("booking_form"):
                        st.markdown(f"### Booking with Dr. {doctor['name']}")
                        st.markdown(f"**Specialty:** {doctor['specialty']}")
                        
                        col1, col2 = st.columns(2)
                        apt_date = col1.date_input("Appointment Date *", min_value=date.today())
                        
                        # Get available slots
                        available_slots = ai.get_doctor_availability_slots(doctor['id'], str(apt_date))
                        
                        if available_slots:
                            selected_time = col2.selectbox("Available Time Slots *", available_slots)
                        else:
                            st.warning("No available slots on this date. Please try another date.")
                            selected_time = None
                        
                        reason = st.text_input("Reason for Visit *", placeholder="e.g., Regular check-up, Follow-up")
                        notes = st.text_area("Additional Notes", placeholder="Any specific concerns...")
                        
                        col_book, col_cancel = st.columns(2)
                        with col_book:
                            if st.form_submit_button("📅 Book Appointment", type="primary", use_container_width=True):
                                if selected_time and reason.strip():
                                    success = ai.book_recommended_appointment(
                                        st.session_state.patient_id, doctor['id'], str(apt_date), 
                                        selected_time, reason, notes
                                    )
                                    if success:
                                        st.success(f"✅ Appointment booked with Dr. {doctor['name']} on {apt_date} at {selected_time}")
                                        # Clear booking state
                                        st.session_state.show_booking = False
                                        st.session_state.selected_doctor = None
                                        st.rerun()
                                    else:
                                        st.error("❌ Failed to book appointment. Please try again.")
                                else:
                                    st.error("Please select a time slot and provide a reason.")
                        
                        with col_cancel:
                            if st.form_submit_button("❌ Cancel", use_container_width=True):
                                st.session_state.show_booking = False
                                st.session_state.selected_doctor = None
                                st.rerun()


    # ══════════════════════════════════════════════════════════════════════════════
    # PAGE: APPOINTMENTS
    # ══════════════════════════════════════════════════════════════════════════════
    elif page == "📅 Appointments":
        if need_patient():
            patient = db.get_patient(st.session_state.patient_id)
            
            st.title("📅 Appointments")
            st.markdown(f"Managing appointments for **{patient['name']}**")
            
            # Reminder System
            reminders = db.get_upcoming_reminders(st.session_state.patient_id)
            if reminders:
                st.divider()
                st.subheader("🔔 Upcoming Reminders")
                for reminder in reminders:
                    reminder_msg = db.create_reminder_message(reminder)
                    st.info(reminder_msg)
            
            st.divider()
            
            # Tabs for appointment management
            tab_upcoming, tab_book, tab_history = st.tabs(
                ["📋 Upcoming", "➕ Book Appointment", "📚 History"]
            )
            
            # ── Tab 1: Upcoming Appointments ─────────────────────────────────────
            with tab_upcoming:
                st.subheader("📋 Upcoming Appointments")
                upcoming = db.get_upcoming_appointments(st.session_state.patient_id)
                
                if not upcoming:
                    st.info("No upcoming appointments scheduled.")
                else:
                    # Calendar View Toggle
                    view_mode = st.radio("View Mode:", ["📅 Calendar", "📋 List"], horizontal=True)
                    
                    if view_mode == "📅 Calendar":
                        st.subheader("📅 Calendar View")
                        # Group appointments by date
                        from collections import defaultdict
                        calendar_data = defaultdict(list)
                        for apt in upcoming:
                            calendar_data[apt['date']].append(apt)
                        
                        # Create calendar grid
                        import datetime
                        today = datetime.date.today()
                        
                        # Get current month dates
                        import calendar
                        cal = calendar.monthcalendar(today.year, today.month)
                        
                        st.markdown(f"### {calendar.month_name[today.month]} {today.year}")
                        
                        # Calendar header
                        cols = st.columns(7)
                        days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
                        for i, day in enumerate(days):
                            cols[i].markdown(f"**{day}**")
                        
                        # Calendar days
                        for week in cal:
                            cols = st.columns(7)
                            for i, day in enumerate(week):
                                if day == 0:
                                    cols[i].markdown("")
                                else:
                                    date_str = f"{today.year}-{today.month:02d}-{day:02d}"
                                    if date_str in calendar_data:
                                        # Day with appointments
                                        with cols[i]:
                                            st.markdown(f"**{day}**")
                                            for apt in calendar_data[date_str]:
                                                time_short = apt['time'][:5]  # HH:MM format
                                                st.markdown(f"🕐 {time_short}")
                                                st.markdown(f"👨‍⚕️ {apt['doctor_name'].split()[-1]}")
                                                if st.button(f"View", key=f"cal_{apt['id']}"):
                                                    st.session_state.selected_appointment = apt
                                    else:
                                        # Empty day
                                        cols[i].markdown(f"{day}")
                        
                        # Show selected appointment details
                        if 'selected_appointment' in st.session_state:
                            apt = st.session_state.selected_appointment
                            st.divider()
                            st.subheader(f"📅 Appointment Details")
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown(f"**📅 Date:** {apt['date']}")
                                st.markdown(f"**⏰ Time:** {apt['time']}")
                                st.markdown(f"**⏱️ Duration:** {apt['duration']} minutes")
                            with col2:
                                st.markdown(f"**👨‍⚕️ Doctor:** {apt['doctor_name']}")
                                st.markdown(f"**🏥 Specialty:** {apt['specialty']}")
                                st.markdown(f"**📊 Status:** {apt['status'].title()}")
                            
                            if apt['reason']:
                                st.markdown(f"**🎯 Reason:** {apt['reason']}")
                            if apt['notes']:
                                st.info(f"📝 **Notes:** {apt['notes']}")
                    
                    else:  # List view
                        for apt in upcoming:
                            with st.expander(
                                f"🗓️ {apt['date']} at {apt['time']}  —  **{apt['doctor_name']}** ({apt['specialty']})",
                                expanded=True,
                            ):
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown(f"**📅 Date:** {apt['date']}")
                                    st.markdown(f"**⏰ Time:** {apt['time']}")
                                    st.markdown(f"**⏱️ Duration:** {apt['duration']} minutes")
                                with col2:
                                    st.markdown(f"**👨‍⚕️ Doctor:** {apt['doctor_name']}")
                                    st.markdown(f"**🏥 Specialty:** {apt['specialty']}")
                                    st.markdown(f"**📊 Status:** {apt['status'].title()}")
                                
                                if apt['reason']:
                                    st.markdown(f"**🎯 Reason:** {apt['reason']}")
                                if apt['notes']:
                                    st.info(f"📝 **Notes:** {apt['notes']}")
                                
                                # Action buttons
                                col_reschedule, col_cancel = st.columns(2)
                                with col_reschedule:
                                    if st.button(f"🔄 Reschedule", key=f"reschedule_{apt['id']}"):
                                        st.info("Use the **Book Appointment** tab to reschedule")
                                with col_cancel:
                                    if st.button(f"❌ Cancel", key=f"cancel_{apt['id']}"):
                                        db.update_appointment_status(apt['id'], 'cancelled')
                                        st.success("Appointment cancelled!")
                                        st.rerun()
            
            # ── Tab 2: Book New Appointment ───────────────────────────────────────
            with tab_book:
                st.subheader("➕ Book New Appointment")
                
                with st.form("book_appointment_form", clear_on_submit=True):
                    col1, col2 = st.columns(2)
                    
                    # Doctor selection
                    doctors = db.get_available_doctors()
                    doctor_options = [f"{name} - {specialty}" for name, specialty in doctors]
                    selected_doctor = col1.selectbox("Select Doctor *", doctor_options)
                    doctor_name, specialty = selected_doctor.split(" - ", 1) if selected_doctor else ("", "")
                    
                    # Date and time
                    apt_date = col2.date_input("Appointment Date *", min_value=date.today())
                    apt_time = col1.time_input("Preferred Time *")
                    duration = col2.number_input("Duration (minutes)", min_value=15, max_value=120, value=30, step=15)
                    
                    # Reason and notes
                    reason = st.text_input("Reason for Visit *", placeholder="e.g., Regular check-up, Follow-up, New symptom")
                    notes = st.text_area("Additional Notes", placeholder="Any specific concerns or requirements...")
                    
                    # Submit button
                    submitted = st.form_submit_button("📅 Book Appointment", type="primary", use_container_width=True)
                    
                    col_submit_ai, col_submit_manual = st.columns(2)
                    with col_submit_ai:
                        if st.form_submit_button("🤖 AI-Assisted Booking", type="primary", use_container_width=True):
                            if not reason.strip():
                                st.error("Reason for visit is required.")
                            else:
                                with st.spinner("AI is finding the best appointment options..."):
                                    try:
                                        ai_suggestion = ai.book_appointment_ai(
                                            st.session_state.patient_id,
                                            doctor_name,
                                            specialty,
                                            str(apt_date),
                                            apt_time.strftime("%H:%M"),
                                            duration,
                                            reason,
                                            notes,
                                            st.session_state.model
                                        )
                                        st.success("✅ Appointment booked with AI assistance!")
                                        st.info(ai_suggestion)
                                        st.rerun()
                                    except Exception as exc:
                                        st.error(f"AI booking error: {exc}")
                    
                    with col_submit_manual:
                        if st.form_submit_button("📅 Book Manually", use_container_width=True):
                            if not reason.strip():
                                st.error("Reason for visit is required.")
                            else:
                                db.add_appointment(
                                    st.session_state.patient_id,
                                    doctor_name,
                                    specialty,
                                    str(apt_date),
                                    apt_time.strftime("%H:%M"),
                                    duration,
                                    reason,
                                    notes
                                )
                                st.success(f"✅ Appointment booked with {doctor_name}!")
                                st.rerun()
            
            # ── Tab 3: Appointment History ────────────────────────────────────────
            with tab_history:
                st.subheader("📚 Appointment History")
                all_apts = db.get_patient_appointments(st.session_state.patient_id)
                
                if not all_apts:
                    st.info("No appointments found.")
                else:
                    for apt in all_apts:
                        status_icon = {
                            'scheduled': '📋',
                            'completed': '✅',
                            'cancelled': '❌'
                        }.get(apt['status'], '📋')
                        
                        with st.expander(
                            f"{status_icon} {apt['date']} at {apt['time']}  —  **{apt['doctor_name']}** ({apt['status'].title()})",
                            expanded=False,
                        ):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown(f"**📅 Date:** {apt['date']}")
                                st.markdown(f"**⏰ Time:** {apt['time']}")
                                st.markdown(f"**👨‍⚕️ Doctor:** {apt['doctor_name']}")
                            with col2:
                                st.markdown(f"**🏥 Specialty:** {apt['specialty']}")
                                st.markdown(f"**⏱️ Duration:** {apt['duration']} minutes")
                                st.markdown(f"**📊 Status:** {apt['status'].title()}")
                            
                            if apt['reason']:
                                st.markdown(f"**🎯 Reason:** {apt['reason']}")
                            if apt['notes']:
                                st.info(f"📝 **Notes:** {apt['notes']}")

    # ══════════════════════════════════════════════════════════════════════════════
    # PAGE: MEDICAL REPORTS
    # ══════════════════════════════════════════════════════════════════════════════
    elif page == "📋 Medical Reports":
        if need_patient() and need_ai():
            patient = db.get_patient(st.session_state.patient_id)
            
            st.title("📋 Medical Reports")
            st.markdown(f"AI-powered report analysis for **{patient['name']}**")
            
            st.divider()
            
            # Tabs for report management
            tab_upload, tab_reports = st.tabs(
                ["📤 Upload Report", "📚 My Reports"]
            )
            
            # ── Tab 1: Upload Report ────────────────────────────────────────────
            with tab_upload:
                st.subheader("📤 Upload Medical Report for AI Analysis")
                
                with st.form("upload_report_form", clear_on_submit=True):
                    col1, col2 = st.columns(2)
                    
                    # Report details
                    report_type = col1.selectbox(
                        "Report Type *",
                        ["Blood Test", "X-Ray/Imaging", "Pathology", "ECG/EKG", "MRI/CT Scan", "Ultrasound", "Other"]
                    )
                    doctor_name = col2.text_input("Doctor Name *", placeholder="Dr. Jane Smith")
                    report_date = col1.date_input("Report Date *", value=date.today())
                    
                    # Report text input
                    st.markdown("### 📝 Report Content")
                    report_text = st.text_area(
                        "Paste the complete medical report text here *",
                        placeholder="Copy and paste the entire medical report content here...",
                        height=300
                    )
                    
                    submitted = st.form_submit_button("🤖 Analyze with AI", type="primary", use_container_width=True)
                    
                    if submitted:
                        if not report_text.strip() or not doctor_name.strip():
                            st.error("Report text and doctor name are required.")
                        else:
                            with st.spinner("🤖 AI is analyzing your medical report..."):
                                try:
                                    # Get AI analysis
                                    analysis = ai.analyze_medical_report(
                                        report_text,
                                        st.session_state.patient_id,
                                        st.session_state.model
                                    )
                                    
                                    # Save report to database
                                    db.add_medical_report(
                                        st.session_state.patient_id,
                                        report_type,
                                        doctor_name.strip(),
                                        str(report_date),
                                        report_text,
                                        analysis['ai_summary'],
                                        analysis['key_findings'],
                                        analysis['medications'],
                                        analysis['medical_terms'],
                                        analysis['follow_up']
                                    )
                                    
                                    st.success("✅ Report analyzed and saved successfully!")
                                    st.rerun()
                                    
                                except Exception as exc:
                                    st.error(f"AI analysis error: {exc}")
                
                # Sample report button (outside the form)
                st.divider()
                st.markdown("### 📋 Try Sample Report")
                st.caption("Click below to load a sample medical report for testing:")
                if st.button("📋 Load Sample Report", type="secondary"):
                    sample_report = """PATIENT: Alice Johnson
DATE: March 15, 2026
DOCTOR: Dr. Emily Smith, MD

COMPLETE BLOOD COUNT (CBC)
White Blood Cell Count: 4.2 x 10^9/L (Normal: 4.0-11.0)
Red Blood Cell Count: 4.5 x 10^12/L (Normal: 4.2-5.4)
Hemoglobin: 12.8 g/dL (Normal: 12.0-15.5)
Hematocrit: 38.2% (Normal: 36-46)
Platelet Count: 245 x 10^9/L (Normal: 150-450)

METABOLIC PANEL
Glucose: 92 mg/dL (Normal: 70-100)
Creatinine: 0.9 mg/dL (Normal: 0.6-1.2)
BUN: 18 mg/dL (Normal: 7-20)
Sodium: 138 mEq/L (Normal: 135-145)
Potassium: 4.1 mEq/L (Normal: 3.5-5.0)
Calcium: 9.2 mg/dL (Normal: 8.5-10.5)

LIPID PANEL
Total Cholesterol: 185 mg/dL (Normal: <200)
LDL Cholesterol: 110 mg/dL (Normal: <100)
HDL Cholesterol: 55 mg/dL (Normal: >40)
Triglycerides: 145 mg/dL (Normal: <150)

THYROID FUNCTION
TSH: 2.8 mIU/L (Normal: 0.4-4.0)
Free T4: 1.2 ng/dL (Normal: 0.8-1.8)

ASSESSMENT:
1. Mild hyperlipidemia - LDL slightly elevated
2. All other values within normal limits
3. No acute abnormalities detected

RECOMMENDATIONS:
1. Continue current medications
2. Dietary modifications to reduce LDL cholesterol
3. Exercise 30 minutes daily, 5 days per week
4. Repeat lipid panel in 3 months
5. Follow-up with primary care in 1 month

MEDICATIONS:
- Atorvastatin 20mg daily at bedtime
- Continue as prescribed

DR. EMILY SMITH, MD
Internal Medicine
License: MD123456"""
                    st.session_state.report_text = sample_report
                    st.success("📋 Sample report loaded! Refresh the page to see it in the form.")
                    st.rerun()
            
            # ── Tab 2: View Reports ───────────────────────────────────────────────
            with tab_reports:
                st.subheader("📚 Your Medical Reports")
                reports = db.get_patient_reports(st.session_state.patient_id)
                
                if not reports:
                    st.info("No medical reports uploaded yet. Use the **Upload Report** tab to add your first report.")
                else:
                    for report in reports:
                        with st.expander(
                            f"📋 {report['report_type']} — {report['report_date']} — **{report['doctor_name']}**",
                            expanded=False,
                        ):
                            # Report summary
                            if report['ai_summary']:
                                st.markdown("### 📋 AI Summary")
                                st.info(report['ai_summary'])
                            
                            # Key findings
                            if report['key_findings']:
                                st.markdown("### 🔍 Key Findings")
                                st.success(report['key_findings'])
                            
                            # Medications
                            if report['medications']:
                                st.markdown("### 💊 Medications")
                                with st.container(border=True):
                                    st.markdown(report['medications'])
                            
                            # Medical terms
                            if report['medical_terms']:
                                st.markdown("### 📚 Medical Terms Explained")
                                with st.container(border=True):
                                    st.markdown(report['medical_terms'])
                            
                            # Follow-up actions
                            if report['follow_up']:
                                st.markdown("### 📅 Follow-up Actions")
                                st.warning(report['follow_up'])
                            
                            # View original report
                            with st.expander("📄 View Original Report Text"):
                                st.text_area("", report['original_text'], height=200, disabled=True, label_visibility="collapsed")

