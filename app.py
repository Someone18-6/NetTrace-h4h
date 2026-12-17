import os, re, json, requests, streamlit as st
from dotenv import load_dotenv
load_dotenv()
URL = os.getenv("HINDSIGHT_URL", "https://api.hindsight.vectorize.io")
KEY = os.getenv("HINDSIGHT_API_KEY", "")
BANK = os.getenv("HINDSIGHT_BANK", "h4h")
GROQ = os.getenv("GROQ_API_KEY", "")
DB = "cases.json"

def hs(method, path, body=None):
    r = requests.request(method, f"{URL}/v1/default/banks/{BANK}{path}", json=body,
                         headers={"Authorization": f"Bearer {KEY}"}, timeout=180)
    if not r.ok:
        raise RuntimeError(f"Hindsight {r.status_code}: {r.text[:300]}")
    return r.json()

def retain(text, doc, context):
    hs("POST", "/memories", {"items": [{"content": text, "document_id": doc, "context": context}]})

PATTERNS = {
    "account": r"\bACC-\d+\b",
    "phone": r"\+\d[\d\- ]{8,}\d",
    "ip": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "device": r"\bDEV-[A-Z0-9]+\b",
    "company": r"\b(?:[A-Z][A-Za-z]+ ){1,3}(?:LLC|Ltd|Inc)\b",
    "agent": r"(?i:registered agent)[: ]+([A-Z][a-z]+ [A-Z][a-z]+)",
    "address": r"\b\d+ [A-Z][A-Za-z]+ (?:Street|Road|Avenue|Lane)\b",
}

def extract(text):
    return sorted({(k, m.strip()) for k, p in PATTERNS.items() for m in re.findall(p, text)})

def load():
    if os.path.exists(DB):
        with open(DB, encoding="utf-8") as f:
            return json.load(f)
    return {}

def save(d):
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2)

SYSTEM = ("You are an AML investigation analyst. Cover: red flags, links to past cases "
          "(cite case IDs and shared identifiers), risk rating, next steps. "
          "Never invent links. A shared identifier is a lead, not proof. Be concise.")

