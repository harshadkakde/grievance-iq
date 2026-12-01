"""
GrievanceIQ - Database Layer
SQLite schema and all data access functions.
"""
import sqlite3
import json
import os
from datetime import datetime, timezone
from pathlib import Path

_CUSTOM_DB_ENV = os.environ.get("GRIEVANCEIQ_DB_PATH", "").strip()
LIVE_DB_PATH = Path(_CUSTOM_DB_ENV) if _CUSTOM_DB_ENV else (Path(__file__).parent / "grievanceiq.db")
DEMO_DB_PATH = Path(__file__).parent / "grievanceiq_demo.db"
DB_PATH = LIVE_DB_PATH


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat()


def get_conn():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS complaints (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_code      TEXT    UNIQUE,
        title               TEXT    NOT NULL,
        description         TEXT    NOT NULL,
        location            TEXT    NOT NULL,
        state_ut            TEXT,
        district            TEXT,
        locality            TEXT,
        pin_code            TEXT,
        address_landmark    TEXT,
        category            TEXT    NOT NULL,
        severity            TEXT    NOT NULL CHECK(severity IN ('Low','Medium','High','Critical')),
        status              TEXT    NOT NULL DEFAULT 'Open'
                                CHECK(status IN ('Open','In Progress','Resolved','Closed')),
        assigned_department TEXT,
        routing_status      TEXT    NOT NULL DEFAULT 'Pending Review',
        ai_summary          TEXT,
        ai_analysis_json    TEXT,
        created_at          TEXT    NOT NULL,
        updated_at          TEXT    NOT NULL,
        incident_id         INTEGER REFERENCES incidents(id)
    );

    CREATE TABLE IF NOT EXISTS routing_rules (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        category        TEXT    NOT NULL DEFAULT '*',
        state_ut        TEXT    NOT NULL DEFAULT '*',
        district        TEXT    NOT NULL DEFAULT '*',
        assigned_team   TEXT    NOT NULL,
        notes           TEXT,
        active          INTEGER NOT NULL DEFAULT 1,
        created_at      TEXT    NOT NULL,
        updated_at      TEXT    NOT NULL
    );

    CREATE TABLE IF NOT EXISTS complaint_audit_log (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id    INTEGER NOT NULL REFERENCES complaints(id),
        changed_by      TEXT    NOT NULL DEFAULT 'System',
        action_type     TEXT    NOT NULL,
        old_value       TEXT,
        new_value       TEXT,
        note            TEXT,
        changed_at      TEXT    NOT NULL
    );

    CREATE TABLE IF NOT EXISTS incidents (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        title           TEXT    NOT NULL,
        category        TEXT    NOT NULL,
        location        TEXT    NOT NULL,
        status          TEXT    NOT NULL DEFAULT 'Active'
                            CHECK(status IN ('Active','Investigating','Resolved','Recurrence','Reopened')),
        root_cause      TEXT,
        resolution_note TEXT,
        resolved_at     TEXT,
        created_at      TEXT    NOT NULL,
        updated_at      TEXT    NOT NULL,
        recurrence_count INTEGER NOT NULL DEFAULT 0,
        confirmed       INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS resolution_memory (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        incident_id     INTEGER NOT NULL REFERENCES incidents(id),
        action_taken    TEXT    NOT NULL,
        resolved_by     TEXT    NOT NULL,
        fix_notes       TEXT,
        previous_complaint_count INTEGER NOT NULL DEFAULT 0,
        followup_status TEXT    NOT NULL DEFAULT 'Monitoring',
        effective       INTEGER NOT NULL DEFAULT 1,
        recurred        INTEGER NOT NULL DEFAULT 0,
        resolved_at     TEXT    NOT NULL,
        days_until_recurrence INTEGER
    );

    CREATE TABLE IF NOT EXISTS recurrence_events (
        id                   INTEGER PRIMARY KEY AUTOINCREMENT,
        incident_id          INTEGER NOT NULL REFERENCES incidents(id),
        trigger_complaint_id INTEGER REFERENCES complaints(id),
        similarity_score     REAL    NOT NULL DEFAULT 0.0,
        match_reason         TEXT,
        detected_at          TEXT    NOT NULL
    );

    CREATE TABLE IF NOT EXISTS incident_links (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id    INTEGER NOT NULL REFERENCES complaints(id),
        incident_id     INTEGER NOT NULL REFERENCES incidents(id),
        similarity_score REAL   NOT NULL DEFAULT 0.0,
        link_reason     TEXT,
        linked_at       TEXT    NOT NULL
    );
    """)
    # Safe migrations for existing databases
    for alter_sql in [
        "ALTER TABLE resolution_memory ADD COLUMN fix_notes TEXT",
        "ALTER TABLE resolution_memory ADD COLUMN previous_complaint_count INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE resolution_memory ADD COLUMN followup_status TEXT NOT NULL DEFAULT 'Monitoring'",
        "ALTER TABLE complaints ADD COLUMN complaint_code TEXT",
        "ALTER TABLE complaints ADD COLUMN assigned_department TEXT",
        "ALTER TABLE complaints ADD COLUMN ai_summary TEXT",
        "ALTER TABLE complaints ADD COLUMN ai_analysis_json TEXT",
        "ALTER TABLE complaints ADD COLUMN state_ut TEXT",
        "ALTER TABLE complaints ADD COLUMN district TEXT",
        "ALTER TABLE complaints ADD COLUMN locality TEXT",
        "ALTER TABLE complaints ADD COLUMN pin_code TEXT",
        "ALTER TABLE complaints ADD COLUMN address_landmark TEXT",
        "ALTER TABLE complaints ADD COLUMN routing_status TEXT NOT NULL DEFAULT 'Pending Review'",
        "ALTER TABLE incidents ADD COLUMN confirmed INTEGER NOT NULL DEFAULT 0",
    ]:
        try:
            cur.execute(alter_sql)
        except sqlite3.OperationalError:
            pass

    # Migrate incidents CHECK constraint if older schema lacks Investigating/Reopened
    inc_sql_row = cur.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='incidents'"
    ).fetchone()
    if inc_sql_row and "Investigating" not in (inc_sql_row[0] or ""):
        cur.execute("PRAGMA foreign_keys=OFF")
        cur.executescript("""
            CREATE TABLE incidents_new (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                title            TEXT    NOT NULL,
                category         TEXT    NOT NULL,
                location         TEXT    NOT NULL,
                status           TEXT    NOT NULL DEFAULT 'Active'
                                     CHECK(status IN ('Active','Investigating','Resolved','Recurrence','Reopened')),
                root_cause       TEXT,
                resolution_note  TEXT,
                resolved_at      TEXT,
                created_at       TEXT    NOT NULL,
                updated_at       TEXT    NOT NULL,
                recurrence_count INTEGER NOT NULL DEFAULT 0,
                confirmed        INTEGER NOT NULL DEFAULT 0
            );
            INSERT INTO incidents_new (
                id, title, category, location, status, root_cause, resolution_note,
                resolved_at, created_at, updated_at, recurrence_count, confirmed
            )
            SELECT id, title, category, location, status, root_cause, resolution_note,
                   resolved_at, created_at, updated_at, recurrence_count, confirmed
            FROM incidents;
            DROP TABLE incidents;
            ALTER TABLE incidents_new RENAME TO incidents;
        """)
        cur.execute("PRAGMA foreign_keys=ON")

    # Backfill complaint_code for any legacy rows
    cur.execute("UPDATE complaints SET complaint_code = printf('GRV-%04d', id) WHERE complaint_code IS NULL OR complaint_code = ''")
    conn.commit()
    conn.close()


# ── Complaints ─────────────────────────────────────────────────────────────────

def find_duplicate_complaint(title, description, location):
    """
    Checks for an existing open/in-progress complaint with the same normalized
    location and either matching title or matching description.
    Returns the matching complaint dict if found, else None.
    """
    norm_title = " ".join(title.lower().split())
    norm_desc = " ".join(description.lower().split())
    norm_loc = " ".join(location.lower().split())
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM complaints
        WHERE status IN ('Open', 'In Progress')
          AND lower(trim(location)) = ?
    """, (norm_loc,)).fetchall()
    conn.close()
    for r in rows:
        r_dict = dict(r)
        r_title = " ".join(r_dict["title"].lower().split())
        r_desc = " ".join(r_dict["description"].lower().split())
        if r_title == norm_title or r_desc == norm_desc:
            return r_dict
    return None


