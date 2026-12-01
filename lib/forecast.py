from datetime import date

from lib.db import query
from lib.insights import monthly_spending


def monthly_income(user_id):
    drivers = query("SELECT id FROM drivers WHERE user_id = %s", (user_id,))
    if not drivers:
        return []
    return query(
        "SELECT CONCAT(YEAR(created_at), '-', LPAD(MONTH(created_at), 2, '0')) AS month, "
        "COUNT(*) AS rides, SUM(amount) AS income "
        "FROM transactions WHERE payee_driver_id = %s AND type = 'fare' "
        "GROUP BY CONCAT(YEAR(created_at), '-', LPAD(MONTH(created_at), 2, '0')) "
        "ORDER BY month DESC LIMIT 6",
        (drivers[0]["id"],),
    )


def full_months(rows, key):
    """Completed months only, oldest first, as (label, amount)."""
    this_month = date.today().strftime("%Y-%m")
    return [(r["month"], float(r[key])) for r in reversed(rows) if r["month"] != this_month]


def forecast_months(rows, key, n=6):
    past = [a for _, a in full_months(rows, key)]
    if not past:
        return []
    recent = past[-3:]
    base = sum(recent) / len(recent)
    step = (past[-1] - past[0]) / (len(past) - 1) if len(past) > 1 else 0
    limit = 0.2 * base
    step = max(-limit, min(limit, step))
    return [max(0.0, base + step * i) for i in range(1, n + 1)]


def next_month_forecast(rows, key):
    f = forecast_months(rows, key, 1)
    return f[0] if f else None


def month_labels(n=6):
    year, month = date.today().year, date.today().month
    labels = []
    for _ in range(n):
        month += 1
        if month > 12:
            month, year = 1, year + 1
        labels.append(f"{year}-{month:02d}")
    return labels


def describe(rows, key, role, forecasts):
    months = full_months(rows, key)
    word = "earned" if role == "driver" else "spent"
    if not months:
        return (
            "There is no completed month yet, so a forecast is not possible. "
            "Once a full month of rides is recorded, this will fill in."
        )
    last_label, last_amount = months[-1]
    parts = [f"In {last_label} you {word} NGN {last_amount:,.0f}."]
    if len(months) > 1:
        diff = last_amount - months[-2][1]
        if diff > 0:
            parts.append(f"That is NGN {diff:,.0f} more than the month before.")
        elif diff < 0:
            parts.append(f"That is NGN {abs(diff):,.0f} less than the month before.")
        else:
            parts.append("That is the same as the month before.")
        best = max(months, key=lambda m: m[1])
        parts.append(f"Your best month so far was {best[0]} with NGN {best[1]:,.0f}.")
    if forecasts:
        recent = [a for _, a in months][-3:]
        parts.append(
            f"Next month looks like about NGN {forecasts[0]:,.0f}, while your recent months "
            f"ranged from NGN {min(recent):,.0f} to NGN {max(recent):,.0f}."
        )
        parts.append(
            f"Over the next 6 months that adds up to about NGN {sum(forecasts):,.0f}. "
            "These are estimates, not promises."
        )
    return " ".join(parts)