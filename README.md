# SWES AI-Based Sales & Business Development Assistant
**Custom ReAct & Reflection Engine from Scratch — Project 2**

A separate academic project for SustainWise Eco Solutions (SWES). The core ReAct and Reflection engines use the Python standard library only: no LangGraph, LangChain or agent framework. The local web interface uses Python HTTPServer with HTML, CSS and JavaScript; the hosted demo uses Streamlit solely as a presentation adapter. SQLite stores clients and execution logs.

**Live academic demo:** https://swes-sales-assistant.streamlit.app/ · **Source:** https://github.com/waqadg/swes-sales-assistant

## Run on Windows (no paid API required)
1. Extract the ZIP, install Python 3.11+ if needed, and open the extracted folder in Terminal/PowerShell.
2. Run `python app.py` (or double-click `START_WINDOWS.bat`).
3. Open http://127.0.0.1:8000. Leave the terminal open.
4. Run tests from the same folder: `python -m unittest discover -s tests -v`.

## Three modes
- **Local:** offline rule-based planner, local database and mathematical tools.
- **Demo:** explicitly labelled synthetic client/API data; useful offline for the viva.
- **Live:** actual external API requests. Open-Meteo geocoding requires no API key. Brave Search requires a valid `BRAVE_API_KEY`. The optional OpenAI-compatible planner uses OpenAI's API, configured with `OPENAI_API_KEY` and `OPENAI_MODEL`. Without an LLM key the rule-based planner still works for the supported intents. Live search/LLM charges depend on your account and model.

On Windows PowerShell:
```powershell
$env:OPENAI_API_KEY="your key"
$env:OPENAI_MODEL="gpt-4o-mini"
$env:BRAVE_API_KEY="your key"
python app.py
```
Keep API keys private; do not commit them. Live requests can transmit user queries or observed tool results to the configured services; avoid entering confidential or personal information.

## Architecture
```
User request / structured form
  -> planner (local rule-based or optional LLM)
  -> bounded custom ReAct loop
  -> registry: tool + validated arguments
  -> execution -> actual observation
  -> reflection: validate output / detect error
  -> corrective action, retry, next tool or final response
  -> SQLite run trace + web display
```
`swes/engine.py` implements the action/observation loop, tool registration/dispatch, result validation and bounded retries. It never exposes private chain-of-thought. `swes/tools.py` implements business tools, fixed-origin external APIs and storage. An LLM returns structured next actions when configured; local mode dynamically recognizes supported intents, while advanced arbitrary natural-language queries need a key.

## Viva examples
- **Math:** Local mode → "Calculate 500*80-500*55-3000" → PKR 9,500.
- **Live external API:** Live mode → "Geocode Lahore" → actual Open-Meteo locations, verify country. Demo mode returns explicitly synthetic data.
- **Error recovery:** Local mode → "recovery demo" → bad unit "tons" rejected → reflection maps to "tonne" → 2,000 kg. The invalid input is intentionally injected.
- **Multi-tool:** Demo mode → "Find and qualify textile clients in Lahore" → discovery then qualification with provisional waste streams.
- **Profitability page:** quantity 500 kg, purchase 55, resale 80, transport 3000 → revenue 40,000, cost 30,500, profit 9,500, margin 23.75%.
- **Waste:** "Steel, used oil, batteries" → separate material types and provisional hazard status.
- **Client database:** import data/sample_clients.csv; both entries are synthetic. Save, search or export CSV.
- **Sales:** produce quotation or communication drafts. No external sending/meetings/commitments are performed.

## GitHub and deployment
This project is published in its own public GitHub repository, `swes-sales-assistant`, separate from the existing LangGraph project. The verified hosted demo is on Streamlit Community Cloud. The following Render instructions are an alternative for a private local-data deployment.
GitHub Actions runs the included tests. Render configuration and Dockerfile are included for a Python-capable host. Use a Web Service (Python or Docker) with start command `python app.py`. Set `HOST=0.0.0.0`, `SWES_PASSWORD` (strong password), and optional API secrets in the hosting dashboard. The browser's Basic Auth username is **swes**. Render chooses PORT automatically. Verify /health and the viva examples after hosting. Do not distribute the password publicly. SQLite needs a persistent volume for durable hosted data; free ephemeral hosts can reset it. Review host pricing and capacity before selecting paid storage.

For production, put the app behind HTTPS and upgrade its authentication, rate limiting, retention and backup policies. The supplied app is a single-operator academic MVP, not a multi-tenant CRM.

## Data integrity and limitations
- Actual search requires an authorized Brave API key; indexed public snippets are candidate evidence only, not proof of waste generation or contact identity.
- Industry-inferred materials are not confirmed for particular clients. Final classification and handling require competent verification.
- Pricing is user-entered; no invented market prices. Scoring is a documented heuristic.
- Company pitch wording is based on your supplied SWES profile's About Us / mission text; official logo included. Full profile PDF is not bundled or publicly uploaded.
- CSV import/export (Excel can open/save CSV); native XLSX not implemented. Marketing communications are draft-only; no external messaging or calendar API. Category edits and scoring weights are source-code configuration, not browser-admin settings.
- Website information retrieves indexed public snippets, not full scraped webpages.
- The public Streamlit deployment has been verified for math, live geocoding and reflection recovery. It uses a temporary session-isolated database; free hosting may sleep or restart.

## Files
`app.py`, `swes/engine.py`, `swes/tools.py`, `web/`, `tests/`, `data/sample_clients.csv`, `SUBMISSION.md`, `VIVA.md`, `.env.example`, `render.yaml`, `Dockerfile`, `requirements.txt`.

## Streamlit community cloud deployment
The alternate `streamlit_app.py` presentation adapter uses the same custom Python engine and business tools; Streamlit is only the UI, not an agent framework.
Run `pip install -r requirements.txt` and `streamlit run streamlit_app.py`. Deploy from branch `main`, entry point `streamlit_app.py`.
Each hosted session has an isolated temporary SQLite database and run history, rather than exposing a shared client database. Export session records before closing or restarting. Use synthetic or non-confidential demonstration data.
Optional live LLM and business search keys must only be set securely in a restricted deployment. The free keyless live geocoding demo remains available.
