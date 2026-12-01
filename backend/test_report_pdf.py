"""
Tests for Statistical PDF Report Generation (Checkpoint 6C).
Verifies district & statewide PDF generation, headers/filenames, validation,
multi-page layout, numeric fidelity, and strict exclusion of persona/dialogue data.
"""

import base64
import re
import zlib
from fastapi.testclient import TestClient

from backend.main import app
from backend.report_pdf import build_pdf_filename, generate_risk_report_pdf


client = TestClient(app)


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Decompresses ReportLab content streams (ASCII85 + FlateDecode or raw FlateDecode) and extracts text."""
    chunks = []
    for match in re.finditer(rb"stream\r?\n(.*?)endstream", pdf_bytes, flags=re.DOTALL):
        raw = match.group(1).strip()
        decoded_stream = None
        try:
            decoded_stream = zlib.decompress(raw).decode("latin-1", errors="ignore")
        except zlib.error:
            try:
                a85_input = raw[:-2] if raw.endswith(b"~>") else raw
                a85 = base64.a85decode(a85_input, adobe=False)
                decoded_stream = zlib.decompress(a85).decode("latin-1", errors="ignore")
            except Exception:
                decoded_stream = raw.decode("latin-1", errors="ignore")
        for s in re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", decoded_stream):
            chunks.append(s.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\"))
    return " ".join(chunks)


def _count_pdf_pages(pdf_bytes: bytes) -> int:
    """Counts /Type /Page leaf objects (excluding /Type /Pages)."""
    return len(re.findall(rb"/Type\s*/Page(?!s)\b", pdf_bytes))


class TestStatisticalReportPDF:
    """Backend tests for POST /api/report/pdf and backend/report_pdf.py."""

    def test_valid_district_pdf_generation_and_no_persona_leakage(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        sim_res = client.post("/api/simulate", json={
            "district": "Pune",
            "simulation_steps": 2,
            "seed": 42,
            "use_gemini": False,
        })
        assert sim_res.status_code == 200
        sim_data = sim_res.json()
        rr = sim_data["risk_report"]

        pdf_res = client.post("/api/report/pdf", json={
            "risk_report": rr,
            "is_statewide": False,
            "district_name": "Pune",
            "scheme_name": sim_data["metadata"]["scheme_name"],
            "seed": 42,
            "simulation_steps": 2,
        })
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert "Maharashtra_Policy_Simulator_Pune_Report.pdf" in pdf_res.headers.get("content-disposition", "")

        pdf_bytes = pdf_res.content
        assert pdf_bytes.startswith(b"%PDF-")
        assert _count_pdf_pages(pdf_bytes) >= 2

        text = _extract_pdf_text(pdf_bytes)
        assert "Pune District" in text
        assert "All Problems Students Face" in text
        assert "Main Problem Assigned to Each Student" in text
        assert str(rr["summary"]["total_personas"]) in text
        assert str(rr["summary"]["eligible_count"]) in text
        assert str(rr["summary"]["eligible_non_beneficiaries_count"]) in text

        # Ensure zero individual persona names, IDs, or monologues leak into the PDF
        for p in sim_data["personas"]:
            assert p["persona_id"] not in text
            if p.get("name"):
                assert p["name"] not in text
            if p.get("inner_monologue"):
                assert p["inner_monologue"][:40] not in text

    def test_valid_statewide_pdf_generation_multipage_and_36_districts(self, monkeypatch):
        monkeypatch.setenv("USE_GEMINI", "0")
        sim_res = client.post("/api/simulate/statewide", json={
            "simulation_steps": 2,
            "seed": 42,
            "use_gemini": False,
        })
        assert sim_res.status_code == 200
        sim_data = sim_res.json()
        rr = sim_data["risk_report"]

        # Even if a district_name were sent alongside is_statewide=True, statewide scope must win
        pdf_res = client.post("/api/report/pdf", json={
            "risk_report": rr,
            "is_statewide": True,
            "district_name": "Pune",
            "scheme_name": sim_data["simulation_metadata"]["scheme_name"],
            "seed": 42,
            "simulation_steps": 2,
        })
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert "Maharashtra_Policy_Simulator_Statewide_Report.pdf" in pdf_res.headers.get("content-disposition", "")

        pdf_bytes = pdf_res.content
        assert pdf_bytes.startswith(b"%PDF-")
        assert _count_pdf_pages(pdf_bytes) >= 3

        text = _extract_pdf_text(pdf_bytes)
        assert "Maharashtra Statewide (36 Districts)" in text
        assert "1000" in text or "1,000" in text
        for d in rr["district_analysis"]:
            assert d["district_name"] in text

        for p in sim_data["featured_personas"]:
            assert p["persona_id"] not in text

    def test_missing_or_invalid_risk_report_rejected_with_422(self):
        res_empty = client.post("/api/report/pdf", json={})
        assert res_empty.status_code == 422

        res_null = client.post("/api/report/pdf", json={"risk_report": None})
        assert res_null.status_code == 422

        res_partial = client.post("/api/report/pdf", json={"risk_report": {"summary": {}}})
        assert res_partial.status_code == 422

    def test_preserves_negative_dropoff_na_district_and_optional_narrative(self):
        sample_report = {
            "methodology": {
                "disclaimer": "Synthetic simulation disclaimer.",
                "funnel_note": "Funnel includes social diffusion gains.",
            },
            "summary": {
                "total_personas": 50,
                "eligible_count": 30,
                "eligible_beneficiaries_count": 12,
                "eligible_non_beneficiaries_count": 18,
                "eligible_uptake_percentage": 40.0,
                "uptake_gap_percentage": 60.0,
                "total_estimated_fee_relief_inr": 1500000,
                "realized_fee_relief_inr": 600000,
                "unrealized_fee_relief_inr": 900000,
            },
            "funnel": [
                {"stage": "eligible", "label": "Eligible", "count": 30, "percentage_of_eligible": 100.0, "drop_off_from_previous": 0},
                {"stage": "aware", "label": "Aware", "count": 20, "percentage_of_eligible": 66.7, "drop_off_from_previous": 10},
                {"stage": "attempted", "label": "Attempted", "count": 24, "percentage_of_eligible": 80.0, "drop_off_from_previous": -4},
            ],
            "barriers": {
                "note": "Overlapping vs primary.",
                "prevalence": {
                    "not_aware": {"count": 10, "percentage_of_eligible_non_beneficiaries": 55.6, "percentage_of_eligible": 33.3},
                },
                "primary_bottlenecks": {
                    "not_aware": {"count": 10, "percentage_of_eligible_non_beneficiaries": 55.6},
                },
            },
            "district_analysis": [
                {
                    "district_name": "Gadchiroli",
                    "total_personas": 5,
                    "eligible_count": 0,
                    "beneficiaries_count": 0,
                    "eligible_non_beneficiaries_count": 0,
                    "has_meaningful_uptake_rate": False,
                    "uptake_rate": None,
                    "uptake_gap_rate": None,
                    "most_frequent_primary_barrier": None,
                },
            ],
            "demographic_analysis": {
                "by_gender": {"Female": {"eligible_count": 15, "beneficiaries_count": 6, "eligible_non_beneficiaries_count": 9, "uptake_rate": 0.4}},
                "by_income_band": {
                    "policy_basis": "DTE statutory tiers",
                    "bands": {"> INR 250,000 to INR 800,000": {"eligible_count": 10, "beneficiaries_count": 4, "uptake_rate": 0.4}},
                },
                "rural_urban": {"status": "UNAVAILABLE", "reason": "Not modeled at persona level."},
            },
            "recommendations": [
                {
                    "barrier": "not_aware",
                    "title": "Awareness Drives",
                    "affected_eligible_non_beneficiaries": 10,
                    "percentage_of_eligible_non_beneficiaries": 55.6,
                    "suggested_intervention": "Run college orientation camps.",
                    "epistemic_label": "Simulated pattern",
                },
            ],
            "limitations": ["Synthetic cohort only."],
            "narrative": {
                "provider": "gemini-test",
                "is_ai_generated": True,
                "epistemic_label": "AI interpretation of simulated outputs.",
                "key_interpretation": "Awareness gaps explain most simulated non-uptake.",
                "major_risks": ["Late portal awareness"],
                "possible_government_actions": ["Pre-window SMS alerts"],
            },
        }

        pdf_bytes, filename = generate_risk_report_pdf(
            sample_report,
            is_statewide=False,
            district_name="Gadchiroli",
            seed=42,
            simulation_steps=2,
        )
        assert filename == "Maharashtra_Policy_Simulator_Gadchiroli_Report.pdf"
        text = _extract_pdf_text(pdf_bytes)
        assert "-4 (gain vs prior stage)" in text
        assert "N/A (No eligible)" in text
        assert "AI Interpretation (Simulated Results)" in text
        assert "Awareness gaps explain most simulated non-uptake." in text
        assert "INR 1,500,000" in text

        # Without narrative, AI Interpretation section must be omitted
        sample_no_narrative = {**sample_report, "narrative": None}
        pdf_no_nar, _ = generate_risk_report_pdf(sample_no_narrative, is_statewide=False, district_name="Gadchiroli")
        text_no_nar = _extract_pdf_text(pdf_no_nar)
        assert "AI Interpretation" not in text_no_nar

    def test_build_pdf_filename_sanitization(self):
        assert build_pdf_filename(True, "../../Ignored") == "Maharashtra_Policy_Simulator_Statewide_Report.pdf"
        assert build_pdf_filename(False, "../../etc/passwd") == "Maharashtra_Policy_Simulator_etc_passwd_Report.pdf"
        assert build_pdf_filename(False, "..\\..\\Mumbai") == "Maharashtra_Policy_Simulator_Mumbai_Report.pdf"
        assert build_pdf_filename(False, "Pune\r\nX-Injected: evil") == "Maharashtra_Policy_Simulator_Pune_X_Injected_evil_Report.pdf"
        assert build_pdf_filename(False, 'Pune"; filename="evil.pdf') == "Maharashtra_Policy_Simulator_Pune_filename_evil_pdf_Report.pdf"
        for unsafe_name in ("../../etc/passwd", "Pune\r\nHeader: 1", 'a"b/c\\d'):
            fn = build_pdf_filename(False, unsafe_name)
            assert "\r" not in fn and "\n" not in fn and "/" not in fn and "\\" not in fn and '"' not in fn

    def test_rejects_empty_sections_and_oversized_arrays_with_422(self):
        valid_base = {
            "methodology": {"disclaimer": "Synthetic"},
            "summary": {"total_personas": 10, "eligible_count": 5},
            "funnel": [],
            "barriers": {"prevalence": {}},
            "district_analysis": [],
            "demographic_analysis": {"by_gender": {}},
            "recommendations": [],
            "limitations": [],
        }

        # Empty required dict sections
        for empty_field in ("summary", "methodology", "barriers", "demographic_analysis"):
            bad = {**valid_base, empty_field: {}}
            res = client.post("/api/report/pdf", json={"risk_report": bad})
            assert res.status_code == 422

        # Missing required summary keys
        res_missing_keys = client.post("/api/report/pdf", json={
            "risk_report": {**valid_base, "summary": {"other": 1}}
        })
        assert res_missing_keys.status_code == 422

        # Oversized district_analysis (> 36)
        res_too_many_districts = client.post("/api/report/pdf", json={
            "risk_report": {**valid_base, "district_analysis": [{"district_name": f"D{i}"} for i in range(37)]}
        })
        assert res_too_many_districts.status_code == 422

        # Oversized funnel (> 20), recommendations (> 25), limitations (> 30)
        assert client.post("/api/report/pdf", json={
            "risk_report": {**valid_base, "funnel": [{"stage": f"s{i}"} for i in range(21)]}
        }).status_code == 422
        assert client.post("/api/report/pdf", json={
            "risk_report": {**valid_base, "recommendations": [{"title": f"r{i}"} for i in range(26)]}
        }).status_code == 422
        assert client.post("/api/report/pdf", json={
            "risk_report": {**valid_base, "limitations": [f"l{i}" for i in range(31)]}
        }).status_code == 422
