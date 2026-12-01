"""
GrievanceIQ - Synthetic Demo Data Seeder (44 India-Wide Public-Service Complaints)
Fictional, clearly labeled sample dataset spanning multiple States, Union Territories,
cities, towns, and rural areas. Uses only supported app categories and fields.
Strictly isolated to DEMO_DB_PATH (grievanceiq_demo.db) — never touches live records.
"""
from datetime import datetime, timedelta

import database as db
import routing
from similarity import generate_complaint_summary


def adjust_timestamp(days_ago: int, hour: int = 10) -> str:
    dt = datetime.utcnow() - timedelta(days=days_ago)
    dt = dt.replace(hour=hour, minute=15, second=0, microsecond=0)
    return dt.isoformat()


DEMO_ROUTING_RULES = [
    ("Water supply", "Madhya Pradesh", "Indore", "Demo Water Supply Desk (Sample)"),
    ("Electricity", "Bihar", "Patna", "Demo Electricity Distribution Desk (Sample)"),
    ("Cleanliness", "Maharashtra", "Pune", "Demo Sanitation & Waste Desk (Sample)"),
    ("Transport", "Uttar Pradesh", "Lucknow", "Demo Public Transport Desk (Sample)"),
    ("Other facilities", "Odisha", "Khordha", "Demo Citizen Facility Desk (Sample)"),
    ("Wi-Fi/network", "Delhi", "*", "Demo Digital Connectivity Desk (Sample)"),
]


