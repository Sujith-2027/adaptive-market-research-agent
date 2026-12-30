"""MarketLens AI results workspace: dashboard, cited report, evidence center, data quality and studio."""
import datetime
import html
import io
import re
from urllib.parse import urlparse

import pandas as pd
import streamlit as st
import dashboard as D
import dash_ui
import exports
import looks
import research_view
import wizard

SECTIONS_DATA = ["Overview", "Trends", "Breakdowns", "Insights", "Market context", "Data quality", "Cited sources"]
SECTIONS_RESEARCH = ["Overview", "Market size", "Competitors", "Trends", "Opportunities", "Risks", "Recommendations", "Cited sources"]
KEYS = {"Market size": ("market size",), "Competitors": ("competitors",), "Trends": ("trends",), "Opportunities": ("opportunit",),
        "Risks": ("risk",), "Recommendations": ("recommend",), "Insights": ("findings",), "Market context": ("market context",)}
WHY = pd.DataFrame([
    ["Business type detection", "Manual", "Automatic, with a confidence score you can correct"],
    ["Data collection", "Limited to what you can find", "Your file plus web facts, each with a source link (when the search finds them)"],
    ["Data normalization", "Manual and easy to miss things", "Automatic, and logged line by line"],
    ["Numbers", "Depend on your formulas", "Computed in code, never by the AI"],
    ["Honest charts", "Depend on your care", "Zero-based bars, disclosed filters, partial months excluded, personal data refused"],
    ["Citations and traceability", "Hard to maintain", "Every web fact has a link and date; every number is marked as yours or from the web"],
    ["Time to first insight", "Hours to days", "Minutes (free-tier rate limits can slow it down)"],
    ["Ease of use", "Tool setup and training", "Guided steps and plain-language edits"],
], columns=["Feature", "DIY (build your own)", "MarketLens AI"])
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def split_sections(md):
    out, cur = {}, None
    for line in (md or "").splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def find_section(md, keys):
    for h, body in split_sections(md).items():
        if any(k in h.lower() for k in keys):
            return body
    return ""


def bullets(text):
    return [l[2:].strip() for l in (text or "").splitlines() if l.startswith("- ")]


def to_xlsx(df):
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()


def title_of(res):
    c = res.get("ctx", {})
    base = c.get("domain") or res.get("btype", "").replace("_", " ").title() or "Research"
    base = base.title() if base.islower() else base
    return f"{base} · {c['place']}" if c.get("place") else base


def _domain(url):
    try:
        return (urlparse(str(url)).netloc or "").lower().removeprefix("www.")
    except Exception:
        return ""


def _source_records(res):
    """Combine retriever sources and fact-level links without inventing metadata."""
    facts = res.get("facts") or []
    fact_by_url = {}
    for fact in facts:
        url = str(fact.get("source") or "").strip()
        if url:
            fact_by_url.setdefault(url, []).append(fact)
    records, seen = [], set()
    for source in ((res.get("research") or {}).get("sources") or []):
        url = str(source.get("url") or "").strip()
        if not url or url in seen or urlparse(url).scheme not in ("http", "https"):
            continue
        seen.add(url)
        attached = fact_by_url.get(url, [])
        records.append({"title": source.get("title") or _domain(url) or "Source", "url": url,
                        "facts": attached, "retrieved": next((f.get("date") for f in attached if f.get("date")), None)})
    for url, attached in fact_by_url.items():
        if url in seen or urlparse(url).scheme not in ("http", "https"):
            continue
        seen.add(url)
        labels = ", ".join(str(f.get("metric") or "evidence") for f in attached[:2])
        records.append({"title": labels or _domain(url) or "Source", "url": url, "facts": attached,
                        "retrieved": next((f.get("date") for f in attached if f.get("date")), None)})
    return records


