"""Question-driven dashboard planning, comparing a person's own dashboard with the recommended one, and an AI review."""
import copy
import json
import dashboard as D
from llm import llm_json
from looks import role_profile

PLAN_PROMPT = """You design a business dashboard for one specific reader. Reply with JSON only:
{"headline": "one sentence saying what this dashboard answers", "actions": [ ... ]}
READER: role = __ROLE__. __TONE__ Domain: __DOMAIN__. Place or market: __PLACE__.
THEIR QUESTION OR PROBLEM: __Q__
After your changes use at most __MAXC__ charts and __MAXK__ KPIs in total.
Allowed actions, each with an optional short "why" (under 20 words, plain language, saying what the item tells the reader about their question):
- add_chart: type (bar|hbar|line|hist), x, y, agg (sum|mean|median|count), title, top_n, sort, freq (month|weekday), filters
- add_kpi: label, metric (sum|mean|median|min|max|count|nunique|ratio|top_share|mom_change|yoy_change), column, column2, dim
- remove_chart: ref. remove_kpi: ref
Rules: use only column names from COLUMNS. Pick items that help answer the question. Do not invent numbers.
Do not chart personal identifiers. Do not hide unfavorable complete data. If the data cannot answer the question,
build the closest honest view and say so in the headline.
COLUMNS: __COLS__
CURRENT ITEMS: __ITEMS__"""


def _items(spec):
    return ([{"id": c["id"], "chart": c.get("title") or D.auto_title(c)} for c in spec["charts"]] +
            [{"id": k["id"], "kpi": k["label"]} for k in spec["kpis"]])


def plan_dashboard(df, stats, spec, role, question, domain, place):
    """Returns (new spec, notes). Falls back to the standard spec for the role if there is no question."""
    spec = copy.deepcopy(spec)
    spec["meta"] = {"role": role or "", "domain": domain or "", "place": place or "", "question": question or ""}
    q = (question or "").strip()
    if not q:
        return spec, ["No question given, so the standard dashboard for this reader was used"]
    prof = role_profile(role)
    prompt = (PLAN_PROMPT.replace("__ROLE__", role or "not stated").replace("__TONE__", prof["tone"])
              .replace("__DOMAIN__", domain or "not stated").replace("__PLACE__", place or "not stated")
              .replace("__Q__", json.dumps(q)).replace("__MAXC__", str(prof["max_charts"])).replace("__MAXK__", str(prof["max_kpis"]))
              .replace("__COLS__", json.dumps({c: D.kind_of(df[c]) for c in df.columns}))
              .replace("__ITEMS__", json.dumps(_items(spec))))
    out = llm_json(prompt, role="smart")
    ops = [o for o in (out.get("actions") or []) if isinstance(o, dict)
           and o.get("op") in ("add_chart", "add_kpi", "remove_chart", "remove_kpi")]
    for o in ops:
        if o["op"].startswith("add_"):
            o["planned"] = True
    new, done, refused, _ = D.apply_ops(spec, ops, df)
    new["charts"].sort(key=lambda c: not c.get("planned"))
    new["kpis"].sort(key=lambda k: not k.get("planned"))
    new["charts"], new["kpis"] = new["charts"][:prof["max_charts"]], new["kpis"][:prof["max_kpis"]]
    new["headline"] = str(out.get("headline") or "")[:200] or f"Your question: {q[:150]}"
    return new, [f"Planned for your question: {d}" for d in done] + [f"Skipped: {r}" for r in refused]


# ---------- comparing a person's own dashboard with ours ----------
LABEL = {"total": "Headline total", "typical": "Typical value per record", "volume": "Number of records",
         "change": "Change versus the previous period", "concentration": "Dependence on the top group",
         "trend": "Trend over time", "distribution": "Spread of values", "weekday": "Weekday pattern",
         "signed": "Gains and losses in green and red"}
LEVEL = {"total": 3, "trend": 3, "change": 3, "typical": 2, "volume": 2, "concentration": 2, "signed": 2, "distribution": 1, "weekday": 1}
REASON = {
    "total": "Everyone asks for the headline number first. Without it, the charts have no anchor.",
    "typical": "It separates 'many records' from 'large records'. A total alone can hide which one it is.",
    "volume": "It shows how much data stands behind every number, so small samples are not over-trusted.",
    "change": "It tells you whether things are improving, using complete periods only.",
    "concentration": "It reveals dependence on one group, which is a common hidden risk.",
    "trend": "It shows direction over time. Incomplete months are left out so a part month never looks like a drop.",
    "distribution": "It shows spread and outliers that an average hides.",
    "weekday": "It shows which weekdays are busier, which helps with staffing and timing.",
    "signed": "Gains and losses get green and red with arrows and signs, so a loss cannot hide inside a total.",
}


