# NetTrace

AI analyst prototype for AML investigations, using Hindsight Cloud for persistent case memory.

## Windows 11 quick start

1. Install Python 3.10+ and ensure the Python launcher (`py`) is available.
2. Extract this ZIP.
3. Double-click `run.bat`.
4. In the Notepad window, add your **new** Hindsight key after `HINDSIGHT_API_KEY=`.
5. Save and close Notepad. The launcher creates a virtual environment, installs requirements, and starts Streamlit.

The app uses `https://api.hindsight.ai` by default and the bank ID `h4h`.
The Hindsight CLI is not required; this prototype calls the HTTP API directly.

## 60-second demo

1. Investigate CASE-01 and save the outcome as **Confirmed fraud**.
2. Investigate CASE-05. It should surface the shared registered agent and address from CASE-01.
3. Investigate CASE-15. It should surface the shared company and device from CASE-05, and the shared IP from CASE-01.
4. Toggle Hindsight memory off and investigate CASE-15 again to compare.

## What is actually implemented

- Hindsight stores case narratives and investigator feedback as retained memories.
- Hindsight recall retrieves relevant past memories; Reflect generates the analysis when no Groq key is configured.
- Groq (`openai/gpt-oss-120b`) is optional and is used for the final analysis when configured.
- Exact identifier matching and the displayed case/entity graph are generated locally from `cases.json`; they are not Hindsight's graph.
- Entity extraction is pattern-based. The four sample cases are synthetic, not IBM AMLworld or Elliptic data.
- CSV uploads are decoded as text; this is not a structured CSV transaction parser.

Shared identifiers are leads for investigation, not proof of wrongdoing.

## Before submitting

- Never include `.env`, `cases.json`, or `.venv/` in the submission.
- Keep API keys out of source control and screenshots.
- The included `.gitignore` excludes these local files.
