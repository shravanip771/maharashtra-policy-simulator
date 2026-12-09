# Data Module — Maharashtra Policy Simulator

Stores, normalizes, and adapts district-level demographic distributions, scheme parameters, and reference datasets consumed by the policy simulation engine.

---

## Core Responsibilities

- **District Demographic Priors:** Provides empirical and calibrated demographic distributions (income brackets, social categories, gender splits, education levels, and institution types) across Maharashtra districts.
- **District Data Adapters:** Translates raw or district-specific statistical records (such as `data/dhule_adapter.py`) into standardized schema configurations consumed by `simulation/persona_generator.py`.
- **Deterministic Sampling Compatibility:** Maintains reproducible random-number-generator (RNG) stream behavior across district adapters so simulation runs and regression tests produce consistent, auditable cohorts.
- **Data Governance & Privacy:** Uses aggregated statistical distributions and synthetic persona priors rather than personally identifiable information (PII).

---

## Directory Structure

    data/
    ├── README.md            # Module overview and data governance notes
    └── dhule_adapter.py     # District-specific demographic adapter and distribution mappings for Dhule

*(Additional district datasets and reference configurations reside alongside `data/` and `simulation/` population configs.)*

---

## Usage & Verification

### How It Integrates with the Simulation Engine
1. **Adapter Loading:** When a simulation targets a specific district (e.g., Dhule) or a statewide multi-district cohort, the simulation engine queries the corresponding district distribution config.
2. **Cohort Synthesis:** `simulation/persona_generator.py` samples synthetic citizen/student records against those demographic weights and validates them via `simulation/persona_schema.py`.
3. **Rule Evaluation:** Statutory eligibility and monetary benefits are computed deterministically on top of the generated demographic attributes.

### Running Data & Adapter Tests
From the project root (`maharashtra-policy-simulator`):

    .\.venv\Scripts\python.exe -m pytest data/ backend/test_district_and_statewide_simulation.py -v
