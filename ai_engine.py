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


# ── Root-Cause Intelligence (10-field structured cluster analysis) ─────────────

_IMPACT_BY_CATEGORY = {
    "Internet/WiFi": "Disruption to online exams, classes, lab coursework, and faculty/student productivity.",
    "Electrical": "Safety hazard (fire/shock risk), disruption to hostel living conditions, and equipment damage.",
    "Plumbing": "Water wastage, slippery floor/fall hazards, hygiene degradation, and structural dampness.",
    "Cleanliness": "Sanitation & health risks (illness, pests) and degraded campus dining/living conditions.",
    "Structural": "Progressive building deterioration, water ingress damage, and potential safety hazards.",
    "Noise": "Sleep disruption, reduced academic focus during study/exam periods, and student grievances.",
    "Pest": "Vector-borne health risks, food contamination, and hostel/canteen dissatisfaction.",
    "Safety": "Direct risk of physical injury, security exposure, and institutional liability.",
    "Other": "Ongoing operational friction and repeat complaint volume for campus maintenance teams.",
}


def _build_fallback_rci(
    incident: Dict[str, Any],
    complaints: List[Dict[str, Any]],
    resolution_history: Optional[List[Dict[str, Any]]] = None,
    error_note: Optional[str] = None,
) -> Dict[str, Any]:
    count = len(complaints)
    cat = incident.get("category", "Other")
    loc = incident.get("location", "Campus")
    dept = sim.map_department(cat)

    dates = sorted([c["created_at"][:10] for c in complaints if c.get("created_at")])
    first_dt = dates[0] if dates else (incident.get("created_at") or "")[:10]
    last_dt = dates[-1] if dates else (incident.get("updated_at") or "")[:10]

    unique_locs = sorted({c.get("location", loc) for c in complaints})
    crit_high = sum(1 for c in complaints if c.get("severity") in ("Critical", "High"))
    rec_count = incident.get("recurrence_count", 0) or (1 if incident.get("status") == "Recurrence" else 0)

    evidence = [
        f"{count} linked complaint(s) recorded under Incident #{incident['id']}.",
        f"Reports concentrated in: {', '.join(unique_locs[:3])}.",
        f"Time span of reports: {first_dt} to {last_dt}." if first_dt and last_dt else "Timestamps recorded in SQLite.",
    ]
    if crit_high:
        evidence.append(f"{crit_high} of {count} complaint(s) rated High or Critical severity.")
    for c in complaints[:3]:
        evidence.append(f"Complaint #{c['id']} ({c['created_at'][:10]}): \"{c['title']}\" — {c['description'][:90]}...")
    if resolution_history:
        last_res = resolution_history[0]
        evidence.append(
            f"Prior resolution ({last_res['resolved_at'][:10]} by {last_res['resolved_by']}): "
            f"\"{last_res['action_taken'][:100]}\" — recurred={bool(last_res.get('recurred'))}."
        )

    hyps = sim.generate_root_cause_hypotheses(complaints)
    if count >= 2 or rec_count > 0:
        primary_cause = f"Probable: {hyps[0]['hypothesis']}" if hyps else f"Probable: Shared {cat.lower()} infrastructure or process issue in {loc}."
        alt_causes = [h["hypothesis"] for h in hyps[1:3]] if len(hyps) > 1 else [
            f"Localized hardware/fixture wear in {loc}",
            "Incomplete prior maintenance or unverified fix",
        ]
        confidence = "High" if (count >= 3 and rec_count > 0) else ("Medium" if count >= 2 else "Low")
        conf_expl = (
            f"Simulated fallback assessment based on {count} corroborating complaint(s)"
            + (f" and {rec_count} recurrence event(s)" if rec_count else "")
            + "; physical inspection is required to confirm."
        )
    else:
        primary_cause = "Insufficient evidence to determine a probable root cause (only 1 report so far)."
        alt_causes = [h["hypothesis"] for h in hyps[:2]] if hyps else ["Isolated one-off fault", "Early-stage recurring issue"]
        confidence = "Low"
        conf_expl = "Only a single complaint is linked to this cluster; more evidence or inspection is needed."

    followups = sim.suggest_followup_investigations(
        cat,
        resolution_history[0]["action_taken"] if resolution_history else "",
    )

    observed_pattern = (
        f"{count} {cat} complaint(s) concentrated around {loc} between {first_dt} and {last_dt}"
        + (f", with {rec_count} recurrence(s) after prior resolution." if rec_count else ".")
    )

    return {
        "source": "fallback",
        "source_label": "Demo / Fallback Mode (Simulated Insights)",
        "problem_summary": f"{incident['title']} — {count} complaint(s) affecting {loc} ({cat}).",
        "observed_pattern": observed_pattern,
        "supporting_evidence": evidence,
        "probable_root_cause": primary_cause,
        "confidence_level": confidence,
        "confidence_explanation": conf_expl,
        "alternative_possible_causes": alt_causes,
        "recommended_investigation": followups[:3],
        "preventive_action": (
            f"Audit shared {cat.lower()} infrastructure and maintenance logs in {loc} "
            "rather than performing isolated symptom-level fixes."
        ),
        "responsible_department": dept,
        "potential_impact": _IMPACT_BY_CATEGORY.get(cat, _IMPACT_BY_CATEGORY["Other"]),
        "error_note": error_note,
    }