def _render_report_with_citations(md, facts):
    by_id = {str(f.get("id")): str(f.get("source") or "") for f in (facts or []) if f.get("id") is not None}
    def replace(match):
        fid = match.group(1)
        url = by_id.get(fid, "")
        if urlparse(url).scheme not in ("http", "https"):
            return match.group(0)
        return f"[Web #{fid}]({url})"
    return re.sub(r"\[Web\s+#(\d+)\]", replace, md or "")


def header_card(res, S):
    L, c = D.look_of(S.spec), res.get("ctx", {})
    data = ("Live + uploaded" if res.get("facts") else "Uploaded data") if res.get("mode") == "data" else "Live web research"
    chips = "".join(f'<span style="background:{L["bg"]};border:1px solid {L["border"]};border-radius:999px;padding:5px 11px;font-size:11px;margin:5px 6px 0 0;color:{L["text"]}">{html.escape(k)} <b>{html.escape(str(v))}</b></span>'
                    for k, v in (("Industry", c.get("domain") or res.get("btype", "Not stated")), ("Role", c.get("role", "Not stated")),
                                 ("Region", c.get("place") or "Not stated"), ("Evidence", data)))
    st.markdown(f'<div style="background:linear-gradient(125deg,{L["card"]},{L["bg"]});color:{L["text"]};border:1px solid {L["border"]};border-radius:17px;padding:20px 22px;margin:10px 0 20px;font-family:{L["font"]}">'
                f'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap"><div><div style="font-size:10px;letter-spacing:.13em;text-transform:uppercase;color:{L["muted"]};font-weight:800;margin-bottom:6px">Research workspace</div>'
                f'<div style="font-size:25px;font-weight:800;letter-spacing:-.03em">{html.escape(title_of(res))}</div><div style="font-size:12px;color:{L["muted"]};margin-top:5px">Evidence-led market intelligence · {datetime.date.today().strftime("%b %d, %Y")}</div></div>'
                f'<span style="background:rgba(21,128,61,.1);border:1px solid rgba(21,128,61,.3);color:#15803D;border-radius:999px;padding:6px 10px;font-size:11px;font-weight:700">● RESEARCH READY</span></div>'
                f'<div style="display:flex;flex-wrap:wrap;margin-top:12px">{chips}</div></div>', unsafe_allow_html=True)


def insights_strip(md, L):
    items = bullets(find_section(md, ("summary",)))[:3]
    if not items:
        return
    pal = looks.palette_for(L)
    st.markdown("**Key findings · AI-written from available evidence**")
    cols = st.columns(len(items), gap="small")
    for i, item in enumerate(items):
        with cols[i]:
            st.markdown(f'<div style="background:{L["card"]};color:{L["text"]};border:1px solid {L["border"]};border-left:3px solid {pal[i % len(pal)]};'
                        f'border-radius:12px;padding:14px 15px;font-size:13px;line-height:1.55;min-height:112px;font-family:{L["font"]}">{html.escape(item)}</div>',
                        unsafe_allow_html=True)
    st.caption("Interpretation generated by the AI. The full report and source links are available in the other workspace tabs.")


