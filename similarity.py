"""
GrievanceIQ - Similarity Engine
Detects related complaints without heavy ML dependencies.
Uses TF-IDF-style keyword overlap + category/location matching.
Optionally upgrades to Gemini embeddings when API key is set.
"""
import re
import math
from collections import Counter
from typing import List, Dict, Tuple, Optional

# ── Text utilities ─────────────────────────────────────────────────────────────

STOPWORDS = {
    "the","a","an","is","in","on","at","to","for","of","and","or","with",
    "that","this","was","are","it","its","has","have","been","not","from",
    "our","we","they","by","be","i","my","me","there","their","which","also",
    "has","had","but","if","as","do","did","so","about","than","up","out"
}

def tokenize(text: str) -> List[str]:
    tokens = re.findall(r'[a-z]+', text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 2]


def tfidf_vector(tokens: List[str]) -> Dict[str, float]:
    freq = Counter(tokens)
    total = max(len(tokens), 1)
    return {w: c / total for w, c in freq.items()}


def cosine_similarity(v1: Dict, v2: Dict) -> float:
    shared = set(v1) & set(v2)
    if not shared:
        return 0.0
    dot = sum(v1[w] * v2[w] for w in shared)
    mag1 = math.sqrt(sum(x*x for x in v1.values()))
    mag2 = math.sqrt(sum(x*x for x in v2.values()))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


def compute_similarity(c1: Dict, c2: Dict) -> Tuple[float, str]:
    """
    Returns (score 0-1, reason_string).
    Weights: text 0.5, category 0.25, location 0.25
    """
    tokens1 = tokenize(c1['title'] + " " + c1['description'])
    tokens2 = tokenize(c2['title'] + " " + c2['description'])

    text_sim = cosine_similarity(tfidf_vector(tokens1), tfidf_vector(tokens2))

    cat_sim  = 1.0 if c1['category'].lower() == c2['category'].lower() else 0.0

    # Location: exact=1.0, partial (same building/block)=0.5, different=0.0
    loc1 = c1['location'].lower().strip()
    loc2 = c2['location'].lower().strip()
    if loc1 == loc2:
        loc_sim = 1.0
    else:
        # check for shared tokens
        loc_tokens1 = set(loc1.split())
        loc_tokens2 = set(loc2.split())
        overlap = loc_tokens1 & loc_tokens2
        loc_sim = 0.5 if overlap else 0.0

    score = 0.50 * text_sim + 0.25 * cat_sim + 0.25 * loc_sim

    # Build reason
    reasons = []
    if cat_sim == 1.0:
        reasons.append(f"same category ({c1['category']})")
    if loc_sim >= 0.5:
        reasons.append(f"same/nearby location ({c1['location']})")
    if text_sim > 0.3:
        # Find shared keywords
        shared = set(tokens1) & set(tokens2)
        kws = sorted(shared, key=lambda w: tfidf_vector(tokens1).get(w,0), reverse=True)[:5]
        reasons.append(f"shared keywords: {', '.join(kws)}")

    reason = "; ".join(reasons) if reasons else "content overlap"
    return round(score, 4), reason


SIMILARITY_THRESHOLD = 0.30   # complaints above this are "related"


def find_related_complaints(new_complaint: Dict, existing_complaints: List[Dict]) -> List[Dict]:
    """
    Returns list of dicts with keys: complaint, score, reason
    """
    results = []
    for c in existing_complaints:
        if c['id'] == new_complaint.get('id'):
            continue
        score, reason = compute_similarity(new_complaint, c)
        if score >= SIMILARITY_THRESHOLD:
            results.append({'complaint': c, 'score': score, 'reason': reason})
    results.sort(key=lambda x: x['score'], reverse=True)
    return results


# ── Root-cause hypothesis ──────────────────────────────────────────────────────

