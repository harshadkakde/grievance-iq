"""
GrievanceIQ - AI Intelligence Engine
Uses the Gemini API (via REST) when GEMINI_API_KEY is configured in .env,
and falls back cleanly to a clearly labeled deterministic Fallback Mode
when no API key is set or if an API call fails.
"""
import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

import similarity as sim

load_dotenv()

VALID_CATEGORIES = [
    "Electrical", "Plumbing", "Structural", "Cleanliness",
    "Internet/WiFi", "Noise", "Pest", "Safety", "Other",
]
VALID_SEVERITIES = ["Low", "Medium", "High", "Critical"]
VALID_CONFIDENCE = ["High", "Moderate", "Low", "Insufficient evidence"]

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)


def _get_api_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def is_gemini_configured() -> bool:
    return bool(_get_api_key())


def get_ai_mode_status() -> Dict[str, str]:
    if is_gemini_configured():
        return {
            "mode": "gemini",
            "label": "Gemini AI Active",
            "detail": f"Using {GEMINI_MODEL} with structured JSON validation",
        }
    return {
        "mode": "fallback",
        "label": "Demo / Fallback Mode (Simulated Insights)",
        "detail": "No GEMINI_API_KEY found — using deterministic rule-based insights",
    }


def _extract_location_entity(text: str, selected_location: str) -> str:
    """Extracts room/block/floor entities mentioned in text, or falls back to selected location."""
    patterns = [
        r"\b(?:lab|room|block|floor|hostel|hall|wing|building)\s*[a-z0-9\-]+\b",
        r"\b[0-9]{1,2}(?:st|nd|rd|th)\s+floor\b",
    ]
    matches: List[str] = []
    for pat in patterns:
        for m in re.findall(pat, text, flags=re.IGNORECASE):
            cleaned = m.strip()
            if cleaned.lower() not in [x.lower() for x in matches]:
                matches.append(cleaned)
    if matches:
        return ", ".join(matches[:3])
    return selected_location if selected_location and selected_location != "Other" else "Not specified"


def _build_fallback_complaint_analysis(
    title: str,
    description: str,
    location: str,
    user_category: Optional[str] = None,
    related_complaints: Optional[List[Dict]] = None,
    recurrence_match: Optional[Dict] = None,
    error_note: Optional[str] = None,
) -> Dict[str, Any]:
    """Deterministic fallback analysis clearly labeled as simulated/fallback insights."""
    if user_category and user_category in VALID_CATEGORIES:
        category = user_category
    else:
        category, _ = sim.classify_category(title, description)

    department = sim.map_department(category)
    tokens = sim.tokenize(f"{title} {description}")
    keywords: List[str] = []
    for t in tokens:
        if t not in keywords:
            keywords.append(t)
        if len(keywords) >= 6:
            break

    text_lower = f"{title} {description}".lower()
    if any(w in text_lower for w in ("spark", "fire", "hazard", "broken railing", "exam", "no electricity", "sick", "critical")):
        severity_suggestion = "Critical"
    elif any(w in text_lower for w in ("outage", "down", "leakage", "blocked", "overflowing", "urgent", "again")):
        severity_suggestion = "High"
    elif any(w in text_lower for w in ("slow", "noise", "loud", "morning")):
        severity_suggestion = "Medium"
    else:
        severity_suggestion = "Low"

    location_entity = _extract_location_entity(f"{title} {description}", location)
    summary = sim.generate_complaint_summary(title, description, location, category)

    observed = [
        f"Reported title: '{title.strip()}' at '{location}'",
        f"Extracted keywords: {', '.join(keywords[:5]) if keywords else 'none'}",
    ]
    if related_complaints:
        observed.append(f"{len(related_complaints)} related complaint(s) already exist in the database")
    if recurrence_match:
        inc = recurrence_match["incident"]
        observed.append(
            f"Matches previously resolved Incident #{inc['id']} ({inc['title']}) at {int(recurrence_match['score'] * 100)}% similarity"
        )

    if recurrence_match:
        possible_related = f"Recurrence of Incident #{recurrence_match['incident']['id']}: {recurrence_match['incident']['title']}"
    elif related_complaints:
        top = related_complaints[0]["complaint"]
        possible_related = f"Similar to Complaint #{top['id']}: {top['title']} ({int(related_complaints[0]['score'] * 100)}% match)"
    else:
        possible_related = "No closely related issue found yet"

    # Require sufficient evidence (e.g. related cluster or detailed multi-symptom description)
    evidence_count = 1 + (len(related_complaints) if related_complaints else 0)
    if evidence_count >= 2 or recurrence_match:
        hyps = sim.generate_root_cause_hypotheses(
            [{"id": 0, "title": title, "description": description, "category": category, "location": location}]
            + ([r["complaint"] for r in related_complaints[:3]] if related_complaints else [])
        )
        top_hyp = hyps[0]["hypothesis"] if hyps else "Systemic maintenance backlog"
        probable_root_cause = f"Probable: {top_hyp}"
        confidence = "Moderate" if evidence_count >= 2 else "Low"
        confidence_explanation = (
            f"Simulated fallback insight based on {evidence_count} matching complaint(s) "
            f"and {category} pattern rules; physical inspection still required."
        )
    else:
        probable_root_cause = "Insufficient evidence"
        confidence = "Insufficient evidence"
        confidence_explanation = (
            "Single isolated report without corroborating complaints or inspection logs; "
            "cannot infer a probable root cause yet."
        )

    followups = sim.suggest_followup_investigations(category)
    preventive_action = followups[0] if followups else "Inspect the affected area and log findings before closing."

    return {
        "source": "fallback",
        "source_label": "Demo / Fallback Mode (Simulated Insights)",
        "summary": summary,
        "category": category,
        "department": department,
        "keywords": keywords,
        "severity_suggestion": severity_suggestion,
        "location_entity": location_entity,
        "possible_related_issue": possible_related,
        "probable_root_cause": probable_root_cause,
        "confidence": confidence,
        "confidence_explanation": confidence_explanation,
        "observed_evidence": observed,
        "preventive_action": preventive_action,
        "error_note": error_note,
    }


