import os
import sqlite3

db = os.path.join(os.environ['USERPROFILE'], '.local', 'share', 'opencode', 'opencode.db')
con = sqlite3.connect('file:' + db + '?mode=ro', uri=True)
cur = con.cursor()
sid = 'ses_d8b4d89a3ffeHycWT4FNHNe7wu'
lines = []
lines.append(str(list(cur.execute('select type, count(*) from session_message where session_id=? group by type', (sid,)))))
r = cur.execute("select seq, substr(data,1,900) from session_message where session_id=? and type not in ('assistant') order by seq desc limit 12", (sid,)).fetchall()
for seq, data in r:
    lines.append(f'--- seq {seq} ---\n{data}')
open(r'rts-game/build-temp/v2_probe.txt', 'w', encoding='utf-8').write('\n\n'.join(lines))