CATEGORY_HYPOTHESES = {
    "Electrical": [
        ("Overloaded circuit or aging wiring", 0.75),
        ("Faulty fixtures or loose connections", 0.60),
        ("Power supply instability from main panel", 0.45),
    ],
    "Plumbing": [
        ("Pipe corrosion or aging infrastructure", 0.70),
        ("Blockage due to debris accumulation", 0.65),
        ("Valve failure or pressure fluctuation", 0.50),
    ],
    "Structural": [
        ("Foundation settlement or water ingress", 0.65),
        ("Deferred maintenance leading to wear", 0.70),
        ("Construction defect or design flaw", 0.40),
    ],
    "Cleanliness": [
        ("Insufficient cleaning frequency for area load", 0.75),
        ("Understaffed housekeeping team", 0.60),
        ("Waste bin capacity mismatch with usage", 0.55),
    ],
    "Internet/WiFi": [
        ("AP overloaded due to high device density", 0.70),
        ("Backhaul bandwidth saturation", 0.60),
        ("Outdated firmware or hardware failure", 0.50),
    ],
    "Noise": [
        ("Policy enforcement gaps during restricted hours", 0.70),
        ("Structural sound insulation inadequacy", 0.55),
        ("Event scheduling conflict with study hours", 0.60),
    ],
    "Pest": [
        ("Waste management breach enabling access", 0.75),
        ("Structural gaps or unsealed entry points", 0.65),
        ("Standing water or food storage issues", 0.55),
    ],
    "Safety": [
        ("Inadequate lighting or signage", 0.65),
        ("Maintenance backlog on safety equipment", 0.70),
        ("Policy gaps or enforcement lapses", 0.55),
    ],
}

DEFAULT_HYPOTHESES = [
    ("Systemic maintenance backlog in affected area", 0.60),
    ("Operational process gap in facility management", 0.55),
    ("Resource allocation mismatch for area load", 0.50),
]


def generate_root_cause_hypotheses(complaints: List[Dict]) -> List[Dict]:
    """
    Generates ranked hypotheses with confidence and evidence pointers.
    Returns list of {hypothesis, confidence, evidence_count, evidence_snippets}
    """
    if not complaints:
        return []

    categories = [c['category'] for c in complaints]
    main_category = Counter(categories).most_common(1)[0][0]
    locations = [c['location'] for c in complaints]
    main_location = Counter(locations).most_common(1)[0][0]

    # Gather all keywords from descriptions
    all_tokens = []
    for c in complaints:
        all_tokens += tokenize(c['title'] + " " + c['description'])
    top_keywords = [w for w, _ in Counter(all_tokens).most_common(10)]

    base_hypotheses = CATEGORY_HYPOTHESES.get(main_category, DEFAULT_HYPOTHESES)

    # Boost confidence if many complaints
    volume_boost = min(0.15, len(complaints) * 0.03)

    result = []
    for hyp_text, base_conf in base_hypotheses:
        conf = min(0.95, base_conf + volume_boost)

        # Find supporting snippets
        snippets = []
        hyp_tokens = set(tokenize(hyp_text))
        for c in complaints:
            c_tokens = set(tokenize(c['description']))
            if hyp_tokens & c_tokens:
                snippets.append(f"[#{c['id']}] {c['description'][:80]}…")
                if len(snippets) >= 3:
                    break

        result.append({
            'hypothesis': hyp_text,
            'confidence': conf,
            'confidence_label': confidence_label(conf),
            'evidence_count': len(complaints),
            'top_keywords': top_keywords[:6],
            'location': main_location,
            'category': main_category,
            'evidence_snippets': snippets,
        })

    result.sort(key=lambda x: x['confidence'], reverse=True)
    return result


def confidence_label(conf: float) -> str:
    if conf >= 0.80:
        return "High"
    if conf >= 0.60:
        return "Moderate"
    if conf >= 0.40:
        return "Low"
    return "Speculative"


# ── Category Classification, Department Routing & Summary ──────────────────────

CATEGORY_KEYWORDS = {
    "Internet/WiFi": {"wifi", "wi-fi", "internet", "network", "router", "ap", "bandwidth", "slow", "disconnecting", "mbps", "lan", "ethernet", "ssid"},
    "Electrical": {"power", "electricity", "outage", "mcb", "trip", "tripping", "switchboard", "spark", "sparks", "wiring", "voltage", "fan", "light", "lights", "short"},
    "Plumbing": {"water", "leak", "leakage", "pipe", "drain", "drains", "blocked", "washroom", "toilet", "tap", "sink", "sewage", "plumbing"},
    "Cleanliness": {"garbage", "waste", "dirty", "unhygienic", "clean", "cleaning", "trash", "bin", "bins", "smell", "sanitation", "housekeeping", "kitchen"},
    "Structural": {"wall", "ceiling", "crack", "cracks", "roof", "floor", "door", "window", "tile", "plaster", "seepage"},
    "Noise": {"noise", "loud", "music", "disturbing", "sound", "party", "speaker"},
    "Pest": {"pest", "rat", "rats", "cockroach", "mosquito", "insects", "termite", "ant", "ants"},
    "Safety": {"safety", "railing", "broken", "hazard", "dark", "lighting", "cctv", "lock", "security", "fire", "exit", "emergency"},
}

