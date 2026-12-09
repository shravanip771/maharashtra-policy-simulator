"""
Focused Backend Integration Tests for Pre-Launch Risk Report API & Optional Gemini Narrative (Checkpoint 4C).
Uses mocks and environment monkeypatching; never makes live Gemini API calls.
"""

import json
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from backend.main import app
from backend.service import STUB_PROVIDER_LABEL

client = TestClient(app)


def _mock_urlopen_sequence(reasoning_payload: dict, narrative_payload: dict):
    """Creates a mock urlopen side_effect returning valid Gemini JSON for reasoning/dialogue/narrative."""
    def _fake_urlopen(req, timeout=None):
        url = getattr(req, "full_url", "")
        body = json.loads(req.data.decode("utf-8"))
        sys_text = body.get("system_instruction", {}).get("parts", [{}])[0].get("text", "")
        if "Pre-Launch Risk Report" in sys_text:
            text = json.dumps(narrative_payload)
        else:
            text = json.dumps(reasoning_payload)

        resp = MagicMock()
        resp.read.return_value = json.dumps({
            "candidates": [{"content": {"parts": [{"text": text}]}}]
        }).encode("utf-8")
        resp.__enter__.return_value = resp
        return resp

    return _fake_urlopen


class TestRiskReportAPIIntegration:
    """Verifies single-district and statewide deterministic risk_report integration."""

    def test_single_district_risk_report_uses_full_cohort_not_10_featured(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        res = client.post("/api/simulate", json={
            "district": "Pune",
            "simulation_steps": 2,
            "seed": 42,
            "use_gemini": False,
        })
        assert res.status_code == 200
        data = res.json()

        # Existing fields preserved
        assert data["metadata"]["district"] == "Pune"
        assert data["metadata"]["cohort_size"] == 83
        assert len(data["personas"]) == 10
        assert "aggregate_metrics" in data

        # Risk report uses full 83-persona cohort, not 10 featured personas
        rr = data["risk_report"]
        assert rr is not None
        assert rr["summary"]["total_personas"] == 83
        assert len(rr["district_analysis"]) == 1
        assert rr["district_analysis"][0]["district_name"] == "Pune"
        assert rr["narrative"]["is_ai_generated"] is False
        assert rr["narrative"]["provider"] == STUB_PROVIDER_LABEL

    def test_statewide_risk_report_covers_all_36_districts_without_double_counting(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        with patch("urllib.request.urlopen") as mock_open:
            res = client.post("/api/simulate/statewide", json={
                "simulation_steps": 2,
                "seed": 42,
                "use_gemini": True,
            })
            assert res.status_code == 200
            mock_open.assert_not_called()

        data = res.json()
        assert data["simulation_summary"]["total_personas"] == 1000
        assert len(data["district_results"]) == 36
        assert len(data["featured_personas"]) == 10

        rr = data["risk_report"]
        assert rr is not None
        assert rr["summary"]["total_personas"] == 1000
        assert len(rr["district_analysis"]) == 36
        assert sum(d["total_personas"] for d in rr["district_analysis"]) == 1000
        assert rr["narrative"]["is_ai_generated"] is False
        assert rr["narrative"]["provider"] == STUB_PROVIDER_LABEL

    def test_risk_report_failure_is_visible_not_fabricated(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        with patch("backend.service.build_risk_report_from_multistep", side_effect=ValueError("Risk report integrity error")):
            res = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
            })
            assert res.status_code == 400
            assert "Risk report integrity error" in res.json()["detail"]

        with patch("backend.service.build_risk_report_from_multistep", side_effect=RuntimeError("Unexpected report crash")):
            res_sw = client.post("/api/simulate/statewide", json={
                "simulation_steps": 1,
                "seed": 42,
            })
            assert res_sw.status_code == 500
            assert "Unexpected report crash" in res_sw.json()["detail"]


class TestRiskReportGeminiNarrative:
    """Verifies bounded Gemini narrative activation, immutability, and safe fallback."""

    def test_req_use_gemini_true_alone_does_not_activate_narrative(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        with patch("urllib.request.urlopen") as mock_open:
            res = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
                "use_gemini": True,
            })
            assert res.status_code == 200
            mock_open.assert_not_called()

        rr = res.json()["risk_report"]
        assert rr["narrative"]["is_ai_generated"] is False
        assert "simulated" in rr["narrative"]["epistemic_label"].lower()

    def test_gemini_narrative_attached_and_cannot_alter_deterministic_fields(self, monkeypatch):
        # Baseline stub run
        monkeypatch.setenv("USE_GEMINI", "0")
        stub_res = client.post("/api/simulate", json={
            "district": "Dhule",
            "simulation_steps": 1,
            "seed": 42,
        })
        assert stub_res.status_code == 200
        stub_rr = stub_res.json()["risk_report"]

        # Gemini run with 0.0 reasoning adjustment + mocked narrative
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")
        fake_reasoning = {
            "persona_id": "DHULE-STU-001",
            "perceived_awareness": 0.6,
            "perceived_benefit": 0.6,
            "application_intention": "Will evaluate.",
            "application_intention_adjustment": 0.0,
            "completion_confidence": "Moderate",
            "main_barriers": ["Certificates"],
            "reasoning": "Mocked reasoning.",
            "recommended_next_action": "SUBMIT_APPLICATION",
        }
        fake_narrative = {
            "key_interpretation": "Simulated results show several eligible Dhule students face non-benefit gaps.",
            "major_risks": ["Low awareness among eligible students (simulated)."],
            "possible_government_actions": ["Run targeted college awareness drives."],
        }

        with patch("urllib.request.urlopen", side_effect=_mock_urlopen_sequence(fake_reasoning, fake_narrative)):
            gem_res = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
            })
        assert gem_res.status_code == 200
        gem_rr = gem_res.json()["risk_report"]

        # Narrative is AI-generated and properly labelled
        assert gem_rr["narrative"]["is_ai_generated"] is True
        assert "Google Gemini API" in gem_rr["narrative"]["provider"]
        assert "simulated" in gem_rr["narrative"]["epistemic_label"].lower()
        assert "Simulated results" in gem_rr["narrative"]["key_interpretation"]

        # Every deterministic field is byte-for-byte identical to stub
        assert gem_rr["summary"] == stub_rr["summary"]
        assert gem_rr["funnel"] == stub_rr["funnel"]
        assert gem_rr["barriers"] == stub_rr["barriers"]
        assert gem_rr["district_analysis"] == stub_rr["district_analysis"]
        assert gem_rr["recommendations"] == stub_rr["recommendations"]

    def test_gemini_narrative_malformed_or_network_error_falls_back_safely(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "1")
        monkeypatch.setenv("GEMINI_API_KEY", "valid-test-key")

        # 1. Network exception
        with patch("urllib.request.urlopen", side_effect=OSError("timeout")):
            res_err = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
            })
        assert res_err.status_code == 200
        rr_err = res_err.json()["risk_report"]
        assert rr_err["summary"]["total_personas"] == 18
        assert rr_err["narrative"]["is_ai_generated"] is False

        # 2. Malformed narrative JSON (missing required keys / invalid types)
        bad_narrative = {"key_interpretation": "", "major_risks": "not-a-list"}
        with patch("urllib.request.urlopen", side_effect=_mock_urlopen_sequence({}, bad_narrative)):
            res_bad = client.post("/api/simulate", json={
                "district": "Dhule",
                "simulation_steps": 1,
                "seed": 42,
            })
        assert res_bad.status_code == 200
        rr_bad = res_bad.json()["risk_report"]
        assert rr_bad["summary"]["total_personas"] == 18
        assert rr_bad["narrative"]["is_ai_generated"] is False
