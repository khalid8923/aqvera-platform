import sqlite3
conn = sqlite3.connect('aqvera.db')
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [row[0] for row in cursor.fetchall()]
print('Tables in aqvera.db:')
for t in tables:
    print(f'  {t}')
print()
# Check assessment_attempts specifically
cursor.execute("PRAGMA table_info(assessment_attempts)")
cols = cursor.fetchall()
print(f'assessment_attempts columns ({len(cols)}):')
for c in cols:
    print(f'  {c}')
conn.close()