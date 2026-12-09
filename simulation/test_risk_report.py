"""
Unit Tests for Deterministic Pre-Launch Risk Report Engine (Checkpoint 4B).
"""

import json

from simulation.engine import SimulationEngine, SimulationStepOutput
from simulation.persona import AdmissionMode, InstitutionType, PersonalityTraits, StudentPersona
from simulation.risk_report import (
    build_risk_report,
    build_risk_report_from_multistep,
)


def _make_persona(
    pid: str,
    district: str = "Dhule",
    gender: str = "Female",
    family_income: float = 150000.0,
    awareness: float = 0.70,
    trust: float = 0.70,
    doc_readiness: float = 0.75,
    digital_literacy: float = 0.75,
) -> StudentPersona:
    return StudentPersona(
        persona_id=pid,
        name=f"Student {pid}",
        age=19,
        gender=gender,
        district=district,
        is_maharashtra_domicile=True,
        family_income=family_income,
        caste_category="General-EBC",
        course_name="B.Tech CS",
        institution_type=InstitutionType.PRIVATE_UNAIDED,
        admission_mode=AdmissionMode.CAP,
        annual_tuition_fee=90000.0,
        attendance_percentage=85.0,
        previous_year_passed=True,
        digital_literacy=digital_literacy,
        initial_awareness=awareness,
        document_readiness=doc_readiness,
        financial_urgency=0.80,
        peer_network_support=0.60,
        institutional_trust=trust,
        personality=PersonalityTraits(),
    )


def _make_step_output(
    pid: str,
    district: str = "Dhule",
    gender: str = "Female",
    family_income: float = 150000.0,
    is_eligible: bool = True,
    awareness_score: float = 0.70,
    perceived_benefit_score: float = 0.70,
    attempted: bool = True,
    completed: bool = True,
    benefit_received: bool = True,
    relief: float = 45000.0,
) -> SimulationStepOutput:
    return SimulationStepOutput(
        persona_id=pid,
        persona_name=f"Student {pid}",
        demographics_summary={
            "district": district,
            "gender": gender,
            "family_income": family_income,
        },
        scheme_name="Rajarshi Shahu EBC",
        is_eligible=is_eligible,
        reimbursement_percentage=0.5 if is_eligible else 0.0,
        estimated_fee_relief_inr=relief if is_eligible else 0.0,
        statutory_failure_reasons=[] if is_eligible else ["Income > 8L"],
        statutory_notes=[],
        benefit_assumptions=[],
        awareness_score=awareness_score,
        perceived_benefit_score=perceived_benefit_score,
        application_probability=0.8 if attempted else 0.2,
        completion_probability=0.8 if completed else 0.3,
        expected_uptake_probability=0.64 if benefit_received else 0.1,
        attempted_application=attempted,
        completed_application=completed,
        benefit_received=benefit_received,
        final_simulation_state="BENEFIT_RECEIVED" if benefit_received else ("REJECTED" if not is_eligible else "DROPPED_OUT"),
        inner_monologue="",
        stated_intention="",
        perceived_barriers=[],
        chosen_action="",
        confidence_level="High",
    )


