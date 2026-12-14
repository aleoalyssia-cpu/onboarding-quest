from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, time, secrets, threading, socket, io, urllib.parse
import qrcode, os, html
ROOT=Path(__file__).resolve().parent
Q=json.loads((ROOT/'questions.json').read_text()); EXPRESS=[0,2,4,7,9,10,12,14]; sessions={}; lock=threading.Lock()
class Handler(BaseHTTPRequestHandler):
 def send(self,data,typ='application/json',status=200):
  if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  u=urllib.parse.urlparse(self.path)
  if u.path=='/':return self.send((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
  if u.path=='/qr':
   b=io.BytesIO();qrcode.make(public_url(self)).save(b,format='PNG');return self.send(b.getvalue(),'image/png')
  if u.path=='/host':return self.send(f'<meta charset=utf-8><meta name=viewport content="width=device-width"><body style="font:24px Arial;text-align:center;background:#14263d;color:white"><h1>ONBOARDING QUEST</h1><p>Scannez pour jouer</p><img width="320" src="/qr"><p>{html.escape(public_url(self))}</p><p>Accessible depuis votre navigateur.</p></body>'.encode(),'text/html; charset=utf-8')
  if u.path=='/api/ranking':
   with lock:
    s=sessions.get(urllib.parse.parse_qs(u.query).get('token',[''])[0]);
    if not s:return self.send({},status=404)
    rows=[dict(name=x['name'],score=x['score'],seconds=x['seconds']) for x in sessions.values() if x['full']==s['full'] and 'seconds' in x];rows.sort(key=lambda x:(-x['score'],x['seconds']))
   return self.send(rows)
  self.send({},status=404)
 def do_POST(self):
  try:
   d=json.loads(self.rfile.read(min(int(self.headers['Content-Length']),16000)))
   with lock:
    if self.path=='/api/start':
     name=str(d['name']).strip()[:40];assert name
     token=secrets.token_urlsafe(24);sessions[token]=dict(name=name,full=bool(d['full']),start=time.monotonic(),idx=0,score=0);return self.send({'token':token})
    if self.path=='/api/answer':
     s=sessions[d['token']];i=d['idx'];route=list(range(len(Q))) if s['full'] else EXPRESS
     if i==s['idx']-1:return self.send({'ok':True})
     assert i==s['idx'] and i<len(route);q=Q[route[i]];a=d['selected'];k=q['kind'];c=q['correct'] if k!='match' else [o.split('|')[1] for o in q['opts']];ok=(a==[c] if k=='choice' else sorted(a)==sorted(c) if k=='multi' else a==c);s['score']+=int(ok);s['idx']+=1
     if s['idx']==len(route):s['seconds']=int(time.monotonic()-s['start'])
     return self.send({'ok':True})
  except Exception:return self.send({'error':'Requête invalide'},status=400)
  self.send({},status=404)
def public_url(handler):
 return os.environ.get('PUBLIC_URL', 'https://'+handler.headers.get('Host','localhost')).rstrip('/')+'/'
if __name__=='__main__':
 ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8765'))),Handler).serve_forever()
