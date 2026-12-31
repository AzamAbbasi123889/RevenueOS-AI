from __future__ import annotations

from typing import Any

DEFAULT_WEIGHTS = {
    "icp_match": 25,
    "intent_signals": 20,
    "pain_points": 15,
    "hiring_activity": 10,
    "technology_compatibility": 10,
    "decision_maker_availability": 10,
    "contact_verification": 5,
    "data_freshness": 5,
}


def calculate_lead_score(company: Any, contact: Any | None, weights: dict | None = None) -> dict:
    """Deterministic, explainable score from explicit evidence fields."""
    w = weights or DEFAULT_WEIGHTS
    facts = {
        "icp_match": bool(company.industry and company.industry not in {"Other", "Unknown"}),
        "intent_signals": bool(company.hiring_signals),
        "pain_points": bool(company.description and any(k in company.description.lower() for k in ["automation", "scale", "workflow", "data"])),
        "hiring_activity": bool(company.hiring_signals),
        "technology_compatibility": bool(company.technologies),
        "decision_maker_availability": bool(contact and contact.title and any(k in contact.title.lower() for k in ["founder", "chief", "director", "head", "vp"])),
        "contact_verification": bool(contact and contact.verification_status == "verified"),
        "data_freshness": bool(company.last_researched_at),
    }
    factors = {}
    score = 0
    for key, weight in w.items():
        hit = facts.get(key, False)
        points = int(weight) if hit else 0
        factors[key] = {"points": points, "maximum": int(weight), "supported": hit}
        score += points
    score = max(0, min(100, score))
    category = (
        "Hot" if score >= 85 else "High Priority" if score >= 70 else
        "Warm" if score >= 50 else "Low Priority" if score >= 30 else "Unqualified"
    )
    supported = sum(1 for x in facts.values() if x)
    confidence = round(supported / len(facts), 2)
    missing = [key.replace("_", " ") for key, value in facts.items() if not value]
    return {
        "score": score,
        "category": category,
        "factors": factors,
        "confidence": confidence,
        "missing_information": missing,
        "next_action": "Prepare a personalized first-touch draft" if score >= 70 else "Research missing qualification evidence",
        "explanation": f"{supported} of {len(facts)} qualification signals are supported by stored evidence.",
    }
