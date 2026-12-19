import json, os, re, datetime
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import memory as M
from seed_data import CASES, FEEDBACK, DEMO_CASE

app = FastAPI()
GP = "graph.json"
G = json.load(open(GP)) if os.path.exists(GP) else {"nodes": {}, "links": []}
G.setdefault("feedback", [])
G.setdefault("alerts", [])


def save(): json.dump(G, open(GP, "w"))


def fail(e): raise HTTPException(status_code=502, detail=f"{type(e).__name__}: {str(e).strip().splitlines()[0][:300]}")


def add_graph(cid, ents, narrative, date):
    cn = f"Case {cid}"
    G["nodes"][cn] = {"id": cn, "type": "case", "cases": [cid], "date": date, "text": narrative, "ents": ents}
    for t, vals in ents.items():
        for v in vals or []:
            n = G["nodes"].setdefault(v, {"id": v, "type": t, "cases": []})
            if cid not in n["cases"]: n["cases"].append(cid)
            if not any(l["source"] == cn and l["target"] == v for l in G["links"]):
                G["links"].append({"source": cn, "target": v})
    save()


def outcome(n):
    m = re.search(r"Outcome: ([^.]*)", G["nodes"].get(f"Case {n}", {}).get("text", ""))
    return m.group(1) if m else "no outcome recorded"


def known(ents):
    low = {k.lower().strip(): k for k, n in G["nodes"].items() if n["type"] != "case"}
    out = []
    for vals in ents.values():
        for v in vals or []:
            k = low.get(str(v).lower().strip())
            if k and not any(o["entity"] == k for o in out):
                pc = G["nodes"][k]["cases"]
                out.append({"entity": k, "type": G["nodes"][k]["type"], "past_cases": pc, "outcomes": [outcome(n) for n in pc]})
    return out


def ring(cid):
    adj = {}
    for l in G["links"]:
        adj.setdefault(l["source"], set()).add(l["target"]); adj.setdefault(l["target"], set()).add(l["source"])
    seen, ents, q = {f"Case {cid}"}, set(), [f"Case {cid}"]
    while q:
        for e in adj.get(q.pop(), ()):
            if len(G["nodes"][e]["cases"]) > 1:
                ents.add(e)
                for c2 in adj[e]:
                    if c2 not in seen: seen.add(c2); q.append(c2)
    return {"cases": sorted(int(c.split()[1]) for c in seen), "shared": sorted(ents)}


class CaseIn(BaseModel):
    narrative: str
    memory_on: bool = True
    persist: bool = True


class FbIn(BaseModel):
    case_id: int
    flag: str
    useful: bool


class AskIn(BaseModel):
    question: str


@app.get("/api/graph")
def graph(): return {"nodes": list(G["nodes"].values()), "links": G["links"], "feedback": G["feedback"], "alerts": G["alerts"]}


@app.get("/api/demo")
def demo(): return {"narrative": DEMO_CASE}


@app.get("/api/health")
def health():
    return {"hindsight": M.status(), "groq": bool(os.getenv("GROQ_API_KEY")),
            "band": bool(os.getenv("BAND_AGENT_ID") and os.getenv("BAND_API_KEY")),
            "cases": sum(1 for n in G["nodes"].values() if n["type"] == "case")}


@app.post("/api/seed")
def seed():
    try:
        M.client(); G["nodes"].clear(); G["links"].clear(); G["feedback"].clear(); G["alerts"].clear()
        for c in CASES:
            M.retain(f"Case {c['id']}: {c['narrative']} Entities: {json.dumps(c['entities'])}", tag=f"case:{c['id']}")
            add_graph(c["id"], c["entities"], c["narrative"], c["date"])
        for f in FEEDBACK:
            M.retain(f); G["feedback"].append({"text": f, "seed": True})
        save()
        return {"seeded": len(CASES)}
    except Exception as e: fail(e)


@app.post("/api/reflect")
def ask(a: AskIn):
    try: return {"answer": M.reflect(a.question)}
    except Exception as e: fail(e)


