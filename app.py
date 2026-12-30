import streamlit as st
import wizard
import jobs
import results_ui
import exports
import dashboard as D

st.set_page_config(page_title="MarketLens AI", layout="wide", initial_sidebar_state="collapsed")
wizard.css()
S = st.session_state
if "stage" not in S:
    S.stage, S.step, S.wiz, S.file, S.run_id = "welcome", 1, dict(wizard.DEFAULT_WIZ), None, 0

if S.stage == "welcome":
    wizard.welcome(S)
elif S.stage == "wizard":
    wizard.run_step(S)
elif S.stage == "running":
    jobs.run(S)
elif S.stage == "open_ws":
    try:
        res, meta = exports.load_workspace(S.open_ws)
        S.res, S.spec, S.report = res, meta["spec"], meta["report"]
        S.mine = meta.get("mine") or D.blank_spec(meta["spec"])
        S.extras, S.det_info = meta.get("extras", {}), meta.get("det")
        S.undo, S.chat, S.compare, S.review = [], [], None, None
        S.run_id = S.get("run_id", 0) + 1
        S.stage = "results"
        st.rerun()
    except Exception as e:
        st.error(f"This workspace could not be opened: {e}")
        if st.button("Back", key="ws_back"):
            S.stage = "welcome"
            st.rerun()
else:
    results_ui.render(S)