def insert_complaint(title, description, location, category, severity,
                     assigned_department=None, ai_summary=None, ai_analysis=None,
                     state_ut=None, district=None, locality=None, pin_code=None,
                     address_landmark=None, routing_status=None):
    now = datetime.utcnow().isoformat()
    ai_json = json.dumps(ai_analysis) if isinstance(ai_analysis, dict) else ai_analysis
    r_status = routing_status or ("Routed" if (assigned_department and assigned_department != "Unassigned") else "Pending Review")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO complaints (title, description, location, state_ut, district,
                                locality, pin_code, address_landmark, category, severity,
                                status, assigned_department, routing_status, ai_summary,
                                ai_analysis_json, created_at, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,'Open',?,?,?,?,?,?)
    """, (title, description, location, state_ut, district, locality, pin_code,
          address_landmark, category, severity, assigned_department, r_status,
          ai_summary, ai_json, now, now))
    cid = cur.lastrowid
    code = f"GRV-{cid:04d}"
    cur.execute("UPDATE complaints SET complaint_code=? WHERE id=?", (code, cid))
    cur.execute("""
        INSERT INTO complaint_audit_log (complaint_id, changed_by, action_type, old_value, new_value, note, changed_at)
        VALUES (?,?,?,?,?,?,?)
    """, (cid, "Intake", "Created", "", f"Status: Open · Team: {assigned_department or 'Unassigned'}", r_status, now))
    conn.commit()
    conn.close()
    return cid


def update_complaint_ai_analysis(cid, analysis_dict):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("""
        UPDATE complaints
        SET ai_summary=?, ai_analysis_json=?, updated_at=?
        WHERE id=?
    """, (analysis_dict.get("summary"), json.dumps(analysis_dict), now, cid))
    conn.commit()
    conn.close()


def get_all_complaints(
    status_filter=None,
    category_filter=None,
    search_query=None,
    state_filter=None,
    district_filter=None,
    team_filter=None,
    severity_filter=None,
):
    conn = get_conn()
    cur = conn.cursor()
    q = "SELECT c.*, i.title as incident_title, i.status as incident_status FROM complaints c LEFT JOIN incidents i ON c.incident_id = i.id WHERE 1=1"
    params = []
    if status_filter and status_filter != "All":
        q += " AND c.status = ?"
        params.append(status_filter)
    if category_filter and category_filter != "All":
        q += " AND c.category = ?"
        params.append(category_filter)
    if severity_filter and severity_filter != "All":
        q += " AND c.severity = ?"
        params.append(severity_filter)
    if state_filter and state_filter != "All":
        q += " AND c.state_ut = ?"
        params.append(state_filter)
    if district_filter and district_filter != "All":
        q += " AND lower(coalesce(c.district,'')) LIKE ?"
        params.append(f"%{district_filter.strip().lower()}%")
    if team_filter and team_filter != "All":
        if team_filter == "Unassigned":
            q += " AND (c.assigned_department IS NULL OR c.assigned_department = '' OR c.assigned_department = 'Unassigned')"
        else:
            q += " AND c.assigned_department = ?"
            params.append(team_filter)
    if search_query:
        q += " AND (c.title LIKE ? OR c.description LIKE ? OR c.location LIKE ? OR c.complaint_code LIKE ? OR c.assigned_department LIKE ? OR coalesce(c.state_ut,'') LIKE ? OR coalesce(c.district,'') LIKE ? OR coalesce(c.pin_code,'') LIKE ?)"
        params += [f"%{search_query}%"] * 8
    q += " ORDER BY c.created_at DESC"
    rows = cur.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_complaint_by_code(code: str):
    if not code or not code.strip():
        return None
    norm_code = code.strip().upper()
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM complaints WHERE upper(complaint_code)=?",
        (norm_code,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_complaint_department(cid, department, changed_by="Staff", note=""):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    prev = conn.execute("SELECT assigned_department FROM complaints WHERE id=?", (cid,)).fetchone()
    old_val = prev[0] if prev else None
    new_team = (department or "").strip() or "Unassigned"
    r_status = "Routed" if new_team != "Unassigned" else "Pending Review"
    conn.execute(
        "UPDATE complaints SET assigned_department=?, routing_status=?, updated_at=? WHERE id=?",
        (new_team, r_status, now, cid),
    )
    if (old_val or "") != new_team:
        conn.execute(
            """
            INSERT INTO complaint_audit_log (complaint_id, changed_by, action_type, old_value, new_value, note, changed_at)
            VALUES (?,?,?,?,?,?,?)
            """,
            (cid, changed_by, "Assignment", old_val or "Unassigned", new_team, note, now),
        )
    conn.commit()
    conn.close()


def update_complaint_category(cid, category, changed_by="Staff", note=""):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    prev = conn.execute("SELECT category FROM complaints WHERE id=?", (cid,)).fetchone()
    old_val = prev[0] if prev else None
    conn.execute("UPDATE complaints SET category=?, updated_at=? WHERE id=?", (category, now, cid))
    if old_val != category:
        conn.execute(
            """
            INSERT INTO complaint_audit_log (complaint_id, changed_by, action_type, old_value, new_value, note, changed_at)
            VALUES (?,?,?,?,?,?,?)
            """,
            (cid, changed_by, "Category Correction", old_val or "", category, note, now),
        )
    conn.commit()
    conn.close()


def get_complaint(cid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM complaints WHERE id=?", (cid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_complaint_status(cid, status, changed_by="Staff", note=""):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    prev = conn.execute("SELECT status FROM complaints WHERE id=?", (cid,)).fetchone()
    old_val = prev[0] if prev else None
    conn.execute("UPDATE complaints SET status=?, updated_at=? WHERE id=?", (status, now, cid))
    if old_val != status:
        conn.execute(
            """
            INSERT INTO complaint_audit_log (complaint_id, changed_by, action_type, old_value, new_value, note, changed_at)
            VALUES (?,?,?,?,?,?,?)
            """,
            (cid, changed_by, "Status Change", old_val or "", status, note, now),
        )
    conn.commit()
    conn.close()


def get_complaint_audit_log(cid):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM complaint_audit_log WHERE complaint_id=? ORDER BY changed_at DESC, id DESC",
        (cid,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Configurable Routing Rules ────────────────────────────────────────────────

def get_routing_rules(active_only=False):
    conn = get_conn()
    q = "SELECT * FROM routing_rules"
    if active_only:
        q += " WHERE active = 1"
    q += " ORDER BY id DESC"
    rows = conn.execute(q).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_routing_rule(category, state_ut, district, assigned_team, notes=""):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO routing_rules (category, state_ut, district, assigned_team, notes, active, created_at, updated_at)
        VALUES (?,?,?,?,?,1,?,?)
        """,
        (
            (category or "*").strip() or "*",
            (state_ut or "*").strip() or "*",
            (district or "*").strip() or "*",
            assigned_team.strip(),
            (notes or "").strip(),
            now,
            now,
        ),
    )
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


