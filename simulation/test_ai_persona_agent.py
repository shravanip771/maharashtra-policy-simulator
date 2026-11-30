"""
Unit tests for AI Persona Agent Reasoning Layer (Phase 2 Milestone).

Verifies:
1. Structured schema completeness for PersonaReasoningOutput.
2. Preservation of persona_id across agent execution.
3. Authoritative separation of deterministic statutory eligibility from LLM reasoning.
4. Prompt generation includes explicit factuality and safety constraints.
5. StubLLMProvider deterministic execution with zero external keys.
6. JSON extraction and schema parsing logic.
7. End-to-end single persona simulation execution.
8. Zero regressions across existing test suites.
"""

from unittest.mock import patch, MagicMock
import io
import os
import json
import urllib.error

from simulation.persona import StudentPersona, InstitutionType, AdmissionMode, PersonalityTraits
from simulation.policy_rules import RajarshiShahuPolicyEngine, PolicyEvaluationResult
from simulation.agent import (
    PersonaAgent,
    BaseLLMProvider,
    StubLLMProvider,
    ConfigurableLLMProvider,
    GeminiLLMProvider,
    PersonaReasoningOutput,
    PersonaCalculatedMetrics,
    build_persona_reasoning_prompt
)
from simulation.engine import SimulationEngine


def create_sample_student(persona_id: str = "TEST-AGENT-001", is_eligible: bool = True) -> StudentPersona:
    """Helper to instantiate a well-formed test persona."""
    return StudentPersona(
        persona_id=persona_id,
        name="Sunita Patil",
        age=19,
        gender="Female",
        district="Dhule",
        is_maharashtra_domicile=True,
        family_income=120000.0 if is_eligible else 950000.0,
        caste_category="General-EBC",
        first_generation_learner=True,
        parental_education_level="Primary",
        course_name="B.Tech Computer Engineering",
        course_level="Undergraduate",
        is_professional_course=True,
        institution_type=InstitutionType.PRIVATE_UNAIDED,
        admission_mode=AdmissionMode.CAP if is_eligible else AdmissionMode.MANAGEMENT_QUOTA,
        annual_tuition_fee=90000.0,
        attendance_percentage=85.0 if is_eligible else 65.0,
        previous_year_passed=True,
        previous_year_percentage=74.0,
        academic_gap_years=0,
        digital_literacy=0.65,
        initial_awareness=0.50,
        document_readiness=0.70,
        financial_urgency=0.85,
        peer_network_support=0.55,
        personality=PersonalityTraits(
            patience=0.60,
            diligence=0.75,
            risk_aversion=0.45,
            self_advocacy=0.65
        )
    )


def test_structured_persona_reasoning_schema():
    """Verifies that the structured output contains all required fields and backward-compatible properties."""
    student = create_sample_student("TEST-AGENT-001")
    engine = SimulationEngine()
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
    
    agent = PersonaAgent(persona=student)
    metrics = agent.compute_baseline_metrics(policy_eval)
    reasoning_out: PersonaReasoningOutput = agent.reason(policy_eval, metrics)

    # Required structured schema fields
    assert reasoning_out.persona_id == "TEST-AGENT-001"
    assert isinstance(reasoning_out.perceived_awareness, float)
    assert isinstance(reasoning_out.perceived_benefit, float)
    assert isinstance(reasoning_out.application_intention, str)
    assert reasoning_out.completion_confidence in ["High", "Moderate", "Low"]
    assert isinstance(reasoning_out.main_barriers, list)
    assert len(reasoning_out.reasoning) > 0
    assert reasoning_out.recommended_next_action in [
        "SUBMIT_APPLICATION",
        "ATTEMPT_WITH_RISK_OF_DROPOUT",
        "ABANDON_APPLICATION",
        "DROP_OUT"
    ]

    # Backward compatibility properties
    assert reasoning_out.inner_monologue == reasoning_out.reasoning
    assert reasoning_out.stated_intention == reasoning_out.application_intention
    assert reasoning_out.perceived_barriers == reasoning_out.main_barriers
    assert reasoning_out.chosen_action == reasoning_out.recommended_next_action
    assert reasoning_out.confidence_level == reasoning_out.completion_confidence

    # JSON serialization and deserialization
    json_dict = reasoning_out.to_dict()
    assert json_dict["persona_id"] == "TEST-AGENT-001"
    parsed_back = PersonaReasoningOutput.from_dict(json_dict)
    assert parsed_back.persona_id == reasoning_out.persona_id
    assert parsed_back.recommended_next_action == reasoning_out.recommended_next_action
    print("PASS: test_structured_persona_reasoning_schema")