def sources_block(res, key_prefix="sources"):
    records = _source_records(res)
    facts = res.get("facts") or []
    st.markdown("### Evidence library")
    st.markdown('<div class="ml-callout">Uploaded data and external web evidence are separate. A fact is displayed here only when the research pipeline extracted it from a linked source. Source publication dates are not provided by the current retriever unless explicitly recorded.</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1.5, 1, 1], gap="small")
    query = c1.text_input("Search sources and facts", placeholder="Search title, domain, or metric", key=f"{key_prefix}_search")
    domains = sorted({_domain(r["url"]) for r in records if _domain(r["url"])})
    selected_domain = c2.selectbox("Domain", ["All domains"] + domains, key=f"{key_prefix}_domain")
    sort_by = c3.selectbox("Sort by", ["Most facts", "Domain A–Z", "Title A–Z"], key=f"{key_prefix}_sort")
    filtered = []
    for record in records:
        text = " ".join([record["title"], _domain(record["url"]), " ".join(str(f.get("metric", "")) for f in record["facts"]) ]).lower()
        if query and query.lower() not in text:
            continue
        if selected_domain != "All domains" and _domain(record["url"]) != selected_domain:
            continue
        filtered.append(record)
    if sort_by == "Domain A–Z":
        filtered.sort(key=lambda r: _domain(r["url"]))
    elif sort_by == "Title A–Z":
        filtered.sort(key=lambda r: str(r["title"]).lower())
    else:
        filtered.sort(key=lambda r: len(r["facts"]), reverse=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("Sources read", len(records))
    m2.metric("Facts extracted", len(facts))
    m3.metric("Research gaps", len(res.get("unfetched") or []))
    if not filtered:
        st.info("No source matches those filters. Clear the search or check the run's research gaps below.")
    for i, record in enumerate(filtered):
        domain = _domain(record["url"]) or "External source"
        safe_url = html.escape(record["url"], quote=True)
        safe_title = html.escape(str(record["title"] or domain))
        retrieved = record.get("retrieved") or "Not timestamped by retriever"
        st.markdown(f'<div style="background:#F2F4F6;border:1px solid #C4C5D7;border-radius:13px;padding:14px 16px;margin:9px 0 4px">'
                    f'<div style="display:flex;align-items:center;gap:10px"><div style="width:34px;height:34px;border-radius:10px;background:#ECEEF0;color:#0037B0;display:grid;place-items:center;font-size:11px;font-weight:800">WEB</div>'
                    f'<div style="flex:1;min-width:0"><div style="font-size:13px;font-weight:700;color:#191C1E">{safe_title}</div><div style="font-size:10px;color:#434655;margin-top:3px">{html.escape(domain)} · Retrieved: {html.escape(str(retrieved))}</div></div>'
                    f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer" style="color:#0037B0;font-size:11px;font-weight:700;text-decoration:none">Open source ↗</a></div></div>', unsafe_allow_html=True)
        if record["facts"]:
            with st.expander(f"{len(record['facts'])} extracted fact(s) · {domain}", expanded=False):
                for fact in record["facts"]:
                    conf = fact.get("confidence")
                    confidence = f" · model confidence {float(conf):.0%}" if conf is not None else ""
                    st.markdown(f"**{fact.get('metric', 'Evidence').title()}:** {fact.get('value', 'Not recorded')}")
                    st.caption(f"Retrieved {fact.get('date') or 'date not recorded'}{confidence}")
        else:
            st.caption("The source was read, but no structured fact was associated with it in the final output.")
    if facts and not records:
        st.dataframe(pd.DataFrame(facts), hide_index=True, use_container_width=True)
    if res.get("unfetched"):
        with st.expander(f"Research gaps · {len(res['unfetched'])} item(s) not found or not retrievable", expanded=True):
            st.markdown("These items were not filled with estimates.")
            for item in res["unfetched"]:
                st.write(f"• {item}")
    if res.get("trace"):
        with st.expander("Agent trace", expanded=False):
            for line in res["trace"]:
                st.write(line)


def section_text(res, S, name):
    body = find_section(S.report, KEYS.get(name, (name.lower(),)))
    if body:
        st.markdown(_render_report_with_citations(body, res.get("facts")), unsafe_allow_html=False)
    else:
        st.info(f"The report has no content for '{name}'. The missing section is not populated with an estimate.")


def _quality_view(res, S, df, compact=False):
    if res.get("mode") != "data" or not len(df.columns):
        st.info("Data-quality checks apply to uploaded datasets. This run used web-only research, so there is no uploaded table to normalize.")
        return
    q = res.get("quality") or {}
    if not q:
        q = {"original_rows": len(df), "processed_rows": len(df), "original_columns": len(df.columns),
             "processed_columns": len(df.columns), "processed_missing_cells": int(df.isna().sum().sum()),
             "processed_duplicate_rows": int(df.duplicated().sum()), "missing_by_column": {str(c): int(df[c].isna().sum()) for c in df.columns if df[c].isna().sum()}}
    upload = res.get("upload") or {}
    st.markdown("### Data quality overview")
    if upload:
        st.caption(f"Uploaded file: {upload.get('name', 'File')} · {upload.get('format', 'FILE')} · {upload.get('size', 0) / 1024:,.0f} KB")
    metrics = [
        ("Original rows", q.get("original_rows", len(df)), None),
        ("Processed rows", q.get("processed_rows", len(df)), None),
        ("Columns", q.get("processed_columns", len(df.columns)), None),
        ("Missing cells after cleaning", q.get("processed_missing_cells", int(df.isna().sum().sum())), None),
        ("Duplicate rows removed", q.get("duplicate_rows_removed", 0), None),
    ]
    cols = st.columns(5 if not compact else 3, gap="small")
    for i, (label, value, delta) in enumerate(metrics):
        with cols[i % len(cols)]:
            st.metric(label, f"{int(value):,}")
    original_missing = q.get("original_missing_cells")
    original_missing_text = f"{int(original_missing):,}" if original_missing is not None else "not recorded"
    processed_missing_text = f"{int(q.get('processed_missing_cells', int(df.isna().sum().sum()))):,}"
    st.caption(f"Columns: {int(q.get('original_columns', len(df.columns))):,} originally → {int(q.get('processed_columns', len(df.columns))):,} processed · Missing cells: {original_missing_text} originally → {processed_missing_text} after cleaning")
    st.markdown("#### Integrity checks")
    checks = []
    dup_after = int(q.get("processed_duplicate_rows", df.duplicated().sum()))
    missing_after = int(q.get("processed_missing_cells", df.isna().sum().sum()))
    checks.append(("Duplicate records", "PASS" if dup_after == 0 else "WARNING", "No exact duplicate rows remain after cleaning." if dup_after == 0 else f"{dup_after:,} exact duplicate rows remain."))
    checks.append(("Missing values", "PASS" if missing_after == 0 else "WARNING", "No missing cells remain in the processed table." if missing_after == 0 else f"{missing_after:,} missing cells remain across the processed table."))
    pii_cols = [str(c) for c in df.columns if D.is_pii(c)]
    checks.append(("Sensitive-column charting guard", "WARNING" if pii_cols else "PASS", ("Potential personal-data columns excluded from charting: " + ", ".join(pii_cols)) if pii_cols else "No likely personal-identifier columns were detected by the dashboard guard."))
    for title, status, detail in checks:
        color = "#15803D" if status == "PASS" else "#B45309"
        st.markdown(f'<div style="display:flex;align-items:flex-start;gap:10px;padding:10px 12px;border-bottom:1px solid #C4C5D7"><span style="font-size:10px;font-weight:800;color:{color};border:1px solid {color}55;border-radius:999px;padding:4px 7px">{status}</span><div><div style="font-size:12px;font-weight:700;color:#191C1E">{html.escape(title)}</div><div style="font-size:11px;color:#434655;margin-top:3px">{html.escape(detail)}</div></div></div>', unsafe_allow_html=True)
    if q.get("missing_by_column"):
        st.markdown("#### Missing values by column")
        missing_df = pd.DataFrame([{"Column": c, "Missing cells": v, "Share of rows": f"{(v / max(1, len(df))):.1%}"} for c, v in q["missing_by_column"].items()])
        st.dataframe(missing_df, hide_index=True, use_container_width=True)
    with st.expander("Normalization and cleaning log", expanded=not compact):
        log = (res.get("clean_log") or []) + ["File conversion: " + n for n in (res.get("notes") or [])]
        if log:
            for line in log:
                st.write(f"• {line}")
        else:
            st.caption("The pipeline did not record any cleaning or conversion operations.")
    with st.expander("Processed table preview", expanded=not compact):
        st.dataframe(df.head(100), hide_index=True, use_container_width=True)
        st.caption(f"Previewing up to 100 of {len(df):,} processed rows and {len(df.columns):,} columns.")
    with st.expander("Dashboard integrity checks", expanded=False):
        for warning in D.ethics_review(df, S.spec):
            st.write(f"• {warning}")


def tab_dashboard(res, S, df):
    secs = SECTIONS_RESEARCH if res.get("mode") == "research" else SECTIONS_DATA
    L = D.look_of(S.spec)
    na, nb = st.columns([5, 1.7])
    with na:
        with st.container(key="secnav"):
            sec = st.radio("Dashboard sections", secs, horizontal=True, label_visibility="collapsed", key=f"nav_{S.run_id}")
    with nb:
        det = S.get("det_info") or {}
        st.caption("Business type · AI detected")
        st.markdown(f"**{det.get('type', res.get('btype', '')).replace('_', ' ').title()}** · {float(det.get('confidence', 0)):.0%} confidence")
    title = title_of(res)
    body = st.container()
    with body:
        if sec == "Overview":
            insights_strip(S.report, L)
            if res.get("mode") == "research":
                research_view.overview(res, S.spec, "canvas_dash", title)
            else:
                dash_ui.canvas(df, {**S.spec, "charts": S.spec["charts"][:4]}, "canvas_dash", title, bool(S.spec.get("explain")))
        elif res.get("mode") == "research":
            if sec == "Cited sources":
                sources_block(res, f"dash_{S.run_id}")
            else:
                if sec == "Competitors":
                    comps = (res.get("research") or {}).get("competitors", [])
                    research_view.competitor_table(comps)
                    chart = research_view.donut(comps, D.theme_ctx(S.spec))
                    if chart is not None:
                        st.altair_chart(chart, theme=None, use_container_width=True)
                if sec == "Market size" and res.get("facts"):
                    st.dataframe(pd.DataFrame(res["facts"]), hide_index=True, use_container_width=True)
                section_text(res, S, sec)
        elif sec in ("Trends", "Breakdowns"):
            is_trend = lambda c: c["type"] == "line" or c.get("freq") in ("month", "weekday")
            selected = [c for c in S.spec["charts"] if (is_trend(c) if sec == "Trends" else not is_trend(c))]
            if selected:
                dash_ui.canvas(df, {**S.spec, "kpis": [], "charts": selected}, "canvas_dash", title, bool(S.spec.get("explain")))
            else:
                st.info(f"No {sec.lower()} charts are configured. Add one from Customize or Build & compare.")
        elif sec == "Insights":
            section_text(res, S, "Insights")
        elif sec == "Market context":
            section_text(res, S, "Market context")
            if res.get("facts"):
                st.dataframe(pd.DataFrame(res["facts"]), hide_index=True, use_container_width=True)
        elif sec == "Data quality":
            _quality_view(res, S, df, compact=True)
        else:
            sources_block(res, f"dash_{S.run_id}")
    export_row(res, S, df, title)


def export_row(res, S, df, title):
    st.markdown("---")
    st.markdown("**Export and workspace**")
    L, sub = D.look_of(S.spec), D.subtitle(S.spec)
    cols = st.columns(4, gap="small")
    if exports.pdf_available():
        cols[0].download_button("↓ Report · PDF", lambda: exports.report_pdf(S.report, title), "marketlens-report.pdf", mime="application/pdf", key="dl_pdf")
    else:
        cols[0].download_button("↓ Report · HTML", lambda: exports.report_html(S.report, title, L, sub), "marketlens-report.html", mime="text/html", key="dl_rep_html")
        cols[0].caption("Print the HTML report to save as PDF.")
    if len(df.columns):
        cols[1].download_button("↓ Data · CSV", lambda: df.to_csv(index=False), "marketlens-data.csv", mime="text/csv", key="dl_csv")
        if len(df) <= 1_000_000:
            cols[1].download_button("↓ Data · Excel", lambda: to_xlsx(df), "marketlens-data.xlsx", mime=XLSX_MIME, key="dl_xlsx")
    else:
        cols[1].caption("No uploaded table in this web-only research.")
    if cols[2].button("Save workspace", key="save_ws"):
        folder = exports.save_workspace(f"{title} {datetime.date.today().isoformat()}", S)
        cols[2].success(f"Saved locally: {folder}")
    if res.get("mode") == "data" and S.spec.get("charts"):
        cols[3].download_button("↓ Dashboard · HTML", lambda: D.export_html(df, S.spec, title, S.report), "marketlens-dashboard.html", mime="text/html", key="dl_dash")
    else:
        cols[3].download_button("↓ Share · HTML report", lambda: exports.report_html(S.report, title, L, sub), "marketlens-share.html", mime="text/html", key="dl_share")
    st.caption("Exports contain the current research output. A live share link requires a deployed app; workspaces are local files.")


def tab_report(res, S, df):
    title = title_of(res)
    st.markdown('<div class="ml-eyebrow">Research publication</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="font:800 27px Space Grotesk,sans-serif;letter-spacing:-.04em;color:#191C1E">{html.escape(title)} · Research report</div>', unsafe_allow_html=True)
    st.caption("Citations are clickable where the source link is available. Estimates and unsupported details are not added by this viewer.")
    for key, label in (("summary", "Clean summary"), ("insights", "Key insights")):
        if S.get("extras", {}).get(key):
            with st.expander(label, expanded=(key == "summary")):
                st.markdown(_render_report_with_citations(S.extras[key], res.get("facts")))
    st.markdown(_render_report_with_citations(S.report, res.get("facts")))
    L, sub = D.look_of(S.spec), D.subtitle(S.spec)
    a, b, c = st.columns(3)
    a.download_button("Download Markdown", S.report, "marketlens-report.md", key="rep_md")
    b.download_button("Download HTML", lambda: exports.report_html(S.report, title, L, sub), "marketlens-report.html", mime="text/html", key="rep_html")
    if exports.pdf_available():
        c.download_button("Download PDF", lambda: exports.report_pdf(S.report, title), "marketlens-report.pdf", mime="application/pdf", key="rep_pdf")
    else:
        c.caption("PDF export needs fpdf2 and a compatible system font; use HTML and print to PDF otherwise.")


def tab_data(res, S, df):
    _quality_view(res, S, df)


def tab_build(res, S, df, btype):
    with st.expander("How the recommendation is evaluated", expanded=False):
        st.dataframe(WHY, hide_index=True, use_container_width=True)
        st.markdown("**Limits:** the comparison evaluates analytical coverage, not business performance. Web search and free-tier AI availability can affect research completeness.")
    dash_ui.render_build(res, btype)


def render(S):
    res, df = S.res, S.res["df"]
    btype = res.get("btype", "")
    wizard.brand()
    title = title_of(res)
    left, right, action = st.columns([4.2, 1.2, 1.2], gap="small")
    with left:
        st.markdown(f'<div style="font:800 20px Space Grotesk,sans-serif;color:#191C1E;letter-spacing:-.03em">{html.escape(title)}</div><div style="color:#434655;font-size:11px;margin-top:3px">Research workspace · {"Uploaded + web evidence" if res.get("mode") == "data" and res.get("facts") else ("Uploaded data" if res.get("mode") == "data" else "Web-only research")}</div>', unsafe_allow_html=True)
    with right:
        if st.button("＋ New research", key="new_research", use_container_width=True):
            S.stage, S.step = "wizard", 2
            st.rerun()
    with action:
        if st.button("Start over", key="start_over", use_container_width=True):
            S.clear()
            st.rerun()
    header_card(res, S)
    t1, t2, t3, t4, t5, t6 = st.tabs(["Overview", "Research report", "Evidence", "Data quality", "Customize", "Build & compare"])
    with t1:
        tab_dashboard(res, S, df)
    with t2:
        tab_report(res, S, df)
    with t3:
        sources_block(res, f"sources_tab_{S.run_id}")
    with t4:
        tab_data(res, S, df)
    with t5:
        dash_ui.render(res, btype)
    with t6:
        tab_build(res, S, df, btype)
