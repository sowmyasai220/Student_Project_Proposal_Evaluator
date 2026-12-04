import json, sqlite3
from pathlib import Path
DB = Path('instance/reviews.sqlite3')

def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    con.execute('''CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, title TEXT, proposal TEXT, result TEXT, status TEXT, decision TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    con.commit(); return con

def save_review(review_id, title, proposal, result):
    con=connect(); con.execute('INSERT OR REPLACE INTO reviews(id,title,proposal,result,status) VALUES(?,?,?,?,?)', (review_id,title,proposal,json.dumps(result), 'PENDING')); con.commit(); con.close()

def get_review(review_id):
    con=connect(); row=con.execute('SELECT * FROM reviews WHERE id=?',(review_id,)).fetchone(); con.close()
    if not row: return None
    d=dict(row); d['result']=json.loads(d['result']); return d

def set_decision(review_id, decision):
    con=connect(); con.execute('UPDATE reviews SET status=?, decision=? WHERE id=?',(decision.upper(),decision,review_id)); con.commit(); con.close()

def recent_reviews(limit=10):
    con=connect(); rows=con.execute('SELECT id,title,status,created_at FROM reviews ORDER BY created_at DESC LIMIT ?', (limit,)).fetchall(); con.close(); return [dict(r) for r in rows]
