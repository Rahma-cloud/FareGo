import streamlit as st
from google import genai
from google.genai import types

from lib.auth import require_login
from lib.forecast import monthly_income, next_month_forecast
from lib.insights import monthly_spending

user = require_login()
is_driver = user["role"] == "driver"

st.title("Ask FareGo")

if is_driver:
    rows, key, topic = monthly_income(user["user_id"]), "income", "income"
else:
    rows, key, topic = monthly_spending(user["user_id"]), "spent", "transport spending"

forecast = next_month_forecast(rows, key)
if forecast is None:
    st.info("Not enough complete months yet for a forecast.")
else:
    st.metric(f"Forecast {topic} next month", f"NGN {forecast:,.2f}")

lines = [f"{r['month']}: NGN {float(r[key]):.2f} over {r['rides']} rides" for r in rows]
facts = "\n".join(lines) if lines else "No payments yet."
forecast_text = f"NGN {forecast:.2f}" if forecast is not None else "not available yet"

SYSTEM = (
    f"You are the FareGo assistant for a {user['role']} using FareGo, a shuttle payment app for students in Ilorin."
    "Do not introduce yourself unless asked. Reply to greetings briefly and offer to help. "
    f"Only discuss their {topic} in this app. Amounts are in naira. "
    f"Their monthly history, newest first (the newest month may be unfinished):\n{facts}\n"
    f"Forecast for next month, already calculated: {forecast_text}. "
    "Use this forecast figure and do not calculate a different one. "
    "Say it is an estimate, not a promise. Answer in plain, short sentences "
    "and give simple, practical advice when asked."
)


def plain_answer():
    if forecast is None:
        return "I don't have enough complete months yet to forecast. Check again next month."
    return f"Based on your last full months, about NGN {forecast:,.2f} next month. This is an estimate."


def ask_gemini(question, history):
    cfg = st.secrets["gemini"]
    client = genai.Client(api_key=cfg["api_key"])
    transcript = "".join(f"{m['role']}: {m['text']}\n" for m in history[-6:])
    reply = client.models.generate_content(
        model=cfg["model"],
        contents=f"{transcript}user: {question}",
        config=types.GenerateContentConfig(system_instruction=SYSTEM),
    )
    return reply.text


chat = st.session_state.setdefault(f"chat_{user['user_id']}", [])
for m in chat:
    with st.chat_message(m["role"]):
        st.write(m["text"])

question = st.chat_input("Ask about next month...")
if question:
    with st.chat_message("user"):
        st.write(question)
    try:
        answer = ask_gemini(question, chat)
    except Exception:
        answer = plain_answer()
    with st.chat_message("assistant"):
        st.write(answer)
    chat.append({"role": "user", "text": question})
    chat.append({"role": "assistant", "text": answer})