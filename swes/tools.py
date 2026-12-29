"""Business tools; all external endpoints have fixed origin allowlists."""
import ast
import csv
import io
import json
import math
import operator
import os
import re
import sqlite3
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from contextvars import ContextVar
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv("SWES_DB", str(ROOT / "data" / "sales.sqlite3")))
_session_db = ContextVar("swes_session_db", default=None)

@contextmanager
def use_database(path):
    """Isolate an individual hosted UI session without modifying global DB state."""
    token = _session_db.set(Path(path))
    try:
        yield
    finally:
        _session_db.reset(token)

CATEGORIES = {
    "Used oil": ("Industrial residues", "Potentially hazardous"),
    "Chemical waste": ("Industrial residues", "Potentially hazardous"),
    "Contaminated drums": ("Industrial residues", "Potentially hazardous"),
    "Oily sludge": ("Industrial residues", "Potentially hazardous"),
    "Solvent": ("Industrial residues", "Potentially hazardous"),
    "Paint waste": ("Industrial residues", "Potentially hazardous"),
    "Steel": ("Metal scrap", "Unknown — verify contamination"),
    "Cast iron": ("Metal scrap", "Unknown — verify contamination"),
    "Copper": ("Metal scrap", "Unknown — verify contamination"),
    "Aluminium": ("Metal scrap", "Unknown — verify contamination"),
    "Aluminum": ("Metal scrap", "Unknown — verify contamination"),
    "Brass": ("Metal scrap", "Unknown — verify contamination"),
    "Textile waste": ("Industrial waste", "Unknown — verify contamination"),
    "Paper": ("Recyclables", "Unknown — verify contamination"),
    "Cardboard": ("Recyclables", "Unknown — verify contamination"),
    "Plastic": ("Recyclables", "Unknown — verify contamination"),
    "Glass": ("Recyclables", "Unknown — verify contamination"),
    "Rubber": ("Recyclables", "Unknown — verify contamination"),
    "Wood": ("Recyclables", "Unknown — verify contamination"),
    "Battery": ("Electrical waste", "Potentially hazardous"),
    "Batteries": ("Electrical waste", "Potentially hazardous"),
    "Electronic": ("Electrical waste", "Potentially hazardous"),
    "Cable": ("Electrical waste", "Unknown — verify contamination"),
    "Motor": ("Electrical waste", "Unknown — verify contamination"),
    "Transformer": ("Electrical waste", "Potentially hazardous"),
    "Organic": ("Organic waste", "Unknown — verify contamination"),
    "Construction": ("Construction waste", "Unknown — verify contamination"),
    "Healthcare": ("Healthcare waste", "Potentially hazardous"),
}
INDUSTRIES = {"textile": ["Textile waste", "Cardboard", "Plastic", "Used oil"],
              "automotive": ["Steel", "Cast iron", "Aluminium", "Used oil"],
              "manufacturing": ["Steel", "Copper", "Used oil", "Plastic"],
              "chemical": ["Chemical waste", "Contaminated drums", "Oily sludge"],
              "electronics": ["Electronic", "Cable", "Batteries"],
              "food": ["Organic", "Cardboard", "Plastic"],
              "construction": ["Construction", "Steel", "Wood"],
              "healthcare": ["Healthcare", "Plastic", "Cardboard"],
              "pharmaceutical": ["Chemical waste", "Cardboard", "Plastic"]}
def now(): return datetime.now(timezone.utc).isoformat()
def number(v, name="value", minimum=0):
    if isinstance(v, bool): raise ValueError(f"{name} must be a number")
    try: n=float(v)
    except (TypeError, ValueError): raise ValueError(f"{name} must be a number")
    if not math.isfinite(n) or n < minimum or n > 1e12: raise ValueError(f"{name} out of range")
    return n
def calculate(expression):
    if not isinstance(expression,str) or len(expression)>200: raise ValueError("Use a short arithmetic expression")
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:operator.pow}
    def ev(node,depth=0):
        if depth>20: raise ValueError("Expression too complex")
        if isinstance(node,ast.Constant) and type(node.value) in (int,float): val=node.value
        elif isinstance(node,ast.UnaryOp) and type(node.op) in (ast.UAdd,ast.USub): val=ev(node.operand,depth+1)*(1 if isinstance(node.op,ast.UAdd) else -1)
        elif isinstance(node,ast.BinOp) and type(node.op) in ops:
            a,b=ev(node.left,depth+1),ev(node.right,depth+1)
            if isinstance(node.op,ast.Pow) and abs(b)>12: raise ValueError("Exponent too large")
            val=ops[type(node.op)](a,b)
        else: raise ValueError("Only arithmetic is permitted")
        if isinstance(val,complex) or not math.isfinite(val) or abs(val)>1e15: raise ValueError("Result out of range")
        return val
    return {"expression":expression,"result":ev(ast.parse(expression,mode="eval").body)}