def test_deterministic_eligibility_authority():
    """Verifies that the LLM reasoning agent cannot alter or override deterministic statutory eligibility."""
    ineligible_student = create_sample_student("TEST-INELIGIBLE-002", is_eligible=False)
    
    # 1. Deterministic evaluation fails
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(ineligible_student)
    assert policy_eval.is_eligible is False
    assert policy_eval.estimated_fee_relief_inr == 0.0
    assert len(policy_eval.failure_reasons) >= 2

    # 2. Agent reasoning reflects ineligibility
    agent = PersonaAgent(persona=ineligible_student)
    metrics = agent.compute_baseline_metrics(policy_eval)
    reasoning_out = agent.reason(policy_eval, metrics)

    assert metrics.application_probability == 0.0
    assert metrics.final_benefit_received is False
    assert reasoning_out.recommended_next_action == "ABANDON_APPLICATION"
    assert "ineligib" in reasoning_out.application_intention.lower()

    # 3. SimulationEngine step preserves deterministic failure
    engine = SimulationEngine()
    step_out = engine.run_step(ineligible_student)
    assert step_out.is_eligible is False
    assert step_out.estimated_fee_relief_inr == 0.0
    assert step_out.final_simulation_state == "REJECTED"
    print("PASS: test_deterministic_eligibility_authority")


def test_prompt_safeguards_against_hallucination():
    """Verifies that the constructed LLM prompt contains strict safety instructions and full persona payload."""
    student = create_sample_student("TEST-PROMPT-003")
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
    agent = PersonaAgent(persona=student)
    metrics = agent.compute_baseline_metrics(policy_eval)

    prompt = build_persona_reasoning_prompt(student, policy_eval, metrics)

    assert "STRICT SAFETY & FACTUALITY CONSTRAINTS" in prompt["system"]
    assert "DO NOT override or contradict the deterministic statutory eligibility status" in prompt["system"]
    assert "DO NOT invent official scheme rules" in prompt["system"]
    assert "simulated estimates, not real-world factual claims" in prompt["system"]

    # Verify user payload contains structured inputs
    user_data = prompt["user"]
    assert student.persona_id in user_data
    assert "deterministic_policy_evaluation" in user_data
    assert "required_json_schema" in user_data
    print("PASS: test_prompt_safeguards_against_hallucination")


def test_json_extraction_utility():
    """Verifies that ConfigurableLLMProvider._extract_json handles markdown code fences and clean JSON."""
    raw_clean = '{"persona_id": "TEST-01", "perceived_awareness": 0.8, "recommended_next_action": "SUBMIT_APPLICATION"}'
    parsed1 = ConfigurableLLMProvider._extract_json(raw_clean)
    assert parsed1["persona_id"] == "TEST-01"

    raw_fenced = '```json\n{"persona_id": "TEST-02", "perceived_benefit": 0.75, "recommended_next_action": "SUBMIT_APPLICATION"}\n```'
    parsed2 = ConfigurableLLMProvider._extract_json(raw_fenced)
    assert parsed2["persona_id"] == "TEST-02"
    assert parsed2["perceived_benefit"] == 0.75
    print("PASS: test_json_extraction_utility")


