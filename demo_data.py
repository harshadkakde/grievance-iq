"""
GrievanceIQ - Demo Data Seeder (30 Realistic Campus Complaints)
Covers all 8 campus categories, paraphrased complaints, unrelated singletons,
resolved incidents, and active recurrences for hackathon demonstration.
"""
from datetime import datetime, timedelta
import random

import database as db
from similarity import map_department, generate_complaint_summary


DEMO_COMPLAINTS = [
    # ── 1-5: Unlinked individually-worded Wi-Fi/network complaints in Block B (Demo Scenario Steps 2-9) ──
    {
        "title": "Wi-Fi isn't working in Block B",
        "description": "Wi-Fi isn't working in Block B classrooms since 9 AM. Students cannot load course portals.",
        "location": "Block B",
        "category": "Wi-Fi/network",
        "severity": "High",
        "days_ago": 4,
    },
    {
        "title": "Internet keeps disconnecting in B wing",
        "description": "Internet keeps disconnecting in B wing every 10 minutes during lectures and lab sessions.",
        "location": "B wing",
        "category": "Wi-Fi/network",
        "severity": "High",
        "days_ago": 3,
    },
    {
        "title": "Students cannot connect to the network near the lab",
        "description": "Students cannot connect to the network near the Block B computer lab. Authentication times out.",
        "location": "Block B Lab",
        "category": "Wi-Fi/network",
        "severity": "Critical",
        "days_ago": 2,
    },
    {
        "title": "Wireless connection drops repeatedly in Block B",
        "description": "Campus wireless signal shows connected with no internet access on Block B second floor.",
        "location": "Block B - 2nd Floor",
        "category": "Wi-Fi/network",
        "severity": "High",
        "days_ago": 1,
    },
    {
        "title": "Very slow internet speed in B wing study area",
        "description": "Speed test shows under 0.5 Mbps in B wing. Online quiz submissions are failing.",
        "location": "B wing",
        "category": "Wi-Fi/network",
        "severity": "Medium",
        "days_ago": 1,
    },

    # ── 6-8: Earlier CS Lab Wi-Fi cluster (Resolved 20 days ago) ──
    {
        "title": "Wi-Fi down in CS Lab 201",
        "description": "Complete wireless outage in CS Lab 201 during morning practical exam.",
        "location": "CS Department - Lab 201",
        "category": "Wi-Fi/network",
        "severity": "Critical",
        "days_ago": 25,
    },
    {
        "title": "Network unavailable in CS Lab 201",
        "description": "Lab 201 Wi-Fi router appears frozen. No student laptops can obtain an IP address.",
        "location": "CS Department - Lab 201",
        "category": "Wi-Fi/network",
        "severity": "High",
        "days_ago": 24,
    },
    {
        "title": "CS Department 2nd floor internet outage",
        "description": "Entire CS second floor lost wireless connectivity after 11 AM.",
        "location": "CS Department - Lab 201",
        "category": "Wi-Fi/network",
        "severity": "High",
        "days_ago": 23,
    },

    # ── 9-10: Returning CS Lab Wi-Fi complaints (Recurrence!) ──
    {
        "title": "Wi-Fi again not working in CS Lab 201",
        "description": "Same issue returned in CS Lab 201! Wireless drops again during exam prep. Previous restart did not hold.",
        "location": "CS Department - Lab 201",
        "category": "Wi-Fi/network",
        "severity": "Critical",
        "days_ago": 3,
    },
    {
        "title": "CS Lab 201 network disconnecting repeatedly",
        "description": "Internet disconnects every 15 minutes in CS Lab 201 just like last month.",
        "location": "CS Department - Lab 201",
        "category": "Wi-Fi/network",
        "severity": "High",
        "days_ago": 2,
    },

    # ── 11-13: Hostel Block A Electricity (Resolved 18 days ago) ──
    {
        "title": "Power outage in Hostel Block A",
        "description": "Complete power failure in Block A rooms 101-150 since 2 AM. Fans and lights off.",
        "location": "Hostel Block A",
        "category": "Electricity",
        "severity": "Critical",
        "days_ago": 22,
    },
    {
        "title": "Frequent MCB tripping in Block A hostel",
        "description": "Main MCB trips multiple times every evening in Hostel Block A.",
        "location": "Hostel Block A",
        "category": "Electricity",
        "severity": "High",
        "days_ago": 21,
    },
    {
        "title": "Sparks from switchboard in Block A Room 115",
        "description": "Sparks and burning smell from switchboard in Room 115. Immediate electrical check needed.",
        "location": "Hostel Block A - Room 115",
        "category": "Electricity",
        "severity": "Critical",
        "days_ago": 20,
    },

    # ── 14: Returning Hostel Block A Electricity complaint (Recurrence!) ──
    {
        "title": "Power trips again in Hostel Block A",
        "description": "Hostel Block A electricity is tripping again every night. Previous MCB replacement was temporary.",
        "location": "Hostel Block A",
        "category": "Electricity",
        "severity": "High",
        "days_ago": 4,
    },

    # ── 15-18: Water supply cluster (Girls Hostel - Active Investigating) ──
    {
        "title": "Water leakage in Girls Hostel washroom",
        "description": "Continuous water leakage from ceiling riser pipe on ground floor washroom. Floor is slippery.",
        "location": "Girls Hostel - Ground Floor",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 14,
    },
    {
        "title": "Blocked washroom drains in Girls Hostel",
        "description": "Ground floor washroom drains are clogged and water is backing up.",
        "location": "Girls Hostel - Ground Floor",
        "category": "Water supply",
        "severity": "High",
        "days_ago": 13,
    },
    {
        "title": "No morning water supply in Girls Hostel",
        "description": "Taps run dry between 6 AM and 9 AM when demand is highest.",
        "location": "Girls Hostel",
        "category": "Water supply",
        "severity": "Medium",
        "days_ago": 12,
    },
    {
        "title": "Low water pressure on Girls Hostel 2nd floor",
        "description": "Very weak water flow in 2nd floor washrooms all week.",
        "location": "Girls Hostel",
        "category": "Water supply",
        "severity": "Medium",
        "days_ago": 10,
    },

    # ── 19-21: Classroom equipment cluster (Academic Block - Active) ──
    {
        "title": "Projector not turning on in Room 204",
        "description": "Ceiling projector in Academic Block Room 204 blinks red and shuts off after 2 minutes.",
        "location": "Academic Block - Room 204",
        "category": "Classroom equipment",
        "severity": "High",
        "days_ago": 9,
    },
    {
        "title": "Smartboard HDMI connection failing in Room 204",
        "description": "HDMI wall port in Room 204 shows no signal for faculty laptops.",
        "location": "Academic Block - Room 204",
        "category": "Classroom equipment",
        "severity": "Medium",
        "days_ago": 8,
    },
    {
        "title": "Classroom AC & mic not working in Room 206",
        "description": "Air conditioning unit blows warm air and wireless podium mic has no audio in Room 206.",
        "location": "Academic Block - Room 206",
        "category": "Classroom equipment",
        "severity": "Medium",
        "days_ago": 7,
    },

    # ── 22-24: Cleanliness cluster (Main Canteen - Active) ──
    {
        "title": "Overflowing garbage bins near Main Canteen",
        "description": "Waste bins outside Main Canteen have not been cleared for 3 days. Foul smell.",
        "location": "Main Canteen",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 11,
    },
    {
        "title": "Unhygienic kitchen & dining floor in Main Canteen",
        "description": "Dining tables and kitchen prep floor are dirty. Several students reported stomach upset.",
        "location": "Main Canteen",
        "category": "Cleanliness",
        "severity": "Critical",
        "days_ago": 10,
    },
    {
        "title": "Pest & stray animal issue near Canteen waste area",
        "description": "Uncollected food waste behind Main Canteen is attracting stray dogs and flies.",
        "location": "Main Canteen",
        "category": "Cleanliness",
        "severity": "High",
        "days_ago": 9,
    },

    # ── 25-27: Hostel maintenance & Transport (Resolved & Active) ──
    {
        "title": "Broken corridor door lock in Hostel Block A",
        "description": "East wing corridor fire door latch in Block A is broken and does not close securely.",
        "location": "Hostel Block A",
        "category": "Hostel maintenance",
        "severity": "Medium",
        "days_ago": 16,
    },
    {
        "title": "Torn window mosquito mesh in Girls Hostel Room 308",
        "description": "Window mesh is torn allowing mosquitoes inside at night.",
        "location": "Girls Hostel",
        "category": "Hostel maintenance",
        "severity": "Low",
        "days_ago": 15,
    },
    {
        "title": "Campus Shuttle Route 2 delayed every morning",
        "description": "Route 2 morning bus arrives 25 minutes late at City Gate stop causing missed 9 AM classes.",
        "location": "Campus Main Gate - Bus Stop",
        "category": "Transport",
        "severity": "Medium",
        "days_ago": 6,
    },

    # ── 28-30: Unrelated standalone complaints across Other facilities / Transport ──
    {
        "title": "Library 2nd floor printer out of toner",
        "description": "Student self-service printer on Library 2nd floor shows toner empty error.",
        "location": "Library",
        "category": "Other facilities",
        "severity": "Low",
        "days_ago": 5,
    },
    {
        "title": "Broken staircase railing in Sports Complex",
        "description": "Metal railing on the 3rd floor spectator stairs in Sports Complex is loose and unsafe.",
        "location": "Sports Complex",
        "category": "Other facilities",
        "severity": "Critical",
        "days_ago": 4,
    },
    {
        "title": "Shuttle Bus #4 AC not cooling on afternoon trip",
        "description": "AC compressor on Shuttle Bus #4 stopped working during the 4 PM return trip.",
        "location": "Transport Yard",
        "category": "Transport",
        "severity": "Medium",
        "days_ago": 3,
    },
]