def coverage(spec):
    cov = {}
    kp, ch = spec["kpis"], spec["charts"]
    cov["total"] = any(k["metric"] == "sum" for k in kp)
    cov["typical"] = any(k["metric"] in ("mean", "median") for k in kp)
    cov["volume"] = any(k["metric"] in ("count", "nunique") for k in kp)
    cov["change"] = any(k["metric"] in ("mom_change", "yoy_change") for k in kp)
    cov["concentration"] = any(k["metric"] == "top_share" for k in kp)
    cov["trend"] = any(c["type"] == "line" or (c["type"] == "bar" and c.get("freq") == "month") for c in ch)
    cov["distribution"] = any(c["type"] == "hist" for c in ch)
    cov["weekday"] = any(c.get("freq") == "weekday" for c in ch)
    signed = lambda col: any(h in str(col or "").lower() for h in D.SIGNED_HINTS[:4])
    cov["signed"] = any(signed(c.get("y")) for c in ch) or any(signed(k.get("column")) for k in kp)
    for c in ch:
        if c["type"] in ("bar", "hbar") and c.get("freq") not in ("month", "weekday"):
            cov[f"dim:{c['x']}"] = True
    return cov


def label_of(key):
    return f"Breakdown by {D.h(key[4:])}" if key.startswith("dim:") else LABEL[key]


def compare_dashboards(mine, ours, df):
    co, cm = coverage(ours), coverage(mine)
    rows, got, total = [], 0, 0
    for key, has in co.items():
        if not has:
            continue
        w = 3 if key.startswith("dim:") and key == next(k for k in co if k.startswith("dim:")) else LEVEL.get(key, 2)
        why = REASON.get(key) or f"It shows which {D.h(key[4:])} groups contribute most, so you know where to focus."
        item = next((c for c in ours["charts"] if f"dim:{c['x']}" == key), None)
        if item and item.get("why"):
            why = item["why"]
        rows.append({"key": key, "area": label_of(key), "ours": True, "mine": bool(cm.get(key)), "why": why,
                     "level": {3: "Core", 2: "Helpful", 1: "Optional"}[w]})
        total += w
        got += w if cm.get(key) else 0
    extras = [label_of(k) for k, v in cm.items() if v and not co.get(k)]
    return {"score": round(100 * got / total) if total else 0, "rows": rows, "extras": extras,
            "mine_checks": D.ethics_review(df, mine), "ours_checks": D.ethics_review(df, ours)}


REVIEW_PROMPT = """You review a person's own dashboard against their question, and compare it fairly with a recommended one.
Reply with JSON only: {"verdict": "one sentence", "missing": [{"item": "...", "why": "..."}], "strengths": ["..."], "risks": ["..."]}
At most 4 entries per list. Judge structure only (which columns, measures and chart types are used). Do not invent numbers.
Be fair: credit what the person's dashboard does better. Mention misleading design only if you can see a concrete reason.
READER: __ROLE__. QUESTION: __Q__
PERSON'S DASHBOARD: __MINE__
RECOMMENDED DASHBOARD: __OURS__"""


def _desc(spec):
    return ([{"chart": c.get("title") or D.auto_title(c), "type": c["type"], "x": c["x"], "y": c.get("y"), "agg": c.get("agg"),
              "filters": c.get("filters") or []} for c in spec["charts"]] +
            [{"kpi": k["label"], "metric": k["metric"], "column": k.get("column")} for k in spec["kpis"]])


def ai_review(mine, ours, role, question):
    p = (REVIEW_PROMPT.replace("__ROLE__", role or "not stated").replace("__Q__", json.dumps(question or "not stated"))
         .replace("__MINE__", json.dumps(_desc(mine))[:3000]).replace("__OURS__", json.dumps(_desc(ours))[:3000]))
    out = llm_json(p, role="smart")
    clean = lambda v: [x for x in (v or []) if x][:4]
    return {"verdict": str(out.get("verdict", ""))[:300],
            "missing": [m for m in clean(out.get("missing")) if isinstance(m, dict)],
            "strengths": [str(s) for s in clean(out.get("strengths"))],
            "risks": [str(s) for s in clean(out.get("risks"))]}
