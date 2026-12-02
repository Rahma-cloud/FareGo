"""Student: wallet balance and transaction history."""
import streamlit as st

from lib.auth import require_login
from lib.style import date_config, page_header
from lib.wallet import get_balance, student_history_table

page_header("My wallet", "Your balance and every payment you have made.")

user = require_login("student")

st.metric("Balance", f"₦{get_balance(user['user_id']):,.0f}")
st.info(
    "Demo mode: every student account comes with demo credit, because FareGo has not "
    "connected a payment partner yet. Real top-ups by card or bank transfer are planned "
    "through a licensed payment provider."
)
st.button("Top up with a payment partner (coming soon)", disabled=True)

st.markdown("#### My transactions")
rows = student_history_table(user["user_id"])
if rows:
    st.dataframe(rows, hide_index=True, column_config=date_config())
else:
    st.info("No transactions yet. Scan a driver's QR code to pay.")