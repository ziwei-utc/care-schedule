from flask import Flask, request, jsonify, send_from_directory, Response
import os, hmac, csv, io
import psycopg
app = Flask(__name__)
KEY = os.environ.get('ACCESS_CODE', '')
URL = os.environ.get('DATABASE_URL', '')

def connect():
    return psycopg.connect(URL, connect_timeout=10)

def initialize(db):
    db.execute('SELECT pg_advisory_xact_lock(42140018)')
    db.execute('CREATE TABLE IF NOT EXISTS slots (r INTEGER NOT NULL, c INTEGER NOT NULL, name TEXT NOT NULL, version INTEGER NOT NULL, PRIMARY KEY(r,c))')
    db.commit()

@app.get('/')
def index():
    return send_from_directory(app.root_path, 'index.html')

@app.get('/health')
def health():
    return 'OK'

@app.before_request
def authorize():
    if not request.path.startswith('/api/'): return None
    if not KEY or not URL: return jsonify(error='Server configuration incomplete'), 503
    if not hmac.compare_digest(request.headers.get('X-Access-Code','').encode(), KEY.encode()):
        return jsonify(error='Invalid access code'), 403

@app.errorhandler(psycopg.Error)
def database_error(exc):
    app.logger.error('Database operation failed: %s', type(exc).__name__)
    return jsonify(error='Database temporarily unavailable. Please retry.'), 503

@app.route('/api/slots', methods=['GET','POST'])
def slots():
    with connect() as db:
        initialize(db)
        if request.method == 'GET':
            return jsonify([dict(r=r,c=c,name=n,version=v) for r,c,n,v in db.execute('SELECT r,c,name,version FROM slots ORDER BY r,c')])
        p=request.get_json(silent=True)
        if not isinstance(p,dict): return jsonify(error='Invalid entry'),400
        r,c,n,v=[p.get(k) for k in ('r','c','name','version')]
        if type(r)!=int or type(c)!=int or not 0<=r<8 or not 0<=c<5 or not isinstance(n,str) or len(n)>200 or type(v)!=int or not 0<=v<2147483647:
            return jsonify(error='Invalid entry'),400
        if v==0:
            result=db.execute('INSERT INTO slots (r,c,name,version) VALUES (%s,%s,%s,1) ON CONFLICT DO NOTHING RETURNING version',(r,c,n.strip())).fetchone()
        else:
            result=db.execute('UPDATE slots SET name=%s,version=version+1 WHERE r=%s AND c=%s AND version=%s RETURNING version',(n.strip(),r,c,v)).fetchone()
        if result is None: return jsonify(error='Another member changed this slot. Refresh and retry.'),409
        return jsonify(ok=True,version=result[0])

@app.get('/api/export')
def export():
    with connect() as db:
        initialize(db)
        entries={(r,c):n for r,c,n in db.execute('SELECT r,c,name FROM slots')}
    out=io.StringIO(); writer=csv.writer(out)
    writer.writerow(['Service','Dec 14','Dec 15','Dec 16','Dec 17','Dec 18'])
    labels=['陪伴 8:00–12:00','陪伴 12:00–5:00','陪伴 5:00–9:00','陪伴 9:00以后','午餐 Lunch','晚餐 Dinner','送 Grace 去 Baylor School','接 Grace 回家']
    def safe(s): return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
    for r,label in enumerate(labels): writer.writerow([label]+[safe(entries.get((r,c),'')) for c in range(5)])
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=care-schedule.csv','Cache-Control':'no-store'})

@app.after_request
def no_cache(response):
    if request.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
    return response

if __name__=='__main__': app.run(host='127.0.0.1',port=8000)