def convert(quantity, source_unit, target_unit):
    units={"kg":1,"tonne":1000,"t":1000,"g":0.001}
    if source_unit not in units or target_unit not in units: raise ValueError("Use kg, g, t or tonne")
    return {"quantity":number(quantity)*units[source_unit]/units[target_unit],"unit":target_unit}
def classify(material="", industry=""):
    found=[]
    for name,(group,hazard) in CATEGORIES.items():
        if re.search(r"\b"+re.escape(name.lower())+r"s?\b",material.lower()):
            found.append({"material":name,"category":group,"hazard_status":hazard,"evidence":"User-described material; not independently verified"})
    if not found and industry:
        for ind, names in INDUSTRIES.items():
            if ind in industry.lower():
                found=[{"material":n,"category":CATEGORIES[n][0],"hazard_status":CATEGORIES[n][1],"evidence":"Industry inference; not confirmed for this client"} for n in names]; break
    if not found: found=[{"material":material or "Unknown","category":"Unclassified","hazard_status":"Unknown","evidence":"Insufficient data"}]
    return {"streams":found,"note":"Final classification requires composition, contamination and competent verification."}
def profit(quantity, unit="kg", purchase_rate=0, resale_rate=0, service_rate=0, transport=0, labour=0, loading=0, processing=0, disposal=0, other=0, tax=0):
    q=convert(quantity,unit,"kg")["quantity"]
    prices={k:number(v,k) for k,v in locals().copy().items() if k in ("purchase_rate","resale_rate","service_rate","transport","labour","loading","processing","disposal","other","tax")}
    revenue=q*(prices["resale_rate"]+prices["service_rate"])
    expenses=q*prices["purchase_rate"]+sum(prices[k] for k in ("transport","labour","loading","processing","disposal","other","tax"))
    net=revenue-expenses
    return {"quantity_kg":q,"revenue":round(revenue,2),"expenses":round(expenses,2),"profit":round(net,2),"margin_pct":round(net/revenue*100,2) if revenue else None,"currency":"PKR","inputs":prices,"note":"User-entered scenario, not verified market rates."}
def score(quantity_kg=None, margin_pct=None, distance_km=None, contact=False, recurring=False, verified=False, compatible=False):
    inputs=[quantity_kg,margin_pct,distance_km]
    known=sum(v is not None for v in inputs)
    q=number(quantity_kg,"quantity") if quantity_kg is not None else 0
    m=number(margin_pct,"margin",-1e6) if margin_pct is not None else 0
    d=number(distance_km,"distance") if distance_km is not None else 1e6
    factors={"volume":min(20,q/100),"margin":max(0,min(25,m)),"distance":max(0,15-d/5),"contact":10 if contact else 0,"recurring":10 if recurring else 0,"verified":10 if verified else 0,"compatible":10 if compatible else 0}
    total=round(sum(factors.values()),1)
    priority="Insufficient information" if known<2 or not verified else ("High" if total>=70 else "Medium" if total>=45 else "Low")
    return {"score":total,"priority":priority,"factors":factors,"note":"Configurable heuristic; no guarantee of conversion."}
def db():
    path = _session_db.get() or DB
    path.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(path,timeout=10); c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY, name TEXT NOT NULL, industry TEXT, location TEXT, website TEXT, contact TEXT, waste TEXT, evidence TEXT, status TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, created TEXT, request TEXT, result TEXT)")
    return c
FIELDS=("name","industry","location","website","contact","waste","evidence","status")
def save_client(**kwargs):
    row=[str(kwargs.get(k,""))[:1000] for k in FIELDS]
    if not row[0].strip(): raise ValueError("Client name required")
    row[6]=row[6] or "User-provided, unverified"
    row[7]=row[7] or "New"
    with db() as c:
        cur=c.execute("INSERT INTO clients("+",".join(FIELDS)+",created) VALUES("+",".join("?" for _ in range(9))+")",(*row,now()))
        return {"id":cur.lastrowid,"name":row[0]}
def clients(query=""):
    with db() as c:
        q="%"+query+"%"
        rows=c.execute("SELECT * FROM clients WHERE name LIKE ? OR industry LIKE ? OR location LIKE ? ORDER BY id DESC LIMIT 500",(q,q,q)).fetchall()
    return [dict(r) for r in rows]
def import_csv(content):
    reader=csv.DictReader(io.StringIO(content))
    if not reader.fieldnames or "name" not in reader.fieldnames: raise ValueError("CSV needs a name header")
    rows=list(reader)
    if len(rows)>500: raise ValueError("Maximum 500 rows")
    return {"imported":sum(1 for row in rows if row.get("name","").strip() and save_client(**row))}
def http_json(url, headers=None, data=None):
    req=urllib.request.Request(url,headers=headers or {},data=data)
    with urllib.request.urlopen(req,timeout=12) as r:
        raw=r.read(2_000_001)
        if len(raw)>2_000_000: raise ValueError("API response too large")
        return json.loads(raw)
