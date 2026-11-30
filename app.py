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

    gemini_key = os.getenv("GEMINI_API_KEY", "")
    if gemini_key:
        st.markdown('<div style="margin-top:8px"><span class="badge badge-active">✨ Gemini Enhanced</span></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div style="margin-top:8px"><span class="badge badge-inprogress">⚙️ Fallback Mode</span></div>', unsafe_allow_html=True)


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
            category = st.selectbox("Category *", CATEGORIES)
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
            with st.spinner("Analyzing complaint and detecting related issues..."):
                cid = db.insert_complaint(title.strip(), description.strip(),
                                          final_location, category, severity)
                new_complaint = db.get_complaint(cid)

                # Find related open complaints
                all_complaints = db.get_all_complaints()
                related = sim.find_related_complaints(new_complaint,
                              [c for c in all_complaints if c['id'] != cid])

                # Check for recurrence against resolved incidents
                resolved_incidents = [i for i in db.get_all_incidents() if i['status'] == 'Resolved']
                inc_complaint_map = {i['id']: db.get_incident_complaints(i['id']) for i in resolved_incidents}
                recurrence_match = sim.check_recurrence(new_complaint, resolved_incidents, inc_complaint_map)

            st.success(f"✅ Complaint #{cid} submitted successfully.")

            # Recurrence warning
            if recurrence_match:
                incident = recurrence_match['incident']
                score = recurrence_match['score']
                history = db.get_resolution_history(incident['id'])
                db.mark_incident_recurrence(incident['id'], days=0)

                st.markdown(f"""
                <div class="recurrence-warning">
                  <h4>🔁 Recurrence Detected — Match Score: {int(score*100)}%</h4>
                  <p style="color:#c4b5fd;margin:4px 0 0 0;font-size:0.9rem;">
                    This complaint closely matches <strong>Incident #{incident['id']}: {incident['title']}</strong>,
                    which was previously marked <span style="color:#86efac">Resolved</span>.
                    The previous fix may not have addressed the underlying root cause.
                  </p>
                </div>
                """, unsafe_allow_html=True)

                if history:
                    st.markdown("**🗂 Previous Resolution History:**")
                    for h in history:
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.8rem;color:#64748b">Resolved by: {h['resolved_by']} on {h['resolved_at'][:10]}</div>
                          <div style="margin-top:6px;color:#e2e8f0">{h['action_taken']}</div>
                          {'<div style="color:#f97316;font-size:0.85rem;margin-top:4px;">⚠ This resolution was later marked as recurred</div>' if h['recurred'] else ''}
                        </div>
                        """, unsafe_allow_html=True)

            elif related:
                st.markdown(f"**🔗 Found {len(related)} related complaint(s) in the system:**")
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

                # Auto-link to existing incident if high match
                top = related[0]
                if top['complaint'].get('incident_id') and top['score'] >= 0.5:
                    inc_id = top['complaint']['incident_id']
                    db.link_complaint_to_incident(cid, inc_id, top['score'], top['reason'])
                    st.markdown(f'<div class="alert-info">📎 Automatically linked to <strong>Incident #{inc_id}</strong> (similarity {int(top["score"]*100)}%)</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="alert-info">ℹ No closely related complaints found. This may be a new isolated issue.</div>', unsafe_allow_html=True)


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
            sev_cls = c['severity'].lower()
            with st.expander(f"#{c['id']} — {c['title']}  |  {c['location']}  |  {c['severity']}"):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(f"**Description:** {c['description']}")
                    st.markdown(f"📍 **Location:** {c['location']}  |  🏷 **Category:** {c['category']}")
                    if c.get('incident_title'):
                        st.markdown(f"🔗 **Linked Incident:** {c['incident_title']}")
                with col_b:
                    st.markdown(severity_badge(c['severity']) + status_badge(c['status']), unsafe_allow_html=True)
                    st.caption(f"Submitted: {c['created_at'][:10]}")

                    new_status = st.selectbox(
                        "Update Status",
                        ["Open", "In Progress", "Resolved", "Closed"],
                        index=["Open", "In Progress", "Resolved", "Closed"].index(c['status']),
                        key=f"status_{c['id']}"
                    )
                    if st.button("Save", key=f"save_{c['id']}"):
                        db.update_complaint_status(c['id'], new_status)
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

                # Resolution history
                if resolution_history:
                    st.markdown("### 🗂 Resolution Memory")
                    for h in resolution_history:
                        recurred_note = ""
                        if h['recurred']:
                            days = h.get('days_until_recurrence')
                            recurred_note = f'<div style="color:#f97316;font-size:0.82rem;margin-top:4px;">⚠ This resolution failed — issue recurred{f" after {days} days" if days else ""}.</div>'
                        st.markdown(f"""
                        <div class="card">
                          <div style="font-size:0.78rem;color:#475569;">Resolved by: {h['resolved_by']} · {h['resolved_at'][:10]}</div>
                          <div style="color:#e2e8f0;margin-top:6px;">{h['action_taken']}</div>
                          {recurred_note}
                        </div>
                        """, unsafe_allow_html=True)

                # Resolve form (only for active incidents)
                if incident['status'] == 'Active':
                    st.markdown("### ✅ Record Resolution")
                    with st.form(f"resolve_{incident['id']}"):
                        action = st.text_area("Action taken / Resolution description *",
                                              placeholder="Describe what was done to fix this issue…")
                        resolver = st.text_input("Resolved by (team/person) *",
                                                 placeholder="e.g., Maintenance Team, IT Department")
                        root_note = st.text_area("Root cause confirmed (your assessment)",
                                                 placeholder="Describe what you believe the actual root cause is…",
                                                 value=incident.get('root_cause') or "")
                        if st.form_submit_button("✅ Mark as Resolved"):
                            if not action.strip() or not resolver.strip():
                                st.error("Action taken and resolver are required.")
                            else:
                                db.resolve_incident(incident['id'], action.strip(), resolver.strip(), root_note.strip())
                                st.success("Incident marked as resolved and resolution saved to memory!")
                                st.rerun()

                # For recurrence: prompt to create new resolution
                elif incident['status'] == 'Recurrence':
                    st.markdown("### 🔁 Record New Resolution (Recurrence)")
                    st.markdown('<div class="alert-warn">⚠ This is a recurrence. The previous fix did not hold. Consider a deeper investigation before resolving.</div>', unsafe_allow_html=True)
                    with st.form(f"reresolve_{incident['id']}"):
                        action2 = st.text_area("New action taken *",
                                               placeholder="What different approach are you taking this time?")
                        resolver2 = st.text_input("Resolved by *")
                        root_note2 = st.text_area("New root cause assessment *",
                                                   placeholder="What do you now believe is the true underlying cause?")
                        if st.form_submit_button("✅ Record New Resolution"):
                            if not action2.strip() or not resolver2.strip():
                                st.error("Required fields missing.")
                            else:
                                db.resolve_incident(incident['id'], action2.strip(), resolver2.strip(), root_note2.strip())
                                st.success("New resolution recorded!")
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
                st.markdown("**Failed Previous Resolutions**")
                # Look at all historical resolution attempts
                all_history = []
                for cand in original_candidates:
                    all_history += db.get_resolution_history(cand['id'])

                if all_history:
                    for h in all_history:
                        recurred_ico = "❌ Failed" if h['recurred'] else "✅"
                        st.markdown(f"""
                        <div class="card" style="padding:0.7rem 1rem;margin-bottom:4px;">
                          <div style="display:flex;justify-content:space-between;font-size:0.78rem;color:#475569;">
                            <span>{h['resolved_by']}</span>
                            <span>{recurred_ico}</span>
                          </div>
                          <div style="color:#e2e8f0;font-size:0.85rem;margin-top:4px;">{h['action_taken'][:100]}…</div>
                          {'<div style="color:#f97316;font-size:0.78rem;margin-top:3px;">⚠ Did not hold — investigate deeper cause</div>' if h['recurred'] else ''}
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No prior resolution history found.")

            # Root cause hypotheses
            if complaints:
                st.markdown("**Recommended Investigation Path:**")
                hypotheses = sim.generate_root_cause_hypotheses(complaints)
                if hypotheses:
                    top = hypotheses[0]
                    conf_color = CONF_COLOR.get(top['confidence_label'], '#94a3b8')
                    st.markdown(f"""
                    <div class="card">
                      <div style="font-size:0.82rem;color:#64748b;margin-bottom:4px;">Most likely root cause:</div>
                      <div style="font-weight:600;color:#e2e8f0">{top['hypothesis']}</div>
                      <div style="color:{conf_color};font-size:0.8rem;margin-top:4px;">
                        {top['confidence_label']} confidence ({int(top['confidence']*100)}%) · 
                        Keywords: {', '.join(top['top_keywords'][:5])}
                      </div>
                      <div style="color:#94a3b8;font-size:0.82rem;margin-top:8px;">
                        💡 <strong>Suggestion:</strong> Since the previous fix did not hold, consider escalating to
                        a full infrastructure audit rather than a spot repair.
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

            st.markdown("---")

    # Resolved incident history (resolution ledger)
    st.markdown("### 📚 Resolution Memory Ledger")
    if not resolved_with_history:
        st.info("No resolved incidents yet.")
    else:
        for inc in resolved_with_history:
            history = db.get_resolution_history(inc['id'])
            if not history:
                continue
            any_failed = any(h['recurred'] for h in history)
            border = "border-left: 4px solid #f97316" if any_failed else "border-left: 4px solid #22c55e"
            with st.expander(f"{'⚠' if any_failed else '✅'} Incident #{inc['id']}: {inc['title']}  |  {inc['location']}"):
                for h in history:
                    recurred_ico = "❌ Resolution Failed (recurred)" if h['recurred'] else "✅ Held"
                    color = "#f97316" if h['recurred'] else "#22c55e"
                    days_note = f" — recurred after {h['days_until_recurrence']} days" if (h['recurred'] and h.get('days_until_recurrence')) else ""
                    st.markdown(f"""
                    <div class="card" style="{border};margin-bottom:0.5rem;">
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="color:#94a3b8;font-size:0.8rem">{h['resolved_by']} · {h['resolved_at'][:10]}</span>
                        <span style="color:{color};font-size:0.8rem;font-weight:600">{recurred_ico}{days_note}</span>
                      </div>
                      <div style="margin-top:6px;color:#e2e8f0">{h['action_taken']}</div>
                    </div>
                    """, unsafe_allow_html=True)
