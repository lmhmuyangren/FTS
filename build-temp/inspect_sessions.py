import os
import sqlite3
import json
import datetime

db = os.path.join(os.environ['USERPROFILE'], '.local', 'share', 'opencode', 'opencode.db')
con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
cur = con.cursor()

def ts(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime('%m-%d %H:%M')
    except Exception:
        return str(ms)

print('=== session_v2 ===')
for r in cur.execute('select id, parent_id, title, directory, time_created, time_updated from session_v2 order by time_updated desc'):
    print(ts(r[4]), ts(r[5]), r[0], 'parent=' + str(r[1])[:12], (r[2] or '')[:70], '|', r[3])
print('=== session ===')
for r in cur.execute('select id, parent_id, title, directory, time_created, time_updated from session order by time_updated desc limit 30'):
    print(ts(r[4]), ts(r[5]), r[0], 'parent=' + str(r[1])[:12], (r[2] or '')[:70], '|', r[3])
