"""
Deterministic Pre-Launch Risk Report Engine for Maharashtra Policy Simulator.

Analyzes why statutorily eligible synthetic student personas fail to receive
scholarship benefits, quantifies the eligibility-to-benefit funnel, classifies
overlapping and primary barriers, and summarizes district and demographic risks.

All outputs represent synthetic simulation diagnostics, NOT empirical student
records, verified student feedback, or observed government outcomes.
"""

from typing import Any, Dict, List, Optional, Sequence, Tuple
import json
import math

from simulation.analytics import DEFAULT_AWARENESS_THRESHOLD
from simulation.engine import MultiStepSimulationResult, SimulationStepOutput
from simulation.persona import StudentPersona
from simulation.policy_rules import DTEPolicyConfig, RajarshiShahuPolicyEngine


# Documented thresholds reused from existing modules (plus one provisional threshold)
AWARENESS_THRESHOLD: float = DEFAULT_AWARENESS_THRESHOLD  # simulation/analytics.py:41 (0.50)
TRUST_THRESHOLD: float = 0.45                             # simulation/engine.py:712 (< 0.45 triggers trust hurdle)
DOCUMENT_READINESS_THRESHOLD: float = 0.55                # simulation/engine.py:710 (< 0.55 triggers document hurdle)
DIGITAL_LITERACY_THRESHOLD: float = 0.50                  # simulation/agent.py:335 (< 0.50 triggers portal/OTP hurdle)
PROVISIONAL_PERCEIVED_BENEFIT_THRESHOLD: float = 0.40     # Provisional: no existing threshold in engine/analytics

BARRIER_CATEGORIES: Tuple[str, ...] = (
    "not_aware",
    "distrust",
    "low_perceived_benefit",
    "documents_missing",
    "low_digital_literacy",
    "application_dropout",
)

PRIMARY_BARRIER_PRIORITY: Tuple[str, ...] = (
    "not_aware",
    "application_dropout",
    "documents_missing",
    "low_digital_literacy",
    "distrust",
    "low_perceived_benefit",
)

SIMULATED_DISCLAIMER: str = (
    "SIMULATED RESULTS DISCLAIMER: This Pre-launch Risk Report is generated from synthetic "
    "student persona simulations. Counts, funnel drop-offs, barrier classifications, and "
    "intervention recommendations represent exploratory simulated patterns, not actual student "
    "records, verified student feedback, or observed government outcomes."
)

INTERVENTION_CATALOG: Dict[str, Dict[str, str]] = {
    "not_aware": {
        "title": "Awareness Campaigns & Institutional Outreach",
        "recommendation": (
            "Conduct college-level scholarship awareness drives, orientation briefings, and "
            "SMS/noticeboard outreach before MahaDBT application windows open."
        ),
    },
    "distrust": {
        "title": "Transparent Communication & Grievance Guidance",
        "recommendation": (
            "Publish clear DBT disbursement timelines, status-tracking guides, and college "
            "nodal-officer contact points to build trust in processing fairness."
        ),
    },
    "low_perceived_benefit": {
        "title": "Clearer Fee-Relief Value Communication",
        "recommendation": (
            "Provide concrete net-payable fee calculators and examples showing expected "
            "tuition and exam fee savings relative to administrative effort."
        ),
    },
    "documents_missing": {
        "title": "Document Assistance Camps & Pre-Verification Support",
        "recommendation": (
            "Organize pre-application Setu Kendra / Tehsildar income and domicile certificate "
            "assistance camps with checklist verification at colleges."
        ),
    },
    "low_digital_literacy": {
        "title": "MahaDBT Portal Guidance & Assisted Application Desks",
        "recommendation": (
            "Set up supervised college helpdesks for document scanning, PDF sizing, Aadhaar/OTP "
            "handling, and MahaDBT form submission."
        ),
    },
    "application_dropout": {
        "title": "Application Follow-Up & Deadline Reminders",
        "recommendation": (
            "Send automated reminders for incomplete drafts and provide scrutiny re-upload "
            "support so applicants who start do not drop out before final submission."
        ),
    },
    "other_or_unclassified": {
        "title": "Diagnostic Review of Unclassified Drop-Offs",
        "recommendation": (
            "Investigate eligible non-beneficiaries whose drop-off is not explained by existing "
            "awareness, trust, document, digital literacy, or attempt-dropout indicators."
        ),
    },
}


