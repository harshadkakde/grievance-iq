"""
GrievanceIQ - Bilingual Localization (English & Hindi / हिंदी)
Translates UI labels, navigation, headings, messages, and chart labels
without altering stored SQLite records or user-entered complaint text.
"""

NAV_KEYS = [
    "Home",
    "Dashboard",
    "Submit Complaint",
    "All Complaints",
    "Incidents",
    "Insights",
    "About",
]

TRANSLATIONS = {
    "en": {
        "brand_tagline": "We don't just close complaints. We close the causes behind them.",
        "nav_Home": "Home",
        "nav_Dashboard": "Dashboard",
        "nav_Submit Complaint": "Submit Complaint",
        "nav_All Complaints": "All Complaints",
        "nav_Incidents": "Incidents",
        "nav_Insights": "Insights",
        "nav_About": "About",
        "mobile_menu": "☰ Menu · Current",
        "sidebar_quick_stats": "Quick Stats",
        "sidebar_open": "Open Complaints",
        "sidebar_incidents": "Active Incidents",
        "sidebar_recurrences": "Recurrences",
        "sidebar_demo_hdr": "DEMO MODE (SAMPLE DATA)",
        "btn_load_demo": "🎬 Load Sample Dataset (Demo Mode)",
        "btn_reset_demo": "🔄 Reset Demo",
        "btn_exit_demo": "🚪 Exit Demo",
        "badge_demo_active": "🎬 DEMO MODE ACTIVE",
        "demo_banner": "<strong>DEMO MODE ACTIVE (Sample Data Only)</strong> — Viewing an isolated 30-complaint campus sample dataset (<code>grievanceiq_demo.db</code>). Real operational records are stored separately and remain untouched.",
        "ai_active": "Gemini AI Active",
        "ai_fallback": "Demo / Fallback Mode (Simulated Insights)",

        # Home
        "home_title": "🔍 Welcome to GrievanceIQ",
        "home_sub": "<strong>We don't just close complaints. We close the causes behind them.</strong> GrievanceIQ helps administration and maintenance teams group related complaints, surface probable root causes, and detect when resolved issues return.",
        "step1_num": "Step 1 · Intake & Grouping",
        "step1_title": "Submit & Cluster Complaints",
        "step1_desc": "Individual complaints are analyzed and grouped by semantic similarity, location, and category.",
        "step2_num": "Step 2 · Investigation",
        "step2_title": "Review Probable Root Causes",
        "step2_desc": "AI hypotheses are separated from verified database evidence so teams inspect the right cause.",
        "step3_num": "Step 3 · Resolution Memory",
        "step3_title": "Detect & Prevent Recurrence",
        "step3_desc": "Past fixes are remembered. If similar complaints return, GrievanceIQ flags the recurrence.",
        "home_summary_hdr": "Live Operational Summary",
        "btn_go_submit": "📝 Submit a Complaint",
        "btn_go_dash": "📊 Open Full Dashboard",
        "btn_go_inc": "⚡ Review Incidents",
        "empty_live_title": "Live Database Starts Empty",
        "empty_live_desc": "Submit a real complaint above, or load the 30-complaint campus sample dataset in isolated <strong>Demo Mode</strong> to explore all features immediately.",
        "btn_enter_demo_main": "🎬 Load 30 Sample Complaints (Enter Demo Mode)",

        # KPIs & Glossary
        "kpi_total_c": "Total Complaints",
        "kpi_total_c_hint": "All individual reports",
        "kpi_open_c": "Open Complaints",
        "kpi_open_c_hint": "Awaiting action",
        "kpi_total_i": "Total Incidents",
        "kpi_total_i_hint": "Grouped issue clusters",
        "kpi_active_i": "Active Incidents",
        "kpi_active_i_hint": "Currently being handled",
        "kpi_resolved": "Resolved",
        "kpi_resolved_hint": "Marked fixed",
        "kpi_recurrences": "🔁 Recurrences",
        "kpi_recurrences_hint": "Returned after fix",
        "guide_title": "ℹ️ Quick Guide: Complaints vs. Incidents vs. Recurrences",
        "guide_body": (
            "- **Complaint:** A single report submitted by a user (e.g., *\"Wi-Fi down in Block B\"*).\n"
            "- **Incident:** A group of related complaints pointing to the same underlying problem.\n"
            "- **Open vs. Resolved:** **Open** items still need attention; **Resolved** items have a recorded fix in Resolution Memory.\n"
            "- **Recurrence:** A previously resolved incident where similar complaints have returned, suggesting the earlier fix may not have addressed the root cause."
        ),

        # Dashboard
        "dash_title": "📊 Operational Dashboard",
        "dash_sub": "<strong>GrievanceIQ</strong> — Track recorded complaints, grouped incidents, and recurring issues in one place.",
        "dash_intro": "This dashboard summarizes all recorded complaints and grouped incidents from the database. Use the numbers below to spot open backlogs, active investigations, and issues that returned after being marked fixed.",
        "dash_sec1": "What Issues Are Being Reported & How Urgent Are They?",
        "dash_sec2": "Where Are Issues Concentrated & Recent Volume Trend?",
        "chart_cat_hdr": "Complaints by Category (All Time)",
        "chart_cat_cap": "Measures total number of complaints submitted in each category.",
        "chart_cat_x": "Number of complaints",
        "chart_sev_hdr": "Severity Distribution (% of Total)",
        "chart_sev_cap": "Share of all recorded complaints by urgency level (Low, Medium, High, Critical).",
        "chart_loc_hdr": "Top Affected Locations (Top 8)",
        "chart_loc_cap": "Locations with the highest total complaint count across all recorded dates.",
        "chart_loc_y": "Complaints",
        "chart_trend_hdr": "Daily Complaint Volume (Last 14 Days)",
        "chart_trend_cap": "Number of complaints submitted per day over the past 14 days.",
        "chart_trend_x": "Date",
        "chart_trend_y": "Complaints / day",
        "rec_callout_hdr": "🔁 Recurrence Signal — {n} Active Recurrence(s) Detected",
        "rec_callout_body": "Previously resolved incidents have new matching complaints. Earlier fixes may have addressed symptoms rather than the underlying cause. Open <strong>Insights → Recurrence Tracker</strong> to review prior resolutions.",

        # Submit Complaint
        "sub_title": "📝 Submit a New Complaint",
        "sub_sub": "Report an issue. GrievanceIQ checks for duplicates, classifies the issue, and scans active clusters and past resolutions for possible recurrences.",
        "sub_sec1": "1. Issue Details (Required)",
        "sub_lbl_title": "Complaint Title *",
        "sub_ph_title": "e.g., Wi-Fi disconnecting in Block B classrooms",
        "sub_help_title": "Short summary (at least 5 characters).",
        "sub_lbl_desc": "Detailed Description *",
        "sub_ph_desc": "Describe what is happening, when it started, who is affected, and whether it has happened before.",
        "sub_help_desc": "Provide enough detail (at least 20 characters) for accurate clustering and summary.",
        "sub_sec2": "2. Location, Category & Severity",
        "sub_lbl_loc": "Location / Block *",
        "sub_lbl_cloc": "Specific Room or Custom Location (Optional)",
        "sub_ph_cloc": "e.g., Lab 304, Block B Room 202",
        "sub_help_cloc": "If entered, this overrides the dropdown selection above.",
        "sub_lbl_cat": "Category (or let AI auto-detect)",
        "sub_auto_cat": "Auto-detect (Let AI decide)",
        "sub_help_cat": "Choose a category manually or leave on Auto-detect.",
        "sub_lbl_sev": "Severity *",
        "sub_help_sev": "Low: minor · Medium: partial disruption · High: major disruption · Critical: safety hazard or full outage",
        "sub_btn": "🚀 Submit Complaint",
        "err_title_req": "Title is required.",
        "err_title_len": "Title must be at least 5 characters.",
        "err_desc_req": "Description is required.",
        "err_desc_len": "Description must be at least 20 characters.",
        "dup_warn": "⚠️ Duplicate submission prevented: An active complaint (**{code}**: *{title}* at **{loc}**) with the same details is already open.",
        "sub_spinner": "Analyzing complaint and checking Resolution Memory...",
        "sub_success": "✅ Complaint **{code}** submitted successfully.",
        "ai_card_hdr": "🧠 AI Intelligence Analysis",
        "ai_summary_lbl": "Summary:",
        "ai_cat_lbl": "Category:",
        "ai_dept_lbl": "Department:",
        "ai_sev_lbl": "Suggested Severity:",
        "ai_loc_lbl": "Extracted Location/Entity:",
        "ai_kw_lbl": "Keywords:",
        "ai_rel_lbl": "Possible Related Issue:",
        "ai_obs_hdr": "📌 Observed Evidence (Facts)",
        "ai_hyp_hdr": "🔬 AI Hypothesis (Not Confirmed)",
        "ai_conf_lbl": "Confidence:",
        "ai_prev_lbl": "Preventive Recommendation:",
        "rec_alert_hdr": "⚠ Possible recurrence detected — {pct}% Match",
        "rec_alert_body": "<strong>⚠ Possible recurrence detected. Similar complaints have appeared after the previous resolution. The original incident may require further investigation.</strong><br>Matched <strong>Incident #{iid}: {ititle}</strong>, previously resolved by: <em>\"{prev}\"</em>.",
        "rec_why_hdr": "🔎 Why the system flagged this as a possible recurrence:",
        "rec_prev_hdr": "🗂 Previous Resolution Record:",
        "rec_tl_hdr": "🗓 Incident & Resolution Timeline:",
        "rec_next_hdr": "🧭 Suggested Follow-Up Investigation (Hypotheses — Not Confirmed Causes):",
        "rec_next_intro": "Since the previous resolution did not prevent recurrence, consider investigating these underlying possibilities next:",
        "rel_hdr": "🔗 Related Complaints in System ({n}):",
        "rel_cluster_msg": "🔗 <strong>Possible related incident detected.</strong> This complaint may be connected to <strong>{cnt} existing complaint(s)</strong> in <strong>Incident #{iid}: {ititle}</strong> (semantic similarity: <strong>{pct}%</strong> — {reason}).",
        "rel_match": "Match",
        "rel_auto_linked": "📎 Automatically linked to Incident #{inc_id} (above 50% confidence threshold).",
        "rel_linked_sim": "📎 Automatically linked to <strong>Incident #{inc_id}</strong> (similarity {pct}%)",
        "no_rel_msg": "ℹ No closely related complaints or past resolved incidents found. This may be a new isolated issue.",
        "rec_cat_match": "✅ Category matches",
        "rec_cat_diff": "⚠ Different category",
        "rec_loc_exact": "✅ Exact location match ({loc})",
        "rec_loc_partial": "🟡 Nearby/building match ({loc})",
        "rec_loc_none": "⚠ Different location",
        "rec_kw_fallback": "semantic/context overlap",
        "rec_fix_notes": "Notes on what was fixed:",
        "rec_handled_by": "Handled by:",
        "rec_res_date": "Resolution Date:",
        "rec_action_lbl": "Action taken:",

        # All Complaints
        "all_title": "📋 All Complaints",
        "all_sub": "Search, filter, and inspect individual complaints. Severity reflects urgency; Status tracks resolution progress.",
        "all_search": "🔍 Search Complaints",
        "all_search_ph": "Search by title, description, location, ID (GRV-0001), or department…",
        "all_filter_status": "Filter by Status",
        "all_filter_cat": "Filter by Category",
        "all_showing": "Showing <strong>{n}</strong> complaint(s)",
        "all_empty": "No complaints match your current search or filters. Clear the filters or load Demo Mode from the sidebar.",
        "all_upd_status": "Update Status",
        "all_upd_dept": "Assigned Department",
        "all_save": "Save",
        "all_saved": "Updated!",
        "all_cluster_fmt": "Incident #{id}: {title}",
        "all_unassigned": "Not yet assigned to a cluster",
        "all_sev_lbl": "Severity",
        "all_st_lbl": "Status",
        "all_ai_sum": "AI Summary:",
        "all_desc": "Description:",
        "all_loc": "Location:",
        "all_cat_lbl": "Category:",
        "all_dept": "Department:",
        "all_cluster": "Grouped Incident Cluster:",
        "all_meta": "Complaint ID: {code} · Submitted: {date}",

        # Incidents
        "inc_title": "⚡ Incident Clusters & Resolution",
        "inc_sub": "Review related complaints grouped into common incidents, confirm clusters, investigate root causes, and record resolutions.",
        "inc_guide": "Status guide: 🔵 Active (new) · 🔎 Investigating (in review) · ✅ Resolved (fix recorded) · 🔁 Recurrence (similar issue returned) · 🔓 Reopened (under re-investigation)",
        "inc_slider": "Semantic Similarity Threshold (higher = stricter clustering)",
        "inc_scan": "🔍 Scan Unlinked ({n}) for Clusters",
        "inc_no_cand": "No new related complaint clusters found above the current similarity threshold.",
        "inc_cand_hdr": "🧩 Candidate Clusters Detected (Ready for Admin Review)",
        "inc_create_cand": "➕ Create & Confirm Incident Cluster",
        "inc_overview": "Cluster Dashboard Overview",
        "inc_filter": "Filter by Incident Status",
        "inc_confirm": "✅ Confirm Cluster",
        "inc_investigate": "🔎 Mark Investigating",
        "inc_reopen": "🔓 Reopen Cluster",
        "inc_rci_hdr": "🧠 Root-Cause Analysis",
        "inc_uncert": "⚠️ <strong>Uncertainty Disclaimer:</strong> These are algorithmic hypotheses derived from complaint text patterns. They are NOT confirmed findings. Treat as starting points for investigation.",
        "inc_ai_btn": "✨ Run AI Cluster Analysis",
        "inc_linked_hdr": "📋 Linked Complaints ({n})",
        "inc_tl_hdr": "🗂 Resolution Memory & Timeline",
        "inc_resolve_hdr": "✅ Record Resolution",
        "inc_action_lbl": "Action taken *",
        "inc_dept_lbl": "Resolved by / Department (optional)",
        "inc_date_lbl": "Resolution date",
        "inc_fup_lbl": "Follow-up status",
        "inc_notes_lbl": "Resolution notes (what was actually fixed)",
        "inc_mark_res": "✅ Mark as Resolved",

        # Insights
        "ins_title": "💡 Insights — Root-Cause Intelligence & Recurrence Tracking",
        "ins_sub": "Inspect AI-generated root-cause hypotheses and monitor resolved incidents for returning complaints.",
        "ins_tab_rci": "🧠 Root-Cause Intelligence",
        "ins_tab_rec": "🔁 Recurrence Tracker",
        "rci_warn": "⚠️ <strong>Hypothesis & Evidence Standard:</strong> Root-cause outputs are structured AI/analytical hypotheses derived from real complaint clusters in SQLite — <strong>not confirmed facts</strong>. Always verify on-site before closing an incident.",
        "rci_select": "Select Incident Cluster to Analyze",
        "rci_refresh": "✨ Generate / Refresh Analysis",
        "rci_s1": "1️⃣ What is happening?",
        "rci_s2": "2️⃣ What evidence supports it?",
        "rci_s3": "3️⃣ What might be causing it?",
        "rci_s4": "4️⃣ How confident is the AI?",
        "rci_s5": "5️⃣ What should the department do next?",
        "rci_hyp_lbl": "Probable Root Cause (AI Hypothesis — Not Confirmed)",
        "rci_alt_lbl": "Alternative Possible Causes:",
        "rci_resp_lbl": "Responsible Department:",
        "rci_inv_lbl": "Recommended Investigation:",
        "rci_prev_lbl": "Preventive Action:",
        "rec_info": "<strong>How Resolution Memory works:</strong> When an incident is resolved, GrievanceIQ stores the action taken. If new complaints matching the same issue appear later, the system flags a recurrence signal and displays the prior fix so teams can investigate deeper causes. A recurrence signal is not a confirmed root cause.",
        "rec_no_hist": "ℹ️ <strong>Not enough historical data.</strong> No incident clusters have been resolved yet. Once an administrator marks an incident cluster as resolved, GrievanceIQ will monitor incoming complaints for recurrences.",
        "rec_reopened_hdr": "🔓 Reopened Clusters",
        "rec_active_hdr": "🚨 Active Recurrences",
        "rec_holding": "✅ No active recurrences. All previously resolved issues are holding.",
        "rec_ledger_hdr": "📚 Resolution Memory Ledger",

        # About
        "about_title": "ℹ️ About GrievanceIQ",
        "about_sub": "<strong>We don't just close complaints. We close the causes behind them.</strong> Learn who GrievanceIQ serves and how its complaint-to-resolution workflow works.",
        "about_purpose_hdr": "Purpose",
        "about_purpose_body": "Service and maintenance teams often receive multiple differently worded complaints about the same underlying issue—or close an incident after a surface fix, only for similar complaints to return later. GrievanceIQ connects related reports, surfaces probable root causes with explicit uncertainty, and preserves past resolutions so repeat failures are caught early.",
        "about_users_hdr": "Intended Users",
        "about_users_body": (
            "- **Administration & Operations:** Monitor complaint volume, urgency, and recurring bottlenecks.\n"
            "- **Maintenance & Facility Teams:** Group related reports, track investigations, and record what was actually fixed.\n"
            "- **IT & Technical Support Staff:** Detect recurring connectivity or equipment issues where quick restarts only treated symptoms."
        ),
        "about_wf_hdr": "How the Complaint-to-Resolution Workflow Works",
        "about_wf_body": (
            "1. **Submit Complaint:** Validated intake checks for duplicate open reports, assigns a category and department, and stores a unique complaint ID (`GRV-XXXX`) in SQLite.\n"
            "2. **Semantic Clustering:** Incoming complaints are compared against existing complaints and clusters using semantic concept matching, character n-grams, location, and category signals.\n"
            "3. **Root-Cause Intelligence:** Grouped clusters separate *observed database evidence* from *AI-generated hypotheses* (via Gemini API when configured, or clearly labeled Demo / Fallback Mode).\n"
            "4. **Resolution Memory:** When an administrator resolves an incident, the action taken, department, resolution date, and fix notes are stored.\n"
            "5. **Recurrence Detection & Reopening:** Future complaints are compared against resolved incidents. If similar complaints return, GrievanceIQ flags a recurrence and allows reopening the cluster."
        ),
        "about_notice_hdr": "Service & Data Transparency Notice",
        "about_notice_body": "GrievanceIQ is an independent software tool and is not officially affiliated with or operated by any government department. Do not submit sensitive personal identification numbers; only operational issue details are needed.",
    },
    "hi": {
        "brand_tagline": "हम केवल शिकायतें बंद नहीं करते, उनके पीछे के मूल कारणों का समाधान करते हैं।",
        "nav_Home": "मुख्य पृष्ठ",
        "nav_Dashboard": "डैशबोर्ड",
        "nav_Submit Complaint": "शिकायत दर्ज करें",
        "nav_All Complaints": "सभी शिकायतें",
        "nav_Incidents": "घटनाएँ",
        "nav_Insights": "विश्लेषण",
        "nav_About": "परिचय",
        "mobile_menu": "☰ मेनू · वर्तमान अनुभाग",
        "sidebar_quick_stats": "त्वरित आंकड़े",
        "sidebar_open": "लंबित शिकायतें",
        "sidebar_incidents": "सक्रिय घटनाएँ",
        "sidebar_recurrences": "पुनरावृत्तियाँ",
        "sidebar_demo_hdr": "डेमो मोड (नमूना डेटा)",
        "btn_load_demo": "🎬 नमूना डेटा लोड करें (डेमो मोड)",
        "btn_reset_demo": "🔄 डेमो रीसेट करें",
        "btn_exit_demo": "🚪 डेमो से बाहर निकलें",
        "badge_demo_active": "🎬 डेमो मोड सक्रिय",
        "demo_banner": "<strong>डेमो मोड सक्रिय (केवल नमूना डेटा)</strong> — आप 30 नमूना शिकायतों का अलग डेटासेट (<code>grievanceiq_demo.db</code>) देख रहे हैं। वास्तविक परिचालन रिकॉर्ड अलग और सुरक्षित हैं।",
        "ai_active": "जेमिनी एआई सक्रिय",
        "ai_fallback": "डेमो / फ़ॉलबैक मोड (अनुमानित विश्लेषण)",

        # Home
        "home_title": "🔍 GrievanceIQ में आपका स्वागत है",
        "home_sub": "<strong>हम केवल शिकायतें बंद नहीं करते, उनके पीछे के मूल कारणों का समाधान करते हैं।</strong> GrievanceIQ प्रशासन और रखरखाव टीमों को संबंधित शिकायतों को जोड़ने, संभावित मूल कारण पहचानने और दोबारा लौटने वाली समस्याओं को पकड़ने में मदद करता है।",
        "step1_num": "चरण 1 · पंजीकरण एवं समूहीकरण",
        "step1_title": "शिकायत दर्ज करें और समूह बनाएँ",
        "step1_desc": "समान अर्थ, स्थान और श्रेणी के आधार पर अलग-अलग शिकायतों को एक घटना समूह में जोड़ा जाता है।",
        "step2_num": "चरण 2 · जाँच एवं विश्लेषण",
        "step2_title": "संभावित मूल कारण देखें",
        "step2_desc": "डेटाबेस के प्रत्यक्ष प्रमाण और एआई द्वारा सुझाए गए संभावित कारणों को स्पष्ट रूप से अलग दिखाया जाता है।",
        "step3_num": "चरण 3 · समाधान स्मृति",
        "step3_title": "पुनरावृत्ति पहचानें और रोकें",
        "step3_desc": "पिछले समाधान सुरक्षित रखे जाते हैं। यदि वैसी ही शिकायतें लौटती हैं, तो प्रणाली चेतावनी देती है।",
        "home_summary_hdr": "वर्तमान परिचालन सारांश",
        "btn_go_submit": "📝 नई शिकायत दर्ज करें",
        "btn_go_dash": "📊 पूरा डैशबोर्ड देखें",
        "btn_go_inc": "⚡ घटनाएँ देखें",
        "empty_live_title": "लाइव डेटाबेस अभी खाली है",
        "empty_live_desc": "ऊपर दी गई बटन से वास्तविक शिकायत दर्ज करें, या सभी सुविधाओं को देखने के लिए अलग <strong>डेमो मोड</strong> में 30 नमूना शिकायतें लोड करें।",
        "btn_enter_demo_main": "🎬 30 नमूना शिकायतें लोड करें (डेमो मोड)",

        # KPIs & Glossary
        "kpi_total_c": "कुल शिकायतें",
        "kpi_total_c_hint": "सभी दर्ज रिपोर्ट",
        "kpi_open_c": "लंबित शिकायतें",
        "kpi_open_c_hint": "कार्रवाई प्रतीक्षित",
        "kpi_total_i": "कुल घटनाएँ",
        "kpi_total_i_hint": "संबद्ध शिकायत समूह",
        "kpi_active_i": "सक्रिय घटनाएँ",
        "kpi_active_i_hint": "वर्तमान में प्रगति पर",
        "kpi_resolved": "समाधान हो चुका",
        "kpi_resolved_hint": "सुधार दर्ज",
        "kpi_recurrences": "🔁 पुनरावृत्तियाँ",
        "kpi_recurrences_hint": "समाधान के बाद लौटीं",
        "guide_title": "ℹ️ संक्षिप्त मार्गदर्शिका: शिकायत, घटना और पुनरावृत्ति में अंतर",
        "guide_body": (
            "- **शिकायत (Complaint):** किसी उपयोगकर्ता द्वारा दर्ज एकल रिपोर्ट (जैसे *\"ब्लॉक B में वाई-फ़ाई बंद है\"*)।\n"
            "- **घटना (Incident):** एक ही मूल समस्या से जुड़ी कई संबंधित शिकायतों का समूह।\n"
            "- **लंबित बनाम समाधान:** **लंबित** मामलों पर कार्रवाई शेष है; **समाधान** मामलों में समाधान स्मृति में उपाय दर्ज है।\n"
            "- **पुनरावृत्ति (Recurrence):** पहले सुलझाई जा चुकी घटना जहाँ वैसी ही शिकायतें दोबारा आई हैं—यह संकेत देता है कि पिछला सुधार स्थायी नहीं था।"
        ),

        # Dashboard
        "dash_title": "📊 परिचालन डैशबोर्ड",
        "dash_sub": "<strong>GrievanceIQ</strong> — एक ही स्थान पर दर्ज शिकायतों, घटना समूहों और पुनरावृत्तियों की स्थिति देखें।",
        "dash_intro": "यह डैशबोर्ड डेटाबेस में दर्ज सभी शिकायतों और घटना समूहों का सारांश प्रस्तुत करता है। नीचे दिए गए आंकड़ों से लंबित कार्य, सक्रिय जाँच और दोबारा लौटी समस्याओं को समझें।",
        "dash_sec1": "किस प्रकार की समस्याएँ आ रही हैं और उनकी गंभीरता क्या है?",
        "dash_sec2": "समस्याएँ कहाँ अधिक हैं और पिछले 14 दिनों का रुझान क्या है?",
        "chart_cat_hdr": "श्रेणी के अनुसार शिकायतें (कुल)",
        "chart_cat_cap": "प्रत्येक श्रेणी में दर्ज कुल शिकायतों की संख्या।",
        "chart_cat_x": "शिकायतों की संख्या",
        "chart_sev_hdr": "गंभीरता वितरण (कुल का %)",
        "chart_sev_cap": "गंभीरता स्तर (कम, मध्यम, उच्च, अति गंभीर) के अनुसार शिकायतों का प्रतिशत।",
        "chart_loc_hdr": "प्रमुख प्रभावित स्थान (शीर्ष 8)",
        "chart_loc_cap": "सभी दर्ज तिथियों में सर्वाधिक शिकायतों वाले स्थान।",
        "chart_loc_y": "शिकायतें",
        "chart_trend_hdr": "दैनिक शिकायत संख्या (पिछले 14 दिन)",
        "chart_trend_cap": "पिछले 14 दिनों में प्रतिदिन दर्ज हुई शिकायतों की संख्या।",
        "chart_trend_x": "दिनांक",
        "chart_trend_y": "शिकायतें / दिन",
        "rec_callout_hdr": "🔁 पुनरावृत्ति संकेत — {n} सक्रिय पुनरावृत्ति(याँ) मिलीं",
        "rec_callout_body": "पहले सुलझाई गई घटनाओं से मिलती-जुलती नई शिकायतें प्राप्त हुई हैं। संभव है कि पिछला उपाय केवल ऊपरी लक्षण पर था। <strong>विश्लेषण → पुनरावृत्ति ट्रैकर</strong> में विवरण देखें।",

        # Submit Complaint
        "sub_title": "📝 नई शिकायत दर्ज करें",
        "sub_sub": "समस्या का विवरण दर्ज करें। GrievanceIQ दोहराव की जाँच करता है, श्रेणी तय करता है, और सक्रिय घटनाओं व पुराने समाधानों से मिलान करता है।",
        "sub_sec1": "1. समस्या का विवरण (अनिवार्य)",
        "sub_lbl_title": "शिकायत का शीर्षक *",
        "sub_ph_title": "उदा., ब्लॉक B की कक्षाओं में वाई-फ़ाई बार-बार बंद हो रहा है",
        "sub_help_title": "संक्षिप्त शीर्षक लिखें (कम से कम 5 अक्षर)।",
        "sub_lbl_desc": "विस्तृत विवरण *",
        "sub_ph_desc": "समस्या कब शुरू हुई, कौन प्रभावित है, और क्या यह पहले भी हो चुकी है—स्पष्ट लिखें।",
        "sub_help_desc": "सटीक समूहीकरण और सारांश के लिए कम से कम 20 अक्षर लिखें।",
        "sub_sec2": "2. स्थान, श्रेणी और गंभीरता",
        "sub_lbl_loc": "स्थान / ब्लॉक *",
        "sub_lbl_cloc": "विशिष्ट कक्ष या अन्य स्थान (वैकल्पिक)",
        "sub_ph_cloc": "उदा., लैब 304, ब्लॉक B कक्ष 202",
        "sub_help_cloc": "यदि यहाँ लिखा गया है, तो यह ऊपर चुने गए स्थान के स्थान पर लागू होगा।",
        "sub_lbl_cat": "श्रेणी (या एआई द्वारा स्वतः पहचानें)",
        "sub_auto_cat": "स्वतः पहचान (एआई तय करे)",
        "sub_help_cat": "स्वयं श्रेणी चुनें या स्वतः पहचान पर छोड़ दें।",
        "sub_lbl_sev": "गंभीरता *",
        "sub_help_sev": "कम: सामान्य · मध्यम: आंशिक बाधा · उच्च: बड़ी बाधा · अति गंभीर: सुरक्षा जोखिम या पूर्ण ठप",
        "sub_btn": "🚀 शिकायत दर्ज करें",
        "err_title_req": "शीर्षक अनिवार्य है।",
        "err_title_len": "शीर्षक कम से कम 5 अक्षरों का होना चाहिए।",
        "err_desc_req": "विवरण अनिवार्य है।",
        "err_desc_len": "विवरण कम से कम 20 अक्षरों का होना चाहिए।",
        "dup_warn": "⚠️ दोहरी प्रविष्टि रोकी गई: इसी विवरण और स्थान (**{loc}**) की एक सक्रिय शिकायत (**{code}**: *{title}*) पहले से दर्ज है।",
        "sub_spinner": "शिकायत का विश्लेषण और समाधान स्मृति की जाँच हो रही है...",
        "sub_success": "✅ शिकायत **{code}** सफलतापूर्वक दर्ज हो गई है।",
        "ai_card_hdr": "🧠 एआई विश्लेषण",
        "ai_summary_lbl": "सारांश:",
        "ai_cat_lbl": "श्रेणी:",
        "ai_dept_lbl": "विभाग:",
        "ai_sev_lbl": "सुझाई गई गंभीरता:",
        "ai_loc_lbl": "पहचाना गया स्थान:",
        "ai_kw_lbl": "मुख्य शब्द:",
        "ai_rel_lbl": "संभावित संबंधित समस्या:",
        "ai_obs_hdr": "📌 प्रत्यक्ष प्रमाण (तथ्य)",
        "ai_hyp_hdr": "🔬 एआई परिकल्पना (पुष्ट नहीं)",
        "ai_conf_lbl": "विश्वास स्तर:",
        "ai_prev_lbl": "निवारक सुझाव:",
        "rec_alert_hdr": "⚠ संभावित पुनरावृत्ति मिली — {pct}% समानता",
        "rec_alert_body": "<strong>⚠ संभावित पुनरावृत्ति का संकेत। पिछले समाधान के बाद समान शिकायतें दोबारा आई हैं। मूल घटना की पुनः जाँच आवश्यक हो सकती है।</strong><br>मेल खाने वाली घटना: <strong>घटना #{iid}: {ititle}</strong> — पिछला समाधान: <em>\"{prev}\"</em>।",
        "rec_why_hdr": "🔎 प्रणाली ने इसे संभावित पुनरावृत्ति क्यों माना:",
        "rec_prev_hdr": "🗂 पिछला समाधान रिकॉर्ड:",
        "rec_tl_hdr": "🗓 घटना एवं समाधान समयरेखा:",
        "rec_next_hdr": "🧭 अगली जाँच के सुझाव (परिकल्पनाएँ — पुष्ट कारण नहीं):",
        "rec_next_intro": "चूँकि पिछला समाधान समस्या को स्थायी रूप से नहीं रोक सका, इसलिए आगे इन बिंदुओं की जाँच पर विचार करें:",
        "rel_hdr": "🔗 प्रणाली में मिली संबंधित शिकायतें ({n}):",
        "rel_cluster_msg": "🔗 <strong>संभावित संबंधित घटना मिली।</strong> यह शिकायत <strong>घटना #{iid}: {ititle}</strong> में दर्ज <strong>{cnt} मौजूदा शिकायत(ओं)</strong> से जुड़ी हो सकती है (समानता: <strong>{pct}%</strong> — {reason})।",
        "rel_match": "मिलान",
        "rel_auto_linked": "📎 घटना #{inc_id} से स्वतः जोड़ा गया (50% से अधिक समानता)।",
        "rel_linked_sim": "📎 <strong>घटना #{inc_id}</strong> से स्वतः जोड़ा गया (समानता {pct}%)",
        "no_rel_msg": "ℹ कोई मिलती-जुलती पुरानी शिकायत या सुलझी घटना नहीं मिली। यह एक नई अलग समस्या हो सकती है।",
        "rec_cat_match": "✅ श्रेणी मेल खाती है",
        "rec_cat_diff": "⚠ अलग श्रेणी",
        "rec_loc_exact": "✅ सटीक स्थान मिलान ({loc})",
        "rec_loc_partial": "🟡 निकटवर्ती/भवन मिलान ({loc})",
        "rec_loc_none": "⚠ अलग स्थान",
        "rec_kw_fallback": "अर्थ/संदर्भ समानता",
        "rec_fix_notes": "सुधार का विवरण:",
        "rec_handled_by": "संभालने वाला:",
        "rec_res_date": "समाधान तिथि:",
        "rec_action_lbl": "की गई कार्रवाई:",

        # All Complaints
        "all_title": "📋 सभी शिकायतें",
        "all_sub": "दर्ज शिकायतों को खोजें, फ़िल्टर करें और स्थिति बदलें। गंभीरता तात्कालिकता दर्शाती है; स्थिति समाधान प्रगति दिखाती है।",
        "all_search": "🔍 शिकायत खोजें",
        "all_search_ph": "शीर्षक, विवरण, स्थान, आईडी (GRV-0001) या विभाग से खोजें…",
        "all_filter_status": "स्थिति से फ़िल्टर करें",
        "all_filter_cat": "श्रेणी से फ़िल्टर करें",
        "all_showing": "कुल <strong>{n}</strong> शिकायत(ें) दिख रही हैं",
        "all_empty": "आपके खोज या फ़िल्टर से कोई शिकायत मेल नहीं खाती। फ़िल्टर हटाएँ या साइडबार से डेमो मोड लोड करें।",
        "all_upd_status": "स्थिति बदलें",
        "all_upd_dept": "सौंपा गया विभाग",
        "all_save": "सहेजें",
        "all_saved": "अद्यतन हो गया!",
        "all_cluster_fmt": "घटना #{id}: {title}",
        "all_unassigned": "अभी किसी समूह से संबद्ध नहीं",
        "all_sev_lbl": "गंभीरता",
        "all_st_lbl": "स्थिति",
        "all_ai_sum": "एआई सारांश:",
        "all_desc": "विवरण:",
        "all_loc": "स्थान:",
        "all_cat_lbl": "श्रेणी:",
        "all_dept": "विभाग:",
        "all_cluster": "संबद्ध घटना समूह:",
        "all_meta": "शिकायत आईडी: {code} · दर्ज तिथि: {date}",

        # Incidents
        "inc_title": "⚡ घटना समूह एवं समाधान",
        "inc_sub": "एक जैसी शिकायतों के समूह की समीक्षा करें, समूह की पुष्टि करें, मूल कारण जाँचें और समाधान दर्ज करें।",
        "inc_guide": "स्थिति मार्गदर्शिका: 🔵 सक्रिय (नई) · 🔎 जाँचाधीन · ✅ समाधान हो चुका · 🔁 पुनरावृत्ति (समस्या लौटी) · 🔓 पुनः खोली गई",
        "inc_slider": "समानता सीमा (अधिक मान = अधिक सख्त समूहीकरण)",
        "inc_scan": "🔍 असंबद्ध शिकायतों ({n}) में समूह खोजें",
        "inc_no_cand": "वर्तमान समानता सीमा के ऊपर कोई नया शिकायत समूह नहीं मिला।",
        "inc_cand_hdr": "🧩 संभावित नए समूह मिले (समीक्षा के लिए तैयार)",
        "inc_create_cand": "➕ घटना समूह बनाएँ और पुष्टि करें",
        "inc_overview": "घटना समूह सारांश तालिका",
        "inc_filter": "घटना स्थिति से फ़िल्टर करें",
        "inc_confirm": "✅ समूह की पुष्टि करें",
        "inc_investigate": "🔎 जाँचाधीन चिह्नित करें",
        "inc_reopen": "🔓 घटना पुनः खोलें",
        "inc_rci_hdr": "🧠 मूल-कारण विश्लेषण",
        "inc_uncert": "⚠️ <strong>अनिश्चितता सूचना:</strong> ये शिकायत पाठ के आधार पर निकाली गई एल्गोरिथमिक परिकल्पनाएँ हैं, पुष्ट तथ्य नहीं। इन्हें जाँच के शुरुआती बिंदु के रूप में देखें।",
        "inc_ai_btn": "✨ एआई समूह विश्लेषण चलाएँ",
        "inc_linked_hdr": "📋 संबद्ध शिकायतें ({n})",
        "inc_tl_hdr": "🗂 समाधान स्मृति एवं समयरेखा",
        "inc_resolve_hdr": "✅ समाधान दर्ज करें",
        "inc_action_lbl": "की गई कार्रवाई *",
        "inc_dept_lbl": "समाधान करने वाला विभाग / व्यक्ति (वैकल्पिक)",
        "inc_date_lbl": "समाधान तिथि",
        "inc_fup_lbl": "फ़ॉलो-अप स्थिति",
        "inc_notes_lbl": "समाधान नोट्स (वास्तव में क्या ठीक किया गया)",
        "inc_mark_res": "✅ समाधान पूर्ण चिह्नित करें",

        # Insights
        "ins_title": "💡 विश्लेषण — मूल-कारण बुद्धिमत्ता एवं पुनरावृत्ति ट्रैकर",
        "ins_sub": "एआई द्वारा सुझाई गई मूल-कारण परिकल्पनाएँ देखें और सुलझाई गई घटनाओं की पुनरावृत्ति पर नज़र रखें।",
        "ins_tab_rci": "🧠 मूल-कारण विश्लेषण",
        "ins_tab_rec": "🔁 पुनरावृत्ति ट्रैकर",
        "rci_warn": "⚠️ <strong>परिकल्पना एवं प्रमाण मानक:</strong> मूल-कारण विवरण डेटाबेस की वास्तविक शिकायतों पर आधारित विश्लेषणात्मक परिकल्पनाएँ हैं — <strong>पुष्ट तथ्य नहीं</strong>। बंद करने से पहले स्थल पर सत्यापन अवश्य करें।",
        "rci_select": "विश्लेषण के लिए घटना समूह चुनें",
        "rci_refresh": "✨ विश्लेषण चलाएँ / ताज़ा करें",
        "rci_s1": "1️⃣ क्या हो रहा है?",
        "rci_s2": "2️⃣ इसके समर्थन में क्या प्रमाण हैं?",
        "rci_s3": "3️⃣ इसका संभावित कारण क्या हो सकता है?",
        "rci_s4": "4️⃣ एआई कितना आश्वस्त है?",
        "rci_s5": "5️⃣ विभाग को आगे क्या करना चाहिए?",
        "rci_hyp_lbl": "संभावित मूल कारण (एआई परिकल्पना — पुष्ट नहीं)",
        "rci_alt_lbl": "अन्य संभावित कारण:",
        "rci_resp_lbl": "जिम्मेदार विभाग:",
        "rci_inv_lbl": "सुझाई गई जाँच:",
        "rci_prev_lbl": "निवारक कार्रवाई:",
        "rec_info": "<strong>समाधान स्मृति कैसे काम करती है:</strong> जब किसी घटना का समाधान दर्ज होता है, GrievanceIQ उस कार्रवाई को सहेजता है। यदि बाद में वैसी ही शिकायतें आती हैं, तो यह पुनरावृत्ति संकेत दिखाता है। पुनरावृत्ति संकेत का अर्थ पुष्ट कारण नहीं है—यह गहन जाँच का संकेत है।",
        "rec_no_hist": "ℹ️ <strong>पर्याप्त ऐतिहासिक डेटा उपलब्ध नहीं है।</strong> अभी तक किसी घटना समूह का समाधान दर्ज नहीं हुआ है। समाधान दर्ज होने के बाद पुनरावृत्ति निगरानी स्वतः शुरू हो जाएगी।",
        "rec_reopened_hdr": "🔓 पुनः खोली गई घटनाएँ",
        "rec_active_hdr": "🚨 सक्रिय पुनरावृत्तियाँ",
        "rec_holding": "✅ कोई सक्रिय पुनरावृत्ति नहीं है। पहले सुलझाए गए सभी मामले स्थिर हैं।",
        "rec_ledger_hdr": "📚 समाधान स्मृति पंजिका (लेजर)",

        # About
        "about_title": "ℹ️ GrievanceIQ के बारे में",
        "about_sub": "<strong>हम केवल शिकायतें बंद नहीं करते, उनके पीछे के मूल कारणों का समाधान करते हैं।</strong> जानें कि यह प्रणाली किसके लिए है और कैसे कार्य करती है।",
        "about_purpose_hdr": "उद्देश्य",
        "about_purpose_body": "सेवा और रखरखाव टीमों को अक्सर एक ही समस्या के बारे में अलग-अलग शब्दों में कई शिकायतें मिलती हैं—या अस्थायी सुधार के बाद मामला बंद कर दिया जाता है और कुछ सप्ताह बाद वही समस्या लौट आती है। GrievanceIQ संबंधित शिकायतों को जोड़ता है, प्रमाण के साथ संभावित कारण दिखाता है और पुराने समाधानों को याद रखता है।",
        "about_users_hdr": "लक्षित उपयोगकर्ता",
        "about_users_body": (
            "- **प्रशासन एवं संचालन अधिकारी:** शिकायतों की संख्या, गंभीरता और बार-बार होने वाली बाधाओं की निगरानी के लिए।\n"
            "- **रखरखाव एवं परिसर टीमें:** संबंधित शिकायतों को समूहीकृत करने, जाँच ट्रैक करने और वास्तविक सुधार दर्ज करने के लिए।\n"
            "- **आईटी एवं तकनीकी सहायता दल:** नेटवर्क/उपकरण की उन पुनरावृत्तियों को पकड़ने के लिए जहाँ केवल रीस्टार्ट स्थायी हल नहीं था।"
        ),
        "about_wf_hdr": "शिकायत से समाधान तक की कार्यप्रणाली",
        "about_wf_body": (
            "1. **शिकायत पंजीकरण:** सत्यापित फ़ॉर्म दोहरी प्रविष्टि रोकता है, श्रेणी व विभाग तय करता है और SQLite में अद्वितीय आईडी (`GRV-XXXX`) सहेजता है।\n"
            "2. **अर्थपूर्ण समूहीकरण (क्लस्टरिंग):** नई शिकायतों की तुलना शब्द-अर्थ, अक्षर समूह, स्थान और श्रेणी के आधार पर पुरानी शिकायतों से की जाती है।\n"
            "3. **मूल-कारण विश्लेषण:** एकत्रित समूह में *डेटाबेस प्रमाण* को *एआई परिकल्पनाओं* से अलग दिखाया जाता है (जेमिनी एपीआई उपलब्ध होने पर, अन्यथा स्पष्ट डेमो/फ़ॉलबैक मोड)।\n"
            "4. **समाधान स्मृति:** जब प्रशासक किसी घटना का समाधान दर्ज करता है, तो की गई कार्रवाई, विभाग, तिथि और नोट्स सुरक्षित हो जाते हैं।\n"
            "5. **पुनरावृत्ति पहचान एवं पुनः खोलना:** भविष्य की शिकायतों की तुलना सुलझे मामलों से होती है। समान शिकायत लौटने पर चेतावनी दिखती है और घटना पुनः खोली जा सकती है।"
        ),
        "about_notice_hdr": "सेवा एवं डेटा पारदर्शिता सूचना",
        "about_notice_body": "GrievanceIQ एक स्वतंत्र सॉफ्टवेयर प्रणाली है और यह किसी भी सरकारी विभाग से आधिकारिक रूप से संबद्ध या संचालित नहीं है। कृपया अनावश्यक व्यक्तिगत पहचान संख्या दर्ज न करें; केवल समस्या का विवरण पर्याप्त है।",
    },
}

