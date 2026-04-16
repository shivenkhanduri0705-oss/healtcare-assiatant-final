"""
emergency_dispatcher.py — AI-powered emergency dispatch system.

Provides:
  - Real-time incident monitoring
  - AI severity classification
  - Intelligent ambulance dispatch
  - Hospital capacity management
  - Live coordination dashboard
"""

import streamlit as st
import database as db
import ai_assistant as ai
from datetime import datetime, date
import time

st.set_page_config(
    page_title="Emergency Dispatcher",
    page_icon="🚑",
    layout="wide"
)

# Custom CSS for emergency dashboard
st.markdown("""
<style>
.emergency-critical {
    background: linear-gradient(135deg, #ff4444 0%, #cc0000 100%);
    color: white;
    padding: 15px;
    border-radius: 10px;
    text-align: center;
    font-weight: bold;
}
.emergency-urgent {
    background: linear-gradient(135deg, #ff8800 0%, #ff6600 100%);
    color: white;
    padding: 15px;
    border-radius: 10px;
    text-align: center;
    font-weight: bold;
}
.emergency-high {
    background: linear-gradient(135deg, #ffaa00 0%, #ff8800 100%);
    color: white;
    padding: 15px;
    border-radius: 10px;
    text-align: center;
    font-weight: bold;
}
.emergency-medium {
    background: linear-gradient(135deg, #ffcc00 0%, #ffaa00 100%);
    color: black;
    padding: 15px;
    border-radius: 10px;`
    text-align: center;
    font-weight: bold;
}
.emergency-low {
    background: linear-gradient(135deg, #44ff44 0%, #00cc00 100%);
    color: black;
    padding: 15px;
    border-radius: 10px;
    text-align: center;
    font-weight: bold;
}
.status-available {
    color: #00cc00;
    font-weight: bold;
}
.status-dispatched {
    color: #ff8800;
    font-weight: bold;
}
.status-responding {
    color: #ff6600;
    font-weight: bold;
}
.metric-card {
    background: white;
    padding: 20px;
    border-radius: 10px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    text-align: center;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'refresh_interval' not in st.session_state:
    st.session_state.refresh_interval = 5

def main():
    st.title("🚑 AI Emergency Dispatch Center")
    st.markdown("### Real-time Emergency Response Coordination System")
    
    # Auto-refresh controls
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("🔄 Refresh Now", type="primary"):
            st.rerun()
    with col2:
        st.session_state.refresh_interval = st.selectbox(
            "Auto-refresh (seconds)",
            [5, 10, 30, 60],
            index=0
        )
    with col3:
        st.info(f"🕐 Last updated: {datetime.now().strftime('%H:%M:%S')}")
    
    st.divider()
    
    # Main dashboard tabs
    tab_incidents, tab_ambulances, tab_hospitals, tab_new = st.tabs([
        "🚨 Active Incidents", "🚑 Ambulance Fleet", "🏥 Hospital Status", "➕ New Incident"
    ])
    
    # ── Tab 1: Active Incidents ───────────────────────────────────────────
    with tab_incidents:
        st.subheader("🚨 Active Emergency Incidents")
        
        active_incidents = db.get_active_incidents()
        
        if not active_incidents:
            st.success("✅ No active emergency incidents")
        else:
            for incident in active_incidents:
                severity_class = f"emergency-{incident['severity'].lower()}"
                
                with st.container():
                    st.markdown(f"""
                    <div class="{severity_class}">
                        <h3>🚨 {incident['severity']} PRIORITY</h3>
                        <p><strong>{incident['incident_type']}</strong> - {incident['description']}</p>
                        <p>📍 {incident['address']} | 📞 {incident['reporter_phone']}</p>
                        <p>👥 {incident['patient_count']} patient(s) | 🕐 {incident['created_at']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if incident['ambulance_number']:
                            st.markdown(f"**🚑 Ambulance:** {incident['ambulance_number']}")
                            st.markdown(f"**👨‍⚕️ Driver:** {incident['driver_name']}")
                        else:
                            st.warning("🚑 No ambulance assigned")
                    
                    with col2:
                        if incident['hospital_name']:
                            st.markdown(f"**🏥 Hospital:** {incident['hospital_name']}")
                        else:
                            st.warning("🏥 No hospital assigned")
                    
                    with col3:
                        if incident['response_time_seconds']:
                            response_min = incident['response_time_seconds'] // 60
                            response_sec = incident['response_time_seconds'] % 60
                            st.markdown(f"**⏱️ Response Time:** {response_min}m {response_sec}s")
                        
                        status_class = f"status-{incident['status']}"
                        st.markdown(f"**📊 Status:** <span class='{status_class}'>{incident['status'].upper()}</span>", 
                                   unsafe_allow_html=True)
                    
                    # AI Analysis
                    if incident['ai_analysis']:
                        with st.expander("🤖 AI Analysis", expanded=False):
                            st.info(incident['ai_analysis'])
                    
                    # Action buttons
                    col_assign, col_resolve = st.columns(2)
                    with col_assign:
                        if not incident['assigned_ambulance_id']:
                            if st.button(f"🚑 Dispatch Ambulance", key=f"dispatch_{incident['id']}"):
                                auto_dispatch_ambulance(incident)
                    with col_resolve:
                        if incident['status'] in ['dispatched', 'responding']:
                            if st.button(f"✅ Mark Resolved", key=f"resolve_{incident['id']}"):
                                resolve_incident(incident['id'])
                    
                    st.divider()
    
    # ── Tab 2: Ambulance Fleet ────────────────────────────────────────────
    with tab_ambulances:
        st.subheader("🚑 Ambulance Fleet Status")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("### 📊 Fleet Overview")
            available_ambulances = db.get_available_ambulances()
            all_ambulances = db.get_all_ambulances() if hasattr(db, 'get_all_ambulances') else available_ambulances
            
            st.metric("Available", len(available_ambulances), delta=None)
            st.metric("Total Fleet", len(all_ambulances), delta=None)
            
            # Ambulance status breakdown
            status_counts = {}
            for ambulance in all_ambulances:
                status = ambulance['status']
                status_counts[status] = status_counts.get(status, 0) + 1
            
            for status, count in status_counts.items():
                status_class = f"status-{status}"
                st.markdown(f"**<span class='{status_class}'>{status.title()}</span>:** {count}", 
                           unsafe_allow_html=True)
        
        with col2:
            st.markdown("### 🚑 Available Ambulances")
            
            if available_ambulances:
                for ambulance in available_ambulances:
                    with st.expander(f"🚑 {ambulance['vehicle_number']} - {ambulance['driver_name']}", expanded=False):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown(f"**📞 Phone:** {ambulance['phone']}")
                            st.markdown(f"**🚗 Type:** {ambulance['type'].title()}")
                        with col2:
                            st.markdown(f"**📍 Location:** {ambulance['lat']:.4f}, {ambulance['lng']:.4f}")
                            if ambulance['equipment']:
                                st.markdown(f"**🛠️ Equipment:** {ambulance['equipment']}")
            else:
                st.warning("⚠️ No ambulances available")
    
    # ── Tab 3: Hospital Status ─────────────────────────────────────────────
    with tab_hospitals:
        st.subheader("🏥 Hospital Capacity Status")
        
        hospitals = db.get_all_hospitals()
        
        if not hospitals:
            st.warning("⚠️ No hospitals in system")
        else:
            for hospital in hospitals:
                occupancy_rate = (hospital['current_occupancy'] / hospital['capacity']) * 100
                emergency_rate = (hospital['current_occupancy'] / hospital['emergency_beds']) * 100
                
                # Color coding based on availability
                if hospital['available_beds'] > 20:
                    availability_color = "🟢"
                elif hospital['available_beds'] > 10:
                    availability_color = "🟡"
                else:
                    availability_color = "🔴"
                
                with st.expander(f"{availability_color} {hospital['name']} ({hospital['available_beds']} beds available)", expanded=False):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**📍 Address:** {hospital['address']}")
                        st.markdown(f"**📞 Contact:** {hospital['contact_phone']}")
                        st.markdown(f"**🏥 Capacity:** {hospital['capacity']}")
                    with col2:
                        st.markdown(f"**🛏️ Current Occupancy:** {hospital['current_occupancy']}")
                        st.markdown(f"**🚨 Emergency Beds:** {hospital['emergency_beds']}")
                        st.markdown(f"**✅ Available:** {hospital['available_beds']}")
                    
                    # Occupancy progress bars
                    st.markdown("**📊 Occupancy Rate**")
                    st.progress(occupancy_rate / 100, text=f"{occupancy_rate:.1f}%")
                    
                    st.markdown("**🚨 Emergency Capacity Usage**")
                    st.progress(emergency_rate / 100, text=f"{emergency_rate:.1f}%")
                    
                    if hospital['specialties']:
                        st.markdown(f"**🩺 Specialties:** {hospital['specialties']}")
    
    # ── Tab 4: New Incident ───────────────────────────────────────────────
    with tab_new:
        st.subheader("➕ Report New Emergency Incident")
        
        with st.form("new_incident_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                incident_type = st.selectbox(
                    "Incident Type *",
                    ["Car Accident", "Medical Emergency", "Fire", "Fall", "Cardiac Arrest", 
                     "Stroke", "Trauma", "Overdose", "Other"]
                )
                patient_count = st.number_input(
                    "Number of Patients *", min_value=1, max_value=20, value=1
                )
                reporter_name = st.text_input(
                    "Your Name *", placeholder="John Doe"
                )
            
            with col2:
                reporter_phone = st.text_input(
                    "Your Phone *", placeholder="+1-555-0123"
                )
                incident_address = st.text_input(
                    "Incident Location *", placeholder="123 Main St, City, State"
                )
            
            # Get location (simplified - in real app would use geocoding)
            lat = st.number_input("Latitude", value=40.7128, format="%.6f")
            lng = st.number_input("Longitude", value=-74.0060, format="%.6f")
            
            description = st.text_area(
                "Incident Description *",
                placeholder="Describe what happened, injuries, etc.",
                height=100
            )
            
            injuries = st.text_area(
                "Injuries Observed (Optional)",
                placeholder="Describe any visible injuries...",
                height=80
            )
            
            submitted = st.form_submit_button("🚨 Report Emergency", type="primary", use_container_width=True)
            
            if submitted:
                if not all([incident_type, reporter_name, reporter_phone, incident_address, description]):
                    st.error("Please fill in all required fields")
                else:
                    # AI classify severity
                    with st.spinner("🤖 AI is analyzing incident severity..."):
                        try:
                            severity_analysis = ai.classify_emergency_severity(
                                incident_type, description, patient_count, 
                                injuries, st.session_state.get('model', None)
                            )
                            
                            # Create incident
                            incident_id = db.create_emergency_incident(
                                incident_type, severity_analysis['severity'], description,
                                reporter_name, reporter_phone, lat, lng, 
                                incident_address, patient_count, injuries,
                                severity_analysis['reasoning']
                            )
                            
                            # Auto-dispatch if critical/urgent
                            if severity_analysis['severity'] in ['CRITICAL', 'URGENT']:
                                auto_dispatch_ambulance({
                                    'id': incident_id,
                                    'lat': lat,
                                    'lng': lng,
                                    'severity': severity_analysis['severity'],
                                    'patient_count': patient_count,
                                    'ai_analysis': severity_analysis['reasoning']
                                })
                            
                            st.success(f"✅ Emergency reported successfully! Severity: {severity_analysis['severity']}")
                            st.rerun()
                            
                        except Exception as e:
                            st.error(f"Error processing incident: {e}")

def auto_dispatch_ambulance(incident):
    """Automatically dispatch best ambulance for an incident."""
    try:
        dispatch_result = ai.find_best_ambulance_dispatch(
            incident['lat'], incident['lng'], 
            incident['severity'], incident['patient_count'],
            incident.get('ai_analysis', '')
        )
        
        if dispatch_result['success']:
            db.assign_ambulance_to_incident(
                incident['id'],
                dispatch_result['ambulance']['id'],
                dispatch_result['hospital']['id']
            )
            
            st.success(f"""
            🚑 **Auto-Dispatch Successful!**
            - Ambulance: {dispatch_result['ambulance']['vehicle_number']}
            - Driver: {dispatch_result['ambulance']['driver_name']}
            - Hospital: {dispatch_result['hospital']['name']}
            - ETA: {dispatch_result['estimated_eta']} minutes
            """)
        else:
            st.error(f"❌ Dispatch failed: {dispatch_result['message']}")
    except Exception as e:
        st.error(f"Dispatch error: {e}")

def resolve_incident(incident_id):
    """Mark an incident as resolved."""
    try:
        # Calculate response time (simplified)
        response_time = 300  # 5 minutes default
        
        db.resolve_incident(incident_id, response_time)
        st.success("✅ Incident marked as resolved")
        st.rerun()
    except Exception as e:
        st.error(f"Error resolving incident: {e}")

# Auto-refresh
if st.session_state.refresh_interval > 0:
    time.sleep(st.session_state.refresh_interval)
    st.rerun()

if __name__ == "__main__":
    main()
