"""
recommendations.py — AI-powered doctor and hospital recommendations
"""
import streamlit as st
from datetime import date, datetime, timedelta
import database as db
import ai_assistant as ai

# Page configuration
st.set_page_config(
    page_title="AI Recommendations - AI Healthcare Assistant",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Check if user is logged in
query_params = st.query_params
if "id" not in query_params or "logged_in" not in query_params:
    st.markdown("### Please login first. Redirecting to login page in 5 seconds...")
    import time
    time.sleep(5)
    st.switch_page("pages/login.py")

patient_id = query_params["id"]
logged_in = query_params["logged_in"]

# Custom CSS
st.markdown("""
<style>
    .doctor-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 4px solid #0f766e;
    }
    .hospital-card {
        background: #fef3c7;
        border: 1px solid #fbbf24;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 4px solid #f59e0b;
    }
    .recommendation-header {
        background: linear-gradient(135deg, #0f766e 0%, #14b8a6 100%);
        color: white;
        padding: 2rem;
        border-radius: 12px;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# Load AI model
@st.cache_resource
def load_ai_model():
    try:
        return ai.configure_gemini()
    except Exception as exc:
        st.error(f"AI not configured: {exc}")
        return None

model = load_ai_model()

# Main content
if logged_in:
    # Header with logout
    left, right = st.columns([7, 1])
    with right:
        if st.button("Log Out", type="primary", use_container_width=True):
            st.switch_page("app.py")
    
    # Get patient info
    patient = db.get_patient(patient_id)
    
    # Page header
    st.markdown(f"""
    <div class="recommendation-header">
        <h1>🏥 AI Doctor & Hospital Recommendations</h1>
        <p>Get personalized recommendations based on your condition and location</p>
        <p><strong>Patient:</strong> {patient['name']} | <strong>Location:</strong> {patient.get('city', 'Not set')}, {patient.get('state', '')}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Check if patient has location set
    if patient['lat'] == 0 or patient['lng'] == 0:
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
                    db.update_patient_location(patient_id, address, city, state, lat, lng)
                    st.success("✅ Location updated! Please refresh the page.")
                    st.rerun()
    
    # Main recommendation form
    st.divider()
    st.subheader("🔍 Get Recommendations")
    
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
        elif not model:
            st.error("AI is not available. Please check your API key configuration.")
        else:
            with st.spinner("🤖 AI is analyzing your condition and finding the best options..."):
                try:
                    recommendations = ai.recommend_doctors_and_hospitals(
                        patient_id, condition, 
                        patient['lat'], patient['lng'],
                        search_radius, model
                    )
                    
                    # Display AI recommendations
                    st.subheader("🤖 AI Analysis & Recommendations")
                    st.markdown(recommendations['ai_recommendations'])
                    
                    st.divider()
                    
                    # Display recommended doctors
                    if recommendations['doctors']:
                        st.subheader(f"👨‍⚕️ Nearby Doctors (within {search_radius} km)")
                        
                        for doctor in recommendations['doctors']:
                            with st.container(border=True):
                                col_info, col_action = st.columns([3, 1])
                                
                                with col_info:
                                    st.markdown(f"### Dr. {doctor['name']}")
                                    st.markdown(f"**Specialty:** {doctor['specialty']}")
                                    st.markdown(f"**Hospital:** {doctor.get('hospital_name', 'Independent Practice')}")
                                    st.markdown(f"**Experience:** {doctor['experience_years']} years")
                                    st.markdown(f"**Rating:** ⭐ {doctor['rating']}/5.0")
                                    st.markdown(f"**Consultation Fee:** ${doctor['consultation_fee']}")
                                    st.markdown(f"**Distance:** {doctor.get('distance', 'N/A'):.1f} km")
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
                            with st.container(border=True):
                                st.markdown(f"### {hospital['name']}")
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    st.markdown(f"**Address:** {hospital['address']}")
                                    st.markdown(f"**Specialties:** {hospital['specialties']}")
                                    st.markdown(f"**Capacity:** {hospital['capacity']} beds")
                                    st.markdown(f"**Emergency Beds:** {hospital['emergency_beds']}")
                                    st.markdown(f"**Phone:** {hospital['contact_phone']}")
                                
                                with col2:
                                    st.markdown(f"**Distance:** {hospital.get('distance', 'N/A'):.1f} km")
                                    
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
                                patient_id, doctor['id'], str(apt_date), 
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

else:
    st.error("Please login to access recommendations.")
    st.switch_page("pages/login.py")
