"""Insights: weekly / monthly spending for students, weekly income for drivers."""
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from lib.auth import require_login
from lib.db import query
from lib.insights import (
    busiest_hour,
    busiest_weekdays,
    monthly_spending,
    recent_riders,
    weekly_income,
    weekly_spending,
)
from lib.insights_ui import (
    bar_chart,
    driver_summary_text,
    earn_card,
    inject_css,
    riders_list,
    student_summary,
    total_card,
    words_card,
)
from lib.style import page_header
from lib.wallet import driver_summary

page_header("Insights", "See where your money goes.", "📊")
user = require_login()
inject_css()


def weekly_points(rows, value):
    """Rows come newest-first. Returns ([(label, value)] oldest-first, rides list),
    always ending with the current week (0 if there were no rides yet)."""
    monday = date.today() - timedelta(days=date.today().weekday())
    by_week = {pd.to_datetime(r["week_start"]).date(): r for r in rows}
    if monday not in by_week:
        by_week[monday] = {"week_start": monday, "rides": 0, value: 0}
    weeks = sorted(by_week)[-7:]
    pts = [(w.strftime("%b %d"), float(by_week[w][value])) for w in weeks]
    return pts, [int(by_week[w]["rides"]) for w in weeks]


if user["role"] == "student":
    view = st.segmented_control("View", ["Weekly", "Monthly"], default="Weekly", label_visibility="collapsed") \
        if hasattr(st, "segmented_control") else st.radio("View", ["Weekly", "Monthly"], horizontal=True, label_visibility="collapsed")
    view = view or "Weekly"
    weekly = weekly_spending(user["id"])
    if not weekly:
        st.info("No rides yet. Pay your first shuttle fare and your insights will show up here.")
        st.stop()

    if view == "Weekly":
        pts, rides = weekly_points(weekly, "spent")
        this, prev = pts[-1][1], (pts[-2][1] if len(pts) > 1 else None)
        # FORECAST (Person C): pass the predicted spend as next_value= to show the hatched "Next" bar
        chart = bar_chart(pts)
        st.markdown(total_card(this, f"this week · {rides[-1]} rides", chart), unsafe_allow_html=True)
        st.markdown(
            words_card(student_summary(this, prev, rides[-1], busiest_weekdays(user["id"]))),
            unsafe_allow_html=True,
        )
    else:
        rows = list(reversed(monthly_spending(user["id"])))
        pts = [(pd.to_datetime(r["month"] + "-01").strftime("%b"), float(r["spent"])) for r in rows]
        this, prev = pts[-1][1], (pts[-2][1] if len(pts) > 1 else None)
        st.markdown(
            total_card(this, f"in {pts[-1][0]} · {int(rows[-1]['rides'])} rides", bar_chart(pts)),
            unsafe_allow_html=True,
        )
        st.markdown(
            words_card(student_summary(this, prev, rows[-1]["rides"], [], unit="month"), "Your month in plain words"),
            unsafe_allow_html=True,
        )
else:
    driver_id = user["driver_id"]
    today = driver_summary(driver_id)
    riders = recent_riders(driver_id, 3)
    last = riders[0]["created_at"] if riders else None
    last_txt = last.strftime("%I:%M %p").lstrip("0").lower() if isinstance(last, datetime) and last.date() == date.today() else ""
    st.markdown(earn_card(today["earned"], today["payments"], last_txt), unsafe_allow_html=True)

    income = weekly_income(driver_id)
    if not income:
        st.info("No payments received yet.")
        st.stop()
    pts, rides = weekly_points(income, "income")
    this, prev = pts[-1][1], (pts[-2][1] if len(pts) > 1 else None)
    # FORECAST (Person C): pass the predicted income as next_value= to show the hatched "Next" bar
    st.markdown(total_card(this, f"this week · {rides[-1]} rides", bar_chart(pts)), unsafe_allow_html=True)
    st.markdown(words_card(driver_summary_text(this, prev, busiest_hour(driver_id))), unsafe_allow_html=True)

    st.markdown("#### Recent riders")
    if riders:
        st.markdown(
            riders_list([
                (r["full_name"], r["created_at"].strftime("%I:%M %p").lstrip("0").lower(), r["amount"])
                for r in riders
            ]),
            unsafe_allow_html=True,
        )
