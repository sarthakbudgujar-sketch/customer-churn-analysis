# Customer Churn Diagnostics & Retention Simulator

An interactive product analytics and retention strategy application built with **Streamlit, Pandas, NumPy, and Plotly**. Designed to move beyond descriptive churn charts into **opportunity sizing, RICE prioritization, and A/B experiment design**.

---

## Problem Statement
Subscription businesses lose disproportionate recurring revenue when early-tenure users remain on high-friction month-to-month plans without proactive onboarding. This tool helps a Product Manager diagnose where churn concentrates and quantify the financial ROI of targeted retention interventions before shipping engineering work.

## Key Capabilities
1. **Retention Diagnostics:** Tracks active base, overall churn rate, MRR/ARR at risk, contract-tier churn disparities, early-tenure (`0–6 mo`) drop-off curves, and TechSupport retention lift.
2. **What-If Retention Simulator:** Interactive sliders to model converting Month-to-Month users to Annual plans and expanding TechSupport onboarding—computing projected churn reduction, retained users, gross ARR saved, and net 12-month ROI after incentive costs.
3. **RICE Backlog & Experiment Spec:** Scores retention initiatives with RICE (`Reach × Impact × Confidence / Effort`) and defines an A/B test plan with primary, secondary, and guardrail metrics.

## Tech Stack
- **Python 3.12+**, **Pandas**, **NumPy**
- **Streamlit** (multi-tab interactive UI)
- **Plotly Express** (interactive cohort & segment charts)

## Run Locally
```bash
git clone https://github.com/sarthakbudgujar-sketch/customer-churn-analysis.git
cd customer-churn-analysis
pip install -r requirements.txt
streamlit run app.py
```

## Notes on Data
Uses a deterministic synthetic Telco subscriber dataset (`seed=42`, `n=1,000`) modeling realistic correlations across contract duration, early-tenure risk, and TechSupport adoption—requiring zero external CSV dependencies.
