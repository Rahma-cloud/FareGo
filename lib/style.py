"""FareGo look and feel: deep green + amber on a light background."""
import html
from pathlib import Path

import streamlit as st

_ASSETS = Path(__file__).resolve().parent.parent / "assets"

_CSS = """
<style>
.block-container { padding-top: 2rem; max-width: 920px; }

/* hero banner at the top of each page */
.fg-hero {
    background: #0B6E4F;
    color: #FFFFFF;
    padding: 20px 24px;
    border-radius: 14px;
    border-bottom: 5px solid #F4B400;
    margin-bottom: 1.2rem;
}
.fg-hero-row { display: flex; align-items: center; gap: 16px; }
.fg-hero svg { flex: 0 0 auto; }
.fg-hero h1 { color: #FFFFFF; margin: 0; padding: 0; font-size: 1.8rem; line-height: 1.2; }
.fg-hero p { color: #E3F3EA; margin: 4px 0 0 0; }

/* metric cards */
div[data-testid="stMetric"] {
    background: #EAF4EE;
    border-left: 5px solid #F4B400;
    padding: 14px 18px;
    border-radius: 10px;
}

/* "how it works" step cards */
.fg-steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 12px; margin: 0.5rem 0 1.2rem 0; }
.fg-step { background: #EAF4EE; border-radius: 12px; padding: 14px 16px; border-top: 4px solid #F4B400; }
.fg-step b { display: block; color: #0B6E4F; font-size: 1.6rem; line-height: 1.1; }
.fg-step span { color: #1B2A24; font-weight: 600; display: block; margin-top: 2px; }
.fg-step small { color: #46594F; }

/* big "payment sent" confirmation the student shows the driver */
.fg-pay { background: #0B6E4F; color: #FFFFFF; border-radius: 18px; border-bottom: 8px solid #F4B400;
          padding: 28px 18px; text-align: center; margin: 0.5rem 0 1.2rem 0; }
.fg-pay-check { width: 72px; height: 72px; line-height: 72px; margin: 0 auto 10px auto; border-radius: 50%;
                background: #F4B400; color: #0B6E4F; font-size: 2.6rem; font-weight: 800; }
.fg-pay-title { letter-spacing: 0.12em; font-weight: 700; font-size: 1.1rem; color: #E3F3EA; }
.fg-pay-amount { font-size: 3.6rem; font-weight: 800; line-height: 1.15; margin: 6px 0 10px 0; }
.fg-pay-line { font-size: 1.25rem; margin: 2px 0; }
.fg-pay-receipt { display: inline-block; margin-top: 14px; padding: 6px 18px; background: #FFFFFF;
                  color: #0B6E4F; border-radius: 999px; font-weight: 800; font-size: 1.2rem; letter-spacing: 0.04em; }
.fg-pay-note { margin-top: 12px; color: #E3F3EA; font-size: 1rem; }

/* "you are paying" card at the top of the pay page */
.fg-topay { background: #EAF4EE; border-left: 8px solid #F4B400; border-radius: 14px;
            padding: 18px 20px; margin: 0.5rem 0 1rem 0; }
.fg-topay-label { color: #46594F; font-size: 0.95rem; font-weight: 600; letter-spacing: 0.04em; }
.fg-topay-name { color: #1B2A24; font-size: 1.6rem; font-weight: 800; line-height: 1.2; margin-top: 2px; }
.fg-topay-bus { color: #46594F; font-size: 1.05rem; }
.fg-topay-amount { color: #0B6E4F; font-size: 3rem; font-weight: 800; line-height: 1.15; margin-top: 6px; }

/* the invisible helper that remembers the sign-in should take no room */
div[data-testid="stElementContainer"]:has(iframe[title*="farego_browser_store"]) {
    position: absolute;
    top: 0;
    left: 0;
    width: 1px;
    height: 1px;
    overflow: hidden;
    opacity: 0;
    pointer-events: none;
}

/* "taking long?" link on the loading screen appears only after a few seconds */
.fg-slow { opacity: 0; animation: fg-reveal 0s linear 5s forwards; color: #46594F; margin-top: 0.5rem; }
@keyframes fg-reveal { to { opacity: 1; } }

/* chat bubbles */
div[data-testid="stChatMessage"] { border-radius: 14px; padding: 12px 16px; margin-bottom: 8px; border: 1px solid #D5E6DC; }
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    background: #EAF4EE; border-left: 5px solid #F4B400;
}

/* buttons */
div.stButton > button,
div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stDownloadButton"] > button {
    border-radius: 10px;
    font-weight: 600;
}

/* sidebar */
section[data-testid="stSidebar"] { background: #EAF4EE; }

/* "Powered by FareGo" line at the bottom of every page */
.block-container::after {
    content: "Powered by FareGo";
    display: block;
    text-align: center;
    color: #6B7F75;
    font-size: 0.85rem;
    margin-top: 3rem;
    padding-top: 1rem;
    border-top: 1px solid #D5E6DC;
}

/* voice alerts play without showing a player bar */
div[data-testid="stElementContainer"]:has(audio) {
    position: absolute;
    left: -9999px;
    width: 1px;
    height: 1px;
    overflow: hidden;
}

footer { visibility: hidden; }
</style>
"""

