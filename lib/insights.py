from lib.db import query


def weekly_spending(student_id):
    """One row per week (Monday start date), newest first."""
    return query(
        "SELECT DATE_SUB(DATE(created_at), INTERVAL WEEKDAY(created_at) DAY) AS week_start, "
        "COUNT(*) AS rides, SUM(amount) AS spent "
        "FROM transactions WHERE payer_user_id = %s AND type = 'fare' "
        "GROUP BY DATE_SUB(DATE(created_at), INTERVAL WEEKDAY(created_at) DAY) "
        "ORDER BY week_start DESC LIMIT 8",
        (student_id,),
    )


def monthly_spending(student_id):
    """One row per month, labelled like 2026-11, newest first."""
    return query(
        "SELECT CONCAT(YEAR(created_at), '-', LPAD(MONTH(created_at), 2, '0')) AS month, COUNT(*) AS rides, SUM(amount) AS spent "
        "FROM transactions WHERE payer_user_id = %s AND type = 'fare' "
        "GROUP BY CONCAT(YEAR(created_at), '-', LPAD(MONTH(created_at), 2, '0')) ORDER BY month DESC LIMIT 6",
        (student_id,),
    )


def weekly_income(driver_id):
    """One row per week (Monday start date), newest first."""
    return query(
        "SELECT DATE_SUB(DATE(created_at), INTERVAL WEEKDAY(created_at) DAY) AS week_start, "
        "COUNT(*) AS rides, SUM(amount) AS income "
        "FROM transactions WHERE payee_driver_id = %s AND type = 'fare' "
        "GROUP BY DATE_SUB(DATE(created_at), INTERVAL WEEKDAY(created_at) DAY) "
        "ORDER BY week_start DESC LIMIT 8",
        (driver_id,),
    )


_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def busiest_weekdays(student_id, limit=2):
    """Day names the student rides most, over the last 8 weeks (most rides first)."""
    rows = query(
        "SELECT WEEKDAY(created_at) AS wd, COUNT(*) AS n FROM transactions "
        "WHERE payer_user_id = %s AND type = 'fare' "
        "AND created_at >= DATE_SUB(NOW(), INTERVAL 8 WEEK) "
        "GROUP BY WEEKDAY(created_at) ORDER BY n DESC, wd LIMIT %s",
        (student_id, limit),
    )
    return [_DAYS[r["wd"]] for r in rows]


def busiest_hour(driver_id):
    """Hour of day (0-23) when this driver gets the most payments, last 8 weeks."""
    rows = query(
        "SELECT HOUR(created_at) AS h, COUNT(*) AS n FROM transactions "
        "WHERE payee_driver_id = %s AND type = 'fare' "
        "AND created_at >= DATE_SUB(NOW(), INTERVAL 8 WEEK) "
        "GROUP BY HOUR(created_at) ORDER BY n DESC, h LIMIT 1",
        (driver_id,),
    )
    return rows[0]["h"] if rows else None


def recent_riders(driver_id, limit=3):
    """Latest payments to this driver: payer name, amount, time, newest first."""
    return query(
        "SELECT u.full_name, t.amount, t.created_at FROM transactions t "
        "JOIN users u ON u.id = t.payer_user_id "
        "WHERE t.payee_driver_id = %s AND t.type = 'fare' "
        "ORDER BY t.id DESC LIMIT %s",
        (driver_id, limit),
    )