STATUS_HI = {
    "Open": "लंबित",
    "In Progress": "प्रगति पर",
    "Resolved": "समाधान हो चुका",
    "Closed": "बंद",
    "Active": "सक्रिय",
    "Investigating": "जाँचाधीन",
    "Recurrence": "पुनरावृत्ति",
    "Reopened": "पुनः खोली गई",
}

SEVERITY_HI = {
    "Low": "कम",
    "Medium": "मध्यम",
    "High": "उच्च",
    "Critical": "अति गंभीर",
}

CATEGORY_HI = {
    "All": "सभी",
    "Wi-Fi/network": "वाई-फ़ाई / नेटवर्क",
    "Water supply": "जल आपूर्ति",
    "Electricity": "विद्युत / बिजली",
    "Classroom equipment": "कक्षा उपकरण",
    "Cleanliness": "स्वच्छता",
    "Hostel maintenance": "छात्रावास रखरखाव",
    "Transport": "परिवहन",
    "Other facilities": "अन्य सुविधाएँ",
    "Internet/WiFi": "वाई-फ़ाई / इंटरनेट",
    "Electrical": "विद्युत",
    "Plumbing": "नलसाज़ी / पानी",
    "Structural": "भवन संरचना",
    "Noise": "शोर",
    "Pest": "कीट नियंत्रण",
    "Safety": "सुरक्षा",
    "Other": "अन्य",
}

CONF_HI = {
    "High": "उच्च",
    "Medium": "मध्यम",
    "Moderate": "मध्यम",
    "Low": "कम",
    "Speculative": "अनुमानित",
    "Insufficient evidence": "अपर्याप्त प्रमाण",
}


def t(key: str, lang: str = "en", **kwargs) -> str:
    lang_dict = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    text = lang_dict.get(key, TRANSLATIONS["en"].get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def tr_status(val: str, lang: str = "en") -> str:
    if lang == "hi":
        return STATUS_HI.get(val, val)
    return val


def tr_severity(val: str, lang: str = "en") -> str:
    if lang == "hi":
        return SEVERITY_HI.get(val, val)
    return val


def tr_category(val: str, lang: str = "en") -> str:
    if lang == "hi":
        return CATEGORY_HI.get(val, val)
    return val


def tr_confidence(val: str, lang: str = "en") -> str:
    if lang == "hi":
        return CONF_HI.get(val, val)
    return val
