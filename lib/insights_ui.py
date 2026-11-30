"""Look of the Insights page: total card, bar chart, plain-words card, rider list.
Pure functions that return HTML, so they can be tested without a database.
Every piece of text that comes from a user is escaped."""
import html

import streamlit as st

_CSS = """
<style>
.fgi-total { background:#FFFFFF; border:1px solid #D5E6DC; border-radius:18px; padding:18px 20px 14px 20px; margin:0.4rem 0 1rem 0; }
.fgi-total-top { display:flex; justify-content:space-between; align-items:baseline; gap:12px; flex-wrap:wrap; }
.fgi-total-top b { font-size:2.2rem; color:#1B2A24; line-height:1.1; }
.fgi-total-top span { color:#46594F; }
.fgi-bars { display:flex; align-items:flex-end; gap:8px; height:190px; margin-top:12px; }
.fgi-col { flex:1; min-width:0; display:flex; flex-direction:column; justify-content:flex-end; align-items:center; height:100%; }
.fgi-val { font-size:0.74rem; color:#1B2A24; margin-bottom:4px; white-space:nowrap; }
.fgi-bar { width:100%; background:#8DB5A0; border-radius:8px 8px 4px 4px; min-height:4px; }
.fgi-bar.now { background:#2F6B4A; }
.fgi-bar.next { background:repeating-linear-gradient(135deg,#F4B400 0 7px,#FFF3C4 7px 14px); border:2px dashed #1B2A24; }
.fgi-lab { font-size:0.74rem; color:#46594F; margin-top:6px; white-space:nowrap; }
.fgi-words { background:#E3F0E8; border-radius:16px; padding:16px 20px; margin:0 0 1rem 0; }
.fgi-words h5 { margin:0 0 8px 0; letter-spacing:0.08em; font-size:0.8rem; color:#0B6E4F; text-transform:uppercase; }
.fgi-words p { margin:0; font-size:1.05rem; line-height:1.55; color:#1B2A24; }
.fgi-earn { background:#2F6B4A; color:#FFFFFF; border-radius:18px; padding:18px 22px; margin:0.4rem 0 1rem 0;
            display:flex; justify-content:space-between; align-items:flex-end; gap:12px; flex-wrap:wrap; }
.fgi-earn small { display:block; color:#E3F3EA; font-size:1rem; }
.fgi-earn b { font-size:2.8rem; line-height:1.15; }
.fgi-earn-r { text-align:right; color:#E3F3EA; }
.fgi-riders { background:#FFFFFF; border:1px solid #D5E6DC; border-radius:16px; overflow:hidden; margin-bottom:1rem; }
.fgi-rider { display:flex; justify-content:space-between; align-items:center; padding:12px 18px; border-top:1px solid #E6EFE9; }
.fgi-rider:first-child { border-top:none; }
.fgi-rider b { color:#1B2A24; display:block; }
.fgi-rider small { color:#46594F; }
.fgi-rider .amt { color:#0B6E4F; font-weight:800; font-size:1.1rem; }
</style>
"""


def inject_css():
    st.markdown(_CSS, unsafe_allow_html=True)


def naira(x):
    return f"₦{float(x):,.0f}"


def bar_chart(points, next_value=None):
    """points = [(label, value), ...] oldest first; the last one is highlighted.
    next_value: pass a forecast number to add the hatched 'Next' bar
    (the forecast feature calls this; leave it None and no Next bar shows)."""
    esc = html.escape
    items = [(str(l), float(v), "now" if i == len(points) - 1 else "") for i, (l, v) in enumerate(points)]
    if next_value is not None:
        items.append(("Next", float(next_value), "next"))
    top = max([v for _, v, _ in items] + [1.0])
    cols = "".join(
        f'<div class="fgi-col"><div class="fgi-val">{naira(v)}</div>'
        f'<div class="fgi-bar {cls}" style="height:{max(v / top * 150, 4):.0f}px"></div>'
        f'<div class="fgi-lab">{esc(l)}</div></div>'
        for l, v, cls in items
    )
    return f'<div class="fgi-bars">{cols}</div>'


def total_card(total, caption, chart_html):
    return (
        f'<div class="fgi-total"><div class="fgi-total-top"><b>{naira(total)}</b>'
        f"<span>{html.escape(caption)}</span></div>{chart_html}</div>"
    )


def words_card(text, title="Your week in plain words"):
    return f'<div class="fgi-words"><h5>✦ {html.escape(title)}</h5><p>{html.escape(text)}</p></div>'


def earn_card(total, rides, last_time):
    last = f"Last: {html.escape(last_time)}" if last_time else "No rides yet"
    return (
        f'<div class="fgi-earn"><div><small>Earned today</small><b>{naira(total)}</b></div>'
        f'<div class="fgi-earn-r">{int(rides)} rides<br>{last}</div></div>'
    )


def riders_list(rows):
    """rows = [(name, receipt_or_time_text, amount), ...]"""
    esc = html.escape
    body = "".join(
        f'<div class="fgi-rider"><div><b>{esc(n)}</b><small>{esc(s)}</small></div>'
        f'<span class="amt">+{naira(a)}</span></div>'
        for n, s, a in rows
    )
    return f'<div class="fgi-riders">{body}</div>'


def _signed(diff):
    return f"{naira(abs(diff))} {'more' if diff >= 0 else 'less'}"


def student_summary(this_week, prev_week, rides, busiest, unit="week"):
    text = f"You spent {naira(this_week)} on {int(rides)} ride{'s' if rides != 1 else ''}"
    if prev_week is not None:
        d = this_week - prev_week
        text += f", {_signed(d)} than last {unit}." if d else f", the same as last {unit}."
    else:
        text += f" this {unit}."
    if busiest:
        text += f" {' and '.join(busiest)} are your busiest days."
    return text


def _hour(h):
    return f"{(h % 12) or 12} {'am' if h < 12 else 'pm'}"


def driver_summary_text(this_week, prev_week, peak_hour):
    text = f"You earned {naira(this_week)} this week"
    if prev_week is not None:
        d = this_week - prev_week
        text += f", {'up' if d >= 0 else 'down'} {naira(abs(d))} on last week."
    else:
        text += "."
    if peak_hour is not None:
        text += f" Most of your riders pay between {_hour(peak_hour)} and {_hour(peak_hour + 1)}."
    return text
