
# NetTrace: financial crime investigation agent with persistent case memory

**Problem.** AML/fraud investigators review suspicious activity one case at a time, so rings that share a shell company, registered agent, address or phone are missed across weeks and analysts.
**Solution.** NetTrace remembers every case, entity and investigator decision in Hindsight, links each new case to what it has seen before, and surfaces the hidden network with evidence.

## How Hindsight memory is used (required explanation)

- **retain:** every case (narrative + extracted entities + analysis), every imported case, and every investigator Useful/Noise verdict is stored in one Hindsight memory bank, tagged by case.
- **recall:** before analysing a new case, NetTrace recalls prior cases and feedback involving the same entities; results appear under "Memory used".
- **reflect:** "Ask case memory" (chat widget, Memory page, dossiers) answers questions over the whole bank.
- **Visible before/after:** "Compare memory on vs off" runs the same case both ways; memory-on finds the ring, raises risk, and explains how past cases and feedback changed the answer ("How memory changed this answer").
- **Learning curve:** the Case memory page charts how many entities per case memory recognised from earlier cases; it climbs as memory grows.
- **Proactive:** importing cases that join an existing ring raises an alert without anyone asking.
- **Band AI:** `band_agent.py` exposes analyze / ask-memory / feedback as tools to a Band room agent.

## Run

1. `pip install -r requirements.txt`; copy `.env.example` to `.env`; set GROQ_API_KEY, HINDSIGHT_URL=https://api.hindsight.ai, HINDSIGHT_API_KEY, HINDSIGHT_BANK
2. `python check_hindsight.py`  then  `uvicorn app:app --reload --port 8000`
3. Open http://localhost:8000 -> Investigate -> **Guided demo**
4. Real data: Case memory page -> import CSV/JSON/TXT (see `demo_cases.csv`; try it to trigger a proactive alert)
5. Band: separate venv (Python 3.11-3.13), `pip install -r requirements-band.txt`, `python band_agent.py`, then @mention the agent in a Band room

## 60-second demo

Guided demo -> network builds from 14 cases -> new case looks harmless -> memory off vs on -> ring card -> click Harlow Corporate Services -> export evidence report -> import demo_cases.csv for a live proactive alert.
