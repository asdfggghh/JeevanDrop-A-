import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "blood_network.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS hospitals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT,
    lat REAL,
    lng REAL,
    phone TEXT,
    city TEXT DEFAULT 'Bangalore'
);

CREATE TABLE IF NOT EXISTS donors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    blood_group TEXT NOT NULL,
    phone TEXT,
    email TEXT,
    address TEXT,
    lat REAL,
    lng REAL,
    city TEXT DEFAULT 'Bangalore',
    last_donated TEXT,
    is_available INTEGER DEFAULT 1,
    registered_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS blood_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hospital_id INTEGER,
    blood_group TEXT NOT NULL,
    units INTEGER DEFAULT 1,
    urgency TEXT DEFAULT 'Normal',
    status TEXT DEFAULT 'Pending',
    matched_donor_id INTEGER,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (hospital_id) REFERENCES hospitals(id),
    FOREIGN KEY (matched_donor_id) REFERENCES donors(id)
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    entity_id INTEGER
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    details TEXT,
    timestamp TEXT DEFAULT (datetime('now'))
);

CREATE TRIGGER IF NOT EXISTS lock_donor_after_match
AFTER INSERT ON blood_requests
WHEN NEW.matched_donor_id IS NOT NULL
BEGIN
    UPDATE donors 
    SET is_available = 0 
    WHERE id = NEW.matched_donor_id;