def test_core_counts_and_ineligible_exclusion():
    """Verifies eligible/ineligible, beneficiary/non-beneficiary counts, and exclusion of ineligible from barriers."""
    personas = [
        _make_persona("P1", gender="Female", family_income=120000.0),
        _make_persona("P2", gender="Male", family_income=400000.0, awareness=0.20, trust=0.20, doc_readiness=0.20, digital_literacy=0.20),
        _make_persona("P3", gender="Male", family_income=950000.0, awareness=0.10, trust=0.10, doc_readiness=0.10, digital_literacy=0.10),
    ]
    outputs = [
        _make_step_output("P1", gender="Female", family_income=120000.0, is_eligible=True, benefit_received=True, relief=90000.0),
        _make_step_output("P2", gender="Male", family_income=400000.0, is_eligible=True, awareness_score=0.20, attempted=False, completed=False, benefit_received=False, relief=45000.0),
        _make_step_output("P3", gender="Male", family_income=950000.0, is_eligible=False, awareness_score=0.10, attempted=False, completed=False, benefit_received=False, relief=0.0),
    ]

    report = build_risk_report(personas, outputs)
    summary = report["summary"]
    assert summary["total_personas"] == 3
    assert summary["eligible_count"] == 2
    assert summary["ineligible_count"] == 1
    assert summary["eligible_beneficiaries_count"] == 1
    assert summary["eligible_non_beneficiaries_count"] == 1
    assert summary["eligible_uptake_rate"] == 0.5
    assert summary["uptake_gap_rate"] == 0.5

    # P3 (ineligible) must NOT be counted in barriers even though P3 has low awareness/trust/docs
    prevalence = report["barriers"]["prevalence"]
    assert prevalence["not_aware"]["count"] == 1
    assert prevalence["distrust"]["count"] == 1
    assert prevalence["documents_missing"]["count"] == 1
    assert prevalence["low_digital_literacy"]["count"] == 1
    assert prevalence["application_dropout"]["count"] == 0

    # Multiple barriers assigned to P2, but primary bottlenecks sum strictly to 1
    primary_sum = sum(v["count"] for v in report["barriers"]["primary_bottlenecks"].values())
    assert primary_sum == summary["eligible_non_beneficiaries_count"] == 1
    assert report["barriers"]["primary_bottlenecks"]["not_aware"]["count"] == 1
    assert prevalence["not_aware"]["percentage_of_eligible_non_beneficiaries"] == 100.0
    assert prevalence["not_aware"]["percentage_of_eligible"] == 50.0


def test_application_dropout_and_unclassified_barrier():
    """Verifies application_dropout requires attempted & incomplete, and unclassified fallback sums cleanly."""
    personas = [
        _make_persona("P-DROP", awareness=0.80, trust=0.80, doc_readiness=0.80, digital_literacy=0.80),
        _make_persona("P-NOATTEMPT", awareness=0.80, trust=0.80, doc_readiness=0.80, digital_literacy=0.80),
    ]
    outputs = [
        _make_step_output("P-DROP", is_eligible=True, awareness_score=0.80, perceived_benefit_score=0.80, attempted=True, completed=False, benefit_received=False),
        _make_step_output("P-NOATTEMPT", is_eligible=True, awareness_score=0.80, perceived_benefit_score=0.80, attempted=False, completed=False, benefit_received=False),
    ]

    report = build_risk_report(personas, outputs)
    assert report["barriers"]["prevalence"]["application_dropout"]["count"] == 1
    assert report["barriers"]["primary_bottlenecks"]["application_dropout"]["count"] == 1
    assert report["barriers"]["primary_bottlenecks"]["other_or_unclassified"]["count"] == 1
    assert sum(v["count"] for v in report["barriers"]["primary_bottlenecks"].values()) == 2


def test_empty_cohort_and_zero_eligible_safe():
    """Verifies empty cohorts and zero-eligible cohorts never raise ZeroDivisionError."""
    empty_report = build_risk_report([], [])
    assert empty_report["summary"]["total_personas"] == 0
    assert empty_report["summary"]["eligible_uptake_rate"] == 0.0
    assert empty_report["district_analysis"] == []
    json.dumps(empty_report, allow_nan=False)

    p_inelig = [_make_persona("I1", district="Pune", family_income=1000000.0)]
    o_inelig = [_make_step_output("I1", district="Pune", family_income=1000000.0, is_eligible=False, attempted=False, completed=False, benefit_received=False)]
    zero_elig_report = build_risk_report(p_inelig, o_inelig)
    assert zero_elig_report["summary"]["eligible_count"] == 0
    assert zero_elig_report["summary"]["eligible_uptake_rate"] == 0.0
    pune_row = zero_elig_report["district_analysis"][0]
    assert pune_row["has_meaningful_uptake_rate"] is False
    assert pune_row["uptake_rate"] is None
    assert zero_elig_report["demographic_analysis"]["by_gender"]["Female"]["uptake_rate"] is None


