"""Streamlit views: the dashboard, recommended charts, the chat, and the 'Build your charts' tab."""
import hashlib
import json
import copy
import pandas as pd
import streamlit as st
import dashboard as D
import looks
import studio
import research_view
import exports

TYPE_LABEL = {"bar": "Vertical bars", "hbar": "Horizontal bars", "line": "Line over time", "hist": "Histogram (distribution)"}
SORT_LABEL = {"desc": "Largest first", "asc": "Smallest first", "none": "Original order"}
OP_LABEL = {"equals": "is", "not_equals": "is not", "gte": "is at least (or on/after)", "lte": "is at most (or on/before)"}
OPS_BY_KIND = {"cat": ["equals", "not_equals"], "num": ["gte", "lte", "equals"], "date": ["gte", "lte"]}
KPI_LABEL = {"sum": "Total (sum)", "mean": "Average", "median": "Median", "min": "Smallest value", "max": "Largest value",
             "count": "Number of records", "nunique": "Number of distinct values", "top_share": "Share of the biggest group",
             "ratio": "Ratio of two totals (for example a margin)", "mom_change": "Latest month versus the month before",
             "yoy_change": "Last 12 months versus the 12 before"}


def _hid(s):
    return hashlib.md5(s.encode()).hexdigest()[:8]


def _push_undo(S):
    S.undo.append({"spec": S.spec, "report": S.report})
    S.undo = S.undo[-15:]


def _apply(S, df, ops):
    """Apply edits to the recommended dashboard, with Undo."""
    new, done, refused, _ = D.apply_ops(S.spec, ops, df)
    if done:
        _push_undo(S)
        S.spec = new
        S.chat.append({"role": "assistant", "content": "**Changes made**\n" + "\n".join(f"- {d}" for d in done)})
    else:
        S.chat.append({"role": "assistant", "content": "Nothing was changed: " + "; ".join(refused)})
    st.rerun()


# ---------- drawing a dashboard ----------
def _kpi_grid(df, spec, explain, scope, remove=None):
    ctx, cnt = D.theme_ctx(spec), len(spec["kpis"])
    n = max(1, cnt if cnt <= 5 else (3 if cnt == 6 else 4))
    for i, k in enumerate(spec["kpis"]):
        if i % n == 0:
            cols = st.columns(n)
        r = D.compute_kpi(df, k, spec)
        tip = " ".join(x for x in ((D.why_for(k) if explain else ""), r["note"]) if x) or None
        with cols[i % n]:
            with st.container(key=f"kpi_{scope}_{i}"):
                st.metric(r["label"], r["value"], r["delta"], delta_color=r["delta_color"], help=tip)
                if r.get("status"):
                    color = ctx["positive"] if r.get("status_positive") else ctx["negative"]
                    arrow = "&#9650;" if r.get("status_positive") else "&#9660;"
                    st.markdown(f'<span style="color:{color};font-weight:600">{arrow} {r["status"]}</span>', unsafe_allow_html=True)
                if remove and st.button("Remove", key=f"rm_{scope}_{k['id']}"):
                    remove("kpi", k["id"])


def _chart_grid(df, spec, explain, scope, remove=None):
    lay, ctx = D.look_of(spec)["layout"], D.theme_ctx(spec)
    n, charts = lay["chart_cols"], spec["charts"]

    def draw(c, idx):
        chart, notes = D.build_chart(df, c, ctx, idx)
        if chart is None:
            st.warning(f"'{c.get('title') or D.auto_title(c)}' has no data to show. " + " ".join(notes))
            return
        st.altair_chart(chart, theme=None)
        if explain:
            st.caption("Why it is here: " + D.why_for(c))
        for x in notes:
            st.caption(x)
        if remove and st.button("Remove this chart", key=f"rm_{scope}_{c['id']}"):
            remove("chart", c["id"])
    start = 0
    if lay["hero"] and len(charts) >= 3:
        draw(charts[0], 0)
        start = 1
    for j, c in enumerate(charts[start:]):
        if j % n == 0:
            cols = st.columns(n)
        with cols[j % n]:
            draw(c, start + j)


