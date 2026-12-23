"""UI for Advanced Fiqh Wizards (Mixed Wealth/Radd al-Mazalim, Dastgardan, Catch-Up) & Statement."""

from __future__ import annotations

from typing import Any, Dict

import streamlit as st

from core.fiqh_tools import (
    calculate_dastgardan_schedule,
    calculate_first_time_catchup,
    evaluate_mixed_wealth_ruling,
    generate_annual_statement_html,
)
from core.khums_engine import KhumsSummary
from db.database import Database


def render_fiqh_tools_tab(
    db: Database,
    profile: Dict[str, Any],
    active_year: Dict[str, Any],
    summary: KhumsSummary,
) -> None:
    currency = profile["currency"]
    profile_id = int(profile["id"])
    user = st.session_state.get("auth_user") or {"full_name": profile["name"], "username": "account"}

    c1, c2 = st.columns(2)

    # 1. Mixed Wealth & Radd al-Mazalim Wizard
    with c1:
        st.subheader("Mixed Halal/Haram & Radd al-Mazalim Wizard")
        knows_amt = st.checkbox("I know the exact Haram amount", value=False, key="mw_knows_amt")
        knows_own = st.checkbox("I know the rightful owner", value=False, key="mw_knows_own")
        total_mix = st.number_input(f"Total Mixed Amount ({currency})", min_value=0.0, value=50000.0, step=1000.0, key="mw_total")
        known_haram = st.number_input(
            f"Known / Estimated Haram Amount ({currency})",
            min_value=0.0,
            value=5000.0 if knows_amt else 0.0,
            step=500.0,
            key="mw_haram",
        )
        mw_res = evaluate_mixed_wealth_ruling(knows_amt, knows_own, total_mix, known_haram)
        st.markdown(
            f"""
            <div class="rukum-card">
                <div class="rukum-kpi-label">Fiqhi Determination</div>
                <div style="font-weight:700;">{mw_res.action_type}</div>
                <div style="margin-top:6px;">
                    Khums Due: <b>{currency} {mw_res.khums_due:,.2f}</b> |
                    Radd al-Mazalim: <b>{currency} {mw_res.radd_al_mazalim_due:,.2f}</b> |
                    Return to Owner: <b>{currency} {mw_res.return_to_owner_due:,.2f}</b>
                </div>
                <div style="font-size:0.83rem; opacity:0.85; margin-top:6px;">{mw_res.ruling_explanation}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 2. Dastgardan (Installment Settlement) Calculator
    with c2:
        st.subheader("Dastgardan (Wakil Installment Settlement)")
        st.caption("Convert remaining Khums liability into a structured monthly plan with an authorized Wakil.")
        d_total = st.number_input(
            f"Khums Liability to Settle ({currency})",
            min_value=0.0,
            value=float(summary.remaining_balance),
            step=500.0,
            key="dg_total",
        )
        d_upfront = st.number_input(f"Upfront Payment ({currency})", min_value=0.0, value=0.0, step=500.0, key="dg_upfront")
        d_months = int(st.number_input("Installment Duration (Months)", min_value=1, max_value=60, value=12, step=1, key="dg_months"))
        dg = calculate_dastgardan_schedule(d_total, d_upfront, d_months)
        st.markdown(
            f"""
            <div class="rukum-card">
                <div><b>Financed Balance:</b> {currency} {dg['financed_balance']:,.2f} over {dg['months']} months</div>
                <div><b>Monthly Installment:</b> {currency} {dg['monthly_installment']:,.2f} / month</div>
                <div style="font-size:0.85rem; margin-top:4px;">
                    Sahm al-Imam: <b>{currency} {dg['monthly_sahm_imam']:,.2f}</b> |
                    Sahm al-Sadat: <b>{currency} {dg['monthly_sahm_sadat']:,.2f}</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    c3, c4 = st.columns(2)

    # 3. First-Time Khums Catch-Up Estimator
    with c3:
        st.subheader("First-Time Khums Catch-Up Estimator")
        st.caption("Estimate Khums on previously untaxed assets (Qimat al-Shira' vs Qimat al-Yawm).")
        cu_purchase = st.number_input(f"Original Purchase Price ({currency})", min_value=0.0, value=100000.0, step=1000.0, key="cu_p")
        cu_market = st.number_input(f"Current Market Value ({currency})", min_value=0.0, value=150000.0, step=1000.0, key="cu_m")
        cu_living = st.checkbox("Essential living item (e.g., primary home / daily vehicle)", value=True, key="cu_liv")
        cu_earned = st.checkbox("Purchased with earned income (not Mahr / Inheritance)", value=True, key="cu_earn")
        cu_res = calculate_first_time_catchup(cu_purchase, cu_market, cu_living, cu_earned)
        st.markdown(
            f"""
            <div class="rukum-card">
                <div><b>Valuation Basis:</b> {cu_res['valuation_basis']}</div>
                <div><b>Khumsable Value:</b> {currency} {cu_res['khumsable_value']:,.2f}</div>
                <div><b>Estimated 20% Khums:</b> {currency} {cu_res['khums_due']:,.2f}</div>
                <div style="font-size:0.83rem; opacity:0.85; margin-top:4px;">{cu_res['note']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 4. Printable Annual Clearance Statement
    with c4:
        st.subheader("Printable Annual Khums & Zakat Statement")
        st.caption("Download a clean HTML statement summarizing your Khums, Sahm al-Imam/Sadat, and Zakat records for this year.")
        z_records = db.list_zakat_records(profile_id)
        z_payments = db.list_zakat_payments(profile_id)
        html_doc = generate_annual_statement_html(
            user=user,
            profile=profile,
            active_year=active_year,
            summary=summary,
            zakat_records=z_records,
            zakat_payments=z_payments,
        )
        st.download_button(
            "Download Printable Annual Statement (HTML)",
            data=html_doc.encode("utf-8"),
            file_name=f"rukum_sharia_statement_{active_year['year_label'].replace(' ', '_')}.html",
            mime="text/html",
            type="primary",
            use_container_width=True,
        )
