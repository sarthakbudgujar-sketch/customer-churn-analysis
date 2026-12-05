import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Customer Churn & Retention Simulator",
    page_icon="📊",
    layout="wide",
)

CHURN_COLORS = {"No": "#1f77b4", "Yes": "#d62728"}
TENURE_BINS = [0, 6, 12, 24, 48, 72]
TENURE_LABELS = ["0-6 mo", "7-12 mo", "13-24 mo", "25-48 mo", "49-72 mo"]


@st.cache_data
def load_data(seed: int = 42, n: int = 1000) -> pd.DataFrame:
    """Generate synthetic Telco subscriber data with realistic retention drivers."""
    rng = np.random.default_rng(seed)

    contracts = rng.choice(
        ["Month-to-month", "One year", "Two year"],
        size=n,
        p=[0.55, 0.25, 0.20],
    )
    tenure = rng.integers(1, 73, size=n)
    tech_support = rng.choice(
        ["Yes", "No", "No internet"],
        size=n,
        p=[0.29, 0.49, 0.22],
    )
    monthly_charges = np.round(rng.uniform(25.0, 115.0, size=n), 2)

    base_prob = np.where(
        contracts == "Month-to-month",
        0.36,
        np.where(contracts == "One year", 0.11, 0.03),
    )
    # Early tenure and lack of onboarding/tech support elevate churn risk.
    tenure_adj = np.where(tenure <= 6, 0.14, np.where(tenure <= 12, 0.06, -0.04))
    support_adj = np.where(
        tech_support == "No",
        0.09,
        np.where(tech_support == "Yes", -0.06, -0.02),
    )
    churn_prob = np.clip(base_prob + tenure_adj + support_adj, 0.01, 0.85)
    churn = np.where(rng.random(n) < churn_prob, "Yes", "No")

    df = pd.DataFrame(
        {
            "CustomerID": [f"CUST-{str(i).zfill(4)}" for i in range(1, n + 1)],
            "Contract": contracts,
            "Tenure (Months)": tenure,
            "Tenure Cohort": pd.cut(
                tenure, bins=TENURE_BINS, labels=TENURE_LABELS, include_lowest=True
            ),
            "TechSupport": tech_support,
            "MonthlyCharges": monthly_charges,
            "Churn": churn,
            "ChurnProb": np.round(churn_prob, 3),
        }
    )
    return df


def simulate_interventions(
    df: pd.DataFrame,
    m2m_convert_pct: float,
    support_adopt_pct: float,
    incentive_per_user: float,
) -> dict:
    """Estimate retention lift, ARR saved, and net ROI for product interventions."""
    m2m_churners = df[(df["Contract"] == "Month-to-month") & (df["Churn"] == "Yes")]
    no_support_churners = df[
        (df["TechSupport"] == "No")
        & (df["Contract"] != "Month-to-month")
        & (df["Churn"] == "Yes")
    ]

    # Conservative expected conversion effectiveness assumptions.
    retained_from_contract = int(round(len(m2m_churners) * (m2m_convert_pct / 100.0) * 0.65))
    retained_from_support = int(round(len(no_support_churners) * (support_adopt_pct / 100.0) * 0.40))
    total_retained = retained_from_contract + retained_from_support

    avg_m2m_bill = m2m_churners["MonthlyCharges"].mean() if len(m2m_churners) else 0.0
    avg_support_bill = (
        no_support_churners["MonthlyCharges"].mean() if len(no_support_churners) else 0.0
    )

    monthly_saved = (retained_from_contract * avg_m2m_bill) + (
        retained_from_support * avg_support_bill
    )
    annual_saved = monthly_saved * 12

    targeted_users = int(
        round(
            len(df[df["Contract"] == "Month-to-month"]) * (m2m_convert_pct / 100.0)
            + len(df[df["TechSupport"] == "No"]) * (support_adopt_pct / 100.0)
        )
    )
    program_cost = targeted_users * incentive_per_user
    net_impact = annual_saved - program_cost

    current_churned = int((df["Churn"] == "Yes").sum())
    new_churn_rate = max(0.0, (current_churned - total_retained) / len(df) * 100) if len(df) else 0.0

    return {
        "retained_customers": total_retained,
        "retained_from_contract": retained_from_contract,
        "retained_from_support": retained_from_support,
        "new_churn_rate": new_churn_rate,
        "monthly_saved": monthly_saved,
        "annual_saved": annual_saved,
        "program_cost": program_cost,
        "net_impact": net_impact,
    }