def test_district_gender_income_and_reordered_persona_matching():
    """Verifies district/gender/statutory-income breakdowns and persona_id matching under differing list orders."""
    personas = [
        _make_persona("D1", district="Pune", gender="Female", family_income=200000.0),
        _make_persona("D2", district="Dhule", gender="Male", family_income=500000.0, awareness=0.20),
        _make_persona("D3", district="Dhule", gender="Male", family_income=900000.0),
    ]
    # Intentionally reverse output order
    outputs = [
        _make_step_output("D3", district="Dhule", gender="Male", family_income=900000.0, is_eligible=False, attempted=False, completed=False, benefit_received=False),
        _make_step_output("D2", district="Dhule", gender="Male", family_income=500000.0, is_eligible=True, awareness_score=0.20, attempted=False, completed=False, benefit_received=False),
        _make_step_output("D1", district="Pune", gender="Female", family_income=200000.0, is_eligible=True, attempted=True, completed=True, benefit_received=True),
    ]

    report = build_risk_report(personas, outputs)

    # District analysis
    dist_map = {d["district_name"]: d for d in report["district_analysis"]}
    assert dist_map["Dhule"]["eligible_count"] == 1
    assert dist_map["Dhule"]["eligible_non_beneficiaries_count"] == 1
    assert dist_map["Dhule"]["most_frequent_primary_barrier"] == "not_aware"
    assert dist_map["Pune"]["beneficiaries_count"] == 1
    assert dist_map["Pune"]["uptake_rate"] == 1.0

    # Gender breakdown
    by_gender = report["demographic_analysis"]["by_gender"]
    assert by_gender["Female"]["uptake_rate"] == 1.0
    assert by_gender["Male"]["eligible_non_beneficiaries_count"] == 1

    # Income breakdown uses statutory DTE slabs (<= 2.5L, > 2.5L to 8.0L, > 8.0L)
    bands = report["demographic_analysis"]["by_income_band"]["bands"]
    assert "Up to INR 250,000 (Tier 1)" in bands
    assert "> INR 250,000 to INR 800,000 (Tier 2)" in bands
    assert "Above INR 800,000 (Above EBC Ceiling)" in bands
    assert report["demographic_analysis"]["rural_urban"]["status"] == "UNAVAILABLE"


def test_multistep_risk_report_does_not_double_count():
    """Verifies build_risk_report_from_multistep counts each persona once using final_cohort_result."""
    personas = [
        _make_persona("MS-1", awareness=0.80, doc_readiness=0.80),
        _make_persona("MS-2", awareness=0.15, doc_readiness=0.20),
    ]
    engine = SimulationEngine()
    multi_res = engine.run_multistep_cohort(personas=personas, total_steps=3, seed=42)

    report = build_risk_report_from_multistep(personas, multi_res)
    assert report["summary"]["total_personas"] == 2
    assert sum(v["count"] for v in report["barriers"]["primary_bottlenecks"].values()) == report["summary"]["eligible_non_beneficiaries_count"]


def test_exact_income_boundaries_and_continuous_floats():
    """Verifies exact classification at 250000, 250000.01, 250001, 800000, and 800000.01."""
    incomes = [
        ("B1", 250000, True, "Up to INR 250,000 (Tier 1)"),
        ("B2", 250000.01, True, "> INR 250,000 to INR 800,000 (Tier 2)"),
        ("B3", 250001.0, True, "> INR 250,000 to INR 800,000 (Tier 2)"),
        ("B4", 800000.0, True, "> INR 250,000 to INR 800,000 (Tier 2)"),
        ("B5", 800000.01, False, "Above INR 800,000 (Above EBC Ceiling)"),
    ]
    personas = [_make_persona(pid, family_income=inc) for pid, inc, _, _ in incomes]
    outputs = [
        _make_step_output(pid, family_income=inc, is_eligible=elig, benefit_received=elig)
        for pid, inc, elig, _ in incomes
    ]

    report = build_risk_report(personas, outputs)
    bands = report["demographic_analysis"]["by_income_band"]["bands"]
    assert bands["Up to INR 250,000 (Tier 1)"]["total_personas"] == 1
    assert bands["> INR 250,000 to INR 800,000 (Tier 2)"]["total_personas"] == 3
    assert bands["Above INR 800,000 (Above EBC Ceiling)"]["total_personas"] == 1
    assert bands["Above INR 800,000 (Above EBC Ceiling)"]["eligible_count"] == 0


def test_negative_funnel_drop_off_preserved():
    """Verifies negative drop_off_from_previous is preserved when a later stage exceeds an earlier stage."""
    # Persona has awareness >= 0.50 (1), trust < 0.45 (0), doc_readiness >= 0.55 (1)
    personas = [
        _make_persona("NEG-1", awareness=0.70, trust=0.20, doc_readiness=0.80),
    ]
    outputs = [
        _make_step_output("NEG-1", is_eligible=True, awareness_score=0.70, attempted=True, completed=True, benefit_received=True),
    ]

    report = build_risk_report(personas, outputs)
    stages = {s["stage"]: s for s in report["funnel"]}
    assert stages["aware"]["count"] == 1
    assert stages["sufficient_trust"]["count"] == 0
    assert stages["sufficient_trust"]["drop_off_from_previous"] == 1
    assert stages["documents_ready"]["count"] == 1
    assert stages["documents_ready"]["drop_off_from_previous"] == -1