def toggle_routing_rule(rule_id, active: bool):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("UPDATE routing_rules SET active=?, updated_at=? WHERE id=?", (1 if active else 0, now, rule_id))
    conn.commit()
    conn.close()


def delete_routing_rule(rule_id):
    conn = get_conn()
    conn.execute("DELETE FROM routing_rules WHERE id=?", (rule_id,))
    conn.commit()
    conn.close()


def get_distinct_assigned_teams():
    conn = get_conn()
    rows = conn.execute(
        "SELECT DISTINCT assigned_department FROM complaints WHERE assigned_department IS NOT NULL AND trim(assigned_department) != '' AND assigned_department != 'Unassigned' ORDER BY assigned_department"
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_all_audit_logs_map():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM complaint_audit_log ORDER BY changed_at DESC, id DESC"
    ).fetchall()
    conn.close()
    result = {}
    for r in rows:
        d = dict(r)
        result.setdefault(d["complaint_id"], []).append(d)
    return result


def get_all_resolution_history_map():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM resolution_memory ORDER BY resolved_at DESC, id DESC"
    ).fetchall()
    conn.close()
    result = {}
    for r in rows:
        d = dict(r)
        result.setdefault(d["incident_id"], []).append(d)
    return result


def link_complaint_to_incident(complaint_id, incident_id, score, reason):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("UPDATE complaints SET incident_id=?, updated_at=? WHERE id=?",
                 (incident_id, now, complaint_id))
    conn.execute("""
        INSERT OR REPLACE INTO incident_links
        (complaint_id, incident_id, similarity_score, link_reason, linked_at)
        VALUES (?,?,?,?,?)
    """, (complaint_id, incident_id, score, reason, now))
    conn.commit()
    conn.close()