DEPARTMENT_MAP = {
    "Internet/WiFi": "IT Infrastructure",
    "Electrical": "Electrical Maintenance",
    "Plumbing": "Plumbing & Water Works",
    "Cleanliness": "Housekeeping & Sanitation",
    "Structural": "Civil & Structural Works",
    "Noise": "Hostel & Campus Discipline",
    "Pest": "Pest Control & Sanitation",
    "Safety": "Campus Safety & Security",
    "Other": "General Administration",
}


def map_department(category: str) -> str:
    return DEPARTMENT_MAP.get(category, "General Administration")


def classify_category(title: str, description: str) -> Tuple[str, str]:
    """
    Classifies a complaint into a category using keyword scoring.
    Returns (category, method_label).
    """
    tokens = set(tokenize(f"{title} {description}"))
    best_cat = "Other"
    best_hits = 0
    for cat, kws in CATEGORY_KEYWORDS.items():
        hits = len(tokens & kws)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat, ("keyword match" if best_hits > 0 else "default fallback")


def generate_complaint_summary(title: str, description: str, location: str, category: str) -> str:
    """
    Generates a concise 1-line summary of the complaint.
    Uses fallback extractive summarization without requiring external APIs.
    """
    clean_desc = " ".join(description.strip().split())
    first_sentence = clean_desc.split(".")[0].strip()
    if len(first_sentence) > 110:
        first_sentence = first_sentence[:107].rstrip() + "..."
    return f"[{category} @ {location}] {title.strip()} — {first_sentence}"


# ── Recurrence detection ───────────────────────────────────────────────────────

RECURRENCE_THRESHOLD = 0.35

FOLLOWUP_INVESTIGATIONS = {
    "Internet/WiFi": [
        "Inspect network hardware health (router/switch thermal logs, port errors, power supply)",
        "Audit access-point capacity & concurrent client density during peak class/exam hours",
        "Test access-point RF coverage, channel interference, and dead zones in the affected block",
        "Review DHCP lease pool exhaustion, DNS timeouts, and upstream backhaul logs",
    ],
    "Electrical": [
        "Inspect main distribution board, MCB ratings, and phase load balance (not just a single breaker reset)",
        "Test for aging or degraded wiring insulation and loose busbar joints",
        "Audit unauthorized high-wattage appliance loads on the affected circuit",
        "Check voltage stability and earthing resistance with a qualified electrical engineer",
    ],
    "Plumbing": [
        "Trace upstream supply/drainage lines (upper-floor risers or main stack) rather than surface patching",
        "Perform pressure & leak-detection testing inside concealed pipe shafts",
        "Inspect grease/debris traps and main sewer line slope for recurring blockages",
        "Audit pump schedules and tank-level valve controls during peak morning hours",
    ],
    "Cleanliness": [
        "Audit housekeeping shift frequency against actual footfall and peak meal/class hours",
        "Inspect waste bin capacity, collection timing, and pest/animal access points",
        "Review supervisor sign-off logs and vendor SLA compliance",
    ],
    "Structural": [
        "Conduct moisture/water-ingress tracing from roof, terrace, or adjacent wet areas",
        "Engage civil engineering inspection for hairline cracks, settlement, or rebar corrosion",
        "Verify whether previous surface patching addressed the underlying structural load or seepage",
    ],
    "Noise": [
        "Audit quiet-hour policy enforcement and security patrol logs at the reported times",
        "Evaluate acoustic insulation or door/window sealing in shared spaces",
        "Review room/event booking schedules for recurring overlaps with study hours",
    ],
    "Pest": [
        "Inspect structural entry gaps, unsealed drains, and utility conduits",
        "Audit waste storage, food-prep sanitation, and standing water sources",
        "Review pest-control chemical rotation and treatment coverage (surface spray alone may not reach nesting)",
    ],
    "Safety": [
        "Perform a full physical safety audit of railings, lighting, signage, and emergency exits",
        "Check inspection logs and preventive maintenance schedules for safety fixtures",
        "Verify temporary barricades or interim controls remain intact until permanent repair",
    ],
}

