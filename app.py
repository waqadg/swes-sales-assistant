"""Local/hosted web interface using only Python standard library."""
import base64
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from swes.engine import Engine,REGISTRY
from swes import tools
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def reply(self,code,data,kind="application/json; charset=utf-8"):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(data)
    def auth(self):
        password=os.getenv("SWES_PASSWORD","")
        if not password: return True
        expected="Basic "+base64.b64encode(("swes:"+password).encode()).decode()
        if hmac.compare_digest(self.headers.get("Authorization",""),expected): return True
        self.send_response(401); self.send_header("WWW-Authenticate",'Basic realm="SWES"'); self.end_headers(); return False
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/health": self.reply(200,{"status":"ok"}); return
        if not self.auth(): return
        static={"/":("index.html","text/html; charset=utf-8"),"/style.css":("style.css","text/css"),"/app.js":("app.js","application/javascript"),"/logo.jpeg":("logo.jpeg","image/jpeg")}
        if path in static:
            filename,kind=static[path]
            asset=ROOT/"web"/filename
            data=base64.b64decode((ROOT/"web"/"logo.b64").read_text()) if filename=="logo.jpeg" and not asset.exists() else asset.read_bytes()
            self.reply(200,data,kind)
        elif path=="/api/clients": self.reply(200,tools.clients())
        elif path=="/api/settings": self.reply(200,{"llm":bool(os.getenv("OPENAI_API_KEY")),"search":bool(os.getenv("BRAVE_API_KEY")),"password":bool(os.getenv("SWES_PASSWORD")),"tools":[t.schema() for t in REGISTRY.values()]})
        elif path=="/api/history":
            with tools.db() as c: rows=c.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 30").fetchall()
            self.reply(200,[{**dict(row),"result":json.loads(row["result"])} for row in rows])
        else: self.reply(404,{"error":"Not found"})
    def do_POST(self):
        if not self.auth(): return
        if self.headers.get("Content-Type","").split(";")[0]!="application/json":
            self.reply(415,{"error":"JSON required"}); return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<1_000_000: raise ValueError("Invalid payload size")
            p=json.loads(self.rfile.read(size))
            if not isinstance(p,dict): raise ValueError("Object required")
            path=urlparse(self.path).path
            if path=="/api/run":
                mode=p.get("mode","local")
                if mode not in ("local","demo","live"): raise ValueError("Invalid mode")
                if mode=="live" and os.getenv("SWES_PUBLIC_DEMO")=="1": raise ValueError("Live APIs disabled on public demo")
                request=str(p.get("request",""))[:3000]
                result=Engine().run(request,mode,p.get("action"))
                with tools.db() as c: c.execute("INSERT INTO runs(created,request,result) VALUES(?,?,?)",(tools.now(),request,json.dumps(result)))
                self.reply(200,result)
            elif path=="/api/clients": self.reply(200,tools.save_client(**p))
            elif path=="/api/import": self.reply(200,tools.import_csv(p["csv"]))
            else: self.reply(404,{"error":"Not found"})
        except (ValueError,TypeError,KeyError) as exc: self.reply(400,{"error":str(exc)[:300]})
        except Exception: self.reply(500,{"error":"Request could not be completed"})
def main():
    host=os.getenv("HOST","127.0.0.1"); port=int(os.getenv("PORT","8000"))
    if host not in ("127.0.0.1","localhost","::1") and not os.getenv("SWES_PASSWORD"):
        raise SystemExit("Set SWES_PASSWORD before hosting outside localhost.")
    print(f"SWES Sales Assistant: http://{host}:{port}",flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
if __name__=="__main__": main()