def discover(query, location="Lahore, Pakistan", source="local"):
    if source=="local": return {"source":"Local client database","clients":clients(query),"retrieved":now(),"note":"User records, not live web research."}
    if source=="demo":
        return {"source":"SYNTHETIC DEMO — not real companies","clients":[{"name":"Demo Textile Works","industry":"Textile","location":location,"evidence":"Synthetic sample","waste":"Unknown"},{"name":"Demo Engineering Works","industry":"Manufacturing","location":location,"evidence":"Synthetic sample","waste":"Unknown"}]}
    if source!="live": raise ValueError("Choose local, live or demo")
    key=os.getenv("BRAVE_API_KEY")
    if not key: raise ValueError("BRAVE_API_KEY not configured; use local database or labelled demo")
    url="https://api.search.brave.com/res/v1/web/search?"+urllib.parse.urlencode({"q":f"{query} companies {location} official website","count":8})
    data=http_json(url,{"Accept":"application/json","X-Subscription-Token":key})
    return {"source":"Brave Search API","retrieved":now(),"clients":[{"name":r.get("title",""),"website":r.get("url",""),"evidence":r.get("description",""),"waste":"Unknown — confirm with client"} for r in data.get("web",{}).get("results",[])],"note":"Search candidates, not verified waste generators."}
def external_api(city="Lahore", demo=False):
    if demo: return {"source":"SYNTHETIC DEMO","city":city,"latitude":31.52,"longitude":74.36,"note":"Illustrative coordinates; no live request."}
    if not city.strip(): raise ValueError("City required")
    url="https://geocoding-api.open-meteo.com/v1/search?"+urllib.parse.urlencode({"name":city,"count":3,"language":"en"})
    result=http_json(url)
    if not result.get("results"): raise ValueError("No city match; verify spelling")
    return {"source":"Open-Meteo geocoding API","retrieved":now(),"locations":[{k:r.get(k) for k in ("name","country","latitude","longitude","timezone")} for r in result["results"]]}
def pitch(client, industry="", waste="", kind="email"):
    if kind not in ("email","whatsapp","followup","meeting","proposal"): raise ValueError("Unknown draft type")
    focus=f"potential management of {waste}" if waste else "understanding your waste and scrap management requirements"
    intro=f"Dear {client} Team,\n\nSWES (SustainWise Eco Solutions) provides sustainable waste management, environmental and HSE solutions, with a focus on circular economy and resource recovery. We would appreciate an opportunity to discuss {focus} at your {industry or 'facility'} operation. Any collection, pricing and disposal arrangements would be subject to material assessment and mutual agreement."
    endings={"email":"Could we arrange a brief meeting with your concerned representative?","whatsapp":"May we connect with the relevant person for a brief discussion?","followup":"Following up on our earlier discussion, may we arrange a suitable time to discuss requirements?","meeting":"Please suggest a convenient time for an introductory meeting.","proposal":"We propose an initial assessment followed by a mutually agreed service scope and quotation."}
    return {"status":"Draft only — not sent","draft":intro+"\n\n"+endings[kind]+"\n\nRegards,\nSWES"}
def quotation(client, quantity, unit="kg", purchase_rate=0, service_rate=0, transport=0):
    q=convert(quantity,unit,"kg")["quantity"]
    return {"status":"Preliminary draft — not a commitment","client":client,"quantity_kg":q,"scrap_purchase_value_pkr":round(q*number(purchase_rate),2),"service_charge_pkr":round(q*number(service_rate)+number(transport),2),"terms":"Subject to physical assessment, contamination, agreed scope, taxes and written approval."}

def qualify(client, industry="", waste="", source_status="unknown"):
    if source_status not in ("unknown","inferred","user-provided","confirmed"): raise ValueError("Invalid source status")
    streams=classify(waste,industry)
    return {"client":client,"industry":industry,"information_status":source_status,
            "streams":streams["streams"],"qualification":"Potential lead — verify stream, volume, handling and decision maker",
            "next_steps":["Confirm actual material streams and quantities","Verify contamination and handling requirements","Ask for procurement/EHS representative","Collect agreed pricing and transport details"]}

def website_information(domain, query="waste management procurement contact"):
    """Search public, indexed website snippets using approved search API; no arbitrary URL fetching."""
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251})\.[A-Za-z]{2,24}",domain):
        raise ValueError("Provide a domain such as example.com")
    key=os.getenv("BRAVE_API_KEY")
    if not key: raise ValueError("BRAVE_API_KEY not configured")
    url="https://api.search.brave.com/res/v1/web/search?"+urllib.parse.urlencode({"q":f"site:{domain} {query}","count":5})
    result=http_json(url,{"Accept":"application/json","X-Subscription-Token":key})
    return {"source":"Brave Search API, indexed site snippets","retrieved":now(),"results":[{"title":r.get("title"),"url":r.get("url"),"snippet":r.get("description")} for r in result.get("web",{}).get("results",[])],"note":"Verify against original website; no client-specific waste claim inferred as fact."}