END;
"""

HOSPITALS = [
    ("Manipal Hospital", "HAL Airport Road, Kodihalli", 12.9716, 77.6412, "080-25023456", "Bangalore"),
    ("Fortis Hospital", "Bannerghatta Road, JP Nagar", 12.8956, 77.5980, "080-66214444", "Bangalore"),
    ("Narayana Health", "258/A, Bommasandra Industrial Area", 12.8121, 77.6847, "080-71222222", "Bangalore"),
    ("St. John's Medical Centre", "Sarjapur Road, Koramangala", 12.9290, 77.6215, "080-22065001", "Bangalore"),
    ("Apollo Hospital", "154/11, Bannerghatta Road", 12.8950, 77.5990, "1800-208-1062", "Bangalore"),
    ("Sakra World Hospital", "SY No. 52/2, Devarabeesanahalli", 12.9582, 77.7046, "080-49690000", "Bangalore"),
    ("Columbia Asia Hospital", "Kirloskar Business Park, Hebbal", 13.0354, 77.5917, "080-71994444", "Bangalore"),
    ("Victoria Hospital", "Fort Road, Krishnarajendra Market", 12.9672, 77.5731, "080-26703011", "Bangalore"),
]

DONORS = [
    ("Arjun Sharma",    "O+",  "9845012345", "arjun@email.com",   "Koramangala 5th Block",    12.9352, 77.6245, "2025-11-10"),
    ("Priya Nair",      "A+",  "9876543210", "priya@email.com",   "Indiranagar 100 Feet Rd",  12.9784, 77.6408, "2025-09-15"),
    ("Mohammed Rafi",   "B+",  "9900112233", "rafi@email.com",    "Shivajinagar, MG Road",    12.9798, 77.6009, "2025-12-01"),
    ("Sunita Patel",    "AB+", "9741234567", "sunita@email.com",  "HSR Layout Sector 6",      12.9116, 77.6389, "2025-10-20"),
    ("Vikram Singh",    "O-",  "8861234567", "vikram@email.com",  "Whitefield, EPIP Zone",    12.9698, 77.7500, "2025-08-05"),
    ("Ananya Rao",      "A-",  "9632587410", "ananya@email.com",  "Jayanagar 4th Block",      12.9276, 77.5830, "2025-11-30"),
    ("Rahul Mehta",     "B-",  "7788990011", "rahul@email.com",   "Rajajinagar, 1st Block",   12.9901, 77.5553, "2025-07-22"),
    ("Kavitha Reddy",   "O+",  "9955443322", "kavitha@email.com", "Electronic City Phase 1",  12.8452, 77.6602, "2026-01-15"),
    ("Suresh Kumar",    "AB-", "9123456780", "suresh@email.com",  "Hebbal, Outer Ring Road",  13.0350, 77.5920, "2025-05-10"),
    ("Deepa Menon",     "A+",  "9845678901", "deepa@email.com",   "BTM Layout 2nd Stage",     12.9165, 77.6101, "2025-10-05"),
    ("Kiran Joshi",     "O+",  "9765432109", "kiran@email.com",   "Marathahalli Bridge",      12.9566, 77.7011, "2026-02-01"),
    ("Lakshmi Devi",    "B+",  "9871230987", "lakshmi@email.com", "Yelahanka New Town",       13.1007, 77.5963, "2025-09-28"),
    ("Arun Nambiar",    "A-",  "8800990011", "arun@email.com",    "Banashankari 3rd Stage",   12.9132, 77.5607, "2025-12-20"),
    ("Sneha Gupta",     "O-",  "9988776655", "sneha@email.com",   "MG Road, Commercial St",   12.9751, 77.6061, "2026-01-10"),
    ("Tarun Bose",      "AB+", "9090909090", "tarun@email.com",   "JP Nagar 6th Phase",       12.8980, 77.5893, "2025-11-05"),
    ("Akash Omar",      "O+",  "9900000000", "omarakash566@gmail.com", "Electronic City",     12.8452, 77.6602, "2026-03-01"),
]

REQUESTS = [
    (1, "O+",  2, "Critical",  "Fulfilled", 1),
    (2, "A+",  1, "Normal",    "Pending",   None),
    (3, "B+",  3, "Urgent",    "Fulfilled", 3),
    (4, "AB-", 1, "Critical",  "Pending",   None),
    (5, "O-",  2, "Urgent",    "Fulfilled", 5),
]

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()

def seed_data():
    conn = get_connection()
    cur = conn.cursor()

    if cur.execute("SELECT COUNT(*) FROM hospitals").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO hospitals (name, address, lat, lng, phone, city) VALUES (?,?,?,?,?,?)",
            HOSPITALS
        )

    if cur.execute("SELECT COUNT(*) FROM donors").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO donors (name, blood_group, phone, email, address, lat, lng, last_donated) VALUES (?,?,?,?,?,?,?,?)",
            DONORS
        )
        
    if cur.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        from werkzeug.security import generate_password_hash
        default_hash = generate_password_hash("password123")
        for i, h in enumerate(HOSPITALS, start=1):
            cur.execute("INSERT INTO users (email, password_hash, role, entity_id) VALUES (?,?,?,?)", 
                        (f"admin@{h[0].lower().replace(' ', '').replace('.','')}.com", default_hash, "hospital", i))
        for i, d in enumerate(DONORS, start=1):
            pwd = "Akash@123" if d[3] == "omarakash566@gmail.com" else "password123"
            cur.execute("INSERT INTO users (email, password_hash, role, entity_id) VALUES (?,?,?,?)",
                        (d[3], generate_password_hash(pwd), "donor", i))
        cur.execute("INSERT INTO users (email, password_hash, role, entity_id) VALUES (?,?,?,?)",
                    ("admin@jeevandrop.com", default_hash, "admin", None))

    if cur.execute("SELECT COUNT(*) FROM blood_requests").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO blood_requests (hospital_id, blood_group, units, urgency, status, matched_donor_id) VALUES (?,?,?,?,?,?)",
            REQUESTS
        )

    conn.commit()
    conn.close()

def reset_db():
    conn = get_connection()
    conn.executescript("""
        DROP TABLE IF EXISTS audit_logs;
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS blood_requests;
        DROP TABLE IF EXISTS donors;
        DROP TABLE IF EXISTS hospitals;
    """)
    conn.commit()
    conn.close()
    init_db()
    seed_data()

if __name__ == "__main__":
    reset_db()
