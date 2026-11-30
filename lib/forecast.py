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


def next_month_forecast(rows, key):
    this_month = date.today().strftime("%Y-%m")
    past = [float(r[key]) for r in rows if r["month"] != this_month][:3]
    if not past:
        return None
    return sum(past) / len(past)