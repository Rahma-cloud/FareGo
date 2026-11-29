"""Driver QR codes (scan-to-pay). The QR holds a link containing the
driver's qr_code value from the drivers table (for example DRV-0003)."""
import io
import re

import qrcode
import streamlit as st

# Addresses that only work on the same computer or the same Wi-Fi
_PRIVATE = re.compile(
    r"^https?://(localhost|127\.|0\.0\.0\.0|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)", re.I
)


def _from_request():
    """The address the visitor used to open the app, e.g. https://farego.streamlit.app"""
    try:
        headers = st.context.headers
        host = (headers.get("X-Forwarded-Host") or headers.get("Host") or "").split(",")[0].strip()
        if not host:
            return None
        default_proto = "https" if host.endswith("streamlit.app") else "http"
        proto = (headers.get("X-Forwarded-Proto") or default_proto).split(",")[0].strip()
        return f"{proto}://{host}"
    except Exception:
        return None


def choose_base_url(configured, detected):
    """A public address always beats a local one, so a deployed app never prints
    a localhost link. On a laptop, the configured Wi-Fi address is used."""
    configured = (configured or "").rstrip("/")
    detected = (detected or "").rstrip("/")
    if configured and not _PRIVATE.match(configured):
        return configured
    if detected and not _PRIVATE.match(detected):
        return detected
    return configured or detected or "http://localhost:8501"


def app_base_url():
    try:
        configured = str(st.secrets["app_url"])
    except Exception:
        configured = ""
    return choose_base_url(configured, _from_request())


def driver_link(qr_code):
    return f"{app_base_url()}/?driver={qr_code}"


def qr_png_bytes(text):
    buf = io.BytesIO()
    qrcode.make(text).save(buf, format="PNG")
    return buf.getvalue()