def test_gemini_provider_offline_initialization_and_safety():
    """Verifies GeminiLLMProvider initialization, security representation, and missing-key handling."""
    # 1. Missing API key with fallback=False raises ValueError
    provider = GeminiLLMProvider(api_key="", fallback_to_stub=False)
    student = create_sample_student("TEST-GEMINI-001")
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
    agent = PersonaAgent(persona=student, llm_provider=provider)
    metrics = agent.compute_baseline_metrics(policy_eval)

    try:
        provider.generate_persona_reasoning(student, policy_eval, metrics)
        assert False, "Expected ValueError when GEMINI_API_KEY is missing"
    except ValueError as e:
        assert "GEMINI_API_KEY" in str(e)

    # 2. Missing API key with fallback=True succeeds via Stub
    fallback_provider = GeminiLLMProvider(api_key="", fallback_to_stub=True)
    fallback_res = fallback_provider.generate_persona_reasoning(student, policy_eval, metrics)
    assert fallback_res.persona_id == "TEST-GEMINI-001"
    assert fallback_res.recommended_next_action == "SUBMIT_APPLICATION"

    # 3. Security: __repr__ must never expose secrets
    secret_key = "AIzaSySecretTestKeyNeverExposeInLogs12345"
    secure_provider = GeminiLLMProvider(api_key=secret_key, model_name="gemini-3.8-flash")
    repr_str = repr(secure_provider)
    assert secret_key not in repr_str
    assert "gemini-3.8-flash" in repr_str

    # 4. Timeout configuration: Default is 90.0s, explicit parameter works, and env var works
    assert secure_provider.timeout_seconds == 90.0

    custom_provider = GeminiLLMProvider(api_key="test", timeout_seconds=45.0)
    assert custom_provider.timeout_seconds == 45.0

    try:
        os.environ["GEMINI_TIMEOUT_SECONDS"] = "120.5"
        env_provider = GeminiLLMProvider(api_key="test")
        assert env_provider.timeout_seconds == 120.5
    finally:
        os.environ.pop("GEMINI_TIMEOUT_SECONDS", None)

    print("PASS: test_gemini_provider_offline_initialization_and_safety")


def test_gemini_provider_mock_response_and_statutory_guardrail():
    """Verifies GeminiLLMProvider response parsing and statutory ineligibility enforcement offline via mock."""
    mock_gemini_body = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                '{\n'
                                '  "persona_id": "TEST-GEMINI-INELIGIBLE",\n'
                                '  "perceived_awareness": 0.85,\n'
                                '  "perceived_benefit": 0.0,\n'
                                '  "application_intention": "I thought about applying, but I make too much money.",\n'
                                '  "completion_confidence": "Low",\n'
                                '  "main_barriers": ["Income exceeds 8 Lakh threshold."],\n'
                                '  "reasoning": "My family income is 9.5 Lakh so I am not eligible.",\n'
                                '  "recommended_next_action": "SUBMIT_APPLICATION"\n'
                                '}'
                            )
                        }
                    ],
                    "role": "model"
                },
                "finishReason": "STOP"
            }
        ]
    }

    ineligible_student = create_sample_student("TEST-GEMINI-INELIGIBLE", is_eligible=False)
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(ineligible_student)
    assert policy_eval.is_eligible is False

    provider = GeminiLLMProvider(api_key="mock_key_for_testing", fallback_to_stub=False)
    agent = PersonaAgent(persona=ineligible_student, llm_provider=provider)
    metrics = agent.compute_baseline_metrics(policy_eval)

    # Mock urllib.request.urlopen
    mock_response = MagicMock()
    mock_response.read.return_value = json.dumps(mock_gemini_body).encode("utf-8")
    mock_response.__enter__.return_value = mock_response

    with patch("urllib.request.urlopen", return_value=mock_response):
        out = provider.generate_persona_reasoning(ineligible_student, policy_eval, metrics)
        # Even though LLM mock hallucinated SUBMIT_APPLICATION, statutory safeguard overrode it
        assert out.persona_id == "TEST-GEMINI-INELIGIBLE"
        assert out.recommended_next_action == "ABANDON_APPLICATION"
        assert out.perceived_awareness == 0.85
        assert "Income exceeds" in out.main_barriers[0]

    print("PASS: test_gemini_provider_mock_response_and_statutory_guardrail")


