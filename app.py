"""
GrievanceIQ - Main Streamlit Application
Grievance Root-Cause Intelligence & Repeat-Complaint Prevention
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

import database as db
import similarity as sim
import ai_engine as ai
from demo_data import seed_demo_data

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GrievanceIQ",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Initialize DB ──────────────────────────────────────────────────────────────
db.init_db()

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ---- Base ---- */
html, body, [data-testid="stAppViewContainer"] {
    background-color: #0f1117;
    color: #e2e8f0;
}
[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #1e293b;
}
[data-testid="stSidebar"] .stRadio label {
    color: #94a3b8 !important;
    font-size: 0.95rem;
    padding: 4px 0;
}
/* ---- Cards ---- */
.card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1rem;
}
.card-critical { border-left: 4px solid #ef4444; }
.card-high     { border-left: 4px solid #f97316; }
.card-medium   { border-left: 4px solid #eab308; }
.card-low      { border-left: 4px solid #22c55e; }
/* ---- Badges ---- */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-right: 4px;
}
.badge-critical { background:#7f1d1d; color:#fca5a5; }
.badge-high     { background:#7c2d12; color:#fdba74; }
.badge-medium   { background:#713f12; color:#fde047; }
.badge-low      { background:#14532d; color:#86efac; }
.badge-open     { background:#1e3a5f; color:#93c5fd; }
.badge-resolved { background:#14532d; color:#86efac; }
.badge-active   { background:#1e3a5f; color:#93c5fd; }
.badge-recurrence { background:#4c1d95; color:#c4b5fd; }
.badge-inprogress { background:#1c3a4a; color:#67e8f9; }

/* ---- Warning box ---- */
.recurrence-warning {
    background: linear-gradient(135deg, #2d1b4e 0%, #1e1035 100%);
    border: 2px solid #7c3aed;
    border-radius: 10px;
    padding: 1.2rem;
    margin: 1rem 0;
}
.recurrence-warning h4 { color: #c4b5fd; margin: 0 0 0.5rem 0; }

/* ---- Metric tiles ---- */
.metric-tile {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 1.2rem;
    text-align: center;
}
.metric-value { font-size: 2.2rem; font-weight: 700; color: #60a5fa; }
.metric-label { font-size: 0.8rem; color: #94a3b8; margin-top: 2px; text-transform: uppercase; letter-spacing: 0.08em; }

/* ---- Confidence bar ---- */
.conf-bar-wrap { background:#1e293b; border-radius:4px; height:8px; overflow:hidden; margin: 4px 0; }
.conf-bar { height:8px; border-radius:4px; }

/* ---- Section headers ---- */
.section-header {
    font-size: 1.1rem;
    font-weight: 700;
    color: #60a5fa;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 0.4rem;
    margin-bottom: 1rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
/* ---- Hide streamlit branding ---- */
#MainMenu, footer, header { visibility: hidden; }
div[data-testid="stDecoration"] { display: none; }

/* ---- Buttons ---- */
.stButton > button {
    background-color: #1d4ed8;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 0.4rem 1.2rem;
    font-weight: 600;
}
.stButton > button:hover { background-color: #2563eb; }

/* ---- Alert box ---- */
.alert-info { background:#0f2941; border-left:4px solid #3b82f6; padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; }
.alert-warn { background:#2d1f00; border-left:4px solid #f59e0b; padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; }
.alert-success { background:#052e16; border-left:4px solid #22c55e; padding:0.8rem 1rem; border-radius:6px; margin:0.5rem 0; }

/* ---- Resolution Memory Timeline ---- */
.timeline {
    position: relative;
    margin: 0.75rem 0 1rem 0.5rem;
    padding-left: 1.5rem;
    border-left: 2px solid #334155;
}
.timeline-item {
    position: relative;
    margin-bottom: 0.9rem;
    background: #162032;
    border: 1px solid #293548;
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
    border: 2px solid #0f1117;
}
.dot-created    { background: #3b82f6; }
.dot-resolved   { background: #22c55e; }
.dot-failed     { background: #f97316; }
.dot-recurrence { background: #a855f7; }
.timeline-date  { font-size: 0.75rem; color: #64748b; font-weight: 600; }
.timeline-title { font-size: 0.9rem; font-weight: 700; color: #e2e8f0; margin-top: 2px; }
.timeline-body  { font-size: 0.85rem; color: #cbd5e1; margin-top: 4px; }
.timeline-note  { font-size: 0.8rem; color: #94a3b8; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────
CATEGORIES = ["Electrical", "Plumbing", "Structural", "Cleanliness",
              "Internet/WiFi", "Noise", "Pest", "Safety", "Other"]
SEVERITIES = ["Low", "Medium", "High", "Critical"]
LOCATIONS = [
    "Hostel Block A", "Hostel Block B", "Girls Hostel",
    "CS Department - Lab 201", "CS Department - Block B",
    "Main Canteen", "Library", "Sports Complex",
    "Academic Block - 3rd Floor", "Boys Hostel - Common Room",
    "Administrative Block", "Other"
]

SEV_COLOR = {"Critical": "#ef4444", "High": "#f97316", "Medium": "#eab308", "Low": "#22c55e"}
CONF_COLOR = {"High": "#22c55e", "Moderate": "#eab308", "Low": "#f97316", "Speculative": "#94a3b8"}


def severity_badge(sev):
    cls = sev.lower().replace(" ", "")
    return f'<span class="badge badge-{cls}">{sev}</span>'


def status_badge(status):
    cls = status.lower().replace(" ", "")
    return f'<span class="badge badge-{cls}">{status}</span>'


def metric_tile(value, label, color="#60a5fa"):
    return f"""
    <div class="metric-tile">
        <div class="metric-value" style="color:{color}">{value}</div>
        <div class="metric-label">{label}</div>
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
                notes_parts.append(f"<strong>Notes on fix:</strong> {meta['fix_notes']}")
            if recurred:
                days = meta.get("days_until_recurrence")
                days_txt = f" after {days} day(s)" if days is not None else ""
                notes_parts.append(f"<span style='color:#f97316'>⚠ Issue recurred{days_txt}</span>")
            extra_html = f'<div class="timeline-note">{"<br>".join(notes_parts)}</div>' if notes_parts else ""
        else:
            dot_cls = "dot-recurrence"
            score_pct = int((meta.get("score") or 0) * 100)
            badge_html = f'<span class="badge badge-recurrence">Recurrence ({score_pct}% match)</span>'
            reason = meta.get("reason") or ""
            extra_html = f'<div class="timeline-note">Why flagged: {reason}</div>' if reason else ""

        html_parts.append(f"""
        <div class="timeline-item">
          <div class="timeline-dot {dot_cls}"></div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="timeline-date">🗓 {dt}</span>
            {badge_html}
          </div>
          <div class="timeline-title">{ev['title']}</div>
          <div class="timeline-body">{ev['detail']}</div>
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
    kws = ", ".join(analysis.get("keywords") or []) or "none"
    obs_items = "".join(f"<li>{item}</li>" for item in (analysis.get("observed_evidence") or []))
    err_html = (
        f'<div class="alert-warn" style="font-size:0.82rem;margin-top:6px;">ℹ {analysis["error_note"]}</div>'
        if analysis.get("error_note") else ""
    )
    conf_color = CONF_COLOR.get(analysis.get("confidence"), "#94a3b8")

    st.markdown(f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <span style="font-weight:700;font-size:1rem;color:#60a5fa;">🧠 AI Intelligence Analysis</span>
        <span class="badge {badge_cls}">{badge_ico} {analysis.get('source_label', 'Fallback Mode')}</span>
      </div>
      {err_html}
      <div style="font-size:0.88rem;color:#e2e8f0;margin-bottom:8px;">
        <strong>Summary:</strong> {analysis.get('summary', '')}
      </div>
      <div style="font-size:0.82rem;color:#94a3b8;margin-bottom:10px;">
        <strong>Category:</strong> {analysis.get('category')} &nbsp;|&nbsp;
        <strong>Department:</strong> {analysis.get('department')} &nbsp;|&nbsp;
        <strong>Suggested Severity:</strong> {analysis.get('severity_suggestion')} &nbsp;|&nbsp;
        <strong>Extracted Location/Entity:</strong> {analysis.get('location_entity')}
        <br><strong>Keywords:</strong> <code>{kws}</code>
        <br><strong>Possible Related Issue:</strong> {analysis.get('possible_related_issue')}
      </div>
      <div style="background:#0f172a;border:1px solid #334155;border-radius:8px;padding:0.75rem 1rem;margin-bottom:8px;">
        <div style="font-size:0.8rem;font-weight:700;color:#93c5fd;text-transform:uppercase;letter-spacing:.05em;">
          📌 Observed Evidence (Facts)
        </div>
        <ul style="margin:4px 0 0 18px;font-size:0.84rem;color:#cbd5e1;">{obs_items}</ul>
      </div>
      <div style="background:#1c1917;border:1px solid #78350f;border-radius:8px;padding:0.75rem 1rem;">
        <div style="font-size:0.8rem;font-weight:700;color:#fbbf24;text-transform:uppercase;letter-spacing:.05em;">
          🔬 AI Hypothesis (Not Confirmed)
        </div>
        <div style="font-size:0.88rem;color:#fef3c7;margin-top:4px;">
          <strong>{analysis.get('probable_root_cause')}</strong>
        </div>
        <div style="font-size:0.8rem;color:{conf_color};margin-top:4px;">
          <strong>Confidence:</strong> {analysis.get('confidence')} — {analysis.get('confidence_explanation')}
        </div>
        <div style="font-size:0.84rem;color:#cbd5e1;margin-top:6px;">
          <strong>Preventive Recommendation:</strong> {analysis.get('preventive_action')}
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ── Sidebar navigation ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 0.5rem 0 1.5rem 0;">
        <div style="font-size:1.6rem;font-weight:800;color:#60a5fa;">🔍 GrievanceIQ</div>
        <div style="font-size:0.75rem;color:#475569;margin-top:2px;">Incident Intelligence Platform</div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigation",
        ["📊 Dashboard", "📝 Submit Complaint", "📋 All Complaints",
         "⚡ Incidents & Clusters", "🔁 Recurrence Tracker"],
        label_visibility="collapsed"
    )

    st.markdown("---")

    # Quick stats in sidebar
    metrics = db.get_dashboard_metrics()
    st.markdown(f"""
    <div style="font-size:0.75rem;color:#475569;text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;">Quick Stats</div>
    <div style="display:flex;flex-direction:column;gap:4px;">
      <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #1e293b;">
        <span style="color:#94a3b8;font-size:0.85rem;">Open</span>
        <span style="color:#60a5fa;font-weight:700">{metrics['open_complaints']}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #1e293b;">
        <span style="color:#94a3b8;font-size:0.85rem;">Incidents</span>
        <span style="color:#f97316;font-weight:700">{metrics['active_incidents']}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:4px 0;">
        <span style="color:#94a3b8;font-size:0.85rem;">Recurrences</span>
        <span style="color:#a855f7;font-weight:700">{metrics['recurrences']}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Demo data button
    st.markdown('<div style="font-size:0.75rem;color:#475569;margin-bottom:8px;">JUDGE TOOLS</div>', unsafe_allow_html=True)
    if st.button("🎬 Load Demo Dataset", use_container_width=True):
        with st.spinner("Seeding demo data..."):
            result = seed_demo_data()
        st.success(f"✅ Loaded {result['complaints']} complaints, {result['incidents']} incidents, {result['recurrences']} recurrences")
        st.rerun()

    ai_status = ai.get_ai_mode_status()
    if ai_status["mode"] == "gemini":
        st.markdown(f'<div style="margin-top:8px"><span class="badge badge-active">✨ {ai_status["label"]}</span></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div style="margin-top:8px"><span class="badge badge-inprogress">⚙️ {ai_status["label"]}</span></div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
if page == "📊 Dashboard":
    st.markdown("## 📊 Operational Dashboard")
    metrics = db.get_dashboard_metrics()

    # Top KPI tiles
    cols = st.columns(6)
    kpis = [
        (metrics['total_complaints'], "Total Complaints", "#60a5fa"),
        (metrics['open_complaints'],  "Open",             "#f97316"),
        (metrics['total_incidents'],  "Total Incidents",  "#eab308"),
        (metrics['active_incidents'], "Active Incidents", "#ef4444"),
        (metrics['resolved_incidents'], "Resolved",       "#22c55e"),
        (metrics['recurrences'],      "⚠ Recurrences",   "#a855f7"),
    ]
    for col, (val, label, color) in zip(cols, kpis):
        with col:
            st.markdown(metric_tile(val, label, color), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Charts row 1
    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<div class="section-header">Complaints by Category</div>', unsafe_allow_html=True)
        if metrics['by_category']:
            df_cat = pd.DataFrame(metrics['by_category'])
            fig = px.bar(df_cat, x='cnt', y='category', orientation='h',
                         color='cnt', color_continuous_scale='Blues',
                         labels={'cnt': 'Count', 'category': ''})
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                font_color='#94a3b8', showlegend=False, coloraxis_showscale=False,
                margin=dict(l=0, r=0, t=10, b=0), height=280,
                xaxis=dict(gridcolor='#1e293b'), yaxis=dict(gridcolor='#1e293b')
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data yet — load the demo dataset or submit complaints.")

    with c2:
        st.markdown('<div class="section-header">Severity Distribution</div>', unsafe_allow_html=True)
        if metrics['by_severity']:
            df_sev = pd.DataFrame(metrics['by_severity'])
            colors = [SEV_COLOR.get(s, '#94a3b8') for s in df_sev['severity']]
            fig2 = go.Figure(go.Pie(
                labels=df_sev['severity'], values=df_sev['cnt'],
                hole=0.55, marker_colors=colors,
                textinfo='label+percent', textfont_size=12,
            ))
            fig2.update_layout(
                paper_bgcolor='rgba(0,0,0,0)', font_color='#94a3b8',
                margin=dict(l=0, r=0, t=10, b=0), height=280,
                showlegend=True,
                legend=dict(font=dict(color='#94a3b8'), bgcolor='rgba(0,0,0,0)')
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No data yet.")

    # Charts row 2
    c3, c4 = st.columns(2)

    with c3:
        st.markdown('<div class="section-header">Top Affected Locations</div>', unsafe_allow_html=True)
        if metrics['by_location']:
            df_loc = pd.DataFrame(metrics['by_location'])
            fig3 = px.bar(df_loc, x='location', y='cnt',
                          color='cnt', color_continuous_scale='Oranges',
                          labels={'cnt': 'Complaints', 'location': ''})
            fig3.update_layout(
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                font_color='#94a3b8', showlegend=False, coloraxis_showscale=False,
                margin=dict(l=0, r=0, t=10, b=0), height=260,
                xaxis=dict(gridcolor='#1e293b', tickangle=-30),
                yaxis=dict(gridcolor='#1e293b')
            )
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("No data yet.")

    with c4:
        st.markdown('<div class="section-header">Complaint Volume (Last 14 Days)</div>', unsafe_allow_html=True)
        if metrics['trend']:
            df_trend = pd.DataFrame(metrics['trend'])
            fig4 = go.Figure(go.Scatter(
                x=df_trend['day'], y=df_trend['cnt'],
                mode='lines+markers', fill='tozeroy',
                line=dict(color='#60a5fa', width=2),
                fillcolor='rgba(96,165,250,0.1)',
                marker=dict(size=6, color='#60a5fa')
            ))
            fig4.update_layout(
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                font_color='#94a3b8', showlegend=False,
                margin=dict(l=0, r=0, t=10, b=0), height=260,
                xaxis=dict(gridcolor='#1e293b'), yaxis=dict(gridcolor='#1e293b')
            )
            st.plotly_chart(fig4, use_container_width=True)
        else:
            st.info("No recent complaint data.")

    # Recurrence callout
    if metrics['recurrences'] > 0:
        st.markdown(f"""
        <div class="recurrence-warning">
          <h4>⚠️ Recurrence Alert — {metrics['recurrences']} Active Recurrence(s)</h4>
          <p style="color:#a5b4fc;margin:0;font-size:0.9rem;">
            Previously resolved incidents have new matching complaints. Previous fixes may not have addressed root causes.
            Go to <strong>Recurrence Tracker</strong> to investigate.
          </p>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SUBMIT COMPLAINT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📝 Submit Complaint":
    st.markdown("## 📝 Submit a New Complaint")

    with st.form("complaint_form", clear_on_submit=True):
        st.markdown('<div class="card">', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            title = st.text_input("Complaint Title *", placeholder="Brief summary of the issue")
            category_choice = st.selectbox(
                "Category (or leave for AI)",
                ["Auto-detect (Let AI decide)"] + CATEGORIES
            )
            severity = st.selectbox("Severity *", SEVERITIES, index=1)
        with col2:
            location = st.selectbox("Location *", LOCATIONS)
            custom_location = st.text_input("Custom Location (if not in list)", placeholder="e.g., Lab 304, Admin Block Room 12")

        description = st.text_area(
            "Detailed Description *",
            height=140,
            placeholder="Describe the issue clearly. Include: When did it start? Who is affected? Any previous reports?"
        )

        st.markdown('</div>', unsafe_allow_html=True)

        submitted = st.form_submit_button("🚀 Submit Complaint", use_container_width=True)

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

                    # Check for recurrence against any incident with resolution memory
                    past_resolved = db.get_incidents_with_resolution_memory()
                    inc_complaint_map = {i['id']: db.get_incident_complaints(i['id']) for i in past_resolved}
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
                  <h4>🔁 Possible Recurrence Detected — {int(score*100)}% Match</h4>
                  <p style="color:#e9d5ff;margin:6px 0 0 0;font-size:0.95rem;line-height:1.5;">
                    <strong>Possible recurrence detected.</strong> A similar incident
                    (<strong>Incident #{incident['id']}: {incident['title']}</strong>) was previously resolved by:
                    <em>"{prev_action}"</em>. Complaints have returned.
                    <strong>The previous action may have treated the symptom rather than the underlying issue.</strong>
                  </p>
                </div>
                """, unsafe_allow_html=True)

                st.markdown(f"""
                <div class="alert-info">
                  <strong>🔎 Why the system flagged this as a possible recurrence:</strong><br>
                  • {cat_txt} &nbsp;|&nbsp; {loc_txt}<br>
                  • <strong>Similarity Score:</strong> {int(score*100)}% &nbsp;|&nbsp; <strong>Shared terms:</strong> <code>{kw_txt}</code>
                </div>
                """, unsafe_allow_html=True)

                if history:
                    st.markdown("**🗂 Previous Resolution Record:**")
                    for h in history:
                        fix_notes_html = f"<div style='color:#94a3b8;font-size:0.84rem;margin-top:6px;'><strong>Notes on what was fixed:</strong> {h['fix_notes']}</div>" if h.get('fix_notes') else ""
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.8rem;color:#94a3b8">
                            <strong>Handled by:</strong> {h['resolved_by']} &nbsp;·&nbsp; <strong>Resolution Date:</strong> {h['resolved_at'][:10]}
                          </div>
                          <div style="margin-top:6px;color:#e2e8f0"><strong>Action taken:</strong> {h['action_taken']}</div>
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
                      <div style="color:#94a3b8;font-size:0.82rem;margin-top:4px;">
                        📍 {c['location']} · Match: <strong style="color:#60a5fa">{int(r['score']*100)}%</strong> · {r['reason']}
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

                # Auto-link to existing active incident if not already linked via recurrence
                if not recurrence_match:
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
elif page == "📋 All Complaints":
    st.markdown("## 📋 All Complaints")

    # Filters
    fc1, fc2, fc3 = st.columns([3, 2, 2])
    with fc1:
        search = st.text_input("🔍 Search", placeholder="Search title, description, location…")
    with fc2:
        status_filter = st.selectbox("Status", ["All", "Open", "In Progress", "Resolved", "Closed"])
    with fc3:
        cat_filter = st.selectbox("Category", ["All"] + CATEGORIES)

    complaints = db.get_all_complaints(
        status_filter=status_filter,
        category_filter=cat_filter,
        search_query=search if search else None
    )

    st.markdown(f"<div style='color:#64748b;font-size:0.85rem;margin-bottom:1rem'>Showing {len(complaints)} complaint(s)</div>", unsafe_allow_html=True)

    if not complaints:
        st.info("No complaints match your filters. Try loading the demo dataset from the sidebar.")
    else:
        for c in complaints:
            code = c.get('complaint_code') or f"GRV-{c['id']:04d}"
            dept = c.get('assigned_department') or sim.map_department(c['category'])
            cluster_txt = f"Cluster #{c['incident_id']} ({c['incident_title']})" if c.get('incident_id') else "Unassigned"
            with st.expander(f"{code} — {c['title']}  |  {c['location']}  |  {c['severity']}"):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    if c.get('ai_summary'):
                        st.markdown(f"**AI Summary:** {c['ai_summary']}")
                    st.markdown(f"**Description:** {c['description']}")
                    st.markdown(f"📍 **Location:** {c['location']}  |  🏷 **Category:** {c['category']}  |  🏢 **Department:** {dept}")
                    st.markdown(f"🔗 **Cluster / Incident:** {cluster_txt}")
                with col_b:
                    st.markdown(severity_badge(c['severity']) + status_badge(c['status']), unsafe_allow_html=True)
                    st.caption(f"ID: {code} · Submitted: {c['created_at'][:10]}")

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
elif page == "⚡ Incidents & Clusters":
    st.markdown("## ⚡ Incident Clusters & Root-Cause Analysis")

    incidents = db.get_all_incidents()

    if not incidents:
        st.info("No incidents yet. Submit complaints or load the demo dataset — the system will auto-detect clusters.")
    else:
        # Status filter
        view_status = st.radio(
            "Filter",
            ["All", "Active", "Resolved", "Recurrence"],
            horizontal=True
        )
        if view_status != "All":
            incidents = [i for i in incidents if i['status'] == view_status]

        for incident in incidents:
            status_color = {
                "Active": "#1d4ed8",
                "Resolved": "#15803d",
                "Recurrence": "#7c3aed"
            }.get(incident['status'], "#475569")

            complaint_list = db.get_incident_complaints(incident['id'])
            resolution_history = db.get_resolution_history(incident['id'])

            status_ico = {"Active": "🔵", "Resolved": "✅", "Recurrence": "🔁"}.get(incident['status'], "⚫")

            with st.expander(f"{status_ico} Incident #{incident['id']}: {incident['title']}  |  {incident['complaint_count']} complaint(s)  |  {incident['status']}"):
                top_col, _ = st.columns([3, 1])
                with top_col:
                    st.markdown(f"""
                    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:0.8rem;">
                      {status_badge(incident['status'])}
                      {severity_badge("High") if incident['status'] == 'Recurrence' else ''}
                      <span style="color:#94a3b8;font-size:0.82rem">📍 {incident['location']}  ·  🏷 {incident['category']}  ·  🗓 {incident['created_at'][:10]}</span>
                    </div>
                    """, unsafe_allow_html=True)

                # Recurrence banner
                if incident['status'] == 'Recurrence':
                    st.markdown(f"""
                    <div class="recurrence-warning">
                      <h4>🔁 This incident is a confirmed RECURRENCE</h4>
                      <p style="color:#c4b5fd;margin:4px 0 0 0;font-size:0.88rem;">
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
                          <div style="color:#64748b;font-size:0.8rem;margin-top:4px;">
                            Evidence: {h['evidence_count']} complaint(s) · 
                            Keywords: <code style="color:#93c5fd">{', '.join(h['top_keywords'])}</code>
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
                          <div style="color:#94a3b8;font-size:0.82rem;margin-top:4px;">{c['description'][:120]}…</div>
                          <div style="color:#64748b;font-size:0.78rem;margin-top:4px;">
                            Similarity: <strong style="color:#60a5fa">{int(c.get('similarity_score',0)*100)}%</strong> · {c.get('link_reason','—')}
                          </div>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No complaints linked yet.")

                # Resolution history & Visual Timeline
                if resolution_history or incident['status'] == 'Recurrence':
                    st.markdown("### 🗂 Resolution Memory & Timeline")
                    render_incident_timeline(incident['id'])

                # Resolve form (only for active incidents)
                if incident['status'] == 'Active':
                    st.markdown("### ✅ Record Resolution")
                    with st.form(f"resolve_{incident['id']}"):
                        action = st.text_area("Action taken *",
                                              placeholder="e.g., Router restarted, MCB replaced, pipe joint sealed…")
                        r_col1, r_col2 = st.columns(2)
                        with r_col1:
                            resolver = st.text_input("Handled by / Department (optional)",
                                                     placeholder="e.g., Maintenance Team, IT Department")
                        with r_col2:
                            res_date = st.date_input("Resolution date", value=datetime.utcnow().date(),
                                                     key=f"res_date_{incident['id']}")
                        fix_notes = st.text_area("Notes about what was actually fixed",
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
                            res_date2 = st.date_input("Resolution date", value=datetime.utcnow().date(),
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
elif page == "🔁 Recurrence Tracker":
    st.markdown("## 🔁 Recurrence Tracker — Resolution Memory")

    st.markdown("""
    <div class="alert-info">
      <strong>How Resolution Memory works:</strong> When an incident is resolved, GrievanceIQ stores
      the action taken. If new complaints matching the same issue appear later, the system flags it
      as a recurrence and shows the failed previous fix — warning admins that the root cause may not
      have been addressed.
    </div>
    """, unsafe_allow_html=True)

    all_incidents = db.get_all_incidents()
    recurrence_incidents = [i for i in all_incidents if i['status'] == 'Recurrence']
    resolved_with_history = [i for i in all_incidents if i['status'] == 'Resolved']

    # Recurrences panel
    st.markdown("### 🚨 Active Recurrences")
    if not recurrence_incidents:
        st.markdown('<div class="alert-success">✅ No active recurrences. All previously resolved issues are holding.</div>', unsafe_allow_html=True)
    else:
        for inc in recurrence_incidents:
            history = db.get_resolution_history(inc['id'])
            complaints = db.get_incident_complaints(inc['id'])

            # Find the original incident this is a recurrence of
            # (look for resolved incidents with same category+location)
            original_candidates = [
                i for i in resolved_with_history
                if i['category'] == inc['category'] and
                   i['location'].split(' - ')[0] == inc['location'].split(' - ')[0]
            ]

            st.markdown(f"""
            <div class="recurrence-warning" style="margin-bottom:1rem;">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                <div>
                  <h4 style="margin-bottom:4px;">🔁 Incident #{inc['id']}: {inc['title']}</h4>
                  <div style="color:#94a3b8;font-size:0.82rem">📍 {inc['location']}  ·  🏷 {inc['category']}  ·  Recurrences: {inc.get('recurrence_count', 1)}</div>
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)

            col_left, col_right = st.columns(2)
            with col_left:
                st.markdown("**Linked Complaints (New Wave)**")
                for c in complaints[:4]:
                    st.markdown(f"""
                    <div class="card card-{c['severity'].lower()}" style="padding:0.7rem 1rem;margin-bottom:4px;">
                      <div style="font-weight:600;font-size:0.88rem">#{c['id']}: {c['title']}</div>
                      <div style="color:#94a3b8;font-size:0.78rem">{c['location']} · {c['created_at'][:10]}</div>
                    </div>
                    """, unsafe_allow_html=True)

            with col_right:
                st.markdown("**Previous Resolutions (Resolution Memory)**")
                # Include history on this incident itself AND any matching earlier resolved incident
                all_history = list(history)
                for cand in original_candidates:
                    if cand['id'] != inc['id']:
                        all_history += db.get_resolution_history(cand['id'])

                if all_history:
                    for h in all_history:
                        recurred_ico = "❌ Failed" if h['recurred'] else "✅"
                        fix_notes_html = f"<div style='color:#94a3b8;font-size:0.78rem;margin-top:4px;'>Notes: {h['fix_notes']}</div>" if h.get('fix_notes') else ""
                        st.markdown(f"""
                        <div class="card" style="padding:0.7rem 1rem;margin-bottom:4px;">
                          <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#94a3b8;">
                            <span>{h['resolved_by']} · {h['resolved_at'][:10]}</span>
                            <span>{recurred_ico}</span>
                          </div>
                          <div style="color:#e2e8f0;font-size:0.85rem;margin-top:4px;">{h['action_taken']}</div>
                          {fix_notes_html}
                          {'<div style="color:#f97316;font-size:0.78rem;margin-top:3px;">⚠ Did not hold — previous action may have treated symptom only</div>' if h['recurred'] else ''}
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
                      <div style="font-size:0.82rem;color:#64748b;margin-bottom:4px;">Top probable root-cause hypothesis:</div>
                      <div style="font-weight:600;color:#e2e8f0">{top['hypothesis']}</div>
                      <div style="color:{conf_color};font-size:0.8rem;margin-top:4px;">
                        {top['confidence_label']} confidence ({int(top['confidence']*100)}%) ·
                        Keywords: {', '.join(top['top_keywords'][:5])}
                      </div>
                      <div style="color:#cbd5e1;font-size:0.83rem;margin-top:8px;">
                        <strong>Investigate differently next:</strong>
                        <ul style="margin:4px 0 0 18px;">
                          {''.join(f'<li>{item}</li>' for item in followups)}
                        </ul>
                      </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="card">
                  <ul style="margin:0 0 0 18px;color:#cbd5e1;font-size:0.85rem;">
                    {''.join(f'<li>{item}</li>' for item in followups)}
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
