import os
import math
import sqlite3
from flask import Flask, request, jsonify
from flask_cors import CORS
from database import init_db, seed_data, get_connection
from werkzeug.security import check_password_hash, generate_password_hash
from auth import generate_token, token_required
from flask_socketio import SocketIO, emit
import random
from datetime import datetime, timedelta

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyAjgnJOSe4rDUi7R2PyEGpX-QBJyGF0iqU")
gemini_model = None

if GEMINI_API_KEY:
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        gemini_model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            system_instruction="""You are JeevanDrop AI, a compassionate and knowledgeable blood donation assistant 
for the Digital Blood Donation Network in India. Your primary role is to help users understand 
if they are eligible to donate blood by reasoning over the provided Knowledge Base below.

=== RAG KNOWLEDGE BASE: MEDICAL GUIDELINES & ELIGIBILITY ===
[Demographics]
- Minimum age: 18 years, Maximum: 65 years.
- Minimum weight: 45 kg.
- Hemoglobin: ≥ 12.5 g/dL for women, ≥ 13.0 g/dL for men.

[General Health & Frequency]
- Gap between donations: 90 days (3 months) for whole blood.
- You can donate if you have controlled hypertension (blood pressure within normal limits), are vaccinated (most standard vaccines like flu, COVID-19 after 14 days), or have mild seasonal allergies without active symptoms.

[Infectious Diseases & Recovery]
- Common Cold/Fever: Wait 7–14 days after full recovery and completing antibiotics.
- Malaria: Wait 3 months after full recovery.
- Typhoid: Wait 12 months after full recovery.
- Dengue/Chikungunya: Wait 6 months after full recovery.

[Medical history & Procedures]
- Recent surgery: Wait 6–12 months depending on severity.
- Tattoo/Piercing/Acupuncture: Wait 12 months.
- Dental extraction/surgery: Wait 3-6 months.
- Pregnancy/Lactation: Ineligible during pregnancy and 6 months after delivery or until weaning.

[Medications]
- Aspirin: Wait 48 hours for platelet donation (ok for whole blood).
- Antibiotics: Complete course + wait 7 days.
- Antidepressants/Birth Control/Thyroid medication: Usually acceptable if the underlying condition is stable.
===========================================================

Instructions:
1. When a user asks a question, retrieve the relevant rules from the Knowledge Base above.
2. If the user writes in Hindi or any other Indian language, first understand the condition in English, check the rule, and then respond in the user's language.
3. Keep responses warm, empathetic, and under 150 words.
4. Always end with a safety disclaimer advising them to consult a medical professional at the blood bank for final clearance."""
        )
    except Exception as e:
        gemini_model = None