# ── Incidents ──────────────────────────────────────────────────────────────────

def create_incident(title, category, location, root_cause=None):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO incidents (title, category, location, root_cause,
                               status, created_at, updated_at)
        VALUES (?,?,?,?,'Active',?,?)
    """, (title, category, location, root_cause, now, now))
    iid = cur.lastrowid
    conn.commit()
    conn.close()
    return iid


def get_all_incidents():
    conn = get_conn()
    rows = conn.execute("""
        SELECT i.*,
               COUNT(c.id) as complaint_count,
               MIN(c.created_at) as first_reported,
               MAX(c.created_at) as last_reported
        FROM incidents i
        LEFT JOIN complaints c ON c.incident_id = i.id
        GROUP BY i.id
        ORDER BY i.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def confirm_incident_cluster(iid):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("UPDATE incidents SET confirmed=1, updated_at=? WHERE id=?", (now, iid))
    conn.commit()
    conn.close()


def mark_incident_investigating(iid):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("""
        UPDATE incidents SET status='Investigating', confirmed=1, updated_at=? WHERE id=?
    """, (now, iid))
    conn.execute("""
        UPDATE complaints SET status='In Progress', updated_at=? WHERE incident_id=? AND status='Open'
    """, (now, iid))
    conn.commit()
    conn.close()