def canvas(df, spec, scope, title, explain, remove=None):
    L = D.look_of(spec)
    st.markdown(looks.look_css(L, scope), unsafe_allow_html=True)
    with st.container(key=scope):
        st.markdown(looks.header_html(L, title, D.subtitle(spec), spec.get("headline") or ""), unsafe_allow_html=True)
        if spec["kpis"]:
            _kpi_grid(df, spec, explain, scope, remove)
        if spec["charts"]:
            _chart_grid(df, spec, explain, scope, remove)
        if not spec["kpis"] and not spec["charts"]:
            st.info("Nothing here yet.")


def _recommended(df, res, S):
    sugg = D.suggest(df, S.spec, res["stats"])
    if not sugg:
        return
    ctx = D.theme_ctx(S.spec)
    with st.expander("Recommended extras (with preview)", expanded=False):
        charts = [s for s in sugg if s["op"]["op"] == "add_chart"][:4]
        for i, s in enumerate(charts):
            if i % 2 == 0:
                cols = st.columns(2)
            with cols[i % 2]:
                try:
                    chart, _ = D.build_chart(df, D.clean_chart(s["op"], df), ctx, i)
                except ValueError:
                    continue
                st.markdown(f"**{s['label']}**")
                if chart is not None:
                    st.altair_chart(chart, theme=None)
                if st.button("Add to dashboard", key="rec_" + _hid(s["label"])):
                    _apply(S, df, [s["op"]])
        for s in [s for s in sugg if s["op"]["op"] == "add_kpi"]:
            if st.button(f"Add KPI: {s['label']}", key="rec_" + _hid(s["label"])):
                _apply(S, df, [s["op"]])


def render(res, btype):
    S, df = st.session_state, res["df"]
    left, right = st.columns([3, 2], gap="large")
    with left:
        c1, c2, c3 = st.columns([2, 1, 1])
        names, cur = [l["name"] for l in looks.LOOKS], D.look_of(S.spec)["name"]
        pick = c1.selectbox("Look", names, index=names.index(cur) if cur in names else 0, key=f"look_{S.run_id}_{cur}")
        if pick != cur:
            _apply(S, df, [{"op": "set_look", "name": pick}])
        if c2.button("Shuffle look"):
            _apply(S, df, [{"op": "shuffle_look"}])
        explain = c3.toggle("Explain each item", value=bool(S.spec.get("explain")), key=f"explain_{S.run_id}")
        title = f"{btype.replace('_', ' ').title()} dashboard"
        if res.get("mode") == "research":
            research_view.overview(res, S.spec, "canvas_edit", title)
            st.caption("Every figure here comes from a linked source. Ask the chat to change the look or edit the written report.")
        else:
            canvas(df, S.spec, "canvas_edit", title, explain)
            st.caption(f"Source: your uploaded data, {len(df):,} rows after cleaning. Web facts are listed separately under Sources.")
            _recommended(df, res, S)
            with st.expander("Integrity checks"):
                for w in D.ethics_review(df, S.spec):
                    st.write("- " + w)
            spec_now = S.spec
            st.download_button("Download dashboard (.html)", lambda: D.export_html(df, spec_now, title), "dashboard_edit.html",
                               mime="text/html", key="dl_dash_edit")
    with right:
        st.subheader("Edit with chat")
        st.caption("Ask for charts, KPIs, a currency, a different look (for example 'change the theme to black'), or changes to the written report.")
        box = st.container(height=440)
        for m in S.chat:
            box.chat_message(m["role"]).markdown(m["content"])
        msg = st.chat_input("For example: change the theme to black, or add revenue by category", key="dash_chat")
        if msg:
            S.chat.append({"role": "user", "content": msg})
            with st.spinner("Working on it..."):
                out = D.handle_message(msg, S.spec, S.report, df, res, S.chat[:-1])
            if out["changed"]:
                _push_undo(S)
                S.spec, S.report = out["spec"], out["report"]
            S.chat.append({"role": "assistant", "content": out["reply"]})
            st.rerun()
        b1, b2 = st.columns(2)
        if b1.button("Undo last change", disabled=not S.undo):
            snap = S.undo.pop()
            S.spec, S.report = snap["spec"], snap["report"]
            st.rerun()
        if b2.button("Reset dashboard"):
            _push_undo(S)
            meta = S.spec.get("meta", {})
            S.spec = (D.empty_spec(meta.get("role", ""), meta) if res.get("mode") == "research"
                      else D.default_spec(df, res["stats"], btype, meta.get("role", "")))
            S.spec["meta"] = meta
            st.rerun()


