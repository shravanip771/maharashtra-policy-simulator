# Backend Module — Maharashtra Policy Simulator

FastAPI service that connects the React frontend to the policy simulation engine, handling scenario configuration, population generation, simulation execution, and structured analytics delivery.

---

## Tech Stack

- **Framework:** FastAPI (Python 3.12)
- **ASGI Server:** Uvicorn
- **Validation & Contracts:** Pydantic v2
- **Testing:** Pytest (`backend/test_api.py`, `backend/test_district_and_statewide_simulation.py`)
- **Deployment:** Render (`render.yaml`)

---

## Core Responsibilities

- **REST API Endpoints:** Exposes simulation, district metadata, and health-check endpoints under `/api` with auto-generated OpenAPI/Swagger documentation at `/docs`.
- **Scenario & Scheme Validation:** Validates incoming policy parameters (scheme rules, income/category thresholds, benefit amounts, cohort size, target district or statewide scope, and outreach settings) via Pydantic request schemas.
- **Simulation Orchestration:** Invokes the `simulation/` engine and `data/` district adapters to generate synthetic cohorts, apply deterministic statutory rules, run social diffusion/behavioral steps, and reconcile budget and uptake totals.
- **Dashboard Payload Delivery:** Serializes aggregated KPI metrics, district-level breakdowns, risk diagnostics, social network statistics, and individual persona records for the frontend dashboard.

---

## Directory Structure

    backend/
    ├── main.py                                    # FastAPI app initialization, CORS middleware, and route definitions
    ├── schemas.py                                 # Pydantic request/response models and API contracts
    ├── test_api.py                                # API contract, validation, and reconciliation tests
    └── test_district_and_statewide_simulation.py  # District-specific and statewide simulation integration tests

---

## Local Development

### 1. Activate Virtual Environment & Install Dependencies
From the project root (`maharashtra-policy-simulator`):

    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

### 2. Start the Backend Server

    uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

- **Base URL:** http://127.0.0.1:8000
- **Interactive Swagger UI:** http://127.0.0.1:8000/docs

### 3. Run Backend Tests

    .\.venv\Scripts\python.exe -m pytest backend/ -v