DEMO_COMPLAINTS = [
    # ── 1-5: Unlinked cluster in Pune, Maharashtra (Cleanliness — ready for Scan Unlinked) ──
    {
        "title": "Garbage bins overflowing near Kothrud Bus Depot",
        "description": "Municipal waste bins near Kothrud Depot have not been cleared for four days, causing foul smell on the footpath.",
        "state_ut": "Maharashtra",
        "district": "Pune",
        "locality": "Kothrud",
        "pin_code": "411038",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 3,
        "assigned_team": "Demo Sanitation & Waste Desk (Sample)",
    },
    {
        "title": "Door-to-door waste collection missed in Kothrud Ward 14",
        "description": "Sanitation collection vehicle has skipped Lanes 3 and 4 in Kothrud Ward 14 since Monday morning.",
        "state_ut": "Maharashtra",
        "district": "Pune",
        "locality": "Kothrud",
        "pin_code": "411038",
        "category": "Cleanliness",
        "severity": "Medium",
        "days_ago": 2,
        "assigned_team": "Demo Sanitation & Waste Desk (Sample)",
    },
    {
        "title": "Uncollected garbage pile blocking Kothrud market drain",
        "description": "Accumulated wet and dry waste beside Kothrud vegetable market is blocking the roadside storm drain.",
        "state_ut": "Maharashtra",
        "district": "Pune",
        "locality": "Kothrud",
        "pin_code": "411038",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 2,
        "assigned_team": "Demo Sanitation & Waste Desk (Sample)",
    },
    {
        "title": "Stray animals scattering waste near Kothrud Depot road",
        "description": "Because bins in Kothrud are overflowing, waste is scattered across the main road every morning.",
        "state_ut": "Maharashtra",
        "district": "Pune",
        "locality": "Kothrud",
        "pin_code": "411038",
        "category": "Cleanliness",
        "severity": "Medium",
        "days_ago": 1,
        "assigned_team": "Demo Sanitation & Waste Desk (Sample)",
    },
    {
        "title": "Urgent sanitation clearance needed in Kothrud Sector B",
        "description": "Open waste dumping near Kothrud Sector B residential lane is creating unhygienic conditions.",
        "state_ut": "Maharashtra",
        "district": "Pune",
        "locality": "Kothrud",
        "pin_code": "411038",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 1,
        "assigned_team": "Demo Sanitation & Waste Desk (Sample)",
    },

    # ── 6-8: Incident 1 — Indore Water Supply (Resolved 19 days ago) ──
    {
        "title": "Low water pressure in Vijay Nagar Ward 12",
        "description": "Morning water supply pressure in Vijay Nagar Ward 12 has dropped sharply for the last three days.",
        "state_ut": "Madhya Pradesh",
        "district": "Indore",
        "locality": "Vijay Nagar",
        "pin_code": "452010",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 24,
        "assigned_team": "Demo Water Supply Desk (Sample)",
    },
    {
        "title": "Muddy tap water reported in Vijay Nagar Sector C",
        "description": "Residents in Vijay Nagar Sector C are receiving turbid, discolored water during the 6 AM supply cycle.",
        "state_ut": "Madhya Pradesh",
        "district": "Indore",
        "locality": "Vijay Nagar",
        "pin_code": "452010",
        "category": "Water supply",
        "severity": "Critical",
        "days_ago": 23,
        "assigned_team": "Demo Water Supply Desk (Sample)",
    },
    {
        "title": "Pipeline valve leakage near Vijay Nagar Square",
        "description": "Clean drinking water is leaking continuously from an underground main valve near Vijay Nagar Square.",
        "state_ut": "Madhya Pradesh",
        "district": "Indore",
        "locality": "Vijay Nagar",
        "pin_code": "452010",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 22,
        "assigned_team": "Demo Water Supply Desk (Sample)",
    },

    # ── 9-10: Recurrence for Incident 1 (Indore Water Supply) ──
    {
        "title": "Muddy water returned in Vijay Nagar Ward 12",
        "description": "Discolored water and low pressure returned in Vijay Nagar Ward 12 this morning. Last month's valve patch did not hold.",
        "state_ut": "Madhya Pradesh",
        "district": "Indore",
        "locality": "Vijay Nagar",
        "pin_code": "452010",
        "category": "Water supply",
        "severity": "Critical",
        "days_ago": 2,
        "assigned_team": "Demo Water Supply Desk (Sample)",
    },
    {
        "title": "Repeated water pressure drop in Vijay Nagar Sector C",
        "description": "Water supply in Vijay Nagar Sector C is again failing to reach upper-floor tanks, similar to last month's incident.",
        "state_ut": "Madhya Pradesh",
        "district": "Indore",
        "locality": "Vijay Nagar",
        "pin_code": "452010",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 1,
        "assigned_team": "Demo Water Supply Desk (Sample)",
    },

    # ── 11-13: Incident 2 — Patna Electricity (Resolved 16 days ago) ──
    {
        "title": "Frequent feeder tripping in Kankarbagh Colony",
        "description": "Power supply in Kankarbagh Colony trips 6-8 times every evening during peak load hours.",
        "state_ut": "Bihar",
        "district": "Patna",
        "locality": "Kankarbagh",
        "pin_code": "800020",
        "category": "Electricity",
        "severity": "High",
        "days_ago": 21,
        "assigned_team": "Demo Electricity Distribution Desk (Sample)",
    },
    {
        "title": "Voltage fluctuation damaging appliances in Kankarbagh",
        "description": "Severe voltage drops and surges reported across Kankarbagh Main Road after 7 PM.",
        "state_ut": "Bihar",
        "district": "Patna",
        "locality": "Kankarbagh",
        "pin_code": "800020",
        "category": "Electricity",
        "severity": "High",
        "days_ago": 20,
        "assigned_team": "Demo Electricity Distribution Desk (Sample)",
    },
    {
        "title": "Transformer sparking near Kankarbagh Park",
        "description": "Local pole-mounted transformer near Kankarbagh Park shows sparks and loud humming at night.",
        "state_ut": "Bihar",
        "district": "Patna",
        "locality": "Kankarbagh",
        "pin_code": "800020",
        "category": "Electricity",
        "severity": "Critical",
        "days_ago": 19,
        "assigned_team": "Demo Electricity Distribution Desk (Sample)",
    },

    # ── 14: Recurrence for Incident 2 (Patna Electricity) ──
    {
        "title": "Kankarbagh evening feeder tripping again after fuse repair",
        "description": "Power cuts and voltage fluctuation returned in Kankarbagh Colony last night despite the earlier fuse replacement.",
        "state_ut": "Bihar",
        "district": "Patna",
        "locality": "Kankarbagh",
        "pin_code": "800020",
        "category": "Electricity",
        "severity": "Critical",
        "days_ago": 2,
        "assigned_team": "Demo Electricity Distribution Desk (Sample)",
    },

    # ── 15-18: Incident 3 — Lucknow Transport (Investigating) ──
    {
        "title": "City bus route 14 delays at Alambagh stand",
        "description": "Morning commuters at Alambagh stand are waiting over 45 minutes for Route 14 buses on weekdays.",
        "state_ut": "Uttar Pradesh",
        "district": "Lucknow",
        "locality": "Alambagh",
        "pin_code": "226005",
        "category": "Transport",
        "severity": "High",
        "days_ago": 6,
        "assigned_team": "Demo Public Transport Desk (Sample)",
    },
    {
        "title": "Damaged bus shelter roof at Alambagh crossing",
        "description": "Tin roofing sheet on the Alambagh passenger shelter is loose and leaks heavily during rain.",
        "state_ut": "Uttar Pradesh",
        "district": "Lucknow",
        "locality": "Alambagh",
        "pin_code": "226005",
        "category": "Transport",
        "severity": "Medium",
        "days_ago": 5,
        "assigned_team": "Demo Public Transport Desk (Sample)",
    },
    {
        "title": "Road potholes slowing bus entry at Alambagh terminal",
        "description": "Deep potholes at the Alambagh terminal approach lane are causing traffic bottlenecks and bus delays.",
        "state_ut": "Uttar Pradesh",
        "district": "Lucknow",
        "locality": "Alambagh",
        "pin_code": "226005",
        "category": "Transport",
        "severity": "High",
        "days_ago": 4,
        "assigned_team": "Demo Public Transport Desk (Sample)",
    },
    {
        "title": "Missing timetable display at Alambagh bus stop",
        "description": "Electronic route display board at Alambagh stop has been blank for two weeks.",
        "state_ut": "Uttar Pradesh",
        "district": "Lucknow",
        "locality": "Alambagh",
        "pin_code": "226005",
        "category": "Transport",
        "severity": "Low",
        "days_ago": 3,
        "assigned_team": "Demo Public Transport Desk (Sample)",
    },

    # ── 19-21: Incident 4 — Bhubaneswar Service Access & Facility Delays (Active) ──
    {
        "title": "Long queues and token system outage at Saheed Nagar centre",
        "description": "Token printer and queue display at the Saheed Nagar citizen service counter have been offline for three days.",
        "state_ut": "Odisha",
        "district": "Khordha",
        "locality": "Saheed Nagar, Bhubaneswar",
        "pin_code": "751007",
        "category": "Other facilities",
        "severity": "High",
        "days_ago": 5,
        "assigned_team": "Demo Citizen Facility Desk (Sample)",
    },
    {
        "title": "Certificate verification counter understaffed in Saheed Nagar",
        "description": "Only one counter is operating for residence and income document submissions, causing 3-hour waits.",
        "state_ut": "Odisha",
        "district": "Khordha",
        "locality": "Saheed Nagar, Bhubaneswar",
        "pin_code": "751007",
        "category": "Other facilities",
        "severity": "High",
        "days_ago": 4,
        "assigned_team": "Demo Citizen Facility Desk (Sample)",
    },
    {
        "title": "No shaded seating or drinking water at Saheed Nagar waiting area",
        "description": "Senior citizens waiting outside the Saheed Nagar facility lack shaded benches and functional water cooler.",
        "state_ut": "Odisha",
        "district": "Khordha",
        "locality": "Saheed Nagar, Bhubaneswar",
        "pin_code": "751007",
        "category": "Other facilities",
        "severity": "Medium",
        "days_ago": 3,
        "assigned_team": "Demo Citizen Facility Desk (Sample)",
    },

    # ── 22-24: Incident 5 — Chennai Drainage & Waterlogging (Active) ──
    {
        "title": "Stormwater drain blocked on Adyar LB Road",
        "description": "Silt and plastic debris have clogged the stormwater drain near Adyar LB Road junction.",
        "state_ut": "Tamil Nadu",
        "district": "Chennai",
        "locality": "Adyar",
        "pin_code": "600020",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 4,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Waterlogging outside Adyar primary health centre",
        "description": "Stagnant rainwater has pooled at the entrance of the Adyar health clinic due to blocked drainage.",
        "state_ut": "Tamil Nadu",
        "district": "Chennai",
        "locality": "Adyar",
        "pin_code": "600020",
        "category": "Water supply",
        "severity": "Critical",
        "days_ago": 3,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Sewage overflow near Adyar canal street",
        "description": "Manhole near Adyar canal street is overflowing after yesterday's rain, affecting pedestrian access.",
        "state_ut": "Tamil Nadu",
        "district": "Chennai",
        "locality": "Adyar",
        "pin_code": "600020",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 2,
        "assigned_team": "Unassigned",
    },

    # ── 25-26: Incident 6 — Chandigarh Public Hostel/Library Repair (Resolved & Holding) ──
    {
        "title": "Broken corridor lighting in Sector 17 Youth Hostel",
        "description": "Four corridor tube lights on the first floor of Sector 17 hostel block were non-functional.",
        "state_ut": "Chandigarh",
        "district": "Chandigarh",
        "locality": "Sector 17",
        "pin_code": "160017",
        "category": "Hostel maintenance",
        "severity": "Medium",
        "days_ago": 15,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Damaged main gate latch at Sector 17 Youth Hostel",
        "description": "Main entry door latch and hinge at Sector 17 hostel needed replacement for night security.",
        "state_ut": "Chandigarh",
        "district": "Chandigarh",
        "locality": "Sector 17",
        "pin_code": "160017",
        "category": "Hostel maintenance",
        "severity": "Medium",
        "days_ago": 14,
        "assigned_team": "Unassigned",
    },

    # ── 27-44: Diverse Nationwide Urban & Rural Singletons across States & UTs ──
    {
        "title": "Rural handpump non-functional in Sehore village",
        "description": "Community handpump near Sehore Gram Panchayat school has a broken cylinder rod for 10 days.",
        "state_ut": "Madhya Pradesh",
        "district": "Sehore",
        "locality": "Ashta Block (Rural)",
        "pin_code": "466116",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 5,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Streetlights dark along Barabanki link road",
        "description": "Twelve consecutive LED streetlights on the Barabanki rural market link road are switched off at night.",
        "state_ut": "Uttar Pradesh",
        "district": "Barabanki",
        "locality": "Dewanpurwa (Rural)",
        "pin_code": "225001",
        "category": "Electricity",
        "severity": "High",
        "days_ago": 7,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Public Wi-Fi kiosk offline at Rohini Sector 7 library",
        "description": "Free citizen internet kiosk at Rohini Sector 7 public library has been unable to connect since Tuesday.",
        "state_ut": "Delhi",
        "district": "North West Delhi",
        "locality": "Rohini Sector 7",
        "pin_code": "110085",
        "category": "Wi-Fi/network",
        "severity": "Medium",
        "days_ago": 4,
        "assigned_team": "Demo Digital Connectivity Desk (Sample)",
    },
    {
        "title": "Potholes and water-filled craters on Johari Bazar lane",
        "description": "Heavy wear on the inner road in Johari Bazar is causing two-wheeler skids during evening traffic.",
        "state_ut": "Rajasthan",
        "district": "Jaipur",
        "locality": "Johari Bazar",
        "pin_code": "302003",
        "category": "Transport",
        "severity": "High",
        "days_ago": 6,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Smart-board projector faulty in Udaipur Govt Model School",
        "description": "Digital classroom projector in Room 4 of Udaipur Model School shuts off after 10 minutes due to overheating.",
        "state_ut": "Rajasthan",
        "district": "Udaipur",
        "locality": "Hiran Magri",
        "pin_code": "313002",
        "category": "Classroom equipment",
        "severity": "Medium",
        "days_ago": 8,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Sanitation delay near Dashashwamedh approach lane",
        "description": "Evening sweeping and waste bin clearance near Dashashwamedh lane needs more frequent schedule.",
        "state_ut": "Uttar Pradesh",
        "district": "Varanasi",
        "locality": "Dashashwamedh",
        "pin_code": "221001",
        "category": "Cleanliness",
        "severity": "Medium",
        "days_ago": 3,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Rural transformer voltage drop in Wayanad Kalpetta",
        "description": "Low voltage during evening hours in Kalpetta rural ward prevents agricultural pump operation.",
        "state_ut": "Kerala",
        "district": "Wayanad",
        "locality": "Kalpetta (Rural)",
        "pin_code": "673121",
        "category": "Electricity",
        "severity": "High",
        "days_ago": 5,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Common service internet slow at Kochi Marine Drive centre",
        "description": "Broadband connection at the Kochi public e-service kiosk drops packets during online form uploads.",
        "state_ut": "Kerala",
        "district": "Ernakulam",
        "locality": "Kochi",
        "pin_code": "682031",
        "category": "Wi-Fi/network",
        "severity": "Medium",
        "days_ago": 6,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Broken footpath slabs near Indiranagar Metro feeder stop",
        "description": "Missing drain cover slabs on the pedestrian footpath near Indiranagar 100 Feet Road pose a tripping hazard.",
        "state_ut": "Karnataka",
        "district": "Bengaluru Urban",
        "locality": "Indiranagar",
        "pin_code": "560038",
        "category": "Other facilities",
        "severity": "Critical",
        "days_ago": 2,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Drinking water tap broken at Mysuru public bus terminal",
        "description": "Passenger drinking water kiosk at Mysuru suburban bus stand has a broken tap leaking continuously.",
        "state_ut": "Karnataka",
        "district": "Mysuru",
        "locality": "Lashkar Mohalla",
        "pin_code": "570001",
        "category": "Water supply",
        "severity": "Low",
        "days_ago": 9,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Community hall roof leakage in Salt Lake Sector II",
        "description": "Rainwater drips through ceiling joints in the Salt Lake Sector II ward community hall.",
        "state_ut": "West Bengal",
        "district": "North 24 Parganas",
        "locality": "Salt Lake, Kolkata",
        "pin_code": "700091",
        "category": "Other facilities",
        "severity": "Medium",
        "days_ago": 10,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Market waste drain clogged in Siliguri Hakim Para",
        "description": "Vegetable waste and silt have blocked the open roadside drain in Hakim Para market lane.",
        "state_ut": "West Bengal",
        "district": "Darjeeling",
        "locality": "Siliguri",
        "pin_code": "734001",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 4,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Rural road culvert damaged near Jorhat Titabor",
        "description": "Small bridge culvert on the Titabor village approach road has eroded edges after heavy monsoon flow.",
        "state_ut": "Assam",
        "district": "Jorhat",
        "locality": "Titabor (Rural)",
        "pin_code": "785630",
        "category": "Transport",
        "severity": "Critical",
        "days_ago": 3,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Water tank chlorination overdue in Guwahati Dispur Ward 4",
        "description": "Residents request scheduled cleaning and chlorination check of the Dispur Ward 4 overhead tank.",
        "state_ut": "Assam",
        "district": "Kamrup Metropolitan",
        "locality": "Dispur, Guwahati",
        "pin_code": "781006",
        "category": "Water supply",
        "severity": "Medium",
        "days_ago": 11,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Streetlight timer fault in Ahmedabad Navrangpura",
        "description": "Streetlights along Navrangpura College Road stay on during daytime and switch off after midnight.",
        "state_ut": "Gujarat",
        "district": "Ahmedabad",
        "locality": "Navrangpura",
        "pin_code": "380009",
        "category": "Electricity",
        "severity": "Low",
        "days_ago": 12,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Public toilet water supply cut in Surat Athwa Gate",
        "description": "Public sanitation block near Athwa Gate bus stop has no running water since yesterday afternoon.",
        "state_ut": "Gujarat",
        "district": "Surat",
        "locality": "Athwa Gate",
        "pin_code": "395001",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 2,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Hostel water purifier needs filter change in Gaya",
        "description": "RO drinking water unit in Gaya public residential hostel wing has red filter warning light blinking.",
        "state_ut": "Bihar",
        "district": "Gaya",
        "locality": "Civil Lines",
        "pin_code": "823001",
        "category": "Hostel maintenance",
        "severity": "Medium",
        "days_ago": 7,
        "assigned_team": "Unassigned",
    },
    {
        "title": "Classroom fans not working in Madurai Govt Polytechnic",
        "description": "Three ceiling fans in Lecture Hall 2 of Madurai Polytechnic have faulty regulators.",
        "state_ut": "Tamil Nadu",
        "district": "Madurai",
        "locality": "Tallakulam",
        "pin_code": "625002",
        "category": "Classroom equipment",
        "severity": "Low",
        "days_ago": 8,
        "assigned_team": "Unassigned",
    },
]


