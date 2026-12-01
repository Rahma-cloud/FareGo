import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

from lib.auth import require_login
from lib.forecast import describe, forecast_months, month_labels, monthly_income
from lib.insights import monthly_spending

user = require_login()
is_driver = user["role"] == "driver"

st.title("Ask FareGo")

if is_driver:
    rows, key, topic = monthly_income(user["user_id"]), "income", "income"
else:
    rows, key, topic = monthly_spending(user["user_id"]), "spent", "transport spending"

forecasts = forecast_months(rows, key, 6)
labels = month_labels(6)
description = describe(rows, key, user["role"], forecasts)

if forecasts:
    st.metric(f"Forecast {topic} next month", f"NGN {forecasts[0]:,.2f}")
    st.bar_chart(pd.DataFrame({"Forecast (NGN)": forecasts}, index=labels))
st.subheader("In plain words")
st.info(description)

history_lines = [f"{r['month']}: NGN {float(r[key]):.2f} over {r['rides']} rides" for r in rows]
facts = "\n".join(history_lines) if history_lines else "No payments yet."
forecast_table = (
    "\n".join(f"{m}: NGN {v:.2f}" for m, v in zip(labels, forecasts))
    if forecasts
    else "Not available yet (no completed month)."
)

SYSTEM = (
    "You are the FareGo assistant. FareGo is a shuttle payment app for students in Ilorin: "
    "students scan a driver's QR code and pay from a wallet, and drivers receive instant payments. "
    f"You are talking to a {user['role']}. "
    "Be friendly and conversational. Introduce yourself briefly when greeted or asked who you are. "
    "You can discuss their money habits, budgeting, saving, planning, how FareGo works, and other "
    "everyday questions too. Give longer answers when the question needs it. "
    f"Their monthly {topic} history, newest first (the newest month may be unfinished):\n{facts}\n"
    f"Forecast for the next 6 months, already calculated:\n{forecast_table}\n"
    "Use these forecast figures when asked about the future and never invent different ones. "
    "For other periods, such as 3 months, add up the figures above. "
    "If asked beyond 6 months, say the estimate gets less reliable and give a rough extension of the same trend. "
    "Always say forecasts are estimates, not promises. "
    "Never make up payments or figures about the user that are not listed above. "
    "If there is no data, say so plainly. Do not give legal or investment advice."
)


def ask_gemini(question, chat_history):
    cfg = st.secrets["gemini"]
    client = genai.Client(api_key=cfg["api_key"])
    transcript = "".join(f"{m['role']}: {m['text']}\n" for m in chat_history[-10:])
    reply = client.models.generate_content(
        model=cfg["model"],
        contents=f"{transcript}user: {question}",
        config=types.GenerateContentConfig(system_instruction=SYSTEM),
    )
    return reply.text


chat = st.session_state.setdefault(f"chat_{user['user_id']}", [])
if not chat:
    if is_driver:
        intro = (
            "Hi! I'm the FareGo assistant. I can forecast your income for the coming months, "
            "explain how your earnings are changing, and help you plan. What would you like to know?"
        )
    else:
        intro = (
            "Hi! I'm the FareGo assistant. I can forecast your transport spending, "
            "explain your habits, and suggest ways to budget. What would you like to know?"
        )
    chat.append({"role": "assistant", "text": intro})

for m in chat:
    with st.chat_message(m["role"]):
        st.write(m["text"])

question = st.chat_input("Ask me anything about your rides...")
if question:
    with st.chat_message("user"):
        st.write(question)
    reason = None
    try:
        answer = ask_gemini(question, chat)
    except Exception as e:
        answer = description
        reason = f"{type(e).__name__}: {str(e)[:150]}"
    with st.chat_message("assistant"):
        st.write(answer)
        if reason:
            st.caption(f"The AI could not answer just now ({reason}), so this is the standard summary.")
    chat.append({"role": "user", "text": question})
    chat.append({"role": "assistant", "text": answer})