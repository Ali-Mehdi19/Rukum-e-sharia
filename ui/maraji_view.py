"""Reference matrix UI for Ayatullah Sistani and 10 other Shia Ithna Ashari Maraji."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.maraji import MARAJI_LIST


def render_maraji_reference_expander() -> None:
    """Render an expandable full jurisprudence reference matrix for all 11 Maraji."""
    with st.expander("Shia Ithna Ashari Maraji Jurisprudence Reference (11 Maraji)", expanded=False):
        rows = [
            {
                "Marja al-Taqlid": m.name,
                "Hawza": m.hawza,
                "Gifts (Hadiyya)": "Taxable if saved" if m.gifts_taxable else "Exempt (within Sha'n)",
                "Unexpected Inheritance": "Ihtiyat Wajib" if m.unexpected_inheritance_precaution else "Exempt",
                "Mahr (Dowry)": "Exempt" if m.mahr_exempt else "Taxable",
                "Locked Retirement": "Exempt until payout" if m.locked_retirement_exempt else "Taxable",
                "Paper Currency Zakat": "Not Wajib (Khums applies)" if not m.zakat_paper_currency_wajib else "Wajib",
                "Reference": m.source_reference,
            }
            for m in MARAJI_LIST
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
