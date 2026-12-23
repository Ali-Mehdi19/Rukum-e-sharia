"""Comprehensive Khums workspace UI for Rukum Sharia."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import streamlit as st

from core.khums_engine import (
    ACQUIRED_VIA_OPTIONS,
    KHUMS_CATEGORIES,
    SURPLUS_SUBCATEGORIES,
    calculate_khums_summary,
)
from core.maraji import MARAJI_LIST
from db.database import Database
from ui.fiqh_tools_view import render_fiqh_tools_tab


def render_khums_view(
    db: Database,
    profile: Dict[str, Any],
    palette: Dict[str, str],
) -> None:
    profile_id = int(profile["id"])
    currency = profile["currency"]
    marja_id = profile["marja_id"]

    years = db.list_khums_years(profile_id)
    if not years:
        today = date.today()
        db.create_khums_year(
            profile_id=profile_id,
            year_label=f"Khums Year {today.year}",
            start_date=f"{today.year}-01-01",
            end_date=f"{today.year}-12-31",
        )
        years = db.list_khums_years(profile_id)

    year_map = {f"{y['year_label']} ({y['status']})": y for y in years}
    col_yr, col_info = st.columns([2, 3])
    with col_yr:
        selected_year_label = st.selectbox(
            "Active Khums Year (Sal-e Khums)",
            options=list(year_map.keys()),
            key="active_khums_year_select",
        )
    active_year = year_map[selected_year_label]
    year_id = int(active_year["id"])
    carryover = float(active_year["cleared_capital_carryover"])

    items = db.list_khums_items(year_id)
    payments = db.list_khums_payments(year_id)
    summary = calculate_khums_summary(
        items=items,
        payments=payments,
        marja_id=marja_id,
        carryover_capital=carryover,
    )

    with col_info:
        st.markdown(
            f"""
            <div class="rukum-card">
                <span class="rukum-badge">{summary.marja.short_name} ({summary.marja.hawza})</span>
                <span class="rukum-badge rukum-badge-gold" style="margin-left:6px;">
                    {active_year['start_date']} to {active_year['end_date']} ({active_year['calendar_type']})
                </span>
                <div style="margin-top:6px; font-size:0.84rem; opacity:0.85;">
                    <b>Khums Year Rule:</b> {summary.marja.khums_year_method}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Top KPI Strip
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Net Khumsable Base", f"{currency} {summary.total_khumsable_base:,.2f}")
    k2.metric("Total Khums (20%)", f"{currency} {summary.total_khums_due:,.2f}")
    k3.metric("Sahm al-Imam (50%)", f"{currency} {summary.sahm_imam_due:,.2f}", f"Rem: {summary.remaining_sahm_imam:,.2f}")
    k4.metric("Sahm al-Sadat (50%)", f"{currency} {summary.sahm_sadat_due:,.2f}", f"Rem: {summary.remaining_sahm_sadat:,.2f}")
    k5.metric("Total Paid", f"{currency} {summary.total_paid:,.2f}")
    k6.metric("Remaining Due", f"{currency} {summary.remaining_balance:,.2f}")

    tab_ledger, tab_special, tab_payments, tab_compare, tab_years, tab_tools = st.tabs(
        [
            "Surplus & Assets Ledger",
            "7 Khums Categories (Special)",
            "Payments & Wakil Receipts",
            "Maraji Impact Comparison",
            "Khums Year & Ra's al-Mal",
            "Fiqh Wizards & Statement",
        ]
    )

    # ---------------- TAB 1: SURPLUS & ASSETS LEDGER ----------------
    with tab_ledger:
        c_form, c_chart = st.columns([1.25, 1.0])
        with c_form:
            st.subheader("Add Asset, Income, or Deduction")
            with st.form("add_khums_surplus_form", clear_on_submit=True):
                nature = st.radio(
                    "Entry Type",
                    options=["Asset", "Deduction"],
                    horizontal=True,
                )
                subcat = st.selectbox("Subcategory", options=SURPLUS_SUBCATEGORIES)
                title = st.text_input("Description / Account Name", placeholder="e.g., Savings Account, Gold Coins, Annual Debt")
                c_amt, c_clr = st.columns(2)
                amount = c_amt.number_input(f"Current Value / Amount ({currency})", min_value=0.0, step=100.0, format="%.2f")
                cleared_principal = c_clr.number_input(
                    f"Cleared Principal / Ra's al-Mal ({currency})",
                    min_value=0.0,
                    step=100.0,
                    format="%.2f",
                    help="Portion of this asset on which Khums was already paid in prior years.",
                )
                acquired_via = st.selectbox("Source / Acquired Via", options=ACQUIRED_VIA_OPTIONS)
                f1, f2, f3 = st.columns(3)
                is_commercial = f1.checkbox("Commercial / Trade Asset")
                is_used = f2.checkbox("Used in Living (Ma'unah)")
                is_locked_ret = f3.checkbox("Locked Retirement / Pension")
                notes = st.text_input("Notes (Optional)")

                if st.form_submit_button("Add to Khums Ledger", type="primary", use_container_width=True):
                    if not title.strip():
                        st.error("Please enter a description.")
                    else:
                        db.add_khums_item(
                            khums_year_id=year_id,
                            khums_category=KHUMS_CATEGORIES[0],
                            subcategory=subcat,
                            title=title,
                            amount=amount,
                            cleared_principal=cleared_principal,
                            item_nature=nature,
                            acquired_via=acquired_via,
                            is_commercial=is_commercial,
                            is_used_for_living=is_used,
                            is_locked_retirement=is_locked_ret,
                            notes=notes,
                        )
                        st.success("Item recorded in SQLite ledger.")
                        st.rerun()

        with c_chart:
            st.subheader("Composition & Liability Breakdown")
            if summary.evaluated_items:
                chart_df = pd.DataFrame(
                    [
                        {
                            "Category": e.subcategory,
                            "Khumsable": e.taxable_amount,
                            "Exempt / Cleared": e.exempt_amount,
                        }
                        for e in summary.evaluated_items
                        if e.item_nature != "Deduction"
                    ]
                )
                if not chart_df.empty and chart_df["Khumsable"].sum() > 0:
                    fig = px.pie(
                        chart_df[chart_df["Khumsable"] > 0],
                        names="Category",
                        values="Khumsable",
                        hole=0.45,
                        template=palette["plotly_template"],
                        title="Khumsable Surplus by Subcategory",
                    )
                    fig.update_layout(margin=dict(t=40, b=10, l=10, r=10), height=320)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Add Khumsable assets to visualize your surplus breakdown.")
            else:
                st.info("No items recorded yet for this Khums year.")

            st.markdown(
                f"""
                <div class="rukum-card">
                    <div><b>Gross Assets:</b> {currency} {summary.gross_assets:,.2f}</div>
                    <div><b>Exempt / Cleared Assets:</b> {currency} {summary.exempt_assets:,.2f}</div>
                    <div><b>Carryover Cleared Capital (Ra's al-Mal):</b> {currency} {summary.carryover_capital:,.2f}</div>
                    <div><b>Deductible Living Debts:</b> {currency} {summary.living_debt_deductions:,.2f}</div>
                    <div><b>Special Categories (2-7) Base:</b> {currency} {summary.special_categories_khumsable:,.2f}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.subheader("Evaluated Khums Ledger")
        if summary.evaluated_items:
            rows = [
                {
                    "ID": e.id,
                    "Title": e.title,
                    "Khums Category": e.khums_category,
                    "Subcategory": e.subcategory,
                    "Type": e.item_nature,
                    f"Gross ({currency})": e.gross_amount,
                    f"Cleared ({currency})": e.cleared_principal,
                    f"Khumsable ({currency})": e.taxable_amount,
                    f"Khums 20% ({currency})": round(e.taxable_amount * 0.20, 2),
                    "Status": e.status,
                    "Fiqhi Ruling": e.fiqhi_reason,
                }
                for e in summary.evaluated_items
            ]
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

            c_del, c_exp = st.columns([1, 1])
            with c_del:
                del_id = st.selectbox(
                    "Remove Item by ID",
                    options=[e.id for e in summary.evaluated_items],
                    format_func=lambda i: next((f"#{x.id} - {x.title}" for x in summary.evaluated_items if x.id == i), str(i)),
                )
                if st.button("Delete Selected Item", type="secondary"):
                    db.delete_khums_item(int(del_id))
                    st.rerun()
            with c_exp:
                st.download_button(
                    "Export Khums Ledger (CSV)",
                    data=df.to_csv(index=False).encode("utf-8"),
                    file_name=f"khums_ledger_{active_year['year_label'].replace(' ', '_')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            with st.expander("Edit / Manage Existing Ledger Item"):
                edit_item_id = st.selectbox(
                    "Select Item to Edit",
                    options=[it["id"] for it in items],
                    format_func=lambda i: next((f"#{x['id']} - {x['title']} ({currency} {x['amount']:,.2f})" for x in items if x["id"] == i), str(i)),
                    key="edit_khums_item_select",
                )
                raw_it = next(x for x in items if x["id"] == edit_item_id)
                with st.form("edit_khums_item_form"):
                    e_nature = st.radio(
                        "Entry Type",
                        options=["Asset", "Deduction"],
                        index=0 if raw_it["item_nature"] == "Asset" else 1,
                        horizontal=True,
                    )
                    sub_idx = SURPLUS_SUBCATEGORIES.index(raw_it["subcategory"]) if raw_it["subcategory"] in SURPLUS_SUBCATEGORIES else 0
                    e_subcat = st.selectbox("Subcategory", options=SURPLUS_SUBCATEGORIES, index=sub_idx)
                    e_title = st.text_input("Description", value=raw_it["title"])
                    ec1, ec2, ec3 = st.columns(3)
                    e_amt = ec1.number_input(f"Amount ({currency})", min_value=0.0, value=float(raw_it["amount"]), step=100.0, format="%.2f")
                    e_clr = ec2.number_input(f"Cleared Principal ({currency})", min_value=0.0, value=float(raw_it["cleared_principal"]), step=100.0, format="%.2f")
                    e_ext = ec3.number_input(f"Extraction Cost ({currency})", min_value=0.0, value=float(raw_it["extraction_cost"]), step=50.0, format="%.2f")
                    acq_idx = ACQUIRED_VIA_OPTIONS.index(raw_it["acquired_via"]) if raw_it["acquired_via"] in ACQUIRED_VIA_OPTIONS else 0
                    e_acq = st.selectbox("Source / Acquired Via", options=ACQUIRED_VIA_OPTIONS, index=acq_idx)
                    ef1, ef2, ef3 = st.columns(3)
                    e_comm = ef1.checkbox("Commercial / Trade Asset", value=bool(raw_it["is_commercial"]))
                    e_used = ef2.checkbox("Used in Living (Ma'unah)", value=bool(raw_it["is_used_for_living"]))
                    e_lock = ef3.checkbox("Locked Retirement", value=bool(raw_it["is_locked_retirement"]))
                    e_notes = st.text_input("Notes", value=raw_it.get("notes") or "")
                    if st.form_submit_button("Save Item Changes", type="primary"):
                        db.update_khums_item(
                            item_id=int(edit_item_id),
                            subcategory=e_subcat,
                            title=e_title or raw_it["title"],
                            amount=e_amt,
                            cleared_principal=e_clr,
                            item_nature=e_nature,
                            acquired_via=e_acq,
                            is_commercial=e_comm,
                            is_used_for_living=e_used,
                            is_locked_retirement=e_lock,
                            extraction_cost=e_ext,
                            notes=e_notes,
                        )
                        st.success("Item updated.")
                        st.rerun()
        else:
            st.info("Your Khums ledger is empty. Add your savings, investments, business inventory, or deductions above.")

    # ---------------- TAB 2: 7 KHUMS CATEGORIES (SPECIAL) ----------------
    with tab_special:
        st.subheader("All 7 Classical Items Subject to Khums")
        st.markdown(
            """
            In Shia Ithna Ashari jurisprudence, Khums (20%) is obligatory on **seven** categories:
            1. **Surplus Annual Income (*Arbah al-Makasib*)** — handled in the Surplus & Assets Ledger.
            2. **Mined Products (*Ma'adin*)** — gold, silver, oil, minerals extracted from earth (after extraction costs).
            3. **Treasure Trove (*Kanz*)** — hidden treasure found underground or in an abandoned structure.
            4. **Gems from Sea Diving (*Ghaws*)** — pearls, coral, ambergris retrieved by diving.
            5. **Halal Wealth Mixed with Haram** — when exact haram portion and owner are unknown.
            6. **Spoils of War (*Ghana'im*)** — classical category under conditions of legitimate defense/Imam.
            7. **Land Purchased by a Dhimmi from a Muslim** — classical fiqhi ruling.
            """
        )
        with st.form("special_khums_form", clear_on_submit=True):
            sp_cat = st.selectbox("Select Special Khums Category (2-7)", options=KHUMS_CATEGORIES[1:])
            sp_title = st.text_input("Item Description", placeholder="e.g., Extracted Silver Ore, Pearl Diving Find, Mixed Account")
            c1, c2 = st.columns(2)
            sp_amt = c1.number_input(f"Gross Market Value ({currency})", min_value=0.0, step=100.0, format="%.2f")
            sp_cost = c2.number_input(f"Extraction / Direct Costs ({currency})", min_value=0.0, step=50.0, format="%.2f")
            sp_notes = st.text_input("Fiqhi / Reference Notes")
            if st.form_submit_button("Add Special Khums Item", type="primary"):
                if not sp_title.strip():
                    st.error("Please enter a description.")
                else:
                    db.add_khums_item(
                        khums_year_id=year_id,
                        khums_category=sp_cat,
                        subcategory=sp_cat,
                        title=sp_title,
                        amount=sp_amt,
                        extraction_cost=sp_cost,
                        notes=sp_notes,
                    )
                    st.success("Special Khums item recorded.")
                    st.rerun()

    # ---------------- TAB 3: PAYMENTS & WAKIL RECEIPTS ----------------
    with tab_payments:
        st.subheader("Sahm al-Imam & Sahm al-Sadat Payment Ledger")
        st.info(f"**{summary.marja.short_name} Sahm al-Imam Rule:** {summary.marja.sahm_imam_rule}")

        with st.form("add_khums_payment_form", clear_on_submit=True):
            p1, p2, p3 = st.columns(3)
            pay_date = p1.date_input("Payment Date", value=date.today())
            portion = p2.selectbox("Khums Portion", options=["Combined (50/50)", "Sahm al-Imam", "Sahm al-Sadat"])
            pay_amount = p3.number_input(f"Amount Paid ({currency})", min_value=0.0, step=50.0, format="%.2f")
            p4, p5 = st.columns(2)
            wakil = p4.text_input("Wakil / Authorized Organization / Sayyid Recipient", placeholder="e.g., Najaf Office / Local Wakil")
            receipt = p5.text_input("Receipt Number / Reference")
            ijazah = st.text_input("Ijazah / Permission Note (if applicable)")

            if st.form_submit_button("Record Khums Payment", type="primary"):
                if pay_amount <= 0 or not wakil.strip():
                    st.error("Enter a positive amount and recipient/Wakil name.")
                else:
                    db.add_khums_payment(
                        khums_year_id=year_id,
                        payment_date=pay_date.isoformat(),
                        portion=portion,
                        amount=pay_amount,
                        recipient_or_wakil=wakil,
                        receipt_ref=receipt,
                        ijazah_note=ijazah,
                    )
                    st.success("Khums payment recorded.")
                    st.rerun()

        if payments:
            pay_df = pd.DataFrame(payments)[
                ["id", "payment_date", "portion", "amount", "recipient_or_wakil", "receipt_ref", "ijazah_note"]
            ]
            st.dataframe(pay_df, use_container_width=True, hide_index=True)
            del_pid = st.selectbox(
                "Delete Payment Record",
                options=[p["id"] for p in payments],
                format_func=lambda i: next((f"#{x['id']} - {x['portion']} ({x['amount']})" for x in payments if x["id"] == i), str(i)),
            )
            if st.button("Delete Selected Payment"):
                db.delete_khums_payment(int(del_pid))
                st.rerun()

            with st.expander("Edit Khums Payment Record"):
                edit_pid = st.selectbox(
                    "Select Payment to Edit",
                    options=[p["id"] for p in payments],
                    format_func=lambda i: next((f"#{x['id']} - {x['portion']} ({currency} {x['amount']:,.2f})" for x in payments if x["id"] == i), str(i)),
                    key="edit_khums_pay_select",
                )
                raw_p = next(x for x in payments if x["id"] == edit_pid)
                with st.form("edit_khums_payment_form"):
                    ep1, ep2, ep3 = st.columns(3)
                    ep_date = ep1.text_input("Payment Date (YYYY-MM-DD)", value=raw_p["payment_date"])
                    portions = ["Combined (50/50)", "Sahm al-Imam", "Sahm al-Sadat"]
                    p_idx = portions.index(raw_p["portion"]) if raw_p["portion"] in portions else 0
                    ep_portion = ep2.selectbox("Portion", options=portions, index=p_idx)
                    ep_amt = ep3.number_input(f"Amount ({currency})", min_value=0.0, value=float(raw_p["amount"]), step=50.0, format="%.2f")
                    ep4, ep5 = st.columns(2)
                    ep_wakil = ep4.text_input("Wakil / Recipient", value=raw_p["recipient_or_wakil"])
                    ep_ref = ep5.text_input("Receipt Ref", value=raw_p.get("receipt_ref") or "")
                    ep_ijazah = st.text_input("Ijazah Note", value=raw_p.get("ijazah_note") or "")
                    if st.form_submit_button("Save Payment Changes", type="primary"):
                        db.update_khums_payment(
                            payment_id=int(edit_pid),
                            payment_date=ep_date,
                            portion=ep_portion,
                            amount=ep_amt,
                            recipient_or_wakil=ep_wakil or raw_p["recipient_or_wakil"],
                            receipt_ref=ep_ref,
                            ijazah_note=ep_ijazah,
                        )
                        st.success("Payment updated.")
                        st.rerun()
        else:
            st.info("No Khums payments recorded for this year yet.")

    # ---------------- TAB 4: MARAJI IMPACT COMPARISON ----------------
    with tab_compare:
        st.subheader("Live Khums Comparison Across All 11 Shia Ithna Ashari Maraji")
        st.caption("Evaluates your exact current ledger items under each Marja's rulings on Gifts, Unexpected Inheritance, and Commercial Appreciation.")
        comp_rows = []
        for m in MARAJI_LIST:
            s = calculate_khums_summary(items=items, payments=payments, marja_id=m.id, carryover_capital=carryover)
            comp_rows.append(
                {
                    "Marja": m.short_name,
                    "Hawza": m.hawza,
                    "Gifts Taxable?": "Yes" if m.gifts_taxable else "Exempt (within Sha'n)",
                    "Unexpected Inheritance": "Ihtiyat Wajib" if m.unexpected_inheritance_precaution else "Exempt",
                    f"Khumsable Base ({currency})": s.total_khumsable_base,
                    f"Total Khums 20% ({currency})": s.total_khums_due,
                    f"Sahm al-Imam ({currency})": s.sahm_imam_due,
                    f"Sahm al-Sadat ({currency})": s.sahm_sadat_due,
                }
            )
        st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)

    # ---------------- TAB 5: KHUMS YEAR & RA'S AL-MAL ----------------
    with tab_years:
        st.subheader("Manage Khums Years & Cleared Capital Carryover (Ra's al-Mal)")
        c_left, c_right = st.columns(2)
        with c_left:
            with st.form("update_carryover_form"):
                st.markdown(f"**Edit {active_year['year_label']}**")
                edit_y_label = st.text_input("Year Label", value=active_year["year_label"])
                yd1, yd2 = st.columns(2)
                edit_s_date = yd1.text_input("Start Date (YYYY-MM-DD)", value=active_year["start_date"])
                edit_e_date = yd2.text_input("End Date (YYYY-MM-DD)", value=active_year["end_date"])
                cal_opts = ["Gregorian", "Hijri Lunar"]
                cal_idx = cal_opts.index(active_year["calendar_type"]) if active_year["calendar_type"] in cal_opts else 0
                edit_cal = st.selectbox("Calendar Type", options=cal_opts, index=cal_idx)
                new_carry = st.number_input(
                    f"Cleared Capital Carryover ({currency})",
                    min_value=0.0,
                    value=carryover,
                    step=100.0,
                    format="%.2f",
                )
                new_status = st.selectbox(
                    "Year Status",
                    options=["Open", "Settled"],
                    index=0 if active_year["status"] == "Open" else 1,
                )
                edit_ynotes = st.text_input("Notes", value=active_year.get("notes") or "")
                if st.form_submit_button("Update Active Khums Year"):
                    db.update_khums_year(
                        year_id=year_id,
                        year_label=edit_y_label or active_year["year_label"],
                        start_date=edit_s_date,
                        end_date=edit_e_date,
                        calendar_type=edit_cal,
                        cleared_capital_carryover=new_carry,
                        status=new_status,
                        notes=edit_ynotes,
                    )
                    st.success("Khums year updated.")
                    st.rerun()
            if len(years) > 1:
                if st.button("Delete Active Khums Year", type="secondary"):
                    db.delete_khums_year(year_id)
                    st.success("Khums year deleted.")
                    st.rerun()

        with c_right:
            with st.form("create_khums_year_form", clear_on_submit=True):
                st.markdown("**Start New Khums Year**")
                y_label = st.text_input("Year Label", placeholder="e.g., Khums Year 1448 AH / 2027")
                d1, d2 = st.columns(2)
                s_date = d1.date_input("Start Date", value=date.today())
                e_date = d2.date_input("End Date", value=date(date.today().year + 1, date.today().month, date.today().day))
                cal_type = st.selectbox("Calendar Type", options=["Gregorian", "Hijri Lunar"])
                init_carry = st.number_input(
                    f"Cleared Capital Carryover ({currency})",
                    min_value=0.0,
                    value=float(round(summary.surplus_khumsable - summary.total_khums_due, 2)) if summary.surplus_khumsable > summary.total_khums_due else 0.0,
                    step=100.0,
                    help="Defaults to remaining net cleared surplus from the active year.",
                )
                if st.form_submit_button("Create New Khums Year", type="primary"):
                    if not y_label.strip():
                        st.error("Please provide a year label.")
                    else:
                        db.create_khums_year(
                            profile_id=profile_id,
                            year_label=y_label,
                            start_date=s_date.isoformat(),
                            end_date=e_date.isoformat(),
                            calendar_type=cal_type,
                            cleared_capital_carryover=init_carry,
                        )
                        st.success("New Khums year created.")
                        st.rerun()

    # ---------------- TAB 6: FIQH WIZARDS & STATEMENT ----------------
    with tab_tools:
        render_fiqh_tools_tab(db=db, profile=profile, active_year=active_year, summary=summary)
