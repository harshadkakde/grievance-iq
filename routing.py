"""
GrievanceIQ - India-Wide Geographic & Issue Routing Engine
Provides official Indian State/UT list, PIN code validation, and
administrator-configurable routing rules (Category + Location -> Team).
Never fabricates external government integrations or silently misroutes.
"""
import re
from typing import Dict, List, Optional

INDIA_STATES_UTS: List[str] = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    # Union Territories
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
]

UNASSIGNED_TEAM = "Unassigned"


def validate_pin_code(pin: str) -> bool:
    """Validates an optional Indian 6-digit PIN code (first digit 1-9)."""
    cleaned = (pin or "").strip()
    if not cleaned:
        return True
    return bool(re.fullmatch(r"[1-9]\d{5}", cleaned))


def format_india_location(
    state_ut: str,
    district: str,
    locality: str,
    pin_code: str = "",
    address_landmark: str = "",
) -> str:
    """Formats a readable location string preserving State/UT, District, and Locality."""
    parts = [p.strip() for p in (locality, district, state_ut) if p and p.strip()]
    base = ", ".join(parts)
    pin = (pin_code or "").strip()
    if pin:
        base = f"{base} (PIN {pin})" if base else f"PIN {pin}"
    lm = (address_landmark or "").strip()
    if lm:
        base = f"{base} — {lm}" if base else lm
    return base


def _norm(val: Optional[str]) -> str:
    return " ".join((val or "").strip().lower().split())


def resolve_route(
    category: str,
    state_ut: Optional[str],
    district: Optional[str],
    rules: Optional[List[Dict]] = None,
) -> Dict:
    """
    Matches a complaint's category + geographic location against active admin
    routing rules. More specific matches take precedence:
      - Exact category (+4) vs wildcard '*' (+0)
      - Exact state_ut (+2) vs wildcard '*' (+0)
      - Exact district (+1) vs wildcard '*' (+0)
    If no active rule matches, returns matched=False and assigned_team='Unassigned'
    so the complaint goes to human administrator review instead of a wrong team.
    """
    if rules is None:
        import database as db
        rules = db.get_routing_rules(active_only=True)

    cat_n = _norm(category)
    st_n = _norm(state_ut)
    dist_n = _norm(district)

    best_rule = None
    best_score = -1

    for r in rules:
        if not r.get("active", 1):
            continue
        r_cat = _norm(r.get("category"))
        r_st = _norm(r.get("state_ut"))
        r_dist = _norm(r.get("district"))

        cat_ok = (r_cat == "*") or (r_cat == cat_n)
        st_ok = (r_st == "*") or (bool(st_n) and r_st == st_n)
        dist_ok = (r_dist == "*") or (bool(dist_n) and r_dist == dist_n)

        if not (cat_ok and st_ok and dist_ok):
            continue

        score = (4 if r_cat != "*" else 0) + (2 if r_st != "*" else 0) + (1 if r_dist != "*" else 0)
        if score > best_score:
            best_score = score
            best_rule = r

    if best_rule and (best_rule.get("assigned_team") or "").strip():
        return {
            "matched": True,
            "assigned_team": best_rule["assigned_team"].strip(),
            "routing_status": "Routed",
            "rule_id": best_rule.get("id"),
        }

    return {
        "matched": False,
        "assigned_team": UNASSIGNED_TEAM,
        "routing_status": "Pending Review",
        "rule_id": None,
    }
