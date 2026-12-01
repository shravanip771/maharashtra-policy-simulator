"""
Tests confirming public access to Maharashtra Policy Simulator without authentication.
Verifies that all simulator endpoints are accessible without login or sessions,
and that obsolete authentication endpoints are removed (return 404).
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


class TestPublicAccessWithoutAuth:
    """Confirms all simulator endpoints are publicly accessible without authentication."""

    def test_health_endpoint_public_access(self):
        """GET /api/health succeeds without credentials."""
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "supported_districts" in data

    def test_schemes_endpoint_public_access(self):
        """GET /api/schemes succeeds without credentials."""
        res = client.get("/api/schemes")
        assert res.status_code == 200
        schemes = res.json()
        assert len(schemes) > 0
        assert schemes[0]["scheme_code"] == "RCSMS-EBC"

    def test_districts_endpoint_public_access(self):
        """GET /api/districts succeeds without credentials."""
        res = client.get("/api/districts")
        assert res.status_code == 200
        districts = res.json()
        assert len(districts) == 36

    def test_statewide_cohort_endpoint_public_access(self):
        """GET /api/cohorts/statewide succeeds without credentials."""
        res = client.get("/api/cohorts/statewide?seed=42")
        assert res.status_code == 200
        data = res.json()
        assert data["total_count"] == 1000

    def test_single_district_simulation_public_access(self):
        """POST /api/simulate succeeds without credentials or sessions."""
        payload = {
            "district": "Dhule",
            "simulation_steps": 1,
            "seed": 42,
            "policy_mode": "legacy_poc",
            "use_gemini": False
        }
        res = client.post("/api/simulate", json=payload)
        assert res.status_code == 200
        data = res.json()
        assert "metadata" in data
        assert "aggregate_metrics" in data
        assert data["metadata"]["district"] == "Dhule"
        assert len(data["personas"]) == 10

    def test_statewide_simulation_public_access(self):
        """POST /api/simulate/statewide succeeds without credentials or sessions."""
        payload = {
            "simulation_steps": 1,
            "seed": 42,
            "use_gemini": False
        }
        res = client.post("/api/simulate/statewide", json=payload)
        assert res.status_code == 200
        data = res.json()
        assert data["simulation_summary"]["total_personas"] == 1000
        assert len(data["featured_personas"]) == 10
        assert len(data["district_results"]) == 36


class TestAuthEndpointsRemoved:
    """Confirms all authentication routes have been cleanly removed from the API."""

    @pytest.mark.parametrize("method,path", [
        ("POST", "/api/auth/register"),
        ("POST", "/api/auth/login"),
        ("POST", "/api/auth/logout"),
        ("GET", "/api/auth/me"),
        ("POST", "/api/auth/verify-email"),
        ("POST", "/api/auth/resend-verification"),
        ("POST", "/api/auth/forgot-password"),
        ("POST", "/api/auth/reset-password"),
    ])
    def test_auth_route_returns_404(self, method, path):
        """Verifies that removed auth endpoints return 404 Not Found."""
        kwargs = {"json": {}} if method == "POST" else {}
        res = client.request(method, path, **kwargs)
        assert res.status_code == 404

    def test_swagger_openapi_excludes_auth(self):
        """Verifies OpenAPI schema does not expose any /api/auth routes or Authentication tag."""
        res = client.get("/openapi.json")
        assert res.status_code == 200
        schema = res.json()
        paths = schema.get("paths", {})
        auth_paths = [p for p in paths if p.startswith("/api/auth")]
        assert len(auth_paths) == 0, f"Found unexpected auth paths in OpenAPI: {auth_paths}"

        # Ensure no Authentication tag exists
        tags = [t.get("name") for t in schema.get("tags", [])]
        assert "Authentication" not in tags
