# Live demonstration and viva — Project 2

## A concise opening
I developed a custom Python ReAct and reflection system for SWES. The assistant identifies which business tool is needed, executes it, observes the actual result and validates it. If an error can be safely corrected, the engine retries with corrected parameters. This differs from my previous LangGraph project because I coded the control loop myself.

## Demonstration (4–5 minutes)
1. Start Python app.py. Open http://127.0.0.1:8000.
2. Dashboard → Math tool. Explain action, observation and result.
3. Select Live mode → External API. Show retrieved coordinates and country; do not claim geocoding finds business leads.
4. Switch to Local → Error recovery. Show failed "tons" argument, reflection correction to "tonne", second execution and 2000 kg result.
5. Demo mode → AI assistant → Find and qualify textile clients in Lahore. The records are intentionally synthetic; industry-based waste is inferred.
6. Waste classification → Steel, used oil, batteries. Explain separate hazardous status and material type.
7. Profitability → 500 kg at purchase 55, resale 80, transport 3000. Show PKR 9,500 and 23.75%.
8. Sales & quotations → draft email. Explain that sending requires human approval.
9. Open execution logs. Show engine.py and explain iteration limit.

## Expected questions and answers
**What is ReAct?** Reasoning and acting: deciding an action, performing it, observing outcomes and deciding whether another action is required.
**What is custom here?** The Python registry, dispatcher, planner interface, action/observation loop, reflection rules, retry logic and termination conditions.
**Do you use LangGraph?** No. The core and web server use standard Python only.
**What does the LLM do?** When configured, it selects next tools using structured JSON and summarizes actual observations; the Python engine owns execution and validation. Offline mode uses a small rule-based planner.
**What is reflection?** Checking observations and errors, choosing a safe correction or asking for information.
**How did you demonstrate recovery?** The deliberately invalid unit "tons" causes validation failure, the engine normalizes it to metric "tonne", then retries successfully.
**How do you avoid infinite loops?** Maximum steps, retry ceilings and API timeouts.
**How do you secure math?** Restricted Python AST with arithmetic operators only; no eval or arbitrary code execution.
**What is your actual external API?** Open-Meteo geocoding API. Optional Brave API retrieves publicly indexed business candidates.
**How do you prevent false waste data?** Provisional categories, evidence labels and no automatic false confirmation.
**Does it communicate directly with clients?** No. It prepares drafts and preliminary quotes only.
**How is profitability calculated?** Estimated revenue less purchase, transport, labour, loading, processing, disposal and other costs. Margin is profit divided by revenue times 100.
**What is the difference between Projects 1 and 2?** Project 1 uses supervisor-based LangGraph and human approval; Project 2 builds the ReAct and reflection mechanism directly in Python.
**What are the limitations?** API keys for live discovery/LLM, data needs verification, the MVP is single-user, and external sending is not integrated.
