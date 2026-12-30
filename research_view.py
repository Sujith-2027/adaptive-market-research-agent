"""The research-only dashboard: sourced KPI cards, a market share donut when the evidence supports it, and a competitor table."""
import altair as alt
import pandas as pd
import streamlit as st
import dashboard as D
import looks


def donut(comps, ctx):
    rows = [(c["competitor"], c["market_share_pct"]) for c in comps if c.get("market_share_pct") is not None]
    total = sum(v for _, v in rows)
    if len(rows) < 2 or total > 100.5:
        return None
    if total < 99.5:
        rows.append(("Others (remainder)", round(100 - total, 1)))
    data = pd.DataFrame(rows, columns=["name", "share"])
    return (alt.Chart(data).mark_arc(innerRadius=62)
            .encode(theta=alt.Theta("share:Q"),
                    color=alt.Color("name:N", scale=alt.Scale(range=looks.CATEGORICAL), legend=alt.Legend(title=None, labelColor=ctx["text"])),
                    tooltip=[alt.Tooltip("name:N", title="Company"), alt.Tooltip("share:Q", format=".1f", title="Share %")])
            .properties(height=280, title=alt.TitleParams("Market share (as reported by sources)", color=ctx["text"], anchor="start"))
            .configure(background=ctx["card"]).configure_view(stroke=None))


def competitor_table(comps):
    if not comps:
        st.info("No competitors with a traceable source were found.")
        return
    df = pd.DataFrame(comps).rename(columns={"competitor": "Competitor", "market_share_pct": "Market share %", "users": "Users",
                                             "revenue": "Revenue", "strengths": "Strengths", "weaknesses": "Weaknesses", "source": "Source"})
    st.dataframe(df, hide_index=True, column_config={"Source": st.column_config.LinkColumn()})


def short(v, n=30):
    v = str(v)
    return v if len(v) <= n else v[: n - 1] + "..."


def overview(res, spec, scope, title):
    L, ctx = D.look_of(spec), D.theme_ctx(spec)
    st.markdown(looks.look_css(L, scope), unsafe_allow_html=True)
    with st.container(key=scope):
        st.markdown(looks.header_html(L, title, D.subtitle(spec), spec.get("headline") or ""), unsafe_allow_html=True)
        facts, n = res["facts"][:4], L["layout"]["kpi_cols"]
        if facts:
            cols = st.columns(n)
            for i, f in enumerate(facts):
                with cols[i % n]:
                    st.metric(f["metric"].title(), short(f["value"]),
                              help=f"Source: {f['source']} (retrieved {f['date']}, model confidence {float(f['confidence']):.0%})")
        else:
            st.info("No sourced facts were found for this question. The Cited sources section shows what was searched.")
        comps = (res.get("research") or {}).get("competitors", [])
        chart = donut(comps, ctx)
        if chart is not None:
            st.altair_chart(chart, theme=None)
        elif comps:
            st.caption("A market share chart appears when at least two sourced shares are found and they add up to 100% or less.")
