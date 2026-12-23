"""Login and user registration UI for Rukum Sharia."""

from __future__ import annotations

from typing import Any, Dict

import streamlit as st

from core.auth import validate_registration_input
from db.database import Database


def render_auth_view(db: Database) -> None:
    """Render Sign In and User Registration tabs."""
    _, center_col, _ = st.columns([1, 1.4, 1])
    with center_col:
        st.markdown(
            """
            <div class="rukum-card">
                <div class="rukum-kpi-label">Account Access</div>
                <div style="font-size:1.15rem; font-weight:700;">Sign In or Register</div>
                <div style="font-size:0.85rem; opacity:0.8; margin-top:4px;">
                    Your Khums & Zakat records, Marja preferences, and payment receipts are stored privately per account.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

        with tab_login:
            with st.form("login_form"):
                ident = st.text_input("Username or Email", key="login_ident")
                pw = st.text_input("Password", type="password", key="login_pw")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if submitted:
                    if not ident.strip() or not pw:
                        st.error("Please enter both username/email and password.")
                    else:
                        user = db.authenticate_user(ident, pw)
                        if user is None:
                            st.error("Invalid username/email or password.")
                        else:
                            st.session_state["auth_user"] = user
                            st.success(f"Welcome back, {user['full_name']}.")
                            st.rerun()

        with tab_register:
            with st.form("register_form"):
                full_name = st.text_input("Full Name", key="reg_full_name", placeholder="e.g., Ali Mehdi")
                username = st.text_input("Username", key="reg_username", placeholder="e.g., alimehdi19")
                email = st.text_input("Email Address", key="reg_email", placeholder="e.g., name@example.com")
                pw1 = st.text_input("Password (min 6 chars)", type="password", key="reg_pw1")
                pw2 = st.text_input("Confirm Password", type="password", key="reg_pw2")
                reg_submit = st.form_submit_button("Create Account", type="primary", use_container_width=True)
                if reg_submit:
                    err = validate_registration_input(username, email, full_name, pw1, pw2)
                    if err:
                        st.error(err)
                    else:
                        try:
                            user = db.register_user(
                                username=username,
                                email=email,
                                full_name=full_name,
                                password=pw1,
                            )
                            st.session_state["auth_user"] = user
                            st.success("Account created. Default household profile initialized in Rupees (Rs.).")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