def test_gemini_provider_network_failure_fallback_to_stub():
    """
    Verifies that when urllib.request.urlopen raises a network failure (URLError: Network unreachable)
    and fallback_to_stub=True:
    1. The provider catches the exception and falls back to StubLLMProvider.
    2. A valid PersonaReasoningOutput is returned.
    3. The simulation/reasoning does not fail or crash.
    4. Real network is never accessed.
    """
    student = create_sample_student("TEST-GEMINI-NET-FAIL", is_eligible=True)
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
    provider = GeminiLLMProvider(api_key="valid_dummy_key_to_bypass_empty_check", fallback_to_stub=True)
    agent = PersonaAgent(persona=student, llm_provider=provider)
    metrics = agent.compute_baseline_metrics(policy_eval)

    # 1. Test persona reasoning fallback under network failure
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Network unreachable")) as mock_urlopen:
        out = provider.generate_persona_reasoning(student, policy_eval, metrics)
        assert mock_urlopen.called
        assert out is not None
        assert out.persona_id == "TEST-GEMINI-NET-FAIL"
        assert out.recommended_next_action in ("SUBMIT_APPLICATION", "EVALUATE_FURTHER", "ABANDON_APPLICATION")
        assert len(out.stated_intention) > 0
        assert len(out.inner_monologue) > 0

    # 2. Test peer interaction fallback under network failure
    receiver = create_sample_student("TEST-RECEIVER-NET-FAIL", is_eligible=True)
    receiver_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(receiver)
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Network unreachable")) as mock_urlopen_dialogue:
        dialogue = provider.generate_peer_interaction(
            sender=student,
            sender_eval=policy_eval,
            receiver=receiver,
            receiver_eval=receiver_eval,
            topic="SCHEME_AWARENESS",
            step_index=1,
        )
        assert mock_urlopen_dialogue.called
        assert dialogue is not None
        assert dialogue.sender_id == "TEST-GEMINI-NET-FAIL"
        assert dialogue.receiver_id == "TEST-RECEIVER-NET-FAIL"
        assert len(dialogue.sender_message) > 0
        assert len(dialogue.receiver_response) > 0

    # 3. Test multi-step simulation engine execution with failing Gemini provider
    engine = SimulationEngine(llm_provider=provider)
    with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Network unreachable")):
        sim_res = engine.run_step(persona=student, step_index=1)
        assert sim_res is not None
        assert sim_res.persona_id == "TEST-GEMINI-NET-FAIL"
        assert sim_res.inner_monologue is not None
        assert len(sim_res.inner_monologue) > 0

    print("PASS: test_gemini_provider_network_failure_fallback_to_stub")


def test_application_intention_adjustment_defaults_clamping_and_sanitization():
    """Verifies default=0.0, clamping to [-0.15, +0.15], invalid input sanitization, and round-trip serialization."""
    # 1. Default adjustment is zero
    default_out = PersonaReasoningOutput(
        persona_id="ADJ-01",
        perceived_awareness=0.6,
        perceived_benefit=0.7,
        application_intention="Will apply.",
        completion_confidence="High",
        main_barriers=[],
        reasoning="Looks helpful.",
        recommended_next_action="SUBMIT_APPLICATION",
    )
    assert default_out.application_intention_adjustment == 0.0
    serialized = default_out.to_dict()
    assert serialized["application_intention_adjustment"] == 0.0
    assert PersonaReasoningOutput.from_dict(serialized).application_intention_adjustment == 0.0

    # 2. Positive and negative clamping
    pos_clamped = PersonaReasoningOutput.from_dict({"persona_id": "ADJ-02", "application_intention_adjustment": 0.85})
    assert pos_clamped.application_intention_adjustment == 0.15

    neg_clamped = PersonaReasoningOutput.from_dict({"persona_id": "ADJ-03", "application_intention_adjustment": -0.92})
    assert neg_clamped.application_intention_adjustment == -0.15

    in_range = PersonaReasoningOutput.from_dict({"persona_id": "ADJ-04", "application_intention_adjustment": -0.075})
    assert in_range.application_intention_adjustment == -0.075
    assert PersonaReasoningOutput.from_dict(in_range.to_dict()).application_intention_adjustment == -0.075

    # 3. Boolean, non-numeric, NaN, and infinity normalized safely to 0.0
    for bad_val in [True, False, "not_a_number", None, float("nan"), float("inf"), float("-inf"), [0.1], {"v": 0.1}]:
        sanitized = PersonaReasoningOutput.from_dict({"persona_id": "ADJ-BAD", "application_intention_adjustment": bad_val})
        assert sanitized.application_intention_adjustment == 0.0, f"Failed for {bad_val!r}"
        direct = PersonaReasoningOutput(
            persona_id="ADJ-DIRECT",
            perceived_awareness=0.5,
            perceived_benefit=0.5,
            application_intention="Test",
            completion_confidence="Moderate",
            main_barriers=[],
            reasoning="Test",
            recommended_next_action="EVALUATE",
            application_intention_adjustment=bad_val,  # type: ignore[arg-type]
        )
        assert direct.application_intention_adjustment == 0.0, f"Direct init failed for {bad_val!r}"

    print("PASS: test_application_intention_adjustment_defaults_clamping_and_sanitization")


