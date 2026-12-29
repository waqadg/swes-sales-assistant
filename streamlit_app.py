"""Streamlit presentation adapter. Core ReAct and reflection remain pure Python."""
import base64
import csv
import io
import json
import os
import tempfile
from pathlib import Path

import streamlit as st
from swes.engine import Engine, REGISTRY
from swes import tools

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="SWES Sales Assistant", page_icon="♻️", layout="wide")
if "db_dir" not in st.session_state:
    st.session_state.db_dir = tempfile.TemporaryDirectory(prefix="swes-session-")
    st.session_state.runs = []
    st.session_state.last_result = None
    st.session_state.last_request = ""
db_path = Path(st.session_state.db_dir.name) / "sales.sqlite3"

with st.sidebar:
    logo = ROOT / "web" / "logo.jpeg"
    st.image(logo.read_bytes() if logo.exists() else base64.b64decode((ROOT / "web" / "logo.b64").read_text()), width=150)
    st.title("SWES")
    st.caption("SustainWise Eco Solutions")
    page = st.radio("Workspace", ["AI assistant", "Client database", "Waste classification", "Profitability", "Lead scoring", "Sales & quotation", "Execution logs", "Settings"])
    mode = st.selectbox("Execution mode", ["local", "demo", "live"], format_func=lambda m: {"local":"Local — offline rules","demo":"Demo — synthetic data","live":"Live — real API"}[m])
    st.caption("Session-isolated records are temporary. Export CSV before closing. Do not enter confidential client information into this academic demo.")
st.title("AI Sales & Business Development Assistant")
st.caption("Custom ReAct and Reflection Engine from scratch · Project 2")

def run(request, action=None, selected_mode=None):
    with st.spinner("Executing the custom Python engine…"):
        with tools.use_database(db_path):
            result = Engine().run(request, selected_mode or mode, first_action=action)
    st.session_state.last_result = result
    st.session_state.last_request = request
    st.session_state.runs.append({"time":tools.now(),"request":request,"mode": selected_mode or mode,"result":result})
    st.session_state.runs = st.session_state.runs[-50:]
    return result

def direct(name, args, selected_mode=None):
    return run(name.replace("_", " ").title(), {"tool":name,"args":args}, selected_mode)

def output(result):
    if not result: return
    status = result.get("status")
    if status=="complete": st.success("Execution complete")
    elif status=="needs_input": st.info("More information needed")
    else: st.warning("Execution status: "+str(status))
    answer = result.get("answer")
    if isinstance(answer, dict):
        if "profit" in answer:
            a,b,c,d=st.columns(4)
            a.metric("Revenue (PKR)", f"{answer['revenue']:,.2f}")
            b.metric("Expenses (PKR)", f"{answer['expenses']:,.2f}")
            c.metric("Profit (PKR)",f"{answer['profit']:,.2f}")
            d.metric("Margin",f"{answer['margin_pct']}%" if answer["margin_pct"] is not None else "N/A")
        if "streams" in answer and answer["streams"]: st.dataframe(answer["streams"],use_container_width=True,hide_index=True)
        if "clients" in answer and answer["clients"]: st.dataframe(answer["clients"],use_container_width=True,hide_index=True)
        if "draft" in answer: st.code(answer["draft"],language=None)
        st.json(answer,expanded=True)
    else: st.write(answer)
    st.subheader("Action, observation & reflection trace")
    if not result.get("trace"): st.caption("No tool required or selected.")
    for entry in result.get("trace",[]):
        label = f"Step {entry['step']} · {entry['tool']} · {entry['status'].upper()}"
        with st.expander(label, expanded=True):
            st.write(entry["action"]); st.write("Reflection: "+entry.get("reflection",""))
            st.json(entry)
    st.download_button("Download result and trace",json.dumps(result,ensure_ascii=False,indent=2),file_name="swes_result.json",mime="application/json")