_BUS = (
    '<svg width="46" height="46" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="4" y="8" width="40" height="28" rx="7" fill="#F4B400"/>'
    '<rect x="9" y="13" width="9" height="9" rx="2" fill="#0B6E4F"/>'
    '<rect x="20" y="13" width="9" height="9" rx="2" fill="#0B6E4F"/>'
    '<rect x="31" y="13" width="8" height="9" rx="2" fill="#0B6E4F"/>'
    '<rect x="9" y="27" width="30" height="3" rx="1.5" fill="#0B6E4F"/>'
    '<circle cx="14" cy="38" r="4.5" fill="#FFFFFF"/>'
    '<circle cx="34" cy="38" r="4.5" fill="#FFFFFF"/>'
    "</svg>"
)


def _sidebar_logo():
    try:
        st.logo(str(_ASSETS / "logo.svg"), icon_image=str(_ASSETS / "icon.svg"), size="large")
    except Exception:
        pass  # older Streamlit without st.logo, or the file is missing: skip


def apply_style():
    st.markdown(_CSS, unsafe_allow_html=True)
    _sidebar_logo()


def page_header(title, subtitle="", icon=""):
    """Green banner with the FareGo bus logo. Pass fixed text only (not user input)."""
    apply_style()
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(
        f'<div class="fg-hero"><div class="fg-hero-row">{_BUS}'
        f"<div><h1>{title}</h1>{sub}</div></div></div>",
        unsafe_allow_html=True,
    )


def date_config():
    """Column setting for tables with a Date column: 28 Nov 2026, 02:45 pm.
    Keeps real dates underneath, so clicking the header still sorts correctly."""
    return {"Date": st.column_config.DatetimeColumn("Date", format="DD MMM YYYY, hh:mm a")}


def payment_card(amount, driver, bus, when, receipt, balance):
    """Large, high-contrast proof of payment. Text is escaped because the
    driver's name comes from sign-up."""
    esc = html.escape
    bus_part = f" · Bus {esc(str(bus))}" if bus else ""
    st.markdown(
        '<div class="fg-pay">'
        '<div class="fg-pay-check">✓</div>'
        '<div class="fg-pay-title">PAYMENT SENT</div>'
        f'<div class="fg-pay-amount">₦{float(amount):,.0f}</div>'
        f'<div class="fg-pay-line">To <b>{esc(str(driver))}</b>{bus_part}</div>'
        f'<div class="fg-pay-line">{esc(str(when))}</div>'
        f'<div class="fg-pay-receipt">Receipt {esc(str(receipt))}</div>'
        f'<div class="fg-pay-note">Show this screen to the driver. Balance left: ₦{float(balance):,.0f}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def pay_summary(driver, bus, amount):
    """The one thing a returning student should see: who, and how much."""
    esc = html.escape
    bus_part = f'<div class="fg-topay-bus">Bus {esc(str(bus))}</div>' if bus else ""
    st.markdown(
        '<div class="fg-topay">'
        '<div class="fg-topay-label">YOU ARE PAYING</div>'
        f'<div class="fg-topay-name">{esc(str(driver))}</div>'
        f"{bus_part}"
        f'<div class="fg-topay-amount">₦{float(amount):,.0f}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def steps(items):
    """Row of numbered cards. items = [(title, small text), ...] (fixed text only)."""
    cards = "".join(
        f'<div class="fg-step"><b>{i}</b><span>{t}</span><small>{d}</small></div>'
        for i, (t, d) in enumerate(items, start=1)
    )
    st.markdown(f'<div class="fg-steps">{cards}</div>', unsafe_allow_html=True)