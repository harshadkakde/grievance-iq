# GrievanceIQ 🔍
> **"We don't just close complaints. We close the causes behind them."**  
> Grievance Root-Cause Intelligence & Repeat-Complaint Prevention for college administration & maintenance teams.

---

## 🏆 Core Innovation: Resolution Memory

GrievanceIQ doesn't just group complaints — it **remembers what was done** when an issue was resolved, and **detects if the same problem comes back**. When recurrence is detected, admins see:

- **⚠ Possible recurrence detected** alert with match explanation (category, location, semantic similarity)
- **Previous Resolution History** (action taken, handler/department, resolution date, fix notes)
- **Visual Incident & Resolution Timeline**
- **Follow-Up Investigation Hypotheses** (never presented as confirmed facts) and a one-click **Reopen Cluster** action

---

## 📄 Application Pages

| Page | What it does |
|------|-------------|
| 📊 Dashboard | Real-time metrics: complaints by category, severity, location, 14-day trend |
| 📝 Submit Complaint | Validated intake, duplicate prevention, AI analysis, live cluster & recurrence check |
| 📋 All Complaints | Searchable/filterable explorer with AI summaries, department routing & status updates |
| ⚡ Incidents & Clusters | Semantic clustering, configurable threshold, admin confirmation, investigation & resolution |
| 🧠 Root-Cause Intelligence | 10-point structured cluster analysis separating observed evidence from AI hypotheses |
| 🔁 Recurrence Tracker | **Resolution Memory** — failed fixes, recurrence timelines, reopen controls & next investigations |

---

## 💻 Run Locally

### 1. Clone the repository
```bash
git clone https://github.com/harshadkakde/grievance-iq.git
cd grievance-iq
```

### 2. Create a virtual environment & install dependencies
```bash
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 3. (Optional) Configure Gemini API key
The app works **out of the box in Demo / Fallback Mode** without any API key. To enable live Gemini AI analysis:
```bash
# Windows:
copy .env.example .env
# macOS / Linux:
# cp .env.example .env
```
Open `.env` and add your key from [Google AI Studio](https://aistudio.google.com/app/apikey):
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 4. Start the application
```bash
python -m streamlit run app.py
```
Open **http://localhost:8501** in your browser.

### 5. Run automated tests
```bash
python -m unittest tests/test_grievanceiq.py -v
```

---

## ☁️ Deploy to Streamlit Community Cloud

1. Push your repository to GitHub (public repo, `main` branch).
2. Go to [https://share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app**:
   - **Repository:** `harshadkakde/grievance-iq`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. *(Optional)* Click **Advanced settings → Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your_gemini_api_key_here"
   ```
5. Click **Deploy!** Your public deployment URL will be generated in ~1–2 minutes.

---

## 🎬 Judge Demo Mode

Click **"🎬 Load Sample Dataset (Demo Mode)"** in the sidebar to load 30 realistic campus complaints across 8 categories into an isolated demo database (`grievanceiq_demo.db`), leaving real data untouched. Use **🔄 Reset Demo** or **🚪 Exit Demo** anytime.

---

## 🛠 Tech Stack

- **Python** + **Streamlit** (UI)
- **SQLite** (local persistence, zero external DB setup)
- **Plotly** + **Pandas** (analytics & charts)
- **Semantic Clustering Engine** (concept canonicalization + char n-grams + optional Gemini embeddings)
- **Gemini REST API** + **python-dotenv** (optional AI intelligence with validated JSON & fallback mode)

---

## 📁 Folder Structure

```
GriveanceIQ/
├── app.py                     # Main Streamlit application (all 6 pages + Demo Mode)
├── ai_engine.py               # Gemini AI service + JSON validation + Fallback Mode
├── clustering.py              # Semantic complaint similarity & incident clustering
├── database.py                # SQLite schema, migrations, and data access layer
├── similarity.py              # Classification, department routing, recurrence & hypotheses
├── demo_data.py               # 30-complaint campus demo dataset seeder
├── tests/
│   └── test_grievanceiq.py    # 10-case automated unit & workflow test suite
├── requirements.txt           # Minimal Python dependencies
├── .env.example               # Safe environment variable template
├── .gitignore                 # Excludes .env, *.db, __pycache__, .venv
└── README.md                  # Documentation & deployment guide
```
