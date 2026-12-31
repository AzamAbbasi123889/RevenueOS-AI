from types import SimpleNamespace

from app.services.scoring import calculate_lead_score


def test_scoring_is_deterministic_and_explainable():
    company = SimpleNamespace(
        industry="Software", hiring_signals=["AI Engineer"],
        description="We scale data workflows and automate operations.",
        technologies=["Python", "PostgreSQL"], last_researched_at="2026-12-01",
    )
    contact = SimpleNamespace(title="Chief Technology Officer", verification_status="verified")
    first = calculate_lead_score(company, contact)
    second = calculate_lead_score(company, contact)
    assert first == second
    assert first["score"] == 100
    assert first["category"] == "Hot"
    assert all("points" in factor and "maximum" in factor for factor in first["factors"].values())


def test_missing_evidence_does_not_receive_points():
    company = SimpleNamespace(industry="Other", hiring_signals=[], description="", technologies=[], last_researched_at=None)
    result = calculate_lead_score(company, None)
    assert result["score"] == 0
    assert result["category"] == "Unqualified"
    assert result["missing_information"]
