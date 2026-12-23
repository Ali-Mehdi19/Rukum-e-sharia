"""Theme and CSS styling for Dark (default) and Light modes in Rukum Sharia."""

from __future__ import annotations

from typing import Dict
import streamlit as st


DARK_PALETTE: Dict[str, str] = {
    "bg": "#0B1117",
    "surface": "#121A24",
    "surface_alt": "#182230",
    "border": "#243244",
    "text": "#F1F5F9",
    "text_muted": "#94A3B8",
    "accent": "#10B981",
    "accent_soft": "rgba(16, 185, 129, 0.14)",
    "gold": "#D4AF37",
    "gold_soft": "rgba(212, 175, 55, 0.14)",
    "danger": "#EF4444",
    "plotly_template": "plotly_dark",
}

LIGHT_PALETTE: Dict[str, str] = {
    "bg": "#F8FAFC",
    "surface": "#FFFFFF",
    "surface_alt": "#F1F5F9",
    "border": "#CBD5E1",
    "text": "#0F172A",
    "text_muted": "#475569",
    "accent": "#047857",
    "accent_soft": "rgba(4, 120, 87, 0.10)",
    "gold": "#B45309",
    "gold_soft": "rgba(180, 83, 9, 0.10)",
    "danger": "#DC2626",
    "plotly_template": "plotly_white",
}


def get_palette(theme: str) -> Dict[str, str]:
    return DARK_PALETTE if theme == "Dark" else LIGHT_PALETTE


def apply_theme_css(theme: str) -> Dict[str, str]:
    """Inject complete CSS overrides for Dark (default) or Light theme."""
    p = get_palette(theme)
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {p['bg']};
            color: {p['text']};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {p['surface']};
            border-right: 1px solid {p['border']};
        }}
        section[data-testid="stSidebar"] * {{
            color: {p['text']};
        }}
        header[data-testid="stHeader"] {{
            background-color: {p['bg']};
        }}
        .rukum-header {{
            background: linear-gradient(135deg, {p['surface']} 0%, {p['surface_alt']} 100%);
            border: 1px solid {p['border']};
            border-left: 4px solid {p['gold']};
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 16px;
        }}
        .rukum-title {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {p['text']};
            margin: 0;
            letter-spacing: -0.01em;
        }}
        .rukum-subtitle {{
            font-size: 0.90rem;
            color: {p['text_muted']};
            margin-top: 4px;
        }}
        .rukum-card {{
            background-color: {p['surface']};
            border: 1px solid {p['border']};
            border-radius: 10px;
            padding: 14px 16px;
            margin-bottom: 10px;
        }}
        .rukum-kpi-label {{
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {p['text_muted']};
            margin-bottom: 4px;
        }}
        .rukum-kpi-value {{
            font-size: 1.45rem;
            font-weight: 700;
            color: {p['text']};
        }}
        .rukum-kpi-accent {{
            color: {p['accent']};
        }}
        .rukum-kpi-gold {{
            color: {p['gold']};
        }}
        .rukum-badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background-color: {p['accent_soft']};
            color: {p['accent']};
            border: 1px solid {p['border']};
        }}
        .rukum-badge-gold {{
            background-color: {p['gold_soft']};
            color: {p['gold']};
        }}
        div[data-testid="stMetric"] {{
            background-color: {p['surface']};
            border: 1px solid {p['border']};
            border-radius: 10px;
            padding: 12px 14px;
        }}
        div[data-testid="stMetricLabel"] p {{
            color: {p['text_muted']} !important;
        }}
        div[data-testid="stMetricValue"] {{
            color: {p['text']} !important;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
            background-color: {p['surface']};
            padding: 6px;
            border-radius: 10px;
            border: 1px solid {p['border']};
        }}
        .stTabs [data-baseweb="tab"] {{
            color: {p['text_muted']};
            border-radius: 8px;
            padding: 6px 14px;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: {p['accent_soft']} !important;
            color: {p['accent']} !important;
            font-weight: 600;
        }}
        div[data-testid="stExpander"] {{
            background-color: {p['surface']};
            border: 1px solid {p['border']};
            border-radius: 10px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    return p
