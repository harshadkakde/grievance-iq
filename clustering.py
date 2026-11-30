"""
GrievanceIQ - Semantic Complaint Similarity & Incident Clustering
Lightweight semantic similarity using concept canonicalization + character n-grams
+ TF-IDF cosine + location/category supporting signals.
Optionally upgrades to Gemini embeddings when GEMINI_API_KEY is configured.
"""
import json
import math
import os
import re
import urllib.request
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv

load_dotenv()

DEFAULT_SIMILARITY_THRESHOLD = 0.35

STOPWORDS = {
    "the", "a", "an", "is", "in", "on", "at", "to", "for", "of", "and", "or",
    "with", "that", "this", "was", "are", "it", "its", "has", "have", "been",
    "not", "from", "our", "we", "they", "by", "be", "i", "my", "me", "there",
    "their", "which", "also", "had", "but", "if", "as", "do", "did", "so",
    "about", "than", "up", "out", "near", "students", "student", "issue",
    "problem", "report", "reported", "please", "very", "cannot", "cant",
}

# Semantic concept groups: different wordings for the same underlying issue map
# to a shared canonical token so cosine similarity detects semantic equivalence.
CONCEPT_GROUPS: Dict[str, set] = {
    "sem_network": {
        "wifi", "wi-fi", "internet", "network", "lan", "ethernet", "router",
        "hotspot", "ssid", "bandwidth", "connection", "connectivity", "online",
        "broadband", "ap", "access", "signal",
    },
    "sem_failure": {
        "down", "disconnect", "disconnecting", "disconnected", "drop",
        "dropping", "drops", "working", "broken", "failed", "failing",
        "failure", "outage", "unusable", "unavailable", "offline", "stopped",
        "connect", "unable", "slow", "lag", "buffering",
    },
    "sem_electrical": {
        "power", "electricity", "electrical", "voltage", "mcb", "breaker",
        "trip", "tripping", "trips", "switchboard", "spark", "sparks",
        "wiring", "wire", "short", "circuit", "blackout", "current", "light",
        "lights", "fan", "fans",
    },
    "sem_plumbing": {
        "water", "leak", "leaking", "leakage", "pipe", "pipes", "drain",
        "drains", "drainage", "blocked", "clogged", "washroom", "bathroom",
        "toilet", "tap", "taps", "sink", "sewage", "overflow", "supply",
    },
    "sem_cleanliness": {
        "garbage", "trash", "waste", "bin", "bins", "overflowing", "dirty",
        "unhygienic", "unsanitary", "clean", "cleaning", "smell", "odor",
        "foul", "sanitation", "housekeeping", "hygiene",
    },
    "sem_noise": {
        "noise", "loud", "music", "sound", "disturbing", "disturbance",
        "speaker", "speakers", "party", "shouting",
    },
    "sem_safety": {
        "safety", "hazard", "dangerous", "railing", "dark", "cctv", "lock",
        "security", "injury", "fall", "fire", "emergency", "unsafe",
    },
    "sem_pest": {
        "pest", "pests", "rat", "rats", "rodent", "cockroach", "cockroaches",
        "mosquito", "mosquitoes", "insect", "insects", "termite", "ants",
    },
    "sem_structural": {
        "wall", "ceiling", "roof", "floor", "crack", "cracks", "seepage",
        "damp", "plaster", "door", "window", "tile", "tiles",
    },
}

_WORD_TO_CONCEPT: Dict[str, str] = {}
for _concept, _words in CONCEPT_GROUPS.items():
    for _w in _words:
        _WORD_TO_CONCEPT[_w] = _concept


def _normalize_tokens(text: str) -> List[str]:
    """Extracts meaningful words and appends canonical semantic concept tags."""
    raw = text.lower().replace("wi-fi", "wifi")
    words = re.findall(r"[a-z0-9]+", raw)
    tokens: List[str] = []
    for w in words:
        if w in STOPWORDS or len(w) <= 1:
            continue
        tokens.append(w)
        # Map exact word or stem prefix to canonical semantic concept
        concept = _WORD_TO_CONCEPT.get(w)
        if not concept:
            for root, c_name in _WORD_TO_CONCEPT.items():
                if len(root) >= 4 and (w.startswith(root) or root.startswith(w)):
                    concept = c_name
                    break
        if concept:
            # Weight semantic concept strongly so paraphrased issues align
            tokens.append(concept)
            tokens.append(concept)
    return tokens