# ---------- the sixth tab: build your own and compare ----------
def _add_to(S, df, op, target):
    if target == "Recommended dashboard":
        _apply(S, df, [op])
        return
    new, done, refused, _ = D.apply_ops(S.mine, [op], df)
    if done:
        _push_mine_undo(S)
        S.mine = new
    S.build_msg = ("Added to your dashboard: " + done[0]) if done else ("Not added: " + "; ".join(refused))
    st.rerun()


def _builder(df, S, target, ctx):
    cols = [c for c in df.columns if not D.is_pii(c)]
    kinds = {c: D.kind_of(df[c]) for c in cols}
    nums = [c for c in cols if kinds[c] == "num"]
    with st.expander("Build a chart", expanded=True):
        st.caption("Choose the columns, add filters, and check the preview. Nothing is added until you click the button.")
        a, b, c3 = st.columns(3)
        ctype = a.selectbox("Chart type", list(TYPE_LABEL), format_func=TYPE_LABEL.get, key="cb_type")
        x = b.selectbox("X axis (groups, dates, or a number for a histogram)", cols, key="cb_x")
        y = c3.selectbox("What to measure (Y)", ["(count of records)"] + nums, key="cb_y", disabled=(ctype == "hist"))
        agg = a.selectbox("Calculation", ["sum", "mean", "median", "count"], key="cb_agg", disabled=(ctype == "hist" or y == "(count of records)"))
        top_n = b.slider("Max groups shown", 3, 20, 8, key="cb_top")
        sort = c3.selectbox("Order", list(SORT_LABEL), format_func=SORT_LABEL.get, key="cb_sort")
        freq = st.radio("Group dates by", ["month", "weekday"], horizontal=True, key="cb_freq") if kinds[x] == "date" else None
        zero = st.checkbox("Start the vertical axis at zero (recommended)", True, key="cb_zero")
        title = st.text_input("Title (optional)", key="cb_title")
        st.markdown("**Filters (optional)**")
        filters = []
        for i in range(3):
            f1, f2, f3 = st.columns([2, 2, 3])
            fc = f1.selectbox(f"Filter {i + 1}", ["(none)"] + cols, key=f"cb_fc{i}")
            if fc == "(none)":
                continue
            k = kinds[fc]
            op = f2.selectbox("Condition", OPS_BY_KIND[k], format_func=OP_LABEL.get, key=f"cb_fo{i}_{fc}")
            if k == "cat":
                vals = sorted(df[fc].dropna().astype(str).unique().tolist())
                val = f3.selectbox("Value", vals, key=f"cb_fv{i}_{fc}") if 0 < len(vals) <= 300 else f3.text_input("Value", key=f"cb_fv{i}_{fc}")
            elif k == "num":
                med = df[fc].median()
                val = f3.number_input("Value", value=float(med) if med == med else 0.0, key=f"cb_fv{i}_{fc}")
            else:
                val = str(f3.date_input("Value", value=df[fc].min().date(), key=f"cb_fv{i}_{fc}"))
            filters.append({"column": fc, "op": op, "value": val})
        yv = None if (ctype == "hist" or y == "(count of records)") else y
        spec_c = {"type": ctype, "x": x, "y": yv, "agg": agg if yv else "count", "title": title, "top_n": top_n,
                  "sort": sort, "freq": freq, "zero_baseline": zero, "filters": filters}
        ok = False
        st.markdown("**Preview**")
        try:
            chart, notes = D.build_chart(df, D.clean_chart(spec_c, df), ctx)
            if chart is None:
                st.warning(" ".join(notes) or "Nothing to show for this selection.")
            else:
                st.altair_chart(chart, theme=None)
                ok = True
            for n in notes:
                st.caption(n)
        except ValueError as e:
            st.info(f"This combination does not work yet: {e}")
        if st.button(f"Add chart to: {target}", disabled=not ok, key="cb_add"):
            _add_to(S, df, {"op": "add_chart", **spec_c}, target)


