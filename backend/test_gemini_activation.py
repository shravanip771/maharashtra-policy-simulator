"""
Focused tests for Checkpoint 3: Strict Gemini Activation, Cohort Limits & Statewide Isolation.
Uses mocks and environment monkeypatching; never makes live Gemini API calls.
"""

from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.main import app
from backend.models import SimulationRequest, StatewideSimulationRequest
from backend.service import resolve_llm_provider, STUB_PROVIDER_LABEL
from simulation.agent import StubLLMProvider, GeminiLLMProvider

client = TestClient(app)


class TestResolveLLMProviderPolicy:
    """Unit tests for centralized resolve_llm_provider activation rules."""

    def test_use_gemini_missing_returns_stub(self, monkeypatch):
        monkeypatch.delenv("USE_GEMINI", raising=False)
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=10)
        assert isinstance(provider, StubLLMProvider)
        assert label == STUB_PROVIDER_LABEL

    def test_use_gemini_zero_returns_stub(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=10)
        assert isinstance(provider, StubLLMProvider)
        assert label == STUB_PROVIDER_LABEL

    def test_use_gemini_one_missing_key_returns_stub(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=10)
        assert isinstance(provider, StubLLMProvider)
        assert label == STUB_PROVIDER_LABEL

    def test_use_gemini_one_whitespace_key_returns_stub(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "   \t\n  ")
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=10)
        assert isinstance(provider, StubLLMProvider)
        assert label == STUB_PROVIDER_LABEL

    def test_valid_env_cohort_size_1_returns_gemini(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "  valid-test-key  ")
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=1)
        assert isinstance(provider, GeminiLLMProvider)
        assert "Google Gemini API" in label
        assert provider.fallback_to_stub is True

    def test_valid_env_cohort_size_100_returns_gemini(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=100)
        assert isinstance(provider, GeminiLLMProvider)
        assert "Google Gemini API" in label

    def test_valid_env_cohort_size_101_returns_stub(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        provider, label = resolve_llm_provider(is_statewide=False, cohort_size=101)
        assert isinstance(provider, StubLLMProvider)
        assert label == STUB_PROVIDER_LABEL

    def test_gemini_init_exception_falls_back_to_stub_without_leaking_key(self, monkeypatch):
        secret = "AIzaSySuperSecretShouldNeverAppear12345"
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", secret)
        with patch("backend.service.GeminiLLMProvider", side_effect=RuntimeError(f"Init failed with {secret}")):
            provider, label = resolve_llm_provider(is_statewide=False, cohort_size=10)
            assert isinstance(provider, StubLLMProvider)
            assert label == STUB_PROVIDER_LABEL


class TestAPIGeminiGatingAndStatewideIsolation:
    """API-level tests confirming request flags cannot bypass env policy and statewide always uses Stub."""

    def test_request_use_gemini_true_with_env_disabled_uses_stub(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        with patch("backend.service.GeminiLLMProvider") as mock_gemini_cls:
            res = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
                "use_gemini": True,
            })
            assert res.status_code == 200
            mock_gemini_cls.assert_not_called()
            assert res.json()["metadata"]["llm_provider"] == STUB_PROVIDER_LABEL

    def test_request_use_gemini_false_with_env_enabled_uses_gemini(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        # Mock urllib.request.urlopen to fail so GeminiLLMProvider (with fallback_to_stub=True) stays offline
        with patch("urllib.request.urlopen", side_effect=OSError("offline test")):
            res = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
                "use_gemini": False,
            })
            assert res.status_code == 200
            meta = res.json()["metadata"]
            assert "Google Gemini API" in meta["llm_provider"]
            assert "valid-test-key" not in res.text

    def test_statewide_always_uses_stub_even_with_valid_env_and_flag(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        with patch("backend.service.GeminiLLMProvider") as mock_gemini_cls:
            res = client.post("/api/simulate/statewide", json={
                "simulation_steps": 1,
                "seed": 42,
                "use_gemini": True,
            })
            assert res.status_code == 200
            mock_gemini_cls.assert_not_called()
            data = res.json()
            assert data["simulation_metadata"]["llm_provider"] == STUB_PROVIDER_LABEL
            assert data["simulation_summary"]["total_personas"] == 1000

    def test_request_schemas_remain_backward_compatible(self):
        sim_req = SimulationRequest(district="Dhule", use_gemini=True, gemini_model="gemini-3.8-flash")
        assert sim_req.use_gemini is True
        assert sim_req.gemini_model == "gemini-3.8-flash"

        sw_req = StatewideSimulationRequest(use_gemini=True, gemini_model="gemini-3.1-flash-lite")
        assert sw_req.use_gemini is True
        assert sw_req.gemini_model == "gemini-3.1-flash-lite"
