"""
Simulation Service Layer: Orchestrates the execution of multi-step cohort simulations
and packages the results into the frontend Data Contract.
"""

import json
import os
import urllib.request
import uuid
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session

from data.dhule_adapter import DhuleEducationDatasetAdapter
from simulation.persona_generator import SyntheticPersonaGenerator
from simulation.agent import BaseLLMProvider, StubLLMProvider, GeminiLLMProvider, ConfigurableLLMProvider
from simulation.engine import SimulationEngine, MultiStepSimulationResult, SimulationStepOutput
from simulation.policy_rules import RajarshiShahuPolicyEngine
from simulation.persona import StudentPersona
from simulation.risk_report import build_risk_report_from_multistep

from backend.models import (
    SimulationRequest,
    SimulationResponse,
    SimulationMetadata,
    ProvenanceBreakdown,
    AggregateMetrics,
    StepMetric,
    NetworkTopology,
    PersonaOutput,
    InteractionRecordDTO,
    StatewideCohortResponse,
    StatewideSimulationRequest,
    FeaturedPersonaDTO,
    DistrictSimulationResultDTO,
    StatewideSimulationSummaryDTO,
    StatewideSimulationMetadataDTO,
    StatewideSimulationResponse,
    RiskReportNarrativeDTO,
    RiskReportDTO
)


MAX_GEMINI_COHORT_SIZE = 100
STUB_PROVIDER_LABEL = "Deterministic Rule-Grounded Stub (Offline)"


def resolve_llm_provider(
    *,
    is_statewide: bool = False,
    cohort_size: Optional[int] = None,
    requested_model: Optional[str] = None,
) -> Tuple[BaseLLMProvider, str]:
    """
    Centralized LLM provider selection enforcing strict activation policy:
    1. Statewide simulations ALWAYS use StubLLMProvider.
    2. USE_GEMINI environment variable must equal "1".
    3. GEMINI_API_KEY must be present and non-empty after stripping whitespace.
    4. Cohort size must not exceed MAX_GEMINI_COHORT_SIZE (100).
    5. Any Gemini initialization error safely falls back to StubLLMProvider.
    """
    if is_statewide:
        return StubLLMProvider(), STUB_PROVIDER_LABEL

    use_gemini_env = (os.getenv("USE_GEMINI") or "").strip()
    if use_gemini_env != "1":
        return StubLLMProvider(), STUB_PROVIDER_LABEL

    gemini_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not gemini_key:
        return StubLLMProvider(), STUB_PROVIDER_LABEL

    if cohort_size is None or cohort_size > MAX_GEMINI_COHORT_SIZE:
        return StubLLMProvider(), STUB_PROVIDER_LABEL

    model_name = (requested_model or os.getenv("GEMINI_MODEL") or GeminiLLMProvider.DEFAULT_MODEL).strip()
    try:
        provider = GeminiLLMProvider(
            api_key=gemini_key,
            model_name=model_name,
            fallback_to_stub=True,
        )
        return provider, f"Google Gemini API ({provider.model_name})"
    except Exception:
        return StubLLMProvider(), STUB_PROVIDER_LABEL


def _build_deterministic_risk_narrative(risk_report: Dict[str, Any]) -> RiskReportNarrativeDTO:
    """Constructs a deterministic narrative strictly from Python-calculated risk-report fields."""
    summary = risk_report.get("summary", {})
    elig = summary.get("eligible_count", 0)
    benef = summary.get("eligible_beneficiaries_count", 0)
    non_benef = summary.get("eligible_non_beneficiaries_count", 0)
    gap_pct = summary.get("uptake_gap_percentage", 0.0)

    recs = risk_report.get("recommendations", [])
    major_risks = [
        f"{r['barrier']}: {r['affected_eligible_non_beneficiaries']} eligible non-beneficiaries "
        f"({r['percentage_of_eligible_non_beneficiaries']}%)"
        for r in recs[:4]
    ]
    if not major_risks:
        major_risks = ["No eligible non-beneficiaries observed in this simulated cohort."]

    actions = [
        f"{r['title']}: {r['suggested_intervention']}"
        for r in recs[:4]
    ]
    if not actions:
        actions = ["Maintain baseline outreach and periodic monitoring of simulated uptake."]

    key_interp = (
        f"In this synthetic simulation, {benef} of {elig} statutorily eligible personas received benefits, "
        f"leaving {non_benef} eligible non-beneficiaries ({gap_pct}% simulated uptake gap)."
    )

    return RiskReportNarrativeDTO(
        provider=STUB_PROVIDER_LABEL,
        is_ai_generated=False,
        epistemic_label=(
            "Deterministic summary of synthetic simulation results — simulated patterns only, "
            "not actual student feedback or verified real-world outcomes."
        ),
        key_interpretation=key_interp,
        major_risks=major_risks,
        possible_government_actions=actions,
    )


