"""
GrievanceIQ - Main Streamlit Application
Grievance Root-Cause Intelligence & Repeat-Complaint Prevention
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timezone
import html
import os
from dotenv import load_dotenv

load_dotenv()

import database as db
import similarity as sim
import ai_engine as ai
import clustering as cl
from demo_data import seed_demo_data

st.session_state.setdefault("similarity_threshold", cl.DEFAULT_SIMILARITY_THRESHOLD)
st.session_state.setdefault("demo_mode", False)
st.session_state.setdefault("nav_section", "Home")
st.session_state.setdefault("insights_tab", "🧠 Root-Cause Intelligence")

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GrievanceIQ",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Route to isolated Demo DB vs Real DB & Initialize once per DB path ─────────
db.DB_PATH = db.DEMO_DB_PATH if st.session_state["demo_mode"] else db.LIVE_DB_PATH
if st.session_state.get("_initialized_db") != str(db.DB_PATH):
    db.init_db()
    st.session_state["_initialized_db"] = str(db.DB_PATH)

# ── Custom CSS (Clean Light-Mode Service-Operations Design System) ────────────
st.markdown("""
<style>
/* ---- Base & Typography ---- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: #ffffff;
    color: #111827;
    font-size: 15px;
    line-height: 1.55;
}
[data-testid="stSidebar"] {
    background-color: #f8fafc;
    border-right: 1px solid #e5e7eb;
}
[data-testid="stSidebar"] .stRadio label {
    color: #1f2937 !important;
    font-size: 0.94rem;
    font-weight: 500;
    padding: 5px 4px;
}

/* ---- Keyboard Focus Accessibility ---- */
button:focus-visible, input:focus-visible, select:focus-visible,
textarea:focus-visible, [tabindex]:focus-visible {
    outline: 2px solid #1d4ed8 !important;
    outline-offset: 2px !important;
}

/* ---- Page Header & Orientation ---- */
.page-header {
    border-bottom: 1px solid #e5e7eb;
    padding-bottom: 0.85rem;
    margin-bottom: 1.25rem;
}
.page-title {
    font-size: 1.7rem;
    font-weight: 700;
    color: #111827;
    margin: 0;
    letter-spacing: -0.01em;
}
.page-subtitle {
    color: #4b5563;
    font-size: 0.95rem;
    margin-top: 0.3rem;
}

/* ---- Workflow Strip ---- */
.workflow-strip {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.75rem;
    margin-bottom: 1.25rem;
}
.workflow-step {
    background: #f8fafc;
    border: 1px solid #e5e7eb;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
    border-radius: 8px;
    padding: 0.8rem 1rem;
}
.workflow-step-num {
    font-size: 0.72rem;
    font-weight: 700;
    color: #1d4ed8;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
.workflow-step-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: #111827;
    margin-top: 2px;
}
.workflow-step-desc {
    font-size: 0.82rem;
    color: #4b5563;
    margin-top: 3px;
}

