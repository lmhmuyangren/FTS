import os
import sqlite3
import json
import datetime

db = os.path.join(os.environ['USERPROFILE'], '.local', 'share', 'opencode', 'opencode.db')
con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
cur = con.cursor()
sid = 'ses_d8b4d89a3ffeHycWT4FNHNe7wu'
rows = list(cur.execute('select id, type, seq, time_created, data from session_message where session_id=? order by seq', (sid,)))
print('total', len(rows))

def ts(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%m-%d %H:%M')

out = []
for mid, typ, seq, t, data in rows:
    d = json.loads(data)
    if typ == 'user':
        text = d.get('text') or ''
        if not text:
            # maybe content parts
            continue
        out.append(f'=== [{ts(t)} seq{seq}] USER ===\n{text[:1500]}')
    elif typ == 'assistant':
        if d.get('finish') != 'stop':
            continue
        parts = list(cur.execute("select data from session_part where message_id=? and type='text' order by ordinal", (mid,)))
        texts = []
        for (pdata,) in parts:
            p = json.loads(pdata)
            if p.get('text'):
                texts.append(p['text'])
        if texts:
            out.append(f'--- [{ts(t)} seq{seq}] ASSISTANT ---\n' + '\n'.join(texts)[:1200])
with open(r'rts-game/build-temp/session_recent.txt', 'w', encoding='utf-8') as f:
    f.write('\n\n'.join(out[-140:]))
print('entries', len(out))
