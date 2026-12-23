"""Shia Ithna Ashari Zakat al-Mal & Zakat al-Fitrah workspace UI."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict

import pandas as pd
import streamlit as st

from core.maraji import get_marja
from core.zakat_engine import (
    ZAKAT_MASARIF,
    calculate_camel_zakat,
    calculate_cow_zakat,
    calculate_crop_zakat,
    calculate_fitrah_zakat,
    calculate_gold_zakat,
    calculate_sheep_zakat,
    calculate_silver_zakat,
)
from db.database import Database


def render_zakat_view(
    db: Database,
    profile: Dict[str, Any],
    palette: Dict[str, str],
) -> None:
    profile_id = int(profile["id"])
    currency = profile["currency"]
    is_sayyid = bool(profile["is_sayyid"])
    marja = get_marja(profile["marja_id"])

    records = db.list_zakat_records(profile_id)
    payments = db.list_zakat_payments(profile_id)

    total_zakat_mal_due = sum(float(r["zakat_due_cash"]) for r in records if r["zakat_type"] == "Zakat al-Mal")
    total_fitrah_due = sum(float(r["zakat_due_cash"]) for r in records if r["zakat_type"] == "Zakat al-Fitrah")
    total_zakat_paid = sum(float(p["amount"]) for p in payments)
    total_remaining = max(0.0, (total_zakat_mal_due + total_fitrah_due) - total_zakat_paid)

    st.markdown(
        f"""
        <div class="rukum-card">
            <span class="rukum-badge">{marja.short_name}</span>
            <span class="rukum-badge rukum-badge-gold" style="margin-left:6px;">
                {"Sayyid Household" if is_sayyid else "Non-Sayyid Household"}
            </span>
            <div style="margin-top:6px; font-size:0.84rem; opacity:0.85;">
                <b>Paper Currency Rule:</b> {marja.zakat_paper_currency_rule}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Zakat al-Mal Due (Cash Eq.)", f"{currency} {total_zakat_mal_due:,.2f}")
    k2.metric("Zakat al-Fitrah Due", f"{currency} {total_fitrah_due:,.2f}")
    k3.metric("Total Zakat Paid", f"{currency} {total_zakat_paid:,.2f}")
    k4.metric("Remaining Balance", f"{currency} {total_remaining:,.2f}")

    tab_mal, tab_fitrah, tab_ledger = st.tabs(
        [
            "9 Classical Items (Zakat al-Mal)",
            "Zakat al-Fitrah Calculator",
            "Zakat Records & 8 Masarif Ledger",
        ]
    )

    # ---------------- TAB 1: 9 CLASSICAL ITEMS ----------------
    with tab_mal:
        st.subheader("Shia Ithna Ashari Zakat al-Mal (9 Obligatory Items)")
        item_cat = st.selectbox(
            "Select Item Category",
            options=[
                "Gold Coins (Minted Currency)",
                "Silver Coins (Minted Currency)",
                "Wheat (Crop)",
                "Barley (Crop)",
                "Dates (Crop)",
                "Raisins (Crop)",
                "Sheep & Goats (Livestock)",
                "Cows & Buffaloes (Livestock)",
                "Camels (Livestock)",
            ],
        )

        with st.form("zakat_mal_form", clear_on_submit=False):
            title = st.text_input("Record Label", value=item_cat)
            if "Gold" in item_cat:
                c1, c2 = st.columns(2)
                grams = c1.number_input("Weight (grams)", min_value=0.0, step=5.0, format="%.2f")
                price = c2.number_input(f"Gold Price per gram ({currency})", min_value=0.0, step=1.0, format="%.2f")
                minted = st.checkbox("Minted as circulating currency coin (Sikkah)", value=True)
                res = calculate_gold_zakat(grams, price, minted)
                qty, unit, unit_price, irrig = grams, "grams", price, "N/A"
            elif "Silver" in item_cat:
                c1, c2 = st.columns(2)
                grams = c1.number_input("Weight (grams)", min_value=0.0, step=10.0, format="%.2f")
                price = c2.number_input(f"Silver Price per gram ({currency})", min_value=0.0, step=0.1, format="%.2f")
                minted = st.checkbox("Minted as circulating currency coin (Sikkah)", value=True)
                res = calculate_silver_zakat(grams, price, minted)
                qty, unit, unit_price, irrig = grams, "grams", price, "N/A"
            elif "Crop" in item_cat:
                crop_name = item_cat.split(" (")[0]
                c1, c2, c3 = st.columns(3)
                kg = c1.number_input("Harvest Weight (kg)", min_value=0.0, step=50.0, format="%.2f")
                price = c2.number_input(f"Market Price per kg ({currency})", min_value=0.0, step=0.5, format="%.2f")
                irrig = c3.selectbox(
                    "Irrigation Method",
                    options=["Natural (Rain / River)", "Artificial (Pumps / Wells)", "Mixed (50/50)"],
                )
                res = calculate_crop_zakat(crop_name, kg, price, irrig)
                qty, unit, unit_price = kg, "kg", price
            elif "Sheep" in item_cat:
                c1, c2 = st.columns(2)
                cnt = int(c1.number_input("Herd Count (Free-grazing, 1 Hawl)", min_value=0, step=1))
                price = c2.number_input(f"Average Value per Sheep/Goat ({currency})", min_value=0.0, step=10.0)
                res = calculate_sheep_zakat(cnt, price)
                qty, unit, unit_price, irrig = float(cnt), "heads", price, "Free-grazing"
            elif "Cows" in item_cat:
                c1, c2, c3 = st.columns(3)
                cnt = int(c1.number_input("Herd Count (Free-grazing, 1 Hawl)", min_value=0, step=1))
                p_tabi = c2.number_input(f"Tabi' (2nd-yr calf) Value ({currency})", min_value=0.0, step=50.0)
                p_mus = c3.number_input(f"Musinna (3rd-yr calf) Value ({currency})", min_value=0.0, step=50.0)
                res = calculate_cow_zakat(cnt, p_tabi, p_mus)
                qty, unit, unit_price, irrig = float(cnt), "heads", p_tabi, "Free-grazing"
            else:
                c1, c2, c3 = st.columns(3)
                cnt = int(c1.number_input("Camel Herd Count (Free-grazing, 1 Hawl)", min_value=0, step=1))
                p_sheep = c2.number_input(f"Sheep Value ({currency})", min_value=0.0, step=10.0)
                p_camel = c3.number_input(f"Young Camel Value ({currency})", min_value=0.0, step=50.0)
                res = calculate_camel_zakat(cnt, p_sheep, p_camel)
                qty, unit, unit_price, irrig = float(cnt), "heads", p_camel, "Free-grazing"

            st.markdown(
                f"""
                <div class="rukum-card">
                    <div><b>Nisab Status:</b> {"Met" if res.nisab_met else "Not Met"}</div>
                    <div><b>Zakat Due:</b> {res.zakat_due_description}</div>
                    <div><b>Cash Equivalent:</b> {currency} {res.zakat_due_cash:,.2f}</div>
                    <div style="font-size:0.84rem; opacity:0.85; margin-top:4px;">{res.fiqhi_note}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            notes = st.text_input("Notes (Optional)")
            if st.form_submit_button("Save Zakat al-Mal Record", type="primary"):
                db.add_zakat_record(
                    profile_id=profile_id,
                    zakat_type="Zakat al-Mal",
                    category=item_cat,
                    title=title or item_cat,
                    quantity=qty,
                    unit=unit,
                    unit_price=unit_price,
                    irrigation_type=irrig,
                    nisab_met=res.nisab_met,
                    zakat_due_description=res.zakat_due_description,
                    zakat_due_cash=res.zakat_due_cash,
                    notes=notes,
                )
                st.success("Zakat al-Mal record saved.")
                st.rerun()

    # ---------------- TAB 2: ZAKAT AL-FITRAH ----------------
    with tab_fitrah:
        st.subheader("Zakat al-Fitrah Calculator (1 Sa' = ~3 kg per Person)")
        st.info(marja.zakat_fitrah_note)
        with st.form("fitrah_form"):
            f1, f2, f3, f4 = st.columns(4)
            hh_count = int(f1.number_input("Household Members", min_value=1, value=4, step=1))
            guest_count = int(f2.number_input("Eid-Eve Guests", min_value=0, value=0, step=1))
            staple = f3.selectbox("Local Staple Food", options=["Wheat / Flour", "Rice", "Dates", "Barley", "Raisins", "Corn"])
            price_kg = f4.number_input(f"Price per kg ({currency})", min_value=0.0, value=2.5, step=0.5, format="%.2f")

            fitrah_res = calculate_fitrah_zakat(
                household_count=hh_count,
                guests_count=guest_count,
                staple_food=staple,
                price_per_kg=price_kg,
                payer_is_sayyid=is_sayyid,
            )
            st.markdown(
                f"""
                <div class="rukum-card">
                    <div><b>Fitrah Obligation:</b> {fitrah_res.zakat_due_description}</div>
                    <div><b>Total Cash Equivalent:</b> {currency} {fitrah_res.zakat_due_cash:,.2f}</div>
                    <div style="font-size:0.84rem; opacity:0.85; margin-top:4px;">{fitrah_res.fiqhi_note}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            f_title = st.text_input("Fitrah Year / Label", value=f"Zakat al-Fitrah {date.today().year}")
            if st.form_submit_button("Save Zakat al-Fitrah Record", type="primary"):
                db.add_zakat_record(
                    profile_id=profile_id,
                    zakat_type="Zakat al-Fitrah",
                    category="Zakat al-Fitrah",
                    title=f_title,
                    quantity=float(hh_count + guest_count) * 3.0,
                    unit="kg",
                    unit_price=price_kg,
                    irrigation_type="N/A",
                    nisab_met=fitrah_res.nisab_met,
                    zakat_due_description=fitrah_res.zakat_due_description,
                    zakat_due_cash=fitrah_res.zakat_due_cash,
                    household_count=hh_count + guest_count,
                    staple_food=staple,
                )
                st.success("Zakat al-Fitrah record saved.")
                st.rerun()

    # ---------------- TAB 3: RECORDS & 8 MASARIF LEDGER ----------------
    with tab_ledger:
        st.subheader("Saved Zakat Assessments")
        if records:
            rec_df = pd.DataFrame(records)[
                ["id", "zakat_type", "category", "title", "quantity", "unit", "nisab_met", "zakat_due_description", "zakat_due_cash"]
            ]
            st.dataframe(rec_df, use_container_width=True, hide_index=True)
            c_del, c_csv = st.columns(2)
            with c_del:
                del_rid = st.selectbox("Delete Assessment ID", options=[r["id"] for r in records])
                if st.button("Delete Selected Assessment"):
                    db.delete_zakat_record(int(del_rid))
                    st.rerun()
            with c_csv:
                st.download_button(
                    "Export Zakat Records (CSV)",
                    data=rec_df.to_csv(index=False).encode("utf-8"),
                    file_name="zakat_records.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            with st.expander("Edit Zakat Assessment Record"):
                edit_rid = st.selectbox(
                    "Select Assessment to Edit",
                    options=[r["id"] for r in records],
                    format_func=lambda i: next((f"#{x['id']} - {x['title']} ({currency} {x['zakat_due_cash']:,.2f})" for x in records if x["id"] == i), str(i)),
                    key="edit_zakat_rec_select",
                )
                raw_r = next(x for x in records if x["id"] == edit_rid)
                with st.form("edit_zakat_rec_form"):
                    er_title = st.text_input("Title", value=raw_r["title"])
                    erc1, erc2, erc3 = st.columns(3)
                    er_qty = erc1.number_input("Quantity", min_value=0.0, value=float(raw_r["quantity"]), step=1.0)
                    er_uprice = erc2.number_input(f"Unit Price ({currency})", min_value=0.0, value=float(raw_r["unit_price"]), step=1.0)
                    er_due = erc3.number_input(f"Zakat Due ({currency})", min_value=0.0, value=float(raw_r["zakat_due_cash"]), step=10.0)
                    er_notes = st.text_input("Notes", value=raw_r.get("notes") or "")
                    if st.form_submit_button("Save Assessment Changes", type="primary"):
                        db.update_zakat_record(
                            record_id=int(edit_rid),
                            title=er_title or raw_r["title"],
                            quantity=er_qty,
                            unit_price=er_uprice,
                            zakat_due_cash=er_due,
                            notes=er_notes,
                        )
                        st.success("Zakat assessment updated.")
                        st.rerun()
        else:
            st.info("No Zakat assessments saved yet.")

        st.divider()
        st.subheader("Record Zakat Disbursement (8 Quranic Masarif)")
        with st.form("zakat_payment_form", clear_on_submit=True):
            p1, p2, p3 = st.columns(3)
            z_type = p1.selectbox("Zakat Type", options=["Zakat al-Mal", "Zakat al-Fitrah"])
            p_date = p2.date_input("Payment Date", value=date.today())
            masraf = p3.selectbox("Masraf Category (Surah 9:60)", options=ZAKAT_MASARIF)
            p4, p5, p6 = st.columns(3)
            p_amt = p4.number_input(f"Amount ({currency})", min_value=0.0, step=10.0, format="%.2f")
            rec_name = p5.text_input("Recipient / Charity Name")
            rec_sayyid = p6.checkbox("Recipient is Sayyid")
            p_notes = st.text_input("Notes")

            if st.form_submit_button("Log Zakat Payment", type="primary"):
                if not is_sayyid and rec_sayyid:
                    st.error("Fiqhi Alert: A Non-Sayyid cannot give Zakat (al-Mal or al-Fitrah) to a Sayyid recipient.")
                elif p_amt <= 0 or not rec_name.strip():
                    st.error("Enter a positive amount and recipient name.")
                else:
                    db.add_zakat_payment(
                        profile_id=profile_id,
                        zakat_type=z_type,
                        payment_date=p_date.isoformat(),
                        masraf_category=masraf,
                        amount=p_amt,
                        recipient_name=rec_name,
                        recipient_is_sayyid=rec_sayyid,
                        notes=p_notes,
                    )
                    st.success("Zakat payment logged.")
                    st.rerun()

        if payments:
            st.dataframe(
                pd.DataFrame(payments)[
                    ["id", "zakat_type", "payment_date", "masraf_category", "amount", "recipient_name", "recipient_is_sayyid"]
                ],
                use_container_width=True,
                hide_index=True,
            )
            c_zdel, c_zedit = st.columns([1, 2])
            with c_zdel:
                del_zpid = st.selectbox(
                    "Delete Zakat Payment ID",
                    options=[p["id"] for p in payments],
                    format_func=lambda i: next((f"#{x['id']} - {x['recipient_name']} ({currency} {x['amount']:,.2f})" for x in payments if x["id"] == i), str(i)),
                )
                if st.button("Delete Zakat Payment"):
                    db.delete_zakat_payment(int(del_zpid))
                    st.rerun()
            with c_zedit:
                with st.expander("Edit Zakat Payment"):
                    edit_zpid = st.selectbox(
                        "Select Payment to Edit",
                        options=[p["id"] for p in payments],
                        format_func=lambda i: next((f"#{x['id']} - {x['recipient_name']}" for x in payments if x["id"] == i), str(i)),
                        key="edit_zakat_pay_select",
                    )
                    raw_zp = next(x for x in payments if x["id"] == edit_zpid)
                    with st.form("edit_zakat_pay_form"):
                        zt_opts = ["Zakat al-Mal", "Zakat al-Fitrah"]
                        ez_type = st.selectbox("Zakat Type", options=zt_opts, index=zt_opts.index(raw_zp["zakat_type"]) if raw_zp["zakat_type"] in zt_opts else 0)
                        ez_date = st.text_input("Payment Date (YYYY-MM-DD)", value=raw_zp["payment_date"])
                        m_idx = ZAKAT_MASARIF.index(raw_zp["masraf_category"]) if raw_zp["masraf_category"] in ZAKAT_MASARIF else 0
                        ez_masraf = st.selectbox("Masraf Category", options=ZAKAT_MASARIF, index=m_idx)
                        ez_amt = st.number_input(f"Amount ({currency})", min_value=0.0, value=float(raw_zp["amount"]), step=10.0)
                        ez_rec = st.text_input("Recipient Name", value=raw_zp["recipient_name"])
                        ez_say = st.checkbox("Recipient is Sayyid", value=bool(raw_zp["recipient_is_sayyid"]))
                        ez_notes = st.text_input("Notes", value=raw_zp.get("notes") or "")
                        if st.form_submit_button("Save Zakat Payment Changes", type="primary"):
                            if not is_sayyid and ez_say:
                                st.error("Fiqhi Alert: A Non-Sayyid cannot give Zakat to a Sayyid recipient.")
                            else:
                                db.update_zakat_payment(
                                    payment_id=int(edit_zpid),
                                    zakat_type=ez_type,
                                    payment_date=ez_date,
                                    masraf_category=ez_masraf,
                                    amount=ez_amt,
                                    recipient_name=ez_rec or raw_zp["recipient_name"],
                                    recipient_is_sayyid=ez_say,
                                    notes=ez_notes,
                                )
                                st.success("Zakat payment updated.")
                                st.rerun()
