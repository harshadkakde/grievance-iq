"""
GrievanceIQ - Demo Data Seeder
Realistic college campus grievance data for judges.
"""
from database import (
    get_conn, insert_complaint, create_incident,
    link_complaint_to_incident, resolve_incident,
    mark_incident_recurrence, get_all_incidents, get_incident_complaints
)
from similarity import find_related_complaints, check_recurrence
from datetime import datetime, timedelta
import random


DEMO_COMPLAINTS = [
    # WiFi cluster - will recur
    {
        "title": "WiFi down in Computer Science lab",
        "description": "No internet connectivity in CS lab 201 since morning. All students affected. Cannot complete online exams.",
        "location": "CS Department - Lab 201",
        "category": "Internet/WiFi",
        "severity": "Critical",
        "days_ago": 30,
    },
    {
        "title": "Network not working - Lab 201",
        "description": "WiFi drops every 10 minutes in computer lab. Already reported but issue persists. Online assignment submissions failing.",
        "location": "CS Department - Lab 201",
        "category": "Internet/WiFi",
        "severity": "High",
        "days_ago": 29,
    },
    {
        "title": "Internet speed extremely slow in CS block",
        "description": "Network almost unusable. Speed test shows 0.5 Mbps. Affects entire CS department second floor.",
        "location": "CS Department - Block B",
        "category": "Internet/WiFi",
        "severity": "High",
        "days_ago": 28,
    },

    # Electrical cluster - will recur
    {
        "title": "Power outage in Hostel Block A",
        "description": "Complete power failure in Block A rooms 101-150. No electricity since 2 AM. Fans and lights not working in extreme heat.",
        "location": "Hostel Block A",
        "category": "Electrical",
        "severity": "Critical",
        "days_ago": 25,
    },
    {
        "title": "Frequent power cuts Block A hostel",
        "description": "Power trips multiple times daily in Block A. MCB keeps tripping. Students unable to charge devices or study at night.",
        "location": "Hostel Block A",
        "category": "Electrical",
        "severity": "High",
        "days_ago": 24,
    },
    {
        "title": "Electrical sparks near switchboard room 115",
        "description": "Sparks visible from switchboard in room 115. Burning smell. Very dangerous situation. Immediate attention needed.",
        "location": "Hostel Block A - Room 115",
        "category": "Electrical",
        "severity": "Critical",
        "days_ago": 23,
    },

    # Plumbing cluster
    {
        "title": "Water leakage in girls hostel washroom",
        "description": "Continuous water leakage from ceiling in ground floor washroom. Floor is slippery and waterlogged. Risk of falls.",
        "location": "Girls Hostel - Ground Floor",
        "category": "Plumbing",
        "severity": "High",
        "days_ago": 20,
    },
    {
        "title": "Blocked drains - Girls hostel",
        "description": "All washroom drains blocked on ground floor. Water not draining. Very unhygienic conditions. Foul smell.",
        "location": "Girls Hostel - Ground Floor",
        "category": "Plumbing",
        "severity": "High",
        "days_ago": 19,
    },
    {
        "title": "No water supply in morning - Girls Hostel",
        "description": "No water supply between 6-9 AM when demand is highest. Students miss morning routines before class.",
        "location": "Girls Hostel",
        "category": "Plumbing",
        "severity": "Medium",
        "days_ago": 18,
    },

    # Cleanliness cluster
    {
        "title": "Garbage not collected from canteen area",
        "description": "Waste bins overflowing near college canteen for 3 days. Strong smell affecting dining. Stray animals attracted.",
        "location": "Main Canteen",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 15,
    },
    {
        "title": "Unhygienic conditions in canteen kitchen",
        "description": "Canteen kitchen area visibly dirty. Food preparation in unsanitary conditions. Students falling sick after eating.",
        "location": "Main Canteen",
        "category": "Cleanliness",
        "severity": "Critical",
        "days_ago": 14,
    },

    # Recent recurrence WiFi
    {
        "title": "WiFi again not working in CS lab",
        "description": "Same problem again! WiFi completely down in lab 201. This happens every month. Previous fix clearly did not work.",
        "location": "CS Department - Lab 201",
        "category": "Internet/WiFi",
        "severity": "Critical",
        "days_ago": 3,
    },
    {
        "title": "Network down CS department second floor",
        "description": "No internet on the entire second floor of CS building. Exams scheduled tomorrow. Urgent fix needed.",
        "location": "CS Department - Block B",
        "category": "Internet/WiFi",
        "severity": "Critical",
        "days_ago": 2,
    },

    # Recent recurrence Electrical
    {
        "title": "Power trips again in Hostel Block A",
        "description": "Block A electricity is tripping again. Same as last month. The electrician's repair was temporary. Need permanent fix.",
        "location": "Hostel Block A",
        "category": "Electrical",
        "severity": "High",
        "days_ago": 5,
    },

    # Standalone noise complaint
    {
        "title": "Loud music during exam preparation week",
        "description": "Common room playing loud music until midnight during exam prep week. Disturbing students trying to study.",
        "location": "Boys Hostel - Common Room",
        "category": "Noise",
        "severity": "Medium",
        "days_ago": 7,
    },

    # Safety
    {
        "title": "Broken railing on 3rd floor corridor",
        "description": "Railing on 3rd floor academic block is completely broken. Fall hazard. Students walking close to the edge.",
        "location": "Academic Block - 3rd Floor",
        "category": "Safety",
        "severity": "Critical",
        "days_ago": 10,
    },
]