def test_stub_provider_always_returns_zero_adjustment():
    """Verifies StubLLMProvider always returns application_intention_adjustment == 0.0."""
    stub = StubLLMProvider()
    for is_elig in (True, False):
        student = create_sample_student(f"STUB-{is_elig}", is_eligible=is_elig)
        policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
        agent = PersonaAgent(persona=student, llm_provider=stub)
        metrics = agent.compute_baseline_metrics(policy_eval)
        out = stub.generate_persona_reasoning(student, policy_eval, metrics)
        assert out.application_intention_adjustment == 0.0

    print("PASS: test_stub_provider_always_returns_zero_adjustment")


def test_gemini_ineligible_persona_cannot_receive_adjustment():
    """Verifies ineligible personas always get application_intention_adjustment == 0.0 even if Gemini returns non-zero."""
    ineligible_student = create_sample_student("INELIG-ADJ", is_eligible=False)
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(ineligible_student)
    assert policy_eval.is_eligible is False

    provider = GeminiLLMProvider(api_key="mock_key", fallback_to_stub=False)
    metrics = PersonaAgent(ineligible_student, provider).compute_baseline_metrics(policy_eval)

    for raw_adj in (0.15, -0.10):
        mock_body = {
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": json.dumps({
                            "persona_id": "INELIG-ADJ",
                            "perceived_awareness": 0.7,
                            "perceived_benefit": 0.0,
                            "application_intention": "Cannot apply.",
                            "application_intention_adjustment": raw_adj,
                            "completion_confidence": "Low",
                            "main_barriers": ["Ineligible"],
                            "reasoning": "Not eligible.",
                            "recommended_next_action": "SUBMIT_APPLICATION"
                        })
                    }]
                }
            }]
        }
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(mock_body).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        with patch("urllib.request.urlopen", return_value=mock_resp):
            out = provider.generate_persona_reasoning(ineligible_student, policy_eval, metrics)
            assert out.application_intention_adjustment == 0.0
            assert out.recommended_next_action == "ABANDON_APPLICATION"

    print("PASS: test_gemini_ineligible_persona_cannot_receive_adjustment")


def test_gemini_malformed_responses_fallback_safely():
    """Verifies malformed JSON, non-dict JSON, and unexpected candidate structures fall back safely to StubLLMProvider."""
    student = create_sample_student("MALFORMED-01", is_eligible=True)
    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
    provider = GeminiLLMProvider(api_key="mock_key", fallback_to_stub=True)
    metrics = PersonaAgent(student, provider).compute_baseline_metrics(policy_eval)

    malformed_payloads = [
        {"candidates": [{"content": {"parts": [{"text": "not valid json at all {{{"}]}}]},
        {"candidates": [{"content": {"parts": [{"text": "[1, 2, 3]"}]}}]},
        {"candidates": []},
        {"unexpected_root": {}},
    ]

    for body in malformed_payloads:
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(body).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        with patch("urllib.request.urlopen", return_value=mock_resp):
            out = provider.generate_persona_reasoning(student, policy_eval, metrics)
            assert out.persona_id == "MALFORMED-01"
            assert out.application_intention_adjustment == 0.0
            assert out.recommended_next_action == "SUBMIT_APPLICATION"

    print("PASS: test_gemini_malformed_responses_fallback_safely")


