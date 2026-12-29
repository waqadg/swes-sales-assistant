import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from app import Handler
from swes import tools

class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=patch("swes.tools.DB",Path(self.temp.name)/"web.db");self.db.start()
        self.env=patch.dict("os.environ",{"SWES_PASSWORD":""});self.env.start()
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url="http://127.0.0.1:"+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.env.stop();self.db.stop();self.temp.cleanup()
    def get(self,path):
        with urllib.request.urlopen(self.url+path) as r: return r.read()
    def post(self,path,data):
        req=urllib.request.Request(self.url+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req) as r:return json.load(r)
    def test_static_assets(self):
        for path in ("/","/style.css","/app.js","/logo.jpeg","/health"):
            self.assertTrue(self.get(path))
    def test_run_http(self):
        r=self.post("/api/run",{"request":"recovery demo","mode":"local"})
        self.assertEqual(r["answer"]["quantity"],2000)
        self.assertEqual(len(json.loads(self.get("/api/history"))),1)
    def test_client_http(self):
        self.post("/api/clients",{"name":"Synthetic test","industry":"Textile"})
        self.assertEqual(json.loads(self.get("/api/clients"))[0]["name"],"Synthetic test")
    def test_profit_http(self):
        r=self.post("/api/run",{"mode":"local","action":{"tool":"profitability","args":{"quantity":500,"purchase_rate":55,"resale_rate":80,"transport":3000}}})
        self.assertEqual(r["answer"]["profit"],9500)
    def test_multi_tool_http(self):
        r=self.post("/api/run",{"mode":"demo","request":"Find and qualify textile clients in Lahore"})
        self.assertEqual(len(r["trace"]),2)
        self.assertIn("qualification",r["answer"])