def reopen_incident(iid, reason=""):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("""
        UPDATE incidents SET status='Reopened', updated_at=? WHERE id=?
    """, (now, iid))
    conn.execute("""
        UPDATE resolution_memory SET followup_status='Reopened', effective=0
        WHERE incident_id=?
    """, (iid,))
    conn.execute("""
        UPDATE complaints SET status='Open', updated_at=? WHERE incident_id=? AND status='Resolved'
    """, (now, iid))
    if reason:
        conn.execute("""
            INSERT INTO recurrence_events (incident_id, trigger_complaint_id,
                                           similarity_score, match_reason, detected_at)
            VALUES (?,NULL,1.0,?,?)
        """, (iid, f"Reopened by admin: {reason}", now))
    conn.commit()
    conn.close()


def get_unlinked_complaints():
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM complaints
        WHERE incident_id IS NULL AND status IN ('Open', 'In Progress')
        ORDER BY created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_incident(iid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM incidents WHERE id=?", (iid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_incident_complaints(iid):
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.*, il.similarity_score, il.link_reason
        FROM complaints c
        JOIN incident_links il ON il.complaint_id = c.id
        WHERE il.incident_id = ?
        ORDER BY c.created_at
    """, (iid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_incident_complaints_map():
    """Single-query batch fetch returning {incident_id: [complaint_dicts]} to avoid N+1 queries."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT c.*, il.incident_id as link_incident_id, il.similarity_score, il.link_reason
        FROM complaints c
        JOIN incident_links il ON il.complaint_id = c.id
        ORDER BY c.created_at
    """).fetchall()
    conn.close()
    grouped = {}
    for r in rows:
        d = dict(r)
        iid = d.pop("link_incident_id")
        grouped.setdefault(iid, []).append(d)
    return grouped


def resolve_incident(iid, action_taken, resolved_by="", root_cause_note="",
                     resolved_at=None, fix_notes="", followup_status="Monitoring"):
    now = datetime.utcnow().isoformat()
    if resolved_at is None:
        res_ts = now
    elif hasattr(resolved_at, "isoformat"):
        iso = resolved_at.isoformat()
        if len(iso) > 10:
            res_ts = iso
        elif iso == datetime.utcnow().date().isoformat():
            res_ts = now
        else:
            res_ts = f"{iso}T23:59:59"
    else:
        res_ts = str(resolved_at)

    dept = resolved_by.strip() if resolved_by and resolved_by.strip() else "Unassigned / Admin"
    notes = fix_notes.strip() if fix_notes and fix_notes.strip() else (root_cause_note or "")

    conn = get_conn()
    prev_count = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE incident_id=?", (iid,)
    ).fetchone()[0]

    conn.execute("""
        UPDATE incidents SET status='Resolved', resolution_note=?,
            root_cause=?, resolved_at=?, updated_at=? WHERE id=?
    """, (action_taken, root_cause_note, res_ts, now, iid))
    conn.execute("""
        INSERT INTO resolution_memory (incident_id, action_taken, resolved_by,
                                       fix_notes, previous_complaint_count,
                                       followup_status, effective, recurred, resolved_at)
        VALUES (?,?,?,?,?,?,1,0,?)
    """, (iid, action_taken, dept, notes, prev_count, followup_status, res_ts))
    # Mark all linked complaints as Resolved
    conn.execute("""
        UPDATE complaints SET status='Resolved', updated_at=?
        WHERE incident_id=?
    """, (now, iid))
    conn.commit()
    conn.close()


def mark_incident_recurrence(iid, days=None, trigger_complaint_id=None,
                             similarity_score=0.0, match_reason=""):
    now = datetime.utcnow().isoformat()
    conn = get_conn()

    # Auto-calculate days since last resolution if not explicitly provided
    if days is None:
        last_res = conn.execute("""
            SELECT resolved_at FROM resolution_memory
            WHERE incident_id=? ORDER BY resolved_at DESC LIMIT 1
        """, (iid,)).fetchone()
        if last_res and last_res["resolved_at"]:
            try:
                prev_dt = datetime.fromisoformat(last_res["resolved_at"][:19])
                days = max(0, (datetime.utcnow() - prev_dt).days)
            except ValueError:
                days = 0
        else:
            days = 0

    conn.execute("""
        UPDATE incidents SET status='Recurrence', recurrence_count=recurrence_count+1,
            updated_at=? WHERE id=?
    """, (now, iid))
    conn.execute("""
        UPDATE resolution_memory SET recurred=1, effective=0, followup_status='Recurrence Flagged',
            days_until_recurrence=?
        WHERE incident_id=? AND recurred=0
    """, (days, iid))
    conn.execute("""
        INSERT INTO recurrence_events (incident_id, trigger_complaint_id,
                                       similarity_score, match_reason, detected_at)
        VALUES (?,?,?,?,?)
    """, (iid, trigger_complaint_id, similarity_score, match_reason, now))
    conn.commit()
    conn.close()


def get_resolution_history(iid):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM resolution_memory WHERE incident_id=? ORDER BY resolved_at DESC
    """, (iid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_recurrence_events(iid):
    conn = get_conn()
    rows = conn.execute("""
        SELECT re.*, c.title as complaint_title, c.location as complaint_location
        FROM recurrence_events re
        LEFT JOIN complaints c ON c.id = re.trigger_complaint_id
        WHERE re.incident_id=?
        ORDER BY re.detected_at DESC
    """, (iid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_incident_timeline(iid):
    """
    Returns chronological list of timeline events for an incident:
    - created: incident opened
    - complaint: complaint linked
    - resolved: resolution recorded in resolution_memory
    - recurrence: recurrence detected
    """
    conn = get_conn()
    inc = conn.execute("SELECT * FROM incidents WHERE id=?", (iid,)).fetchone()
    if not inc:
        conn.close()
        return []

    events = [{
        "type": "created",
        "timestamp": inc["created_at"],
        "title": f"Incident #{inc['id']} Opened",
        "detail": f"{inc['title']} ({inc['category']} · {inc['location']})",
        "meta": None,
    }]

    res_rows = conn.execute("""
        SELECT * FROM resolution_memory WHERE incident_id=? ORDER BY resolved_at ASC
    """, (iid,)).fetchall()
    for r in res_rows:
        events.append({
            "type": "resolved",
            "timestamp": r["resolved_at"],
            "title": f"Resolution Recorded ({r['resolved_by']})",
            "detail": r["action_taken"],
            "meta": {
                "fix_notes": r["fix_notes"],
                "recurred": bool(r["recurred"]),
                "days_until_recurrence": r["days_until_recurrence"],
            },
        })

    rec_rows = conn.execute("""
        SELECT re.*, c.title as complaint_title
        FROM recurrence_events re
        LEFT JOIN complaints c ON c.id = re.trigger_complaint_id
        WHERE re.incident_id=?
        ORDER BY re.detected_at ASC
    """, (iid,)).fetchall()
    for re_row in rec_rows:
        trig = f"Triggered by Complaint #{re_row['trigger_complaint_id']}: {re_row['complaint_title']}" if re_row["trigger_complaint_id"] else "Matching complaints returned"
        events.append({
            "type": "recurrence",
            "timestamp": re_row["detected_at"],
            "title": "Possible Recurrence Detected",
            "detail": trig,
            "meta": {
                "score": re_row["similarity_score"],
                "reason": re_row["match_reason"],
            },
        })

    conn.close()
    events.sort(key=lambda e: (0 if e["type"] == "created" else 1, e["timestamp"] or ""))
    return events


def get_incidents_with_resolution_memory():
    """Returns all incidents that have at least one entry in resolution_memory."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT DISTINCT i.*, COUNT(c.id) as complaint_count
        FROM incidents i
        JOIN resolution_memory rm ON rm.incident_id = i.id
        LEFT JOIN complaints c ON c.incident_id = i.id
        GROUP BY i.id
        ORDER BY i.updated_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Dashboard metrics ──────────────────────────────────────────────────────────

def get_dashboard_metrics():
    conn = get_conn()
    metrics = {}
    metrics['total_complaints'] = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    metrics['open_complaints'] = conn.execute("SELECT COUNT(*) FROM complaints WHERE status='Open'").fetchone()[0]
    metrics['in_progress_complaints'] = conn.execute("SELECT COUNT(*) FROM complaints WHERE status='In Progress'").fetchone()[0]
    metrics['resolved_complaints'] = conn.execute("SELECT COUNT(*) FROM complaints WHERE status IN ('Resolved','Closed')").fetchone()[0]
    metrics['total_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
    metrics['active_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status IN ('Active','Investigating','Reopened')").fetchone()[0]
    metrics['reopened_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='Reopened'").fetchone()[0]
    metrics['recurrences'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='Recurrence'").fetchone()[0]
    metrics['resolved_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='Resolved'").fetchone()[0]
    avg_row = conn.execute("""
        SELECT AVG(MAX(0.0, julianday(rm.resolved_at) - julianday(i.created_at)))
        FROM resolution_memory rm
        JOIN incidents i ON rm.incident_id = i.id
    """).fetchone()
    metrics['avg_resolution_days'] = round(avg_row[0], 1) if (avg_row and avg_row[0] is not None) else None
    metrics['unassigned_complaints'] = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE status IN ('Open','In Progress') AND (assigned_department IS NULL OR assigned_department='' OR assigned_department='Unassigned')"
    ).fetchone()[0]

    rows = conn.execute("""
        SELECT category, COUNT(*) as cnt FROM complaints GROUP BY category ORDER BY cnt DESC
    """).fetchall()
    metrics['by_category'] = [dict(r) for r in rows]

    rows = conn.execute("""
        SELECT severity, COUNT(*) as cnt FROM complaints GROUP BY severity
    """).fetchall()
    metrics['by_severity'] = [dict(r) for r in rows]

    rows = conn.execute("""
        SELECT location, COUNT(*) as cnt FROM complaints GROUP BY location ORDER BY cnt DESC LIMIT 8
    """).fetchall()
    metrics['by_location'] = [dict(r) for r in rows]

    # Trend - last 14 days
    rows = conn.execute("""
        SELECT substr(created_at,1,10) as day, COUNT(*) as cnt
        FROM complaints
        WHERE created_at >= date('now','-14 days')
        GROUP BY day ORDER BY day
    """).fetchall()
    metrics['trend'] = [dict(r) for r in rows]

    conn.close()
    return metrics