def test_prompt_includes_recent_memory_and_omits_predetermined_flags():
    """Verifies recent memory (last 5 relevant events) is included in prompt and predetermined flags are omitted."""
    student = create_sample_student("MEM-01", is_eligible=True)
    for step_i in range(1, 8):
        student.record_memory(
            step=step_i,
            event_type="RECEIVED_PEER_INTERACTION",
            details={"peer_id": f"PEER-{step_i}", "topic": "SCHEME_AWARENESS", "state_changed": True},
        )
    # Also record an unrelated/noisy event type that should not displace relevant events
    student.record_memory(step=99, event_type="INTERNAL_DEBUG_NOISE", details={"raw": "ignore"})

    policy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(student)
    metrics = PersonaAgent(student).compute_baseline_metrics(policy_eval)
    prompt = build_persona_reasoning_prompt(student, policy_eval, metrics)
    user_json = json.loads(prompt["user"])

    # Predetermined flags must NOT appear in prompt metrics
    calc_metrics = user_json["deterministic_calculated_metrics"]
    assert "will_attempt_application" not in calc_metrics
    assert "will_complete_application" not in calc_metrics
    assert "application_probability" in calc_metrics

    # Recent memory must contain exactly the last 5 relevant events (steps 3..7)
    recent_mem = user_json["recent_memory"]
    assert len(recent_mem) == 5
    assert [m["step"] for m in recent_mem] == [3, 4, 5, 6, 7]
    assert all(m["event_type"] == "RECEIVED_PEER_INTERACTION" for m in recent_mem)
    assert "application_intention_adjustment" in user_json["required_json_schema"]

    print("PASS: test_prompt_includes_recent_memory_and_omits_predetermined_flags")


class _FixedAdjustmentProvider(BaseLLMProvider):
    """Deterministic test provider returning a fixed application_intention_adjustment."""

    def __init__(self, adjustment: float):
        self.adjustment = adjustment
        self._stub = StubLLMProvider()

    def generate_persona_reasoning(
        self,
        persona: StudentPersona,
        policy_eval: PolicyEvaluationResult,
        metrics: PersonaCalculatedMetrics,
    ) -> PersonaReasoningOutput:
        out = self._stub.generate_persona_reasoning(persona, policy_eval, metrics)
        out.application_intention_adjustment = self.adjustment
        return out

    def generate_peer_interaction(
        self,
        sender: StudentPersona,
        sender_eval: PolicyEvaluationResult,
        receiver: StudentPersona,
        receiver_eval: PolicyEvaluationResult,
        topic: str,
        step_index: int,
    ):
        return self._stub.generate_peer_interaction(
            sender, sender_eval, receiver, receiver_eval, topic, step_index
        )


def _create_borderline_student(
    persona_id: str,
    initial_awareness: float = 0.25,
    document_readiness: float = 0.55,
    digital_literacy: float = 0.60,
    is_eligible: bool = True,
) -> StudentPersona:
    """Creates a deterministic student near the 0.45 attempt threshold with comp_prob >= 0.50."""
    return StudentPersona(
        persona_id=persona_id,
        name="Rohan Deshmukh",
        age=20,
        gender="Male",
        district="Dhule",
        is_maharashtra_domicile=True,
        family_income=180000.0 if is_eligible else 950000.0,
        caste_category="General-EBC",
        first_generation_learner=False,
        parental_education_level="Secondary",
        course_name="B.Tech Mechanical Engineering",
        course_level="Undergraduate",
        is_professional_course=True,
        institution_type=InstitutionType.PRIVATE_UNAIDED,
        admission_mode=AdmissionMode.CAP if is_eligible else AdmissionMode.MANAGEMENT_QUOTA,
        annual_tuition_fee=90000.0,
        attendance_percentage=85.0,
        previous_year_passed=True,
        previous_year_percentage=70.0,
        academic_gap_years=0,
        digital_literacy=digital_literacy,
        initial_awareness=initial_awareness,
        document_readiness=document_readiness,
        financial_urgency=0.50,
        peer_network_support=0.40,
        personality=PersonalityTraits(
            patience=0.50,
            diligence=0.70,
            risk_aversion=0.50,
            self_advocacy=0.40,
        ),
    )