def build_rice_backlog() -> pd.DataFrame:
    """Return a prioritized product retention backlog scored via RICE."""
    initiatives = [
        {
            "Initiative": "Annual Plan Upgrade Nudge (Month 2-3)",
            "Target Segment": "Month-to-Month, Tenure <= 6 mo",
            "Reach (users/qtr)": 300,
            "Impact (1-3)": 3.0,
            "Confidence (%)": 80,
            "Effort (person-wks)": 3.0,
        },
        {
            "Initiative": "Guided TechSupport Onboarding Flow",
            "Target Segment": "No TechSupport Subscribers",
            "Reach (users/qtr)": 260,
            "Impact (1-3)": 2.0,
            "Confidence (%)": 75,
            "Effort (person-wks)": 2.5,
        },
        {
            "Initiative": "Early-Risk Bill Shock Alert & Plan Right-Sizing",
            "Target Segment": "MonthlyCharges > $80, Tenure <= 12 mo",
            "Reach (users/qtr)": 140,
            "Impact (1-3)": 2.5,
            "Confidence (%)": 70,
            "Effort (person-wks)": 4.0,
        },
    ]
    backlog = pd.DataFrame(initiatives)
    backlog["RICE Score"] = (
        backlog["Reach (users/qtr)"]
        * backlog["Impact (1-3)"]
        * (backlog["Confidence (%)"] / 100.0)
        / backlog["Effort (person-wks)"]
    ).round(1)
    return backlog.sort_values("RICE Score", ascending=False).reset_index(drop=True)


def render_diagnostics_tab(filtered_df: pd.DataFrame) -> None:
    """Render core churn KPIs and cohort/segment diagnostics."""
    total_customers = len(filtered_df)
    churned_df = filtered_df[filtered_df["Churn"] == "Yes"]
    churn_rate = (len(churned_df) / total_customers * 100) if total_customers else 0.0
    mrr_at_risk = churned_df["MonthlyCharges"].sum()
    arr_at_risk = mrr_at_risk * 12

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active Base", f"{total_customers:,}")
    c2.metric("Overall Churn Rate", f"{churn_rate:.1f}%")
    c3.metric("Monthly Revenue at Risk", f"${mrr_at_risk:,.0f}")
    c4.metric("Annualized ARR at Risk", f"${arr_at_risk:,.0f}")

    st.markdown("---")
    left, right = st.columns(2)

    with left:
        st.subheader("Churn Rate by Contract Type")
        contract_summary = (
            filtered_df.groupby("Contract", observed=True)["Churn"]
            .apply(lambda s: (s == "Yes").mean() * 100)
            .reset_index(name="Churn Rate (%)")
        )
        fig_contract = px.bar(
            contract_summary,
            x="Contract",
            y="Churn Rate (%)",
            text_auto=".1f",
            color="Contract",
            color_discrete_sequence=["#d62728", "#ff7f0e", "#1f77b4"],
        )
        fig_contract.update_layout(showlegend=False, yaxis_range=[0, 60])
        st.plotly_chart(fig_contract, width="stretch")

    with right:
        st.subheader("Early-Life Drop-Off: Churn by Tenure Cohort")
        cohort_summary = (
            filtered_df.groupby("Tenure Cohort", observed=True)["Churn"]
            .apply(lambda s: (s == "Yes").mean() * 100)
            .reset_index(name="Churn Rate (%)")
        )
        fig_cohort = px.line(
            cohort_summary,
            x="Tenure Cohort",
            y="Churn Rate (%)",
            markers=True,
        )
        fig_cohort.update_traces(line_color="#d62728", line_width=3)
        fig_cohort.update_layout(yaxis_range=[0, 60])
        st.plotly_chart(fig_cohort, width="stretch")

    left2, right2 = st.columns(2)
    with left2:
        st.subheader("TechSupport Impact on Retention")
        support_summary = (
            filtered_df.groupby("TechSupport", observed=True)["Churn"]
            .apply(lambda s: (s == "Yes").mean() * 100)
            .reset_index(name="Churn Rate (%)")
        )
        fig_support = px.bar(
            support_summary,
            x="TechSupport",
            y="Churn Rate (%)",
            text_auto=".1f",
            color="TechSupport",
            color_discrete_sequence=["#d62728", "#7f7f7f", "#1f77b4"],
        )
        fig_support.update_layout(showlegend=False, yaxis_range=[0, 60])
        st.plotly_chart(fig_support, width="stretch")

    with right2:
        st.subheader("Monthly Spend vs. Tenure")
        fig_scatter = px.scatter(
            filtered_df,
            x="Tenure (Months)",
            y="MonthlyCharges",
            color="Churn",
            opacity=0.65,
            color_discrete_map=CHURN_COLORS,
        )
        fig_scatter.update_layout(
            xaxis_title="Customer Tenure (Months)", yaxis_title="Monthly Bill ($)"
        )
        st.plotly_chart(fig_scatter, width="stretch")