if page=="AI assistant":
    st.subheader("Ask the assistant")
    st.info("Local mode understands calculator, discovery, waste classification, geocoding and recovery-demo requests. Live search and flexible LLM planning require configured API keys.")
    examples={
        "Math":"Calculate 500*80-500*55-3000",
        "Waste":"Classify steel, used oil and batteries",
        "Error recovery":"recovery demo",
        "Multi-tool demo":"Find and qualify textile clients in Lahore",
        "Live API":"Geocode Lahore",
    }
    chosen=st.selectbox("Sample demonstration",["Custom request"]+list(examples))
    with st.form("assistant"):
        request=st.text_area("Business request",value=examples.get(chosen,""),height=120)
        submitted=st.form_submit_button("Run assistant",type="primary")
    if submitted:
        if not request.strip(): st.error("Enter a request.")
        else:
            use_mode="demo" if chosen=="Multi-tool demo" else "live" if chosen=="Live API" else mode
            run(request,selected_mode=use_mode)
    output(st.session_state.last_result)
elif page=="Client database":
    st.subheader("Discover and qualify clients")
    with st.form("discover"):
        query=st.text_input("Industry or company search","textile")
        location=st.text_input("Location","Lahore, Pakistan")
        sent=st.form_submit_button("Discover candidates")
    if sent: direct("client_discovery",{"query":query,"location":location,"source":mode})
    with st.form("qualify"):
        client=st.text_input("Candidate name")
        industry=st.text_input("Industry")
        waste=st.text_input("Known waste materials")
        evidence=st.selectbox("Source status",["unknown","inferred","user-provided","confirmed"])
        submitted=st.form_submit_button("Qualify client")
    if submitted: direct("client_qualification",{"client":client,"industry":industry,"waste":waste,"source_status":evidence})
    with st.expander("Research indexed company website"):
        domain=st.text_input("Website domain",placeholder="example.com")
        search=st.text_input("Search terms","waste management procurement contact")
        if st.button("Research website"): direct("website_information",{"domain":domain,"query":search},"live")
    st.subheader("Session client records")
    with st.form("save"):
        name=st.text_input("Company name")
        industry=st.text_input("Company industry")
        location=st.text_input("Company location")
        website=st.text_input("Website")
        contact=st.text_input("Public business contact")
        waste=st.text_input("Waste / scrap")
        evidence=st.text_input("Evidence and verification status")
        status=st.selectbox("Lead status",["New","Qualified","Contact pending","Follow-up","Meeting","Closed"])
        submitted=st.form_submit_button("Save client")
    with tools.use_database(db_path):
        if submitted:
            try:
                tools.save_client(name=name,industry=industry,location=location,website=website,contact=contact,waste=waste,evidence=evidence,status=status)
                st.success("Saved in this session.")
            except ValueError as exc: st.error(str(exc))
        upload=st.file_uploader("Import Excel-compatible CSV",type=["csv"])
        if st.button("Import CSV") and upload:
            try:
                if upload.size>1_000_000: raise ValueError("CSV too large")
                st.success(str(tools.import_csv(upload.getvalue().decode("utf-8-sig"))))
            except (UnicodeError,ValueError) as exc: st.error(str(exc))
        rows=tools.clients()
    if rows:
        st.dataframe(rows,use_container_width=True,hide_index=True)
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=tools.FIELDS,extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v) for k,v in row.items()})
        st.download_button("Export clients CSV",buf.getvalue(),file_name="swes_clients.csv",mime="text/csv")
    else: st.caption("No client records in this session.")
    output(st.session_state.last_result)
elif page=="Waste classification":
    st.subheader("Material classification")
    with st.form("waste"):
        material=st.text_area("Specific materials","Steel, used oil, batteries")
        industry=st.text_input("Industry (optional)")
        submitted=st.form_submit_button("Classify materials",type="primary")
    if submitted: direct("waste_classification",{"material":material,"industry":industry})
    st.warning("Potential hazard status is provisional; confirm composition and contamination with a competent professional.")
    output(st.session_state.last_result)