def seed_demo_data():
    """
    Initializes and seeds the isolated Demo DB with 44 synthetic India-wide complaints.
    Refuses to run if db.DB_PATH points to LIVE_DB_PATH so real records are never touched.
    """
    if db.DB_PATH == db.LIVE_DB_PATH:
        raise RuntimeError("Refusing to seed demo data into LIVE_DB_PATH.")

    db.init_db()
    conn = db.get_conn()
    conn.execute("DELETE FROM complaint_audit_log")
    conn.execute("DELETE FROM routing_rules")
    conn.execute("DELETE FROM recurrence_events")
    conn.execute("DELETE FROM incident_links")
    conn.execute("DELETE FROM resolution_memory")
    conn.execute("UPDATE complaints SET incident_id=NULL")
    conn.execute("DELETE FROM incidents")
    conn.execute("DELETE FROM complaints")
    conn.execute("DELETE FROM sqlite_sequence")
    conn.commit()
    conn.close()

    for r_cat, r_st, r_dist, r_team in DEMO_ROUTING_RULES:
        db.add_routing_rule(r_cat, r_st, r_dist, r_team, notes="Synthetic sample rule for Demo Mode")

    for c_data in DEMO_COMPLAINTS:
        days = c_data["days_ago"]
        ts = adjust_timestamp(days)
        loc_str = routing.format_india_location(
            c_data["state_ut"],
            c_data["district"],
            c_data["locality"],
            pin_code=c_data.get("pin_code", ""),
        )
        dept = c_data.get("assigned_team") or "Unassigned"
        r_status = "Routed" if dept != "Unassigned" else "Pending Review"
        summary = generate_complaint_summary(
            c_data["title"], c_data["description"], loc_str, c_data["category"]
        )
        conn = db.get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO complaints (title, description, location, state_ut, district,
                                    locality, pin_code, category, severity,
                                    status, assigned_department, routing_status, ai_summary,
                                    created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,'Open',?,?,?,?,?)
        """, (
            c_data["title"], c_data["description"], loc_str,
            c_data["state_ut"], c_data["district"], c_data["locality"], c_data.get("pin_code"),
            c_data["category"], c_data["severity"], dept, r_status, summary, ts, ts,
        ))
        cid = cur.lastrowid
        cur.execute("UPDATE complaints SET complaint_code=? WHERE id=?", (f"GRV-{cid:04d}", cid))
        cur.execute(
            """
            INSERT INTO complaint_audit_log (complaint_id, changed_by, action_type, old_value, new_value, note, changed_at)
            VALUES (?,?,?,?,?,?,?)
            """,
            (cid, "Demo Seeder", "Created", "", f"Status: Open · Team: {dept}", "Synthetic sample record", ts),
        )
        conn.commit()
        conn.close()

    # Incident 1: Indore Water Supply (Resolved 19 days ago -> Recurred via complaints 9, 10)
    inc1_id = db.create_incident(
        title="Vijay Nagar Ward 12 Water Pressure & Turbidity",
        category="Water supply",
        location="Vijay Nagar, Indore, Madhya Pradesh (PIN 452010)",
        root_cause="Probable: Aging main supply pipe joint seepage and valve pressure drop",
    )
    db.confirm_incident_cluster(inc1_id)
    for cid in [6, 7, 8]:
        db.link_complaint_to_incident(cid, inc1_id, 0.88, "Same Vijay Nagar Ward 12 water supply cluster")

    res_ts1 = adjust_timestamp(19)
    db.resolve_incident(
        inc1_id,
        action_taken="Flushed Ward 12 main line and patched valve joint near Vijay Nagar Square.",
        resolved_by="Demo Water Supply Desk (Sample)",
        root_cause_note="Surface valve patch; underground distribution pipe not pressure-tested",
        resolved_at=res_ts1,
        fix_notes="Flushed line and tightened surface valve",
        followup_status="Monitoring",
    )
    for cid in [9, 10]:
        db.link_complaint_to_incident(cid, inc1_id, 0.90, "Recurrence: same category (Water supply); exact location (Vijay Nagar, Indore)")
        db.mark_incident_recurrence(
            inc1_id,
            days=17,
            trigger_complaint_id=cid,
            similarity_score=0.90,
            match_reason="same category (Water supply); exact location (Vijay Nagar, Indore)",
        )

    # Incident 2: Patna Electricity (Resolved 16 days ago -> Recurred via complaint 14)
    inc2_id = db.create_incident(
        title="Kankarbagh Colony Evening Feeder Tripping",
        category="Electricity",
        location="Kankarbagh, Patna, Bihar (PIN 800020)",
        root_cause="Probable: Evening peak load imbalance on distribution transformer",
    )
    db.confirm_incident_cluster(inc2_id)
    for cid in [11, 12, 13]:
        db.link_complaint_to_incident(cid, inc2_id, 0.87, "Same Kankarbagh feeder tripping cluster")

    res_ts2 = adjust_timestamp(16)
    db.resolve_incident(
        inc2_id,
        action_taken="Replaced blown HT fuse and tightened jumper on Kankarbagh Park transformer.",
        resolved_by="Demo Electricity Distribution Desk (Sample)",
        root_cause_note="Fuse replaced; transformer load balancing not completed",
        resolved_at=res_ts2,
        fix_notes="Installed replacement fuse on Kankarbagh feeder",
        followup_status="Monitoring",
    )
    db.link_complaint_to_incident(14, inc2_id, 0.86, "Recurrence: same category (Electricity); exact location (Kankarbagh, Patna)")
    db.mark_incident_recurrence(
        inc2_id,
        days=14,
        trigger_complaint_id=14,
        similarity_score=0.86,
        match_reason="same category (Electricity); exact location (Kankarbagh, Patna)",
    )

    # Incident 3: Lucknow Transport (Investigating)
    inc3_id = db.create_incident(
        title="Alambagh Bus Stand Delays & Terminal Infrastructure",
        category="Transport",
        location="Alambagh, Lucknow, Uttar Pradesh (PIN 226005)",
        root_cause="Probable: Approach-lane potholes and peak-hour bus scheduling gap",
    )
    for cid in [15, 16, 17, 18]:
        db.link_complaint_to_incident(cid, inc3_id, 0.82, "Same Alambagh transport cluster")
    db.mark_incident_investigating(inc3_id)

    # Incident 4: Bhubaneswar Public Facility Delays (Active)
    inc4_id = db.create_incident(
        title="Saheed Nagar Citizen Service Counter Bottleneck",
        category="Other facilities",
        location="Saheed Nagar, Bhubaneswar, Khordha, Odisha (PIN 751007)",
        root_cause="Probable: Token system hardware fault and counter staffing gap",
    )
    for cid in [19, 20, 21]:
        db.link_complaint_to_incident(cid, inc4_id, 0.80, "Same Saheed Nagar facility cluster")

    # Incident 5: Chennai Drainage & Waterlogging (Active)
    inc5_id = db.create_incident(
        title="Adyar LB Road Stormwater & Drainage Blockage",
        category="Water supply",
        location="Adyar, Chennai, Tamil Nadu (PIN 600020)",
        root_cause="Probable: Silt and plastic debris clogging stormwater drains",
    )
    for cid in [22, 23, 24]:
        db.link_complaint_to_incident(cid, inc5_id, 0.84, "Same Adyar drainage cluster")

    # Incident 6: Chandigarh Sector 17 Hostel Maintenance (Resolved and holding)
    inc6_id = db.create_incident(
        title="Sector 17 Youth Hostel Lighting & Gate Latch Repair",
        category="Hostel maintenance",
        location="Sector 17, Chandigarh (PIN 160017)",
        root_cause="Routine hardware and fixture wear",
    )
    db.confirm_incident_cluster(inc6_id)
    for cid in [25, 26]:
        db.link_complaint_to_incident(cid, inc6_id, 0.72, "Sector 17 hostel maintenance batch")
    db.resolve_incident(
        inc6_id,
        action_taken="Replaced 4 LED corridor tubes and installed heavy-duty main gate latch.",
        resolved_by="Demo Facility Maintenance (Sample)",
        root_cause_note="Routine wear resolved with new hardware",
        resolved_at=adjust_timestamp(11),
        fix_notes="Hardware and fixtures replaced and verified",
        followup_status="Verified Holding",
    )

    return {
        "complaints": len(DEMO_COMPLAINTS),
        "incidents": 6,
        "recurrences": 2,
        "unlinked_demo_cluster": 5,
    }