def groq(prompt):
    r = requests.post("https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ}"}, timeout=90,
        json={"model": "openai/gpt-oss-120b",
              "messages": [{"role": "system", "content": SYSTEM},
                           {"role": "user", "content": prompt}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def analyze(text, links, use_memory):
    if not use_memory:
        if GROQ:
            return groq("No past case memory. Analyze only this case:\n" + text), []
        return "Memory is OFF: no history checked. Entities found: " + ", ".join(v for _, v in extract(text)), []
    found = "; ".join(f"{v} seen in {', '.join(c)}" for v, c in links.items()) or "none"
    query = f"New case:\n{text}\n\nExact identifier matches: {found}"
    mem = hs("POST", "/memories/recall", {"query": text[:1500], "budget": "mid"})["results"]
    facts = [m["text"] for m in mem[:20]]
    if GROQ:
        return groq(query + "\n\nRecalled memory (includes investigator feedback):\n- " + "\n- ".join(facts)), facts
    return hs("POST", "/reflect", {"query": SYSTEM + "\nUse past cases and investigator feedback.\n" + query,
                                   "budget": "mid"})["text"], facts

def graph(cases, shared_only):
    seen = {}
    for cid, c in cases.items():
        for k, v in c["entities"]:
            seen.setdefault((k, v), []).append(cid)
    q = lambda s: json.dumps(s)
    lines = ["graph G {", "rankdir=LR; node [fontsize=10, style=filled]"]
    for cid, c in cases.items():
        color = {"Confirmed fraud": "salmon", "False positive": "palegreen"}.get(c.get("outcome"), "lightblue")
        lines.append(f"{q(cid)} [shape=box, fillcolor={color}]")
    for (k, v), ids in seen.items():
        if shared_only and len(ids) < 2:
            continue
        label = k + ": " + v
        lines.append(f"{q(label)} [fillcolor={'gold' if len(ids) > 1 else 'white'}]")
        lines += [f"{q(i)} -- {q(label)}" for i in ids]
    return "\n".join(lines + ["}"])

SAMPLES = {
 "CASE-01": "Account ACC-1001 received 6 cash deposits of $9,500 each within 4 days. Funds wired to Bluewave Traders LLC, registered agent Ravi Menon, at 42 Harbor Street. Login IP 185.22.14.9, phone +91 90000 11111.",
 "CASE-02": "Account ACC-2040 made one large $18,000 transfer for a documented property deposit. Phone +91 90000 22222.",
 "CASE-05": "Account ACC-3300 sends repeated $9,800 transfers to Orchid Holdings Ltd, registered agent Ravi Menon, at 42 Harbor Street. Device DEV-7F3A.",
 "CASE-15": "Account ACC-4512 layered funds through Orchid Holdings Ltd and Kestrel Exports LLC in amounts just under $10,000. Device DEV-7F3A, login IP 185.22.14.9.",
}

st.set_page_config(page_title="NetTrace", page_icon="🕸️", layout="wide")
st.title("🕸️ NetTrace")
st.caption("AML investigation analyst with persistent case memory. Demo data is synthetic.")
if not KEY:
    st.error("Add HINDSIGHT_API_KEY to the .env file, then restart.")
    st.stop()
cases = load()
if "ready" not in st.session_state:
    try:
        hs("PUT", "", {})
        st.session_state.ready = True
    except Exception as e:
        st.error(str(e))
        st.stop()

use_memory = st.sidebar.toggle("Hindsight memory", True)
sample = st.sidebar.selectbox("Load sample case", ["(none)"] + list(SAMPLES))
st.sidebar.metric("Cases remembered", len(cases))

left, right = st.columns(2)
with left:
    up = st.file_uploader("Upload a SAR narrative or transaction list", type=["txt", "csv"])
    preset = up.getvalue().decode("utf-8", "ignore") if up else SAMPLES.get(sample, "")
    cid = st.text_input("Case ID", sample if sample != "(none)" else f"CASE-{len(cases)+1:02d}")
    text = st.text_area("Case details", preset, height=180)
    if st.button("Investigate", type="primary") and text.strip() and cid.strip():
        ents = extract(text)
        links = {}
        if use_memory:
            for k, v in ents:
                ids = [i for i, c in cases.items() if i != cid and [k, v] in c["entities"]]
                if ids:
                    links[v] = ids
        try:
            with st.spinner("Recalling and analyzing..."):
                report, facts = analyze(text, links, use_memory)
                if use_memory:
                    retain(f"Case {cid}: {text}", cid, "AML case file")
                    cases[cid] = {"text": text, "entities": [list(e) for e in ents],
                                  "outcome": cases.get(cid, {}).get("outcome")}
                    save(cases)
            st.session_state.result = (cid, report, links, facts)
        except Exception as e:
            st.error(str(e))
    if "result" in st.session_state:
        rid, report, links, facts = st.session_state.result
        st.subheader(f"Analysis: {rid}")
        for v, ids in links.items():
            st.warning(f"**{v}** also appears in {', '.join(ids)}")
        st.markdown(report)
        with st.expander(f"Recalled memories ({len(facts)})"):
            for f in facts:
                st.write("•", f)
        if rid in cases:
            st.subheader("Investigator feedback")
            outcome = st.radio("Outcome", ["Confirmed fraud", "False positive"], horizontal=True)
            useful = st.radio("Alert quality", ["Useful", "Noise"], horizontal=True)
            note = st.text_input("Which red flags mattered?")
            if st.button("Save feedback"):
                try:
                    retain(f"Investigator feedback on {rid}: outcome {outcome}; alert was {useful}. {note}",
                           f"{rid}-feedback", "investigator decision")
                    cases[rid]["outcome"] = outcome
                    save(cases)
                    st.success("Saved to memory")
                except Exception as e:
                    st.error(str(e))
with right:
    st.subheader("Network graph")
    shared = st.checkbox("Show only shared entities")
    if cases:
        st.graphviz_chart(graph(cases, shared))
    else:
        st.info("Investigate a case to start the graph.")
