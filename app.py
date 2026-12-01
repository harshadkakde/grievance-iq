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
import routing
from demo_data import seed_demo_data
from i18n import t, tr_status, tr_severity, tr_category, tr_confidence, NAV_KEYS, SUPPORTED_LANGUAGES

st.session_state.setdefault("similarity_threshold", cl.DEFAULT_SIMILARITY_THRESHOLD)
st.session_state.setdefault("demo_mode", False)
st.session_state.setdefault("staff_authenticated", False)
st.session_state.setdefault("nav_section", "Dashboard")
if st.session_state["nav_section"] not in NAV_KEYS:
    st.session_state["nav_section"] = "Dashboard"
st.session_state.setdefault("insights_tab", "rci")
if "lang" not in st.session_state:
    qp_lang = st.query_params.get("lang", "en")
    st.session_state["lang"] = qp_lang if qp_lang in SUPPORTED_LANGUAGES else "en"


def T(key: str, **kwargs) -> str:
    return t(key, st.session_state.get("lang", "en"), **kwargs)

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

# ── Custom CSS (Navy, Teal, White Civic-Tech Glassmorphism System) ──────────────
st.markdown(
    '<div class="bg-decor" aria-hidden="true">'
    '<div class="bg-orb orb-1"></div>'
    '<div class="bg-orb orb-2"></div>'
    '<div class="bg-orb orb-3"></div>'
    '</div>',
    unsafe_allow_html=True,
)
_CIVIC_CSS = """
<style>
/* ---- Page Background: Light Gray + Corner Radial Gradients + Subtle Technical Grid ---- */
html, body, [data-testid="stAppViewContainer"] {
    background-color: #f1f5f9;
    background-image:
        radial-gradient(circle at 0% 0%, rgba(15, 41, 66, 0.08) 0%, transparent 42%),
        radial-gradient(circle at 100% 100%, rgba(13, 148, 136, 0.09) 0%, transparent 45%),
        linear-gradient(to right, rgba(15, 41, 66, 0.03) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(15, 41, 66, 0.03) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 32px 32px, 32px 32px;
    color: #0f172a;
    font-family: "Noto Sans Devanagari", "Nirmala UI", "Mangal", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    font-size: 15px;
    line-height: 1.65;
    overflow-x: hidden;
}
[data-testid="stMain"] {
    background: transparent !important;
    position: relative;
    z-index: 1;
}
.bg-decor {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    overflow: hidden;
}
.bg-orb {
    position: absolute;
    border-radius: 50%;
    filter: blur(60px);
    opacity: 0.22;
    pointer-events: none;
    animation: floatSlow 22s ease-in-out infinite alternate;
}
.bg-orb.orb-1 {
    width: 340px; height: 340px;
    top: -80px; left: -60px;
    background: radial-gradient(circle, #0f2942 0%, transparent 70%);
}
.bg-orb.orb-2 {
    width: 300px; height: 300px;
    bottom: -70px; right: -40px;
    background: radial-gradient(circle, #0d9488 0%, transparent 70%);
    animation-delay: -7s;
}
.bg-orb.orb-3 {
    width: 240px; height: 240px;
    top: 42%; right: 18%;
    background: radial-gradient(circle, #0284c7 0%, transparent 70%);
    opacity: 0.14;
    animation-delay: -14s;
}
@keyframes floatSlow {
    0%   { transform: translate(0px, 0px) scale(1); }
    100% { transform: translate(24px, -18px) scale(1.06); }
}

/* ---- Dark Navy-to-Teal Gradient Sidebar ---- */
[data-testid="stSidebar"] {
    background: linear-gradient(165deg, #0b2239 0%, #0f2942 58%, #0f5257 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.12);
}
[data-testid="stSidebar"] *, [data-testid="stSidebar"] label, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] .stCaption {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] .badge {
    color: #0f172a !important;
}
[data-testid="stSidebar"] input {
    background-color: rgba(255, 255, 255, 0.95) !important;
    color: #0f172a !important;
}
[data-testid="stSidebar"] button {
    background-color: rgba(255, 255, 255, 0.12) !important;
    color: #ffffff !important;
    border: 1px solid rgba(255, 255, 255, 0.28) !important;
}
[data-testid="stSidebar"] button:hover {
    background-color: #0d9488 !important;
    border-color: #14b8a6 !important;
}

/* ---- Keyboard Focus Accessibility & Reduced Motion ---- */
a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible,
textarea:focus-visible, [role="button"]:focus-visible, [role="tab"]:focus-visible,
[tabindex]:focus-visible {
    outline: 3px solid #0d9488 !important;
    outline-offset: 2px !important;
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        animation-duration: 0.01ms !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}

/* ---- Page Header & Orientation ---- */
.page-header {
    border-bottom: 1px solid #e7e5e4;
    padding-bottom: 0.85rem;
    margin-bottom: 1.25rem;
}
.page-title {
    font-size: 1.7rem;
    font-weight: 700;
    color: #1c1917;
    margin: 0;
    letter-spacing: -0.015em;
}
.page-subtitle {
    color: #44403c;
    font-size: 0.95rem;
    margin-top: 0.3rem;
}

/* ---- Navy-to-Teal Civic Hero Banner with Circular Line Decoration ---- */
.hero-banner {
    position: relative;
    overflow: hidden;
    background: linear-gradient(135deg, #0f2942 0%, #0f4c5c 58%, #0d9488 100%);
    border-radius: 16px;
    padding: 1.85rem 2rem;
    margin-bottom: 1.15rem;
    box-shadow: 0 8px 24px rgba(15, 41, 66, 0.14);
    color: #ffffff;
}
.hero-banner::before {
    content: "";
    position: absolute;
    width: 240px; height: 240px;
    right: -45px; top: -70px;
    border-radius: 50%;
    border: 1.5px solid rgba(255, 255, 255, 0.18);
    pointer-events: none;
}
.hero-banner::after {
    content: "";
    position: absolute;
    width: 150px; height: 150px;
    right: 40px; bottom: -55px;
    border-radius: 50%;
    border: 1.5px solid rgba(255, 255, 255, 0.14);
    pointer-events: none;
}
.hero-kicker {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #99f6e4;
    background: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(153, 246, 228, 0.35);
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 0.65rem;
}
.civic-hero-title {
    font-size: 1.9rem;
    font-weight: 800;
    color: #ffffff;
    line-height: 1.28;
    letter-spacing: -0.02em;
    margin: 0 0 0.45rem 0;
}
.civic-hero-sub {
    font-size: 1.02rem;
    color: #e2e8f0;
    line-height: 1.6;
    margin: 0;
    max-width: 680px;
}
.workflow-strip {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.85rem;
    margin: 1rem 0 1.5rem 0;
}
@media (max-width: 900px) {
    .workflow-strip { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 560px) {
    .workflow-strip { grid-template-columns: 1fr; }
}
.workflow-step {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 3px solid #0f2942;
    border-radius: 12px;
    padding: 0.95rem 1.05rem;
    box-shadow: 0 1px 3px rgba(15, 41, 66, 0.05);
}
.workflow-step.wf-2 { border-top-color: #0d9488; }
.workflow-step.wf-3 { border-top-color: #0f2942; }
.workflow-step.wf-4 { border-top-color: #0d9488; }
.workflow-step-num {
    font-size: 0.75rem;
    font-weight: 700;
    color: #0f766e;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
.workflow-step-title {
    font-size: 0.95rem;
    font-weight: 700;
    color: #0f172a;
    margin-top: 3px;
}
.workflow-step-desc {
    font-size: 0.83rem;
    color: #475569;
    margin-top: 4px;
    line-height: 1.5;
}

/* ---- Translucent White Glass Cards ---- */
.card {
    background: rgba(255, 255, 255, 0.88);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(226, 232, 240, 0.92);
    border-radius: 14px;
    padding: 1.15rem 1.35rem;
    margin-bottom: 0.95rem;
    color: #0f172a;
    box-shadow: 0 4px 16px rgba(15, 41, 66, 0.05);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.card:hover, .priority-tile:hover, .service-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(15, 41, 66, 0.08);
}
.card-critical { border-left: 4px solid #dc2626; }
.card-high     { border-left: 4px solid #ea580c; }
.card-medium   { border-left: 4px solid #ca8a04; }
.card-low      { border-left: 4px solid #16a34a; }

/* ---- Priority & Volume Metric Tiles ---- */
.priority-tile {
    background: rgba(255, 255, 255, 0.9);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-left: 4px solid #0f2942;
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    text-align: left;
    box-shadow: 0 4px 14px rgba(15, 41, 66, 0.05);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.priority-val { font-size: 2rem; font-weight: 800; line-height: 1.15; color: #0f2942; }
.priority-lbl { font-size: 0.86rem; font-weight: 700; color: #0f172a; margin-top: 4px; }
.priority-hint { font-size: 0.8rem; color: #475569; margin-top: 2px; }
.service-card {
    background: rgba(255, 255, 255, 0.9);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(226, 232, 240, 0.95);
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    margin-bottom: 0.5rem;
    box-shadow: 0 4px 14px rgba(15, 41, 66, 0.05);
    transition: transform 0.18s ease, box-shadow 0.18s ease;
}
/* ---- 5-Step Complaint Tracking Pipeline ---- */
.track-pipeline {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 0.5rem;
    margin: 0.9rem 0;
}
@media (max-width: 760px) {
    .track-pipeline { grid-template-columns: 1fr; }
}
.track-step {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.55rem 0.65rem;
    text-align: center;
    font-size: 0.8rem;
    font-weight: 600;
    color: #475569;
}
.track-step.done {
    background: #dcfce7;
    border-color: #86efac;
    color: #166534;
}
.track-step.current {
    background: #dbeafe;
    border-color: #0d9488;
    color: #0f2942;
    box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.18);
}
.civic-footer {
    margin-top: 2.2rem;
    padding: 1.1rem 1.25rem;
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(8px);
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    text-align: center;
    color: #334155;
    font-size: 0.85rem;
}
.service-card-title { font-size: 0.95rem; font-weight: 700; color: #0f2942; margin-bottom: 4px; }
.service-card-desc { font-size: 0.84rem; color: #475569; line-height: 1.5; }

/* ---- Status & Severity Badges (Green=Resolved, Orange=In Progress, Blue=Pending/Open, Red=Rejected/Closed) ---- */
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-right: 4px;
    border: 1px solid transparent;
}
.badge-critical      { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
.badge-high          { background:#ffedd5; color:#9a3412; border-color:#fdba74; }
.badge-medium        { background:#fef9c3; color:#854d0e; border-color:#fde047; }
.badge-low           { background:#dcfce7; color:#166534; border-color:#86efac; }
.badge-open          { background:#dbeafe; color:#1e40af; border-color:#93c5fd; }
.badge-pending       { background:#dbeafe; color:#1e40af; border-color:#93c5fd; }
.badge-resolved      { background:#dcfce7; color:#166534; border-color:#86efac; }
.badge-closed        { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
.badge-rejected      { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
.badge-active        { background:#dbeafe; color:#1e40af; border-color:#93c5fd; }
.badge-recurrence    { background:#f3e8ff; color:#6b21a8; border-color:#d8b4fe; }
.badge-inprogress    { background:#ffedd5; color:#9a3412; border-color:#fdba74; }
.badge-investigating { background:#ffedd5; color:#9a3412; border-color:#fdba74; }
.badge-reopened      { background:#ffedd5; color:#9a3412; border-color:#fdba74; }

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
#MainMenu { visibility: hidden; }
.civic-footer { visibility: visible !important; }
[data-testid="stToolbar"] { visibility: hidden; }
div[data-testid="stDecoration"] { display: none; }

/* ---- Buttons (Navy Primary, Teal Accent, White Secondary) ---- */
.stButton > button[kind="primary"],
.stFormSubmitButton > button {
    background-color: #0f2942;
    color: #ffffff;
    border: 1px solid #0d9488;
    border-radius: 8px;
    padding: 0.45rem 1rem;
    font-weight: 600;
}
.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button:hover {
    background-color: #0d9488;
    border-color: #0f766e;
    color: #ffffff;
}
.stButton > button[kind="secondary"] {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 0.45rem 0.9rem;
    font-weight: 500;
}
.stButton > button[kind="secondary"]:hover {
    background-color: #f8fafc;
    border-color: #0d9488;
    color: #0f2942;
}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-topnav_"]) {
    gap: 0.45rem !important;
}
div[data-testid="stHorizontalBlock"]:has([class*="st-key-topnav_"]) button {
    padding: 0.38rem 0.5rem !important;
    font-size: 0.86rem !important;
    min-height: 2.25rem !important;
}

/* ---- Responsive Top Navigation Bar ---- */
.top-nav-brand {
    font-size: 1.2rem;
    font-weight: 800;
    color: #0f2942;
    padding-top: 0.35rem;
    white-space: nowrap;
}
.top-nav-divider {
    border-bottom: 2px solid #0f2942;
    box-shadow: 0 2px 0 #0d9488;
    margin: 0.45rem 0 1.25rem 0;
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
    .stButton > button { min-height: 42px; }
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
[data-testid="stSidebar"] code {
    background: rgba(255, 255, 255, 0.16) !important;
    color: #ffffff !important;
    padding: 2px 6px;
    border-radius: 4px;
}
</style>
"""
st.markdown("\n".join(ln for ln in _CIVIC_CSS.splitlines() if ln.strip()), unsafe_allow_html=True)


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
    lbl = tr_severity(sev, st.session_state.get("lang", "en"))
    return f'<span class="badge badge-{cls}">{ico} {esc(lbl)}</span>'


def status_badge(status):
    cls = status.lower().replace(" ", "")
    ico = STATUS_ICON.get(status, "•")
    lbl = tr_status(status, st.session_state.get("lang", "en"))
    return f'<span class="badge badge-{cls}">{ico} {esc(lbl)}</span>'