DEFAULT_FOLLOWUPS = [
    "Conduct a root-cause infrastructure audit rather than repeating the previous spot fix",
    "Review maintenance logs and verify whether the earlier repair was temporary or partial",
    "Escalate to senior facility engineering to inspect upstream systems and capacity limits",
]


def suggest_followup_investigations(category: str, previous_action: str = "") -> List[str]:
    """
    Returns hypothesis-driven follow-up investigation suggestions tailored to the category.
    Filters out suggestions that merely repeat a superficial previous action where obvious.
    """
    suggestions = list(FOLLOWUP_INVESTIGATIONS.get(category, DEFAULT_FOLLOWUPS))
    prev_lower = (previous_action or "").lower()
    if "restart" in prev_lower or "reboot" in prev_lower:
        suggestions.append("Avoid another simple restart — capture device/system logs before power-cycling")
    return suggestions


def check_recurrence(new_complaint: Dict, resolved_incidents: List[Dict],
                     incident_complaints_map: Dict[int, List[Dict]]) -> Optional[Dict]:
    """
    Compares a new complaint against previously resolved incidents (and their linked complaints).
    Checks text similarity plus category/location support and returns an explainable match dict.
    """
    best = None
    best_score = 0.0

    new_tokens = set(tokenize(new_complaint['title'] + " " + new_complaint['description']))
    new_loc = new_complaint['location'].lower().strip()
    new_cat = new_complaint['category'].lower().strip()

    for incident in resolved_incidents:
        past_complaints = incident_complaints_map.get(incident['id'], [])

        # Also compare against the incident summary itself if it has few/no linked complaints
        inc_as_complaint = {
            'title': incident['title'],
            'description': incident.get('root_cause') or incident['title'],
            'category': incident['category'],
            'location': incident['location'],
        }

        pair_results = []
        for pc in past_complaints:
            s, r = compute_similarity(new_complaint, pc)
            pair_results.append((pc, s, r))

        inc_score, inc_reason = compute_similarity(new_complaint, inc_as_complaint)
        if not pair_results:
            avg_score = inc_score
            max_score = inc_score
        else:
            scores = [p[1] for p in pair_results]
            avg_score = sum(scores) / len(scores)
            max_score = max(scores)

        # Blend avg complaint similarity with max similarity & incident-level match
        combined_score = round(max(avg_score, 0.65 * max_score + 0.35 * inc_score), 4)

        if combined_score > best_score:
            best_score = combined_score
            cat_match = (new_cat == incident['category'].lower().strip())
            inc_loc = incident['location'].lower().strip()
            if new_loc == inc_loc:
                loc_match = "exact"
            elif set(new_loc.split()) & set(inc_loc.split()):
                loc_match = "partial"
            else:
                loc_match = "none"

            # Shared keywords across the new complaint and past incident/complaints
            past_tokens = set(tokenize(incident['title'] + " " + (incident.get('root_cause') or "")))
            for pc in past_complaints:
                past_tokens |= set(tokenize(pc['title'] + " " + pc['description']))
            shared_kws = sorted(new_tokens & past_tokens)[:6]

            reasons = []
            if cat_match:
                reasons.append(f"same category ({incident['category']})")
            if loc_match == "exact":
                reasons.append(f"exact location match ({incident['location']})")
            elif loc_match == "partial":
                reasons.append(f"nearby/same building ({incident['location']})")
            if shared_kws:
                reasons.append(f"shared terms: {', '.join(shared_kws[:4])}")

            pair_results.sort(key=lambda x: x[1], reverse=True)
            best = {
                'incident': incident,
                'score': combined_score,
                'max_score': round(max_score, 4),
                'category_match': cat_match,
                'location_match': loc_match,
                'shared_keywords': shared_kws,
                'explanation': "; ".join(reasons) if reasons else inc_reason,
                'matched_complaints': [p[0] for p in pair_results[:3]],
            }

    if best and best_score >= RECURRENCE_THRESHOLD:
        return best
    return None