@app.post("/api/case")
def analyze(c: CaseIn):
    try:
        cid = sum(1 for n in G["nodes"].values() if n["type"] == "case") + 1
        m = re.match(r"\[(\d{4}-\d{2}-\d{2})\]", c.narrative.strip())
        date = m.group(1) if m else datetime.date.today().isoformat()
        ents = M.llm_json("Extract entities from this suspicious activity report as JSON: "
                          "{people:[],companies:[],accounts:[],addresses:[],phones:[],agents:[]}. Use exact strings from the text.", c.narrative)
        past, gl = [], []
        if c.memory_on:
            gl = known(ents)
            past = M.recall("Prior cases involving: " + ", ".join(str(v) for l in ents.values() for v in l) + ". Also which red flags investigators found useful.")
        prefs = "\n".join("- " + f["text"] for f in G["feedback"][-12:]) if c.memory_on and G["feedback"] else "none"
        evid = "\n".join(f"- {g['entity']} ({g['type']}) already appears in Cases {g['past_cases']}; outcomes: {g['outcomes']}" for g in gl) or "none"
        a = M.llm_json(
            "You are an AML investigator assistant. Return JSON {summary, risk:'low|medium|high', confidence:0-100, "
            "links:[{entity, past_case, why}], red_flags:[], next_steps:[], learning_note}. CASE GRAPH EVIDENCE lists entities confirmed in earlier cases: "
            "treat repeats across cases, especially escalated ones, as strong evidence and raise risk accordingly. Use PAST MEMORY for "
            "investigator feedback. Follow INVESTIGATOR FEEDBACK HISTORY: prioritize red flags marked USEFUL, downrank those marked NOISE, and put one sentence in learning_note on how past cases or feedback changed this answer (empty string if nothing changed). If both are empty give a generic analysis based only on this report, with links=[].",
            f"NEW CASE:\n{c.narrative}\n\nCASE GRAPH EVIDENCE:\n{evid}\n\nPAST MEMORY:\n" + "\n".join(f"- {p}" for p in past) + "\n\nINVESTIGATOR FEEDBACK HISTORY:\n" + prefs)
        r = {"case_id": cid, "entities": ents, "analysis": a, "recalled": past, "graph_links": gl, "ring": None}
        if c.persist:
            M.retain(f"Case {cid}: {c.narrative} Entities: {json.dumps(ents)} Analysis: {json.dumps(a)}", tag=f"case:{cid}")
            add_graph(cid, ents, c.narrative, date)
            G["nodes"][f"Case {cid}"].update(risk=a.get("risk"), confidence=a.get("confidence")); save()
            if c.memory_on: r["ring"] = ring(cid)
        return r
    except Exception as e: fail(e)


@app.post("/api/feedback")
def feedback(f: FbIn):
    try:
        t = f"Investigator feedback on Case {f.case_id}: red flag '{f.flag}' was marked {'USEFUL' if f.useful else 'NOISE'}."
        M.retain(t); G["feedback"].append({"text": t, "case_id": f.case_id, "useful": f.useful, "flag": f.flag}); save()
        return {"ok": True}
    except Exception as e: fail(e)


@app.post("/api/reset")
def reset():
    G["nodes"].clear(); G["links"].clear(); G["feedback"].clear(); G["alerts"].clear(); save(); return {"ok": True}


class ImpIn(BaseModel):
    narrative: str
    date: str | None = None
    entities: dict | None = None


@app.post("/api/import_case")
def import_case(c: ImpIn):
    """Add one real case to memory: extract entities (unless given), retain in Hindsight, add to the graph."""
    try:
        cid = sum(1 for n in G["nodes"].values() if n["type"] == "case") + 1
        m = re.match(r"\[(\d{4}-\d{2}-\d{2})\]", c.narrative.strip())
        date = c.date or (m.group(1) if m else datetime.date.today().isoformat())
        text = c.narrative if m else f"[{date}] {c.narrative}"
        if any(c.narrative.strip() in n.get("text", "") for n in G["nodes"].values() if n["type"] == "case"):
            return {"case_id": None, "duplicate": True}
        ents = c.entities or M.llm_json("Extract entities from this suspicious activity report as JSON: "
                                        "{people:[],companies:[],accounts:[],addresses:[],phones:[],agents:[]}. Use exact strings from the text.", c.narrative)
        gl = known(ents)
        M.retain(f"Case {cid}: {text} Entities: {json.dumps(ents)}", tag=f"case:{cid}")
        add_graph(cid, ents, text, date)
        rg = ring(cid)
        alert = len(rg["cases"]) >= 3 and len(gl) >= 2  # proactive: new case joins an existing ring
        if alert:
            G["alerts"].append({"case_id": cid, "cases": rg["cases"], "shared": rg["shared"], "date": date}); save()
        return {"case_id": cid, "alert": alert}
    except Exception as e: fail(e)


@app.post("/api/recall")
def recall(a: AskIn):
    try: return {"results": M.recall(a.question)}
    except Exception as e: fail(e)


app.mount("/", StaticFiles(directory="static", html=True), name="static")