def page_header(title, subtitle):
    """Consistent, semantic page header with plain-language orientation."""
    st.markdown(f"""
    <div class="page-header">
      <h1 class="page-title">{title}</h1>
      <div class="page-subtitle">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


# ── UI Helper Functions (Redesign) ─────────────────────────────────────────────
def render_tracking_pipeline(complaint: dict, active_lang: str):
    """Renders the 5-step visual tracking pipeline: Submitted -> Under Review -> Assigned -> In Progress -> Resolved."""
    st_val = complaint.get("status", "Open")
    team_val = complaint.get("assigned_department") or "Unassigned"
    is_assigned = team_val != "Unassigned"
    if st_val in ("Resolved", "Closed"):
        active_idx = 4
    elif st_val == "In Progress":
        active_idx = 3
    elif is_assigned:
        active_idx = 2
    else:
        active_idx = 1

    steps = (
        ["1. दर्ज", "2. समीक्षाधीन", "3. दल आवंटित", "4. प्रगति पर", "5. समाधान हो चुका"]
        if active_lang == "hi"
        else ["1. Submitted", "2. Under Review", "3. Assigned", "4. In Progress", "5. Resolved"]
    )
    items_html = []
    for idx, label in enumerate(steps):
        cls = "done" if idx < active_idx or (active_idx == 4 and idx == 4) else ("current" if idx == active_idx else "")
        mark = "✓ " if cls == "done" else ("● " if cls == "current" else "")
        items_html.append(f'<li class="track-step {cls}">{mark}{esc(label)}</li>')
    st.markdown(f'<ol class="track-pipeline" style="list-style:none;padding-left:0;">{"".join(items_html)}</ol>', unsafe_allow_html=True)


def render_section_header(title: str, margin_top: str = "0"):
    """Semantic H2 section heading matching the civic-service visual style."""
    style = f' style="margin-top:{margin_top};"' if margin_top != "0" else ""
    st.markdown(f'<h2 class="section-header"{style}>{esc(title)}</h2>', unsafe_allow_html=True)


def render_language_buttons(prefix: str, active_lang: str):
    """Shared language toggle renderer for desktop header and mobile menu."""
    cols = st.columns(len(SUPPORTED_LANGUAGES))
    for col, (lcode, lmeta) in zip(cols, SUPPORTED_LANGUAGES.items()):
        key_name = f"{prefix}_lang_{lcode}" if prefix else f"lang_{lcode}"
        with col:
            if st.button(
                lmeta["native"],
                key=key_name,
                type="primary" if active_lang == lcode else "secondary",
                width="stretch",
            ):
                st.session_state["lang"] = lcode
                st.query_params["lang"] = lcode
                st.rerun()


def metric_tile(value, label, color="#1d4ed8", hint=""):
    hint_html = f'<div class="metric-hint">{esc(hint)}</div>' if hint else ""
    aria = f"{value} {label}" + (f" — {hint}" if hint else "")
    return f"""
    <div class="metric-tile" role="group" aria-label="{esc(aria)}">
        <div class="metric-value" style="color:{color}">{value}</div>
        <div class="metric-label">{esc(label)}</div>
        {hint_html}
    </div>"""


def conf_bar_html(conf, label):
    lang_cur = st.session_state.get("lang", "en")
    color = CONF_COLOR.get(label, "#475569")
    pct = int(conf * 100)
    disp_lbl = tr_confidence(label, lang_cur)
    return f"""
    <div style="display:flex;align-items:center;gap:8px;margin:4px 0;">
      <div class="conf-bar-wrap" style="flex:1" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{pct}" aria-label="{esc(disp_lbl)} ({pct}%)">
        <div class="conf-bar" style="width:{pct}%;background:{color}"></div>
      </div>
      <span style="font-size:0.78rem;color:{color};font-weight:600;min-width:85px;">{esc(disp_lbl)} ({pct}%)</span>
    </div>"""


def render_incident_timeline(incident_id):
    """Renders an accessible vertical timeline of an incident's lifecycle and resolution memory."""
    lang_cur = st.session_state.get("lang", "en")
    events = db.get_incident_timeline(incident_id)
    if not events:
        return
    html_parts = ['<ol class="timeline" style="list-style:none;">']
    for ev in events:
        dt = (ev.get("timestamp") or "")[:10]
        ev_type = ev.get("type", "created")
        meta = ev.get("meta") or {}

        if ev_type == "created":
            dot_cls = "dot-created"
            badge_html = f'<span class="badge badge-open">{"प्रारंभ" if lang_cur == "hi" else "Opened"}</span>'
            extra_html = ""
        elif ev_type == "resolved":
            recurred = meta.get("recurred", False)
            dot_cls = "dot-failed" if recurred else "dot-resolved"
            badge_html = (
                f'<span class="badge badge-high">{"स्थायी नहीं रहा" if lang_cur == "hi" else "Did Not Hold"}</span>'
                if recurred else f'<span class="badge badge-resolved">{"समाधान हो चुका" if lang_cur == "hi" else "Resolved"}</span>'
            )
            notes_parts = []
            if meta.get("fix_notes"):
                lbl_notes = "सुधार नोट्स:" if lang_cur == "hi" else "Notes on fix:"
                notes_parts.append(f"<strong>{lbl_notes}</strong> {esc(meta['fix_notes'])}")
            if recurred:
                days = meta.get("days_until_recurrence")
                days_txt = (f" ({days} दिन बाद)" if lang_cur == "hi" else f" after {days} day(s)") if days is not None else ""
                rec_msg = f"⚠ समस्या पुनः लौटी{days_txt}" if lang_cur == "hi" else f"⚠ Issue recurred{days_txt}"
                notes_parts.append(f"<span style='color:#9a3412'>{rec_msg}</span>")
            extra_html = f'<div class="timeline-note">{"<br>".join(notes_parts)}</div>' if notes_parts else ""
        else:
            dot_cls = "dot-recurrence"
            score_pct = int((meta.get("score") or 0) * 100)
            rec_lbl = f"🔁 पुनरावृत्ति ({score_pct}% मिलान)" if lang_cur == "hi" else f"🔁 Recurrence ({score_pct}% match)"
            badge_html = f'<span class="badge badge-recurrence">{rec_lbl}</span>'
            reason = meta.get("reason") or ""
            why_lbl = "कारण:" if lang_cur == "hi" else "Why flagged:"
            extra_html = f'<div class="timeline-note">{why_lbl} {esc(reason)}</div>' if reason else ""

        html_parts.append(f"""
        <li class="timeline-item">
          <div class="timeline-dot {dot_cls}" aria-hidden="true"></div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="timeline-date">🗓 {esc(dt)}</span>
            {badge_html}
          </div>
          <div class="timeline-title">{esc(ev['title'])}</div>
          <div class="timeline-body">{esc(ev['detail'])}</div>
          {extra_html}
        </li>
        """)
    html_parts.append("</ol>")
    st.markdown("".join(html_parts), unsafe_allow_html=True)


def render_ai_analysis_card(analysis):
    """Renders structured AI intelligence output, clearly separating observed evidence from hypotheses."""
    lang = st.session_state.get("lang", "en")
    is_gemini = analysis.get("source") == "gemini"
    badge_cls = "badge-active" if is_gemini else "badge-inprogress"
    badge_ico = "✨" if is_gemini else "⚙️"
    src_lbl = T("ai_active") if is_gemini else T("ai_fallback")
    kws = esc(", ".join(analysis.get("keywords") or []) or "—")
    obs_items = "".join(f"<li>{esc(item)}</li>" for item in (analysis.get("observed_evidence") or []))
    err_html = (
        f'<div class="alert-warn" style="font-size:0.82rem;margin-top:6px;">ℹ {esc(analysis["error_note"])}</div>'
        if analysis.get("error_note") else ""
    )
    conf_val = analysis.get("confidence", "")
    conf_color = CONF_COLOR.get(conf_val, "#4b5563")

    st.markdown(f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
        <span style="font-weight:700;font-size:1rem;color:#1d4ed8;">{esc(T('ai_card_hdr'))}</span>
        <span class="badge {badge_cls}">{badge_ico} {esc(src_lbl)}</span>
      </div>
      {err_html}
      <div style="font-size:0.9rem;color:#111827;margin-bottom:8px;">
        <strong>{esc(T('ai_summary_lbl'))}</strong> {esc(analysis.get('summary', ''))}
      </div>
      <div style="font-size:0.84rem;color:#374151;margin-bottom:10px;">
        <strong>{esc(T('ai_cat_lbl'))}</strong> {esc(tr_category(analysis.get('category', ''), lang))} &nbsp;|&nbsp;
        <strong>{esc(T('ai_dept_lbl'))}</strong> {esc(analysis.get('department'))} &nbsp;|&nbsp;
        <strong>{esc(T('ai_sev_lbl'))}</strong> {esc(tr_severity(analysis.get('severity_suggestion', ''), lang))} &nbsp;|&nbsp;
        <strong>{esc(T('ai_loc_lbl'))}</strong> {esc(analysis.get('location_entity'))}
        <br><strong>{esc(T('ai_kw_lbl'))}</strong> <code>{kws}</code>
        <br><strong>{esc(T('ai_rel_lbl'))}</strong> {esc(analysis.get('possible_related_issue'))}
      </div>
      <div style="background:#f8fafc;border:1px solid #e5e7eb;border-radius:8px;padding:0.75rem 1rem;margin-bottom:8px;">
        <div style="font-size:0.8rem;font-weight:700;color:#1e40af;text-transform:uppercase;letter-spacing:.05em;">
          {esc(T('ai_obs_hdr'))}
        </div>
        <ul style="margin:4px 0 0 18px;font-size:0.85rem;color:#1f2937;">{obs_items}</ul>
      </div>
      <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:0.75rem 1rem;">
        <div style="font-size:0.8rem;font-weight:700;color:#92400e;text-transform:uppercase;letter-spacing:.05em;">
          {esc(T('ai_hyp_hdr'))}
        </div>
        <div style="font-size:0.9rem;color:#111827;margin-top:4px;">
          <strong>{esc(analysis.get('probable_root_cause'))}</strong>
        </div>
        <div style="font-size:0.82rem;color:{conf_color};margin-top:4px;">
          <strong>{esc(T('ai_conf_lbl'))}</strong> {esc(tr_confidence(conf_val, lang))} — {esc(analysis.get('confidence_explanation'))}
        </div>
        <div style="font-size:0.85rem;color:#1f2937;margin-top:6px;">
          <strong>{esc(T('ai_prev_lbl'))}</strong> {esc(analysis.get('preventive_action'))}
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ── Sidebar (Stats, Demo Mode & AI Status) ─────────────────────────────────────
lang = st.session_state.get("lang", "en")
with st.sidebar:
    st.markdown(f"""
    <div style="padding: 0.4rem 0 0.9rem 0;">
        <div style="font-size:1.35rem;font-weight:800;color:#1d4ed8;">🔍 GrievanceIQ</div>
        <div style="font-size:0.8rem;color:#4b5563;margin-top:4px;line-height:1.45;">
          {esc(T('brand_tagline'))}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Quick stats in sidebar
    metrics = db.get_dashboard_metrics()
    st.markdown(f"""
    <div style="font-size:0.75rem;color:#4b5563;text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;font-weight:700;">{esc(T('sidebar_quick_stats'))}</div>
    <div style="display:flex;flex-direction:column;gap:4px;">
      <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #e5e7eb;">
        <span style="color:#374151;font-size:0.85rem;">{esc(T('sidebar_open'))}</span>
        <span style="color:#1d4ed8;font-weight:700">{metrics['open_complaints']}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #e5e7eb;">
        <span style="color:#374151;font-size:0.85rem;">{esc(T('sidebar_incidents'))}</span>
        <span style="color:#c2410c;font-weight:700">{metrics['active_incidents']}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0;">
        <span style="color:#374151;font-size:0.85rem;">{esc(T('sidebar_recurrences'))}</span>
        <span style="color:#6d28d9;font-weight:700">{metrics['recurrences']}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Demo Mode controls (isolated from real user data)
    st.markdown(f'<div style="font-size:0.75rem;color:#4b5563;margin-bottom:8px;font-weight:700;">{esc(T("sidebar_demo_hdr"))}</div>', unsafe_allow_html=True)
    if not st.session_state["demo_mode"]:
        if st.button(T("btn_load_demo"), width="stretch"):
            st.session_state["demo_mode"] = True
            db.DB_PATH = db.DEMO_DB_PATH
            st.session_state["_initialized_db"] = None
            with st.spinner("Loading 30 sample complaints..."):
                result = seed_demo_data()
            st.session_state["candidate_clusters"] = []
            st.success(f"✅ {result['complaints']} / {result['incidents']} / {result['recurrences']}")
            st.rerun()
    else:
        st.markdown(f'<span class="badge badge-recurrence">{esc(T("badge_demo_active"))}</span>', unsafe_allow_html=True)
        if st.button(T("btn_reset_demo"), width="stretch"):
            db.DB_PATH = db.DEMO_DB_PATH
            seed_demo_data()
            st.session_state["candidate_clusters"] = []
            st.rerun()
        if st.button(T("btn_exit_demo"), width="stretch"):
            st.session_state["demo_mode"] = False
            st.session_state["candidate_clusters"] = []
            st.rerun()

    ai_status = ai.get_ai_mode_status()
    if ai_status["mode"] == "gemini":
        st.markdown(f'<div style="margin-top:8px"><span class="badge badge-active">✨ {esc(T("ai_active"))}</span></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div style="margin-top:8px"><span class="badge badge-inprogress">⚙️ {esc(T("ai_fallback"))}</span></div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown(f'<div style="font-size:0.75rem;color:#44403c;margin-bottom:6px;font-weight:700;">{esc(T("staff_hdr"))}</div>', unsafe_allow_html=True)
    _env_staff_key = os.environ.get("STAFF_ACCESS_KEY", "").strip()
    _expected_staff_key = _env_staff_key or "staff123"
    if st.session_state["staff_authenticated"]:
        st.markdown(f'<span class="badge badge-resolved">✓ {"कर्मचारी लॉगिन सक्रिय" if lang == "hi" else "Staff Signed In"}</span>', unsafe_allow_html=True)
        if st.button(T("staff_logout_btn"), key="staff_logout_btn", width="stretch"):
            st.session_state["staff_authenticated"] = False
            st.rerun()
    else:
        staff_pin = st.text_input(T("staff_pin_lbl"), type="password", key="staff_pin_input")
        if st.button(T("staff_login_btn"), key="staff_login_btn", width="stretch"):
            if staff_pin == _expected_staff_key:
                st.session_state["staff_authenticated"] = True
                st.rerun()
            else:
                st.error(T("staff_bad_pin"))
        if not _env_staff_key:
            st.caption("Local demo staff passcode: `staff123` (set `STAFF_ACCESS_KEY` env var in production)." if lang == "en" else "स्थानीय डेमो पासकोड: `staff123` (प्रोडक्शन में `STAFF_ACCESS_KEY` सेट करें)।")


# ── Responsive Top Navigation Bar + Language Switcher (English | हिंदी) ───────
page = st.session_state["nav_section"]

st.markdown('<div class="nav-desktop-marker"></div>', unsafe_allow_html=True)
hdr_l, hdr_r = st.columns([3.5, 1.3])
with hdr_l:
    portal_sub = "जन-शिकायत एवं मूल-कारण विश्लेषण पोर्टल" if lang == "hi" else "Public Grievance & Root-Cause Intelligence Portal"
    st.markdown(
        f'<div class="top-nav-brand">🔍 GrievanceIQ '
        f'<span style="font-size:0.82rem;font-weight:500;color:#4b5563;margin-left:8px;">· {esc(portal_sub)}</span></div>',
        unsafe_allow_html=True,
    )
with hdr_r:
    render_language_buttons("", lang)

nav_cols = st.columns([1.0, 1.35, 1.35, 1.0, 0.85])
for idx, sec_key in enumerate(NAV_KEYS):
    with nav_cols[idx]:
        btn_type = "primary" if page == sec_key else "secondary"
        if st.button(T(f"nav_{sec_key}"), key=f"topnav_{sec_key}", type=btn_type, width="stretch"):
            st.session_state["nav_section"] = sec_key
            st.rerun()

st.markdown('<div class="nav-mobile-marker"></div>', unsafe_allow_html=True)
with st.expander(f"{T('mobile_menu')}: {T(f'nav_{page}')}", expanded=False):
    render_language_buttons("mob", lang)
    for sec_key in NAV_KEYS:
        btn_type = "primary" if page == sec_key else "secondary"
        sec_lbl = T(f"nav_{sec_key}")
        label_txt = f"▶ {sec_lbl}" if page == sec_key else sec_lbl
        if st.button(label_txt, key=f"mobnav_{sec_key}", type=btn_type, width="stretch"):
            st.session_state["nav_section"] = sec_key
            st.rerun()

st.markdown('<div class="top-nav-divider"></div>', unsafe_allow_html=True)


# ── Prominent Demo Mode Banner ─────────────────────────────────────────────────
if st.session_state["demo_mode"]:
    st.markdown(f"""
    <div style="background:#eff6ff;border:1px solid #bfdbfe;border-left:4px solid #1d4ed8;border-radius:8px;padding:0.75rem 1rem;margin-bottom:1.1rem;">
      <span style="color:#111827;font-size:0.9rem;">
        🎬 {T('demo_banner')}
      </span>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD (Hero + 4 Key Metric Cards + Workflow + Quick Services)
# ══════════════════════════════════════════════════════════════════════════════
if page == "Dashboard":
    kicker_txt = "नागरिक सेवा मंच" if lang == "hi" else "CIVIC ACTION PLATFORM"
    st.markdown(f"""
    <div class="hero-banner">
      <div class="hero-kicker">{esc(kicker_txt)}</div>
      <h1 class="civic-hero-title">{esc(T("hero_title"))}</h1>
      <p class="civic-hero-sub">{esc(T("hero_sub"))}</p>
    </div>
    """, unsafe_allow_html=True)

    cta1, cta2, _ = st.columns([1.3, 1.3, 1.4])
    with cta1:
        if st.button(T("hero_cta"), key="hero_submit_btn", type="primary", width="stretch"):
            st.session_state["nav_section"] = "Submit Grievance"
            st.rerun()
    with cta2:
        if st.button(f"🔎 {T('nav_Track Complaint')}", key="hero_track_btn", type="secondary", width="stretch"):
            st.session_state["nav_section"] = "Track Complaint"
            st.rerun()

    # 4 Required Dashboard Metric Cards
    avg_days = metrics.get("avg_resolution_days")
    if avg_days is not None:
        avg_disp = f"{avg_days} {'दिन' if lang == 'hi' else 'days'}"
    else:
        avg_disp = "—"
    m_cols = st.columns(4)
    dash_cards = [
        (m_cols[0], metrics['total_complaints'],   f"📋 {T('kpi_total_grievances')}", "#0f2942", T("kpi_total_c_hint")),
        (m_cols[1], metrics['resolved_complaints'], f"✅ {T('kpi_resolved')}",        "#15803d", T("kpi_resolved_hint")),
        (m_cols[2], metrics['in_progress_complaints'] + metrics['open_complaints'], f"⏳ {T('kpi_in_progress')}", "#c2410c", T("kpi_open_c_hint")),
        (m_cols[3], avg_disp,                      f"⏱ {T('kpi_avg_res_time')}",     "#0d9488", ("समाधान हो चुकी घटनाओं के आधार पर" if lang == "hi" else "Based on resolved incident records")),
    ]
    for col, val, lbl, clr, hnt in dash_cards:
        with col:
            st.markdown(f"""
            <div class="priority-tile" style="border-left-color:{clr};" role="group" aria-label="{esc(f'{val} {lbl} — {hnt}')}">
              <div class="priority-val" style="color:{clr};">{esc(val)}</div>
              <div class="priority-lbl">{esc(lbl)}</div>
              <div class="priority-hint">{esc(hnt)}</div>
            </div>
            """, unsafe_allow_html=True)

    with st.expander(T("guide_title")):
        st.markdown(T("guide_body"))

    render_section_header(T("home_wf_hdr"), margin_top="1.1rem")
    st.markdown(f"""
    <ol class="workflow-strip" style="list-style:none;padding-left:0;">
      <li class="workflow-step wf-1">
        <div class="workflow-step-num">{esc(T('wf4_1_num'))}</div>
        <div class="workflow-step-title">{esc(T('wf4_1_title'))}</div>
        <div class="workflow-step-desc">{esc(T('wf4_1_desc'))}</div>
      </li>
      <li class="workflow-step wf-2">
        <div class="workflow-step-num">{esc(T('wf4_2_num'))}</div>
        <div class="workflow-step-title">{esc(T('wf4_2_title'))}</div>
        <div class="workflow-step-desc">{esc(T('wf4_2_desc'))}</div>
      </li>
      <li class="workflow-step wf-3">
        <div class="workflow-step-num">{esc(T('wf4_3_num'))}</div>
        <div class="workflow-step-title">{esc(T('wf4_3_title'))}</div>
        <div class="workflow-step-desc">{esc(T('wf4_3_desc'))}</div>
      </li>
      <li class="workflow-step wf-4">
        <div class="workflow-step-num">{esc(T('wf4_4_num'))}</div>
        <div class="workflow-step-title">{esc(T('wf4_4_title'))}</div>
        <div class="workflow-step-desc">{esc(T('wf4_4_desc'))}</div>
      </li>
    </ol>
    """, unsafe_allow_html=True)

    if metrics['recurrences'] > 0:
        st.markdown(f"""
        <div class="recurrence-warning">
          <h4>{esc(T('rec_callout_hdr', n=metrics['recurrences']))}</h4>
          <p style="color:#1f2937;margin:0;font-size:0.9rem;">{T('rec_callout_body')}</p>
        </div>
        """, unsafe_allow_html=True)

    render_section_header(T("home_services_hdr"), margin_top="1.1rem")
    s1, s2, s3 = st.columns(3)
    services = [
        (s1, T("srv_track_title"),    T("srv_track_desc"),    T("nav_Track Complaint"), "Track Complaint", "home_srv_all"),
        (s2, T("srv_cluster_title"),  T("srv_cluster_desc"),  T("nav_Analytics"),       "Analytics",       "home_srv_inc"),
        (s3, T("srv_insights_title"), T("srv_insights_desc"), T("nav_Help"),            "Help",            "home_srv_ins"),
    ]
    for col, stitle, sdesc, sbtn, target_sec, skey in services:
        with col:
            st.markdown(f"""
            <div class="service-card">
              <div class="service-card-title">{esc(stitle)}</div>
              <div class="service-card-desc">{esc(sdesc)}</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button(sbtn, key=skey, type="secondary", width="stretch"):
                st.session_state["nav_section"] = target_sec
                st.rerun()

    st.markdown(f'<div class="alert-info" style="margin-top:0.85rem;font-size:0.86rem;">{T("home_scope_note")}</div>', unsafe_allow_html=True)

    if metrics['total_complaints'] == 0:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="card" style="text-align:center;padding:1.4rem;">
          <div style="font-size:1.05rem;font-weight:700;color:#0f172a;margin-bottom:6px;">
            {esc(T('empty_live_title'))}
          </div>
          <div style="color:#475569;font-size:0.9rem;max-width:620px;margin:0 auto;">
            {T('empty_live_desc')}
          </div>
        </div>
        """, unsafe_allow_html=True)
        _, b_mid, _ = st.columns([1, 2, 1])
        with b_mid:
            if st.button(T("btn_enter_demo_main"), key="home_enter_demo", type="primary", width="stretch"):
                st.session_state["demo_mode"] = True
                db.DB_PATH = db.DEMO_DB_PATH
                st.session_state["_initialized_db"] = None
                with st.spinner("Loading 44 sample complaints..."):
                    seed_demo_data()
                st.session_state["candidate_clusters"] = []
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ANALYTICS (Charts & Overview · Incident Clusters · Root-Cause & Recurrence)
# ══════════════════════════════════════════════════════════════════════════════
ana_tab = None
if page == "Analytics":
    page_header(T("dash_title"), T("dash_sub"))
    st.session_state.setdefault("ana_tab_val", "charts")
    ana_tab = st.radio(
        "Analytics Section",
        ["charts", "incidents", "insights"],
        index=["charts", "incidents", "insights"].index(st.session_state["ana_tab_val"]),
        format_func=lambda x, _l=lang: (
            ("📊 चार्ट एवं सारांश" if _l == "hi" else "📊 Charts & Overview") if x == "charts"
            else (("⚡ घटना समूह" if _l == "hi" else "⚡ Incident Clusters") if x == "incidents"
            else ("🧠 मूल-कारण एवं पुनरावृत्ति" if _l == "hi" else "🧠 Root-Cause & Recurrence"))
        ),
        horizontal=True,
        key=f"analytics_sub_{lang}",
        label_visibility="collapsed",
    )
    st.session_state["ana_tab_val"] = ana_tab

if page == "Analytics" and ana_tab == "charts":
    st.markdown(f"""
    <div style="font-size:0.92rem;color:#475569;margin-bottom:0.85rem;">
      {esc(T('dash_intro'))}
    </div>
    """, unsafe_allow_html=True)

    # Top KPI tiles (actionable metrics first, with plain-language hints)
    cols = st.columns(6)
    kpis = [
        (metrics['open_complaints'],    T("kpi_open_c"),      "#b45309", T("kpi_open_c_hint")),
        (metrics['active_incidents'],   T("kpi_active_i"),    "#991b1b", T("kpi_active_i_hint")),
        (metrics['recurrences'],        T("kpi_recurrences"), "#6d28d9", T("kpi_recurrences_hint")),
        (metrics['resolved_incidents'], T("kpi_resolved"),    "#15803d", T("kpi_resolved_hint")),
        (metrics['total_complaints'],   T("kpi_total_c"),     "#1e3a5f", T("kpi_total_c_hint")),
        (metrics['total_incidents'],    T("kpi_total_i"),     "#44403c", T("kpi_total_i_hint")),
    ]
    for col, (val, label, color, hint) in zip(cols, kpis):
        with col:
            st.markdown(metric_tile(val, label, color, hint), unsafe_allow_html=True)

    with st.expander(T("guide_title")):
        st.markdown(T("guide_body"))

    st.markdown("<br>", unsafe_allow_html=True)

    if metrics['total_complaints'] == 0:
        st.markdown(f"""
        <div class="card" style="text-align:center;padding:2rem;">
          <div style="font-size:1.18rem;font-weight:700;color:#111827;margin-bottom:6px;">
            {esc(T('empty_live_title'))}
          </div>
          <div style="color:#4b5563;font-size:0.93rem;max-width:650px;margin:0 auto;">
            {T('empty_live_desc')}
          </div>
        </div>
        """, unsafe_allow_html=True)
        _, btn_center, _ = st.columns([1, 2, 1])
        with btn_center:
            if st.button(T("btn_enter_demo_main"), key="dash_enter_demo", type="primary", width="stretch"):
                st.session_state["demo_mode"] = True
                db.DB_PATH = db.DEMO_DB_PATH
                st.session_state["_initialized_db"] = None
                with st.spinner("Loading 30 sample complaints..."):
                    seed_demo_data()
                st.session_state["candidate_clusters"] = []
                st.rerun()
    else:

        st.markdown(f"## {T('dash_sec1')}")
        # Charts row 1
        c1, c2 = st.columns(2)

        with c1:
            with st.container(border=True):
                render_section_header(T("chart_cat_hdr"))
                st.caption(T("chart_cat_cap"))
                if metrics['by_category']:
                    df_cat = pd.DataFrame(metrics['by_category'])
                    df_cat['category_lbl'] = df_cat['category'].apply(lambda x: tr_category(x, lang))
                    fig = px.bar(df_cat, x='cnt', y='category_lbl', orientation='h',
                                 text='cnt', color='cnt', color_continuous_scale='Teal',
                                 labels={'cnt': T('chart_loc_y'), 'category_lbl': ''})
                    fig.update_traces(textposition='outside', cliponaxis=False)
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                        font_color='#0f172a', showlegend=False, coloraxis_showscale=False,
                        margin=dict(l=0, r=24, t=10, b=0), height=280,
                        xaxis=dict(title=T('chart_cat_x'), gridcolor='#e2e8f0'),
                        yaxis=dict(title='', gridcolor='#e2e8f0')
                    )
                    st.plotly_chart(fig, width="stretch")
                    with st.expander(T("chart_data_tbl"), expanded=False):
                        st.table(df_cat[['category_lbl', 'cnt']].rename(columns={'category_lbl': T('all_cat_lbl').rstrip(':'), 'cnt': T('chart_cat_x')}).set_index(T('all_cat_lbl').rstrip(':')))

        with c2:
            with st.container(border=True):
                render_section_header(T("chart_sev_hdr"))
                st.caption(T("chart_sev_cap"))
                if metrics['by_severity']:
                    df_sev = pd.DataFrame(metrics['by_severity'])
                    colors = [SEV_COLOR.get(s, '#475569') for s in df_sev['severity']]
                    labels_with_ico = [f"{SEV_ICON.get(s, '')} {tr_severity(s, lang)}" for s in df_sev['severity']]
                    fig2 = go.Figure(go.Pie(
                        labels=labels_with_ico, values=df_sev['cnt'],
                        hole=0.55, marker_colors=colors,
                        textinfo='label+percent+value', textfont_size=12,
                    ))
                    fig2.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', font_color='#0f172a',
                        margin=dict(l=0, r=0, t=10, b=0), height=280,
                        showlegend=True,
                        legend=dict(font=dict(color='#0f172a'), bgcolor='rgba(0,0,0,0)')
                    )
                    st.plotly_chart(fig2, width="stretch")
                    with st.expander(T("chart_data_tbl"), expanded=False):
                        st.table(pd.DataFrame({T('all_sev_lbl'): labels_with_ico, T('chart_loc_y'): df_sev['cnt']}).set_index(T('all_sev_lbl')))

        st.markdown(f"## {T('dash_sec2')}")
        # Charts row 2
        c3, c4 = st.columns(2)

        with c3:
            with st.container(border=True):
                render_section_header(T("chart_loc_hdr"))
                st.caption(T("chart_loc_cap"))
                if metrics['by_location']:
                    df_loc = pd.DataFrame(metrics['by_location'])
                    fig3 = px.bar(df_loc, x='location', y='cnt', text='cnt',
                                  color='cnt', color_continuous_scale='Blues',
                                  labels={'cnt': T('chart_loc_y'), 'location': ''})
                    fig3.update_traces(textposition='outside', cliponaxis=False)
                    fig3.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                        font_color='#0f172a', showlegend=False, coloraxis_showscale=False,
                        margin=dict(l=0, r=10, t=22, b=0), height=270,
                        xaxis=dict(title='', gridcolor='#e2e8f0', tickangle=-30),
                        yaxis=dict(title=T('chart_loc_y'), gridcolor='#e2e8f0')
                    )
                    st.plotly_chart(fig3, width="stretch")
                    with st.expander(T("chart_data_tbl"), expanded=False):
                        st.table(df_loc.rename(columns={'location': T('all_loc').rstrip(':'), 'cnt': T('chart_loc_y')}).set_index(T('all_loc').rstrip(':')))

        with c4:
            with st.container(border=True):
                render_section_header(T("chart_trend_hdr"))
                st.caption(T("chart_trend_cap"))
                if metrics['trend']:
                    df_trend = pd.DataFrame(metrics['trend'])
                    fig4 = go.Figure(go.Scatter(
                        x=df_trend['day'], y=df_trend['cnt'],
                        mode='lines+markers+text', text=df_trend['cnt'], textposition='top center',
                        fill='tozeroy',
                        line=dict(color='#0d9488', width=2.5),
                        fillcolor='rgba(13,148,136,0.10)',
                        marker=dict(size=7, color='#0f2942')
                    ))
                    fig4.update_traces(cliponaxis=False)
                    fig4.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                        font_color='#0f172a', showlegend=False,
                        margin=dict(l=0, r=18, t=24, b=0), height=270,
                        xaxis=dict(title=T('chart_trend_x'), gridcolor='#e2e8f0'),
                        yaxis=dict(title=T('chart_trend_y'), gridcolor='#e2e8f0')
                    )
                    st.plotly_chart(fig4, width="stretch")
                    with st.expander(T("chart_data_tbl"), expanded=False):
                        st.table(df_trend.rename(columns={'day': T('chart_trend_x'), 'cnt': T('chart_trend_y')}).set_index(T('chart_trend_x')))

        # Recurrence callout
        if metrics['recurrences'] > 0:
            st.markdown(f"""
            <div class="recurrence-warning">
              <h4>{esc(T('rec_callout_hdr', n=metrics['recurrences']))}</h4>
              <p style="color:#1f2937;margin:0;font-size:0.9rem;">{T('rec_callout_body')}</p>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SUBMIT COMPLAINT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Submit Grievance":
    page_header(T("sub_title"), T("sub_sub"))
    st.markdown(f'<div class="alert-warn" style="margin-bottom:0.85rem;font-size:0.88rem;">{T("emergency_notice")}</div>', unsafe_allow_html=True)

    st.session_state.setdefault("intake_title_val", "")
    st.session_state.setdefault("intake_desc_val", "")
    st.session_state.setdefault("intake_state_val", "")
    st.session_state.setdefault("intake_district_val", "")
    st.session_state.setdefault("intake_locality_val", "")
    st.session_state.setdefault("intake_pin_val", "")
    st.session_state.setdefault("intake_landmark_val", "")
    st.session_state.setdefault("intake_cat_val", "__AUTO__")
    st.session_state.setdefault("intake_sev_val", SEVERITIES[1])

    with st.container(border=True):
        req_legend = "* अनिवार्य फ़ील्ड को दर्शाता है।" if lang == "hi" else "* indicates a required field."
        st.caption(req_legend)
        c_name_col, c_contact_col = st.columns(2)
        with c_name_col:
            reporter_name = st.text_input(
                "आपका नाम (वैकल्पिक)" if lang == "hi" else "Your Name (Optional)",
                placeholder="उदा., अनन्या शर्मा" if lang == "hi" else "e.g., Ananya Sharma",
                key=f"intake_rname_{lang}",
            )
        with c_contact_col:
            reporter_contact = st.text_input(
                "ईमेल या फ़ोन (वैकल्पिक — केवल अपडेट हेतु)" if lang == "hi" else "Email or Phone (Optional — for status updates only)",
                placeholder="उदा., name@example.com या 98XXXXXXXX" if lang == "hi" else "e.g., name@example.com or 98XXXXXXXX",
                key=f"intake_rcontact_{lang}",
            )
        st.markdown(T("sub_sec1"))
        title = st.text_input(
            T("sub_lbl_title"),
            value=st.session_state["intake_title_val"],
            placeholder=T("sub_ph_title"),
            help=T("sub_help_title"),
            key=f"intake_title_{lang}",
        )
        description = st.text_area(
            T("sub_lbl_desc"),
            value=st.session_state["intake_desc_val"],
            height=130,
            placeholder=T("sub_ph_desc"),
            help=T("sub_help_desc"),
            key=f"intake_desc_{lang}",
        )

        st.markdown("---")
        st.markdown(f"**{T('sub_sec2')}**")
        col1, col2 = st.columns(2)
        with col1:
            state_opts = [""] + routing.INDIA_STATES_UTS
            st_idx = state_opts.index(st.session_state["intake_state_val"]) if st.session_state["intake_state_val"] in state_opts else 0
            state_ut = st.selectbox(
                T("sub_lbl_state"),
                state_opts,
                index=st_idx,
                format_func=lambda x, _l=lang: ("— Select State / UT —" if _l == "en" else "— राज्य / केंद्र शासित प्रदेश चुनें —") if x == "" else x,
                key=f"intake_state_{lang}",
            )
            district = st.text_input(
                T("sub_lbl_district"),
                value=st.session_state["intake_district_val"],
                placeholder=T("sub_ph_district"),
                key=f"intake_district_{lang}",
            )
            locality = st.text_input(
                T("sub_lbl_locality"),
                value=st.session_state["intake_locality_val"],
                placeholder=T("sub_ph_locality"),
                key=f"intake_locality_{lang}",
            )
        with col2:
            pin_code = st.text_input(
                T("sub_lbl_pin"),
                value=st.session_state["intake_pin_val"],
                placeholder=T("sub_ph_pin"),
                key=f"intake_pin_{lang}",
            )
            cat_opts = ["__AUTO__"] + CATEGORIES
            cat_idx = cat_opts.index(st.session_state["intake_cat_val"]) if st.session_state["intake_cat_val"] in cat_opts else 0
            category_choice = st.selectbox(
                T("sub_lbl_cat"),
                cat_opts,
                index=cat_idx,
                format_func=lambda x, _l=lang: t("sub_auto_cat", _l) if x == "__AUTO__" else tr_category(x, _l),
                help=T("sub_help_cat"),
                key=f"intake_cat_{lang}",
            )
            sev_idx = SEVERITIES.index(st.session_state["intake_sev_val"]) if st.session_state["intake_sev_val"] in SEVERITIES else 1
            severity = st.selectbox(
                T("sub_lbl_sev"),
                SEVERITIES,
                index=sev_idx,
                format_func=lambda x, _l=lang: tr_severity(x, _l),
                help=T("sub_help_sev"),
                key=f"intake_sev_{lang}",
            )
        address_landmark = st.text_input(
            T("sub_lbl_landmark"),
            value=st.session_state["intake_landmark_val"],
            placeholder=T("sub_ph_landmark"),
            help=T("sub_help_landmark"),
            key=f"intake_landmark_{lang}",
        )
        attachment = st.file_uploader(
            T("sub_lbl_attach"),
            type=["png", "jpg", "jpeg", "pdf"],
            help=T("sub_help_attach"),
            key=f"intake_attach_{lang}",
        )

    st.markdown(f'<div class="alert-info" style="margin-bottom:0.65rem;font-size:0.86rem;">{T("sub_scope_note")}</div>', unsafe_allow_html=True)
    submitted = st.button(T("sub_btn"), key="submit_complaint_btn", width="stretch", type="primary")

    st.session_state["intake_title_val"] = title
    st.session_state["intake_desc_val"] = description
    st.session_state["intake_state_val"] = state_ut
    st.session_state["intake_district_val"] = district
    st.session_state["intake_locality_val"] = locality
    st.session_state["intake_pin_val"] = pin_code
    st.session_state["intake_landmark_val"] = address_landmark
    st.session_state["intake_cat_val"] = category_choice
    st.session_state["intake_sev_val"] = severity

    if submitted:
        # Validation
        errors = []
        if not title.strip():
            errors.append(T("err_title_req"))
        if len(title.strip()) < 5:
            errors.append(T("err_title_len"))
        if not description.strip():
            errors.append(T("err_desc_req"))
        if len(description.strip()) < 20:
            errors.append(T("err_desc_len"))
        if not state_ut.strip():
            errors.append(T("err_state_req"))
        if not district.strip():
            errors.append(T("err_district_req"))
        if not locality.strip():
            errors.append(T("err_locality_req"))
        if not routing.validate_pin_code(pin_code):
            errors.append(T("err_pin_invalid"))

        final_location = routing.format_india_location(
            state_ut.strip(),
            district.strip(),
            locality.strip(),
            pin_code=pin_code.strip(),
            address_landmark=address_landmark.strip(),
        )

        if errors:
            err_hdr = "कृपया निम्नलिखित त्रुटियाँ सुधारें:" if lang == "hi" else "Please fix the following before submitting:"
            st.error(f"**{err_hdr}**\n" + "\n".join(f"- {e}" for e in errors))
        else:
            recurrence_match = None
            related = []
            dup = db.find_duplicate_complaint(title.strip(), description.strip(), final_location)
            if dup:
                dup_code = dup.get("complaint_code") or f"GRV-{dup['id']:04d}"
                st.warning(T("dup_warn", code=dup_code, title=dup['title'], loc=dup['location']))
            else:
                with st.spinner(T("sub_spinner")):
                    user_cat = None if category_choice == "__AUTO__" else category_choice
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
                    route_res = routing.resolve_route(category, state_ut.strip(), district.strip())
                    assigned_dept = route_res["assigned_team"]
                    routing_status = route_res["routing_status"]
                    ai_summary = ai_result["summary"]
                    if attachment is not None:
                        ai_summary = f"{ai_summary} [Attachment: {attachment.name}]"

                    cid = db.insert_complaint(
                        title.strip(), description.strip(),
                        final_location, category, severity,
                        assigned_department=assigned_dept,
                        ai_summary=ai_summary,
                        ai_analysis=ai_result,
                        state_ut=state_ut.strip(),
                        district=district.strip(),
                        locality=locality.strip(),
                        pin_code=pin_code.strip() or None,
                        address_landmark=address_landmark.strip() or None,
                        routing_status=routing_status,
                    )
                    new_complaint = db.get_complaint(cid)

                code = new_complaint.get("complaint_code") or f"GRV-{cid:04d}"
                st.session_state["intake_title_val"] = ""
                st.session_state["intake_desc_val"] = ""
                st.session_state["intake_state_val"] = ""
                st.session_state["intake_district_val"] = ""
                st.session_state["intake_locality_val"] = ""
                st.session_state["intake_pin_val"] = ""
                st.session_state["intake_landmark_val"] = ""
                st.session_state["intake_cat_val"] = "__AUTO__"
                st.session_state["intake_sev_val"] = SEVERITIES[1]

                st.success(T("sub_success", code=code))
                route_msg = (
                    T("sub_routed_msg", team=esc(assigned_dept))
                    if route_res["matched"]
                    else T("sub_unassigned_msg")
                )
                st.markdown(f"""
                <div class="card" style="border-left:4px solid #1e3a5f;background:#faf9f6;">
                  <div class="section-header">{esc(T('sub_receipt_hdr'))}</div>
                  <div style="font-size:0.92rem;line-height:1.7;">
                    <strong>{esc(T('sub_ref_lbl'))}:</strong> <code>{esc(code)}</code><br>
                    <strong>{esc(T('all_cat_lbl'))}</strong> {esc(tr_category(category, lang))}{' (' + esc(T('ai_suggest_badge')) + ')' if user_cat is None else ''}<br>
                    <strong>{esc(T('all_loc'))}</strong> {esc(final_location)}<br>
                    <strong>{esc(T('all_st_lbl'))}:</strong> {status_badge('Open')}<br>
                    <strong>{esc(T('all_dept'))}</strong> {route_msg}
                  </div>
                </div>
                """, unsafe_allow_html=True)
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

                cat_txt = T("rec_cat_match") if recurrence_match['category_match'] else T("rec_cat_diff")
                loc_map = {
                    "exact": T("rec_loc_exact", loc=incident['location']),
                    "partial": T("rec_loc_partial", loc=incident['location']),
                    "none": T("rec_loc_none"),
                }
                loc_txt = loc_map.get(recurrence_match['location_match'], "")
                kw_txt = ", ".join(recurrence_match['shared_keywords']) if recurrence_match['shared_keywords'] else T("rec_kw_fallback")

                st.markdown(f"""
                <div class="recurrence-warning">
                  <h4>{esc(T('rec_alert_hdr', pct=int(score*100)))}</h4>
                  <p style="color:#1f2937;margin:6px 0 0 0;font-size:0.95rem;line-height:1.6;">
                    {T('rec_alert_body', iid=incident['id'], ititle=esc(incident['title']), prev=esc(prev_action))}
                  </p>
                </div>
                """, unsafe_allow_html=True)

                st.markdown(f"""
                <div class="alert-info">
                  <strong>{esc(T('rec_why_hdr'))}</strong><br>
                  • {esc(cat_txt)} &nbsp;|&nbsp; {esc(loc_txt)}<br>
                  • <strong>{'समानता स्कोर:' if lang == 'hi' else 'Similarity Score:'}</strong> {int(score*100)}% &nbsp;|&nbsp; <strong>{'साझा शब्द:' if lang == 'hi' else 'Shared terms:'}</strong> <code>{esc(kw_txt)}</code>
                </div>
                """, unsafe_allow_html=True)

                if history:
                    st.markdown(f"**{T('rec_prev_hdr')}**")
                    for h in history:
                        fix_notes_html = f"<div style='color:#4b5563;font-size:0.84rem;margin-top:6px;'><strong>{esc(T('rec_fix_notes'))}</strong> {esc(h['fix_notes'])}</div>" if h.get('fix_notes') else ""
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.8rem;color:#4b5563">
                            <strong>{esc(T('rec_handled_by'))}</strong> {esc(h['resolved_by'])} &nbsp;·&nbsp; <strong>{esc(T('rec_res_date'))}</strong> {esc(h['resolved_at'][:10])}
                          </div>
                          <div style="margin-top:6px;color:#111827"><strong>{esc(T('rec_action_lbl'))}</strong> {esc(h['action_taken'])}</div>
                          {fix_notes_html}
                        </div>
                        """, unsafe_allow_html=True)

                st.markdown(f"**{T('rec_tl_hdr')}**")
                render_incident_timeline(incident['id'])

                # Follow-up investigation hypotheses
                followups = sim.suggest_followup_investigations(category, prev_action)
                st.markdown(f"**{T('rec_next_hdr')}**")
                st.markdown(f"""
                <div class="alert-warn" style="font-size:0.88rem;">
                  {esc(T('rec_next_intro'))}
                  <ul style="margin:6px 0 0 18px;">
                    {''.join(f'<li>{esc(item)}</li>' for item in followups)}
                  </ul>
                </div>
                """, unsafe_allow_html=True)

            if related:
                if st.session_state["demo_mode"] or st.session_state["staff_authenticated"]:
                    st.markdown(f"**{T('rel_hdr', n=len(related))}**")
                    for r in related[:3]:
                        c = r['complaint']
                        st.markdown(f"""
                        <div class="card card-{c['severity'].lower()}">
                          <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="font-weight:600">#{c['id']}: {esc(c['title'])}</span>
                            {severity_badge(c['severity'])}
                          </div>
                          <div style="color:#4b5563;font-size:0.82rem;margin-top:4px;">
                            📍 {esc(c['location'])} · {esc(T('rel_match'))}: <strong style="color:#1e3a5f">{int(r['score']*100)}%</strong> · {esc(r['reason'])}
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    rel_note = (
                        f"🔗 प्रणाली में {len(related)} संभावित संबंधित रिपोर्ट मिली हैं जिन्हें कर्मचारी समीक्षा के लिए चिह्नित किया गया है।"
                        if lang == "hi"
                        else f"🔗 {len(related)} potentially related report(s) were detected and flagged for internal staff review."
                    )
                    st.markdown(f'<div class="alert-info">{esc(rel_note)}</div>', unsafe_allow_html=True)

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
                          {T('rel_cluster_msg', cnt=cnt, iid=inc_id, ititle=esc(top_cl['incident']['title']), pct=int(top_cl['score']*100), reason=esc(top_cl['reason']))}
                        </div>
                        """, unsafe_allow_html=True)
                        if top_cl['score'] >= 0.50:
                            db.link_complaint_to_incident(cid, inc_id, top_cl['score'], top_cl['reason'])
                            st.caption(T("rel_auto_linked", inc_id=inc_id))
                elif related:
                    top = related[0]
                    if top['complaint'].get('incident_id') and top['score'] >= 0.5:
                        inc_id = top['complaint']['incident_id']
                        db.link_complaint_to_incident(cid, inc_id, top['score'], top['reason'])
                        st.markdown(f'<div class="alert-info">{T("rel_linked_sim", inc_id=inc_id, pct=int(top["score"]*100))}</div>', unsafe_allow_html=True)
            elif not recurrence_match and not dup:
                st.markdown(f'<div class="alert-info">{esc(T("no_rel_msg"))}</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ALL COMPLAINTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Track Complaint":
    page_header(T("all_title"), T("all_sub"))
    can_view_details = st.session_state["demo_mode"] or st.session_state["staff_authenticated"]

    # Public Reference Number Lookup (safe, non-PII status summary)
    with st.container(border=True):
        render_section_header(T('ref_lookup_hdr'))
        rc1, rc2 = st.columns([3, 1])
        with rc1:
            ref_query = st.text_input(
                T("ref_input_lbl"),
                placeholder="उदाहरण: GRV-2026-00124 या GRV-0001" if lang == "hi" else "Example: GRV-2026-00124",
                key="ref_lookup_input",
            )
        with rc2:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            track_lbl = "स्थिति ट्रैक करें" if lang == "hi" else "Track Status"
            ref_btn = st.button(track_lbl, key="ref_lookup_btn", type="primary", width="stretch")
        if ref_btn and ref_query.strip():
            raw_code = ref_query.strip().upper()
            found = db.get_complaint_by_code(raw_code)
            if not found and raw_code.count("-") == 2:
                # Support GRV-YYYY-NNNN -> GRV-NNNN lookup cleanly
                parts = raw_code.split("-")
                if parts[0] == "GRV" and parts[2].isdigit():
                    found = db.get_complaint_by_code(f"GRV-{int(parts[2]):04d}")
            if not found:
                st.warning(T("ref_not_found"))
            else:
                f_team = found.get("assigned_department") or "Unassigned"
                f_team_disp = T("unassigned_lbl") if f_team == "Unassigned" else f_team
                f_area = ", ".join(p for p in [found.get("district"), found.get("state_ut")] if p) or found.get("location", "—")
                st.markdown(f"""
                <div class="card" style="margin-top:0.5rem;border-left:4px solid #0d9488;">
                  <strong>{esc(found['complaint_code'])}</strong> &nbsp;·&nbsp; {status_badge(found['status'])}<br>
                  <span style="font-size:0.88rem;color:#475569;">
                    🏷 {esc(tr_category(found['category'], lang))} &nbsp;|&nbsp;
                    📍 {esc(f_area)} &nbsp;|&nbsp;
                    🏢 <strong>{esc(T('all_dept'))}</strong> {esc(f_team_disp)}
                  </span>
                </div>
                """, unsafe_allow_html=True)
                render_tracking_pipeline(found, lang)

    if not can_view_details:
        st.markdown(f'<div class="alert-info" style="margin-top:0.85rem;">{T("staff_locked_msg")}</div>', unsafe_allow_html=True)
    else:
        # Admin Routing Rules Manager
        with st.expander(T("route_mgr_hdr"), expanded=False):
            st.markdown(f'<div style="font-size:0.86rem;color:#44403c;margin-bottom:0.75rem;">{T("route_mgr_desc")}</div>', unsafe_allow_html=True)
            rr1, rr2, rr3, rr4 = st.columns([1.4, 1.5, 1.3, 1.6])
            with rr1:
                r_cat = st.selectbox(
                    T("route_cat_lbl"),
                    ["*"] + CATEGORIES,
                    format_func=lambda x, _l=lang: t("route_all_opt", _l) if x == "*" else tr_category(x, _l),
                    key="rr_cat",
                )
            with rr2:
                r_state = st.selectbox(
                    T("route_state_lbl"),
                    ["*"] + routing.INDIA_STATES_UTS,
                    format_func=lambda x, _l=lang: t("route_all_opt", _l) if x == "*" else x,
                    key="rr_state",
                )
            with rr3:
                r_dist = st.text_input(T("route_dist_lbl"), value="*", key="rr_dist")
            with rr4:
                r_team = st.text_input(T("route_team_lbl"), placeholder="e.g., District Water Works / IT Cell", key="rr_team")
            if st.button(T("route_add_btn"), key="rr_add_btn"):
                if not r_team.strip():
                    st.error("Assigned team is required." if lang == "en" else "दल / विभाग का नाम अनिवार्य है।")
                else:
                    db.add_routing_rule(r_cat, r_state, r_dist.strip() or "*", r_team.strip())
                    st.success("Routing rule saved!" if lang == "en" else "रूटिंग नियम सहेजा गया!")
                    st.rerun()

            existing_rules = db.get_routing_rules(active_only=False)
            if not existing_rules:
                st.info(T("route_empty"))
            else:
                for rule in existing_rules:
                    rc_a, rc_b, rc_c = st.columns([4, 1, 1])
                    with rc_a:
                        st_lbl = "✅" if rule["active"] else "⏸"
                        cat_d = T("route_all_opt") if rule["category"] == "*" else tr_category(rule["category"], lang)
                        st_d = T("route_all_opt") if rule["state_ut"] == "*" else rule["state_ut"]
                        dist_d = T("route_all_opt") if rule["district"] == "*" else rule["district"]
                        st.markdown(f"{st_lbl} **{esc(cat_d)}** · {esc(st_d)} / {esc(dist_d)} → **{esc(rule['assigned_team'])}**")
                    with rc_b:
                        tgl_lbl = ("Disable" if rule["active"] else "Enable") if lang == "en" else ("रोकें" if rule["active"] else "सक्रिय करें")
                        if st.button(tgl_lbl, key=f"rr_tgl_{rule['id']}"):
                            db.toggle_routing_rule(rule["id"], not bool(rule["active"]))
                            st.rerun()
                    with rc_c:
                        if st.button(T("route_del_btn"), key=f"rr_del_{rule['id']}"):
                            db.delete_routing_rule(rule["id"])
                            st.rerun()

        # Filters (Search, State/UT, District, Category, Team, Severity, Status)
        st.session_state.setdefault("all_search_val", "")
        st.session_state.setdefault("all_status_val", "All")
        st.session_state.setdefault("all_cat_val", "All")
        st.session_state.setdefault("all_state_val", "All")
        st.session_state.setdefault("all_district_val", "")
        st.session_state.setdefault("all_team_val", "All")
        st.session_state.setdefault("all_sev_val", "All")

        fc1, fc2, fc3, fc4 = st.columns([2.4, 1.5, 1.5, 1.5])
        with fc1:
            search = st.text_input(
                T("all_search"),
                value=st.session_state["all_search_val"],
                placeholder=T("all_search_ph"),
                key=f"all_search_{lang}",
            )
        with fc2:
            st_opts = ["All", "Open", "In Progress", "Resolved", "Closed"]
            st_idx = st_opts.index(st.session_state["all_status_val"]) if st.session_state["all_status_val"] in st_opts else 0
            status_filter = st.selectbox(
                T("all_filter_status"),
                st_opts,
                index=st_idx,
                format_func=lambda x, _l=lang: tr_status(x, _l),
                key=f"all_status_{lang}",
            )
        with fc3:
            c_opts = ["All"] + CATEGORIES
            c_idx = c_opts.index(st.session_state["all_cat_val"]) if st.session_state["all_cat_val"] in c_opts else 0
            cat_filter = st.selectbox(
                T("all_filter_cat"),
                c_opts,
                index=c_idx,
                format_func=lambda x, _l=lang: tr_category(x, _l),
                key=f"all_cat_{lang}",
            )
        with fc4:
            sev_opts = ["All"] + SEVERITIES
            sev_idx = sev_opts.index(st.session_state["all_sev_val"]) if st.session_state["all_sev_val"] in sev_opts else 0
            sev_filter = st.selectbox(
                T("all_filter_sev"),
                sev_opts,
                index=sev_idx,
                format_func=lambda x, _l=lang: tr_category("All", _l) if x == "All" else tr_severity(x, _l),
                key=f"all_sev_{lang}",
            )

        fc5, fc6, fc7 = st.columns([2, 2, 2])
        with fc5:
            state_opts = ["All"] + routing.INDIA_STATES_UTS
            s_idx = state_opts.index(st.session_state["all_state_val"]) if st.session_state["all_state_val"] in state_opts else 0
            state_filter = st.selectbox(
                T("all_filter_state"),
                state_opts,
                index=s_idx,
                format_func=lambda x, _l=lang: tr_category("All", _l) if x == "All" else x,
                key=f"all_state_{lang}",
            )
        with fc6:
            district_filter = st.text_input(
                T("all_filter_district"),
                value=st.session_state["all_district_val"],
                placeholder="e.g., Indore" if lang == "en" else "उदा., इंदौर",
                key=f"all_district_{lang}",
            )
        with fc7:
            existing_teams = db.get_distinct_assigned_teams()
            team_opts = ["All", "Unassigned"] + existing_teams
            t_idx = team_opts.index(st.session_state["all_team_val"]) if st.session_state["all_team_val"] in team_opts else 0
            team_filter = st.selectbox(
                T("all_filter_team"),
                team_opts,
                index=t_idx,
                format_func=lambda x, _l=lang: tr_category("All", _l) if x == "All" else (t("unassigned_lbl", _l) if x == "Unassigned" else x),
                key=f"all_team_{lang}",
            )

        st.session_state["all_search_val"] = search
        st.session_state["all_status_val"] = status_filter
        st.session_state["all_cat_val"] = cat_filter
        st.session_state["all_sev_val"] = sev_filter
        st.session_state["all_state_val"] = state_filter
        st.session_state["all_district_val"] = district_filter
        st.session_state["all_team_val"] = team_filter

        complaints = db.get_all_complaints(
            status_filter=status_filter,
            category_filter=cat_filter,
            search_query=search if search else None,
            state_filter=state_filter,
            district_filter=district_filter if district_filter.strip() else None,
            team_filter=team_filter,
            severity_filter=sev_filter,
        )

        st.markdown(f"<div style='color:#374151;font-size:0.88rem;margin-bottom:0.9rem'>{T('all_showing', n=len(complaints))}</div>", unsafe_allow_html=True)

        if not complaints:
            st.info(T("all_empty"))
        else:
            page_size = 15
            total_pages = max(1, (len(complaints) + page_size - 1) // page_size)
            st.session_state.setdefault("all_page_num", 1)
            cur_page = min(max(1, st.session_state["all_page_num"]), total_pages)
            st.session_state["all_page_num"] = cur_page
            start_idx = (cur_page - 1) * page_size
            page_complaints = complaints[start_idx:start_idx + page_size]

            if total_pages > 1:
                pg_l, pg_m, pg_r = st.columns([1, 2, 1])
                with pg_l:
                    prev_lbl = "◀ पिछला पृष्ठ" if lang == "hi" else "◀ Previous"
                    if st.button(prev_lbl, key="all_pg_prev", disabled=(cur_page <= 1), width="stretch"):
                        st.session_state["all_page_num"] = cur_page - 1
                        st.rerun()
                with pg_m:
                    pg_txt = (
                        f"पृष्ठ {cur_page} / {total_pages} ({start_idx + 1}–{min(start_idx + page_size, len(complaints))} / {len(complaints)})"
                        if lang == "hi"
                        else f"Page {cur_page} of {total_pages} (Showing {start_idx + 1}–{min(start_idx + page_size, len(complaints))} of {len(complaints)})"
                    )
                    st.markdown(f"<div style='text-align:center;padding-top:6px;font-size:0.86rem;color:#44403c;'>{esc(pg_txt)}</div>", unsafe_allow_html=True)
                with pg_r:
                    next_lbl = "अगला पृष्ठ ▶" if lang == "hi" else "Next ▶"
                    if st.button(next_lbl, key="all_pg_next", disabled=(cur_page >= total_pages), width="stretch"):
                        st.session_state["all_page_num"] = cur_page + 1
                        st.rerun()

            audit_map = db.get_all_audit_logs_map()
            for c in page_complaints:
                code = c.get('complaint_code') or f"GRV-{c['id']:04d}"
                dept = c.get('assigned_department') or "Unassigned"
                dept_disp = T("unassigned_lbl") if dept == "Unassigned" else dept
                cluster_txt = T("all_cluster_fmt", id=c['incident_id'], title=c['incident_title']) if c.get('incident_id') else T("all_unassigned")
                sev_ico = SEV_ICON.get(c['severity'], "•")
                st_ico = STATUS_ICON.get(c['status'], "•")
                sev_disp = tr_severity(c['severity'], lang)
                st_disp = tr_status(c['status'], lang)
                with st.expander(f"{code} — {c['title']}  |  {c['location']}  |  {T('all_sev_lbl')}: {sev_ico} {sev_disp}  |  {T('all_st_lbl')}: {st_ico} {st_disp}"):
                    col_a, col_b = st.columns([3, 1.3])
                    with col_a:
                        if c.get('ai_summary'):
                            st.markdown(f"**{T('all_ai_sum')}** {c['ai_summary']} *({T('ai_suggest_badge')})*")
                        st.markdown(f"**{T('all_desc')}** {c['description']}")
                        st.markdown(f"📍 **{T('all_loc')}** {c['location']}  |  🏷 **{T('all_cat_lbl')}** {tr_category(c['category'], lang)}  |  🏢 **{T('all_dept')}** {dept_disp}")
                        st.markdown(f"🔗 **{T('all_cluster')}** {cluster_txt}")

                        audit_rows = audit_map.get(c['id'], [])
                        if audit_rows:
                            with st.expander(T("audit_hdr")):
                                for a in audit_rows:
                                    st.caption(f"{a['changed_at'][:16].replace('T', ' ')} · **{a['changed_by']}** · {a['action_type']}: `{a['old_value'] or '—'}` → `{a['new_value']}`" + (f" ({a['note']})" if a.get('note') else ""))
                    with col_b:
                        st.markdown(
                            f"<div style='margin-bottom:6px;'><strong>{esc(T('all_sev_lbl'))}:</strong> {severity_badge(c['severity'])}<br>"
                            f"<strong>{esc(T('all_st_lbl'))}:</strong> {status_badge(c['status'])}</div>",
                            unsafe_allow_html=True
                        )
                        st.caption(T("all_meta", code=code, date=c['created_at'][:10]))

                        new_status = st.selectbox(
                            T("all_upd_status"),
                            ["Open", "In Progress", "Resolved", "Closed"],
                            index=["Open", "In Progress", "Resolved", "Closed"].index(c['status']),
                            format_func=lambda x, _l=lang: tr_status(x, _l),
                            key=f"status_{c['id']}"
                        )
                        new_cat = st.selectbox(
                            T("all_upd_cat"),
                            CATEGORIES,
                            index=CATEGORIES.index(c['category']) if c['category'] in CATEGORIES else 0,
                            format_func=lambda x, _l=lang: tr_category(x, _l),
                            key=f"cat_{c['id']}"
                        )
                        new_dept = st.text_input(
                            T("all_upd_dept"),
                            value=dept,
                            key=f"dept_{c['id']}"
                        )
                        staff_note = st.text_input(
                            T("all_upd_note"),
                            value="",
                            key=f"note_{c['id']}"
                        )
                        if st.button(T("all_save"), key=f"save_{c['id']}"):
                            actor = "Demo Reviewer" if st.session_state["demo_mode"] else "Authorized Staff"
                            db.update_complaint_status(c['id'], new_status, changed_by=actor, note=staff_note.strip())
                            if new_cat != c['category']:
                                db.update_complaint_category(c['id'], new_cat, changed_by=actor, note=staff_note.strip())
                            if new_dept.strip() != dept:
                                db.update_complaint_department(c['id'], new_dept.strip() or "Unassigned", changed_by=actor, note=staff_note.strip())
                            st.success(T("all_saved"))
                            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: INCIDENTS & CLUSTERS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Analytics" and ana_tab == "incidents":
    page_header(T("inc_title"), T("inc_sub"))
    if not (st.session_state["demo_mode"] or st.session_state["staff_authenticated"]):
        st.markdown(f'<div class="alert-info">{T("staff_locked_msg")}</div>', unsafe_allow_html=True)
        st.stop()
    st.caption(T("inc_guide"))

    # Configurable similarity threshold + unlinked cluster scanner
    ctrl_col1, ctrl_col2 = st.columns([2, 1])
    with ctrl_col1:
        threshold = st.slider(
            T("inc_slider"),
            min_value=0.20,
            max_value=0.85,
            value=float(st.session_state["similarity_threshold"]),
            step=0.05,
            key="inc_threshold",
        )
        st.session_state["similarity_threshold"] = threshold
    with ctrl_col2:
        unlinked = db.get_unlinked_complaints()
        st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
        scan_clicked = st.button(T("inc_scan", n=len(unlinked)), width="stretch")

    if scan_clicked:
        candidates = cl.cluster_unlinked_complaints(unlinked, threshold=threshold)
        st.session_state["candidate_clusters"] = candidates
        if not candidates:
            st.info(T("inc_no_cand"))

    if st.session_state.get("candidate_clusters"):
        st.markdown(f"### {T('inc_cand_hdr')}")
        for idx, cand in enumerate(st.session_state["candidate_clusters"]):
            cand_lbl = (
                f"संभावित समूह: {cand['suggested_title']} ({len(cand['complaints'])} शिकायतें · {int(cand['avg_similarity']*100)}% औसत मिलान)"
                if lang == "hi"
                else f"Candidate: {cand['suggested_title']} ({len(cand['complaints'])} complaints · {int(cand['avg_similarity']*100)}% avg match)"
            )
            with st.expander(cand_lbl, expanded=True):
                st.caption(f"{'मिलान संकेत:' if lang == 'hi' else 'Match signal:'} {cand['reason']}")
                for uc in cand["complaints"]:
                    st.markdown(f"- **#{uc['id']}** [{tr_severity(uc['severity'], lang)}] {uc['title']} — *{uc['location']}*")
                if st.button(T("inc_create_cand"), key=f"create_cand_{idx}"):
                    new_iid = db.create_incident(cand["suggested_title"], cand["category"], cand["location"])
                    db.confirm_incident_cluster(new_iid)
                    for uc in cand["complaints"]:
                        db.link_complaint_to_incident(uc["id"], new_iid, cand["avg_similarity"], cand["reason"])
                    st.session_state["candidate_clusters"] = []
                    st.success(f"घटना #{new_iid} बनाई और पुष्ट की गई!" if lang == "hi" else f"Created & confirmed Incident #{new_iid}!")
                    st.rerun()

    incidents = db.get_all_incidents()

    if not incidents:
        st.info("अभी कोई घटना समूह नहीं है। शिकायत दर्ज करें या साइडबार से डेमो डेटासेट लोड करें।" if lang == "hi" else "No incidents yet. Submit complaints or load the demo dataset — the system will auto-detect clusters.")
    else:
        # Cluster Dashboard Summary Table
        render_section_header(T("inc_overview"))
        table_rows = []
        for inc in incidents:
            rec_txt = (
                f"🔁 {'हाँ' if lang == 'hi' else 'Yes'} ({inc.get('recurrence_count', 1)}x)"
                if inc['status'] == 'Recurrence' or inc.get('recurrence_count', 0) > 0
                else ("नहीं" if lang == "hi" else "No")
            )
            conf_txt = (
                ("✅ पुष्ट" if lang == "hi" else "✅ Confirmed")
                if inc.get("confirmed")
                else ("🕒 समीक्षा लंबित" if lang == "hi" else "🕒 Pending Review")
            )
            first_dt = (inc.get("first_reported") or inc.get("created_at") or "")[:10]
            last_dt = (inc.get("last_reported") or inc.get("updated_at") or "")[:10]
            table_rows.append({
                "घटना" if lang == "hi" else "Incident": f"#{inc['id']} {inc['title']}",
                "श्रेणी" if lang == "hi" else "Category": tr_category(inc["category"], lang),
                "स्थान" if lang == "hi" else "Location": inc["location"],
                "शिकायतें" if lang == "hi" else "Complaints": inc["complaint_count"],
                "प्रथम रिपोर्ट" if lang == "hi" else "First Reported": first_dt,
                "अंतिम रिपोर्ट" if lang == "hi" else "Last Reported": last_dt,
                "स्थिति" if lang == "hi" else "Status": tr_status(inc["status"], lang),
                "पुनरावृत्ति" if lang == "hi" else "Recurrence": rec_txt,
                "प्रशासन समीक्षा" if lang == "hi" else "Admin Review": conf_txt,
            })
        st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

        # Status filter
        view_status = st.radio(
            T("inc_filter"),
            ["All", "Active", "Investigating", "Resolved", "Recurrence", "Reopened"],
            format_func=lambda x: tr_status(x, lang),
            horizontal=True,
            key="inc_status_filter",
        )
        if view_status != "All":
            incidents = [i for i in incidents if i['status'] == view_status]

        inc_cmap = db.get_all_incident_complaints_map()
        res_hmap = db.get_all_resolution_history_map()
        for incident in incidents:
            complaint_list = inc_cmap.get(incident['id'], [])
            resolution_history = res_hmap.get(incident['id'], [])

            status_ico = {
                "Active": "🔵",
                "Investigating": "🔎",
                "Resolved": "✅",
                "Recurrence": "🔁",
                "Reopened": "🔓",
            }.get(incident['status'], "⚫")
            conf_badge = (
                f'<span class="badge badge-resolved">{"✅ पुष्ट समूह" if lang == "hi" else "✅ Confirmed Cluster"}</span>'
                if incident.get('confirmed')
                else f'<span class="badge badge-medium">{"🕒 पुष्टि लंबित" if lang == "hi" else "🕒 Pending Confirmation"}</span>'
            )
            first_dt = (incident.get("first_reported") or incident.get("created_at") or "")[:10]
            last_dt = (incident.get("last_reported") or incident.get("updated_at") or "")[:10]

            inc_word = "घटना" if lang == "hi" else "Incident"
            cnt_word = "शिकायत(ें)" if lang == "hi" else "complaint(s)"
            with st.expander(f"{status_ico} {inc_word} #{incident['id']}: {incident['title']}  |  {incident['complaint_count']} {cnt_word}  |  {tr_status(incident['status'], lang)}"):
                top_col, conf_col = st.columns([3, 1])
                with top_col:
                    st.markdown(f"""
                    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:0.8rem;">
                      {status_badge(incident['status'])}
                      {conf_badge}
                      {severity_badge("High") if incident['status'] == 'Recurrence' else ''}
                      <span style="color:#4b5563;font-size:0.82rem">📍 {esc(incident['location'])}  ·  🏷 {esc(tr_category(incident['category'], lang))}  ·  🗓 {first_dt} → {last_dt}</span>
                    </div>
                    """, unsafe_allow_html=True)
                with conf_col:
                    if not incident.get("confirmed"):
                        if st.button(T("inc_confirm"), key=f"confirm_cl_{incident['id']}", width="stretch"):
                            db.confirm_incident_cluster(incident['id'])
                            st.success("समूह की पुष्टि हो गई!" if lang == "hi" else "Cluster confirmed!")
                            st.rerun()
                    if incident['status'] in ('Active', 'Reopened'):
                        if st.button(T("inc_investigate"), key=f"inv_cl_{incident['id']}", width="stretch"):
                            db.mark_incident_investigating(incident['id'])
                            st.success("जाँचाधीन चिह्नित किया गया!" if lang == "hi" else "Marked as Investigating!")
                            st.rerun()
                    if incident['status'] in ('Resolved', 'Recurrence'):
                        if st.button(T("inc_reopen"), key=f"reopen_cl_{incident['id']}", width="stretch"):
                            db.reopen_incident(incident['id'], reason="Reopened for further investigation")
                            st.warning("घटना समूह पुनः खोला गया!" if lang == "hi" else "Incident cluster reopened!")
                            st.rerun()

                # Recurrence banner
                if incident['status'] == 'Recurrence':
                    st.markdown(f"""
                    <div class="recurrence-warning">
                      <h4>{'🔁 यह घटना एक पुष्ट पुनरावृत्ति है' if lang == 'hi' else '🔁 This incident is a confirmed RECURRENCE'}</h4>
                      <p style="color:#1f2937;margin:4px 0 0 0;font-size:0.88rem;">
                        {'पहले सुलझाई गई घटना से मिलती-जुलती नई शिकायतें प्राप्त हुई हैं। पुनरावृत्ति संख्या:' if lang == 'hi' else 'New complaints matching a previously resolved incident have appeared. Recurrence count:'}
                        <strong>{incident.get('recurrence_count', 1)}</strong>
                      </p>
                    </div>
                    """, unsafe_allow_html=True)

                # Root cause
                st.markdown(f"### {T('inc_rci_hdr')}")
                hypotheses = sim.generate_root_cause_hypotheses(complaint_list)

                if hypotheses:
                    st.markdown(f"""
                    <div class="alert-warn">
                      {T('inc_uncert')}
                    </div>
                    """, unsafe_allow_html=True)

                    for i, h in enumerate(hypotheses):
                        rank = ["🥇", "🥈", "🥉"][i] if i < 3 else f"#{i+1}"
                        conf_color = CONF_COLOR.get(h['confidence_label'], '#94a3b8')
                        conf_disp = tr_confidence(h['confidence_label'], lang)
                        st.markdown(f"""
                        <div class="card" style="margin-bottom:0.6rem;">
                          <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                            <div style="font-weight:600;font-size:0.95rem;flex:1">{rank} {esc(h['hypothesis'])}</div>
                            <span class="badge" style="background:{conf_color}20;color:{conf_color};border:1px solid {conf_color}50;white-space:nowrap;">
                              {esc(conf_disp)} {'विश्वास' if lang == 'hi' else 'Confidence'}
                            </span>
                          </div>
                          {conf_bar_html(h['confidence'], h['confidence_label'])}
                          <div style="color:#4b5563;font-size:0.8rem;margin-top:4px;">
                            {'प्रमाण:' if lang == 'hi' else 'Evidence:'} {h['evidence_count']} {cnt_word} ·
                            {'मुख्य शब्द:' if lang == 'hi' else 'Keywords:'} <code style="color:#1d4ed8">{esc(', '.join(h['top_keywords']))}</code>
                          </div>
                        </div>
                        """, unsafe_allow_html=True)

                        if h['evidence_snippets']:
                            ev_lbl = f"परिकल्पना {i+1} के लिए प्रमाण अंश" if lang == "hi" else f"Evidence snippets for hypothesis {i+1}"
                            with st.expander(ev_lbl):
                                for snip in h['evidence_snippets']:
                                    st.markdown(f'<div class="alert-info" style="font-size:0.82rem">{esc(snip)}</div>', unsafe_allow_html=True)
                else:
                    st.info("परिकल्पनाएँ उत्पन्न करने के लिए इस घटना में शिकायतें जोड़ें।" if lang == "hi" else "Add complaints to this incident to generate hypotheses.")

                if st.button(T("inc_ai_btn"), key=f"ai_cluster_{incident['id']}"):
                    with st.spinner("एआई समूह विश्लेषण चल रहा है..." if lang == "hi" else "Running AI cluster analysis..."):
                        cluster_ai = ai.analyze_incident_cluster(incident, complaint_list, resolution_history)
                    st.session_state[f"cluster_ai_{incident['id']}"] = cluster_ai
                if st.session_state.get(f"cluster_ai_{incident['id']}"):
                    render_ai_analysis_card(st.session_state[f"cluster_ai_{incident['id']}"])

                # Linked complaints
                st.markdown(f"### {T('inc_linked_hdr', n=len(complaint_list))}")
                if complaint_list:
                    for c in complaint_list:
                        st.markdown(f"""
                        <div class="card card-{c['severity'].lower()}" style="margin-bottom:0.4rem;">
                          <div style="display:flex;justify-content:space-between;">
                            <span style="font-weight:600">#{c['id']}: {esc(c['title'])}</span>
                            {severity_badge(c['severity'])} {status_badge(c['status'])}
                          </div>
                          <div style="color:#374151;font-size:0.84rem;margin-top:4px;">{esc(c['description'][:120])}…</div>
                          <div style="color:#4b5563;font-size:0.78rem;margin-top:4px;">
                            {'समानता:' if lang == 'hi' else 'Similarity:'} <strong style="color:#1d4ed8">{int(c.get('similarity_score',0)*100)}%</strong> · {esc(c.get('link_reason','—'))}
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("अभी कोई शिकायत संबद्ध नहीं है।" if lang == "hi" else "No complaints linked yet.")

                # Resolution history & Visual Timeline
                if resolution_history or incident['status'] == 'Recurrence':
                    st.markdown(f"### {T('inc_tl_hdr')}")
                    render_incident_timeline(incident['id'])

                # Resolve form (for Active, Investigating, or Reopened incidents)
                if incident['status'] in ('Active', 'Investigating', 'Reopened'):
                    st.markdown(f"### {T('inc_resolve_hdr')}")
                    with st.form(f"resolve_{incident['id']}"):
                        action = st.text_area(
                            T("inc_action_lbl"),
                            placeholder=("उदा., राउटर बदला गया, MCB ठीक की गई, पाइप जोड़ सील किया गया…" if lang == "hi" else "e.g., Router restarted, MCB replaced, pipe joint sealed…"),
                        )
                        r_col1, r_col2, r_col3 = st.columns(3)
                        with r_col1:
                            resolver = st.text_input(
                                T("inc_dept_lbl"),
                                placeholder=("उदा., रखरखाव दल, आईटी विभाग" if lang == "hi" else "e.g., Maintenance Team, IT Department"),
                            )
                        with r_col2:
                            res_date = st.date_input(
                                T("inc_date_lbl"),
                                value=datetime.now(timezone.utc).date(),
                                key=f"res_date_{incident['id']}"
                            )
                        with r_col3:
                            fup_map_hi = {
                                "Monitoring": "निगरानी में",
                                "Scheduled Follow-up": "नियत अनुवर्ती जाँच",
                                "Verified Holding": "स्थायी रूप से सत्यापित",
                            }
                            followup_st = st.selectbox(
                                T("inc_fup_lbl"),
                                ["Monitoring", "Scheduled Follow-up", "Verified Holding"],
                                format_func=lambda x: fup_map_hi.get(x, x) if lang == "hi" else x,
                                key=f"fup_{incident['id']}"
                            )
                        fix_notes = st.text_area(
                            T("inc_notes_lbl"),
                            placeholder=("लिखें कि वास्तव में क्या ठीक किया गया और क्या अनिश्चितता शेष है…" if lang == "hi" else "Document what was repaired/replaced and any remaining uncertainty…"),
                            value=incident.get('root_cause') or ""
                        )
                        if st.form_submit_button(T("inc_mark_res")):
                            if not action.strip():
                                st.error("की गई कार्रवाई लिखना अनिवार्य है।" if lang == "hi" else "Action taken is required.")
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
                                st.success("घटना समाधान पूर्ण चिह्नित कर समाधान स्मृति में सहेजी गई!" if lang == "hi" else "Incident marked as resolved and saved to Resolution Memory!")
                                st.rerun()

                # For recurrence: prompt to create new resolution
                elif incident['status'] == 'Recurrence':
                    st.markdown(f"### {'🔁 नया समाधान दर्ज करें (पुनरावृत्ति)' if lang == 'hi' else '🔁 Record New Resolution (Recurrence)'}")
                    st.markdown(
                        f'<div class="alert-warn">{"⚠ यह पुनरावृत्ति है। पिछला सुधार स्थायी नहीं रहा। समाधान दर्ज करने से पहले गहन जाँच करें।" if lang == "hi" else "⚠ This is a recurrence. The previous fix did not hold. Consider a deeper investigation before resolving."}</div>',
                        unsafe_allow_html=True,
                    )
                    with st.form(f"reresolve_{incident['id']}"):
                        action2 = st.text_area(
                            "नई की गई कार्रवाई *" if lang == "hi" else "New action taken *",
                            placeholder=("इस बार कौन सा अलग स्थायी उपाय किया जा रहा है?" if lang == "hi" else "What different approach are you taking this time?"),
                        )
                        r2_col1, r2_col2 = st.columns(2)
                        with r2_col1:
                            resolver2 = st.text_input(
                                T("inc_dept_lbl"),
                                placeholder=("उदा., आईटी अवसंरचना दल" if lang == "hi" else "e.g., IT Infrastructure Team"),
                            )
                        with r2_col2:
                            res_date2 = st.date_input(
                                T("inc_date_lbl"),
                                value=datetime.now(timezone.utc).date(),
                                key=f"res_date2_{incident['id']}"
                            )
                        fix_notes2 = st.text_area(
                            "वास्तव में क्या ठीक किया गया (नोट्स) *" if lang == "hi" else "Notes about what was actually fixed *",
                            placeholder=("इस बार किस मूल समस्या का समाधान किया गया?" if lang == "hi" else "What underlying issue was addressed this time?"),
                        )
                        if st.form_submit_button("✅ नया समाधान दर्ज करें" if lang == "hi" else "✅ Record New Resolution"):
                            if not action2.strip():
                                st.error("की गई कार्रवाई लिखना अनिवार्य है।" if lang == "hi" else "Action taken is required.")
                            else:
                                db.resolve_incident(
                                    incident['id'],
                                    action2.strip(),
                                    resolver2.strip(),
                                    fix_notes2.strip(),
                                    resolved_at=res_date2,
                                    fix_notes=fix_notes2.strip(),
                                )
                                st.success("नया समाधान समाधान स्मृति में सहेजा गया!" if lang == "hi" else "New resolution recorded in Resolution Memory!")
                                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: RECURRENCE TRACKER
# ══════════════════════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════════════════════
# PAGE: INSIGHTS (Root-Cause Intelligence & Recurrence Tracker)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Analytics" and ana_tab == "insights":
    page_header(T("ins_title"), T("ins_sub"))
    if not (st.session_state["demo_mode"] or st.session_state["staff_authenticated"]):
        st.markdown(f'<div class="alert-info">{T("staff_locked_msg")}</div>', unsafe_allow_html=True)
        st.stop()
    st.session_state.setdefault("insights_view_val", "rci")
    insights_view = st.radio(
        T("ins_view_lbl"),
        ["rci", "rec"],
        index=0 if st.session_state["insights_view_val"] == "rci" else 1,
        format_func=lambda x, _l=lang: t("ins_tab_rci", _l) if x == "rci" else t("ins_tab_rec", _l),
        horizontal=True,
        key=f"insights_tab_{lang}",
        label_visibility="collapsed",
    )
    st.session_state["insights_view_val"] = insights_view
    st.markdown("---")

    if insights_view == "rec":
        page_header(
            T("ins_tab_rec"),
            ("सुलझाई गई घटनाओं की नई शिकायतों से तुलना करता है। पुनरावृत्ति संकेत का अर्थ है समान शिकायतें लौटी हैं—यह पुष्ट मूल कारण नहीं है।" if lang == "hi" else "Monitors resolved incidents against incoming complaints. A recurrence signal indicates similar complaints returned—not a confirmed root cause.")
        )

        st.markdown(f"""
        <div class="alert-info">
          {T('rec_info')}
        </div>
        """, unsafe_allow_html=True)

        all_incidents = db.get_all_incidents()
        memory_incidents = db.get_incidents_with_resolution_memory()
        reopened_incidents = [i for i in all_incidents if i['status'] == 'Reopened']
        recurrence_incidents = [i for i in all_incidents if i['status'] == 'Recurrence']
        resolved_with_history = [i for i in all_incidents if i['status'] == 'Resolved']

        if not memory_incidents and not reopened_incidents and not recurrence_incidents:
            st.markdown(f"""
            <div class="alert-info">
              {T('rec_no_hist')}
            </div>
            """, unsafe_allow_html=True)

        # Reopened Clusters panel
        if reopened_incidents:
            st.markdown(f"### {T('rec_reopened_hdr')}")
            for r_inc in reopened_incidents:
                r_hist = db.get_resolution_history(r_inc['id'])
                prev_res_txt = r_hist[0]['action_taken'] if r_hist else ("कोई पिछला समाधान दर्ज नहीं" if lang == "hi" else "No prior resolution recorded")
                st.markdown(f"""
                <div class="card" style="border-left:4px solid #ea580c;margin-bottom:0.6rem;">
                  <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span style="font-weight:700;color:#9a3412;">🔓 {'घटना' if lang == 'hi' else 'Incident'} #{r_inc['id']}: {esc(r_inc['title'])}</span>
                    {status_badge('Reopened')}
                  </div>
                  <div style="color:#4b5563;font-size:0.82rem;margin-top:4px;">
                    📍 {esc(r_inc['location'])} · 🏷 {esc(tr_category(r_inc['category'], lang))} · {'शिकायतें:' if lang == 'hi' else 'Complaints:'} {r_inc['complaint_count']} · {'पुनरावृत्तियाँ:' if lang == 'hi' else 'Recurrences:'} {r_inc.get('recurrence_count', 0)}
                  </div>
                  <div style="color:#111827;font-size:0.85rem;margin-top:6px;">
                    <strong>{'पिछला समाधान:' if lang == 'hi' else 'Previous Resolution:'}</strong> {esc(prev_res_txt)}
                  </div>
                </div>
                """, unsafe_allow_html=True)

        # Recurrences panel
        st.markdown(f"### {T('rec_active_hdr')}")
        if not recurrence_incidents:
            if memory_incidents:
                st.markdown(f'<div class="alert-success">{esc(T("rec_holding"))}</div>', unsafe_allow_html=True)
        else:
            res_hmap = db.get_all_resolution_history_map()
            inc_cmap = db.get_all_incident_complaints_map()
            for inc in recurrence_incidents:
                history = res_hmap.get(inc['id'], [])
                complaints = inc_cmap.get(inc['id'], [])

                original_candidates = [
                    i for i in resolved_with_history
                    if i['category'] == inc['category'] and
                       i['location'].split(' - ')[0] == inc['location'].split(' - ')[0]
                ]

                all_history = list(history)
                for cand in original_candidates:
                    if cand['id'] != inc['id']:
                        all_history += res_hmap.get(cand['id'], [])

                last_res_ts = all_history[0]['resolved_at'] if all_history else ""
                days_between = None
                if all_history and all_history[0].get('days_until_recurrence') is not None:
                    days_between = all_history[0]['days_until_recurrence']

                hdr_col, btn_col = st.columns([4, 1])
                with hdr_col:
                    days_badge = (
                        (f" · ⏱ समाधान के {days_between} दिन बाद" if lang == "hi" else f" · ⏱ {days_between} day(s) after resolution")
                        if days_between is not None else ""
                    )
                    st.markdown(f"""
                    <div class="recurrence-warning" style="margin-bottom:0.8rem;">
                      <h4 style="margin-bottom:4px;">⚠ {'घटना' if lang == 'hi' else 'Incident'} #{inc['id']}: {esc(inc['title'])}</h4>
                      <div style="color:#374151;font-size:0.84rem">
                        📍 {esc(inc['location'])} · 🏷 {esc(tr_category(inc['category'], lang))} · {'पुनरावृत्तियाँ:' if lang == 'hi' else 'Recurrences:'} <strong>{inc.get('recurrence_count', 1)}</strong>{days_badge}
                      </div>
                    </div>
                    """, unsafe_allow_html=True)
                with btn_col:
                    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
                    if st.button(T("inc_reopen"), key=f"rec_reopen_{inc['id']}", width="stretch"):
                        db.reopen_incident(inc['id'], reason="Reopened from Recurrence Dashboard")
                        st.warning(f"घटना #{inc['id']} पुनः खोली गई!" if lang == "hi" else f"Incident #{inc['id']} reopened!")
                        st.rerun()

                col_left, col_right = st.columns(2)
                with col_left:
                    new_after = [c for c in complaints if not last_res_ts or c['created_at'] >= last_res_ts] or complaints
                    st.markdown(f"**{'समाधान के बाद आई नई शिकायतें' if lang == 'hi' else 'New Complaints After Resolution'} ({len(new_after)})**")
                    for c in new_after[:4]:
                        st.markdown(f"""
                        <div class="card card-{c['severity'].lower()}" style="padding:0.7rem 1rem;margin-bottom:4px;">
                          <div style="font-weight:600;font-size:0.88rem">#{c['id']}: {esc(c['title'])}</div>
                          <div style="color:#4b5563;font-size:0.78rem">{esc(c['location'])} · {esc(c['created_at'][:10])}</div>
                        </div>
                        """, unsafe_allow_html=True)

                with col_right:
                    st.markdown(f"**{'पिछले समाधान (समाधान स्मृति)' if lang == 'hi' else 'Previous Resolutions (Resolution Memory)'}**")
                    if all_history:
                        for h in all_history:
                            recurred_ico = ("❌ विफल" if lang == "hi" else "❌ Failed") if h['recurred'] else "✅"
                            fix_notes_html = f"<div style='color:#4b5563;font-size:0.78rem;margin-top:4px;'>{'नोट्स:' if lang == 'hi' else 'Notes:'} {esc(h['fix_notes'])}</div>" if h.get('fix_notes') else ""
                            meta_line = (
                                f"{'समाधान के समय शिकायतें:' if lang == 'hi' else 'Complaints at resolution:'} {h.get('previous_complaint_count', 0)} · "
                                f"{'फ़ॉलो-अप:' if lang == 'hi' else 'Follow-up:'} {h.get('followup_status', 'Monitoring')}"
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
                              {f'<div style="color:#c2410c;font-size:0.78rem;margin-top:3px;">{"⚠ स्थायी नहीं रहा — संभवतः पिछली कार्रवाई केवल ऊपरी लक्षण पर थी" if lang == "hi" else "⚠ Did not hold — previous action may have treated symptom only"}</div>' if h['recurred'] else ''}
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.info("कोई पिछला समाधान इतिहास नहीं मिला।" if lang == "hi" else "No prior resolution history found.")

                # Visual Timeline
                tl_lbl = (
                    f"🗓 समाधान एवं पुनरावृत्ति समयरेखा देखें — घटना #{inc['id']}"
                    if lang == "hi"
                    else f"🗓 View Resolution & Recurrence Timeline — Incident #{inc['id']}"
                )
                with st.expander(tl_lbl):
                    render_incident_timeline(inc['id'])

                # Root cause hypotheses & suggested next investigations
                prev_action_txt = all_history[0]['action_taken'] if all_history else ""
                followups = sim.suggest_followup_investigations(inc['category'], prev_action_txt)
                st.markdown(f"**{T('rec_next_hdr')}**")
                if complaints:
                    hypotheses = sim.generate_root_cause_hypotheses(complaints)
                    if hypotheses:
                        top = hypotheses[0]
                        conf_color = CONF_COLOR.get(top['confidence_label'], '#94a3b8')
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.82rem;color:#4b5563;margin-bottom:4px;">{'शीर्ष संभावित मूल-कारण परिकल्पना:' if lang == 'hi' else 'Top probable root-cause hypothesis:'}</div>
                          <div style="font-weight:600;color:#111827">{esc(top['hypothesis'])}</div>
                          <div style="color:{conf_color};font-size:0.8rem;margin-top:4px;">
                            {esc(tr_confidence(top['confidence_label'], lang))} {'विश्वास' if lang == 'hi' else 'confidence'} ({int(top['confidence']*100)}%) ·
                            {'मुख्य शब्द:' if lang == 'hi' else 'Keywords:'} {esc(', '.join(top['top_keywords'][:5]))}
                          </div>
                          <div style="color:#374151;font-size:0.84rem;margin-top:8px;">
                            <strong>{'आगे अलग ढंग से जाँचें:' if lang == 'hi' else 'Investigate differently next:'}</strong>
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
        st.markdown(f"### {T('rec_ledger_hdr')}")
        memory_incidents = db.get_incidents_with_resolution_memory()
        if not memory_incidents:
            st.info("अभी तक कोई सुलझी हुई घटना नहीं है।" if lang == "hi" else "No resolved incidents yet.")
        else:
            for inc in memory_incidents:
                history = db.get_resolution_history(inc['id'])
                if not history:
                    continue
                any_failed = any(h['recurred'] for h in history)
                with st.expander(f"{'⚠' if any_failed else '✅'} {'घटना' if lang == 'hi' else 'Incident'} #{inc['id']}: {inc['title']}  |  {inc['location']}  |  {tr_status(inc['status'], lang)}"):
                    render_incident_timeline(inc['id'])


# ══════════════════════════════════════════════════════════════════════════════
    # PAGE: ROOT-CAUSE INTELLIGENCE
# ══════════════════════════════════════════════════════════════════════════════
    elif insights_view == "rci":
        page_header(
            T("ins_tab_rci"),
            ("डेटाबेस के प्रत्यक्ष प्रमाण और एआई द्वारा सुझाई गई मूल-कारण परिकल्पनाओं को अलग-अलग दिखाने वाला संरचित विश्लेषण।" if lang == "hi" else "Structured cluster analysis separating observed database evidence from AI-generated root-cause hypotheses and preventive recommendations.")
        )
        st.markdown(f"""
        <div class="alert-warn">
          {T('rci_warn')}
        </div>
        """, unsafe_allow_html=True)

        incidents = db.get_all_incidents()
        if not incidents:
            st.info("डेटाबेस में अभी कोई घटना समूह नहीं है। शिकायत दर्ज करें या साइडबार से डेमो डेटासेट लोड करें।" if lang == "hi" else "No incident clusters in the database yet. Submit complaints or load the demo dataset from the sidebar.")
        else:
            inc_map = {i['id']: i for i in incidents}
            sel_col, btn_col = st.columns([3, 1])
            with sel_col:
                selected_inc_id = st.selectbox(
                    T("rci_select"),
                    list(inc_map.keys()),
                    format_func=lambda iid: (
                        f"#{iid} — {inc_map[iid]['title']} ({inc_map[iid]['complaint_count']} {'शिकायतें' if lang == 'hi' else 'complaints'} · {tr_status(inc_map[iid]['status'], lang)})"
                    ),
                    key="rci_selected_inc",
                )
            selected_inc = inc_map[selected_inc_id]
            with btn_col:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                reanalyze = st.button(T("rci_refresh"), width="stretch")

            cache_key = f"rci_report_{selected_inc['id']}"
            complaints = db.get_incident_complaints(selected_inc["id"])
            res_history = db.get_resolution_history(selected_inc["id"])

            if reanalyze or cache_key not in st.session_state:
                with st.spinner("समूह प्रमाण का विश्लेषण और मूल-कारण रिपोर्ट तैयार की जा रही है..." if lang == "hi" else "Analyzing cluster evidence and generating Root-Cause Intelligence..."):
                    st.session_state[cache_key] = ai.generate_root_cause_intelligence(
                        selected_inc, complaints, res_history
                    )

            rci = st.session_state[cache_key]
            is_gemini = rci.get("source") == "gemini"
            src_txt = T("ai_active") if is_gemini else T("ai_fallback")
            src_badge = (
                f'<span class="badge badge-active">✨ {esc(src_txt)}</span>'
                if is_gemini else f'<span class="badge badge-inprogress">⚙️ {esc(src_txt)}</span>'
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
                📍 {esc(selected_inc['location'])} &nbsp;·&nbsp; 🏷 {esc(tr_category(selected_inc['category'], lang))} &nbsp;·&nbsp;
                📋 {len(complaints)} {'संबद्ध शिकायत(ें)' if lang == 'hi' else 'linked complaint(s)'}
              </div>
            </div>
            """, unsafe_allow_html=True)

            # 1. What is happening?
            st.markdown(f"### {T('rci_s1')}")
            st.markdown(f"""
            <div class="card">
              <div style="font-size:0.95rem;color:#111827;margin-bottom:8px;">
                <strong>{'समस्या का सारांश:' if lang == 'hi' else 'Problem Summary:'}</strong> {esc(rci['problem_summary'])}
              </div>
              <div style="font-size:0.88rem;color:#374151;margin-bottom:8px;">
                <strong>{'देखा गया पैटर्न:' if lang == 'hi' else 'Observed Pattern:'}</strong> {esc(rci['observed_pattern'])}
              </div>
              <div style="font-size:0.88rem;color:#991b1b;">
                <strong>{'समाधान न होने पर संभावित प्रभाव:' if lang == 'hi' else 'Potential Impact if Unresolved:'}</strong> {esc(rci['potential_impact'])}
              </div>
            </div>
            """, unsafe_allow_html=True)

            # 2. What evidence supports it?
            st.markdown(f"### {T('rci_s2')}")
            ev_items = "".join(f"<li>{esc(ev)}</li>" for ev in rci.get("supporting_evidence", []))
            st.markdown(f"""
            <div class="card">
              <ul style="margin:0 0 0 18px;color:#1f2937;font-size:0.88rem;line-height:1.6;">
                {ev_items}
              </ul>
            </div>
            """, unsafe_allow_html=True)
            if complaints:
                exp_lbl = (
                    f"डेटाबेस से {len(complaints)} मूल शिकायत(ें) देखें"
                    if lang == "hi"
                    else f"Inspect {len(complaints)} underlying complaint(s) from database"
                )
                with st.expander(exp_lbl):
                    for c in complaints:
                        st.markdown(f"- **#{c['id']}** [{tr_severity(c['severity'], lang)}] ({c['created_at'][:10]} · {c['location']}): **{c['title']}** — {c['description']}")

            # 3. What might be causing it?
            st.markdown(f"### {T('rci_s3')}")
            alt_items = "".join(f"<li>{esc(alt)}</li>" for alt in rci.get("alternative_possible_causes", []))
            st.markdown(f"""
            <div class="card" style="border-left:4px solid #d97706;background:#fffbeb;">
              <div style="font-size:0.78rem;color:#92400e;text-transform:uppercase;letter-spacing:.05em;font-weight:700;">
                {esc(T('rci_hyp_lbl'))}
              </div>
              <div style="font-size:0.98rem;color:#111827;font-weight:600;margin-top:4px;">
                {esc(rci['probable_root_cause'])}
              </div>
              <div style="font-size:0.85rem;color:#374151;margin-top:10px;">
                <strong>{esc(T('rci_alt_lbl'))}</strong>
                <ul style="margin:4px 0 0 18px;color:#1f2937;">
                  {alt_items}
                </ul>
              </div>
            </div>
            """, unsafe_allow_html=True)

            # 4. How confident is the AI?
            st.markdown(f"### {T('rci_s4')}")
            c_col = conf_color_map.get(conf_lvl, "#4b5563")
            c_pct = int(conf_score_map.get(conf_lvl, 0.35) * 100)
            st.markdown(f"""
            <div class="card">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-weight:700;color:{c_col};font-size:1rem;">{'विश्वास स्तर:' if lang == 'hi' else 'Confidence Level:'} {esc(tr_confidence(conf_lvl, lang))}</span>
                {src_badge}
              </div>
              <div class="conf-bar-wrap" style="margin:8px 0;">
                <div class="conf-bar" style="width:{c_pct}%;background:{c_col};"></div>
              </div>
              <div style="font-size:0.86rem;color:#374151;">{esc(rci['confidence_explanation'])}</div>
            </div>
            """, unsafe_allow_html=True)

            # 5. What should the department do next?
            st.markdown(f"### {T('rci_s5')}")
            inv_items = "".join(f"<li>{esc(step)}</li>" for step in rci.get("recommended_investigation", []))
            st.markdown(f"""
            <div class="card" style="border-left:4px solid #2563eb;">
              <div style="font-size:0.88rem;color:#1e40af;margin-bottom:8px;">
                <strong>{esc(T('rci_resp_lbl'))}</strong> {esc(rci['responsible_department'])}
              </div>
              <div style="font-size:0.88rem;color:#111827;margin-bottom:8px;">
                <strong>{esc(T('rci_inv_lbl'))}</strong>
                <ul style="margin:4px 0 0 18px;color:#1f2937;">
                  {inv_items}
                </ul>
              </div>
              <div style="font-size:0.88rem;color:#166534;margin-top:8px;">
                <strong>{esc(T('rci_prev_lbl'))}</strong> {esc(rci['preventive_action'])}
              </div>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ABOUT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Help":
    page_header(T("about_title"), T("about_sub"))
    st.markdown(f'<div class="alert-warn" style="margin-bottom:0.85rem;font-size:0.88rem;">{T("emergency_notice")}</div>', unsafe_allow_html=True)

    c_left, c_right = st.columns(2)
    with c_left:
        with st.container(border=True):
            st.markdown(f'<div class="section-header">{esc(T("about_purpose_hdr"))}</div>', unsafe_allow_html=True)
            st.markdown(T("about_purpose_body"))
    with c_right:
        with st.container(border=True):
            st.markdown(f'<div class="section-header">{esc(T("about_users_hdr"))}</div>', unsafe_allow_html=True)
            st.markdown(T("about_users_body"))

    with st.container(border=True):
        st.markdown(f'<div class="section-header">{esc(T("about_wf_hdr"))}</div>', unsafe_allow_html=True)
        st.markdown(T("about_wf_body"))

    st.markdown(f"""
    <div class="alert-info" style="margin-top:0.8rem;">
      <strong>{esc(T('about_notice_hdr'))}:</strong> {esc(T('about_notice_body'))}
    </div>
    """, unsafe_allow_html=True)

# ── Professional Footer & Responsible Data Handling Note ──────────────────────
footer_title = "GrievanceIQ — जन-सेवाओं को अधिक उत्तरदायी बनाने की पहल।" if lang == "hi" else "GrievanceIQ — Making public services more responsive."
footer_priv = (
    "गोपनीयता सूचना: उपयोगकर्ता डेटा को जिम्मेदारी से संभाला जाना चाहिए; केवल समस्या समाधान हेतु आवश्यक विवरण ही दर्ज करें।"
    if lang == "hi"
    else "Privacy Note: User data should be handled responsibly. Please submit only operational issue details needed for resolution."
)
st.markdown(f"""
<div class="civic-footer" role="contentinfo">
  <div style="font-weight:700;color:#0f2942;">{esc(footer_title)}</div>
  <div style="font-size:0.78rem;color:#475569;margin-top:4px;">{esc(footer_priv)}</div>
</div>
""", unsafe_allow_html=True)
