# Maharashtra Policy Simulator

An AI-powered, agent-based policy simulation platform that models how government welfare and education schemes impact synthetic citizen and student populations across Maharashtra's districts.

By combining deterministic statutory policy rules, district-level demographic sampling, social network influence modeling, and LLM-driven behavioral reasoning, the simulator enables policymakers and researchers to test scheme adjustments before real-world rollout.

---

## Key Features

- **District & Statewide Cohort Generation:** Generates statistically representative synthetic citizen/student populations across Maharashtra (including dedicated district adapters such as Dhule and statewide multi-district cohorts) with attributes covering income, category, gender, education level, institution type, and taluka/geographic context.
- **Deterministic Policy Rules Engine:** Evaluates statutory scheme eligibility, scholarship/benefit amounts, and budget allocations using auditable rule logic with strict monetary provenance.
- **Social Network & Behavioral Simulation:** Models peer-to-peer awareness spread, application friction, drop-off risk, and scheme uptake across simulated social graphs.
- **Interactive Analytics Dashboard (React + Vite):**
  - **District Map & Inspector:** Explore district-level coverage, uptake rates, and demographic breakdowns across Maharashtra.
  - **KPI Cards & Policy Controls:** Adjust scheme parameters (income thresholds, benefit amounts, outreach intensity) in real time and compare baseline vs. simulated outcomes.
  - **Persona Explorer:** Inspect individual synthetic citizen profiles, eligibility decisions, and reasoning traces.
  - **Risk & Social Network Views:** Visualize exclusion risks, bottlenecks, and information diffusion across peer networks.

---

## Project Architecture

    maharashtra-policy-simulator/
    ├── backend/              # FastAPI REST API, simulation endpoints, and Pydantic contracts
    ├── simulation/           # Core simulation engine, persona generator, policy rules, and social graph logic
    ├── data/                 # District demographic distributions and data adapters (e.g., Dhule adapter)
    ├── frontend/             # React + Vite interactive visualization dashboard
    │   └── src/components/   # DistrictMap, DistrictInspector, Controls, KPICards, PersonaTable, RiskReport, SocialNetwork
    ├── docs/                 # Architecture notes, handoff specs, and policy documentation
    ├── scripts/              # Utility and data preparation scripts
    ├── requirements.txt      # Python backend & simulation dependencies
    ├── render.yaml           # Backend deployment configuration (Render)
    └── start_project.ps1     # One-click Windows PowerShell local launcher

---

## Prerequisites & Local Setup

### 1. Prerequisites
- **Python 3.12**
- **Node.js (v18+)** and **npm** (for the React frontend)

### 2. First-Time Environment Setup
Open PowerShell in the project root (`maharashtra-policy-simulator`) and run:

    # Create and activate virtual environment
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

    # Install Python dependencies
    python -m pip install -r requirements.txt

    # Install frontend dependencies
    npm --prefix frontend install

### 3. Quickstart (Local Development)
Run the automated startup script from the project root:

    .\start_project.ps1

This launches both servers in separate PowerShell windows:
- **Frontend UI:** http://localhost:5173
- **Backend API:** http://127.0.0.1:8000
- **Interactive API Docs (Swagger):** http://127.0.0.1:8000/docs

### 4. Stopping the Servers
- Close the opened Backend and Frontend PowerShell windows, or press `Ctrl + C` in each window.

---

## Running Tests

### Backend & Simulation Suite (Pytest)
    .\.venv\Scripts\python.exe -m pytest backend/ simulation/ data/ -q

### Frontend Component Tests & Production Build
    node --test frontend/src/components/RiskReport.test.mjs
    npm --prefix frontend run build

---

## Deployment

- **Frontend:** Configured for **Vercel** via `frontend/vercel.json`.
- **Backend:** Configured for **Render** via `render.yaml`.
