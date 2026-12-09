# Frontend Module — Maharashtra Policy Simulator

Interactive React and Vite web dashboard for configuring policy scenarios, running synthetic population simulations, and exploring district-level and persona-level scheme outcomes across Maharashtra.

---

## Tech Stack

- **Framework:** React (Vite)
- **API Integration:** REST client proxying `/api` requests to the FastAPI backend (`http://127.0.0.1:8000` in local development)
- **Deployment:** Vercel (`frontend/vercel.json`)

---

## Implemented Components (`src/components/`)

- **`Header.jsx`** — Top navigation bar, application title, and simulation session context.
- **`Stepper.jsx`** — Multi-step workflow indicator guiding users through scenario setup, simulation execution, and results inspection.
- **`Controls.jsx`** — Policy parameter controls for selecting schemes, adjusting eligibility thresholds, benefit amounts, and outreach/friction parameters.
- **`DistrictMap.jsx`** — Interactive Maharashtra map visualizing spatial distribution of scheme coverage, uptake rates, and exclusion hotspots across districts.
- **`DistrictInspector.jsx`** — Detailed district drill-down panel showing demographic breakdowns, taluka-level context, and local simulation metrics.
- **`KPICards.jsx`** — Summary metric cards comparing baseline vs. simulated outcomes (eligible population, uptake rate, total budget outlay, and drop-off rates).
- **`PersonaTable.jsx`** — Filterable and searchable table of synthetic citizen/student personas with eligibility status, benefit amounts, and behavioral outcomes.
- **`PersonaDetail.jsx`** — Granular inspection drawer/modal displaying an individual persona's demographic profile, statutory rule trace, and LLM reasoning steps.
- **`RiskReport.jsx`** — Diagnostic breakdown highlighting exclusion risks, bottleneck stages, and vulnerable demographic segments (covered by unit tests in `RiskReport.test.mjs`).
- **`SocialNetwork.jsx`** — Visualization of peer-to-peer awareness diffusion and social graph influence across simulated citizen cohorts.

---

## Directory Structure

    frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    ├── vercel.json
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── index.css
        └── components/
            ├── Controls.jsx
            ├── DistrictInspector.jsx
            ├── DistrictMap.jsx
            ├── Header.jsx
            ├── KPICards.jsx
            ├── PersonaDetail.jsx
            ├── PersonaTable.jsx
            ├── RiskReport.jsx
            ├── RiskReport.test.mjs
            ├── SocialNetwork.jsx
            └── Stepper.jsx

---

## Local Development

### 1. Install Dependencies
From the `frontend/` directory (or using `--prefix frontend` from the repo root):

    npm install

### 2. Run the Development Server

    npm run dev

The UI starts at `http://localhost:5173`. Ensure the FastAPI backend is running on `http://127.0.0.1:8000` so `/api` proxy calls resolve properly.

### 3. Run Component Tests & Production Build

    node --test src/components/RiskReport.test.mjs
    npm run build