def test_engine_adjustment_crosses_attempt_threshold_up_and_down():
    """Verifies positive/negative adjustments move application_probability across 0.45 without altering completion_probability."""
    # 1. Positive nudge pushes borderline student above 0.45
    s_below = _create_borderline_student("THRESH-UP", initial_awareness=0.15, document_readiness=0.55)
    stub_res = SimulationEngine(llm_provider=StubLLMProvider()).run_step(_create_borderline_student("THRESH-UP", initial_awareness=0.15, document_readiness=0.55))
    assert stub_res.application_probability < 0.45
    assert stub_res.attempted_application is False

    pos_res = SimulationEngine(llm_provider=_FixedAdjustmentProvider(0.12)).run_step(s_below)
    assert pos_res.application_probability == round(stub_res.application_probability + 0.12, 4)
    assert pos_res.application_probability >= 0.45
    assert pos_res.attempted_application is True
    assert pos_res.completion_probability == stub_res.completion_probability
    assert pos_res.awareness_score == stub_res.awareness_score
    assert pos_res.perceived_benefit_score == stub_res.perceived_benefit_score
    assert pos_res.completed_application is True
    assert pos_res.benefit_received is True
    assert pos_res.final_simulation_state == "BENEFIT_RECEIVED"

    # 2. Negative nudge pushes borderline student below 0.45
    s_above = _create_borderline_student("THRESH-DOWN", initial_awareness=0.45, document_readiness=0.60)
    stub_above = SimulationEngine(llm_provider=StubLLMProvider()).run_step(_create_borderline_student("THRESH-DOWN", initial_awareness=0.45, document_readiness=0.60))
    assert stub_above.application_probability >= 0.45
    assert stub_above.attempted_application is True

    neg_res = SimulationEngine(llm_provider=_FixedAdjustmentProvider(-0.12)).run_step(s_above)
    assert neg_res.application_probability == round(stub_above.application_probability - 0.12, 4)
    assert neg_res.application_probability < 0.45
    assert neg_res.attempted_application is False
    assert neg_res.completed_application is False
    assert neg_res.benefit_received is False
    assert neg_res.completion_probability == stub_above.completion_probability
    assert neg_res.final_simulation_state in ("EVALUATING", "DROPPED_OUT")

    print("PASS: test_engine_adjustment_crosses_attempt_threshold_up_and_down")


def test_engine_adjustment_bounds_zero_and_ineligible_safeguards():
    """Verifies [0.0, 0.98] clamping, zero-adjustment identity, and ineligible immunity."""
    from simulation.engine import apply_intention_adjustment

    # 1. Upper bound 0.98 and lower bound 0.0
    high_student = create_sample_student("BOUND-HIGH", is_eligible=True)
    high_student.initial_awareness = 1.0
    high_student.document_readiness = 1.0
    high_student.peer_network_support = 1.0
    high_student.digital_literacy = 1.0
    high_student.personality.self_advocacy = 1.0
    high_res = SimulationEngine(llm_provider=_FixedAdjustmentProvider(0.15)).run_step(high_student)
    assert 0.0 <= high_res.application_probability <= 0.98

    dummy_eval = RajarshiShahuPolicyEngine.evaluate_eligibility(high_student)
    low_metrics = PersonaCalculatedMetrics(
        awareness_score=0.2,
        perceived_benefit_score=0.1,
        application_probability=0.05,
        completion_probability=0.6,
        expected_uptake_probability=0.03,
        will_attempt_application=False,
        will_complete_application=False,
        final_benefit_received=False,
    )
    neg_out = PersonaReasoningOutput(
        persona_id="BOUND-LOW",
        perceived_awareness=0.2,
        perceived_benefit=0.1,
        application_intention="Low",
        completion_confidence="Low",
        main_barriers=[],
        reasoning="Low",
        recommended_next_action="DROP_OUT",
        application_intention_adjustment=-0.15,
    )
    clamped_low = apply_intention_adjustment(low_metrics, neg_out, dummy_eval)
    assert clamped_low.application_probability == 0.0
    assert clamped_low.expected_uptake_probability == 0.0
    assert clamped_low.completion_probability == 0.6

    # 2. Zero adjustment preserves exact metrics object
    zero_out = PersonaReasoningOutput(
        persona_id="ZERO-ADJ",
        perceived_awareness=0.2,
        perceived_benefit=0.1,
        application_intention="Zero",
        completion_confidence="Low",
        main_barriers=[],
        reasoning="Zero",
        recommended_next_action="DROP_OUT",
        application_intention_adjustment=0.0,
    )
    assert apply_intention_adjustment(low_metrics, zero_out, dummy_eval) is low_metrics

    # 3. Ineligible persona cannot attempt or receive benefit even with +0.15 adjustment
    inelig = _create_borderline_student("INELIG-ENGINE", is_eligible=False)
    inelig_res = SimulationEngine(llm_provider=_FixedAdjustmentProvider(0.15)).run_step(inelig)
    assert inelig_res.is_eligible is False
    assert inelig_res.application_probability == 0.0
    assert inelig_res.attempted_application is False
    assert inelig_res.completed_application is False
    assert inelig_res.benefit_received is False
    assert inelig_res.final_simulation_state == "REJECTED"

    print("PASS: test_engine_adjustment_bounds_zero_and_ineligible_safeguards")