def _kpi_builder(df, S, target):
    cols = [c for c in df.columns if not D.is_pii(c)]
    nums = [c for c in cols if D.kind_of(df[c]) == "num"]
    cats = [c for c in cols if D.kind_of(df[c]) == "cat"]
    with st.expander("Build a KPI"):
        metric = st.selectbox("What to calculate", list(KPI_LABEL), format_func=KPI_LABEL.get, key="kb_metric")
        pool = cols if metric == "nunique" else nums
        if metric not in ("count",) and not pool:
            st.info("This KPI needs a numeric column, and this data has none.")
            return
        col = col2 = dim = None
        if metric != "count":
            col = st.selectbox("Column", pool, key="kb_col")
        if metric == "ratio":
            col2 = st.selectbox("Divide by", nums, key="kb_col2")
        if metric == "top_share":
            if not cats:
                st.info("This KPI needs a column of groups (text), and this data has none.")
                return
            dim = st.selectbox("Groups", cats, key="kb_dim")
        label = st.text_input("Label (optional)", key="kb_label")
        k = {"metric": metric, "column": col, "column2": col2, "dim": dim, "label": label}
        ok = False
        try:
            kk = D.clean_kpi(k, df, (S.spec.get("currency") or ""))
            r = D.compute_kpi(df, {**kk, "id": "tmp"}, S.spec)
            st.metric(r["label"], r["value"], r["delta"], delta_color=r["delta_color"], help=r["note"] or None)
            ok = True
        except ValueError as e:
            st.info(f"This KPI does not work yet: {e}")
        if st.button(f"Add KPI to: {target}", disabled=not ok, key="kb_add"):
            _add_to(S, df, {"op": "add_kpi", **k}, target)


def _push_mine_undo(S):
    history = S.get("mine_undo", [])
    history.append(copy.deepcopy(S.mine))
    S.mine_undo = history[-20:]
    S.mine_redo = []


def _remove_mine(S, df):
    def remove(kind, item_id):
        new, done, _, _ = D.apply_ops(S.mine, [{"op": "remove_chart" if kind == "chart" else "remove_kpi", "ref": item_id}], df)
        if done:
            _push_mine_undo(S)
            S.mine = new
        st.rerun()
    return remove


def _move_mine(S, kind, item_id, direction):
    key = "charts" if kind == "chart" else "kpis"
    items = list(S.mine.get(key, []))
    index = next((i for i, item in enumerate(items) if item.get("id") == item_id), None)
    if index is None:
        return
    target = index + direction
    if target < 0 or target >= len(items):
        return
    _push_mine_undo(S)
    items[index], items[target] = items[target], items[index]
    S.mine[key] = items
    st.rerun()


def _compare(df, S, res):
    st.subheader("Compare with the recommended dashboard")
    if not S.mine["charts"] and not S.mine["kpis"]:
        st.info("Add a few charts or KPIs to your dashboard first, then compare it with the recommended one.")
        return
    stamp = json.dumps([S.mine["charts"], S.mine["kpis"], S.spec["charts"], S.spec["kpis"]], sort_keys=True, default=str)
    if st.button("Compare now", type="primary"):
        S.compare, S.compare_stamp, S.review = studio.compare_dashboards(S.mine, S.spec, df), stamp, None
    cmp_ = S.get("compare")
    if not cmp_:
        return
    if S.get("compare_stamp") != stamp:
        st.warning("One of the dashboards changed since this comparison. Click Compare now to refresh it.")
    st.metric("Coverage of the recommended essentials", f"{cmp_['score']}%",
              help="Weighted: core items count 3, helpful 2, optional 1. A lower score is not a verdict on quality, only on what is missing.")
    table = pd.DataFrame([{"Area": r["area"], "Level": r["level"], "Recommended": "Yes", "Yours": "Yes" if r["mine"] else "Missing",
                           "Why it matters": r["why"]} for r in cmp_["rows"]])
    st.dataframe(table, hide_index=True)
    left, right = st.columns(2)
    with left:
        st.markdown("**Where yours goes further**")
        st.write("\n".join(f"- {e}" for e in cmp_["extras"]) if cmp_["extras"] else "Nothing extra beyond the recommended set.")
    with right:
        st.markdown("**Integrity checks on yours**")
        st.write("\n".join(f"- {w}" for w in cmp_["mine_checks"]) or "No issues found.")
    st.caption(f"The recommended dashboard passes the same checks, with {len(cmp_['ours_checks'])} notes shown on its own tab. "
               "These are design principles, not guarantees. You can still change anything in the recommended dashboard by chat.")
    st.markdown("#### Side-by-side dashboard review")
    left, right = st.columns(2, gap="medium")
    with left:
        st.markdown("**Your dashboard**")
        canvas(df, S.mine, "compare_mine", "Your dashboard", False)
    with right:
        st.markdown("**Recommended dashboard**")
        canvas(df, S.spec, "compare_recommended", "Recommended", bool(S.spec.get("explain")))
    ctxinfo = res.get("ctx", {})
    if st.button("Ask the AI to review mine against my question"):
        try:
            with st.spinner("Reviewing..."):
                S.review = studio.ai_review(S.mine, S.spec, ctxinfo.get("role", ""), ctxinfo.get("question", ""))
        except Exception as e:
            st.error(f"The review could not run ({str(e)[:90]}). Please try again in a minute.")
    rv = S.get("review")
    if rv:
        st.markdown(f"**Verdict:** {rv['verdict']}")
        for m in rv["missing"]:
            st.write(f"- **Missing:** {m.get('item', '')}. {m.get('why', '')}")
        for s in rv["strengths"]:
            st.write(f"- **Strength:** {s}")
        for s in rv["risks"]:
            st.write(f"- **Risk:** {s}")


