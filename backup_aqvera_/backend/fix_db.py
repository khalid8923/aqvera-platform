import sqlite3
conn = sqlite3.connect('aqvera.db')
cursor = conn.cursor()
cursor.execute("PRAGMA table_info(assessment_attempts)")
columns = [row[1] for row in cursor.fetchall()]
print('assessment_attempts columns:', columns)
if 'submission_count' not in columns:
    cursor.execute("ALTER TABLE assessment_attempts ADD COLUMN submission_count INTEGER NOT NULL DEFAULT 0")
    print('Added submission_count column')
if 'last_submitted_at' not in columns:
    cursor.execute("ALTER TABLE assessment_attempts ADD COLUMN last_submitted_at DATETIME")
    print('Added last_submitted_at column')
conn.commit()
conn.close()
print('Done')