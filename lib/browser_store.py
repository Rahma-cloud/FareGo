"""Remembers the sign-in token in the visitor's own browser (localStorage).

The browser side lives in components/browser_store/index.html.
"""
from pathlib import Path

import streamlit.components.v1 as components

STORAGE_KEY = "farego_session"
_DIR = Path(__file__).resolve().parent.parent / "components" / "browser_store"
_component = components.declare_component("farego_browser_store", path=str(_DIR))


def read_token(nonce="restore"):
    """None while the browser has not answered yet; otherwise the saved token
    (an empty string if nothing was saved)."""
    result = _component(
        mode="get", storage_key=STORAGE_KEY, nonce=nonce, key="fg_store_get", default=None
    )
    if isinstance(result, dict) and result.get("nonce") == nonce:
        return result.get("value") or ""
    return None


def save_token(token):
    _component(mode="set", storage_key=STORAGE_KEY, value=token, key="fg_store_set", default=None)


def clear_token():
    _component(mode="clear", storage_key=STORAGE_KEY, key="fg_store_clear", default=None)