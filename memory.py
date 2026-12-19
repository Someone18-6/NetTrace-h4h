import os, json, re, time
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

load_dotenv()
BANK = os.getenv("HINDSIGHT_BANK", "nettrace")
KEY = os.getenv("HINDSIGHT_API_KEY") or None
KNOWN_URLS = ["https://api.hindsight.vectorize.io", "https://api.hindsight.ai"]
groq = Groq(api_key=os.environ["GROQ_API_KEY"])
MODELS = ["openai/gpt-oss-120b", "qwen/qwen3-32b"]
_S = {"client": None, "url": None, "error": "not connected yet", "t": 0.0}


def _clean(u):
    u = (u or "").strip().strip('"').rstrip("/")
    return re.sub(r"/(v1|ui|docs)(/.*)?$", "", u)  # drop accidental path suffixes


def connect(force=False):
    """Find a working Hindsight base URL (your .env value first, then known Cloud URLs) and make sure the bank exists."""
    if _S["client"] and not force:
        return _S
    if not force and time.time() - _S["t"] < 8:
        return _S
    _S["t"] = time.time()
    urls = []
    for u in [_clean(os.getenv("HINDSIGHT_URL"))] + KNOWN_URLS:
        if u and u not in urls:
            urls.append(u)
    errs = []
    for u in urls:
        try:
            c = Hindsight(base_url=u, api_key=KEY) if KEY else Hindsight(base_url=u)
            try:
                c.create_bank(bank_id=BANK, name="NetTrace")
            except Exception as e:
                s = str(e)
                if "(404)" in s or "(401)" in s or "(403)" in s:
                    raise
            _S.update(client=c, url=u, error=None)
            return _S
        except Exception as e:
            errs.append(f"{u} -> {str(e).strip().splitlines()[0][:90]}")
    _S["error"] = " | ".join(errs)
    return _S


def status():
    s = connect()
    return {"ok": bool(s["client"]), "url": s["url"], "bank": BANK, "error": s["error"]}


def client():
    s = connect()
    if not s["client"]:
        raise RuntimeError("Hindsight is not reachable. Check HINDSIGHT_URL / HINDSIGHT_API_KEY. " + str(s["error"]))
    return s["client"]


def llm_json(system, user, retries=4):
    err = None
    for i in range(retries):
        try:
            r = groq.chat.completions.create(
                model=MODELS[0 if i < 2 else 1], temperature=0.2,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            return json.loads(r.choices[0].message.content)
        except Exception as e:
            err = e
            time.sleep(1.2 * (i + 1))
    raise RuntimeError(f"Groq failed after retries: {err}")


def retain(content, tag=None):
    kw = {"tags": [tag]} if tag else {}
    client().retain(bank_id=BANK, content=content, **kw)


def recall(query):
    r = client().recall(bank_id=BANK, query=query)
    items = getattr(r, "results", r) or []
    return [(getattr(x, "text", None) or str(x)) for x in items][:8]


def reflect(query):
    r = client().reflect(bank_id=BANK, query=query)
    return getattr(r, "text", None) or str(r)