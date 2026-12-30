"""Runs one research job: with a file (data mode) or without one (research-only mode), then builds the dashboard and extras."""
import re
import streamlit as st
import loaders
import looks
import research
import studio
import dashboard as D
from pipeline import profile, detect_type, run_pipeline
from playbooks import get_playbook, save_playbook
from wizard import Progress

EXTRAS = {
    "summary": ("clean summary", "Replace the report with a clean executive summary of at most 350 words: a short direct answer, 3 to 5 key points "
                                 "with their evidence labels, and next steps. Return only the summary and remove all other sections."),
    "insights": ("key insights", "Return only 5 to 7 bullet points of key insights, each ending with its evidence label. "
                                 "Remove all other sections and tables."),
}


def domain_of(w):
    return w["domain_text"].strip() if w["domain_sel"] == "Other" else w["domain_sel"]


def role_of(w):
    return (w["level_text"].strip() or "Other") if w["level"] == "Other" else w["level"]


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_") or "general"


def run(S):
    w = S.wiz
    role, domain, place, use_case = role_of(w), domain_of(w), w["place"].strip(), w["use_case"]
    question = w["question"].strip()
    qfull = (question + f"\n(Context: my profession is {w['profession']}.)") if question else ""
    ctx = {"role": role, "domain": domain, "place": place, "question": question, "profession": w["profession"], "use_case": use_case}
    prog, trace = Progress(), []
    log = trace.append
    try:
        if S.get("file"):
            prog("Planner", "Reading your file and detecting the business type", 3)
            df, notes = loaders.load_any(loaders.MemFile(S.file["name"], S.file["bytes"]), S.file.get("choice"))
            source_quality = {
                "original_rows": int(len(df)),
                "original_columns": int(len(df.columns)),
                "original_missing_cells": int(df.isna().sum().sum()),
                "original_duplicate_rows": int(df.duplicated().sum()),
                "column_names": [str(c) for c in df.columns],
            }
            upload_info = {"name": S.file["name"], "size": int(S.file["size"]),
                           "format": str(S.file["name"]).rsplit(".", 1)[-1].upper() if "." in str(S.file["name"]) else "FILE"}
            if domain:
                btype, det = _slug(domain), {"type": _slug(domain), "confidence": 1.0, "reasoning": "You told us the domain."}
            else:
                det = detect_type(profile(df))
                btype = det["type"]
            playbook = get_playbook(btype, list(df.columns))
            save_playbook(btype, playbook)
            res = run_pipeline(df, btype, playbook, w["fetch"], log, place, role, qfull, use_case, prog)
            res["notes"] = notes
            clean_df = res["df"]
            duplicate_log = [re.search(r"Removed (\d+) exact duplicate rows", line) for line in (res.get("clean_log") or [])]
            duplicates_removed = sum(int(match.group(1)) for match in duplicate_log if match)
            res["quality"] = {
                **source_quality,
                "processed_rows": int(len(clean_df)),
                "processed_columns": int(len(clean_df.columns)),
                "processed_missing_cells": int(clean_df.isna().sum().sum()),
                "processed_duplicate_rows": int(clean_df.duplicated().sum()),
                "duplicate_rows_removed": duplicates_removed,
                "missing_by_column": {str(c): int(clean_df[c].isna().sum()) for c in clean_df.columns if int(clean_df[c].isna().sum()) > 0},
                "dtypes": {str(c): str(clean_df[c].dtype) for c in clean_df.columns},
            }
            res["upload"] = upload_info
            spec = D.default_spec(res["df"], res["stats"], btype, role)
            log(f"Dashboard planner: designing a dashboard for a {role}")
            try:
                spec, pnotes = studio.plan_dashboard(res["df"], res["stats"], spec, role, question, domain, place)
            except Exception as e:
                pnotes = [f"The question-based planning step was skipped ({str(e)[:80]}). The standard dashboard is used."]
            log_lines = ["  - " + n for n in pnotes]
        else:
            res = research.run_research(qfull, role, domain, place, use_case, log, prog)
            res["quality"] = {"available": False}
            rb = res["research"]
            btype, det = _slug(domain or rb["business_type"]), {"type": rb["business_type"], "confidence": rb["confidence"],
                                                              "reasoning": "Worked out from your question."}
            spec = D.empty_spec(role, ctx, finance=any(x in btype for x in D.FINANCE_TYPES))
            log_lines = []
        for line in log_lines:
            log(line)
        spec["look"] = looks.look_for_theme(w["theme"], w["accent"], w["mode"])
        spec["meta"] = dict(ctx)
        extras = {}
        for key, (label, instr) in EXTRAS.items():
            if key in w["outputs"]:
                prog("Writer", f"Writing the {label}", 94)
                try:
                    text, _ = D.rewrite_report(res["report"], instr, res["stats"], res["facts"], "")
                    if text != res["report"]:
                        extras[key] = text
                except Exception as e:
                    log(f"  - The {label} could not be written ({str(e)[:70]})")
        res.update(trace=trace, btype=btype, ctx=ctx)
        S.res, S.spec, S.report, S.extras, S.det_info = res, spec, res["report"], extras, det
        S.mine, S.undo, S.chat, S.compare, S.review = D.blank_spec(spec), [], [], None, None
        S.run_id = S.get("run_id", 0) + 1
        prog.finish()
        S.stage = "results"
    except Exception as e:
        prog.fail()
        st.error(f"The research could not finish: {e}")
        if st.button("Back to the steps", key="back_err"):
            S.stage, S.step = "wizard", 5
            st.rerun()
        return
    st.rerun()