def adjust_timestamp(days_ago: int) -> str:
    base = datetime.utcnow() - timedelta(days=days_ago)
    # Add some random hours
    base += timedelta(hours=random.randint(6, 20), minutes=random.randint(0, 59))
    return base.isoformat()


def seed_demo_data():
    """Insert demo data and build incidents with resolution memory."""
    conn = get_conn()
    # Wipe existing data
    conn.execute("DELETE FROM recurrence_events")
    conn.execute("DELETE FROM incident_links")
    conn.execute("DELETE FROM resolution_memory")
    conn.execute("UPDATE complaints SET incident_id=NULL")
    conn.execute("DELETE FROM incidents")
    conn.execute("DELETE FROM complaints")
    conn.execute("DELETE FROM sqlite_sequence")
    conn.commit()
    conn.close()

    # Insert all complaints with adjusted timestamps
    from similarity import map_department, generate_complaint_summary
    inserted_ids = []
    for c_data in DEMO_COMPLAINTS:
        days = c_data.pop("days_ago")
        ts = adjust_timestamp(days)
        dept = map_department(c_data['category'])
        summary = generate_complaint_summary(
            c_data['title'], c_data['description'], c_data['location'], c_data['category']
        )
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO complaints (title, description, location, category, severity,
                                    status, assigned_department, ai_summary,
                                    created_at, updated_at)
            VALUES (?,?,?,?,?,'Open',?,?,?,?)
        """, (c_data['title'], c_data['description'], c_data['location'],
              c_data['category'], c_data['severity'], dept, summary, ts, ts))
        cid = cur.lastrowid
        cur.execute("UPDATE complaints SET complaint_code=? WHERE id=?", (f"GRV-{cid:04d}", cid))
        conn.commit()
        conn.close()
        inserted_ids.append(cid)
        c_data['days_ago'] = days  # restore

    # --- Build Incident 1: WiFi Cluster (original, now RESOLVED) ---
    inc1_id = create_incident(
        title="Recurring WiFi Outage - CS Department",
        category="Internet/WiFi",
        location="CS Department - Lab 201",
        root_cause="AP overload due to high device density in lab 201; backhaul saturated during peak hours"
    )
    for cid in [1, 2, 3]:
        link_complaint_to_incident(cid, inc1_id, 0.85, "Same WiFi failure, CS lab 201 area")

    # Resolve with a note
    resolve_incident(
        inc1_id,
        action_taken="IT team restarted AP in lab 201. Increased bandwidth allocation for CS block. Advised students to use wired connections for exams.",
        resolved_by="IT Infrastructure Team",
        root_cause_note="Temporary AP overload resolved by restart; underlying bandwidth issue not addressed"
    )
    # Backdate resolved_at
    conn = get_conn()
    resolved_ts = adjust_timestamp(25)
    conn.execute("UPDATE incidents SET resolved_at=?, created_at=?, updated_at=? WHERE id=?",
                 (resolved_ts, adjust_timestamp(30), resolved_ts, inc1_id))
    conn.execute("UPDATE resolution_memory SET resolved_at=? WHERE incident_id=?",
                 (resolved_ts, inc1_id))
    conn.commit()
    conn.close()

    # --- Build Incident 2: Electrical (RESOLVED) ---
    inc2_id = create_incident(
        title="Power Failure & Electrical Hazard - Hostel Block A",
        category="Electrical",
        location="Hostel Block A",
        root_cause="Overloaded MCB panel in Block A due to unauthorized high-wattage appliances; aging wiring"
    )
    for cid in [4, 5, 6]:
        link_complaint_to_incident(cid, inc2_id, 0.88, "Same electrical failure, Block A")

    resolve_incident(
        inc2_id,
        action_taken="MCB replaced. Students warned against using high-wattage appliances. Electrician patched wiring in room 115.",
        resolved_by="Maintenance Department",
        root_cause_note="MCB replaced but root cause (aging wiring infrastructure) not permanently fixed"
    )
    conn = get_conn()
    resolved_ts2 = adjust_timestamp(20)
    conn.execute("UPDATE incidents SET resolved_at=?, created_at=?, updated_at=? WHERE id=?",
                 (resolved_ts2, adjust_timestamp(25), resolved_ts2, inc2_id))
    conn.execute("UPDATE resolution_memory SET resolved_at=? WHERE incident_id=?",
                 (resolved_ts2, inc2_id))
    conn.commit()
    conn.close()

    # --- Build Incident 3: Plumbing (ACTIVE) ---
    inc3_id = create_incident(
        title="Plumbing Failure - Girls Hostel Ground Floor",
        category="Plumbing",
        location="Girls Hostel - Ground Floor",
        root_cause="Blocked drains and ceiling leakage possibly from pipe failure on upper floor"
    )
    for cid in [7, 8, 9]:
        link_complaint_to_incident(cid, inc3_id, 0.80, "Same plumbing issue, Girls Hostel")
    conn = get_conn()
    conn.execute("UPDATE incidents SET created_at=?, updated_at=? WHERE id=?",
                 (adjust_timestamp(20), adjust_timestamp(18), inc3_id))
    conn.commit()
    conn.close()

    # --- Build Incident 4: Canteen Cleanliness (ACTIVE) ---
    inc4_id = create_incident(
        title="Unhygienic Conditions - Main Canteen",
        category="Cleanliness",
        location="Main Canteen",
        root_cause="Waste collection schedule insufficient for canteen load; kitchen hygiene policy not enforced"
    )
    for cid in [10, 11]:
        link_complaint_to_incident(cid, inc4_id, 0.78, "Same cleanliness issue, Canteen")
    conn = get_conn()
    conn.execute("UPDATE incidents SET created_at=?, updated_at=? WHERE id=?",
                 (adjust_timestamp(15), adjust_timestamp(14), inc4_id))
    conn.commit()
    conn.close()

    # --- Build Incident 5: WiFi Recurrence (new active incident) ---
    inc5_id = create_incident(
        title="WiFi Recurrence - CS Department (Month 2)",
        category="Internet/WiFi",
        location="CS Department - Lab 201",
        root_cause="RECURRENCE: Previous resolution (AP restart) did not address underlying bandwidth infrastructure"
    )
    for cid in [12, 13]:
        link_complaint_to_incident(cid, inc5_id, 0.90, "Recurrence of WiFi failure, CS department")

    # Mark previous incident as recurred
    mark_incident_recurrence(inc1_id, days=27)

    # Mark new incident as Recurrence status
    conn = get_conn()
    conn.execute("UPDATE incidents SET status='Recurrence', recurrence_count=1, created_at=?, updated_at=? WHERE id=?",
                 (adjust_timestamp(3), adjust_timestamp(2), inc5_id))
    conn.commit()
    conn.close()

    # --- Build Incident 6: Electrical Recurrence ---
    inc6_id = create_incident(
        title="Power Failure Recurrence - Hostel Block A",
        category="Electrical",
        location="Hostel Block A",
        root_cause="RECURRENCE: MCB patch insufficient; aging wiring infrastructure requires full replacement"
    )
    link_complaint_to_incident(14, inc6_id, 0.88, "Recurrence of Block A electrical failure")
    mark_incident_recurrence(inc2_id, days=15)
    conn = get_conn()
    conn.execute("UPDATE incidents SET status='Recurrence', recurrence_count=1, created_at=?, updated_at=? WHERE id=?",
                 (adjust_timestamp(5), adjust_timestamp(5), inc6_id))
    conn.commit()
    conn.close()

    # Standalone complaints (noise, safety) remain unlinked / open
    conn = get_conn()
    conn.execute("UPDATE complaints SET status='Open' WHERE id IN (15,16)")
    conn.commit()
    conn.close()

    return {
        "complaints": len(DEMO_COMPLAINTS),
        "incidents": 6,
        "recurrences": 2,
    }
