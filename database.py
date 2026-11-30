"""
GrievanceIQ - Database Layer
SQLite schema and all data access functions.
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "grievanceiq.db"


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
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT    NOT NULL,
        description TEXT    NOT NULL,
        location    TEXT    NOT NULL,
        category    TEXT    NOT NULL,
        severity    TEXT    NOT NULL CHECK(severity IN ('Low','Medium','High','Critical')),
        status      TEXT    NOT NULL DEFAULT 'Open'
                        CHECK(status IN ('Open','In Progress','Resolved','Closed')),
        created_at  TEXT    NOT NULL,
        updated_at  TEXT    NOT NULL,
        incident_id INTEGER REFERENCES incidents(id)
    );

    CREATE TABLE IF NOT EXISTS incidents (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        title           TEXT    NOT NULL,
        category        TEXT    NOT NULL,
        location        TEXT    NOT NULL,
        status          TEXT    NOT NULL DEFAULT 'Active'
                            CHECK(status IN ('Active','Resolved','Recurrence')),
        root_cause      TEXT,
        resolution_note TEXT,
        resolved_at     TEXT,
        created_at      TEXT    NOT NULL,
        updated_at      TEXT    NOT NULL,
        recurrence_count INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS resolution_memory (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        incident_id     INTEGER NOT NULL REFERENCES incidents(id),
        action_taken    TEXT    NOT NULL,
        resolved_by     TEXT    NOT NULL,
        effective       INTEGER NOT NULL DEFAULT 1,
        recurred        INTEGER NOT NULL DEFAULT 0,
        resolved_at     TEXT    NOT NULL,
        days_until_recurrence INTEGER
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
    conn.commit()
    conn.close()


# ── Complaints ─────────────────────────────────────────────────────────────────

def insert_complaint(title, description, location, category, severity):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO complaints (title, description, location, category, severity,
                                status, created_at, updated_at)
        VALUES (?,?,?,?,?,'Open',?,?)
    """, (title, description, location, category, severity, now, now))
    cid = cur.lastrowid
    conn.commit()
    conn.close()
    return cid


def get_all_complaints(status_filter=None, category_filter=None, search_query=None):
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
    if search_query:
        q += " AND (c.title LIKE ? OR c.description LIKE ? OR c.location LIKE ?)"
        params += [f"%{search_query}%"] * 3
    q += " ORDER BY c.created_at DESC"
    rows = cur.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_complaint(cid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM complaints WHERE id=?", (cid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_complaint_status(cid, status):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("UPDATE complaints SET status=?, updated_at=? WHERE id=?", (status, now, cid))
    conn.commit()
    conn.close()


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
               COUNT(c.id) as complaint_count
        FROM incidents i
        LEFT JOIN complaints c ON c.incident_id = i.id
        GROUP BY i.id
        ORDER BY i.created_at DESC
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


def resolve_incident(iid, action_taken, resolved_by, root_cause_note):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("""
        UPDATE incidents SET status='Resolved', resolution_note=?,
            root_cause=?, resolved_at=?, updated_at=? WHERE id=?
    """, (action_taken, root_cause_note, now, now, iid))
    conn.execute("""
        INSERT INTO resolution_memory (incident_id, action_taken, resolved_by,
                                       effective, recurred, resolved_at)
        VALUES (?,?,?,1,0,?)
    """, (iid, action_taken, resolved_by, now))
    # Mark all linked complaints as Resolved
    conn.execute("""
        UPDATE complaints SET status='Resolved', updated_at=?
        WHERE incident_id=?
    """, (now, iid))
    conn.commit()
    conn.close()


def mark_incident_recurrence(iid, days):
    now = datetime.utcnow().isoformat()
    conn = get_conn()
    conn.execute("""
        UPDATE incidents SET status='Recurrence', recurrence_count=recurrence_count+1,
            updated_at=? WHERE id=?
    """, (now, iid))
    conn.execute("""
        UPDATE resolution_memory SET recurred=1, days_until_recurrence=?
        WHERE incident_id=? AND recurred=0
    """, (days, iid))
    conn.commit()
    conn.close()


def get_resolution_history(iid):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM resolution_memory WHERE incident_id=? ORDER BY resolved_at DESC
    """, (iid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Dashboard metrics ──────────────────────────────────────────────────────────

def get_dashboard_metrics():
    conn = get_conn()
    metrics = {}
    metrics['total_complaints'] = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    metrics['open_complaints'] = conn.execute("SELECT COUNT(*) FROM complaints WHERE status='Open'").fetchone()[0]
    metrics['total_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
    metrics['active_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='Active'").fetchone()[0]
    metrics['recurrences'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='Recurrence'").fetchone()[0]
    metrics['resolved_incidents'] = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='Resolved'").fetchone()[0]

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