def _safe_rate(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator > 0 else 0.0


def _safe_pct(numerator: int, denominator: int) -> float:
    return round((numerator / denominator) * 100.0, 2) if denominator > 0 else 0.0


def _safe_non_negative_float(value: Any) -> Tuple[bool, float]:
    """
    Validates that `value` is a finite, non-negative int/float (excluding bool).
    Returns (True, float(value)) when valid, else (False, 0.0).
    """
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return False, 0.0
    num = float(value)
    if not math.isfinite(num) or num < 0.0:
        return False, 0.0
    return True, num


def _safe_unit_score(value: Any) -> Optional[float]:
    """Returns finite float if `value` is a valid numeric score (excluding bool), else None."""
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    num = float(value)
    if not math.isfinite(num):
        return None
    return num


def _classify_persona_barriers(
    persona: Optional[StudentPersona],
    step_out: SimulationStepOutput,
) -> Tuple[List[str], str]:
    """
    Classifies an eligible non-beneficiary into all applicable barrier categories
    and one deterministic primary bottleneck (`main_barrier`).
    """
    matched: List[str] = []

    awareness = _safe_unit_score(getattr(step_out, "awareness_score", None))
    if awareness is not None and awareness < AWARENESS_THRESHOLD:
        matched.append("not_aware")
    trust = _safe_unit_score(getattr(persona, "institutional_trust", None)) if persona is not None else None
    if trust is not None and trust < TRUST_THRESHOLD:
        matched.append("distrust")
    perceived_benefit = _safe_unit_score(getattr(step_out, "perceived_benefit_score", None))
    if perceived_benefit is not None and perceived_benefit < PROVISIONAL_PERCEIVED_BENEFIT_THRESHOLD:
        matched.append("low_perceived_benefit")
    doc_readiness = _safe_unit_score(getattr(persona, "document_readiness", None)) if persona is not None else None
    if doc_readiness is not None and doc_readiness < DOCUMENT_READINESS_THRESHOLD:
        matched.append("documents_missing")
    digital_lit = _safe_unit_score(getattr(persona, "digital_literacy", None)) if persona is not None else None
    if digital_lit is not None and digital_lit < DIGITAL_LITERACY_THRESHOLD:
        matched.append("low_digital_literacy")
    if step_out.attempted_application and not step_out.completed_application:
        matched.append("application_dropout")

    main_barrier = "other_or_unclassified"
    for candidate in PRIMARY_BARRIER_PRIORITY:
        if candidate in matched:
            main_barrier = candidate
            break

    return matched, main_barrier


def _get_income_band(family_income: float, policy_config: DTEPolicyConfig) -> str:
    """
    Categorizes household income using statutory DTE policy slabs:
    - <= income_slab_lower (Rs 2,50,000): Tier 1 (100% male govt tuition slab)
    - income_slab_lower < income <= max_income_limit (Rs 8,00,000): Tier 2 (50% slab)
    - > max_income_limit: Above EBC ceiling
    """
    if family_income <= policy_config.income_slab_lower:
        return f"Up to INR {int(policy_config.income_slab_lower):,} (Tier 1)"
    if family_income <= policy_config.max_income_limit:
        return (
            f"> INR {int(policy_config.income_slab_lower):,} to "
            f"INR {int(policy_config.max_income_limit):,} (Tier 2)"
        )
    return f"Above INR {int(policy_config.max_income_limit):,} (Above EBC Ceiling)"


def build_risk_report(
    personas: Sequence[StudentPersona],
    step_outputs: Sequence[SimulationStepOutput],
    policy_config: Optional[DTEPolicyConfig] = None,
) -> Dict[str, Any]:
    """
    Builds a JSON-serializable deterministic Pre-launch Risk Report by pairing
    `personas` with final `step_outputs` using `persona_id`.
    """
    cfg = policy_config or RajarshiShahuPolicyEngine.DEFAULT_CONFIG
    persona_by_id: Dict[str, StudentPersona] = {}
    for p in personas:
        if p.persona_id in persona_by_id:
            raise ValueError(f"Duplicate persona_id '{p.persona_id}' in personas input.")
        persona_by_id[p.persona_id] = p

    paired: List[Tuple[StudentPersona, SimulationStepOutput]] = []
    seen_output_ids = set()
    for so in step_outputs:
        if so.persona_id in seen_output_ids:
            raise ValueError(f"Duplicate persona_id '{so.persona_id}' in step_outputs input.")
        seen_output_ids.add(so.persona_id)
        if so.persona_id not in persona_by_id:
            raise ValueError(f"Unmatched step_output persona_id '{so.persona_id}' has no matching persona.")
        paired.append((persona_by_id[so.persona_id], so))

    total_personas = len(paired)
    eligible_pairs = [(p, so) for p, so in paired if so.is_eligible]
    ineligible_count = total_personas - len(eligible_pairs)
    eligible_count = len(eligible_pairs)

    eligible_beneficiaries = [(p, so) for p, so in eligible_pairs if so.benefit_received]
    eligible_non_beneficiaries = [(p, so) for p, so in eligible_pairs if not so.benefit_received]

    eligible_beneficiaries_count = len(eligible_beneficiaries)
    eligible_non_beneficiaries_count = len(eligible_non_beneficiaries)
    eligible_uptake_rate = _safe_rate(eligible_beneficiaries_count, eligible_count)
    uptake_gap_rate = _safe_rate(eligible_non_beneficiaries_count, eligible_count)

    invalid_fee_relief_count = 0
    total_relief_sum = 0.0
    realized_relief_sum = 0.0
    unrealized_relief_sum = 0.0
    for _, so in paired:
        is_valid_fee, fee_val = _safe_non_negative_float(getattr(so, "estimated_fee_relief_inr", None))
        if not is_valid_fee:
            invalid_fee_relief_count += 1
            continue
        total_relief_sum += fee_val
        if so.is_eligible:
            if so.benefit_received:
                realized_relief_sum += fee_val
            else:
                unrealized_relief_sum += fee_val

    total_estimated_fee_relief_inr = round(total_relief_sum, 2)
    realized_fee_relief_inr = round(realized_relief_sum, 2)
    unrealized_fee_relief_inr = round(unrealized_relief_sum, 2)

    summary = {
        "total_personas": total_personas,
        "eligible_count": eligible_count,
        "ineligible_count": ineligible_count,
        "eligible_beneficiaries_count": eligible_beneficiaries_count,
        "eligible_non_beneficiaries_count": eligible_non_beneficiaries_count,
        "eligible_uptake_rate": eligible_uptake_rate,
        "eligible_uptake_percentage": round(eligible_uptake_rate * 100.0, 2),
        "uptake_gap_rate": uptake_gap_rate,
        "uptake_gap_percentage": round(uptake_gap_rate * 100.0, 2),
        "total_estimated_fee_relief_inr": total_estimated_fee_relief_inr,
        "realized_fee_relief_inr": realized_fee_relief_inr,
        "unrealized_fee_relief_inr": unrealized_fee_relief_inr,
    }

    # ------------------------------------------------------------------
    # Eligibility-to-Benefit Funnel (strictly over eligible personas)
    # ------------------------------------------------------------------
    def _score_ge(val: Any, threshold: float) -> bool:
        s = _safe_unit_score(val)
        return s is not None and s >= threshold

    funnel_stage_defs = [
        ("eligible", "Statutorily Eligible", lambda p, so: True, "RajarshiShahuPolicyEngine.evaluate_eligibility() == True"),
        ("aware", "Aware of Scheme", lambda p, so: _score_ge(so.awareness_score, AWARENESS_THRESHOLD), f"awareness_score >= {AWARENESS_THRESHOLD}"),
        ("sufficient_trust", "Sufficient Institutional Trust", lambda p, so: _score_ge(p.institutional_trust, TRUST_THRESHOLD), f"institutional_trust >= {TRUST_THRESHOLD}"),
        ("documents_ready", "Documents Ready", lambda p, so: _score_ge(p.document_readiness, DOCUMENT_READINESS_THRESHOLD), f"document_readiness >= {DOCUMENT_READINESS_THRESHOLD}"),
        ("attempted_application", "Attempted Application", lambda p, so: bool(so.attempted_application), "application_probability >= 0.45 / attempted_application == True"),
        ("completed_application", "Completed Application", lambda p, so: bool(so.completed_application), "attempted and completion_probability >= 0.50 / completed_application == True"),
        ("received_benefit", "Received Benefit", lambda p, so: bool(so.benefit_received), "is_eligible and benefit_received == True"),
    ]

    funnel: List[Dict[str, Any]] = []
    prev_count: Optional[int] = None
    for stage_key, label, pred, threshold_desc in funnel_stage_defs:
        count = sum(1 for p, so in eligible_pairs if pred(p, so))
        drop_off = (prev_count - count) if prev_count is not None else 0
        funnel.append({
            "stage": stage_key,
            "label": label,
            "count": count,
            "percentage_of_eligible": _safe_pct(count, eligible_count),
            "drop_off_from_previous": drop_off,
            "threshold": threshold_desc,
        })
        prev_count = count

    # ------------------------------------------------------------------
    # Barrier Classification (strictly over eligible non-beneficiaries)
    # ------------------------------------------------------------------
    all_barrier_keys = list(BARRIER_CATEGORIES) + ["other_or_unclassified"]
    prevalence_counts: Dict[str, int] = {k: 0 for k in BARRIER_CATEGORIES}
    primary_counts: Dict[str, int] = {k: 0 for k in all_barrier_keys}
    persona_barrier_records: Dict[str, Tuple[List[str], str]] = {}

    for p, so in eligible_non_beneficiaries:
        matched, main_b = _classify_persona_barriers(p, so)
        persona_barrier_records[so.persona_id] = (matched, main_b)
        for b in matched:
            prevalence_counts[b] += 1
        primary_counts[main_b] += 1

    barriers = {
        "note": (
            "Barrier prevalence categories overlap and percentages may exceed 100%. "
            "Primary bottleneck counts are mutually exclusive and sum exactly to eligible_non_beneficiaries_count. "
            "primary_priority_order is a deterministic classification rule for reporting; it does NOT establish "
            "causal proof or identify the definitive single reason an individual student did not benefit."
        ),
        "primary_priority_order": list(PRIMARY_BARRIER_PRIORITY) + ["other_or_unclassified"],
        "prevalence": {
            k: {
                "count": prevalence_counts[k],
                "percentage_of_eligible_non_beneficiaries": _safe_pct(prevalence_counts[k], eligible_non_beneficiaries_count),
                "percentage_of_eligible": _safe_pct(prevalence_counts[k], eligible_count),
            }
            for k in BARRIER_CATEGORIES
        },
        "primary_bottlenecks": {
            k: {
                "count": primary_counts[k],
                "percentage_of_eligible_non_beneficiaries": _safe_pct(primary_counts[k], eligible_non_beneficiaries_count),
                "percentage_of_eligible": _safe_pct(primary_counts[k], eligible_count),
            }
            for k in all_barrier_keys
        },
    }

    # ------------------------------------------------------------------
    # District-wise Analysis
    # ------------------------------------------------------------------
    district_groups: Dict[str, List[Tuple[Optional[StudentPersona], SimulationStepOutput]]] = {}
    for p, so in paired:
        dist = (p.district if p is not None else so.demographics_summary.get("district")) or "Unknown"
        district_groups.setdefault(dist, []).append((p, so))

    district_analysis: List[Dict[str, Any]] = []
    for dist_name, items in district_groups.items():
        d_total = len(items)
        d_elig_items = [(p, so) for p, so in items if so.is_eligible]
        d_elig = len(d_elig_items)
        d_benef = sum(1 for _, so in d_elig_items if so.benefit_received)
        d_non_benef_items = [(p, so) for p, so in d_elig_items if not so.benefit_received]
        d_non_benef = len(d_non_benef_items)

        d_barrier_counts: Dict[str, int] = {k: 0 for k in all_barrier_keys}
        for _, so in d_non_benef_items:
            _, main_b = persona_barrier_records[so.persona_id]
            d_barrier_counts[main_b] += 1

        top_barrier: Optional[str] = None
        if d_non_benef > 0:
            top_barrier = max(all_barrier_keys, key=lambda k: d_barrier_counts[k])

        has_eligible = d_elig > 0
        district_analysis.append({
            "district_name": dist_name,
            "total_personas": d_total,
            "eligible_count": d_elig,
            "beneficiaries_count": d_benef,
            "eligible_non_beneficiaries_count": d_non_benef,
            "has_meaningful_uptake_rate": has_eligible,
            "uptake_rate": _safe_rate(d_benef, d_elig) if has_eligible else None,
            "uptake_gap_rate": _safe_rate(d_non_benef, d_elig) if has_eligible else None,
            "most_frequent_primary_barrier": top_barrier,
            "barrier_counts": d_barrier_counts,
        })

    # Rank districts with eligible personas first by highest uptake gap, then non-beneficiaries
    district_analysis.sort(
        key=lambda d: (
            0 if d["has_meaningful_uptake_rate"] else 1,
            -(d["uptake_gap_rate"] or 0.0),
            -d["eligible_non_beneficiaries_count"],
            d["district_name"],
        )
    )

    # ------------------------------------------------------------------
    # Demographic Analysis (Gender, Statutory Income Bands, Rural/Urban Caveat)
    # ------------------------------------------------------------------
    gender_groups: Dict[str, List[Tuple[Optional[StudentPersona], SimulationStepOutput]]] = {}
    income_groups: Dict[str, List[Tuple[Optional[StudentPersona], SimulationStepOutput]]] = {}

    for p, so in paired:
        gender = (p.gender if p is not None else so.demographics_summary.get("gender")) or "Unknown"
        gender_groups.setdefault(gender, []).append((p, so))

        income_val = p.family_income if p is not None else so.demographics_summary.get("family_income")
        is_valid_inc, valid_inc = _safe_non_negative_float(income_val)
        if is_valid_inc:
            band = _get_income_band(valid_inc, cfg)
        else:
            band = "Unknown / Invalid"
        income_groups.setdefault(band, []).append((p, so))

    def _summarize_group(items: List[Tuple[Optional[StudentPersona], SimulationStepOutput]]) -> Dict[str, Any]:
        g_total = len(items)
        g_elig_items = [(p, so) for p, so in items if so.is_eligible]
        g_elig = len(g_elig_items)
        g_benef = sum(1 for _, so in g_elig_items if so.benefit_received)
        g_non_benef = g_elig - g_benef
        return {
            "total_personas": g_total,
            "eligible_count": g_elig,
            "beneficiaries_count": g_benef,
            "eligible_non_beneficiaries_count": g_non_benef,
            "uptake_rate": _safe_rate(g_benef, g_elig) if g_elig > 0 else None,
        }

    demographic_analysis = {
        "by_gender": {g: _summarize_group(items) for g, items in sorted(gender_groups.items())},
        "by_income_band": {
            "policy_basis": "Statutory DTE income slabs (simulation/policy_rules.py: DTEPolicyConfig)",
            "bands": {b: _summarize_group(items) for b, items in income_groups.items()},
        },
        "rural_urban": {
            "status": "UNAVAILABLE",
            "reason": (
                "StudentPersona does not retain an individual rural/urban residence attribute. "
                "DistrictProfile.region_type is district-level metadata only and is not used to infer individual residence."
            ),
        },
    }

    # ------------------------------------------------------------------
    # Deterministic Policy Recommendations
    # ------------------------------------------------------------------
    ranked_primary = sorted(
        [(k, primary_counts[k]) for k in all_barrier_keys if primary_counts[k] > 0],
        key=lambda item: (-item[1], item[0]),
    )
    recommendations: List[Dict[str, Any]] = []
    for barrier_key, count in ranked_primary:
        cat_info = INTERVENTION_CATALOG[barrier_key]
        recommendations.append({
            "barrier": barrier_key,
            "affected_eligible_non_beneficiaries": count,
            "percentage_of_eligible_non_beneficiaries": _safe_pct(count, eligible_non_beneficiaries_count),
            "title": cat_info["title"],
            "suggested_intervention": cat_info["recommendation"],
            "epistemic_label": "Suggested intervention based on simulated patterns (not proven real-world impact).",
        })

    methodology = {
        "disclaimer": SIMULATED_DISCLAIMER,
        "thresholds": {
            "awareness": f">= {AWARENESS_THRESHOLD} (reused from simulation/analytics.py:DEFAULT_AWARENESS_THRESHOLD)",
            "institutional_trust": f">= {TRUST_THRESHOLD} (reused from simulation/engine.py trust hurdle trigger)",
            "document_readiness": f">= {DOCUMENT_READINESS_THRESHOLD} (reused from simulation/engine.py document hurdle trigger)",
            "digital_literacy": f">= {DIGITAL_LITERACY_THRESHOLD} (reused from simulation/agent.py MahaDBT portal hurdle)",
            "perceived_benefit": f">= {PROVISIONAL_PERCEIVED_BENEFIT_THRESHOLD} (provisional threshold; no prior threshold defined)",
            "application_attempt": ">= 0.45 (simulation/agent.py:compute_baseline_metrics)",
            "application_completion": ">= 0.50 (simulation/agent.py:compute_baseline_metrics)",
        },
        "funnel_note": (
            "Funnel stages evaluate independent behavioural attributes and simulated decisions at the final step; "
            "counts are not artificially forced to be monotonically decreasing."
        ),
        "primary_bottleneck_note": (
            "primary_priority_order is a deterministic reporting classification rule used to assign one "
            "mutually exclusive bottleneck per eligible non-beneficiary; it is not causal proof."
        ),
        "id_matching_policy": (
            "Personas and outputs are matched strictly by persona_id (never positionally). Duplicate IDs in "
            "personas or step_outputs and unmatched step_outputs raise ValueError; personas without a final "
            "step_output are excluded from analysis."
        ),
        "invalid_fee_relief_records_excluded": invalid_fee_relief_count,
    }

    limitations = [
        "All metrics reflect synthetic persona simulation, not verified student feedback or government portal telemetry.",
        "low_digital_literacy is a proxy based on simulated MahaDBT portal confidence, not verified smartphone or internet ownership.",
        "Individual rural/urban residence is unavailable on StudentPersona and is omitted rather than inferred from district names.",
        "perceived_benefit_score uses a provisional 0.40 threshold because no official threshold exists in the core engine.",
    ]
    if invalid_fee_relief_count > 0:
        limitations.append(
            f"Excluded {invalid_fee_relief_count} record(s) with invalid, boolean, negative, or non-finite "
            "estimated_fee_relief_inr from monetary totals without fabricating values."
        )

    report = {
        "methodology": methodology,
        "summary": summary,
        "funnel": funnel,
        "barriers": barriers,
        "district_analysis": district_analysis,
        "demographic_analysis": demographic_analysis,
        "recommendations": recommendations,
        "limitations": limitations,
    }
    # Validate strict JSON serializability
    json.dumps(report, allow_nan=False)
    return report


def build_risk_report_from_multistep(
    personas: Sequence[StudentPersona],
    multi_step_result: MultiStepSimulationResult,
    policy_config: Optional[DTEPolicyConfig] = None,
) -> Dict[str, Any]:
    """
    Convenience wrapper consuming only `multi_step_result.final_cohort_result.individual_results`
    so intermediate multi-step snapshots are never double-counted.
    """
    return build_risk_report(
        personas=personas,
        step_outputs=multi_step_result.final_cohort_result.individual_results,
        policy_config=policy_config,
    )
