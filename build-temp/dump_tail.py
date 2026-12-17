import os
import sqlite3
import json
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

db = os.path.join(os.environ['USERPROFILE'], '.local', 'share', 'opencode', 'opencode.db')
con = sqlite3.connect('file:' + db + '?mode=ro', uri=True)
cur = con.cursor()
sid = 'ses_d8b4d89a3ffeHycWT4FNHNe7wu'
print('session_part cols', [r[1] for r in cur.execute('pragma table_info(session_part)')])
print('part cols', [r[1] for r in cur.execute('pragma table_info(part)')])
print('counts part', cur.execute('select count(*) from part').fetchone(), 'session_part', cur.execute('select count(*) from session_part').fetchone())
print('sample part', str(cur.execute('select * from part limit 2').fetchall())[:600])
rows = list(cur.execute("select id, seq, data from session_message where session_id=? and seq >= 13140 order by seq", (sid,)))
print('msgs', len(rows))
# print first few and last few data keys
for mid, seq, data in rows[:6] + rows[-8:]:
    d = json.loads(data)
    print(seq, d.get('type'), str(d)[:260])
# look for files written via the opencode tool output dir? Just dump 'files' info from parts
r = list(cur.execute("select message_id, seq, type, substr(data,1,300) from session_part where session_id=? and seq > 13140 order by seq desc limit 30", (sid,)))
print('sp', len(r))
for x in r[:10]:
    print(x)