/* ---- Cards ---- */
.card {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
    border-radius: 10px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 0.9rem;
    color: #111827;
}
.card-critical { border-left: 4px solid #dc2626; }
.card-high     { border-left: 4px solid #ea580c; }
.card-medium   { border-left: 4px solid #ca8a04; }
.card-low      { border-left: 4px solid #16a34a; }

/* ---- Badges (High-Contrast Light Pills + Icons) ---- */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 6px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-right: 4px;
    border: 1px solid transparent;
}
.badge-critical      { background:#fef2f2; color:#991b1b; border-color:#fecaca; }
.badge-high          { background:#fff7ed; color:#9a3412; border-color:#fed7aa; }
.badge-medium        { background:#fefce8; color:#854d0e; border-color:#fef08a; }
.badge-low           { background:#f0fdf4; color:#166534; border-color:#bbf7d0; }
.badge-open          { background:#eff6ff; color:#1e40af; border-color:#bfdbfe; }
.badge-resolved      { background:#f0fdf4; color:#166534; border-color:#bbf7d0; }
.badge-closed        { background:#f3f4f6; color:#374151; border-color:#d1d5db; }
.badge-active        { background:#eff6ff; color:#1e40af; border-color:#bfdbfe; }
.badge-recurrence    { background:#f5f3ff; color:#5b21b6; border-color:#ddd6fe; }
.badge-inprogress    { background:#ecfeff; color:#155e75; border-color:#a5f3fc; }
.badge-investigating { background:#eff6ff; color:#1e3a8a; border-color:#93c5fd; }
.badge-reopened      { background:#fff7ed; color:#9a3412; border-color:#fdba74; }

/* ---- Recurrence Warning Box ---- */
.recurrence-warning {
    background: #faf5ff;
    border: 1px solid #d8b4fe;
    border-left: 4px solid #7c3aed;
    border-radius: 8px;
    padding: 1.1rem 1.25rem;
    margin: 0.9rem 0;
    color: #1f2937;
}
.recurrence-warning h4 { color: #5b21b6; margin: 0 0 0.4rem 0; font-size: 1rem; }

/* ---- Metric Tiles ---- */
.metric-tile {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
    border-radius: 10px;
    padding: 1rem 0.75rem;
    text-align: center;
}
.metric-value { font-size: 1.95rem; font-weight: 700; color: #1d4ed8; line-height: 1.2; }
.metric-label { font-size: 0.75rem; color: #111827; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 700; }
.metric-hint  { font-size: 0.76rem; color: #4b5563; margin-top: 3px; }

/* ---- Confidence Bar ---- */
.conf-bar-wrap { background:#f3f4f6; border: 1px solid #d1d5db; border-radius:4px; height:8px; overflow:hidden; margin: 4px 0; }
.conf-bar { height:8px; border-radius:4px; }

/* ---- Section Headers ---- */
.section-header {
    font-size: 0.95rem;
    font-weight: 700;
    color: #111827;
    border-bottom: 1px solid #e5e7eb;
    padding-bottom: 0.4rem;
    margin-bottom: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
/* ---- Hide Streamlit Chrome (keep header toggle accessible on mobile) ---- */
#MainMenu, footer { visibility: hidden; }
[data-testid="stToolbar"] { visibility: hidden; }
div[data-testid="stDecoration"] { display: none; }

/* ---- Buttons (Primary vs Secondary for Top Navigation) ---- */
.stButton > button[kind="primary"],
.stFormSubmitButton > button {
    background-color: #1d4ed8;
    color: #ffffff;
    border: 1px solid #1e40af;
    border-radius: 6px;
    padding: 0.42rem 0.95rem;
    font-weight: 600;
}
.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button:hover {
    background-color: #1e40af;
    border-color: #1e3a8a;
}
.stButton > button[kind="secondary"] {
    background-color: #ffffff;
    color: #111827;
    border: 1px solid #d1d5db;
    border-radius: 6px;
    padding: 0.42rem 0.85rem;
    font-weight: 500;
}
.stButton > button[kind="secondary"]:hover {
    background-color: #f3f4f6;
    border-color: #9ca3af;
    color: #111827;
}

/* ---- Responsive Top Navigation Bar ---- */
.top-nav-brand {
    font-size: 1.15rem;
    font-weight: 800;
    color: #1d4ed8;
    padding-top: 0.35rem;
    white-space: nowrap;
}
.top-nav-divider {
    border-bottom: 1px solid #e5e7eb;
    margin: 0.4rem 0 1.1rem 0;
}
.nav-desktop-marker + div [data-testid="stHorizontalBlock"] {
    align-items: center;
    gap: 0.35rem;
}
.nav-mobile-marker + div {
    display: none;
}
@media (max-width: 900px) {
    .nav-desktop-marker + div { display: none !important; }
    .nav-mobile-marker + div { display: block !important; margin-bottom: 0.75rem; }
}

/* ---- Alert Boxes ---- */
.alert-info    { background:#eff6ff; border:1px solid #bfdbfe; border-left:4px solid #2563eb; padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; color:#111827; }
.alert-warn    { background:#fffbeb; border:1px solid #fde68a; border-left:4px solid #d97706; padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; color:#111827; }
.alert-success { background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #16a34a; padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; color:#111827; }

/* ---- Resolution Memory Timeline ---- */
.timeline {
    position: relative;
    margin: 0.75rem 0 1rem 0.5rem;
    padding-left: 1.5rem;
    border-left: 2px solid #d1d5db;
}
.timeline-item {
    position: relative;
    margin-bottom: 0.9rem;
    background: #f9fafb;
    border: 1px solid #e5e7eb;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
    border-radius: 8px;
    padding: 0.75rem 1rem;
}
.timeline-dot {
    position: absolute;
    left: -1.95rem;
    top: 0.85rem;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    border: 2px solid #ffffff;
}
.dot-created    { background: #2563eb; }
.dot-resolved   { background: #16a34a; }
.dot-failed     { background: #ea580c; }
.dot-recurrence { background: #7c3aed; }
.timeline-date  { font-size: 0.78rem; color: #4b5563; font-weight: 600; }
.timeline-title { font-size: 0.92rem; font-weight: 700; color: #111827; margin-top: 2px; }
.timeline-body  { font-size: 0.86rem; color: #1f2937; margin-top: 4px; }
.timeline-note  { font-size: 0.82rem; color: #4b5563; margin-top: 4px; }

@media (max-width: 768px) {
    .workflow-strip { grid-template-columns: 1fr; }
    .metric-tile { padding: 0.75rem; margin-bottom: 0.5rem; }
    .metric-value { font-size: 1.55rem; }
    .card { padding: 0.9rem 1rem; }
}
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────
CATEGORIES = [
    "Wi-Fi/network", "Water supply", "Electricity", "Classroom equipment",
    "Cleanliness", "Hostel maintenance", "Transport", "Other facilities",
]
SEVERITIES = ["Low", "Medium", "High", "Critical"]
LOCATIONS = [
    "Block B", "B wing", "Block B Lab", "Block B - 2nd Floor",
    "Hostel Block A", "Girls Hostel", "CS Department - Lab 201",
    "Academic Block - Room 204", "Academic Block - Room 206",
    "Main Canteen", "Library", "Sports Complex",
    "Campus Main Gate - Bus Stop", "Transport Yard", "Other",
]

SEV_COLOR = {"Critical": "#dc2626", "High": "#ea580c", "Medium": "#ca8a04", "Low": "#16a34a"}
CONF_COLOR = {"High": "#15803d", "Moderate": "#a16207", "Low": "#c2410c", "Speculative": "#4b5563"}


def esc(val):
    """Escapes user-supplied or DB text before rendering inside HTML blocks."""
    return html.escape(str(val)) if val is not None else ""


SEV_ICON = {"Critical": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}
STATUS_ICON = {
    "Open": "🔵",
    "In Progress": "🟡",
    "Resolved": "✅",
    "Closed": "🔒",
    "Active": "🔵",
    "Investigating": "🔎",
    "Recurrence": "🔁",
    "Reopened": "🔓",
}


def severity_badge(sev):
    cls = sev.lower().replace(" ", "")
    ico = SEV_ICON.get(sev, "•")
    return f'<span class="badge badge-{cls}">{ico} {esc(sev)}</span>'


def status_badge(status):
    cls = status.lower().replace(" ", "")
    ico = STATUS_ICON.get(status, "•")
    return f'<span class="badge badge-{cls}">{ico} {esc(status)}</span>'


def page_header(title, subtitle):
    """Consistent, semantic page header with plain-language orientation."""
    st.markdown(f"""
    <div class="page-header">
      <h1 class="page-title">{title}</h1>
      <div class="page-subtitle">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


def metric_tile(value, label, color="#1d4ed8", hint=""):
    hint_html = f'<div class="metric-hint">{esc(hint)}</div>' if hint else ""
    return f"""
    <div class="metric-tile">
        <div class="metric-value" style="color:{color}">{value}</div>
        <div class="metric-label">{esc(label)}</div>
        {hint_html}
    </div>"""


def conf_bar_html(conf, label):
    color = CONF_COLOR.get(label, "#94a3b8")
    pct = int(conf * 100)
    return f"""
    <div style="display:flex;align-items:center;gap:8px;margin:4px 0;">
      <div class="conf-bar-wrap" style="flex:1">
        <div class="conf-bar" style="width:{pct}%;background:{color}"></div>
      </div>
      <span style="font-size:0.78rem;color:{color};font-weight:600;min-width:85px;">{label} ({pct}%)</span>
    </div>"""


def render_incident_timeline(incident_id):
    """Renders a visual vertical timeline of an incident's lifecycle and resolution memory."""
    events = db.get_incident_timeline(incident_id)
    if not events:
        return
    html_parts = ['<div class="timeline">']
    for ev in events:
        dt = (ev.get("timestamp") or "")[:10]
        ev_type = ev.get("type", "created")
        meta = ev.get("meta") or {}

        if ev_type == "created":
            dot_cls = "dot-created"
            badge_html = '<span class="badge badge-open">Opened</span>'
            extra_html = ""
        elif ev_type == "resolved":
            recurred = meta.get("recurred", False)
            dot_cls = "dot-failed" if recurred else "dot-resolved"
            badge_html = (
                '<span class="badge badge-high">Did Not Hold</span>'
                if recurred else '<span class="badge badge-resolved">Resolved</span>'
            )
            notes_parts = []
            if meta.get("fix_notes"):
                notes_parts.append(f"<strong>Notes on fix:</strong> {esc(meta['fix_notes'])}")
            if recurred:
                days = meta.get("days_until_recurrence")
                days_txt = f" after {days} day(s)" if days is not None else ""
                notes_parts.append(f"<span style='color:#f97316'>⚠ Issue recurred{days_txt}</span>")
            extra_html = f'<div class="timeline-note">{"<br>".join(notes_parts)}</div>' if notes_parts else ""
        else:
            dot_cls = "dot-recurrence"
            score_pct = int((meta.get("score") or 0) * 100)
            badge_html = f'<span class="badge badge-recurrence">🔁 Recurrence ({score_pct}% match)</span>'
            reason = meta.get("reason") or ""
            extra_html = f'<div class="timeline-note">Why flagged: {esc(reason)}</div>' if reason else ""

        html_parts.append(f"""
        <div class="timeline-item">
          <div class="timeline-dot {dot_cls}"></div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="timeline-date">🗓 {esc(dt)}</span>
            {badge_html}
          </div>
          <div class="timeline-title">{esc(ev['title'])}</div>
          <div class="timeline-body">{esc(ev['detail'])}</div>
          {extra_html}
        </div>
        """)
    html_parts.append("</div>")
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def render_ai_analysis_card(analysis):
    """Renders structured AI intelligence output, clearly separating observed evidence from hypotheses."""
    is_gemini = analysis.get("source") == "gemini"
    badge_cls = "badge-active" if is_gemini else "badge-inprogress"
    badge_ico = "✨" if is_gemini else "⚙️"
    kws = esc(", ".join(analysis.get("keywords") or []) or "none")
    obs_items = "".join(f"<li>{esc(item)}</li>" for item in (analysis.get("observed_evidence") or []))
    err_html = (
        f'<div class="alert-warn" style="font-size:0.82rem;margin-top:6px;">ℹ {esc(analysis["error_note"])}</div>'
        if analysis.get("error_note") else ""
    )
    conf_color = CONF_COLOR.get(analysis.get("confidence"), "#94a3b8")

    st.markdown(f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <span style="font-weight:700;font-size:1rem;color:#1d4ed8;">🧠 AI Intelligence Analysis</span>
        <span class="badge {badge_cls}">{badge_ico} {esc(analysis.get('source_label', 'Fallback Mode'))}</span>
      </div>
      {err_html}
      <div style="font-size:0.9rem;color:#111827;margin-bottom:8px;">
        <strong>Summary:</strong> {esc(analysis.get('summary', ''))}
      </div>
      <div style="font-size:0.84rem;color:#374151;margin-bottom:10px;">
        <strong>Category:</strong> {esc(analysis.get('category'))} &nbsp;|&nbsp;
        <strong>Department:</strong> {esc(analysis.get('department'))} &nbsp;|&nbsp;
        <strong>Suggested Severity:</strong> {esc(analysis.get('severity_suggestion'))} &nbsp;|&nbsp;
        <strong>Extracted Location/Entity:</strong> {esc(analysis.get('location_entity'))}
        <br><strong>Keywords:</strong> <code>{kws}</code>
        <br><strong>Possible Related Issue:</strong> {esc(analysis.get('possible_related_issue'))}
      </div>
      <div style="background:#f8fafc;border:1px solid #e5e7eb;border-radius:8px;padding:0.75rem 1rem;margin-bottom:8px;">
        <div style="font-size:0.8rem;font-weight:700;color:#1e40af;text-transform:uppercase;letter-spacing:.05em;">
          📌 Observed Evidence (Facts)
        </div>
        <ul style="margin:4px 0 0 18px;font-size:0.85rem;color:#1f2937;">{obs_items}</ul>
      </div>
      <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:0.75rem 1rem;">
        <div style="font-size:0.8rem;font-weight:700;color:#92400e;text-transform:uppercase;letter-spacing:.05em;">
          🔬 AI Hypothesis (Not Confirmed)
        </div>
        <div style="font-size:0.9rem;color:#111827;margin-top:4px;">
          <strong>{esc(analysis.get('probable_root_cause'))}</strong>
        </div>
        <div style="font-size:0.82rem;color:{conf_color};margin-top:4px;">
          <strong>Confidence:</strong> {esc(analysis.get('confidence'))} — {esc(analysis.get('confidence_explanation'))}
        </div>
        <div style="font-size:0.85rem;color:#1f2937;margin-top:6px;">
          <strong>Preventive Recommendation:</strong> {esc(analysis.get('preventive_action'))}
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ── Sidebar (Stats, Demo Mode & AI Status) ─────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 0.4rem 0 0.9rem 0;">
        <div style="font-size:1.35rem;font-weight:800;color:#1d4ed8;">🔍 GrievanceIQ</div>
        <div style="font-size:0.78rem;color:#4b5563;margin-top:4px;line-height:1.35;">
          We don't just close complaints. We close the causes behind them.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Quick stats in sidebar
    metrics = db.get_dashboard_metrics()
    st.markdown(f"""
    <div style="font-size:0.75rem;color:#4b5563;text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;font-weight:700;">Quick Stats</div>
    <div style="display:flex;flex-direction:column;gap:4px;">
      <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #e5e7eb;">
        <span style="color:#374151;font-size:0.85rem;">Open Complaints</span>
        <span style="color:#1d4ed8;font-weight:700">{metrics['open_complaints']}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #e5e7eb;">
        <span style="color:#374151;font-size:0.85rem;">Active Incidents</span>
        <span style="color:#c2410c;font-weight:700">{metrics['active_incidents']}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0;">
        <span style="color:#374151;font-size:0.85rem;">Recurrences</span>
        <span style="color:#6d28d9;font-weight:700">{metrics['recurrences']}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Demo Mode controls (isolated from real user data)
    st.markdown('<div style="font-size:0.75rem;color:#4b5563;margin-bottom:8px;font-weight:700;">DEMO MODE (JUDGES)</div>', unsafe_allow_html=True)
    if not st.session_state["demo_mode"]:
        if st.button("🎬 Load Sample Dataset (Demo Mode)", width="stretch"):
            st.session_state["demo_mode"] = True
            db.DB_PATH = db.DEMO_DB_PATH
            st.session_state["_initialized_db"] = None
            with st.spinner("Loading 30 realistic campus complaints into isolated Demo Mode..."):
                result = seed_demo_data()
            st.session_state["candidate_clusters"] = []
            st.success(f"✅ Demo Mode active: {result['complaints']} complaints, {result['incidents']} incidents, {result['recurrences']} recurrences")
            st.rerun()
    else:
        st.markdown('<span class="badge badge-recurrence">🎬 DEMO MODE ACTIVE</span>', unsafe_allow_html=True)
        d_col1, d_col2 = st.columns(2)
        with d_col1:
            if st.button("🔄 Reset Demo", width="stretch"):
                db.DB_PATH = db.DEMO_DB_PATH
                seed_demo_data()
                st.session_state["candidate_clusters"] = []
                st.success("Demo data reset!")
                st.rerun()
        with d_col2:
            if st.button("🚪 Exit Demo", width="stretch"):
                st.session_state["demo_mode"] = False
                st.session_state["candidate_clusters"] = []
                st.rerun()

        with st.expander("📋 9-Step Judge Demo Script"):
            st.markdown("""
1. **Demo Mode** loaded (30 campus complaints).
2. Open **All Complaints** → filter `Wi-Fi/network` to show the 5 individually worded **Block B** complaints.
3. Open **Incidents** → click **🔍 Scan Unlinked** → **➕ Create & Confirm Incident Cluster**.
4. Open the new **Block B** cluster.
5. Open **Insights → Root-Cause Intelligence** → select the **Block B** cluster to view evidence & probable root cause.
6. Show the **Preventive Action** recommendation.
7. Back in **Incidents** → mark it **Resolved** (e.g. `Router restarted`).
8. Open **Submit Complaint** → submit `"Wi-Fi disconnecting in Block B again"` at `Block B`.
9. Observe the **⚠ Possible recurrence detected** alert & **Insights → Recurrence Tracker**!
            """)

    ai_status = ai.get_ai_mode_status()
    if ai_status["mode"] == "gemini":
        st.markdown(f'<div style="margin-top:8px"><span class="badge badge-active">✨ {ai_status["label"]}</span></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div style="margin-top:8px"><span class="badge badge-inprogress">⚙️ {ai_status["label"]}</span></div>', unsafe_allow_html=True)


# ── Responsive Top Navigation Bar ──────────────────────────────────────────────
NAV_SECTIONS = [
    ("Home", "Home"),
    ("Dashboard", "Dashboard"),
    ("Submit Complaint", "Submit Complaint"),
    ("All Complaints", "All Complaints"),
    ("Incidents", "Incidents"),
    ("Insights", "Insights"),
    ("About", "About"),
]
page = st.session_state["nav_section"]

st.markdown('<div class="nav-desktop-marker"></div>', unsafe_allow_html=True)
nav_cols = st.columns([1.8, 0.85, 1.05, 1.45, 1.3, 1.0, 0.95, 0.85])
with nav_cols[0]:
    st.markdown('<div class="top-nav-brand">🔍 GrievanceIQ</div>', unsafe_allow_html=True)
for idx, (sec_key, sec_label) in enumerate(NAV_SECTIONS, start=1):
    with nav_cols[idx]:
        btn_type = "primary" if page == sec_key else "secondary"
        if st.button(sec_label, key=f"topnav_{sec_key}", type=btn_type, width="stretch"):
            st.session_state["nav_section"] = sec_key
            st.rerun()

st.markdown('<div class="nav-mobile-marker"></div>', unsafe_allow_html=True)
with st.expander(f"☰ Menu · Current: {page}", expanded=False):
    for sec_key, sec_label in NAV_SECTIONS:
        btn_type = "primary" if page == sec_key else "secondary"
        label_txt = f"▶ {sec_label}" if page == sec_key else sec_label
        if st.button(label_txt, key=f"mobnav_{sec_key}", type=btn_type, width="stretch"):
            st.session_state["nav_section"] = sec_key
            st.rerun()

st.markdown('<div class="top-nav-divider"></div>', unsafe_allow_html=True)


# ── Prominent Demo Mode Banner ─────────────────────────────────────────────────
if st.session_state["demo_mode"]:
    st.markdown("""
    <div style="background:#eff6ff;border:1px solid #bfdbfe;border-left:4px solid #1d4ed8;border-radius:8px;padding:0.75rem 1rem;margin-bottom:1.1rem;">
      <span style="color:#111827;font-size:0.9rem;">
        🎬 <strong>DEMO MODE ACTIVE (Sample Data Only)</strong> — Viewing an isolated 30-complaint campus sample dataset (<code>grievanceiq_demo.db</code>). Real operational records are stored separately and remain untouched.
      </span>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: HOME
# ══════════════════════════════════════════════════════════════════════════════
if page == "Home":
    page_header(
        "🔍 Welcome to GrievanceIQ",
        "<strong>We don't just close complaints. We close the causes behind them.</strong> "
        "GrievanceIQ helps college administration and maintenance teams group related complaints, "
        "surface probable root causes, and detect when resolved issues return."
    )

    st.markdown("""
    <div class="workflow-strip">
      <div class="workflow-step">
        <div class="workflow-step-num">Step 1 · Intake & Grouping</div>
        <div class="workflow-step-title">Submit & Cluster Complaints</div>
        <div class="workflow-step-desc">Individual complaints are analyzed and grouped by semantic similarity, location, and category.</div>
      </div>
      <div class="workflow-step">
        <div class="workflow-step-num">Step 2 · Investigation</div>
        <div class="workflow-step-title">Review Probable Root Causes</div>
        <div class="workflow-step-desc">AI hypotheses are separated from verified database evidence so teams inspect the right cause.</div>
      </div>
      <div class="workflow-step">
        <div class="workflow-step-num">Step 3 · Resolution Memory</div>
        <div class="workflow-step-title">Detect & Prevent Recurrence</div>
        <div class="workflow-step-desc">Past fixes are remembered. If similar complaints return, GrievanceIQ flags the recurrence.</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">Live Operational Summary</div>', unsafe_allow_html=True)
    h_cols = st.columns(6)
    h_kpis = [
        (metrics['total_complaints'],   "Total Complaints", "#1d4ed8", "All individual reports"),
        (metrics['open_complaints'],    "Open Complaints",  "#c2410c", "Awaiting action"),
        (metrics['total_incidents'],    "Total Incidents",  "#374151", "Grouped issue clusters"),
        (metrics['active_incidents'],   "Active Incidents", "#b91c1c", "Currently being handled"),
        (metrics['resolved_incidents'], "Resolved",         "#15803d", "Marked fixed"),
        (metrics['recurrences'],        "🔁 Recurrences",   "#6d28d9", "Returned after fix"),
    ]
    for col, (val, label, color, hint) in zip(h_cols, h_kpis):
        with col:
            st.markdown(metric_tile(val, label, color, hint), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if metrics['recurrences'] > 0:
        st.markdown(f"""
        <div class="recurrence-warning">
          <h4>🔁 Recurrence Signal — {metrics['recurrences']} Active Recurrence(s) Detected</h4>
          <p style="color:#1f2937;margin:0;font-size:0.9rem;">
            Previously resolved incidents have new matching complaints. Open <strong>Insights → Recurrence Tracker</strong> to review prior fixes.
          </p>
        </div>
        """, unsafe_allow_html=True)

    qa1, qa2, qa3 = st.columns(3)
    with qa1:
        if st.button("📝 Submit a Complaint", key="home_go_submit", type="primary", width="stretch"):
            st.session_state["nav_section"] = "Submit Complaint"
            st.rerun()
    with qa2:
        if st.button("📊 Open Full Dashboard", key="home_go_dash", type="secondary", width="stretch"):
            st.session_state["nav_section"] = "Dashboard"
            st.rerun()
    with qa3:
        if st.button("⚡ Review Incidents", key="home_go_inc", type="secondary", width="stretch"):
            st.session_state["nav_section"] = "Incidents"
            st.rerun()

    if metrics['total_complaints'] == 0:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div class="card" style="text-align:center;padding:1.5rem;">
          <div style="font-size:1.05rem;font-weight:700;color:#111827;margin-bottom:6px;">
            Live Database Starts Empty
          </div>
          <div style="color:#4b5563;font-size:0.9rem;max-width:620px;margin:0 auto;">
            Submit a real complaint above, or load the 30-complaint campus sample dataset in isolated <strong>Demo Mode</strong> to explore all features immediately.
          </div>
        </div>
        """, unsafe_allow_html=True)
        _, b_mid, _ = st.columns([1, 2, 1])
        with b_mid:
            if st.button("🎬 Load 30 Sample Complaints (Enter Demo Mode)", key="home_enter_demo", type="primary", width="stretch"):
                st.session_state["demo_mode"] = True
                db.DB_PATH = db.DEMO_DB_PATH
                st.session_state["_initialized_db"] = None
                with st.spinner("Loading 30 realistic campus complaints into isolated Demo Mode..."):
                    seed_demo_data()
                st.session_state["candidate_clusters"] = []
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Dashboard":
    page_header(
        "📊 Operational Dashboard",
        "<strong>GrievanceIQ</strong> — <em>\"We don't just close complaints. We close the causes behind them.\"</em> "
        "Track campus complaints, grouped incidents, and recurring issues in one place."
    )

    st.markdown("""
    <div class="workflow-strip">
      <div class="workflow-step">
        <div class="workflow-step-num">Step 1 · Intake & Grouping</div>
        <div class="workflow-step-title">Submit & Cluster Complaints</div>
        <div class="workflow-step-desc">Individual complaints are analyzed and grouped by semantic similarity, location, and category.</div>
      </div>
      <div class="workflow-step">
        <div class="workflow-step-num">Step 2 · Investigation</div>
        <div class="workflow-step-title">Review Probable Root Causes</div>
        <div class="workflow-step-desc">AI hypotheses are separated from verified database evidence so teams inspect the right cause.</div>
      </div>
      <div class="workflow-step">
        <div class="workflow-step-num">Step 3 · Resolution Memory</div>
        <div class="workflow-step-title">Detect & Prevent Recurrence</div>
        <div class="workflow-step-desc">Past fixes are remembered. If similar complaints return, GrievanceIQ flags the recurrence.</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    metrics = db.get_dashboard_metrics()

    st.markdown("""
    <div style="font-size:0.9rem;color:#374151;margin-bottom:0.75rem;">
      This dashboard summarizes all recorded campus complaints and grouped incidents from the database.
      Use the key numbers below to spot open backlogs, active group investigations, and issues that returned after being marked fixed.
    </div>
    """, unsafe_allow_html=True)

    # Top KPI tiles (clear order with beginner-friendly hints)
    cols = st.columns(6)
    kpis = [
        (metrics['total_complaints'],   "Total Complaints", "#1d4ed8", "All individual reports"),
        (metrics['open_complaints'],    "Open Complaints",  "#c2410c", "Awaiting action"),
        (metrics['total_incidents'],    "Total Incidents",  "#374151", "Grouped issue clusters"),
        (metrics['active_incidents'],   "Active Incidents", "#b91c1c", "Currently being handled"),
        (metrics['resolved_incidents'], "Resolved",         "#15803d", "Marked fixed"),
        (metrics['recurrences'],        "🔁 Recurrences",   "#6d28d9", "Returned after fix"),
    ]
    for col, (val, label, color, hint) in zip(cols, kpis):
        with col:
            st.markdown(metric_tile(val, label, color, hint), unsafe_allow_html=True)

    with st.expander("ℹ️ Quick Guide: Complaints vs. Incidents vs. Recurrences"):
        st.markdown("""
- **Complaint:** A single report submitted by a student or staff member (e.g., *"Wi-Fi down in Block B"*).
- **Incident:** A group of related complaints pointing to the same underlying problem.
- **Open vs. Resolved:** **Open** items still need attention; **Resolved** items have a recorded fix in Resolution Memory.
- **Recurrence:** A previously resolved incident where similar complaints have returned, suggesting the earlier fix may not have addressed the root cause.
        """)

    st.markdown("<br>", unsafe_allow_html=True)

    if metrics['total_complaints'] == 0:
        st.markdown("""
        <div class="card" style="text-align:center;padding:2rem;">
          <div style="font-size:1.18rem;font-weight:700;color:#111827;margin-bottom:6px;">
            Welcome to GrievanceIQ — No Complaints Recorded Yet
          </div>
          <div style="color:#4b5563;font-size:0.93rem;max-width:650px;margin:0 auto;">
            Your live operational database starts empty on a fresh deployment (local <code>.db</code> files are excluded from Git).
            You can submit a real complaint via <strong>📝 Submit Complaint</strong>, or click below to explore 30 sample campus complaints in isolated <strong>Demo Mode</strong>.
          </div>
        </div>
        """, unsafe_allow_html=True)
        _, btn_center, _ = st.columns([1, 2, 1])
        with btn_center:
            if st.button("🎬 Load 30 Sample Complaints (Enter Demo Mode)", key="dash_enter_demo", width="stretch"):
                st.session_state["demo_mode"] = True
                db.DB_PATH = db.DEMO_DB_PATH
                st.session_state["_initialized_db"] = None
                with st.spinner("Loading 30 realistic campus complaints into isolated Demo Mode..."):
                    seed_demo_data()
                st.session_state["candidate_clusters"] = []
                st.rerun()
    else:

        st.markdown("### What Issues Are Being Reported & How Urgent Are They?")
        # Charts row 1
        c1, c2 = st.columns(2)

        with c1:
            st.markdown('<div class="section-header">Complaints by Category (All Time)</div>', unsafe_allow_html=True)
            st.caption("Measures total number of complaints submitted in each campus category.")
            if metrics['by_category']:
                df_cat = pd.DataFrame(metrics['by_category'])
                fig = px.bar(df_cat, x='cnt', y='category', orientation='h',
                             color='cnt', color_continuous_scale='Blues',
                             labels={'cnt': 'Complaints', 'category': 'Category'})
                fig.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                    font_color='#111827', showlegend=False, coloraxis_showscale=False,
                    margin=dict(l=0, r=0, t=10, b=0), height=280,
                    xaxis=dict(title='Number of complaints', gridcolor='#e5e7eb'),
                    yaxis=dict(title='', gridcolor='#e5e7eb')
                )
                st.plotly_chart(fig, width="stretch")
            else:
                st.info("No category data yet.")

        with c2:
            st.markdown('<div class="section-header">Severity Distribution (% of Total)</div>', unsafe_allow_html=True)
            st.caption("Share of all recorded complaints by urgency level (Low, Medium, High, Critical).")
            if metrics['by_severity']:
                df_sev = pd.DataFrame(metrics['by_severity'])
                colors = [SEV_COLOR.get(s, '#6b7280') for s in df_sev['severity']]
                labels_with_ico = [f"{SEV_ICON.get(s, '')} {s}" for s in df_sev['severity']]
                fig2 = go.Figure(go.Pie(
                    labels=labels_with_ico, values=df_sev['cnt'],
                    hole=0.55, marker_colors=colors,
                    textinfo='label+percent', textfont_size=12,
                ))
                fig2.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', font_color='#111827',
                    margin=dict(l=0, r=0, t=10, b=0), height=280,
                    showlegend=True,
                    legend=dict(font=dict(color='#111827'), bgcolor='rgba(0,0,0,0)')
                )
                st.plotly_chart(fig2, width="stretch")
            else:
                st.info("No severity data yet.")

        st.markdown("### Where Are Issues Concentrated & Recent Volume Trend?")
        # Charts row 2
        c3, c4 = st.columns(2)

        with c3:
            st.markdown('<div class="section-header">Top Affected Locations (Top 8)</div>', unsafe_allow_html=True)
            st.caption("Locations with the highest total complaint count across all recorded dates.")
            if metrics['by_location']:
                df_loc = pd.DataFrame(metrics['by_location'])
                fig3 = px.bar(df_loc, x='location', y='cnt',
                              color='cnt', color_continuous_scale='Oranges',
                              labels={'cnt': 'Complaints', 'location': 'Location'})
                fig3.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                    font_color='#111827', showlegend=False, coloraxis_showscale=False,
                    margin=dict(l=0, r=0, t=10, b=0), height=260,
                    xaxis=dict(title='', gridcolor='#e5e7eb', tickangle=-30),
                    yaxis=dict(title='Complaints', gridcolor='#e5e7eb')
                )
                st.plotly_chart(fig3, width="stretch")
            else:
                st.info("No location data yet.")

        with c4:
            st.markdown('<div class="section-header">Daily Complaint Volume (Last 14 Days)</div>', unsafe_allow_html=True)
            st.caption("Number of complaints submitted per day over the past 14 days.")
            if metrics['trend']:
                df_trend = pd.DataFrame(metrics['trend'])
                fig4 = go.Figure(go.Scatter(
                    x=df_trend['day'], y=df_trend['cnt'],
                    mode='lines+markers', fill='tozeroy',
                    line=dict(color='#1d4ed8', width=2),
                    fillcolor='rgba(29,78,216,0.08)',
                    marker=dict(size=6, color='#1d4ed8')
                ))
                fig4.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                    font_color='#111827', showlegend=False,
                    margin=dict(l=0, r=0, t=10, b=0), height=260,
                    xaxis=dict(title='Date', gridcolor='#e5e7eb'),
                    yaxis=dict(title='Complaints / day', gridcolor='#e5e7eb')
                )
                st.plotly_chart(fig4, width="stretch")
            else:
                st.info("No complaints recorded in the last 14 days.")

        # Recurrence callout
        if metrics['recurrences'] > 0:
            st.markdown(f"""
            <div class="recurrence-warning">
              <h4>🔁 Recurrence Signal — {metrics['recurrences']} Active Recurrence(s) Detected</h4>
              <p style="color:#1f2937;margin:0;font-size:0.9rem;">
                Previously resolved incidents have new matching complaints. Earlier fixes may have addressed symptoms rather than the underlying cause.
                Open <strong>🔁 Recurrence Tracker</strong> in the sidebar to review prior resolutions and follow-up hypotheses.
              </p>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SUBMIT COMPLAINT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Submit Complaint":
    page_header(
        "📝 Submit a New Complaint",
        "Report a campus issue. GrievanceIQ checks for duplicates, classifies the issue, and scans active clusters and past resolutions for possible recurrences."
    )

    with st.form("complaint_form", clear_on_submit=True):
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("**1. Issue Details** *(Required)*")
        title = st.text_input(
            "Complaint Title *",
            placeholder="e.g., Wi-Fi disconnecting in Block B classrooms",
            help="Short summary (at least 5 characters)."
        )
        description = st.text_area(
            "Detailed Description *",
            height=130,
            placeholder="Describe what is happening, when it started, who is affected, and whether it has happened before.",
            help="Provide enough detail (at least 20 characters) for accurate clustering and AI summary."
        )

        st.markdown("---")
        st.markdown("**2. Location, Category & Severity**")
        col1, col2 = st.columns(2)
        with col1:
            location = st.selectbox("Location / Block *", LOCATIONS)
            custom_location = st.text_input(
                "Specific Room or Custom Location (Optional)",
                placeholder="e.g., Lab 304, Block B Room 202",
                help="If entered, this overrides the dropdown selection above."
            )
        with col2:
            category_choice = st.selectbox(
                "Category (or let AI auto-detect)",
                ["Auto-detect (Let AI decide)"] + CATEGORIES,
                help="Choose a category manually or leave on Auto-detect."
            )
            severity = st.selectbox(
                "Severity *",
                SEVERITIES,
                index=1,
                help="Low: minor inconvenience · Medium: partial disruption · High: major disruption · Critical: safety hazard or full outage"
            )

        st.markdown('</div>', unsafe_allow_html=True)

        submitted = st.form_submit_button("🚀 Submit Complaint", width="stretch")

    if submitted:
        # Validation
        errors = []
        if not title.strip():
            errors.append("Title is required.")
        if len(title.strip()) < 5:
            errors.append("Title must be at least 5 characters.")
        if not description.strip():
            errors.append("Description is required.")
        if len(description.strip()) < 20:
            errors.append("Description must be at least 20 characters.")

        final_location = custom_location.strip() if custom_location.strip() else location

        if errors:
            for e in errors:
                st.error(e)
        else:
            recurrence_match = None
            related = []
            dup = db.find_duplicate_complaint(title.strip(), description.strip(), final_location)
            if dup:
                dup_code = dup.get("complaint_code") or f"GRV-{dup['id']:04d}"
                st.warning(
                    f"⚠️ Duplicate submission prevented: An active complaint (**{dup_code}**: "
                    f"*{dup['title']}* at **{dup['location']}**) with the same details is already open."
                )
            else:
                with st.spinner("Analyzing complaint with AI engine and checking Resolution Memory..."):
                    user_cat = None if category_choice == "Auto-detect (Let AI decide)" else category_choice
                    draft_cat = user_cat or sim.classify_category(title.strip(), description.strip())[0]
                    draft_complaint = {
                        "id": -1,
                        "title": title.strip(),
                        "description": description.strip(),
                        "location": final_location,
                        "category": draft_cat,
                        "severity": severity,
                    }

                    # Find related complaints across current & past complaints
                    all_complaints = db.get_all_complaints()
                    related = sim.find_related_complaints(draft_complaint, all_complaints)

                    # Check for recurrence against any incident with resolution memory (single batch query)
                    past_resolved = db.get_incidents_with_resolution_memory()
                    inc_complaint_map = db.get_all_incident_complaints_map()
                    recurrence_match = sim.check_recurrence(draft_complaint, past_resolved, inc_complaint_map)

                    # Run validated AI analysis (Gemini if configured, else labeled Fallback Mode)
                    ai_result = ai.analyze_complaint(
                        title=title.strip(),
                        description=description.strip(),
                        location=final_location,
                        user_category=user_cat,
                        related_complaints=related,
                        recurrence_match=recurrence_match,
                    )

                    category = ai_result["category"]
                    assigned_dept = ai_result["department"]
                    ai_summary = ai_result["summary"]

                    cid = db.insert_complaint(
                        title.strip(), description.strip(),
                        final_location, category, severity,
                        assigned_department=assigned_dept,
                        ai_summary=ai_summary,
                        ai_analysis=ai_result,
                    )
                    new_complaint = db.get_complaint(cid)

                code = new_complaint.get("complaint_code") or f"GRV-{cid:04d}"
                st.success(f"✅ Complaint **{code}** submitted successfully.")
                render_ai_analysis_card(ai_result)

            # Recurrence warning (Resolution Memory)
            if recurrence_match:
                incident = recurrence_match['incident']
                score = recurrence_match['score']
                history = db.get_resolution_history(incident['id'])
                latest_res = history[0] if history else None
                prev_action = latest_res['action_taken'] if latest_res else (incident.get('resolution_note') or "a prior fix")

                db.link_complaint_to_incident(cid, incident['id'], score, f"Recurrence: {recurrence_match['explanation']}")
                db.mark_incident_recurrence(
                    incident['id'],
                    trigger_complaint_id=cid,
                    similarity_score=score,
                    match_reason=recurrence_match['explanation']
                )

                cat_txt = "✅ Category matches" if recurrence_match['category_match'] else "⚠ Different category"
                loc_map = {
                    "exact": f"✅ Exact location match ({incident['location']})",
                    "partial": f"🟡 Nearby/building match ({incident['location']})",
                    "none": "⚠ Different location"
                }
                loc_txt = loc_map.get(recurrence_match['location_match'], "")
                kw_txt = ", ".join(recurrence_match['shared_keywords']) if recurrence_match['shared_keywords'] else "semantic/context overlap"

                st.markdown(f"""
                <div class="recurrence-warning">
                  <h4>⚠ Possible recurrence detected — {int(score*100)}% Match</h4>
                  <p style="color:#1f2937;margin:6px 0 0 0;font-size:0.95rem;line-height:1.5;">
                    <strong>⚠ Possible recurrence detected. Similar complaints have appeared after the previous resolution.
                    The original incident may require further investigation.</strong><br>
                    Matched <strong>Incident #{incident['id']}: {esc(incident['title'])}</strong>, previously resolved by:
                    <em>"{esc(prev_action)}"</em>.
                  </p>
                </div>
                """, unsafe_allow_html=True)

                st.markdown(f"""
                <div class="alert-info">
                  <strong>🔎 Why the system flagged this as a possible recurrence:</strong><br>
                  • {cat_txt} &nbsp;|&nbsp; {esc(loc_txt)}<br>
                  • <strong>Similarity Score:</strong> {int(score*100)}% &nbsp;|&nbsp; <strong>Shared terms:</strong> <code>{esc(kw_txt)}</code>
                </div>
                """, unsafe_allow_html=True)

                if history:
                    st.markdown("**🗂 Previous Resolution Record:**")
                    for h in history:
                        fix_notes_html = f"<div style='color:#4b5563;font-size:0.84rem;margin-top:6px;'><strong>Notes on what was fixed:</strong> {esc(h['fix_notes'])}</div>" if h.get('fix_notes') else ""
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.8rem;color:#4b5563">
                            <strong>Handled by:</strong> {esc(h['resolved_by'])} &nbsp;·&nbsp; <strong>Resolution Date:</strong> {esc(h['resolved_at'][:10])}
                          </div>
                          <div style="margin-top:6px;color:#111827"><strong>Action taken:</strong> {esc(h['action_taken'])}</div>
                          {fix_notes_html}
                        </div>
                        """, unsafe_allow_html=True)

                st.markdown("**🗓 Incident & Resolution Timeline:**")
                render_incident_timeline(incident['id'])

                # Follow-up investigation hypotheses
                followups = sim.suggest_followup_investigations(category, prev_action)
                st.markdown("**🧭 Suggested Follow-Up Investigation (Hypotheses — Not Confirmed Causes):**")
                st.markdown(f"""
                <div class="alert-warn" style="font-size:0.88rem;">
                  Since the previous resolution did not prevent recurrence, consider investigating these underlying possibilities next:
                  <ul style="margin:6px 0 0 18px;">
                    {''.join(f'<li>{item}</li>' for item in followups)}
                  </ul>
                </div>
                """, unsafe_allow_html=True)

            if related:
                st.markdown(f"**🔗 Related Complaints in System ({len(related)}):**")
                for r in related[:3]:
                    c = r['complaint']
                    st.markdown(f"""
                    <div class="card card-{c['severity'].lower()}">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-weight:600">#{c['id']}: {c['title']}</span>
                        {severity_badge(c['severity'])}
                      </div>
                      <div style="color:#4b5563;font-size:0.82rem;margin-top:4px;">
                        📍 {esc(c['location'])} · Match: <strong style="color:#1d4ed8">{int(r['score']*100)}%</strong> · {esc(r['reason'])}
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

                # Check semantic cluster match against active incidents
                if not recurrence_match:
                    active_incs = [i for i in db.get_all_incidents() if i['status'] in ('Active', 'Recurrence')]
                    active_map = {i['id']: db.get_incident_complaints(i['id']) for i in active_incs}
                    cluster_matches = cl.find_matching_clusters(
                        new_complaint,
                        active_incs,
                        active_map,
                        threshold=st.session_state["similarity_threshold"],
                    )
                    if cluster_matches:
                        top_cl = cluster_matches[0]
                        inc_id = top_cl['incident']['id']
                        cnt = top_cl['complaint_count']
                        st.markdown(f"""
                        <div class="alert-info">
                          🔗 <strong>Possible related incident detected.</strong> This complaint may be connected to
                          <strong>{cnt} existing complaint(s)</strong> in
                          <strong>Incident #{inc_id}: {top_cl['incident']['title']}</strong>
                          (semantic similarity: <strong>{int(top_cl['score']*100)}%</strong> — {top_cl['reason']}).
                        </div>
                        """, unsafe_allow_html=True)
                        if top_cl['score'] >= 0.50:
                            db.link_complaint_to_incident(cid, inc_id, top_cl['score'], top_cl['reason'])
                            st.caption(f"📎 Automatically linked to Incident #{inc_id} (above 50% confidence threshold).")
                elif related:
                    top = related[0]
                    if top['complaint'].get('incident_id') and top['score'] >= 0.5:
                        inc_id = top['complaint']['incident_id']
                        db.link_complaint_to_incident(cid, inc_id, top['score'], top['reason'])
                        st.markdown(f'<div class="alert-info">📎 Automatically linked to <strong>Incident #{inc_id}</strong> (similarity {int(top["score"]*100)}%)</div>', unsafe_allow_html=True)
            elif not recurrence_match and not dup:
                st.markdown('<div class="alert-info">ℹ No closely related complaints or past resolved incidents found. This may be a new isolated issue.</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ALL COMPLAINTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "All Complaints":
    page_header(
        "📋 All Complaints",
        "Search, filter, and inspect individual complaints. Severity reflects urgency; Status tracks resolution progress."
    )

    # Filters
    fc1, fc2, fc3 = st.columns([3, 2, 2])
    with fc1:
        search = st.text_input(
            "🔍 Search Complaints",
            placeholder="Search by title, description, location, ID (GRV-0001), or department…"
        )
    with fc2:
        status_filter = st.selectbox("Filter by Status", ["All", "Open", "In Progress", "Resolved", "Closed"])
    with fc3:
        cat_filter = st.selectbox("Filter by Category", ["All"] + CATEGORIES)

    complaints = db.get_all_complaints(
        status_filter=status_filter,
        category_filter=cat_filter,
        search_query=search if search else None
    )

    st.markdown(f"<div style='color:#374151;font-size:0.88rem;margin-bottom:0.9rem'>Showing <strong>{len(complaints)}</strong> complaint(s)</div>", unsafe_allow_html=True)

    if not complaints:
        st.info("No complaints match your current search or filters. Clear the filters or load Demo Mode from the sidebar.")
    else:
        for c in complaints:
            code = c.get('complaint_code') or f"GRV-{c['id']:04d}"
            dept = c.get('assigned_department') or sim.map_department(c['category'])
            cluster_txt = f"Incident #{c['incident_id']}: {c['incident_title']}" if c.get('incident_id') else "Not yet assigned to a cluster"
            sev_ico = SEV_ICON.get(c['severity'], "•")
            st_ico = STATUS_ICON.get(c['status'], "•")
            with st.expander(f"{code} — {c['title']}  |  {c['location']}  |  Severity: {sev_ico} {c['severity']}  |  Status: {st_ico} {c['status']}"):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    if c.get('ai_summary'):
                        st.markdown(f"**AI Summary:** {c['ai_summary']}")
                    st.markdown(f"**Description:** {c['description']}")
                    st.markdown(f"📍 **Location:** {c['location']}  |  🏷 **Category:** {c['category']}  |  🏢 **Department:** {dept}")
                    st.markdown(f"🔗 **Grouped Incident Cluster:** {cluster_txt}")
                with col_b:
                    st.markdown(
                        f"<div style='margin-bottom:6px;'><strong>Severity:</strong> {severity_badge(c['severity'])}<br>"
                        f"<strong>Status:</strong> {status_badge(c['status'])}</div>",
                        unsafe_allow_html=True
                    )
                    st.caption(f"Complaint ID: {code} · Submitted: {c['created_at'][:10]}")

                    new_status = st.selectbox(
                        "Update Status",
                        ["Open", "In Progress", "Resolved", "Closed"],
                        index=["Open", "In Progress", "Resolved", "Closed"].index(c['status']),
                        key=f"status_{c['id']}"
                    )
                    new_dept = st.text_input(
                        "Assigned Department",
                        value=dept,
                        key=f"dept_{c['id']}"
                    )
                    if st.button("Save", key=f"save_{c['id']}"):
                        db.update_complaint_status(c['id'], new_status)
                        if new_dept.strip() and new_dept.strip() != dept:
                            db.update_complaint_department(c['id'], new_dept.strip())
                        st.success("Updated!")
                        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: INCIDENTS & CLUSTERS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Incidents":
    page_header(
        "⚡ Incident Clusters & Resolution",
        "Review related complaints grouped into common incidents, confirm clusters, investigate root causes, and record resolutions."
    )
    st.caption("Status guide: 🔵 Active (new) · 🔎 Investigating (in review) · ✅ Resolved (fix recorded) · 🔁 Recurrence (similar issue returned) · 🔓 Reopened (under re-investigation)")

    # Configurable similarity threshold + unlinked cluster scanner
    ctrl_col1, ctrl_col2 = st.columns([2, 1])
    with ctrl_col1:
        threshold = st.slider(
            "Semantic Similarity Threshold (higher = stricter clustering)",
            min_value=0.20,
            max_value=0.85,
            value=float(st.session_state["similarity_threshold"]),
            step=0.05,
        )
        st.session_state["similarity_threshold"] = threshold
    with ctrl_col2:
        unlinked = db.get_unlinked_complaints()
        st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
        scan_clicked = st.button(f"🔍 Scan Unlinked ({len(unlinked)}) for Clusters", width="stretch")

    if scan_clicked:
        candidates = cl.cluster_unlinked_complaints(unlinked, threshold=threshold)
        st.session_state["candidate_clusters"] = candidates
        if not candidates:
            st.info("No new related complaint clusters found above the current similarity threshold.")

    if st.session_state.get("candidate_clusters"):
        st.markdown("### 🧩 Candidate Clusters Detected (Ready for Admin Review)")
        for idx, cand in enumerate(st.session_state["candidate_clusters"]):
            with st.expander(f"Candidate: {cand['suggested_title']} ({len(cand['complaints'])} complaints · {int(cand['avg_similarity']*100)}% avg match)", expanded=True):
                st.caption(f"Match signal: {cand['reason']}")
                for uc in cand["complaints"]:
                    st.markdown(f"- **#{uc['id']}** [{uc['severity']}] {uc['title']} — *{uc['location']}*")
                if st.button("➕ Create & Confirm Incident Cluster", key=f"create_cand_{idx}"):
                    new_iid = db.create_incident(cand["suggested_title"], cand["category"], cand["location"])
                    db.confirm_incident_cluster(new_iid)
                    for uc in cand["complaints"]:
                        db.link_complaint_to_incident(uc["id"], new_iid, cand["avg_similarity"], cand["reason"])
                    st.session_state["candidate_clusters"] = []
                    st.success(f"Created & confirmed Incident #{new_iid}!")
                    st.rerun()

    incidents = db.get_all_incidents()

    if not incidents:
        st.info("No incidents yet. Submit complaints or load the demo dataset — the system will auto-detect clusters.")
    else:
        # Cluster Dashboard Summary Table
        st.markdown('<div class="section-header">Cluster Dashboard Overview</div>', unsafe_allow_html=True)
        table_rows = []
        for inc in incidents:
            rec_txt = f"🔁 Yes ({inc.get('recurrence_count', 1)}x)" if inc['status'] == 'Recurrence' or inc.get('recurrence_count', 0) > 0 else "No"
            conf_txt = "✅ Confirmed" if inc.get("confirmed") else "🕒 Pending Review"
            first_dt = (inc.get("first_reported") or inc.get("created_at") or "")[:10]
            last_dt = (inc.get("last_reported") or inc.get("updated_at") or "")[:10]
            table_rows.append({
                "Incident": f"#{inc['id']} {inc['title']}",
                "Category": inc["category"],
                "Location": inc["location"],
                "Complaints": inc["complaint_count"],
                "First Reported": first_dt,
                "Last Reported": last_dt,
                "Status": inc["status"],
                "Recurrence": rec_txt,
                "Admin Review": conf_txt,
            })
        st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

        # Status filter
        view_status = st.radio(
            "Filter",
            ["All", "Active", "Investigating", "Resolved", "Recurrence", "Reopened"],
            horizontal=True
        )
        if view_status != "All":
            incidents = [i for i in incidents if i['status'] == view_status]

        for incident in incidents:
            complaint_list = db.get_incident_complaints(incident['id'])
            resolution_history = db.get_resolution_history(incident['id'])

            status_ico = {
                "Active": "🔵",
                "Investigating": "🔎",
                "Resolved": "✅",
                "Recurrence": "🔁",
                "Reopened": "🔓",
            }.get(incident['status'], "⚫")
            conf_badge = '<span class="badge badge-resolved">✅ Confirmed Cluster</span>' if incident.get('confirmed') else '<span class="badge badge-medium">🕒 Pending Confirmation</span>'
            first_dt = (incident.get("first_reported") or incident.get("created_at") or "")[:10]
            last_dt = (incident.get("last_reported") or incident.get("updated_at") or "")[:10]

            with st.expander(f"{status_ico} Incident #{incident['id']}: {incident['title']}  |  {incident['complaint_count']} complaint(s)  |  {incident['status']}"):
                top_col, conf_col = st.columns([3, 1])
                with top_col:
                    st.markdown(f"""
                    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:0.8rem;">
                      {status_badge(incident['status'])}
                      {conf_badge}
                      {severity_badge("High") if incident['status'] == 'Recurrence' else ''}
                      <span style="color:#4b5563;font-size:0.82rem">📍 {esc(incident['location'])}  ·  🏷 {esc(incident['category'])}  ·  🗓 {first_dt} → {last_dt}</span>
                    </div>
                    """, unsafe_allow_html=True)
                with conf_col:
                    if not incident.get("confirmed"):
                        if st.button("✅ Confirm Cluster", key=f"confirm_cl_{incident['id']}", width="stretch"):
                            db.confirm_incident_cluster(incident['id'])
                            st.success("Cluster confirmed!")
                            st.rerun()
                    if incident['status'] in ('Active', 'Reopened'):
                        if st.button("🔎 Mark Investigating", key=f"inv_cl_{incident['id']}", width="stretch"):
                            db.mark_incident_investigating(incident['id'])
                            st.success("Marked as Investigating!")
                            st.rerun()
                    if incident['status'] in ('Resolved', 'Recurrence'):
                        if st.button("🔓 Reopen Cluster", key=f"reopen_cl_{incident['id']}", width="stretch"):
                            db.reopen_incident(incident['id'], reason="Reopened for further investigation")
                            st.warning("Incident cluster reopened!")
                            st.rerun()

                # Recurrence banner
                if incident['status'] == 'Recurrence':
                    st.markdown(f"""
                    <div class="recurrence-warning">
                      <h4>🔁 This incident is a confirmed RECURRENCE</h4>
                      <p style="color:#1f2937;margin:4px 0 0 0;font-size:0.88rem;">
                        New complaints matching a previously resolved incident have appeared.
                        Recurrence count: <strong>{incident.get('recurrence_count', 1)}</strong>
                      </p>
                    </div>
                    """, unsafe_allow_html=True)

                # Root cause
                st.markdown("### 🧠 Root-Cause Analysis")
                hypotheses = sim.generate_root_cause_hypotheses(complaint_list)

                if hypotheses:
                    st.markdown(f"""
                    <div class="alert-warn">
                      ⚠️ <strong>Uncertainty Disclaimer:</strong> These are algorithmic hypotheses derived from complaint text patterns.
                      They are NOT confirmed findings. Treat as starting points for investigation.
                    </div>
                    """, unsafe_allow_html=True)

                    for i, h in enumerate(hypotheses):
                        rank = ["🥇", "🥈", "🥉"][i] if i < 3 else f"#{i+1}"
                        conf_color = CONF_COLOR.get(h['confidence_label'], '#94a3b8')
                        st.markdown(f"""
                        <div class="card" style="margin-bottom:0.6rem;">
                          <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                            <div style="font-weight:600;font-size:0.95rem;flex:1">{rank} {h['hypothesis']}</div>
                            <span class="badge" style="background:{conf_color}20;color:{conf_color};border:1px solid {conf_color}50;white-space:nowrap;">
                              {h['confidence_label']} Confidence
                            </span>
                          </div>
                          {conf_bar_html(h['confidence'], h['confidence_label'])}
                          <div style="color:#4b5563;font-size:0.8rem;margin-top:4px;">
                            Evidence: {h['evidence_count']} complaint(s) ·
                            Keywords: <code style="color:#1d4ed8">{esc(', '.join(h['top_keywords']))}</code>
                          </div>
                        </div>
                        """, unsafe_allow_html=True)

                        if h['evidence_snippets']:
                            with st.expander(f"Evidence snippets for hypothesis {i+1}"):
                                for snip in h['evidence_snippets']:
                                    st.markdown(f'<div class="alert-info" style="font-size:0.82rem">{snip}</div>', unsafe_allow_html=True)
                else:
                    st.info("Add complaints to this incident to generate hypotheses.")

                if st.button("✨ Run AI Cluster Analysis", key=f"ai_cluster_{incident['id']}"):
                    with st.spinner("Running AI cluster analysis..."):
                        cluster_ai = ai.analyze_incident_cluster(incident, complaint_list, resolution_history)
                    st.session_state[f"cluster_ai_{incident['id']}"] = cluster_ai
                if st.session_state.get(f"cluster_ai_{incident['id']}"):
                    render_ai_analysis_card(st.session_state[f"cluster_ai_{incident['id']}"])

                # Linked complaints
                st.markdown(f"### 📋 Linked Complaints ({len(complaint_list)})")
                if complaint_list:
                    for c in complaint_list:
                        st.markdown(f"""
                        <div class="card card-{c['severity'].lower()}" style="margin-bottom:0.4rem;">
                          <div style="display:flex;justify-content:space-between;">
                            <span style="font-weight:600">#{c['id']}: {c['title']}</span>
                            {severity_badge(c['severity'])} {status_badge(c['status'])}
                          </div>
                          <div style="color:#374151;font-size:0.84rem;margin-top:4px;">{esc(c['description'][:120])}…</div>
                          <div style="color:#4b5563;font-size:0.78rem;margin-top:4px;">
                            Similarity: <strong style="color:#1d4ed8">{int(c.get('similarity_score',0)*100)}%</strong> · {esc(c.get('link_reason','—'))}
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No complaints linked yet.")

                # Resolution history & Visual Timeline
                if resolution_history or incident['status'] == 'Recurrence':
                    st.markdown("### 🗂 Resolution Memory & Timeline")
                    render_incident_timeline(incident['id'])

                # Resolve form (for Active, Investigating, or Reopened incidents)
                if incident['status'] in ('Active', 'Investigating', 'Reopened'):
                    st.markdown("### ✅ Record Resolution")
                    with st.form(f"resolve_{incident['id']}"):
                        action = st.text_area("Action taken *",
                                              placeholder="e.g., Router restarted, MCB replaced, pipe joint sealed…")
                        r_col1, r_col2, r_col3 = st.columns(3)
                        with r_col1:
                            resolver = st.text_input("Resolved by / Department (optional)",
                                                     placeholder="e.g., Maintenance Team, IT Department")
                        with r_col2:
                            res_date = st.date_input("Resolution date", value=datetime.now(timezone.utc).date(),
                                                     key=f"res_date_{incident['id']}")
                        with r_col3:
                            followup_st = st.selectbox(
                                "Follow-up status",
                                ["Monitoring", "Scheduled Follow-up", "Verified Holding"],
                                key=f"fup_{incident['id']}"
                            )
                        fix_notes = st.text_area("Resolution notes (what was actually fixed)",
                                                 placeholder="Document what was repaired/replaced and any remaining uncertainty…",
                                                 value=incident.get('root_cause') or "")
                        if st.form_submit_button("✅ Mark as Resolved"):
                            if not action.strip():
                                st.error("Action taken is required.")
                            else:
                                db.resolve_incident(
                                    incident['id'],
                                    action.strip(),
                                    resolver.strip(),
                                    fix_notes.strip(),
                                    resolved_at=res_date,
                                    fix_notes=fix_notes.strip(),
                                    followup_status=followup_st,
                                )
                                st.success("Incident marked as resolved and saved to Resolution Memory!")
                                st.rerun()

                # For recurrence: prompt to create new resolution
                elif incident['status'] == 'Recurrence':
                    st.markdown("### 🔁 Record New Resolution (Recurrence)")
                    st.markdown('<div class="alert-warn">⚠ This is a recurrence. The previous fix did not hold. Consider a deeper investigation before resolving.</div>', unsafe_allow_html=True)
                    with st.form(f"reresolve_{incident['id']}"):
                        action2 = st.text_area("New action taken *",
                                               placeholder="What different approach are you taking this time?")
                        r2_col1, r2_col2 = st.columns(2)
                        with r2_col1:
                            resolver2 = st.text_input("Handled by / Department (optional)",
                                                      placeholder="e.g., IT Infrastructure Team")
                        with r2_col2:
                            res_date2 = st.date_input("Resolution date", value=datetime.now(timezone.utc).date(),
                                                      key=f"res_date2_{incident['id']}")
                        fix_notes2 = st.text_area("Notes about what was actually fixed *",
                                                  placeholder="What underlying issue was addressed this time?")
                        if st.form_submit_button("✅ Record New Resolution"):
                            if not action2.strip():
                                st.error("Action taken is required.")
                            else:
                                db.resolve_incident(
                                    incident['id'],
                                    action2.strip(),
                                    resolver2.strip(),
                                    fix_notes2.strip(),
                                    resolved_at=res_date2,
                                    fix_notes=fix_notes2.strip(),
                                )
                                st.success("New resolution recorded in Resolution Memory!")
                                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: RECURRENCE TRACKER
# ══════════════════════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════════════════════
# PAGE: INSIGHTS (Root-Cause Intelligence & Recurrence Tracker)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Insights":
    page_header(
        "💡 Insights — Root-Cause Intelligence & Recurrence Tracking",
        "Inspect AI-generated root-cause hypotheses and monitor resolved incidents for returning complaints."
    )
    insights_view = st.radio(
        "Insights View",
        ["🧠 Root-Cause Intelligence", "🔁 Recurrence Tracker"],
        horizontal=True,
        key="insights_tab",
        label_visibility="collapsed",
    )
    st.markdown("---")

    if insights_view == "🔁 Recurrence Tracker":
        page_header(
            "🔁 Recurrence Tracker — Resolution Memory",
            "Monitors resolved incidents against incoming complaints. A recurrence signal indicates similar complaints returned—not a confirmed root cause."
        )

        st.markdown("""
        <div class="alert-info">
          <strong>How Resolution Memory works:</strong> When an incident is resolved, GrievanceIQ stores
          the action taken. If new complaints matching the same issue appear later, the system flags it
          as a recurrence and shows the failed previous fix — warning admins that the root cause may not
          have been addressed.
        </div>
        """, unsafe_allow_html=True)

        all_incidents = db.get_all_incidents()
        memory_incidents = db.get_incidents_with_resolution_memory()
        reopened_incidents = [i for i in all_incidents if i['status'] == 'Reopened']
        recurrence_incidents = [i for i in all_incidents if i['status'] == 'Recurrence']
        resolved_with_history = [i for i in all_incidents if i['status'] == 'Resolved']

        if not memory_incidents and not reopened_incidents and not recurrence_incidents:
            st.markdown("""
            <div class="alert-info">
              ℹ️ <strong>Not enough historical data.</strong> No incident clusters have been resolved yet.
              Once an administrator marks an incident cluster as resolved, GrievanceIQ will monitor incoming
              complaints for recurrences.
            </div>
            """, unsafe_allow_html=True)

        # Reopened Clusters panel
        if reopened_incidents:
            st.markdown("### 🔓 Reopened Clusters")
            for r_inc in reopened_incidents:
                r_hist = db.get_resolution_history(r_inc['id'])
                prev_res_txt = r_hist[0]['action_taken'] if r_hist else "No prior resolution recorded"
                st.markdown(f"""
                <div class="card" style="border-left:4px solid #ea580c;margin-bottom:0.6rem;">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;color:#9a3412;">🔓 Incident #{r_inc['id']}: {esc(r_inc['title'])}</span>
                    {status_badge('Reopened')}
                  </div>
                  <div style="color:#4b5563;font-size:0.82rem;margin-top:4px;">
                    📍 {esc(r_inc['location'])} · 🏷 {esc(r_inc['category'])} · Complaints: {r_inc['complaint_count']} · Recurrences: {r_inc.get('recurrence_count', 0)}
                  </div>
                  <div style="color:#111827;font-size:0.85rem;margin-top:6px;">
                    <strong>Previous Resolution:</strong> {esc(prev_res_txt)}
                  </div>
                </div>
                """, unsafe_allow_html=True)

        # Recurrences panel
        st.markdown("### 🚨 Active Recurrences")
        if not recurrence_incidents:
            if memory_incidents:
                st.markdown('<div class="alert-success">✅ No active recurrences. All previously resolved issues are holding.</div>', unsafe_allow_html=True)
        else:
            for inc in recurrence_incidents:
                history = db.get_resolution_history(inc['id'])
                complaints = db.get_incident_complaints(inc['id'])

                original_candidates = [
                    i for i in resolved_with_history
                    if i['category'] == inc['category'] and
                       i['location'].split(' - ')[0] == inc['location'].split(' - ')[0]
                ]

                all_history = list(history)
                for cand in original_candidates:
                    if cand['id'] != inc['id']:
                        all_history += db.get_resolution_history(cand['id'])

                last_res_ts = all_history[0]['resolved_at'] if all_history else ""
                days_between = None
                if all_history and all_history[0].get('days_until_recurrence') is not None:
                    days_between = all_history[0]['days_until_recurrence']

                hdr_col, btn_col = st.columns([4, 1])
                with hdr_col:
                    days_badge = f" · ⏱ {days_between} day(s) after resolution" if days_between is not None else ""
                    st.markdown(f"""
                    <div class="recurrence-warning" style="margin-bottom:0.8rem;">
                      <h4 style="margin-bottom:4px;">⚠ Incident #{inc['id']}: {esc(inc['title'])}</h4>
                      <div style="color:#374151;font-size:0.84rem">
                        📍 {esc(inc['location'])} · 🏷 {esc(inc['category'])} · Recurrences: <strong>{inc.get('recurrence_count', 1)}</strong>{days_badge}
                      </div>
                    </div>
                    """, unsafe_allow_html=True)
                with btn_col:
                    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
                    if st.button("🔓 Reopen Cluster", key=f"rec_reopen_{inc['id']}", width="stretch"):
                        db.reopen_incident(inc['id'], reason="Reopened from Recurrence Dashboard")
                        st.warning(f"Incident #{inc['id']} reopened!")
                        st.rerun()

                col_left, col_right = st.columns(2)
                with col_left:
                    new_after = [c for c in complaints if not last_res_ts or c['created_at'] >= last_res_ts] or complaints
                    st.markdown(f"**New Complaints After Resolution ({len(new_after)})**")
                    for c in new_after[:4]:
                        st.markdown(f"""
                        <div class="card card-{c['severity'].lower()}" style="padding:0.7rem 1rem;margin-bottom:4px;">
                          <div style="font-weight:600;font-size:0.88rem">#{c['id']}: {c['title']}</div>
                          <div style="color:#4b5563;font-size:0.78rem">{esc(c['location'])} · {esc(c['created_at'][:10])}</div>
                        </div>
                        """, unsafe_allow_html=True)

                with col_right:
                    st.markdown("**Previous Resolutions (Resolution Memory)**")
                    if all_history:
                        for h in all_history:
                            recurred_ico = "❌ Failed" if h['recurred'] else "✅"
                            fix_notes_html = f"<div style='color:#4b5563;font-size:0.78rem;margin-top:4px;'>Notes: {esc(h['fix_notes'])}</div>" if h.get('fix_notes') else ""
                            meta_line = (
                                f"Complaints at resolution: {h.get('previous_complaint_count', 0)} · "
                                f"Follow-up: {h.get('followup_status', 'Monitoring')}"
                            )
                            st.markdown(f"""
                            <div class="card" style="padding:0.7rem 1rem;margin-bottom:4px;">
                              <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#4b5563;">
                                <span>{esc(h['resolved_by'])} · {esc(h['resolved_at'][:10])}</span>
                                <span>{recurred_ico}</span>
                              </div>
                              <div style="color:#111827;font-size:0.85rem;margin-top:4px;">{esc(h['action_taken'])}</div>
                              {fix_notes_html}
                              <div style="color:#4b5563;font-size:0.76rem;margin-top:4px;">{esc(meta_line)}</div>
                              {'<div style="color:#c2410c;font-size:0.78rem;margin-top:3px;">⚠ Did not hold — previous action may have treated symptom only</div>' if h['recurred'] else ''}
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.info("No prior resolution history found.")

                # Visual Timeline
                with st.expander(f"🗓 View Resolution & Recurrence Timeline — Incident #{inc['id']}"):
                    render_incident_timeline(inc['id'])

                # Root cause hypotheses & suggested next investigations
                prev_action_txt = all_history[0]['action_taken'] if all_history else ""
                followups = sim.suggest_followup_investigations(inc['category'], prev_action_txt)
                st.markdown("**🧭 Suggested Follow-Up Investigation (Hypotheses — Not Confirmed Causes):**")
                if complaints:
                    hypotheses = sim.generate_root_cause_hypotheses(complaints)
                    if hypotheses:
                        top = hypotheses[0]
                        conf_color = CONF_COLOR.get(top['confidence_label'], '#94a3b8')
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.82rem;color:#4b5563;margin-bottom:4px;">Top probable root-cause hypothesis:</div>
                          <div style="font-weight:600;color:#111827">{esc(top['hypothesis'])}</div>
                          <div style="color:{conf_color};font-size:0.8rem;margin-top:4px;">
                            {esc(top['confidence_label'])} confidence ({int(top['confidence']*100)}%) ·
                            Keywords: {esc(', '.join(top['top_keywords'][:5]))}
                          </div>
                          <div style="color:#374151;font-size:0.84rem;margin-top:8px;">
                            <strong>Investigate differently next:</strong>
                            <ul style="margin:4px 0 0 18px;">
                              {''.join(f'<li>{esc(item)}</li>' for item in followups)}
                            </ul>
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div class="card">
                      <ul style="margin:0 0 0 18px;color:#374151;font-size:0.85rem;">
                        {''.join(f'<li>{esc(item)}</li>' for item in followups)}
                      </ul>
                    </div>
                    """, unsafe_allow_html=True)

                st.markdown("---")

        # Resolved incident history (resolution ledger)
        st.markdown("### 📚 Resolution Memory Ledger")
        memory_incidents = db.get_incidents_with_resolution_memory()
        if not memory_incidents:
            st.info("No resolved incidents yet.")
        else:
            for inc in memory_incidents:
                history = db.get_resolution_history(inc['id'])
                if not history:
                    continue
                any_failed = any(h['recurred'] for h in history)
                with st.expander(f"{'⚠' if any_failed else '✅'} Incident #{inc['id']}: {inc['title']}  |  {inc['location']}  |  {inc['status']}"):
                    render_incident_timeline(inc['id'])


# ══════════════════════════════════════════════════════════════════════════════
    # PAGE: ROOT-CAUSE INTELLIGENCE
# ══════════════════════════════════════════════════════════════════════════════
    elif insights_view == "🧠 Root-Cause Intelligence":
        page_header(
            "🧠 Root-Cause Intelligence",
            "Structured cluster analysis separating observed database evidence from AI-generated root-cause hypotheses and preventive recommendations."
        )
        st.markdown("""
        <div class="alert-warn">
          ⚠️ <strong>Hypothesis & Evidence Standard:</strong> Root-cause outputs are structured AI/analytical hypotheses
          derived from real complaint clusters in SQLite — <strong>not confirmed facts</strong>. Always verify on-site before
          closing an incident.
        </div>
        """, unsafe_allow_html=True)

        incidents = db.get_all_incidents()
        if not incidents:
            st.info("No incident clusters in the database yet. Submit complaints or load the demo dataset from the sidebar.")
        else:
            inc_options = {
                f"#{i['id']} — {i['title']} ({i['complaint_count']} complaints · {i['status']})": i
                for i in incidents
            }
            sel_col, btn_col = st.columns([3, 1])
            with sel_col:
                selected_label = st.selectbox("Select Incident Cluster to Analyze", list(inc_options.keys()))
            selected_inc = inc_options[selected_label]
            with btn_col:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                reanalyze = st.button("✨ Generate / Refresh Analysis", width="stretch")

            cache_key = f"rci_report_{selected_inc['id']}"
            complaints = db.get_incident_complaints(selected_inc["id"])
            res_history = db.get_resolution_history(selected_inc["id"])

            if reanalyze or cache_key not in st.session_state:
                with st.spinner("Analyzing cluster evidence and generating Root-Cause Intelligence..."):
                    st.session_state[cache_key] = ai.generate_root_cause_intelligence(
                        selected_inc, complaints, res_history
                    )

            rci = st.session_state[cache_key]
            is_gemini = rci.get("source") == "gemini"
            src_badge = (
                f'<span class="badge badge-active">✨ {rci["source_label"]}</span>'
                if is_gemini else f'<span class="badge badge-inprogress">⚙️ {rci["source_label"]}</span>'
            )
            conf_lvl = rci.get("confidence_level", "Low")
            conf_score_map = {"High": 0.85, "Medium": 0.62, "Low": 0.35}
            conf_color_map = {"High": "#15803d", "Medium": "#a16207", "Low": "#c2410c"}

            if rci.get("error_note"):
                st.warning(rci["error_note"])

            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;align-items:center;margin:0.5rem 0 1rem 0;flex-wrap:wrap;gap:8px;">
              <div>{status_badge(selected_inc['status'])} {src_badge}</div>
              <div style="color:#4b5563;font-size:0.86rem;">
                📍 {esc(selected_inc['location'])} &nbsp;·&nbsp; 🏷 {esc(selected_inc['category'])} &nbsp;·&nbsp;
                📋 {len(complaints)} linked complaint(s)
              </div>
            </div>
            """, unsafe_allow_html=True)

            # 1. What is happening?
            st.markdown("### 1️⃣ What is happening?")
            st.markdown(f"""
            <div class="card">
              <div style="font-size:0.95rem;color:#111827;margin-bottom:8px;">
                <strong>Problem Summary:</strong> {esc(rci['problem_summary'])}
              </div>
              <div style="font-size:0.88rem;color:#374151;margin-bottom:8px;">
                <strong>Observed Pattern:</strong> {esc(rci['observed_pattern'])}
              </div>
              <div style="font-size:0.88rem;color:#991b1b;">
                <strong>Potential Impact if Unresolved:</strong> {esc(rci['potential_impact'])}
              </div>
            </div>
            """, unsafe_allow_html=True)

            # 2. What evidence supports it?
            st.markdown("### 2️⃣ What evidence supports it?")
            ev_items = "".join(f"<li>{esc(ev)}</li>" for ev in rci.get("supporting_evidence", []))
            st.markdown(f"""
            <div class="card">
              <ul style="margin:0 0 0 18px;color:#1f2937;font-size:0.88rem;line-height:1.6;">
                {ev_items}
              </ul>
            </div>
            """, unsafe_allow_html=True)
            if complaints:
                with st.expander(f"Inspect {len(complaints)} underlying complaint(s) from database"):
                    for c in complaints:
                        st.markdown(f"- **#{c['id']}** [{c['severity']}] ({c['created_at'][:10]} · {c['location']}): **{c['title']}** — {c['description']}")

            # 3. What might be causing it?
            st.markdown("### 3️⃣ What might be causing it?")
            alt_items = "".join(f"<li>{esc(alt)}</li>" for alt in rci.get("alternative_possible_causes", []))
            st.markdown(f"""
            <div class="card" style="border-left:4px solid #d97706;background:#fffbeb;">
              <div style="font-size:0.78rem;color:#92400e;text-transform:uppercase;letter-spacing:.05em;font-weight:700;">
                Probable Root Cause (AI Hypothesis — Not Confirmed)
              </div>
              <div style="font-size:0.98rem;color:#111827;font-weight:600;margin-top:4px;">
                {esc(rci['probable_root_cause'])}
              </div>
              <div style="font-size:0.85rem;color:#374151;margin-top:10px;">
                <strong>Alternative Possible Causes:</strong>
                <ul style="margin:4px 0 0 18px;color:#1f2937;">
                  {alt_items}
                </ul>
              </div>
            </div>
            """, unsafe_allow_html=True)

            # 4. How confident is the AI?
            st.markdown("### 4️⃣ How confident is the AI?")
            c_col = conf_color_map.get(conf_lvl, "#4b5563")
            c_pct = int(conf_score_map.get(conf_lvl, 0.35) * 100)
            st.markdown(f"""
            <div class="card">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-weight:700;color:{c_col};font-size:1rem;">Confidence Level: {esc(conf_lvl)}</span>
                {src_badge}
              </div>
              <div class="conf-bar-wrap" style="margin:8px 0;">
                <div class="conf-bar" style="width:{c_pct}%;background:{c_col};"></div>
              </div>
              <div style="font-size:0.86rem;color:#374151;">{esc(rci['confidence_explanation'])}</div>
            </div>
            """, unsafe_allow_html=True)

            # 5. What should the department do next?
            st.markdown("### 5️⃣ What should the department do next?")
            inv_items = "".join(f"<li>{esc(step)}</li>" for step in rci.get("recommended_investigation", []))
            st.markdown(f"""
            <div class="card" style="border-left:4px solid #2563eb;">
              <div style="font-size:0.88rem;color:#1e40af;margin-bottom:8px;">
                <strong>Responsible Department:</strong> {esc(rci['responsible_department'])}
              </div>
              <div style="font-size:0.88rem;color:#111827;margin-bottom:8px;">
                <strong>Recommended Investigation:</strong>
                <ul style="margin:4px 0 0 18px;color:#1f2937;">
                  {inv_items}
                </ul>
              </div>
              <div style="font-size:0.88rem;color:#166534;margin-top:8px;">
                <strong>Preventive Action:</strong> {esc(rci['preventive_action'])}
              </div>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ABOUT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "About":
    page_header(
        "ℹ️ About GrievanceIQ",
        "<strong>We don't just close complaints. We close the causes behind them.</strong> "
        "Learn who GrievanceIQ is built for and how its complaint-to-resolution workflow operates."
    )

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("""
        <div class="card">
          <div class="section-header">Purpose</div>
          <p style="color:#1f2937;font-size:0.92rem;margin:0;">
            Campus maintenance and administration teams often receive multiple differently worded complaints
            about the same underlying issue—or mark an incident closed after a quick surface fix, only for
            similar complaints to return weeks later. GrievanceIQ connects related reports, surfaces probable
            root causes with explicit uncertainty, and remembers past resolutions so repeat failures are caught early.
          </p>
        </div>
        """, unsafe_allow_html=True)
    with c_right:
        st.markdown("""
        <div class="card">
          <div class="section-header">Intended Users</div>
          <ul style="color:#1f2937;font-size:0.92rem;margin:0 0 0 18px;line-height:1.7;">
            <li><strong>College & University Administration:</strong> Monitor campus-wide complaint volume, severity, and recurring bottlenecks.</li>
            <li><strong>Maintenance & Estate Teams:</strong> Group related facility reports, track investigations, and record what was actually fixed.</li>
            <li><strong>IT Infrastructure & Support Staff:</strong> Detect recurring network/Wi-Fi issues where restarts only treated symptoms.</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="card">
      <div class="section-header">How the Complaint-to-Resolution Workflow Works</div>
      <ol style="color:#1f2937;font-size:0.92rem;margin:0 0 0 20px;line-height:1.8;">
        <li><strong>Submit Complaint:</strong> Validated intake checks for duplicate open reports, classifies the category and department, and stores a unique complaint ID (<code>GRV-XXXX</code>) in SQLite.</li>
        <li><strong>Semantic Clustering:</strong> Incoming complaints are compared against existing complaints and clusters using semantic concept matching, character n-grams, location, and category signals.</li>
        <li><strong>Root-Cause Intelligence:</strong> Grouped clusters are analyzed to separate <em>observed database evidence</em> from <em>AI-generated hypotheses</em> (using the Gemini API when configured, or clearly labeled Demo / Fallback Mode).</li>
        <li><strong>Resolution Memory:</strong> When an administrator marks an incident resolved, the action taken, department, resolution date, and fix notes are saved in Resolution Memory.</li>
        <li><strong>Recurrence Detection & Reopening:</strong> Future complaints are compared against previously resolved incidents. If a match returns, GrievanceIQ displays a recurrence warning, shows the prior fix, and lets administrators reopen the cluster.</li>
      </ol>
    </div>
    """, unsafe_allow_html=True)