def _char_ngrams(text: str, n: int = 3) -> List[str]:
    cleaned = re.sub(r"[^a-z0-9 ]", "", text.lower().replace("wi-fi", "wifi"))
    cleaned = " ".join(cleaned.split())
    if len(cleaned) < n:
        return [cleaned] if cleaned else []
    return [cleaned[i : i + n] for i in range(len(cleaned) - n + 1)]


def _cosine(c1: Counter, c2: Counter) -> float:
    shared = set(c1) & set(c2)
    if not shared:
        return 0.0
    dot = sum(c1[k] * c2[k] for k in shared)
    mag1 = math.sqrt(sum(v * v for v in c1.values()))
    mag2 = math.sqrt(sum(v * v for v in c2.values()))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


def _normalize_location_tokens(loc: str) -> set:
    """Normalizes 'Block B', 'B wing', 'CS Department - Lab 201' for fair comparison."""
    loc_clean = re.sub(r"[^a-z0-9 ]", " ", (loc or "").lower())
    drop = {"block", "wing", "building", "floor", "room", "department", "dept", "the", "near"}
    tokens = {t for t in loc_clean.split() if t and t not in drop}
    return tokens or set(loc_clean.split())


def compute_location_similarity(loc1: str, loc2: str) -> Tuple[float, str]:
    l1 = (loc1 or "").lower().strip()
    l2 = (loc2 or "").lower().strip()
    if not l1 or not l2:
        return 0.0, "none"
    if l1 == l2:
        return 1.0, "exact"
    t1 = _normalize_location_tokens(l1)
    t2 = _normalize_location_tokens(l2)
    if t1 & t2:
        return 0.65, "partial"
    return 0.0, "none"


