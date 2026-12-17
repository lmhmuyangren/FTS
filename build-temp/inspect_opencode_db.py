import os
import sqlite3
import sys

db = os.path.join(os.environ['USERPROFILE'], '.local', 'share', 'opencode', 'opencode.db')
con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
cur = con.cursor()
tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
print('TABLES', tables)
for t in tables:
    cols = [r[1] for r in cur.execute(f'pragma table_info({t})')]
    n = cur.execute(f'select count(*) from {t}').fetchone()[0]
    print(t, n, cols)