def test_multistep_cohort_applies_adjustment_without_compounding():
    """Verifies run_multistep_cohort applies adjustment identically across steps without compounding twice."""
    s_stub = _create_borderline_student("MS-STUB", initial_awareness=0.15, document_readiness=0.55)
    s_ai = _create_borderline_student("MS-AI", initial_awareness=0.15, document_readiness=0.55)

    stub_multi = SimulationEngine(llm_provider=StubLLMProvider()).run_multistep_cohort(
        personas=[s_stub],
        total_steps=3,
        seed=42,
        enable_social_interaction=False,
    )
    ai_multi = SimulationEngine(llm_provider=_FixedAdjustmentProvider(0.12)).run_multistep_cohort(
        personas=[s_ai],
        total_steps=3,
        seed=42,
        enable_social_interaction=False,
    )

    stub_step_probs = [r.individual_results[0].application_probability for r in stub_multi.step_cohort_results]
    ai_step_probs = [r.individual_results[0].application_probability for r in ai_multi.step_cohort_results]

    # Every step adds exactly +0.12 to baseline (never +0.24 or +0.36)
    for base_p, ai_p in zip(stub_step_probs, ai_step_probs):
        assert ai_p == round(base_p + 0.12, 4)

    assert stub_multi.final_cohort_result.individual_results[0].attempted_application is False
    assert ai_multi.final_cohort_result.individual_results[0].attempted_application is True
    assert ai_multi.final_cohort_result.individual_results[0].benefit_received is True
    assert ai_multi.final_cohort_result.benefit_received_count == 1
    assert stub_multi.final_cohort_result.benefit_received_count == 0

    print("PASS: test_multistep_cohort_applies_adjustment_without_compounding")


if __name__ == "__main__":
    test_structured_persona_reasoning_schema()
    test_deterministic_eligibility_authority()
    test_prompt_safeguards_against_hallucination()
    test_json_extraction_utility()
    test_gemini_provider_offline_initialization_and_safety()
    test_gemini_provider_mock_response_and_statutory_guardrail()
    test_gemini_provider_network_failure_fallback_to_stub()
    test_application_intention_adjustment_defaults_clamping_and_sanitization()
    test_stub_provider_always_returns_zero_adjustment()
    test_gemini_ineligible_persona_cannot_receive_adjustment()
    test_gemini_malformed_responses_fallback_safely()
    test_prompt_includes_recent_memory_and_omits_predetermined_flags()
    test_engine_adjustment_crosses_attempt_threshold_up_and_down()
    test_engine_adjustment_bounds_zero_and_ineligible_safeguards()
    test_multistep_cohort_applies_adjustment_without_compounding()
    print("All AI Persona Agent tests passed successfully!")