elif page=="Profitability":
    st.subheader("Estimate a business opportunity")
    with st.form("profit"):
        a,b,c=st.columns(3)
        quantity=a.number_input("Quantity",min_value=0.0,value=500.0)
        unit=b.selectbox("Unit",["kg","tonne","g","tons"])
        purchase=c.number_input("Purchase rate (PKR/kg)",min_value=0.0,value=55.0)
        resale=a.number_input("Resale rate (PKR/kg)",min_value=0.0,value=80.0)
        service=b.number_input("Service rate (PKR/kg)",min_value=0.0)
        transport=c.number_input("Transport (PKR)",min_value=0.0,value=3000.0)
        labour=a.number_input("Labour",min_value=0.0)
        loading=b.number_input("Loading",min_value=0.0)
        processing=c.number_input("Processing",min_value=0.0)
        disposal=a.number_input("Disposal",min_value=0.0)
        other=b.number_input("Other",min_value=0.0)
        tax=c.number_input("Tax",min_value=0.0)
        submitted=st.form_submit_button("Calculate",type="primary")
    if submitted: direct("profitability",dict(quantity=quantity,unit=unit,purchase_rate=purchase,resale_rate=resale,service_rate=service,transport=transport,labour=labour,loading=loading,processing=processing,disposal=disposal,other=other,tax=tax))
    output(st.session_state.last_result)
elif page=="Lead scoring":
    st.subheader("Evaluate a prospect")
    with st.form("score"):
        a,b,c=st.columns(3)
        quantity=a.number_input("Quantity (kg)",min_value=0.0,value=None)
        margin=b.number_input("Expected margin (%)",value=None)
        distance=c.number_input("Distance (km)",min_value=0.0,value=None)
        contact=a.checkbox("Relevant contact available")
        recurring=b.checkbox("Recurring generation")
        verified=c.checkbox("Information verified")
        compatible=a.checkbox("Compatible with SWES")
        submitted=st.form_submit_button("Score lead",type="primary")
    if submitted: direct("lead_scoring",dict(quantity_kg=quantity,margin_pct=margin,distance_km=distance,contact=contact,recurring=recurring,verified=verified,compatible=compatible))
    output(st.session_state.last_result)
elif page=="Sales & quotation":
    st.subheader("Prepare sales drafts")
    with st.form("pitch"):
        client=st.text_input("Prospective client")
        industry=st.text_input("Industry")
        waste=st.text_input("Waste streams")
        kind=st.selectbox("Draft type",["email","whatsapp","followup","meeting","proposal"])
        sent=st.form_submit_button("Generate draft")
    if sent: direct("sales_pitch",dict(client=client,industry=industry,waste=waste,kind=kind))
    with st.form("quotation"):
        client=st.text_input("Quotation recipient")
        quantity=st.number_input("Quantity",min_value=0.0,value=500.0)
        unit=st.selectbox("Unit",["kg","tonne","g","tons"])
        a,b,c=st.columns(3)
        purchase=a.number_input("Purchase rate (PKR/kg)",min_value=0.0)
        service=b.number_input("Service rate (PKR/kg)",min_value=0.0)
        transport=c.number_input("Transport (PKR)",min_value=0.0)
        sent=st.form_submit_button("Prepare quotation")
    if sent: direct("quotation",dict(client=client,quantity=quantity,unit=unit,purchase_rate=purchase,service_rate=service,transport=transport))
    st.caption("Draft only. No email, message, meeting or quotation is sent or committed.")
    output(st.session_state.last_result)
elif page=="Execution logs":
    st.subheader("Session execution history")
    if not st.session_state.runs: st.info("No executions in this session.")
    for index,item in enumerate(reversed(st.session_state.runs)):
        with st.expander(f"{item['request']} — {item['result']['status']} · {item['mode']}"):
            st.json(item)
    st.download_button("Export execution history",json.dumps(st.session_state.runs,ensure_ascii=False,indent=2),file_name="swes_history.json",mime="application/json")
else:
    st.subheader("System configuration")
    st.write("LLM API configured:",bool(os.getenv("OPENAI_API_KEY")))
    st.write("Brave Search configured:",bool(os.getenv("BRAVE_API_KEY")))
    st.caption("Open-Meteo geocoding does not require a key. Configure optional API keys only through private deployment settings; avoid enabling paid keys in an unrestricted public app.")
    st.dataframe([t.schema() for t in REGISTRY.values()],use_container_width=True,hide_index=True)
    with st.expander("Custom tool execution"):
        name=st.selectbox("Tool",list(REGISTRY))
        st.code(str(REGISTRY[name].schema()["parameters"]))
        raw=st.text_area("Tool arguments as JSON","{}")
        if st.button("Execute tool"):
            try: direct(name,json.loads(raw))
            except ValueError as exc: st.error(str(exc))
    output(st.session_state.last_result)
