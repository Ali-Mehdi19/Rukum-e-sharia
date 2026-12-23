"""Rukum Sharia - Shia Ithna Ashari Khums & Zakat Platform (Streamlit + SQLite)."""

from __future__ import annotations

import streamlit as st

from core.maraji import MARAJI_LIST, get_marja
from db.database import Database
from ui.auth_view import render_auth_view
from ui.khums_view import render_khums_view
from ui.maraji_view import render_maraji_reference_expander
from ui.theme import apply_theme_css
from ui.zakat_view import render_zakat_view


st.set_page_config(
    page_title="Rukum Sharia | Khums & Zakat Platform",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_db() -> Database:
    return Database()


def main() -> None:
    db = get_db()

    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "Dark"
    if "obligation_mode" not in st.session_state:
        st.session_state["obligation_mode"] = "Khums"
    if "auth_user" not in st.session_state:
        st.session_state["auth_user"] = None

    auth_user = st.session_state["auth_user"]

    # Top Header + Two Toggle Buttons (Khums/Zakat & Dark/Light)
    hdr_left, hdr_toggles = st.columns([2.4, 1.6])

    with hdr_toggles:
        t1, t2 = st.columns(2)
        with t1:
            if auth_user is not None:
                selected_mode = st.segmented_control(
                    "Obligation",
                    options=["Khums", "Zakat"],
                    default=st.session_state["obligation_mode"],
                    key="obligation_toggle_ctrl",
                )
                if selected_mode:
                    st.session_state["obligation_mode"] = selected_mode
        with t2:
            selected_theme = st.segmented_control(
                "Theme",
                options=["Dark", "Light"],
                default=st.session_state["theme_mode"],
                key="theme_toggle_ctrl",
            )
            if selected_theme:
                st.session_state["theme_mode"] = selected_theme

    palette = apply_theme_css(st.session_state["theme_mode"])

    with hdr_left:
        st.markdown(
            """
            <div class="rukum-header">
                <div class="rukum-title">Rukum Sharia — Shia Ithna Ashari Khums & Zakat</div>
                <div class="rukum-subtitle">
                    Complete Ja'fari Fiqh Ledger & Calculator for Ayatullah Sistani and 10 Prominent Maraji
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Gate workspace behind authentication
    if auth_user is None:
        render_auth_view(db)
        st.divider()
        render_maraji_reference_expander()
        return

    user_id = int(auth_user["id"])
    db.ensure_user_default_profile(user_id)
    profiles = db.list_profiles(user_id=user_id)
    profile_map = {f"{p['name']} ({p['currency']})": p for p in profiles}

    with st.sidebar:
        st.markdown(
            f"""
            <div class="rukum-card">
                <div class="rukum-kpi-label">Signed In</div>
                <div style="font-weight:700; font-size:0.95rem;">{auth_user['full_name']}</div>
                <div style="font-size:0.80rem; opacity:0.8;">@{auth_user['username']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Sign Out", use_container_width=True, key="sign_out_btn"):
            st.session_state["auth_user"] = None
            st.rerun()

        with st.expander("Account Security"):
            with st.form("change_pw_form", clear_on_submit=True):
                cur_pw = st.text_input("Current Password", type="password")
                new_pw = st.text_input("New Password (min 6 chars)", type="password")
                if st.form_submit_button("Update Password", use_container_width=True):
                    if len(new_pw) < 6:
                        st.error("New password must be at least 6 characters.")
                    elif db.update_user_password(user_id, cur_pw, new_pw):
                        st.success("Password updated.")
                    else:
                        st.error("Current password is incorrect.")

        st.divider()
        st.header("Profile & Marja al-Taqlid")
        selected_p_label = st.selectbox(
            "Active Profile",
            options=list(profile_map.keys()),
            key="active_profile_select",
        )
        active_profile = profile_map[selected_p_label]
        active_marja = get_marja(active_profile["marja_id"])

        st.markdown(
            f"""
            <div class="rukum-card">
                <div class="rukum-kpi-label">Active Marja</div>
                <div style="font-weight:700; font-size:0.95rem;">{active_marja.name}</div>
                <div style="font-size:0.80rem; opacity:0.8; margin-top:4px;">Hawza: {active_marja.hawza}</div>
                <div style="font-size:0.78rem; opacity:0.75; margin-top:4px;">{active_marja.source_reference}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("Edit Active Profile"):
            with st.form("edit_profile_form"):
                p_name = st.text_input("Profile Name", value=active_profile["name"])
                marja_ids = [m.id for m in MARAJI_LIST]
                marja_idx = marja_ids.index(active_profile["marja_id"]) if active_profile["marja_id"] in marja_ids else 0
                p_marja = st.selectbox(
                    "Marja al-Taqlid (11 Maraji)",
                    options=marja_ids,
                    index=marja_idx,
                    format_func=lambda mid: get_marja(mid).name,
                )
                currencies = ["Rs.", "INR", "PKR", "USD", "GBP", "EUR", "CAD", "AUD", "IQD", "IRR", "AED", "KWD"]
                cur_idx = currencies.index(active_profile["currency"]) if active_profile["currency"] in currencies else 0
                p_currency = st.selectbox("Currency", options=currencies, index=cur_idx)
                p_sayyid = st.checkbox("Sayyid Household", value=bool(active_profile["is_sayyid"]))
                p_kday = st.text_input("Khums Day Label", value=active_profile["khums_day_label"])
                if st.form_submit_button("Save Profile", type="primary", use_container_width=True):
                    db.update_profile(
                        profile_id=int(active_profile["id"]),
                        name=p_name or active_profile["name"],
                        marja_id=p_marja,
                        currency=p_currency,
                        is_sayyid=p_sayyid,
                        khums_day_label=p_kday,
                    )
                    st.success("Profile updated.")
                    st.rerun()
            if len(profiles) > 1:
                if st.button("Delete Active Profile", type="secondary", use_container_width=True):
                    db.delete_profile(int(active_profile["id"]))
                    st.success("Profile deleted.")
                    st.rerun()

        with st.expander("Create New Profile"):
            with st.form("new_profile_form", clear_on_submit=True):
                np_name = st.text_input("New Profile Name", placeholder="e.g., Business / Family")
                np_marja = st.selectbox(
                    "Marja",
                    options=[m.id for m in MARAJI_LIST],
                    format_func=lambda mid: get_marja(mid).short_name,
                )
                np_cur = st.selectbox("Currency", options=["Rs.", "INR", "PKR", "USD", "GBP", "EUR", "CAD", "AUD", "IQD", "IRR", "AED"])
                np_sayyid = st.checkbox("Sayyid")
                if st.form_submit_button("Create Profile", use_container_width=True):
                    if np_name.strip():
                        db.create_profile(
                            name=np_name,
                            marja_id=np_marja,
                            currency=np_cur,
                            is_sayyid=np_sayyid,
                            user_id=user_id,
                        )
                        st.success("Profile created.")
                        st.rerun()

    # Main Workspace Switch
    if st.session_state["obligation_mode"] == "Khums":
        render_khums_view(db=db, profile=active_profile, palette=palette)
    else:
        render_zakat_view(db=db, profile=active_profile, palette=palette)

    st.divider()
    render_maraji_reference_expander()


if __name__ == "__main__":
    main()
