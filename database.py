"""
database.py — SQLite data layer for the AI Healthcare application.
Handles all CRUD operations for patients, diagnoses, and consultations.
"""
import sqlite3
from contextlib import contextmanager

DB_PATH = "healthcare.db"


@contextmanager
def _db():
    """Context manager that opens a connection, commits, and closes cleanly."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Schema & Seed ──────────────────────────────────────────────────────────────

def init_db():
    """Create tables if they don't exist and seed mock data on first run."""
    with _db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS patients (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                age         INTEGER NOT NULL,
                gender      TEXT    NOT NULL,
                blood_type  TEXT    DEFAULT 'Unknown',
                allergies   TEXT    DEFAULT 'None',
                contact     TEXT    DEFAULT '',
                address     TEXT    DEFAULT '',
                city        TEXT    DEFAULT '',
                state       TEXT    DEFAULT '',
                lat         REAL    DEFAULT 0.0,
                lng         REAL    DEFAULT 0.0,
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS diagnoses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id  INTEGER NOT NULL REFERENCES patients(id),
                date        TEXT    NOT NULL,
                doctor_name TEXT    NOT NULL,
                diagnosis   TEXT    NOT NULL,
                medications TEXT    DEFAULT '',
                notes       TEXT    DEFAULT '',
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS consultations (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id  INTEGER NOT NULL REFERENCES patients(id),
                type        TEXT    NOT NULL DEFAULT 'chat',
                query       TEXT    NOT NULL,
                response    TEXT    NOT NULL,
                timestamp   TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS doctors (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                specialty   TEXT    NOT NULL,
                hospital_id INTEGER REFERENCES hospitals(id),
                phone       TEXT    DEFAULT '',
                email       TEXT    DEFAULT '',
                experience_years INTEGER DEFAULT 0,
                rating      REAL    DEFAULT 0.0,
                consultation_fee INTEGER DEFAULT 0,
                available_days TEXT    DEFAULT '',
                available_hours TEXT   DEFAULT '',
                lat         REAL    DEFAULT 0.0,
                lng         REAL    DEFAULT 0.0,
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS doctor_schedule (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                doctor_id   INTEGER NOT NULL REFERENCES doctors(id),
                day_of_week INTEGER NOT NULL, -- 0=Sunday, 1=Monday, etc.
                start_time  TEXT    NOT NULL, -- HH:MM format
                end_time    TEXT    NOT NULL, -- HH:MM format
                max_patients INTEGER DEFAULT 1,
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS appointments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id  INTEGER NOT NULL REFERENCES patients(id),
                doctor_id   INTEGER REFERENCES doctors(id),
                doctor_name TEXT    NOT NULL,
                specialty   TEXT    NOT NULL,
                date        TEXT    NOT NULL,
                time        TEXT    NOT NULL,
                duration    INTEGER DEFAULT 30,
                reason      TEXT    DEFAULT '',
                status      TEXT    DEFAULT 'scheduled',
                notes       TEXT    DEFAULT '',
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS medical_reports (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id  INTEGER NOT NULL REFERENCES patients(id),
                report_type TEXT    NOT NULL,
                doctor_name TEXT    NOT NULL,
                report_date TEXT    NOT NULL,
                original_text TEXT  NOT NULL,
                ai_summary  TEXT    DEFAULT '',
                key_findings TEXT   DEFAULT '',
                medications TEXT     DEFAULT '',
                medical_terms TEXT   DEFAULT '',
                follow_up    TEXT    DEFAULT '',
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS hospitals (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL UNIQUE,
                address     TEXT    NOT NULL,
                lat         REAL    NOT NULL,
                lng         REAL    NOT NULL,
                capacity    INTEGER DEFAULT 100,
                current_occupancy INTEGER DEFAULT 0,
                emergency_beds INTEGER DEFAULT 10,
                emergency_available INTEGER DEFAULT 10,
                specialties TEXT    DEFAULT '',
                contact_phone TEXT   DEFAULT '',
                created_at  TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS ambulances (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_number TEXT   NOT NULL UNIQUE,
                driver_name  TEXT    NOT NULL,
                phone        TEXT    NOT NULL,
                lat          REAL    DEFAULT 0.0,
                lng          REAL    DEFAULT 0.0,
                status       TEXT    DEFAULT 'available',
                type         TEXT    DEFAULT 'basic',
                equipment    TEXT    DEFAULT '',
                current_hospital_id INTEGER DEFAULT NULL,
                last_maintenance TEXT DEFAULT '',
                created_at   TEXT    DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS emergency_incidents (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_type TEXT    NOT NULL,
                severity     TEXT    NOT NULL,
                description  TEXT    NOT NULL,
                reporter_name TEXT    NOT NULL,
                reporter_phone TEXT    NOT NULL,
                lat          REAL    NOT NULL,
                lng          REAL    NOT NULL,
                address      TEXT    NOT NULL,
                patient_count INTEGER DEFAULT 1,
                injuries     TEXT    DEFAULT '',
                assigned_ambulance_id INTEGER DEFAULT NULL,
                assigned_hospital_id INTEGER DEFAULT NULL,
                status       TEXT    DEFAULT 'pending',
                response_time_seconds INTEGER DEFAULT NULL,
                ai_analysis TEXT    DEFAULT '',
                created_at   TEXT    DEFAULT (datetime('now')),
                resolved_at  TEXT    DEFAULT NULL
            );
        """)
        
        # Check if we need to migrate existing patients to add location fields
        try:
            # Check if location columns exist
            columns = conn.execute("PRAGMA table_info(patients)").fetchall()
            has_lat = any(col['name'] == 'lat' for col in columns)
            has_lng = any(col['name'] == 'lng' for col in columns)
            
            if not has_lat or not has_lng:
                # Add missing columns
                if not has_lat:
                    conn.execute("ALTER TABLE patients ADD COLUMN lat REAL DEFAULT 0.0")
                if not has_lng:
                    conn.execute("ALTER TABLE patients ADD COLUMN lng REAL DEFAULT 0.0")
                conn.commit()
        except Exception:
            pass  # Ignore errors, columns might already exist
        
        # Check if we need to migrate appointments to add doctor_id
        try:
            columns = conn.execute("PRAGMA table_info(appointments)").fetchall()
            has_doctor_id = any(col['name'] == 'doctor_id' for col in columns)
            
            if not has_doctor_id:
                conn.execute("ALTER TABLE appointments ADD COLUMN doctor_id INTEGER REFERENCES doctors(id)")
                conn.commit()
        except Exception:
            pass  # Ignore errors, column might already exist
        
        if conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0] == 0:
            _seed(conn)


def _seed(conn):
    """Insert mock data for demonstration purposes."""
    # Add patients with location data
    patients = [
        ("Alice Johnson", 34, "Female", "A+",  "Penicillin",      "alice.j@example.com", "123 Main St", "New York", "NY", 40.7128, -74.0060),
        ("Bob Martinez", 52, "Male",   "O-",  "None",            "bob.m@example.com", "456 Oak Ave", "New York", "NY", 40.7589, -73.9851),
    ]
    conn.executemany(
        "INSERT INTO patients (name, age, gender, blood_type, allergies, contact, address, city, state, lat, lng) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        patients,
    )
    
    # Add hospitals
    hospitals = [
        ("City General Hospital", "123 Main St, City", 40.7128, -74.0060, 200, 20, "Emergency, Trauma, Cardiology", "555-0101"),
        ("St. Mary's Medical Center", "456 Oak Ave, City", 40.7589, -73.9851, 150, 15, "Emergency, Pediatrics", "555-0102"),
        ("Memorial Regional Hospital", "789 Pine St, City", 40.6500, -73.9500, 300, 30, "Emergency, Surgery, ICU", "555-0103"),
    ]
    conn.executemany(
        "INSERT INTO hospitals (name, address, lat, lng, capacity, emergency_beds, specialties, contact_phone) VALUES (?,?,?,?,?,?,?)",
        hospitals,
    )
    
    # Add ambulances
    ambulances = [
        ("AMB-001", "John Smith", "555-1001", 40.7128, -74.0060, "basic", "First aid kit, oxygen"),
        ("AMB-002", "Sarah Johnson", "555-1002", 40.7589, -73.9851, "advanced", "Advanced life support, defibrillator"),
        ("AMB-003", "Mike Davis", "555-1003", 40.6500, -73.9500, "critical", "Critical care, ventilator, cardiac monitor"),
    ]
    conn.executemany(
        "INSERT INTO ambulances (vehicle_number, driver_name, phone, lat, lng, type, equipment) VALUES (?,?,?,?,?,?)",
        ambulances,
    )

    patients = [
        ("Carol White",   27, "Female", "B+",  "Aspirin, Pollen", "carol.w@example.com", "789 Pine St", "New York", "NY", 40.6500, -73.9500),
        ("David Chen",    45, "Male",   "AB+", "Sulfa drugs",     "david.c@example.com", "321 Elm St", "New York", "NY", 40.7580, -73.9855),
    ]
    conn.executemany(
        "INSERT INTO patients (name, age, gender, blood_type, allergies, contact, address, city, state, lat, lng) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        patients,
    )

    # (patient_id, date, doctor_name, diagnosis, medications, notes)
    diagnoses = [
        # Alice (id 1)
        (1, "2025-08-14", "Dr. Emily Smith",
         "Type 2 Diabetes Mellitus",
         "Metformin 500mg twice daily",
         "HbA1c target < 7%. Monitor blood sugar daily. Follow-up in 3 months."),
        (1, "2026-01-10", "Dr. Emily Smith",
         "Essential Hypertension",
         "Lisinopril 10mg once daily",
         "DASH diet recommended. Sodium intake < 2 g/day. BP target < 130/80 mmHg."),
        # Bob (id 2)
        (2, "2025-07-22", "Dr. Raj Patel",
         "Chronic Lower Back Pain",
         "Ibuprofen 400mg as needed (max 3x daily), Cyclobenzaprine 5mg at bedtime",
         "Physical therapy 3x/week for 6 weeks. Avoid heavy lifting > 10 lbs."),
        (2, "2026-02-28", "Dr. Lisa Nguyen",
         "Hyperlipidemia",
         "Atorvastatin 20mg at bedtime",
         "Low-fat, high-fiber diet. Repeat lipid panel in 12 weeks."),
        # Carol (id 3)
        (3, "2026-01-05", "Dr. James Lee",
         "Seasonal Allergic Rhinitis",
         "Cetirizine 10mg once daily, Fluticasone nasal spray 2 sprays each nostril daily",
         "Reduce outdoor exposure on high-pollen days. Keep windows closed."),
        (3, "2026-03-01", "Dr. James Lee",
         "Vitamin D Deficiency",
         "Vitamin D3 2000 IU once daily with meals",
         "Recheck 25-OH Vitamin D in 3 months. Aim for 15-20 min of sunlight daily."),
        # David (id 4)
        (4, "2025-12-15", "Dr. Maria Torres",
         "Gastroesophageal Reflux Disease (GERD)",
         "Omeprazole 20mg 30 minutes before breakfast",
         "Avoid spicy foods, caffeine, alcohol, and meals within 3 hours of bedtime."),
        (4, "2026-02-20", "Dr. Maria Torres",
         "Mild Anxiety Disorder",
         "Escitalopram 10mg once daily",
         "Follow-up in 4 weeks. Referred to therapist for cognitive behavioural therapy (CBT)."),
    ]
    conn.executemany(
        "INSERT INTO diagnoses (patient_id, date, doctor_name, diagnosis, medications, notes)"
        " VALUES (?,?,?,?,?,?)",
        diagnoses,
    )
    
    # Add doctors
    doctors = [
        ("Dr. Emily Smith", "General Practitioner", 1, "555-0101", "emily.smith@email.com", 15, 4.8, 150, "Mon,Tue,Wed,Thu,Fri", "09:00-17:00", 40.7128, -74.0060),
        ("Dr. Raj Patel", "Cardiologist", 1, "555-0102", "raj.patel@email.com", 20, 4.9, 250, "Mon,Tue,Thu,Fri", "08:00-16:00", 40.7128, -74.0060),
        ("Dr. Lisa Nguyen", "Endocrinologist", 2, "555-0103", "lisa.nguyen@email.com", 12, 4.7, 200, "Mon,Wed,Thu,Fri", "09:00-17:00", 40.7589, -73.9851),
        ("Dr. James Lee", "Allergist", 2, "555-0104", "james.lee@email.com", 8, 4.6, 180, "Tue,Wed,Thu,Fri", "10:00-18:00", 40.7589, -73.9851),
        ("Dr. Maria Torres", "Gastroenterologist", 3, "555-0105", "maria.torres@email.com", 18, 4.8, 220, "Mon,Tue,Wed,Thu", "08:00-16:00", 40.6500, -73.9500),
    ]
    conn.executemany(
        "INSERT INTO doctors (name, specialty, hospital_id, phone, email, experience_years, rating, consultation_fee, available_days, available_hours, lat, lng) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        doctors,
    )
    
    # Add doctor schedules
    schedules = [
        # Dr. Emily Smith (id 1) - Mon-Fri 9-5
        (1, 1, "09:00", "17:00", 4),  # Monday
        (1, 2, "09:00", "17:00", 4),  # Tuesday
        (1, 3, "09:00", "17:00", 4),  # Wednesday
        (1, 4, "09:00", "17:00", 4),  # Thursday
        (1, 5, "09:00", "17:00", 4),  # Friday
        
        # Dr. Raj Patel (id 2) - Mon,Tue,Thu,Fri 8-4
        (2, 1, "08:00", "16:00", 3),  # Monday
        (2, 2, "08:00", "16:00", 3),  # Tuesday
        (2, 4, "08:00", "16:00", 3),  # Thursday
        (2, 5, "08:00", "16:00", 3),  # Friday
        
        # Dr. Lisa Nguyen (id 3) - Mon,Wed,Thu,Fri 9-5
        (3, 1, "09:00", "17:00", 3),  # Monday
        (3, 3, "09:00", "17:00", 3),  # Wednesday
        (3, 4, "09:00", "17:00", 3),  # Thursday
        (3, 5, "09:00", "17:00", 3),  # Friday
    ]
    conn.executemany(
        "INSERT INTO doctor_schedule (doctor_id, day_of_week, start_time, end_time, max_patients) VALUES (?,?,?,?,?)",
        schedules,
    )


# ── Patients ───────────────────────────────────────────────────────────────────

def get_all_patients():
    with _db() as conn:
        return conn.execute("SELECT * FROM patients ORDER BY name").fetchall()


def get_patient(patient_id: int):
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM patients WHERE id=?", (patient_id,)
        ).fetchone()


def add_patient(name: str, age: int, gender: str,
                blood_type: str, allergies: str, contact: str,
                address: str = '', city: str = '', state: str = '',
                lat: float = 0.0, lng: float = 0.0):
    with _db() as conn:
        conn.execute(
            "INSERT INTO patients (name, age, gender, blood_type, allergies, contact, address, city, state, lat, lng)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (name, age, gender, blood_type, allergies, contact, address, city, state, lat, lng),
        )


# ── Diagnoses ──────────────────────────────────────────────────────────────────

def get_patient_diagnoses(patient_id: int):
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM diagnoses WHERE patient_id=? ORDER BY date DESC",
            (patient_id,),
        ).fetchall()


def add_diagnosis(patient_id: int, date: str, doctor_name: str,
                  diagnosis: str, medications: str, notes: str):
    with _db() as conn:
        conn.execute(
            "INSERT INTO diagnoses"
            " (patient_id, date, doctor_name, diagnosis, medications, notes)"
            " VALUES (?,?,?,?,?,?)",
            (patient_id, date, doctor_name, diagnosis, medications, notes),
        )


# ── Consultations ──────────────────────────────────────────────────────────────

def get_patient_consultations(patient_id: int):
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM consultations WHERE patient_id=? ORDER BY timestamp DESC",
            (patient_id,),
        ).fetchall()


def save_consultation(patient_id: int, query: str,
                      response: str, type_: str = "chat"):
    with _db() as conn:
        conn.execute(
            "INSERT INTO consultations (patient_id, type, query, response)"
            " VALUES (?,?,?,?)",
            (patient_id, type_, query, response),
        )


def patient_login(patient_email: str):
    with _db() as conn:
        return conn.execute(
            "SELECT id FROM patients WHERE contact=?", (patient_email,)
        ).fetchone()

# ── Stats ──────────────────────────────────────────────────────────────────────

def get_stats():
    """Return (total_patients, total_diagnoses, total_consultations, total_appointments)."""
    with _db() as conn:
        n_p = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        n_d = conn.execute("SELECT COUNT(*) FROM diagnoses").fetchone()[0]
        n_c = conn.execute("SELECT COUNT(*) FROM consultations").fetchone()[0]
        n_a = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
        return n_p, n_d, n_c, n_a


# ── Appointments ───────────────────────────────────────────────────────────────

def get_patient_appointments(patient_id: int):
    """Get all appointments for a patient, ordered by date and time."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM appointments WHERE patient_id=? ORDER BY date, time",
            (patient_id,),
        ).fetchall()


def get_upcoming_appointments(patient_id: int):
    """Get upcoming appointments for a patient."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM appointments WHERE patient_id=? AND date >= date('now') AND status='scheduled' ORDER BY date, time",
            (patient_id,),
        ).fetchall()


def add_appointment(patient_id: int, doctor_name: str, specialty: str,
                   date: str, time: str, duration: int = 30, 
                   reason: str = '', notes: str = ''):
    """Add a new appointment for a patient."""
    with _db() as conn:
        # Try to find doctor by name and specialty
        doctor = conn.execute(
            "SELECT id FROM doctors WHERE name=? AND specialty=?",
            (doctor_name, specialty),
        ).fetchone()
        
        doctor_id = doctor['id'] if doctor else None
        
        conn.execute(
            "INSERT INTO appointments"
            " (patient_id, doctor_id, doctor_name, specialty, date, time, duration, reason, notes) VALUES (?,?,?,?,?,?,?,?,?)",
            (patient_id, doctor_id, doctor_name, specialty, date, time, duration, reason, notes),
        )


def update_appointment_status(appointment_id: int, status: str):
    """Update appointment status (scheduled, completed, cancelled)."""
    with _db() as conn:
        conn.execute(
            "UPDATE appointments SET status=? WHERE id=?",
            (status, appointment_id),
        )


def delete_appointment(appointment_id: int):
    """Delete an appointment."""
    with _db() as conn:
        conn.execute("DELETE FROM appointments WHERE id=?", (appointment_id,))


def get_available_doctors():
    """Get list of available doctors and their specialties from database."""
    with _db() as conn:
        doctors = conn.execute(
            "SELECT name, specialty FROM doctors ORDER BY name"
        ).fetchall()
        return [(doc['name'], doc['specialty']) for doc in doctors]


def get_upcoming_reminders(patient_id: int):
    """Get upcoming appointment reminders for the next 7 days."""
    with _db() as conn:
        return conn.execute(
            """SELECT * FROM appointments 
               WHERE patient_id=? AND date >= date('now') AND date <= date('now', '+7 days')
               AND status='scheduled' 
               ORDER BY date, time""",
            (patient_id,),
        ).fetchall()


def get_appointment_reminders():
    """Get all appointments that need reminders (within 24-48 hours)."""
    with _db() as conn:
        return conn.execute(
            """SELECT a.*, p.name, p.contact 
               FROM appointments a
               JOIN patients p ON a.patient_id = p.id
               WHERE a.date >= date('now') 
               AND a.date <= date('now', '+2 days')
               AND a.status = 'scheduled'
               ORDER BY a.date, a.time""",
        ).fetchall()


def create_reminder_message(appointment):
    """Create a personalized reminder message for an appointment."""
    from datetime import datetime, timedelta
    
    apt_date = datetime.strptime(appointment['date'], '%Y-%m-%d').date()
    today = datetime.now().date()
    days_until = (apt_date - today).days
    
    if days_until == 0:
        time_prefix = "Today"
    elif days_until == 1:
        time_prefix = "Tomorrow"
    else:
        time_prefix = f"In {days_until} days"
    
    message = f"""🔔 **Appointment Reminder**

📅 **When:** {time_prefix} ({appointment['date']}) at {appointment['time']}
👨‍⚕️ **Doctor:** {appointment['doctor_name']} ({appointment['specialty']})
⏱️ **Duration:** {appointment['duration']} minutes
🎯 **Reason:** {appointment['reason']}

💡 **Preparation Tips:**
- Arrive 15 minutes early
- Bring your insurance card and ID
- List any medications you're currently taking
- Write down questions for the doctor

📱 **Need to reschedule?** Contact the clinic or use the app to book a new time.
"""
    return message


# ── Medical Reports ──────────────────────────────────────────────────────────────

def add_medical_report(patient_id: int, report_type: str, doctor_name: str,
                      report_date: str, original_text: str, ai_summary: str = '',
                      key_findings: str = '', medications: str = '', 
                      medical_terms: str = '', follow_up: str = ''):
    """Add a new medical report with AI analysis."""
    with _db() as conn:
        conn.execute(
            "INSERT INTO medical_reports"
            " (patient_id, report_type, doctor_name, report_date, original_text, ai_summary, key_findings, medications, medical_terms, follow_up)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (patient_id, report_type, doctor_name, report_date, original_text, ai_summary, key_findings, medications, medical_terms, follow_up),
        )


def get_patient_reports(patient_id: int):
    """Get all medical reports for a patient, ordered by date."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM medical_reports WHERE patient_id=? ORDER BY report_date DESC",
            (patient_id,),
        ).fetchall()


def get_report(report_id: int):
    """Get a specific medical report by ID."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM medical_reports WHERE id=?",
            (report_id,),
        ).fetchone()


def update_report_ai_analysis(report_id: int, ai_summary: str, key_findings: str,
                            medications: str, medical_terms: str, follow_up: str):
    """Update a report with AI analysis results."""
    with _db() as conn:
        conn.execute(
            "UPDATE medical_reports SET ai_summary=?, key_findings=?, medications=?, medical_terms=?, follow_up=? WHERE id=?",
            (ai_summary, key_findings, medications, medical_terms, follow_up, report_id),
        )


# ── Emergency Management ────────────────────────────────────────────────────────────────

def add_hospital(name: str, address: str, lat: float, lng: float, 
                capacity: int = 100, emergency_beds: int = 10, 
                specialties: str = '', contact_phone: str = ''):
    """Add a new hospital to the system."""
    with _db() as conn:
        conn.execute(
            "INSERT INTO hospitals (name, address, lat, lng, capacity, emergency_beds, specialties, contact_phone)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (name, address, lat, lng, capacity, emergency_beds, specialties, contact_phone),
        )


def get_all_hospitals():
    """Get all hospitals with their current capacity."""
    with _db() as conn:
        return conn.execute(
            """SELECT h.*, (h.emergency_beds - h.current_occupancy) as available_beds 
               FROM hospitals h ORDER BY h.name""",
        ).fetchall()


def update_hospital_occupancy(hospital_id: int, occupancy_change: int):
    """Update hospital occupancy."""
    with _db() as conn:
        conn.execute(
            "UPDATE hospitals SET current_occupancy = current_occupancy + ? WHERE id = ?",
            (occupancy_change, hospital_id),
        )


def add_ambulance(vehicle_number: str, driver_name: str, phone: str,
                lat: float = 0.0, lng: float = 0.0, 
                type: str = 'basic', equipment: str = ''):
    """Add a new ambulance to the fleet."""
    with _db() as conn:
        conn.execute(
            "INSERT INTO ambulances (vehicle_number, driver_name, phone, lat, lng, type, equipment)"
            " VALUES (?,?,?,?,?,?)",
            (vehicle_number, driver_name, phone, lat, lng, type, equipment),
        )


def get_available_ambulances():
    """Get all available ambulances."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM ambulances WHERE status = 'available' ORDER BY vehicle_number",
        ).fetchall()


def update_ambulance_status(ambulance_id: int, status: str, lat: float = None, lng: float = None, hospital_id: int = None):
    """Update ambulance status and location."""
    with _db() as conn:
        if lat is not None and lng is not None:
            conn.execute(
                "UPDATE ambulances SET status=?, lat=?, lng=?, current_hospital_id=? WHERE id=?",
                (status, lat, lng, hospital_id, ambulance_id),
            )
        else:
            conn.execute(
                "UPDATE ambulances SET status=?, current_hospital_id=? WHERE id=?",
                (status, hospital_id, ambulance_id),
            )


def create_emergency_incident(incident_type: str, severity: str, description: str,
                            reporter_name: str, reporter_phone: str, 
                            lat: float, lng: float, address: str,
                            patient_count: int = 1, injuries: str = '',
                            ai_analysis: str = ''):
    """Create a new emergency incident."""
    with _db() as conn:
        cursor = conn.execute(
            """INSERT INTO emergency_incidents 
               (incident_type, severity, description, reporter_name, reporter_phone, 
                lat, lng, address, patient_count, injuries, ai_analysis)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (incident_type, severity, description, reporter_name, reporter_phone,
             lat, lng, address, patient_count, injuries, ai_analysis),
        )
        return cursor.lastrowid


def get_active_incidents():
    """Get all active emergency incidents."""
    with _db() as conn:
        return conn.execute(
            """SELECT ei.*, a.vehicle_number as ambulance_number, a.driver_name, 
                      h.name as hospital_name
               FROM emergency_incidents ei
               LEFT JOIN ambulances a ON ei.assigned_ambulance_id = a.id
               LEFT JOIN hospitals h ON ei.assigned_hospital_id = h.id
               WHERE ei.status IN ('pending', 'dispatched', 'responding')
               ORDER BY ei.created_at DESC""",
        ).fetchall()


def assign_ambulance_to_incident(incident_id: int, ambulance_id: int, hospital_id: int):
    """Assign an ambulance and hospital to an incident."""
    with _db() as conn:
        conn.execute(
            """UPDATE emergency_incidents 
               SET assigned_ambulance_id=?, assigned_hospital_id=?, status='dispatched'
               WHERE id=?""",
            (ambulance_id, hospital_id, incident_id),
        )
        conn.execute(
            "UPDATE ambulances SET status='dispatched' WHERE id=?",
            (ambulance_id,),
        )


def resolve_incident(incident_id: int, response_time_seconds: int):
    """Mark an incident as resolved and update hospital occupancy."""
    with _db() as conn:
        incident = conn.execute(
            "SELECT assigned_hospital_id, patient_count FROM emergency_incidents WHERE id=?",
            (incident_id,),
        ).fetchone()
        
        if incident and incident['assigned_hospital_id']:
            # Update hospital occupancy
            update_hospital_occupancy(incident['assigned_hospital_id'], incident['patient_count'])
            
            # Free up ambulance
            ambulance = conn.execute(
                "SELECT assigned_ambulance_id FROM emergency_incidents WHERE id=?",
                (incident_id,),
            ).fetchone()
            if ambulance and ambulance['assigned_ambulance_id']:
                conn.execute(
                    "UPDATE ambulances SET status='available', current_hospital_id=? WHERE id=?",
                    (incident['assigned_hospital_id'], ambulance['assigned_ambulance_id']),
                )
        
        conn.execute(
            """UPDATE emergency_incidents 
               SET status='resolved', response_time_seconds=?, resolved_at=datetime('now')
               WHERE id=?""",
            (response_time_seconds, incident_id),
        )


def get_all_ambulances():
    """Get all ambulances in the fleet."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM ambulances ORDER BY vehicle_number",
        ).fetchall()


# ── Doctors & Hospitals ─────────────────────────────────────────────────────────────

def get_all_doctors():
    """Get all doctors with their hospital information."""
    with _db() as conn:
        return conn.execute(
            """SELECT d.*, h.name as hospital_name, h.address as hospital_address
               FROM doctors d 
               LEFT JOIN hospitals h ON d.hospital_id = h.id 
               ORDER BY d.name""",
        ).fetchall()


def get_doctors_by_specialty(specialty: str):
    """Get doctors by specialty."""
    with _db() as conn:
        return conn.execute(
            """SELECT d.*, h.name as hospital_name, h.address as hospital_address
               FROM doctors d 
               LEFT JOIN hospitals h ON d.hospital_id = h.id 
               WHERE d.specialty LIKE ? 
               ORDER BY d.rating DESC""",
            (f"%{specialty}%",),
        ).fetchall()


def get_doctor_schedule(doctor_id: int):
    """Get doctor's weekly schedule."""
    with _db() as conn:
        return conn.execute(
            "SELECT * FROM doctor_schedule WHERE doctor_id=? ORDER BY day_of_week",
            (doctor_id,),
        ).fetchall()


def get_doctor_availability(doctor_id: int, date: str):
    """Get available time slots for a doctor on a specific date."""
    import datetime
    
    # Convert date string to datetime object
    date_obj = datetime.datetime.strptime(date, '%Y-%m-%d')
    day_of_week = date_obj.weekday()  # 0=Monday, 6=Sunday
    # Convert to Sunday=0 format for our database
    day_of_week = (day_of_week + 1) % 7
    
    with _db() as conn:
        # Get doctor's schedule for this day
        schedule = conn.execute(
            "SELECT * FROM doctor_schedule WHERE doctor_id=? AND day_of_week=?",
            (doctor_id, day_of_week),
        ).fetchone()
        
        if not schedule:
            return []
        
        # Get existing appointments for this date
        existing = conn.execute(
            "SELECT time FROM appointments WHERE doctor_id=? AND date=? AND status='scheduled'",
            (doctor_id, date),
        ).fetchall()
    
    # Generate available time slots
    available_slots = []
    start_time = datetime.datetime.strptime(schedule['start_time'], '%H:%M')
    end_time = datetime.datetime.strptime(schedule['end_time'], '%H:%M')
    
    # Generate 30-minute slots
    current_time = start_time
    while current_time + datetime.timedelta(minutes=30) <= end_time:
        time_str = current_time.strftime('%H:%M')
        
        # Check if this slot is already booked
        is_booked = any(apt['time'] == time_str for apt in existing)
        
        if not is_booked:
            available_slots.append(time_str)
        
        current_time += datetime.timedelta(minutes=30)
    
    return available_slots


def find_nearby_doctors(patient_lat: float, patient_lng: float, 
                       specialty: str = None, max_distance: float = 50.0):
    """Find doctors near the patient location, optionally filtered by specialty."""
    with _db() as conn:
        if specialty:
            query = """
                SELECT d.*, h.name as hospital_name, h.address as hospital_address,
                       h.lat as hospital_lat, h.lng as hospital_lng,
                       CASE 
                           WHEN d.lat != 0 AND d.lng != 0 THEN 
                               (6371 * acos(cos(radians(?)) * cos(radians(d.lat)) * 
                               cos(radians(d.lng) - radians(?)) + sin(radians(?)) * 
                               sin(radians(d.lat))))
                           WHEN h.lat != 0 AND h.lng != 0 THEN 
                               (6371 * acos(cos(radians(?)) * cos(radians(h.lat)) * 
                               cos(radians(h.lng) - radians(?)) + sin(radians(?)) * 
                               sin(radians(h.lat))))
                           ELSE 99999
                       END as distance
                FROM doctors d 
                LEFT JOIN hospitals h ON d.hospital_id = h.id 
                WHERE d.specialty LIKE ?
                HAVING distance < ?
                ORDER BY distance, d.rating DESC
            """
            return conn.execute(query, 
                (patient_lat, patient_lng, patient_lat, patient_lat, patient_lng, patient_lat, 
                 f"%{specialty}%", max_distance)).fetchall()
        else:
            query = """
                SELECT d.*, h.name as hospital_name, h.address as hospital_address,
                       h.lat as hospital_lat, h.lng as hospital_lng,
                       CASE 
                           WHEN d.lat != 0 AND d.lng != 0 THEN 
                               (6371 * acos(cos(radians(?)) * cos(radians(d.lat)) * 
                               cos(radians(d.lng) - radians(?)) + sin(radians(?)) * 
                               sin(radians(d.lat))))
                           WHEN h.lat != 0 AND h.lng != 0 THEN 
                               (6371 * acos(cos(radians(?)) * cos(radians(h.lat)) * 
                               cos(radians(h.lng) - radians(?)) + sin(radians(?)) * 
                               sin(radians(h.lat))))
                           ELSE 99999
                       END as distance
                FROM doctors d 
                LEFT JOIN hospitals h ON d.hospital_id = h.id 
                HAVING distance < ?
                ORDER BY distance, d.rating DESC
            """
            return conn.execute(query, 
                (patient_lat, patient_lng, patient_lat, patient_lat, patient_lng, patient_lat, 
                 max_distance)).fetchall()


def find_nearby_hospitals(patient_lat: float, patient_lng: float, 
                         specialty: str = None, max_distance: float = 50.0):
    """Find hospitals near the patient location, optionally filtered by specialty."""
    with _db() as conn:
        if specialty:
            query = """
                SELECT *, (6371 * acos(cos(radians(?)) * cos(radians(lat)) * 
                cos(radians(lng) - radians(?)) + sin(radians(?)) * 
                sin(radians(lat)))) as distance
                FROM hospitals 
                WHERE specialties LIKE ? AND (lat != 0 AND lng != 0)
                HAVING distance < ?
                ORDER BY distance
            """
            return conn.execute(query, 
                (patient_lat, patient_lng, patient_lat, f"%{specialty}%", max_distance)).fetchall()
        else:
            query = """
                SELECT *, (6371 * acos(cos(radians(?)) * cos(radians(lat)) * 
                cos(radians(lng) - radians(?)) + sin(radians(?)) * 
                sin(radians(lat)))) as distance
                FROM hospitals 
                WHERE lat != 0 AND lng != 0
                HAVING distance < ?
                ORDER BY distance
            """
            return conn.execute(query, 
                (patient_lat, patient_lng, patient_lat, max_distance)).fetchall()


def update_patient_location(patient_id: int, address: str, city: str, state: str, 
                           lat: float, lng: float):
    """Update patient's location information."""
    with _db() as conn:
        conn.execute(
            "UPDATE patients SET address=?, city=?, state=?, lat=?, lng=? WHERE id=?",
            (address, city, state, lat, lng, patient_id),
        )


def add_appointment_with_doctor(patient_id: int, doctor_id: int, date: str, 
                               time: str, duration: int = 30, 
                               reason: str = '', notes: str = ''):
    """Add a new appointment for a patient with a specific doctor."""
    with _db() as conn:
        # Get doctor details
        doctor = conn.execute(
            "SELECT name, specialty FROM doctors WHERE id=?", (doctor_id,)
        ).fetchone()
        
        if doctor:
            conn.execute(
                "INSERT INTO appointments"
                " (patient_id, doctor_id, doctor_name, specialty, date, time, duration, reason, notes)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (patient_id, doctor_id, doctor['name'], doctor['specialty'], 
                 date, time, duration, reason, notes),
            )
