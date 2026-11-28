from lib.db import query, execute

rows = query("SELECT * FROM settings")
print("Before:", rows)

if not any(r["setting_key"] == "fare" for r in rows):
    execute(
        "INSERT INTO settings (setting_key, setting_value) VALUES (%s, %s)",
        ("fare", "200"),
    )

print("After:", query("SELECT * FROM settings"))