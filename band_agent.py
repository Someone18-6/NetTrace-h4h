"""NetTrace analyst inside Band. Humans @mention it in a Band room; it calls the NetTrace API (Hindsight memory behind it).
Run in a SEPARATE venv with Python 3.11-3.13:  pip install -r requirements-band.txt ; python band_agent.py
Keep `uvicorn app:app --port 8000` running in another terminal."""
import asyncio, os, httpx
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver
from band import Agent, configure_logging
from band.adapters import LangGraphAdapter

load_dotenv(); configure_logging()
API = os.getenv("NETTRACE_URL", "http://localhost:8000/api")


def _post(path, body):
    r = httpx.post(f"{API}/{path}", json=body, timeout=180); r.raise_for_status(); return r.json()


@tool
def analyze_case(narrative: str, use_memory: bool = True) -> str:
    """Analyze a suspicious activity report. Uses Hindsight case memory to link it to past cases, shell companies and flagged entities."""
    d = _post("case", {"narrative": narrative, "memory_on": use_memory}); a = d["analysis"]
    links = "; ".join(f"{l['entity']} matches Case {l['past_case']} ({l['why']})" for l in a.get("links", [])) or "no links to past cases"
    return f"Case {d['case_id']}: {a['risk']} risk, {a['confidence']}% confidence. {a['summary']} Links: {links}. Red flags: {', '.join(a.get('red_flags', []))}. Next steps: {', '.join(a.get('next_steps', []))}"


@tool
def ask_case_memory(question: str) -> str:
    """Ask NetTrace's Hindsight memory a question about past cases and entities."""
    return _post("reflect", {"question": question})["answer"]


@tool
def record_feedback(case_id: int, red_flag: str, useful: bool) -> str:
    """Record whether an investigator found a red flag useful or noise, so memory learns."""
    _post("feedback", {"case_id": case_id, "flag": red_flag, "useful": useful}); return "Feedback retained in memory."


async def main():
    adapter = LangGraphAdapter(llm=ChatGroq(model="openai/gpt-oss-120b", temperature=0.2),
                               checkpointer=InMemorySaver(),
                               additional_tools=[analyze_case, ask_case_memory, record_feedback])
    agent = Agent.create(adapter=adapter, agent_id=os.environ["BAND_AGENT_ID"], api_key=os.environ["BAND_API_KEY"])
    await agent.run()

if __name__ == "__main__":
    asyncio.run(main())