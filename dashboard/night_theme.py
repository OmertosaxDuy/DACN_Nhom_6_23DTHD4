"""Shared Mạng Mồi presentation for the two Streamlit entry points."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st


@lru_cache(maxsize=1)
def _background_uri():
    asset = Path(__file__).with_name("network_backdrop.svg")
    return "data:image/svg+xml;base64," + b64encode(asset.read_bytes()).decode("ascii")


def apply_night_theme():
    """Apply the shipped local artwork and inject the shared styles once per run."""
    st.markdown(
        '<style id="mang-moi-theme">'
        f'.stApp{{background-image:url("{_background_uri()}")}}'
        + _STYLES
        + "</style>",
        unsafe_allow_html=True,
    )


def render_identity(page):
    st.markdown(
        f'<div class="mang-moi-brand">'
        '<span class="mang-moi-mark" aria-hidden="true"></span>'
        '<div><strong>Mạng Mồi</strong><small>Cyber Deception</small></div>'
        f'</div><div class="mang-moi-page" aria-current="page">{escape(page)}</div>',
        unsafe_allow_html=True,
    )


def render_heading(title, description):
    st.markdown(
        f'<header class="mang-moi-heading"><h1>{escape(title)}</h1>'
        f'<p>{escape(description)}</p></header>',
        unsafe_allow_html=True,
    )


_STYLES = """
:root {
    --mm-night: #061321;
    --mm-side: #091827;
    --mm-panel: rgba(12, 33, 53, .96);
    --mm-border: #234763;
    --mm-ink: #f0f4fa;
    --mm-muted: #a8b6c8;
    --mm-blue: #94d6ff;
    --mm-teal: #77e3c0;
    --mm-amber: #ffcb86;
}
.stApp {
    background-color: var(--mm-night);
    background-position: top center;
    background-repeat: no-repeat;
    background-size: max(100vw, 1120px) auto;
    background-attachment: fixed;
    color: var(--mm-ink);
    color-scheme: dark;
}
.stApp [data-testid="stHeader"] {
    background: rgba(6, 19, 33, .95);
    border-bottom: 1px solid var(--mm-border);
}
.stApp [data-testid="stSidebar"],
.stApp [data-testid="stSidebarHeader"] {
    background: var(--mm-side);
    border-color: var(--mm-border);
}
.stApp [data-testid="stSidebarCollapseButton"],
.stApp [data-testid="stSidebarCollapsedControl"],
.stApp [data-testid="stHeader"] button {
    color: var(--mm-ink) !important;
}
.stApp .block-container {
    max-width: 1480px;
    padding-top: 4.5rem;
}
.mang-moi-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 4px 0 14px;
    color: var(--mm-ink);
}
.mang-moi-brand strong {
    display: block;
    font-size: 1.15rem;
    line-height: 1.3;
}
.mang-moi-brand small {
    display: block;
    font-size: .76rem;
    color: var(--mm-muted);
}
.mang-moi-mark {
    display: block;
    flex: 0 0 35px;
    height: 35px;
    border: 1px solid #2c6155;
    border-radius: 9px;
    background: #15322d center / 100% no-repeat url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 35 35'%3E%3Cpath d='M10.5 17.5h5V11h8.5M15.5 17.5V24h8.5' fill='none' stroke='%2377e3c0' stroke-width='1.8' stroke-linecap='round'/%3E%3Cg fill='%2377e3c0'%3E%3Ccircle cx='10.5' cy='17.5' r='2.4'/%3E%3Ccircle cx='24' cy='11' r='2.4'/%3E%3Ccircle cx='24' cy='24' r='2.4'/%3E%3C/g%3E%3C/svg%3E");
}
.mang-moi-page {
    padding: .55rem .72rem;
    border: 1px solid var(--mm-border);
    border-radius: 8px;
    color: var(--mm-blue);
    background: #102f4b;
    font-size: .9rem;
    font-weight: 650;
}
.mang-moi-heading {
    border-bottom: 1px solid #39769a;
    padding: 0 0 .85rem;
    color: var(--mm-ink);
}
.stApp .mang-moi-heading h1 {
    font-size: clamp(1.65rem, 3vw, 2.2rem);
    padding: 0;
    margin: 0;
}
.stApp .mang-moi-heading p {
    color: var(--mm-muted) !important;
    font-size: .94rem !important;
    margin: .38rem 0 0;
}
.stApp .route-card,
.stApp .pin-step,
.stApp .summary,
.stApp [data-testid="stMetric"],
.stApp [data-testid="stExpander"] {
    background: var(--mm-panel);
    border-color: var(--mm-border) !important;
    border-radius: 12px !important;
}
.stApp .route-card,
.stApp .pin-step {
    border-top: 1px solid var(--mm-border) !important;
}
.stApp .route-card.normal:not(.waiting) { border-color: var(--mm-blue) !important; }
.stApp .route-card.decoy:not(.waiting),
.stApp .pin-step.decoy { border-color: var(--mm-amber) !important; }
.stApp .route-card.honeypot:not(.waiting),
.stApp .pin-step.honeypot.confirmed { border-color: var(--mm-teal) !important; }
.stApp .pin-step.agent { border-color: var(--mm-blue) !important; }
.stApp .pill { background: #102f4b; color: #cbe8fa; }
.stApp .watchboard,
.stApp .wb-stats div,
.stApp .wb-flow div {
    background: var(--mm-panel);
    border-color: var(--mm-border);
}
.stApp .wb-flow .seen { border-color: var(--mm-blue); }
.stApp .wb-high .wb-flow div:nth-child(3) { border-color: #f98f91; }
.stApp .wb-map { background-color: #091b2c; }
.stApp [data-baseweb="input"],
.stApp [data-baseweb="select"] > div,
.stApp [data-testid="stButton"] button {
    background: var(--mm-side) !important;
    border-color: var(--mm-border) !important;
    color: var(--mm-ink) !important;
}
.stApp [data-baseweb="input"] > div { background: transparent !important; }
.stApp [data-baseweb="input"] input,
.stApp [data-baseweb="select"] [role="combobox"] {
    color: var(--mm-ink) !important;
    -webkit-text-fill-color: var(--mm-ink);
}

/* Streamlit can keep light widget surfaces even with our dark app backdrop.
   Set both the surface and text colour for alerts, expanders and inputs. */
.stApp [data-testid="stAlert"],
.stApp [data-testid="stAlert"] > div,
.stApp [data-testid="stAlert"] [data-baseweb="notification"],
.stApp [data-testid="stAlert"] [data-testid="stAlertContainer"],
.stApp [data-testid="stAlert"] [role="alert"] {
    background: #10283e !important;
    color: var(--mm-ink) !important;
    border-color: var(--mm-border) !important;
}
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"],
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] li {
    color: var(--mm-ink) !important;
}
.stApp [data-testid="stAlert"] a {
    color: var(--mm-blue) !important;
    text-decoration: underline;
}

.stApp [data-testid="stExpander"] details,
.stApp [data-testid="stExpander"] summary {
    background: #10243a !important;
    color: var(--mm-ink) !important;
    border-color: var(--mm-border) !important;
}
.stApp [data-testid="stExpander"] summary p,
.stApp [data-testid="stExpander"] summary span {
    color: var(--mm-ink) !important;
}
.stApp [data-testid="stExpander"] summary:hover,
.stApp [data-testid="stExpander"] summary:focus-visible {
    background: #1b3852 !important;
}

.stApp [data-testid="stTextInputRootElement"],
.stApp [data-testid="stTextInput"] [data-baseweb="base-input"],
.stApp [data-testid="stTextInput"] input,
.stApp [data-baseweb="select"] > div,
.stApp [data-baseweb="select"] > div > div {
    background: var(--mm-side) !important;
    color: var(--mm-ink) !important;
}
.stApp [data-testid="stTextInput"] input::placeholder,
.stApp [data-baseweb="select"] input::placeholder {
    color: var(--mm-muted) !important;
    -webkit-text-fill-color: var(--mm-muted);
    opacity: 1;
}
.stApp [data-testid="stTextInput"] input:disabled,
.stApp [data-baseweb="select"] [aria-disabled="true"] {
    color: var(--mm-muted) !important;
    -webkit-text-fill-color: var(--mm-muted);
    opacity: 1;
}

/* Keyed container for the Điều phối IP admin field. */
.stApp .st-key-mang_moi_admin_token [data-testid="stWidgetLabel"] p {
    color: var(--mm-muted) !important;
}
.stApp .st-key-mang_moi_admin_token [data-testid="stTextInputRootElement"],
.stApp .st-key-mang_moi_admin_token [data-baseweb="input"],
.stApp .st-key-mang_moi_admin_token [data-baseweb="base-input"],
.stApp .st-key-mang_moi_admin_token input {
    background: #091827 !important;
    color: #f0f4fa !important;
}
.stApp .st-key-mang_moi_admin_token [data-baseweb="input"] {
    border: 1px solid var(--mm-border) !important;
    border-radius: 8px !important;
    overflow: hidden;
}
.stApp .st-key-mang_moi_admin_token [data-baseweb="input"]:focus-within {
    border-color: var(--mm-blue) !important;
    box-shadow: 0 0 0 1px var(--mm-blue);
}
.stApp .st-key-mang_moi_admin_token input {
    -webkit-text-fill-color: #f0f4fa !important;
    caret-color: #f0f4fa !important;
}
.stApp .st-key-mang_moi_admin_token input:-webkit-autofill {
    box-shadow: 0 0 0 1000px #091827 inset;
}
.stApp .st-key-mang_moi_admin_token [data-testid="stTextInput"] button {
    display: grid !important;
    flex: 0 0 44px !important;
    align-self: stretch !important;
    place-items: center;
    height: auto !important;
    min-height: 38px !important;
    padding: 0 !important;
    border: 0 !important;
    border-inline-start: 1px solid var(--mm-border) !important;
    border-radius: 0 !important;
    background: #091827 !important;
    color: #94d6ff !important;
}
.stApp .st-key-mang_moi_admin_token [data-testid="stTextInput"] button:hover {
    background: #102f4b !important;
}
.stApp .st-key-mang_moi_admin_token [data-testid="stTextInput"] button:focus-visible {
    outline: 2px solid var(--mm-blue);
    outline-offset: -3px;
}
.stApp .st-key-mang_moi_admin_token [data-testid="stTextInput"] button svg {
    display: block;
    color: inherit !important;
}
.stApp .st-key-mang_moi_admin_token [data-testid="InputInstructions"] {
    display: none !important;
}
.stApp [data-testid="stButton"] button[kind="primary"] {
    background: #351f28 !important;
    border-color: #8e4e5c !important;
}
.stApp [data-testid="stTabs"] [aria-selected="true"] p {
    color: var(--mm-blue) !important;
}
.stApp [data-testid="stDataFrame"] {
    border: 1px solid var(--mm-border);
    border-radius: 8px;
}
@media (max-width: 768px) {
    .stApp { background-attachment: scroll; }
}
"""
