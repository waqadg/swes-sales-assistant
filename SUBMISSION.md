# Ready-to-submit description
**AI-Based Sales & Business Development Assistant for SWES using Custom ReAct and Reflection Engine**

SWES needs a reliable assistant to identify and qualify prospective industrial clients, classify waste and scrap streams, estimate business profitability and prepare draft sales communication. The project implements a framework-free Python ReAct engine, custom tool registry and action-observation loop. It uses safe mathematical operations, unit conversion, live external geocoding and optional authorized business search, client qualification, provisional waste classification, scoring, quotations and draft generation. The reflection engine validates structured outputs, corrects common unit errors, retries transient API failures and stops at configurable limits. It uses user-provided data and public APIs where authorized, and explicitly labels synthetic or inferred data. A responsive web application and SQLite database make it practical for business use and the viva.

## Academic checklist
- [x] Custom Python ReAct loop (no agent framework).
- [x] Custom tool registry and execution.
- [x] Functional mathematical tool.
- [x] Actual external API tool (Open-Meteo live geocoding).
- [x] Custom reflection and dynamic recovery.
- [x] Maximum steps and retry limits.
- [x] Web interface with execution/validation traces.
- [x] Unit tests and documented examples.
- [x] GitHub URL — https://github.com/waqadg/swes-sales-assistant (public)
- [x] Hosted web application URL — https://swes-sales-assistant.streamlit.app/ (public; hosted math, live geocoding and recovery verified).

The public demo uses temporary session-isolated data. Advanced LLM planning and live business search require optional API keys and are not configured for public use.

Deadline: 30 Dec 2026 at 11:59 PM. Viva: 8 Jan 2027 at 2:24–2:36 PM.