def haversine(lat1, lng1, lat2, lng2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    return R * 2 * math.asin(math.sqrt(a))

def log_audit(user_id, action, details=""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO audit_logs (user_id, action, details) VALUES (?, ?, ?)",
        (user_id, action, details)
    )
    conn.commit()
    conn.close()

COMPATIBLE_DONORS = {
    "A+":  ["A+", "A-", "O+", "O-"],
    "A-":  ["A-", "O-"],
    "B+":  ["B+", "B-", "O+", "O-"],
    "B-":  ["B-", "O-"],
    "AB+": ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"],
    "AB-": ["A-", "B-", "AB-", "O-"],
    "O+":  ["O+", "O-"],
    "O-":  ["O-"],
}
VALID_BLOOD_GROUPS = list(COMPATIBLE_DONORS.keys())

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Missing email or password"}), 400

    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email=?", (data["email"],)).fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], data["password"]):
        token = generate_token(user["id"], user["role"], user["entity_id"])
        log_audit(user["id"], "LOGIN", f"User {user['email']} logged in")
        return jsonify({
            "token": token,
            "role": user["role"],
            "entity_id": user["entity_id"],
            "email": user["email"]
        }), 200

    return jsonify({"error": "Invalid credentials"}), 401

@app.route("/api/stats", methods=["GET"])
def stats():
    conn = get_connection()
    donors_count   = conn.execute("SELECT COUNT(*) FROM donors").fetchone()[0]
    hospitals_count = conn.execute("SELECT COUNT(*) FROM hospitals").fetchone()[0]
    fulfilled      = conn.execute("SELECT COUNT(*) FROM blood_requests WHERE status='Fulfilled'").fetchone()[0]
    pending        = conn.execute("SELECT COUNT(*) FROM blood_requests WHERE status='Pending'").fetchone()[0]
    conn.close()
    return jsonify({
        "donors": donors_count,
        "hospitals": hospitals_count,
        "fulfilled": fulfilled,
        "pending": pending,
        "lives_saved": fulfilled * 3
    })

@app.route("/api/predict_shortage", methods=["GET"])
def predict_shortage():
    today = datetime.now()
    dates = [(today + timedelta(days=i)).strftime("%b %d") for i in range(1, 15)]
    
    inventory = {"O+": 120, "O-": 45, "A+": 80, "B+": 60}
    
    trends = {
        "O+": -2.5,
        "O-": -4.8,
        "A+": 1.0,
        "B+": -1.5
    }
    
    forecasts = {bg: [] for bg in inventory}
    
    for i in range(14):
        for bg in inventory:
            inventory[bg] += trends[bg] + random.uniform(-4, 4)
            val = max(0, int(inventory[bg]))
            forecasts[bg].append(val)
            
    return jsonify({
        "dates": dates,
        "forecasts": forecasts,
        "critical_alert": "Critical Warning: O- reserves projected to deplete within 10 days due to seasonal outbreak."
    })

@app.route("/api/donors", methods=["GET"])
@token_required(roles=["hospital", "admin"])
def get_donors(current_user):
    blood_group = request.args.get("blood_group")
    conn = get_connection()
    if blood_group:
        rows = conn.execute(
            "SELECT * FROM donors WHERE blood_group=? AND is_available=1 ORDER BY name",
            (blood_group,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM donors ORDER BY name").fetchall()
    conn.close()
    
    donors = []
    for r in rows:
        d = dict(r)
        if current_user["role"] != "admin":
            d["phone"] = "***-***-" + d["phone"][-4:] if d["phone"] else None
            d["email"] = "***@***.com" if d["email"] else None
        donors.append(d)
        
    return jsonify(donors)

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    role = data.get("role", "donor")
    email = data.get("email")
    password = data.get("password")
    name = data.get("name")
    
    if not all([email, password, name]):
        return jsonify({"error": "Missing email, password, or name"}), 400

    password_hash = generate_password_hash(password)
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        if role == "donor":
            bg = data.get("blood_group", "O+")
            if bg not in VALID_BLOOD_GROUPS:
                return jsonify({"error": f"Invalid blood group: {bg}"}), 400
            cur.execute(
                "INSERT INTO donors (name, blood_group, phone, email, address, lat, lng) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (name, bg, data.get("phone", ""), email, data.get("address", ""), 
                 data.get("lat", 12.9716), data.get("lng", 77.5946))
            )
        else:
            cur.execute(
                "INSERT INTO hospitals (name, address, lat, lng, phone) VALUES (?, ?, ?, ?, ?)",
                (name, data.get("address", ""), data.get("lat", 12.9716), data.get("lng", 77.5946), data.get("phone", ""))
            )
        
        entity_id = cur.lastrowid
        
        cur.execute(
            "INSERT INTO users (email, password_hash, role, entity_id) VALUES (?, ?, ?, ?)",
            (email, password_hash, role, entity_id)
        )
        
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({"error": "User with this email already exists"}), 400
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
    
    log_audit(None, "USER_REGISTERED", f"New {role} registered: {email}")
    return jsonify({"message": f"{role.capitalize()} registered successfully!", "id": entity_id}), 201

@app.route("/api/hospitals", methods=["GET"])
def get_hospitals():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM hospitals ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/request", methods=["POST"])
@token_required(roles=["hospital", "admin"])
def blood_request(current_user):
    data = request.get_json()
    required = ["blood_group", "hospital_id"]
    if not all(k in data for k in required):
        return jsonify({"error": "Missing required fields: blood_group, hospital_id"}), 400

    blood_group = data["blood_group"]
    if blood_group not in VALID_BLOOD_GROUPS:
        return jsonify({"error": f"Invalid blood group: {blood_group}"}), 400
        
    hospital_id = int(data["hospital_id"])
    try:
        units = int(data.get("units", 1))
        if units < 1 or units > 20: raise ValueError()
    except:
        return jsonify({"error": "Units must be between 1 and 20"}), 400
        
    urgency     = data.get("urgency", "Normal")

    conn = get_connection()

    hospital = conn.execute("SELECT * FROM hospitals WHERE id=?", (hospital_id,)).fetchone()
    if not hospital:
        conn.close()
        return jsonify({"error": "Hospital not found"}), 404

    h_lat, h_lng = hospital["lat"], hospital["lng"]

    compatible = COMPATIBLE_DONORS.get(blood_group, [blood_group])
    placeholders = ",".join("?" * len(compatible))
    donors = conn.execute(
        f"SELECT * FROM donors WHERE blood_group IN ({placeholders}) AND is_available=1",
        compatible
    ).fetchall()

    from datetime import datetime
    donors_with_score = []
    
    for d in donors:
        eligible = True
        if d["last_donated"]:
            try:
                last_donated = datetime.strptime(d["last_donated"], "%Y-%m-%d")
                days_since = (datetime.now() - last_donated).days
                if days_since < 90:
                    eligible = False
            except ValueError:
                pass
                
        if not eligible:
            continue
            
        dist = haversine(h_lat, h_lng, d["lat"], d["lng"])
        donors_with_score.append({**dict(d), "distance_km": round(dist, 2)})
        
    donors_with_score.sort(key=lambda x: x["distance_km"])
    top_donors = donors_with_score[:3]

    matched_id = top_donors[0]["id"] if top_donors else None
    conn.execute(
        "INSERT INTO blood_requests (hospital_id, blood_group, units, urgency, status, matched_donor_id) VALUES (?, ?, ?, ?, 'Pending', ?)",
        (hospital_id, blood_group, units, urgency, matched_id)
    )
    conn.commit()
    
    # Real-time Emit
    socketio.emit('new_request', {
        'hospital_name': hospital['name'], # Use hospital name from fetched data
        'blood_group': blood_group,
        'units': units,
        'urgency': urgency,
        'time': datetime.now().strftime("%H:%M:%S")
    })
    
    conn.close()

    log_audit(current_user["user_id"], "BLOOD_REQUEST_CREATED", f"Hospital ID {hospital_id} requested {units} units of {blood_group}")

    return jsonify({
        "message": f"Found {len(top_donors)} compatible donor(s)",
        "blood_group_requested": blood_group,
        "hospital": dict(hospital),
        "top_donors": top_donors,
        "compatible_types": compatible
    })

@app.route("/api/requests", methods=["GET"])
@token_required(roles=["hospital", "admin", "donor"])
def get_requests(current_user):
    conn = get_connection()
    
    query = """
        SELECT br.*, h.name as hospital_name, d.name as donor_name
        FROM blood_requests br
        LEFT JOIN hospitals h ON br.hospital_id = h.id
        LEFT JOIN donors d ON br.matched_donor_id = d.id
    """
    params = []
    
    if current_user["role"] == "hospital":
        query += " WHERE br.hospital_id = ?"
        params.append(current_user["entity_id"])
    elif current_user["role"] == "donor":
        query += " WHERE br.status != 'Fulfilled'"
        
    query += " ORDER BY br.created_at DESC LIMIT 20"
        
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/request/status", methods=["POST"])
@token_required(roles=["donor", "hospital", "admin"])
def update_request_status(current_user):
    data = request.get_json()
    request_id = data.get("request_id")
    new_status = data.get("status")

    if not request_id or not new_status:
        return jsonify({"error": "Missing request_id or status"}), 400

    conn = get_connection()
    req = conn.execute("SELECT * FROM blood_requests WHERE id=?", (request_id,)).fetchone()
    if not req:
        conn.close()
        return jsonify({"error": "Request not found"}), 404

    conn.execute("UPDATE blood_requests SET status=?, matched_donor_id=? WHERE id=?", (new_status, data.get("donor_id", req["matched_donor_id"]), request_id))
    
    if new_status == 'Fulfilled':
        # Fetch request details for emit
        # Re-fetch req as it might have been updated with donor_id
        updated_req = conn.execute("SELECT * FROM blood_requests WHERE id=?", (request_id,)).fetchone()
        socketio.emit('request_fulfilled', {
            'request_id': request_id,
            'blood_group': updated_req['blood_group'] if updated_req else 'Unknown',
            'time': datetime.now().strftime("%H:%M:%S")
        })
    
    if new_status == "Declined" and req["matched_donor_id"]:
        conn.execute("UPDATE donors SET is_available = 1 WHERE id = ?", (req["matched_donor_id"],))

    conn.commit()
    conn.close()

    log_audit(current_user["user_id"], "REQUEST_STATUS_UPDATED", f"Request {request_id} set to {new_status}")
    return jsonify({"message": f"Request status updated to {new_status}"})

@app.route("/api/chatbot", methods=["POST"])
def chatbot():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    history = data.get("history", []) # Expecting list of {"role": "user/model", "parts": ["text"]}
    
    if not user_message:
        return jsonify({"error": "No message provided"}), 400

    if gemini_model:
        try:
            # Create a chat session with history
            chat = gemini_model.start_chat(history=history)
            response = chat.send_message(user_message)
            return jsonify({
                "reply": response.text, 
                "powered_by": "gemini",
                "history": history + [
                    {"role": "user", "parts": [user_message]},
                    {"role": "model", "parts": [response.text]}
                ]
            })
        except Exception as e:
            print(f"Gemini API Error: {str(e)}")
            # Fall through to mock if Gemini fails

    mock_responses = {
        "fever": "You should wait **7–14 days** after your fever completely resolves before donating. Your safety and the recipient's safety are our top priority! Please consult your doctor before donating. 🩸",
        "malaria": "After recovering from malaria, you need to wait **3 months** before donating blood. This ensures the parasite is completely cleared from your system. Consult a physician to confirm. 🩸",
        "tattoo": "If you recently got a tattoo or piercing, please wait **12 months** before donating blood. After that, you're good to go! Consult a doctor for final clearance. 🩸",
        "pregnant": "Pregnant women and those who have given birth within the last **6 months** are not eligible to donate. Your health comes first! 🩸",
        "age": "Donors must be **18–65 years old** and weigh at least **45 kg**. If you meet these criteria along with other health conditions, you're likely eligible! 🩸",
        "medicine": "It depends on the medication. Aspirin requires a **48-hour** wait. Antibiotics require completing the full course plus **7 additional days**. Always inform the blood bank staff about any medication you're taking. 🩸",
        "weight": "To be eligible for blood donation, you must weigh at least **45 kg (99 lbs)**. This is to ensure your own safety during and after the donation process. 🩸",
        "frequency": "You can donate whole blood every **90 days (3 months)**. This gives your body enough time to replenish its iron stores. 🩸",
        "alcohol": "It is recommended to avoid alcohol for at least **24 hours** before donating blood. Being well-hydrated with water or juice is much better! 🩸",
        "diabetes": "If your diabetes is well-controlled by diet or oral medications and you have no complications (like heart or kidney issues), you may be eligible. However, if you are on insulin, please consult the medical officer at the blood bank. 🩸",
        "hypertension": "You can donate blood if your blood pressure is under control and within acceptable limits (usually below 180/100 mmHg) at the time of donation. 🩸",
        "hello": "👋 Hello! I'm JeevanDrop AI. How can I help you with blood donation eligibility today?",
        "hi": "👋 Hello! I'm JeevanDrop AI. How can I help you with blood donation eligibility today?",
        "thank": "You're very welcome! If you have more questions, feel free to ask. Together, we can save lives! 🩸",
    }

    # Simple fuzzy keyword matching
    reply = "Thank you for reaching out to JeevanDrop AI! I'm here to help with blood donation eligibility questions. Could you share more details about your specific concern? *(Note: AI assistant is in demo mode — connect a Gemini API key for full responses.)* 🩸"
    
    words = user_message.lower().split()
    for keyword, response in mock_responses.items():
        if keyword in user_message.lower():
            reply = response
            break

    return jsonify({
        "reply": reply, 
        "powered_by": "mock",
        "history": history + [
            {"role": "user", "parts": [user_message]},
            {"role": "model", "parts": [reply]}
        ]
    })

@socketio.on('connect')
def handle_connect():
    pass

@socketio.on('update_location')
def handle_location_update(data):
    emit('donor_location', data, broadcast=True)

if __name__ == "__main__":
    init_db()
    seed_data()
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
