from flask import Flask, request, jsonify, send_from_directory, Response, g
import os, hmac, csv, io, secrets, hashlib, re
import psycopg
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=8192
URL=os.environ.get('DATABASE_URL',''); ADMIN=os.environ.get('ADMIN_PASSWORD','')
def same(a,b): return bool(b) and hmac.compare_digest(a.encode(),b.encode())
def connect(): return psycopg.connect(URL,connect_timeout=10)
def initialize(db):
    db.execute('SELECT pg_advisory_xact_lock(42140018)')
    db.execute('CREATE TABLE IF NOT EXISTS slots (r INTEGER NOT NULL,c INTEGER NOT NULL,name TEXT NOT NULL,version INTEGER NOT NULL,PRIMARY KEY(r,c))')
    db.execute('CREATE TABLE IF NOT EXISTS registrations (id BIGSERIAL PRIMARY KEY,r INTEGER NOT NULL CHECK(r BETWEEN 0 AND 7),c INTEGER NOT NULL CHECK(c BETWEEN 0 AND 4),name TEXT NOT NULL,owner TEXT,version INTEGER NOT NULL DEFAULT 1,legacy BOOLEAN NOT NULL DEFAULT FALSE)')
    db.execute('CREATE UNIQUE INDEX IF NOT EXISTS registrations_legacy ON registrations(r,c) WHERE legacy')
    db.execute('CREATE TABLE IF NOT EXISTS care_migrations (name TEXT PRIMARY KEY)')
    if db.execute("INSERT INTO care_migrations VALUES ('v2') ON CONFLICT DO NOTHING RETURNING name").fetchone():
        db.execute("INSERT INTO registrations(r,c,name,legacy) SELECT r,c,name,TRUE FROM slots WHERE btrim(name)<>'' ON CONFLICT DO NOTHING")
    db.commit()
@app.get('/')
def index(): return send_from_directory(app.root_path,'index.html')
@app.get('/robots.txt')
def robots(): return Response('User-agent: *\nDisallow: /\n',mimetype='text/plain')
@app.get('/health')
def health(): return 'OK'
@app.before_request
def authorize():
    if not request.path.startswith('/api/'): return
    if not URL: return jsonify(error='Server configuration incomplete'),503
    token=request.cookies.get('care_owner','')
    if not re.fullmatch(r'[0-9a-f]{64}',token):
        token=secrets.token_hex(32); g.new_token=token
    g.owner=hashlib.sha256(token.encode()).hexdigest()
    g.admin=same(request.headers.get('X-Admin-Password',''),ADMIN)
@app.after_request
def headers(response):
    response.headers['X-Robots-Tag']='noindex, nofollow'
    if request.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
        if getattr(g,'new_token',None): response.set_cookie('care_owner',g.new_token,max_age=31536000,httponly=True,secure=True,samesite='Strict',path='/')
    return response
@app.errorhandler(psycopg.Error)
def database_error(exc):
    app.logger.error('Database operation failed: %s',type(exc).__name__)
    return jsonify(error='Database temporarily unavailable'),503
@app.get('/api/session')
def session_status(): return jsonify(admin=g.admin)
@app.route('/api/slots',methods=['GET','POST'])
def slots():
    with connect() as db:
        initialize(db)
        if request.method=='GET':
            return jsonify([dict(id=i,r=r,c=c,name=n,version=v,editable=g.admin or o==g.owner) for i,r,c,n,o,v in db.execute('SELECT id,r,c,name,owner,version FROM registrations ORDER BY id')])
        p=request.get_json(silent=True)
        if not isinstance(p,dict): return jsonify(error='Invalid entry'),400
        action=p.get('action'); n=p.get('name','')
        if action in ('add','edit') and (not isinstance(n,str) or not n.strip() or len(n)>200): return jsonify(error='Invalid name'),400
        if action=='add':
            r,c=p.get('r'),p.get('c')
            if type(r)!=int or type(c)!=int or not 0<=r<8 or not 0<=c<5: return jsonify(error='Invalid slot'),400
            db.execute('INSERT INTO registrations(r,c,name,owner) VALUES (%s,%s,%s,%s)',(r,c,n.strip(),g.owner)); return jsonify(ok=True)
        i,v=p.get('id'),p.get('version')
        if action not in ('edit','delete') or type(i)!=int or type(v)!=int: return jsonify(error='Invalid action'),400
        row=db.execute('SELECT owner,version FROM registrations WHERE id=%s FOR UPDATE',(i,)).fetchone()
        if not row: return jsonify(error='Registration not found'),404
        if not g.admin and row[0]!=g.owner: return jsonify(error='Only the original browser or administrator can change this registration'),403
        if row[1]!=v: return jsonify(error='Registration changed; refresh and retry'),409
        if action=='delete': db.execute('DELETE FROM registrations WHERE id=%s',(i,))
        else: db.execute('UPDATE registrations SET name=%s,version=version+1 WHERE id=%s',(n.strip(),i))
        return jsonify(ok=True)
@app.get('/api/export')
def export():
    if not g.admin: return jsonify(error='Administrator required'),403
    with connect() as db:
        initialize(db); entries={}
        for r,c,n in db.execute('SELECT r,c,name FROM registrations ORDER BY id'): entries.setdefault((r,c),[]).append(n)
    out=io.StringIO(); w=csv.writer(out); w.writerow(['Service','Dec 14','Dec 15','Dec 16','Dec 17','Dec 18'])
    labels=['陪伴 8:00–12:00','陪伴 12:00–5:00','陪伴 5:00–9:00','陪伴 9:00以后','午餐 Lunch','晚餐 Dinner','送 Grace 去 Baylor School','接 Grace 回家']
    def safe(s): return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
    for r,label in enumerate(labels): w.writerow([label]+[safe(', '.join(entries.get((r,c),[]))) for c in range(5)])
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=care-schedule.csv'})