def adjust_timestamp(days_ago: int) -> str:
    base = datetime.utcnow() - timedelta(days=days_ago)
    base += timedelta(hours=random.randint(8, 19), minutes=random.randint(0, 59))
    return base.isoformat()


def seed_demo_data():
    """Initializes and seeds the active DB with 30 realistic campus complaints."""
    db.init_db()
    conn = db.get_conn()
    conn.execute("DELETE FROM recurrence_events")
    conn.execute("DELETE FROM incident_links")
    conn.execute("DELETE FROM resolution_memory")
    conn.execute("UPDATE complaints SET incident_id=NULL")
    conn.execute("DELETE FROM incidents")
    conn.execute("DELETE FROM complaints")
    conn.execute("DELETE FROM sqlite_sequence")
    conn.commit()
    conn.close()

    for c_data in DEMO_COMPLAINTS:
        days = c_data["days_ago"]
        ts = adjust_timestamp(days)
        dept = map_department(c_data["category"])
        summary = generate_complaint_summary(
            c_data["title"], c_data["description"], c_data["location"], c_data["category"]
        )
        conn = db.get_conn()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO complaints (title, description, location, category, severity,
                                    status, assigned_department, ai_summary,
                                    created_at, updated_at)
            VALUES (?,?,?,?,?,'Open',?,?,?,?)
        """, (
            c_data["title"], c_data["description"], c_data["location"],
            c_data["category"], c_data["severity"], dept, summary, ts, ts,
        ))
        cid = cur.lastrowid
        cur.execute("UPDATE complaints SET complaint_code=? WHERE id=?", (f"GRV-{cid:04d}", cid))
        conn.commit()
        conn.close()

    # Incident 1: CS Lab 201 Wi-Fi (Resolved 20 days ago -> Recurred via complaints 9, 10)
    inc1_id = db.create_incident(
        title="CS Lab 201 Wi-Fi Outage",
        category="Wi-Fi/network",
        location="CS Department - Lab 201",
        root_cause="Probable: AP overload or DHCP pool exhaustion during peak exam hours",
    )
    db.confirm_incident_cluster(inc1_id)
    for cid in [6, 7, 8]:
        db.link_complaint_to_incident(cid, inc1_id, 0.88, "Same CS Lab 201 Wi-Fi outage")

    res_ts1 = adjust_timestamp(20)
    db.resolve_incident(
        inc1_id,
        action_taken="Restarted Lab 201 access point and cleared DHCP leases.",
        resolved_by="IT Infrastructure",
        root_cause_note="Temporary AP restart; underlying capacity/hardware not audited",
        resolved_at=res_ts1,
        fix_notes="Power-cycled AP and advised wired backup for exams",
        followup_status="Monitoring",
    )
    for cid in [9, 10]:
        db.link_complaint_to_incident(cid, inc1_id, 0.90, "Recurrence: same category (Wi-Fi/network); exact location match (CS Department - Lab 201)")
        db.mark_incident_recurrence(
            inc1_id,
            days=17,
            trigger_complaint_id=cid,
            similarity_score=0.90,
            match_reason="same category (Wi-Fi/network); exact location (CS Department - Lab 201)",
        )

    # Incident 2: Hostel Block A Electricity (Resolved 18 days ago -> Recurred via complaint 14)
    inc2_id = db.create_incident(
        title="Hostel Block A Power Failure & MCB Tripping",
        category="Electricity",
        location="Hostel Block A",
        root_cause="Probable: Overloaded MCB distribution panel and aging wiring",
    )
    db.confirm_incident_cluster(inc2_id)
    for cid in [11, 12, 13]:
        db.link_complaint_to_incident(cid, inc2_id, 0.86, "Same Block A electrical tripping")

    res_ts2 = adjust_timestamp(18)
    db.resolve_incident(
        inc2_id,
        action_taken="Replaced tripped MCB and patched Room 115 switchboard.",
        resolved_by="Electrical Maintenance",
        root_cause_note="MCB replaced; aging feeder wiring not replaced",
        resolved_at=res_ts2,
        fix_notes="Installed replacement MCB on Block A panel",
        followup_status="Monitoring",
    )
    db.link_complaint_to_incident(14, inc2_id, 0.85, "Recurrence: same category (Electricity); exact location (Hostel Block A)")
    db.mark_incident_recurrence(
        inc2_id,
        days=14,
        trigger_complaint_id=14,
        similarity_score=0.85,
        match_reason="same category (Electricity); exact location (Hostel Block A)",
    )

    # Incident 3: Girls Hostel Water supply (Investigating)
    inc3_id = db.create_incident(
        title="Girls Hostel Water Supply & Leakage",
        category="Water supply",
        location="Girls Hostel - Ground Floor",
        root_cause="Probable: Concealed riser pipe leak and morning pump schedule mismatch",
    )
    for cid in [15, 16, 17, 18]:
        db.link_complaint_to_incident(cid, inc3_id, 0.82, "Same Girls Hostel water supply cluster")
    db.mark_incident_investigating(inc3_id)

    # Incident 4: Academic Block Classroom equipment (Active)
    inc4_id = db.create_incident(
        title="Academic Block AV & Projector Failures",
        category="Classroom equipment",
        location="Academic Block - Room 204",
        root_cause="Probable: Aging projector/HDMI distribution hardware",
    )
    for cid in [19, 20, 21]:
        db.link_complaint_to_incident(cid, inc4_id, 0.78, "Same Academic Block classroom equipment cluster")

    # Incident 5: Main Canteen Cleanliness (Active)
    inc5_id = db.create_incident(
        title="Main Canteen Waste & Hygiene Backlog",
        category="Cleanliness",
        location="Main Canteen",
        root_cause="Probable: Insufficient waste collection frequency for canteen load",
    )
    for cid in [22, 23, 24]:
        db.link_complaint_to_incident(cid, inc5_id, 0.84, "Same Main Canteen cleanliness cluster")

    # Incident 6: Hostel Maintenance (Resolved and holding)
    inc6_id = db.create_incident(
        title="Hostel Fixture Repairs (Block A & Girls Hostel)",
        category="Hostel maintenance",
        location="Hostel Block A",
        root_cause="Routine hardware wear on door latch and window mesh",
    )
    db.confirm_incident_cluster(inc6_id)
    for cid in [25, 26]:
        db.link_complaint_to_incident(cid, inc6_id, 0.68, "Hostel maintenance batch")
    db.resolve_incident(
        inc6_id,
        action_taken="Replaced fire-door latch in Block A and installed new window mesh in Room 308.",
        resolved_by="Hostel Estate & Maintenance",
        root_cause_note="Routine wear resolved with new hardware",
        resolved_at=adjust_timestamp(12),
        fix_notes="Hardware replaced and verified by hostel warden",
        followup_status="Verified Holding",
    )

    return {
        "complaints": len(DEMO_COMPLAINTS),
        "incidents": 6,
        "recurrences": 2,
        "unlinked_demo_cluster": 5,
    }