def _try_gemini_embedding(text: str) -> Optional[List[float]]:
    """Optional Gemini embedding lookup; returns None cleanly if unavailable."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={api_key}"
    payload = {"content": {"parts": [{"text": text[:1500]}]}}
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("embedding", {}).get("values")
    except Exception:
        return None


def _dense_cosine(v1: List[float], v2: List[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    m1 = math.sqrt(sum(a * a for a in v1))
    m2 = math.sqrt(sum(b * b for b in v2))
    if m1 == 0 or m2 == 0:
        return 0.0
    return max(0.0, dot / (m1 * m2))


def compute_semantic_similarity(
    c1: Dict[str, Any],
    c2: Dict[str, Any],
    use_embeddings: bool = False,
) -> Dict[str, Any]:
    """
    Computes semantic similarity between two complaints using:
    1. Semantic concept + word cosine similarity
    2. Character 3-gram cosine similarity
    3. Supporting signals: location & category
    4. Optional Gemini embedding vector similarity (if enabled & key valid)
    """
    text1 = f"{c1.get('title', '')} {c1.get('description', '')}"
    text2 = f"{c2.get('title', '')} {c2.get('description', '')}"

    tok1 = _normalize_tokens(text1)
    tok2 = _normalize_tokens(text2)
    concept_sim = _cosine(Counter(tok1), Counter(tok2))

    ng1 = _char_ngrams(text1, 3)
    ng2 = _char_ngrams(text2, 3)
    ngram_sim = _cosine(Counter(ng1), Counter(ng2))

    semantic_text_sim = 0.70 * concept_sim + 0.30 * ngram_sim
    method = "semantic concepts + char-ngrams"

    if use_embeddings:
        e1 = _try_gemini_embedding(text1)
        e2 = _try_gemini_embedding(text2)
        if e1 and e2:
            emb_sim = _dense_cosine(e1, e2)
            semantic_text_sim = 0.60 * emb_sim + 0.40 * semantic_text_sim
            method = "Gemini embeddings + semantic concepts"

    loc_sim, loc_match = compute_location_similarity(c1.get("location", ""), c2.get("location", ""))
    cat1 = (c1.get("category") or "").lower().strip()
    cat2 = (c2.get("category") or "").lower().strip()
    cat_sim = 1.0 if (cat1 and cat1 == cat2) else 0.0

    # Guard against grouping completely unrelated topics just because they share a building
    if semantic_text_sim < 0.12 and cat_sim == 0.0:
        total_score = round(semantic_text_sim * 0.5, 4)
    else:
        total_score = round(0.58 * semantic_text_sim + 0.24 * loc_sim + 0.18 * cat_sim, 4)

    shared_concepts = sorted(
        k.replace("sem_", "") for k in (set(tok1) & set(tok2)) if k.startswith("sem_")
    )
    shared_words = sorted(
        k for k in (set(tok1) & set(tok2)) if not k.startswith("sem_")
    )[:4]

    reasons = []
    if shared_concepts:
        reasons.append(f"shared concepts ({', '.join(shared_concepts)})")
    if shared_words:
        reasons.append(f"shared terms ({', '.join(shared_words)})")
    if cat_sim == 1.0:
        reasons.append(f"same category ({c1.get('category')})")
    if loc_match == "exact":
        reasons.append(f"exact location ({c1.get('location')})")
    elif loc_match == "partial":
        reasons.append(f"nearby location ({c1.get('location')} ~ {c2.get('location')})")

    return {
        "score": total_score,
        "text_sim": round(semantic_text_sim, 4),
        "location_match": loc_match,
        "category_match": cat_sim == 1.0,
        "shared_concepts": shared_concepts,
        "reason": "; ".join(reasons) if reasons else "low semantic overlap",
        "method": method,
    }


def find_matching_clusters(
    new_complaint: Dict[str, Any],
    incidents: List[Dict[str, Any]],
    incident_complaints_map: Dict[int, List[Dict[str, Any]]],
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> List[Dict[str, Any]]:
    """
    Compares a new complaint against existing incident clusters.
    Returns matching clusters sorted by similarity score descending.
    """
    matches = []
    for inc in incidents:
        linked = incident_complaints_map.get(inc["id"], [])
        if linked:
            sims = [compute_semantic_similarity(new_complaint, pc) for pc in linked]
            sims.sort(key=lambda s: s["score"], reverse=True)
            best_sim = sims[0]
            avg_top2 = sum(s["score"] for s in sims[:2]) / min(len(sims), 2)
            cluster_score = round(0.65 * best_sim["score"] + 0.35 * avg_top2, 4)
        else:
            inc_proxy = {
                "title": inc["title"],
                "description": inc.get("root_cause") or inc["title"],
                "location": inc["location"],
                "category": inc["category"],
            }
            best_sim = compute_semantic_similarity(new_complaint, inc_proxy)
            cluster_score = best_sim["score"]

        if cluster_score >= threshold:
            matches.append({
                "incident": inc,
                "score": cluster_score,
                "complaint_count": len(linked) or inc.get("complaint_count", 0),
                "reason": best_sim["reason"],
                "location_match": best_sim["location_match"],
                "category_match": best_sim["category_match"],
            })

    matches.sort(key=lambda m: m["score"], reverse=True)
    return matches


def cluster_unlinked_complaints(
    unlinked_complaints: List[Dict[str, Any]],
    threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
) -> List[Dict[str, Any]]:
    """
    Groups unlinked complaints into candidate incident clusters using connected
    components over pairwise semantic similarity >= threshold.
    Avoids grouping unrelated singletons (only returns clusters with >= 2 complaints).
    """
    n = len(unlinked_complaints)
    if n < 2:
        return []

    adj: Dict[int, List[Tuple[int, Dict[str, Any]]]] = {i: [] for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            res = compute_semantic_similarity(unlinked_complaints[i], unlinked_complaints[j])
            if res["score"] >= threshold:
                adj[i].append((j, res))
                adj[j].append((i, res))

    visited = set()
    clusters = []
    for i in range(n):
        if i in visited or not adj[i]:
            continue
        stack = [i]
        comp_indices = []
        edge_scores = []
        edge_reasons = []
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            comp_indices.append(cur)
            for nxt, res in adj[cur]:
                edge_scores.append(res["score"])
                edge_reasons.append(res["reason"])
                if nxt not in visited:
                    stack.append(nxt)

        if len(comp_indices) >= 2:
            group = [unlinked_complaints[idx] for idx in sorted(comp_indices)]
            main_cat = Counter(c["category"] for c in group).most_common(1)[0][0]
            main_loc = Counter(c["location"] for c in group).most_common(1)[0][0]
            avg_score = round(sum(edge_scores) / max(len(edge_scores), 1), 4)
            clusters.append({
                "suggested_title": f"{main_cat} Cluster — {main_loc}",
                "category": main_cat,
                "location": main_loc,
                "complaints": group,
                "avg_similarity": avg_score,
                "reason": edge_reasons[0] if edge_reasons else "semantic similarity",
            })

    return clusters