def render_build(res, btype):
    S, df = st.session_state, res["df"]
    if "mine_undo" not in S:
        S.mine_undo = []
    if "mine_redo" not in S:
        S.mine_redo = []
    if not len(df.columns):
        st.info("Charts are built from data. This research used the web only, so there is no table to chart. "
                "Start a new research and upload a file, and this tab will let you build your own charts.")
        return
    st.caption("Make your own dashboard from scratch, then compare it with the recommended one to see what is missing and why it matters.")
    if S.get("build_msg"):
        st.success(S.pop("build_msg")) if S.get("build_msg", "").startswith("Added") else st.warning(S.pop("build_msg"))
    target = st.radio("Add new charts and KPIs to", ["My dashboard", "Recommended dashboard"], horizontal=True, key="build_target")
    ctx = D.theme_ctx(S.mine if target == "My dashboard" else S.spec)
    _builder(df, S, target, ctx)
    _kpi_builder(df, S, target)
    st.subheader("My dashboard")
    canvas(df, S.mine, "canvas_mine", "My dashboard", False, _remove_mine(S, df))
    with st.expander("Arrange cards and edit history", expanded=False):
        groups = [g for g in ("Charts", "KPIs") if S.mine.get(g.lower(), [])]
        if groups:
            kind_label = st.selectbox("Card type", groups, key="mine_reorder_kind")
            kind = "chart" if kind_label == "Charts" else "kpi"
            key = "charts" if kind == "chart" else "kpis"
            items = S.mine[key]
            labels = [f"{i+1}. {item.get('title') or item.get('label') or D.auto_title(item) if kind == 'chart' else item.get('label', 'KPI')}" for i, item in enumerate(items)]
            selected = st.selectbox("Select a card", range(len(items)), format_func=lambda n: labels[n], key="mine_reorder_item")
            up, down, _ = st.columns([1, 1, 3])
            item_id = items[selected]["id"]
            up.button("↑ Move up", disabled=selected == 0, key="mine_move_up", on_click=_move_mine, args=(S, kind, item_id, -1))
            down.button("↓ Move down", disabled=selected >= len(items) - 1, key="mine_move_down", on_click=_move_mine, args=(S, kind, item_id, 1))
        else:
            st.caption("Add a chart or KPI to enable card ordering.")
        undo, redo, _ = st.columns([1, 1, 3])
        if undo.button("Undo", disabled=not S.mine_undo, key="mine_undo_btn"):
            S.mine_redo.append(copy.deepcopy(S.mine))
            S.mine = S.mine_undo.pop()
            st.rerun()
        if redo.button("Redo", disabled=not S.mine_redo, key="mine_redo_btn"):
            S.mine_undo.append(copy.deepcopy(S.mine))
            S.mine = S.mine_redo.pop()
            st.rerun()
    _compare(df, S, res)