def validate_ai_analysis(raw: Any, fallback: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates and normalizes an AI JSON response against strict rules:
    - Never crashes on missing/bad fields
    - Enforces valid category, severity, and confidence enums
    - Ensures probable_root_cause is labeled 'Probable: ...' or 'Insufficient evidence'
    """
    if not isinstance(raw, dict):
        return fallback

    def _str(key: str, default: str) -> str:
        val = raw.get(key)
        return val.strip() if isinstance(val, str) and val.strip() else default

    category = _str("category", fallback["category"])
    if category not in VALID_CATEGORIES:
        category = fallback["category"]

    severity = _str("severity_suggestion", fallback["severity_suggestion"])
    if severity not in VALID_SEVERITIES:
        severity = fallback["severity_suggestion"]

    confidence = _str("confidence", fallback["confidence"])
    if confidence not in VALID_CONFIDENCE:
        confidence = fallback["confidence"]

    raw_kws = raw.get("keywords")
    if isinstance(raw_kws, list):
        keywords = [str(k).strip() for k in raw_kws if isinstance(k, (str, int, float)) and str(k).strip()][:6]
    else:
        keywords = fallback["keywords"]

    raw_obs = raw.get("observed_evidence")
    if isinstance(raw_obs, list):
        observed = [str(o).strip() for o in raw_obs if isinstance(o, str) and o.strip()][:5]
    else:
        observed = fallback["observed_evidence"]

    root_cause = _str("probable_root_cause", fallback["probable_root_cause"])
    if root_cause.lower().startswith("insufficient"):
        root_cause = "Insufficient evidence"
    elif not root_cause.lower().startswith("probable"):
        root_cause = f"Probable: {root_cause}"

    return {
        "source": "gemini",
        "source_label": f"Gemini AI ({GEMINI_MODEL})",
        "summary": _str("summary", fallback["summary"]),
        "category": category,
        "department": _str("department", sim.map_department(category)),
        "keywords": keywords or fallback["keywords"],
        "severity_suggestion": severity,
        "location_entity": _str("location_entity", fallback["location_entity"]),
        "possible_related_issue": _str("possible_related_issue", fallback["possible_related_issue"]),
        "probable_root_cause": root_cause,
        "confidence": confidence,
        "confidence_explanation": _str("confidence_explanation", fallback["confidence_explanation"]),
        "observed_evidence": observed or fallback["observed_evidence"],
        "preventive_action": _str("preventive_action", fallback["preventive_action"]),
        "error_note": None,
    }


def _call_gemini_json(prompt: str) -> Dict[str, Any]:
    """
    Calls the Gemini REST API requesting structured JSON output.
    Raises ValueError/RuntimeError on network, auth, or parse failure (never leaks API key).
    """
    api_key = _get_api_key()
    if not api_key:
        raise ValueError("GEMINI_API_KEY not configured")

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "summary": {"type": "STRING"},
                    "category": {"type": "STRING", "enum": VALID_CATEGORIES},
                    "department": {"type": "STRING"},
                    "keywords": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "severity_suggestion": {"type": "STRING", "enum": VALID_SEVERITIES},
                    "location_entity": {"type": "STRING"},
                    "possible_related_issue": {"type": "STRING"},
                    "probable_root_cause": {"type": "STRING"},
                    "confidence": {"type": "STRING", "enum": VALID_CONFIDENCE},
                    "confidence_explanation": {"type": "STRING"},
                    "observed_evidence": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "preventive_action": {"type": "STRING"},
                },
                "required": [
                    "summary", "category", "department", "keywords",
                    "severity_suggestion", "location_entity", "possible_related_issue",
                    "probable_root_cause", "confidence", "confidence_explanation",
                    "observed_evidence", "preventive_action",
                ],
            },
        },
    }

    req = urllib.request.Request(
        f"{GEMINI_ENDPOINT}?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Gemini API HTTP {exc.code}") from None
    except urllib.error.URLError:
        raise RuntimeError("Gemini API network/timeout error") from None
    except Exception:
        raise RuntimeError("Gemini API request failed") from None

    try:
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        raise RuntimeError("Gemini returned invalid JSON structure") from None


def analyze_complaint(
    title: str,
    description: str,
    location: str,
    user_category: Optional[str] = None,
    related_complaints: Optional[List[Dict]] = None,
    recurrence_match: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Analyzes a single complaint and returns validated structured intelligence.
    Automatically uses Gemini API if configured, or Fallback Mode otherwise.
    """
    fallback = _build_fallback_complaint_analysis(
        title=title,
        description=description,
        location=location,
        user_category=user_category,
        related_complaints=related_complaints,
        recurrence_match=recurrence_match,
    )

    if not is_gemini_configured():
        return fallback

    related_context = []
    for r in (related_complaints or [])[:3]:
        c = r["complaint"]
        related_context.append(
            f"- Complaint #{c['id']} ({c['category']} @ {c['location']}): {c['title']} [similarity {int(r['score']*100)}%]"
        )

    rec_context = "None"
    if recurrence_match:
        inc = recurrence_match["incident"]
        rec_context = f"Incident #{inc['id']} ({inc['title']}, {inc['category']} @ {inc['location']}) — similarity {int(recurrence_match['score']*100)}%"

    prompt = f"""You are GrievanceIQ, a college campus facility & administration incident intelligence analyst.
Analyze the following complaint strictly using ONLY the provided facts.

RULES:
- NEVER invent facts, dates, equipment models, or causes not supported by the input.
- Separate directly observed facts (observed_evidence) from hypotheses.
- probable_root_cause MUST start with "Probable: " if evidence supports a hypothesis, OR be exact string "Insufficient evidence" if this is a single vague report without enough corroboration.
- confidence must be one of: High, Moderate, Low, Insufficient evidence.
- category must be one of: {', '.join(VALID_CATEGORIES)}.
- severity_suggestion must be one of: Low, Medium, High, Critical.

COMPLAINT:
- Title: {title}
- Description: {description}
- Selected Location: {location}
- User Selected Category: {user_category or 'Auto-detect'}

CORROBORATING CONTEXT FROM DATABASE:
- Related complaints: {chr(10).join(related_context) if related_context else 'None found'}
- Matching resolved incident (recurrence check): {rec_context}
"""

    try:
        raw = _call_gemini_json(prompt)
        return validate_ai_analysis(raw, fallback)
    except Exception as exc:
        fallback["error_note"] = f"Gemini unavailable ({exc}); using Demo / Fallback Mode."
        return fallback


def analyze_incident_cluster(
    incident: Dict[str, Any],
    complaints: List[Dict[str, Any]],
    resolution_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Analyzes an entire incident cluster (multiple complaints + optional resolution history).
    """
    if not complaints:
        return _build_fallback_complaint_analysis(
            title=incident["title"],
            description=incident.get("root_cause") or incident["title"],
            location=incident["location"],
            user_category=incident["category"],
        )

    combined_desc = " ".join(c["description"] for c in complaints[:5])
    related_mock = [
        {"complaint": c, "score": c.get("similarity_score", 0.8)}
        for c in complaints[1:4]
    ]
    fallback = _build_fallback_complaint_analysis(
        title=incident["title"],
        description=combined_desc,
        location=incident["location"],
        user_category=incident["category"],
        related_complaints=related_mock,
    )

    if not is_gemini_configured():
        return fallback

    comp_lines = [
        f"- #{c['id']} [{c['severity']}] ({c['location']}): {c['title']} — {c['description'][:180]}"
        for c in complaints[:6]
    ]
    res_lines = [
        f"- Resolved on {h['resolved_at'][:10]} by {h['resolved_by']}: {h['action_taken']} (recurred={bool(h['recurred'])})"
        for h in (resolution_history or [])[:3]
    ]

    prompt = f"""You are GrievanceIQ, a campus incident intelligence analyst.
Analyze this incident cluster using ONLY the provided complaints and resolution history.

RULES:
- NEVER invent facts. Distinguish observed_evidence from hypotheses.
- probable_root_cause MUST start with "Probable: " or be exact string "Insufficient evidence".
- If previous resolutions failed/recurred, recommend a deeper preventive_action that does not repeat the failed fix.

INCIDENT #{incident['id']}: {incident['title']}
- Category: {incident['category']} | Location: {incident['location']} | Status: {incident['status']}

LINKED COMPLAINTS ({len(complaints)}):
{chr(10).join(comp_lines)}

RESOLUTION HISTORY:
{chr(10).join(res_lines) if res_lines else 'None recorded yet'}
"""

    try:
        raw = _call_gemini_json(prompt)
        return validate_ai_analysis(raw, fallback)
    except Exception as exc:
        fallback["error_note"] = f"Gemini unavailable ({exc}); using Demo / Fallback Mode."
        return fallback
