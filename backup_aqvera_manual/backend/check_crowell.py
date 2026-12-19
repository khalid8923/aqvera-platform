import sqlite3
conn = sqlite3.connect('aqvera.db')
cursor = conn.cursor()
cursor.execute("SELECT id, title, source_key, verification_status FROM academic_sources WHERE source_key = 'crowell-mechanics'")
result = cursor.fetchone()
print('Source:', result)
if result:
    source_id = result[0]
    cursor.execute("SELECT page_number, text FROM source_pages WHERE source_id = ? AND text LIKE ?", (source_id, '%sufficiently detailed table%'))
    pages = cursor.fetchall()
    print('Pages with phrase:', pages)
    cursor.execute("SELECT page_number, substr(text, 1, 100) FROM source_pages WHERE source_id = ? ORDER BY page_number LIMIT 10", (source_id,))
    pages = cursor.fetchall()
    print('First 10 pages:')
    for p in pages:
        print('  Page', p[0], ':', p[1])
conn.close()