def render_simulator_tab(filtered_df: pd.DataFrame) -> None:
    """Render interactive retention intervention impact sizing."""
    st.subheader("What-If Retention Intervention Simulator")
    st.caption(
        "Model how targeted product nudges reduce churn and protect ARR before committing engineering effort."
    )

    col_a, col_b, col_c = st.columns(3)
    m2m_convert = col_a.slider("Month-to-Month → Annual Upgrade Reach (%)", 0, 50, 20)
    support_adopt = col_b.slider("TechSupport Onboarding Adoption (%)", 0, 60, 25)
    incentive_cost = col_c.number_input(
        "Incentive / Onboarding Cost per Targeted User ($)",
        min_value=0,
        max_value=200,
        value=18,
        step=2,
    )

    sim = simulate_interventions(filtered_df, m2m_convert, support_adopt, incentive_cost)
    current_rate = (
        (filtered_df["Churn"] == "Yes").mean() * 100 if len(filtered_df) else 0.0
    )
    delta_pp = sim["new_churn_rate"] - current_rate

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Projected Churn Rate",
        f"{sim['new_churn_rate']:.1f}%",
        delta=f"{delta_pp:.1f} pp",
        delta_color="inverse",
    )
    m2.metric("Customers Retained", f"{sim['retained_customers']:,}")
    m3.metric("Annual ARR Saved", f"${sim['annual_saved']:,.0f}")
    m4.metric("Net 12-Month Impact", f"${sim['net_impact']:,.0f}")

    st.info(
        f"**Impact Breakdown:** {sim['retained_from_contract']} subscribers retained via annual contract nudges "
        f"+ {sim['retained_from_support']} via TechSupport onboarding | "
        f"Estimated program cost: **${sim['program_cost']:,.0f}**."
    )


def render_backlog_tab() -> None:
    """Render RICE prioritization matrix and A/B experiment specification."""
    st.subheader("Prioritized Product Backlog (RICE Framework)")
    st.dataframe(build_rice_backlog(), width="stretch", hide_index=True)

    st.subheader("Top Experiment Design: Annual Plan Upgrade Nudge")
    st.markdown(
        """
- **Hypothesis:** Offering month-to-month subscribers in their first 6 months a 1-click annual plan upgrade with 1 free month will reduce 90-day churn by increasing commitment and perceived value.
- **Target Segment:** Month-to-month subscribers, tenure `<= 6 months`, zero prior support escalations.
- **Primary Metric:** 90-day Subscriber Retention Rate (`% active at Day 90`).
- **Secondary Metrics:** Annual Plan Upgrade Conversion Rate, Net Revenue Retention (NRR).
- **Guardrail Metrics:** Gross Margin after discount (`>= 82%`), Refund/Cancellation Ticket Volume (`< +5%`), NPS.
- **Rollout Plan:** 50/50 randomized split across eligible cohort over a 4-week enrollment window + 90-day observation.
"""
    )


def main() -> None:
    df = load_data()

    st.title("📊 Customer Churn Diagnostics & Retention Simulator")
    st.markdown(
        "Identifying subscription churn drivers, sizing ARR-at-risk, and prioritizing retention experiments."
    )

    st.sidebar.header("Segment Filters")
    selected_contracts = st.sidebar.multiselect(
        "Contract Type",
        options=sorted(df["Contract"].unique()),
        default=sorted(df["Contract"].unique()),
    )
    selected_cohorts = st.sidebar.multiselect(
        "Tenure Cohort",
        options=TENURE_LABELS,
        default=TENURE_LABELS,
    )

    filtered_df = df[
        df["Contract"].isin(selected_contracts)
        & df["Tenure Cohort"].astype(str).isin(selected_cohorts)
    ]

    tab1, tab2, tab3 = st.tabs(
        ["1. Retention Diagnostics", "2. What-If Simulator", "3. RICE & A/B Test Spec"]
    )
    with tab1:
        render_diagnostics_tab(filtered_df)
    with tab2:
        render_simulator_tab(filtered_df)
    with tab3:
        render_backlog_tab()


if __name__ == "__main__":
    main()
