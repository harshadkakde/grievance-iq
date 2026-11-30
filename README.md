# GrievanceIQ 🔍
> **Grievance Root-Cause Intelligence & Repeat-Complaint Prevention**  
> Built for hackathon demonstration. College administration & maintenance teams.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Configure Gemini API key
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# 3. Run the app
streamlit run app.py
```

The app works in **Fallback Mode** without any API key — no configuration required.

---

## 🏆 Core Innovation: Resolution Memory

GrievanceIQ doesn't just group complaints — it **remembers what was done** when an issue was resolved, and **detects if the same problem comes back**. When recurrence is detected, admins see:

- The previous resolution that failed
- A warning that the fix didn't address the root cause  
- A new investigation recommendation based on evidence

---

## 📄 Pages

| Page | What it does |
|------|-------------|
| 📊 Dashboard | Real-time metrics: complaints by category, severity, location, trend |
| 📝 Submit Complaint | Form with validation + instant related-complaint detection |
| 📋 All Complaints | Searchable/filterable complaint list with inline status updates |
| ⚡ Incidents & Clusters | Auto-grouped incident clusters, root-cause hypotheses with confidence labels |
| 🔁 Recurrence Tracker | **The core feature** — failed resolutions, recurrence warnings, new investigation paths |

---

## 🛠 Tech Stack

- **Python** + **Streamlit** (UI)
- **SQLite** (persistence, no external DB needed)
- **Plotly** (charts)
- **Custom TF-IDF similarity engine** (no ML training required)
- **python-dotenv** (secrets management)
- **Gemini API** (optional enhancement)

---

## 🎬 Demo

Click **"🎬 Load Demo Dataset"** in the sidebar to populate the app with realistic college campus grievances including two pre-built recurrences (WiFi outage, Block A electrical failure).

---

## 📁 Structure

```
GrievanceIQ/
├── app.py           # Main Streamlit application (all pages)
├── database.py      # SQLite schema + all data access functions  
├── similarity.py    # TF-IDF similarity + root-cause hypothesis engine
├── demo_data.py     # Demo dataset seeder for judges
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```