def validate_root_cause_intelligence(raw: Any, fallback: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        return fallback

    def _s(key: str, default: str) -> str:
        v = raw.get(key)
        return v.strip() if isinstance(v, str) and v.strip() else default

    def _lst(key: str, default: List[str], limit: int = 6) -> List[str]:
        v = raw.get(key)
        if isinstance(v, list):
            cleaned = [str(x).strip() for x in v if isinstance(x, (str, int, float)) and str(x).strip()]
            return cleaned[:limit] if cleaned else default
        return default

    conf = _s("confidence_level", fallback["confidence_level"])
    if conf not in ("Low", "Medium", "High"):
        conf = fallback["confidence_level"]

    cause = _s("probable_root_cause", fallback["probable_root_cause"])
    if not cause.lower().startswith(("probable", "insufficient")):
        cause = f"Probable: {cause}"

    return {
        "source": "gemini",
        "source_label": f"Gemini AI ({GEMINI_MODEL})",
        "problem_summary": _s("problem_summary", fallback["problem_summary"]),
        "observed_pattern": _s("observed_pattern", fallback["observed_pattern"]),
        "supporting_evidence": _lst("supporting_evidence", fallback["supporting_evidence"], limit=7),
        "probable_root_cause": cause,
        "confidence_level": conf,
        "confidence_explanation": _s("confidence_explanation", fallback["confidence_explanation"]),
        "alternative_possible_causes": _lst("alternative_possible_causes", fallback["alternative_possible_causes"], limit=4),
        "recommended_investigation": _lst("recommended_investigation", fallback["recommended_investigation"], limit=5),
        "preventive_action": _s("preventive_action", fallback["preventive_action"]),
        "responsible_department": _s("responsible_department", fallback["responsible_department"]),
        "potential_impact": _s("potential_impact", fallback["potential_impact"]),
        "error_note": None,
    }


def _call_gemini_rci_json(prompt: str) -> Dict[str, Any]:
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
                    "problem_summary": {"type": "STRING"},
                    "observed_pattern": {"type": "STRING"},
                    "supporting_evidence": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "probable_root_cause": {"type": "STRING"},
                    "confidence_level": {"type": "STRING", "enum": ["Low", "Medium", "High"]},
                    "confidence_explanation": {"type": "STRING"},
                    "alternative_possible_causes": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "recommended_investigation": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "preventive_action": {"type": "STRING"},
                    "responsible_department": {"type": "STRING"},
                    "potential_impact": {"type": "STRING"},
                },
                "required": [
                    "problem_summary", "observed_pattern", "supporting_evidence",
                    "probable_root_cause", "confidence_level", "confidence_explanation",
                    "alternative_possible_causes", "recommended_investigation",
                    "preventive_action", "responsible_department", "potential_impact",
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
        with urllib.request.urlopen(req, timeout=18) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except Exception:
        raise RuntimeError("Gemini Root-Cause Intelligence request failed") from None


def generate_root_cause_intelligence(
    incident: Dict[str, Any],
    complaints: List[Dict[str, Any]],
    resolution_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Generates a full 10-point Root-Cause Intelligence report for an incident cluster
    using real database records. Never presents AI hypotheses as confirmed facts.
    """
    fallback = _build_fallback_rci(incident, complaints, resolution_history)
    if not is_gemini_configured() or not complaints:
        return fallback

    comp_lines = [
        f"- #{c['id']} [{c['severity']}] ({c['created_at'][:10]}, {c['location']}): {c['title']} — {c['description'][:200]}"
        for c in complaints[:10]
    ]
    res_lines = [
        f"- {h['resolved_at'][:10]} ({h['resolved_by']}): {h['action_taken']} | recurred={bool(h.get('recurred'))}"
        for h in (resolution_history or [])[:4]
    ]

    prompt = f"""You are GrievanceIQ's Root-Cause Intelligence analyst for college administration and maintenance teams.
Analyze the following real incident cluster from the database and return structured JSON.

STRICT RULES:
- Use ONLY the facts provided below. Never invent complaints, dates, or confirmed causes.
- Frame probable_root_cause as a hypothesis (e.g. "Probable: ..."), NEVER as a verified fact.
- If there is only 1 vague complaint or insufficient evidence, state "Insufficient evidence" in probable_root_cause and set confidence_level to "Low".
- confidence_level must be exactly one of: Low, Medium, High.

INCIDENT #{incident['id']}: {incident['title']}
- Category: {incident['category']}
- Location: {incident['location']}
- Status: {incident['status']}
- Recurrence Count: {incident.get('recurrence_count', 0)}

COMPLAINTS ({len(complaints)}):
{chr(10).join(comp_lines)}

RESOLUTION HISTORY:
{chr(10).join(res_lines) if res_lines else 'None recorded yet'}
"""

    try:
        raw = _call_gemini_rci_json(prompt)
        return validate_root_cause_intelligence(raw, fallback)
    except Exception as exc:
        fallback["error_note"] = f"Gemini unavailable ({exc}); using Demo / Fallback Mode."
        return fallback
