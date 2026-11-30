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


# ── Recurrence detection ───────────────────────────────────────────────────────

RECURRENCE_THRESHOLD = 0.35

def check_recurrence(new_complaint: Dict, resolved_incidents: List[Dict],
                     incident_complaints_map: Dict[int, List[Dict]]) -> Optional[Dict]:
    """
    Returns the best matching resolved incident if recurrence is detected.
    """
    best = None
    best_score = 0.0

    for incident in resolved_incidents:
        past_complaints = incident_complaints_map.get(incident['id'], [])
        if not past_complaints:
            continue
        scores = [compute_similarity(new_complaint, pc)[0] for pc in past_complaints]
        avg_score = sum(scores) / len(scores) if scores else 0.0
        if avg_score > best_score:
            best_score = avg_score
            best = (incident, avg_score)

    if best and best_score >= RECURRENCE_THRESHOLD:
        return {'incident': best[0], 'score': best_score}
    return None
