"""Spoken 'payment received' alerts for drivers.

Free and simple: tries Google's text-to-speech (gTTS, Nigerian English accent).
If that is not available, it falls back to a two-tone chime made in Python.
"""
import io
import math
import struct
import wave

import streamlit as st


def _chime_wav():
    rate = 22050
    frames = bytearray()
    for freq, seconds in ((880, 0.16), (1175, 0.30)):
        n = int(rate * seconds)
        for i in range(n):
            fade = min(1.0, i / (rate * 0.01), (n - i) / (rate * 0.05))
            frames += struct.pack("<h", int(32767 * 0.5 * fade * math.sin(2 * math.pi * freq * i / rate)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return buf.getvalue()


def _speech_mp3(text):
    try:
        from gtts import gTTS
    except ImportError:
        return None
    for options in ({"lang": "en", "tld": "com.ng"}, {"lang": "en"}):
        try:
            buf = io.BytesIO()
            gTTS(text=text, **options).write_to_fp(buf)
            if buf.getvalue():
                return buf.getvalue()
        except Exception:
            continue
    return None


@st.cache_data(show_spinner=False, max_entries=100)
def announce_audio(text):
    """Returns (audio bytes, mime type) for st.audio."""
    mp3 = _speech_mp3(text)
    if mp3:
        return mp3, "audio/mpeg"
    return _chime_wav(), "audio/wav"


def payment_sent_message(amount, driver_name):
    first = (driver_name or "").split()[0] if driver_name else "the driver"
    return f"Payment sent. {int(round(float(amount)))} naira to {first}."


def payment_message(amount, payer_name):
    first = (payer_name or "").split()[0] if payer_name else "a student"
    return f"Payment received. {int(round(float(amount)))} naira from {first}."