def generate_risk_report_narrative(
    risk_report: Dict[str, Any],
    provider: BaseLLMProvider,
) -> RiskReportNarrativeDTO:
    """
    Optionally generates a concise Gemini explanation grounded strictly in Python-calculated
    risk-report metrics. Never modifies deterministic report fields and falls back safely
    to the deterministic narrative on any failure or malformed response.
    """
    if not (isinstance(GeminiLLMProvider, type) and isinstance(provider, GeminiLLMProvider)) or not getattr(provider, "_api_key", ""):
        return _build_deterministic_risk_narrative(risk_report)

    fixed_context = {
        "summary": risk_report.get("summary", {}),
        "funnel": risk_report.get("funnel", []),
        "primary_bottlenecks": risk_report.get("barriers", {}).get("primary_bottlenecks", {}),
        "top_districts_by_gap": risk_report.get("district_analysis", [])[:5],
        "recommendations": risk_report.get("recommendations", []),
    }

    system_prompt = (
        "You are a policy analyst summarizing a synthetic scholarship simulation Pre-Launch Risk Report.\n"
        "STRICT RULES:\n"
        "1. Rely ONLY on the provided Python-calculated figures and classifications.\n"
        "2. Do NOT invent new statistics, numbers, student quotations, real-world surveys, or policy facts.\n"
        "3. Explicitly state that these are simulated results, not actual student feedback or verified real-world outcomes.\n"
        "4. Return ONLY valid JSON with keys: "
        "`key_interpretation` (string), `major_risks` (list of 1-4 concise strings), "
        "`possible_government_actions` (list of 1-4 concise strings)."
    )

    endpoint = f"{provider.api_base_url}/{provider.model_name}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": provider._api_key,
    }
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(fixed_context, indent=2)}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }

    try:
        req_data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(endpoint, data=req_data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=provider.timeout_seconds) as resp:
            res_json = json.loads(resp.read().decode("utf-8"))

        candidates = res_json.get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        raw_text = parts[0].get("text", "") if parts else ""
        parsed = ConfigurableLLMProvider._extract_json(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError("Narrative JSON must be an object.")

        key_interp = parsed.get("key_interpretation")
        major_risks = parsed.get("major_risks")
        gov_actions = parsed.get("possible_government_actions")

        if not isinstance(key_interp, str) or not key_interp.strip():
            raise ValueError("Missing key_interpretation string.")
        if not isinstance(major_risks, list) or not all(isinstance(x, str) and x.strip() for x in major_risks) or not major_risks:
            raise ValueError("Invalid major_risks list.")
        if not isinstance(gov_actions, list) or not all(isinstance(x, str) and x.strip() for x in gov_actions) or not gov_actions:
            raise ValueError("Invalid possible_government_actions list.")

        clean_interp = key_interp.strip()[:600]
        if "simulat" not in clean_interp.lower():
            clean_interp = f"[Simulated results] {clean_interp}"[:600]

        return RiskReportNarrativeDTO(
            provider=f"Google Gemini API ({provider.model_name})",
            is_ai_generated=True,
            epistemic_label=(
                "AI interpretation of synthetic simulation results — simulated patterns only, "
                "not actual student feedback or verified real-world outcomes."
            ),
            key_interpretation=clean_interp,
            major_risks=[x.strip()[:300] for x in major_risks[:4]],
            possible_government_actions=[x.strip()[:300] for x in gov_actions[:4]],
        )
    except Exception:
        return _build_deterministic_risk_narrative(risk_report)


class SimulationService:
    """Service orchestrating persona generation, engine simulation, and DTO transformation."""

    @classmethod
    def execute_simulation(
        cls,
        req: SimulationRequest,
        session: Optional[Session] = None,
        persist: bool = False
    ) -> SimulationResponse:
        """
        Executes a multi-step simulation run. If persist is True and no session is provided,
        manages a database transaction boundary using get_db_session().
        If session is provided, participates in caller's session without committing.
        """
        if persist and session is None:
            from backend.database import get_db_session
            with get_db_session() as db_session:
                return cls._execute_simulation_impl(req, session=db_session, persist=True)

        return cls._execute_simulation_impl(req, session=session, persist=persist)

    @classmethod
    def _execute_simulation_impl(
        cls,
        req: SimulationRequest,
        session: Optional[Session] = None,
        persist: bool = False
    ) -> SimulationResponse:
        # 1. Generate grounded synthetic cohort
        from simulation.district_config import (
            get_district_profile,
            list_supported_districts,
            STATEWIDE_POPULATION_ALLOCATION_36,
        )
        try:
            district_profile = get_district_profile(req.district)
        except (KeyError, ValueError) as ke:
            supported = ", ".join(list_supported_districts())
            raise ValueError(f"Invalid district '{req.district}'. Supported districts: {supported}") from ke

        target_district_name = district_profile.district_name
        if target_district_name not in STATEWIDE_POPULATION_ALLOCATION_36:
            raise ValueError(
                f"Unsupported or unconfigured district '{req.district}'. Must be one of the 36 configured Maharashtra districts."
            )

        # Cohort size automatically determined from STATEWIDE_POPULATION_ALLOCATION_36
        cohort_size = STATEWIDE_POPULATION_ALLOCATION_36[target_district_name]
        clean_prefix = "MUMSUB" if target_district_name == "Mumbai Suburban" else target_district_name.upper().replace(" ", "_")[:6]
        id_prefix = f"{clean_prefix}-STU"

        if target_district_name == "Dhule":
            adapter = DhuleEducationDatasetAdapter()
            config = adapter.create_population_config()
            generator = SyntheticPersonaGenerator(config=config, seed=req.seed)
            cohort = generator.generate_cohort(count=cohort_size, id_prefix=id_prefix, seed=req.seed)
        else:
            generator = SyntheticPersonaGenerator.for_district(target_district_name, seed=req.seed)
            cohort = generator.generate_cohort(count=cohort_size, id_prefix=id_prefix, seed=req.seed)

        # 2. Resolve LLM provider once per simulation request (strict env & cohort-size policy)
        provider, provider_label = resolve_llm_provider(
            is_statewide=False,
            cohort_size=len(cohort),
            requested_model=getattr(req, "gemini_model", None),
        )

        # 3. Handle Persistence Preparation if requested
        run_id: Optional[str] = None
        policy_id: Optional[int] = None
        policy_config_id: Optional[int] = None

        if persist and session is not None:
            from backend.simulation_persistence import SimulationPersistenceAdapter
            run_id = str(uuid.uuid4())
            policy, p_config = SimulationPersistenceAdapter.ensure_policy_and_config(session=session)
            policy_id = policy.id
            policy_config_id = p_config.id

            # Sync synthetic personas into catalog
            SimulationPersistenceAdapter.sync_personas(session=session, personas=cohort)

            # Record simulation run initiation
            SimulationPersistenceAdapter.start_simulation_run(
                session=session,
                run_id=run_id,
                policy_id=policy_id,
                policy_config_id=policy_config_id,
                district=target_district_name,
                population_size=cohort_size,
                simulation_steps=req.simulation_steps,
                seed=req.seed,
                llm_provider=provider_label,
            )

        # 4. Resolve policy configuration (legacy, statutory, override, or counterfactual).
        # The model validator already rejects simultaneous params + config; retain a
        # defensive check for callers that construct request-like objects directly.
        policy_mode = (getattr(req, "policy_mode", None) or "legacy_poc").strip().lower()
        counterfactual_config = None
        counterfactual_params = getattr(req, "counterfactual_params", None)
        raw_counterfactual_config = getattr(req, "counterfactual_config", None)
        if counterfactual_params is not None and raw_counterfactual_config is not None:
            raise ValueError(
                "Cannot supply both 'counterfactual_params' and 'counterfactual_config'. "
                "Please provide only one."
            )
        if policy_mode == "counterfactual" or counterfactual_params is not None or raw_counterfactual_config is not None:
            from simulation.policy_rules import DTEPolicyConfig
            if counterfactual_params is not None:
                cp = counterfactual_params
                counterfactual_config = DTEPolicyConfig(
                    policy_version=f"counterfactual-{cp.policy_label or 'scenario'}",
                    max_income_limit=cp.max_income_limit if cp.max_income_limit is not None else 800000.0,
                    income_slab_lower=cp.income_slab_lower if cp.income_slab_lower is not None else 250000.0,
                    min_attendance_percent=cp.min_attendance_percent if cp.min_attendance_percent is not None else 50.0,
                    institutional_attendance_threshold=cp.institutional_attendance_threshold if cp.institutional_attendance_threshold is not None else 75.0,
                    enable_female_100_percent_rule=cp.enable_female_100_percent_rule if cp.enable_female_100_percent_rule is not None else True,
                    female_tuition_rate=cp.female_tuition_rate if cp.female_tuition_rate is not None else 1.00,
                    female_exam_rate=cp.female_exam_rate if cp.female_exam_rate is not None else 1.00,
                    male_tier1_govt_tuition_rate=cp.male_tier1_govt_tuition_rate if cp.male_tier1_govt_tuition_rate is not None else 1.00,
                    male_tier1_pvt_tuition_rate=cp.male_tier1_pvt_tuition_rate if cp.male_tier1_pvt_tuition_rate is not None else 0.50,
                    male_tier2_tuition_rate=cp.male_tier2_tuition_rate if cp.male_tier2_tuition_rate is not None else 0.50,
                    male_exam_rate=cp.male_exam_rate if cp.male_exam_rate is not None else 0.50,
                )
            elif raw_counterfactual_config is not None:
                counterfactual_config = (
                    DTEPolicyConfig(**raw_counterfactual_config)
                    if isinstance(raw_counterfactual_config, dict)
                    else raw_counterfactual_config
                )
            else:
                counterfactual_config = DTEPolicyConfig(policy_version="counterfactual-scenario")

        # 5. Execute multi-step engine run
        try:
            engine = SimulationEngine(llm_provider=provider)
            raw_result: MultiStepSimulationResult = engine.run_multistep_cohort(
                personas=cohort,
                total_steps=req.simulation_steps,
                cohort_name=f"{target_district_name}-{cohort_size}-Persona-Cohort",
                seed=req.seed,
                enable_social_interaction=True,
                max_connections_per_persona=2,
                session=session,
                run_id=run_id,
                policy_id=policy_id,
                policy_config_id=policy_config_id,
                policy_mode=policy_mode,
                override_reimbursement_rate=getattr(req, "override_reimbursement_rate", None),
                assumed_reimbursement_rate=getattr(req, "assumed_reimbursement_rate", None),
                counterfactual_config=counterfactual_config,
            )

            # 5. Finalize Simulation Run in Persistence Adapter
            if persist and session is not None and run_id is not None:
                from backend.simulation_persistence import SimulationPersistenceAdapter
                SimulationPersistenceAdapter.complete_simulation_run(
                    session=session,
                    run_id=run_id,
                    final_cohort=raw_result.final_cohort_result,
                )
        except Exception as e:
            if persist and session is not None and run_id is not None:
                from backend.db_models import SimulationRunDB, SimulationRunStatus
                run_rec = session.get(SimulationRunDB, run_id)
                if run_rec is not None:
                    run_rec.run_status = SimulationRunStatus.FAILED.value
                    run_rec.status_message = f"Execution failed: {str(e)}"
                    session.flush()
            raise

        # 6. Map Metadata & Provenance
        metadata = SimulationMetadata(
            scheme_name=RajarshiShahuPolicyEngine.SCHEME_NAME,
            scheme_code="RCSMS-EBC",
            district=target_district_name,
            cohort_size=cohort_size,
            simulation_steps=req.simulation_steps,
            seed=req.seed,
            llm_provider=provider_label,
            is_synthetic_poc=True,
            assumed_reimbursement_rate=raw_result.final_cohort_result.assumed_reimbursement_rate,
            data_disclaimer=(
                f"Demographics grounded in {target_district_name} district profile ({district_profile.provenance_tier}). "
                f"District cohort size (N={cohort_size}) is a provisional synthetic quota derived from Census 2011 population proportions, "
                "not a verified student-population census statistic. "
                "Behavioral attributes, network ties, and dialogue are synthetic simulation models."
            ),
            policy_mode=raw_result.final_cohort_result.policy_mode,
            policy_version=raw_result.final_cohort_result.policy_version,
            is_provisional=raw_result.final_cohort_result.is_provisional,
            provisional_notes=list(raw_result.final_cohort_result.assumptions_and_limitations) if raw_result.final_cohort_result.is_provisional else [],
        )

        provenance = ProvenanceBreakdown(
            grounded_reference_fields=[
                "district", "taluka", "institution_type", "gender_enrolment_ratio", "course_stream_distribution"
            ],
            derived_fields=[
                "name", "age", "annual_tuition_fee", "academic_gap_years", "first_generation_learner"
            ],
            synthetic_behavioral_priors=[
                "initial_awareness", "digital_literacy", "document_readiness", "institutional_trust", "personality_traits"
            ],
            poc_assumptions=list(raw_result.final_cohort_result.assumptions_and_limitations) + [
                "Synthetic social graph degree bound k <= 2"
            ]
        )

        # 5. Map Final Step Aggregate Metrics
        final_cohort_res = raw_result.step_cohort_results[-1]
        agg_metrics = AggregateMetrics(
            total_personas=final_cohort_res.total_personas,
            eligible_count=final_cohort_res.eligible_count,
            ineligible_count=final_cohort_res.ineligible_count,
            eligibility_rate=round(final_cohort_res.eligibility_rate, 4),
            mean_awareness=round(final_cohort_res.average_awareness_score, 4),
            mean_perceived_benefit=round(final_cohort_res.average_perceived_benefit_score, 4),
            mean_application_probability=round(final_cohort_res.average_application_probability, 4),
            expected_uptake_probability=round(final_cohort_res.average_expected_uptake_probability, 4),
            realized_uptake_count=final_cohort_res.benefit_received_count,
            realized_uptake_rate=round(final_cohort_res.uptake_rate, 4),
            total_estimated_fee_relief_inr=final_cohort_res.total_estimated_fee_relief_inr,
            average_fee_relief_per_eligible_inr=final_cohort_res.average_fee_relief_per_eligible_inr,
            total_tuition_fee_relief_inr=final_cohort_res.total_tuition_fee_relief_inr,
            total_exam_fee_relief_inr=final_cohort_res.total_exam_fee_relief_inr,
            total_net_payable_tuition_fee_inr=final_cohort_res.total_net_payable_tuition_fee_inr,
            total_net_payable_exam_fee_inr=final_cohort_res.total_net_payable_exam_fee_inr,
            total_net_payable_fee_inr=final_cohort_res.total_net_payable_fee_inr,
            policy_mode=final_cohort_res.policy_mode,
            policy_version=final_cohort_res.policy_version,
            is_provisional=final_cohort_res.is_provisional,
            provisional_notes=list(final_cohort_res.assumptions_and_limitations) if final_cohort_res.is_provisional else [],
        )

        # 6. Map Step Metrics
        step_metrics: List[StepMetric] = []
        for s_idx, s_res in enumerate(raw_result.step_cohort_results, start=1):
            interactions_in_step = raw_result.interactions_by_step.get(s_idx, [])
            step_metrics.append(
                StepMetric(
                    step_number=s_idx,
                    eligible_count=s_res.eligible_count,
                    mean_awareness=round(s_res.average_awareness_score, 4),
                    mean_perceived_benefit=round(s_res.average_perceived_benefit_score, 4),
                    mean_application_probability=round(s_res.average_application_probability, 4),
                    expected_uptake_probability=round(s_res.average_expected_uptake_probability, 4),
                    realized_uptake_count=s_res.benefit_received_count,
                    interaction_count=len(interactions_in_step)
                )
            )

        # 7. Map Network Topology
        net_summary = raw_result.network_summary
        network = NetworkTopology(
            total_nodes=net_summary.get("total_nodes", cohort_size),
            total_edges=net_summary.get("total_edges", 0),
            max_degree_limit=net_summary.get("max_degree_limit", 2),
            adjacency_list=net_summary.get("adjacency_list", {})
        )

        # 8. Deterministically select 10 featured personas using simulation seed
        import random
        sample_rng = random.Random(req.seed)
        k_sample = min(10, len(cohort))
        featured_indices = sorted(sample_rng.sample(range(len(cohort)), k=k_sample))
        featured_personas_raw = [cohort[i] for i in featured_indices]
        featured_step_outs = [final_cohort_res.individual_results[i] for i in featured_indices]
        featured_ids = {p.persona_id for p in featured_personas_raw}

        persona_name_map = {p.persona_id: p.name for p in cohort}

        # 9. Extract interactions involving the featured personas
        featured_interactions_map: Dict[str, List[InteractionRecordDTO]] = {p_id: [] for p_id in featured_ids}
        featured_interactions_all: List[InteractionRecordDTO] = []
        seen_interaction_keys = set()
        for s_idx in range(1, req.simulation_steps + 1):
            for r in raw_result.interactions_by_step.get(s_idx, []):
                s_id = r.get("sender_id", "")
                r_id = r.get("receiver_id", "")
                if s_id in featured_ids or r_id in featured_ids:
                    dto = InteractionRecordDTO(
                        simulation_step=s_idx,
                        sender_id=s_id,
                        sender_name=persona_name_map.get(s_id, s_id),
                        receiver_id=r_id,
                        receiver_name=persona_name_map.get(r_id, r_id),
                        interaction_topic=r.get("interaction_topic", "SCHEME_AWARENESS"),
                        sender_message=r.get("sender_message", ""),
                        receiver_response=r.get("receiver_response", ""),
                        state_changed=r.get("state_changed", False),
                        state_changes=r.get("state_changes", {})
                    )
                    if s_id in featured_ids:
                        featured_interactions_map[s_id].append(dto)
                    if r_id in featured_ids:
                        featured_interactions_map[r_id].append(dto)
                    inter_key = (s_idx, s_id, r_id, dto.interaction_topic, dto.sender_message)
                    if inter_key not in seen_interaction_keys:
                        seen_interaction_keys.add(inter_key)
                        featured_interactions_all.append(dto)

        # 10. Map Featured Persona DTOs
        personas_out: List[FeaturedPersonaDTO] = []
        for p, step_out in zip(featured_personas_raw, featured_step_outs):
            ev = raw_result.state_evolution_summary.get(p.persona_id, {})
            personas_out.append(
                FeaturedPersonaDTO(
                    persona_id=p.persona_id,
                    name=p.name,
                    gender=p.gender,
                    age=p.age,
                    district=p.district,
                    taluka=getattr(p, "taluka", p.district) or p.district,
                    course_name=p.course_name,
                    is_professional_course=p.is_professional_course,
                    institution_type=p.institution_type.value,
                    admission_mode=p.admission_mode.value,
                    caste_category=p.caste_category,
                    family_income=p.family_income,
                    annual_tuition_fee=p.annual_tuition_fee,
                    attendance_percentage=p.attendance_percentage,
                    previous_year_passed=p.previous_year_passed,
                    first_generation_learner=p.first_generation_learner,
                    is_statutorily_eligible=step_out.is_eligible,
                    estimated_fee_relief_inr=step_out.estimated_fee_relief_inr,
                    statutory_failure_reasons=step_out.statutory_failure_reasons,
                    annual_exam_fee=step_out.annual_exam_fee,
                    tuition_fee_relief_inr=step_out.tuition_fee_relief_inr,
                    exam_fee_relief_inr=step_out.exam_fee_relief_inr,
                    net_payable_tuition_fee=step_out.net_payable_tuition_fee,
                    net_payable_exam_fee=step_out.net_payable_exam_fee,
                    total_net_payable_fee=step_out.total_net_payable_fee,
                    policy_version=step_out.policy_version,
                    is_provisional=step_out.is_provisional,
                    provisional_notes=list(final_cohort_res.assumptions_and_limitations) if step_out.is_provisional else [],
                    initial_awareness=ev.get("initial_awareness", p.initial_awareness),
                    final_awareness=ev.get("final_awareness", p.initial_awareness),
                    awareness_gain=ev.get("awareness_gain", 0.0),
                    initial_trust=ev.get("initial_trust", p.institutional_trust),
                    final_trust=ev.get("final_trust", p.institutional_trust),
                    digital_literacy=p.digital_literacy,
                    document_readiness=p.document_readiness,
                    application_probability=round(step_out.application_probability, 4),
                    completion_probability=round(step_out.completion_probability, 4),
                    final_state=step_out.final_simulation_state,
                    stated_intention=step_out.stated_intention,
                    major_barriers=step_out.perceived_barriers,
                    inner_monologue=step_out.inner_monologue,
                    interaction_history=featured_interactions_map.get(p.persona_id, [])
                )
            )

        # 11. Build Deterministic Pre-Launch Risk Report across FULL cohort (never just 10 featured)
        risk_report_dict = build_risk_report_from_multistep(
            personas=cohort,
            multi_step_result=raw_result,
            policy_config=counterfactual_config,
        )
        risk_narrative = generate_risk_report_narrative(risk_report_dict, provider)
        risk_report_dto = RiskReportDTO(**risk_report_dict, narrative=risk_narrative)

        return SimulationResponse(
            metadata=metadata,
            provenance_breakdown=provenance,
            aggregate_metrics=agg_metrics,
            step_metrics=step_metrics,
            network_topology=network,
            personas=personas_out,
            interactions=featured_interactions_all,
            featured_personas=personas_out,
            risk_report=risk_report_dto,
        )

    @classmethod
    def generate_statewide_cohort(cls, seed: int = 42) -> StatewideCohortResponse:
        """
        Generates the statewide cohort of 1,000 student personas distributed across
        all 36 configured districts according to Census 2011 population weighting.
        Evaluates baseline statutory eligibility for each persona.
        """
        from simulation.district_config import (
            STATEWIDE_POPULATION_ALLOCATION_36,
        )

        cohort = SyntheticPersonaGenerator.generate_weighted_state_population(
            district_quotas=STATEWIDE_POPULATION_ALLOCATION_36,
            seed=seed
        )
        personas_out: List[PersonaOutput] = []

        for p in cohort:
            eval_res = RajarshiShahuPolicyEngine.evaluate_eligibility(p)
            personas_out.append(
                PersonaOutput(
                    persona_id=p.persona_id,
                    name=p.name,
                    gender=p.gender,
                    age=p.age,
                    district=p.district,
                    taluka=getattr(p, "taluka", p.district) or p.district,
                    course_name=p.course_name,
                    is_professional_course=p.is_professional_course,
                    institution_type=p.institution_type.value,
                    admission_mode=p.admission_mode.value,
                    caste_category=p.caste_category,
                    family_income=p.family_income,
                    annual_tuition_fee=p.annual_tuition_fee,
                    attendance_percentage=p.attendance_percentage,
                    previous_year_passed=p.previous_year_passed,
                    first_generation_learner=p.first_generation_learner,
                    is_statutorily_eligible=eval_res.is_eligible,
                    estimated_fee_relief_inr=eval_res.estimated_fee_relief_inr,
                    statutory_failure_reasons=eval_res.failure_reasons,
                    initial_awareness=p.initial_awareness,
                    final_awareness=p.initial_awareness,
                    awareness_gain=0.0,
                    initial_trust=p.institutional_trust,
                    final_trust=p.institutional_trust,
                    digital_literacy=p.digital_literacy,
                    document_readiness=p.document_readiness,
                    application_probability=0.0,
                    completion_probability=0.0,
                    final_state=p.current_state.value,
                    stated_intention="Cohort baseline initialized (pre-simulation).",
                    major_barriers=[],
                    inner_monologue=""
                )
            )

        return StatewideCohortResponse(
            total_count=len(cohort),
            district_allocations=STATEWIDE_POPULATION_ALLOCATION_36,
            missing_district="None (All 36 districts allocated)",
            seed=seed,
            personas=personas_out,
        )

    @classmethod
    def execute_statewide_simulation(
        cls,
        req: StatewideSimulationRequest,
    ) -> StatewideSimulationResponse:
        """
        Executes a multi-step simulation across the complete 1,000-persona statewide cohort.
        Aggregates macro KPIs across all 1,000 personas, compiles district-wise outcomes for all
        36 districts, and deterministically samples exactly 10 featured personas with complete
        peer interaction histories for frontend presentation.
        """
        import random
        from simulation.district_config import STATEWIDE_POPULATION_ALLOCATION_36

        # 1. Statewide simulations ALWAYS use offline StubLLMProvider
        provider, provider_label = resolve_llm_provider(
            is_statewide=True,
            cohort_size=sum(STATEWIDE_POPULATION_ALLOCATION_36.values()),
            requested_model=getattr(req, "gemini_model", None),
        )

        # 2. Generate complete statewide cohort across 36 districts (N=1,000)
        cohort = SyntheticPersonaGenerator.generate_weighted_state_population(
            district_quotas=STATEWIDE_POPULATION_ALLOCATION_36,
            seed=req.seed
        )

        run_id = f"statewide-run-{uuid.uuid4()}"

        # 3. Execute multi-step simulation on the complete 1,000 cohort
        engine = SimulationEngine(llm_provider=provider)
        raw_result: MultiStepSimulationResult = engine.run_multistep_cohort(
            personas=cohort,
            total_steps=req.simulation_steps,
            cohort_name="Maharashtra-Statewide-1000-Cohort",
            seed=req.seed,
            enable_social_interaction=True,
            max_connections_per_persona=2,
        )

        final_cohort_res = raw_result.final_cohort_result
        persona_name_map = {p.persona_id: p.name for p in cohort}

        # 4. Deterministically select 10 featured personas using simulation seed
        sample_rng = random.Random(req.seed)
        featured_indices = sorted(sample_rng.sample(range(len(cohort)), k=10))
        featured_personas_raw = [cohort[i] for i in featured_indices]
        featured_step_outs = [final_cohort_res.individual_results[i] for i in featured_indices]
        featured_ids = {p.persona_id for p in featured_personas_raw}

        # 5. Extract interactions involving the featured personas
        featured_interactions_map: Dict[str, List[InteractionRecordDTO]] = {p_id: [] for p_id in featured_ids}
        featured_interactions_all: List[InteractionRecordDTO] = []
        seen_interaction_keys = set()
        for s_idx in range(1, req.simulation_steps + 1):
            for r in raw_result.interactions_by_step.get(s_idx, []):
                s_id = r.get("sender_id", "")
                r_id = r.get("receiver_id", "")
                if s_id in featured_ids or r_id in featured_ids:
                    dto = InteractionRecordDTO(
                        simulation_step=s_idx,
                        sender_id=s_id,
                        sender_name=persona_name_map.get(s_id, s_id),
                        receiver_id=r_id,
                        receiver_name=persona_name_map.get(r_id, r_id),
                        interaction_topic=r.get("interaction_topic", "SCHEME_AWARENESS"),
                        sender_message=r.get("sender_message", ""),
                        receiver_response=r.get("receiver_response", ""),
                        state_changed=r.get("state_changed", False),
                        state_changes=r.get("state_changes", {})
                    )
                    if s_id in featured_ids:
                        featured_interactions_map[s_id].append(dto)
                    if r_id in featured_ids:
                        featured_interactions_map[r_id].append(dto)
                    inter_key = (s_idx, s_id, r_id, dto.interaction_topic, dto.sender_message)
                    if inter_key not in seen_interaction_keys:
                        seen_interaction_keys.add(inter_key)
                        featured_interactions_all.append(dto)

        # 6. Map Featured Personas DTOs
        featured_dtos: List[FeaturedPersonaDTO] = []
        for p, step_out in zip(featured_personas_raw, featured_step_outs):
            ev = raw_result.state_evolution_summary.get(p.persona_id, {})
            featured_dtos.append(
                FeaturedPersonaDTO(
                    persona_id=p.persona_id,
                    name=p.name,
                    gender=p.gender,
                    age=p.age,
                    district=p.district,
                    taluka=getattr(p, "taluka", p.district) or p.district,
                    course_name=p.course_name,
                    is_professional_course=p.is_professional_course,
                    institution_type=p.institution_type.value,
                    admission_mode=p.admission_mode.value,
                    caste_category=p.caste_category,
                    family_income=p.family_income,
                    annual_tuition_fee=p.annual_tuition_fee,
                    attendance_percentage=p.attendance_percentage,
                    previous_year_passed=p.previous_year_passed,
                    first_generation_learner=p.first_generation_learner,
                    is_statutorily_eligible=step_out.is_eligible,
                    estimated_fee_relief_inr=step_out.estimated_fee_relief_inr,
                    statutory_failure_reasons=step_out.statutory_failure_reasons,
                    initial_awareness=ev.get("initial_awareness", p.initial_awareness),
                    final_awareness=ev.get("final_awareness", p.initial_awareness),
                    awareness_gain=ev.get("awareness_gain", 0.0),
                    initial_trust=ev.get("initial_trust", p.institutional_trust),
                    final_trust=ev.get("final_trust", p.institutional_trust),
                    digital_literacy=p.digital_literacy,
                    document_readiness=p.document_readiness,
                    application_probability=round(step_out.application_probability, 4),
                    completion_probability=round(step_out.completion_probability, 4),
                    final_state=step_out.final_simulation_state,
                    stated_intention=step_out.stated_intention,
                    major_barriers=step_out.perceived_barriers,
                    inner_monologue=step_out.inner_monologue,
                    interaction_history=featured_interactions_map.get(p.persona_id, [])
                )
            )

        # 7. Aggregate District Results across all 36 districts using ALL 1,000 personas
        district_results: List[DistrictSimulationResultDTO] = []
        district_personas_map: Dict[str, List[Tuple[StudentPersona, SimulationStepOutput]]] = {
            d: [] for d in STATEWIDE_POPULATION_ALLOCATION_36
        }
        for p, step_out in zip(cohort, final_cohort_res.individual_results):
            if p.district in district_personas_map:
                district_personas_map[p.district].append((p, step_out))
            else:
                district_personas_map.setdefault(p.district, []).append((p, step_out))

        for dist_name, expected_count in STATEWIDE_POPULATION_ALLOCATION_36.items():
            dp_list = district_personas_map.get(dist_name, [])
            d_total = len(dp_list)
            d_eligible = sum(1 for _, so in dp_list if so.is_eligible)
            d_ineligible = d_total - d_eligible
            d_attempted = sum(1 for _, so in dp_list if so.attempted_application)
            d_completed = sum(1 for _, so in dp_list if so.completed_application)
            d_beneficiaries = sum(1 for _, so in dp_list if so.benefit_received)
            d_relief = sum(so.estimated_fee_relief_inr for _, so in dp_list)
            d_avg_relief = round(d_relief / d_eligible, 2) if d_eligible > 0 else 0.0
            d_mean_aw = round(sum(so.awareness_score for _, so in dp_list) / d_total, 4) if d_total > 0 else 0.0
            d_mean_app_prob = round(sum(so.application_probability for _, so in dp_list) / d_total, 4) if d_total > 0 else 0.0
            d_uptake_rate = round(d_beneficiaries / d_total, 4) if d_total > 0 else 0.0
            d_elig_rate = round(d_eligible / d_total, 4) if d_total > 0 else 0.0

            district_results.append(
                DistrictSimulationResultDTO(
                    district_name=dist_name,
                    allocated_personas=d_total,
                    eligible_count=d_eligible,
                    ineligible_count=d_ineligible,
                    eligibility_rate=d_elig_rate,
                    attempted_applications=d_attempted,
                    completed_applications=d_completed,
                    realized_beneficiaries=d_beneficiaries,
                    uptake_rate=d_uptake_rate,
                    total_estimated_fee_relief_inr=d_relief,
                    average_relief_per_eligible_inr=d_avg_relief,
                    mean_awareness=d_mean_aw,
                    mean_application_probability=d_mean_app_prob
                )
            )

        # 8. Compute Top Barriers and Step Metrics across all 1,000 personas
        barrier_counts: Dict[str, int] = {}
        for so in final_cohort_res.individual_results:
            for b in so.perceived_barriers:
                barrier_counts[b] = barrier_counts.get(b, 0) + 1

        step_metrics: List[StepMetric] = []
        for s_idx, s_res in enumerate(raw_result.step_cohort_results, start=1):
            interactions_in_step = raw_result.interactions_by_step.get(s_idx, [])
            step_metrics.append(
                StepMetric(
                    step_number=s_idx,
                    eligible_count=s_res.eligible_count,
                    mean_awareness=round(s_res.average_awareness_score, 4),
                    mean_perceived_benefit=round(s_res.average_perceived_benefit_score, 4),
                    mean_application_probability=round(s_res.average_application_probability, 4),
                    expected_uptake_probability=round(s_res.average_expected_uptake_probability, 4),
                    realized_uptake_count=s_res.benefit_received_count,
                    interaction_count=len(interactions_in_step)
                )
            )

        # Initial vs Final awareness means
        initial_awarenesses = [p.initial_awareness for p in cohort]
        mean_initial_aw = round(sum(initial_awarenesses) / len(initial_awarenesses), 4) if initial_awarenesses else 0.0
        mean_final_aw = round(final_cohort_res.average_awareness_score, 4)
        mean_gain = round(mean_final_aw - mean_initial_aw, 4)

        # 9. Build Summary DTO
        summary_dto = StatewideSimulationSummaryDTO(
            total_personas=final_cohort_res.total_personas,
            eligible_count=final_cohort_res.eligible_count,
            ineligible_count=final_cohort_res.ineligible_count,
            eligibility_rate=round(final_cohort_res.eligibility_rate, 4),
            mean_initial_awareness=mean_initial_aw,
            mean_final_awareness=mean_final_aw,
            mean_awareness_gain=mean_gain,
            mean_perceived_benefit=round(final_cohort_res.average_perceived_benefit_score, 4),
            mean_application_probability=round(final_cohort_res.average_application_probability, 4),
            expected_uptake_probability=round(final_cohort_res.average_expected_uptake_probability, 4),
            attempted_applications_count=final_cohort_res.attempted_application_count,
            completed_applications_count=final_cohort_res.completed_application_count,
            realized_beneficiaries_count=final_cohort_res.benefit_received_count,
            realized_uptake_rate=round(final_cohort_res.uptake_rate, 4),
            total_estimated_fee_relief_inr=final_cohort_res.total_estimated_fee_relief_inr,
            average_fee_relief_per_eligible_inr=final_cohort_res.average_fee_relief_per_eligible_inr,
            ineligibility_reasons_summary=final_cohort_res.ineligibility_reasons_summary,
            simulation_state_distribution=final_cohort_res.state_distribution,
            top_application_barriers=barrier_counts,
            step_metrics=step_metrics
        )

        metadata_dto = StatewideSimulationMetadataDTO(
            run_id=run_id,
            seed=req.seed,
            simulation_steps=req.simulation_steps,
            scheme_name=RajarshiShahuPolicyEngine.SCHEME_NAME,
            scheme_code="RCSMS-EBC",
            total_districts_configured=len(STATEWIDE_POPULATION_ALLOCATION_36),
            total_personas_processed=len(cohort),
            llm_provider=provider_label,
            completion_status="SUCCESS",
            assumed_reimbursement_rate=0.50,
            data_disclaimer=(
                "Statewide cohort (N=1,000) proportionally allocated across all 36 Maharashtra districts. "
                "District allocations are provisional synthetic quotas derived from Census 2011 population weighting, "
                "not verified student-population statistics or administrative census facts. "
                "Demographics grounded in division-level urbanization and census benchmarks. "
                "Behavioral attributes, peer diffusion dynamics, and dialogue are synthetic simulation models."
            )
        )

        # 10. Build Deterministic Pre-Launch Risk Report across ALL 1,000 personas & 36 districts
        risk_report_dict = build_risk_report_from_multistep(
            personas=cohort,
            multi_step_result=raw_result,
        )
        risk_narrative = generate_risk_report_narrative(risk_report_dict, provider)
        risk_report_dto = RiskReportDTO(**risk_report_dict, narrative=risk_narrative)

        return StatewideSimulationResponse(
            simulation_summary=summary_dto,
            district_results=district_results,
            featured_personas=featured_dtos,
            simulation_metadata=metadata_dto,
            interactions=featured_interactions_all,
            risk_report=risk_report_dto,
        )