def test_persona_id_integrity_rejects_duplicates_and_unmatched_outputs():
    """Verifies duplicate persona IDs, duplicate output IDs, and unmatched outputs raise ValueError."""
    import pytest

    # 1. Duplicate persona IDs
    with pytest.raises(ValueError, match="Duplicate persona_id"):
        build_risk_report(
            [_make_persona("DUP"), _make_persona("DUP")],
            [_make_step_output("DUP")],
        )

    # 2. Duplicate output IDs
    with pytest.raises(ValueError, match="Duplicate persona_id"):
        build_risk_report(
            [_make_persona("DUP-O")],
            [_make_step_output("DUP-O"), _make_step_output("DUP-O")],
        )

    # 3. Unmatched output ID
    with pytest.raises(ValueError, match="Unmatched step_output"):
        build_risk_report(
            [_make_persona("P-ONLY")],
            [_make_step_output("MISSING-P")],
        )

    # 4. Extra persona without output is excluded cleanly (not fabricated)
    report = build_risk_report(
        [_make_persona("HAS-OUT"), _make_persona("NO-OUT")],
        [_make_step_output("HAS-OUT")],
    )
    assert report["summary"]["total_personas"] == 1


def test_nan_infinity_and_boolean_numeric_validation():
    """Verifies NaN, +/-Inf, and booleans in income or fee relief are sanitized and JSON-serializable."""
    bad_vals = [float("nan"), float("inf"), float("-inf"), True, False]
    personas = []
    outputs = []
    for idx, bad in enumerate(bad_vals):
        pid = f"BAD-{idx}"
        personas.append(_make_persona(pid, family_income=bad))  # type: ignore[arg-type]
        outputs.append(_make_step_output(pid, family_income=bad, is_eligible=True, benefit_received=True, relief=bad))  # type: ignore[arg-type]

    # Include one valid record to confirm totals are preserved without contamination
    personas.append(_make_persona("VALID-1", family_income=150000.0))
    outputs.append(_make_step_output("VALID-1", family_income=150000.0, is_eligible=True, benefit_received=True, relief=25000.0))

    report = build_risk_report(personas, outputs)
    serialized = json.dumps(report, allow_nan=False)
    assert "NaN" not in serialized

    assert report["summary"]["total_estimated_fee_relief_inr"] == 25000.0
    assert report["summary"]["realized_fee_relief_inr"] == 25000.0
    assert report["methodology"]["invalid_fee_relief_records_excluded"] == len(bad_vals)
    assert any("Excluded 5 record(s)" in lim for lim in report["limitations"])

    bands = report["demographic_analysis"]["by_income_band"]["bands"]
    assert bands["Unknown / Invalid"]["total_personas"] == len(bad_vals)
    assert "Above INR 800,000 (Above EBC Ceiling)" not in bands


def test_statewide_36_district_multistep_risk_report():
    """Verifies statewide 1,000-persona multistep simulation produces all 36 districts without double-counting."""
    from simulation.district_config import STATEWIDE_POPULATION_ALLOCATION_36
    from simulation.persona_generator import SyntheticPersonaGenerator

    cohort = SyntheticPersonaGenerator.generate_weighted_state_population(
        district_quotas=STATEWIDE_POPULATION_ALLOCATION_36,
        seed=42,
    )
    assert len(cohort) == 1000

    multi_res = SimulationEngine().run_multistep_cohort(
        personas=cohort,
        total_steps=2,
        cohort_name="Statewide-Risk-Test",
        seed=42,
    )
    report = build_risk_report_from_multistep(cohort, multi_res)
    json.dumps(report, allow_nan=False)

    assert report["summary"]["total_personas"] == 1000
    assert len(report["district_analysis"]) == 36
    assert sum(d["total_personas"] for d in report["district_analysis"]) == 1000
    assert sum(v["count"] for v in report["barriers"]["primary_bottlenecks"].values()) == report["summary"]["eligible_non_beneficiaries_count"]
    assert "deterministic classification rule" in report["barriers"]["note"]
