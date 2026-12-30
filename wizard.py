"""MarketLens AI experience: landing page, guided research setup, and live workflow progress."""
import html
import streamlit as st
import looks
import loaders
import exports

BRAND = "MarketLens AI"
USE_CASES = [
    ("market_research", "Market Research", "Size, demand, growth and whitespace", "◉", "#0037B0", "How attractive is this market, and what is changing?"),
    ("competitor_analysis", "Competitor Analysis", "Positioning, players and differentiation", "◇", "#0037B0", "Who are the key players and how do they compete?"),
    ("feasibility", "Business Feasibility", "Viability, constraints and risks", "⌁", "#6B3700", "What would make this idea viable or difficult?"),
    ("product_research", "Product / Service Research", "Customer demand, pricing and features", "✳", "#B45309", "What do customers need, and what are they willing to pay?"),
    ("industry_deep_dive", "Industry Deep Dive", "Structure, regulation and innovation", "▦", "#0037B0", "What forces are shaping this industry?"),
    ("build_charts", "Build Your Charts", "Analyze your own uploaded dataset", "⌗", "#0037B0", "Which patterns and segments are present in my data?"),
]
AGENT_COLORS = ["#0037B0", "#0037B0", "#6B3700", "#B45309", "#0037B0"]
PROFESSIONS = ["Business owner / Founder", "Consultant", "Student", "Investor", "Marketing professional", "Product manager",
               "Analyst", "Engineer", "Researcher", "Other"]
LEVELS = ["CEO", "Manager", "Analyst", "Intern", "Other"]
DOMAINS = ["FinTech", "Retail and E-commerce", "Healthcare", "EdTech", "Logistics and Transport", "Food and Beverage",
           "Real Estate", "Manufacturing", "Energy", "Travel and Hospitality", "Media and Entertainment", "SaaS / Software", "Other"]
OUTPUTS = [("dashboard", "Interactive dashboard", "Explore sourced metrics and visualizations", "▥"),
           ("report", "Cited research report", "A structured, traceable research document", "≡"),
           ("summary", "Clean summary", "A concise decision-oriented overview", "✦"),
           ("data", "Normalized data", "The cleaned table in CSV or Excel", "▤"),
           ("insights", "Key insights", "Evidence-labelled findings and implications", "⌁"),
           ("charts", "Custom charts", "A workspace for building your own views", "⌗")]
AGENTS = [("Planner Agent", "Breaks the research question into specific sub-questions", "Planner"),
          ("Search Agent", "Finds relevant web sources and external facts", "Search"),
          ("Scraper Agent", "Reads source pages and structures evidence", "Scraper"),
          ("Analyst Agent", "Normalizes data and computes supported metrics", "Analyst"),
          ("Writer Agent", "Builds the cited report and dashboard", "Writer")]
STEP_NAMES = ["Welcome", "Use case", "Profile", "Research input", "Output & theme"]
DEFAULT_WIZ = {"use_case": "market_research", "place": "", "profession": "Business owner / Founder", "level": "Manager",
               "level_text": "", "domain_sel": "FinTech", "domain_text": "", "question": "", "fetch": True,
               "outputs": ["dashboard", "report", "data"], "theme": "Dark (Professional)", "accent": "#0037B0", "mode": "dark"}

CSS = r"""<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{--ml-bg:#F7F9FB;--ml-panel:#FFFFFF;--ml-elev:#F2F4F6;--ml-card:#F2F4F6;--ml-accent:#0037B0;--ml-accent2:#0037B0;--ml-cyan:#0037B0;--ml-text:#191C1E;--ml-muted:#434655;--ml-dim:#434655;--ml-border:#C4C5D7;}
html{scroll-behavior:smooth}
.stApp{background:var(--ml-bg);color:var(--ml-text);font-family:'Instrument Sans',Inter,ui-sans-serif,system-ui,sans-serif}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 76% -10%,rgba(0,55,176,.12),transparent 34%),var(--ml-bg)}
[data-testid="stHeader"]{background:rgba(247,249,251,.78)}
.block-container{max-width:1450px;padding-top:3.6rem;padding-bottom:3.5rem}
[data-testid="stMainBlockContainer"]{padding-left:clamp(1rem,3vw,3rem);padding-right:clamp(1rem,3vw,3rem)}
.stMarkdown,.stText,.stCaptionContainer{color:var(--ml-text)}
p,li{line-height:1.62}
.stCaption,.stCaption p,[data-testid="stCaptionContainer"]{color:var(--ml-muted)!important}
[data-testid="stWidgetLabel"] p,[data-testid="stWidgetLabel"] label{color:#191C1E!important;font-weight:600}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stNumberInput"] input{background:#FFFFFF!important;color:var(--ml-text)!important;border:1px solid var(--ml-border)!important;border-radius:11px!important}
[data-baseweb="select"]>div{background:#FFFFFF!important;border-color:var(--ml-border)!important;border-radius:11px!important;color:var(--ml-text)!important}
[data-baseweb="popover"] [role="listbox"]{background:#F2F4F6!important;border:1px solid var(--ml-border)!important}
[data-baseweb="menu"]{background:#F2F4F6!important}
[data-baseweb="radio"]>div:first-child,[data-baseweb="checkbox"]>div:first-child{border-color:#434655!important}
[data-testid="stFileUploader"] section{background:#FFFFFF;border:1px dashed #C4C5D7;border-radius:14px}
[data-testid="stFileUploader"] section:hover{border-color:var(--ml-accent2);background:#F2F4F6}
[data-testid="stBaseButton-primary"]{background:linear-gradient(135deg,#0037B0,#0037B0)!important;border:1px solid #0037B0!important;color:white!important;font-weight:700!important;box-shadow:0 7px 22px rgba(0,55,176,.2)!important}
[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.1);transform:translateY(-1px)}
[data-testid="stBaseButton-secondary"],.stDownloadButton button{background:#F2F4F6!important;border:1px solid #C4C5D7!important;color:#191C1E!important;font-weight:600!important}
[data-testid="stBaseButton-secondary"]:hover,.stDownloadButton button:hover{background:#ECEEF0!important;border-color:#0037B0!important;color:white!important}
button,[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-secondary"]{border-radius:10px!important;transition:all .18s ease!important;min-height:2.55rem}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:6px;border-bottom:1px solid var(--ml-border);padding-bottom:6px}
button[data-baseweb="tab"]{background:transparent;border:1px solid transparent;border-radius:9px 9px 7px 7px;padding:9px 15px;color:#434655;height:auto;font-weight:600}
button[data-baseweb="tab"][aria-selected="true"]{background:#F2F4F6;border-color:#C4C5D7;color:#191C1E}
button[data-baseweb="tab"][aria-selected="true"] *{color:#191C1E!important}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none}
[data-testid="stExpander"]{background:rgba(242,244,246,.62);border:1px solid var(--ml-border);border-radius:13px;overflow:hidden}
[data-testid="stExpander"] summary{color:#191C1E!important;font-weight:600}
[data-testid="stMetric"]{background:linear-gradient(145deg,#F2F4F6,#F2F4F6);border:1px solid #C4C5D7;border-radius:14px;padding:15px 16px;min-height:106px}
[data-testid="stMetricLabel"] p{color:#434655!important;font-size:12px!important;font-weight:600!important}
[data-testid="stMetricValue"]{color:#191C1E!important;font-family:'Space Grotesk',Inter,sans-serif!important;font-variant-numeric:tabular-nums}
[data-testid="stMetricDelta"]{font-size:12px!important}
[data-testid="stDataFrame"], [data-testid="stTable"]{border:1px solid var(--ml-border);border-radius:12px;overflow:hidden}
[data-testid="stChatMessage"]{background:#F2F4F6;border:1px solid var(--ml-border);border-radius:13px}
[data-testid="stAlert"]{border-radius:12px}
hr{border-color:var(--ml-border)!important}
.ml-topbar{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 0 20px;margin-bottom:14px;border-bottom:1px solid var(--ml-border)}
.ml-brand{display:flex;align-items:center;gap:11px;font-family:'Space Grotesk',sans-serif;font-size:18px;font-weight:800;letter-spacing:-.45px;color:#191C1E}
.ml-logo{width:36px;height:36px;border-radius:11px;background:linear-gradient(140deg,#0037B0,#0037B0);display:flex;align-items:center;justify-content:center;color:white;font-size:19px;box-shadow:0 6px 18px rgba(0,55,176,.22)}
.ml-brand-sub{font-family:'Instrument Sans',sans-serif;font-weight:500;font-size:11px;color:#434655;letter-spacing:.02em;margin-top:1px}
.ml-nav-links{display:flex;align-items:center;justify-content:flex-end;gap:23px;margin:0 0 15px;padding:0 2px;flex-wrap:wrap}
.ml-nav-links a{color:#434655;text-decoration:none;font-size:12px;font-weight:600;transition:color .16s}
.ml-nav-links a:hover{color:#191C1E}
.ml-eyebrow{display:flex;align-items:center;gap:8px;color:#0037B0;font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.13em;margin-bottom:10px}
.ml-eyebrow:before{content:'';width:17px;height:2px;border-radius:5px;background:var(--ml-cyan)}
.ml-hero{position:relative;overflow:hidden;background:radial-gradient(ellipse at 80% 18%,rgba(0,55,176,.19),transparent 43%),linear-gradient(140deg,#F2F4F6,#FFFFFF 60%,#F2F4F6);border:1px solid #C4C5D7;border-radius:22px;padding:clamp(24px,4vw,46px);margin:10px 0 25px}
.ml-hero h1{font-family:'Space Grotesk',sans-serif;font-size:clamp(35px,4.6vw,58px);font-weight:800;letter-spacing:-.055em;line-height:1.08;color:#191C1E;margin:0 0 17px;max-width:760px}
.ml-hero p{max-width:650px;color:#191C1E;font-size:16px;line-height:1.7;margin:0}
.ml-hero .ml-hero-cta{display:flex;gap:10px;flex-wrap:wrap;margin-top:25px}
.ml-pills{display:flex;gap:7px;flex-wrap:wrap;margin-top:18px}
.ml-pill{display:inline-flex;align-items:center;gap:7px;background:#ECEEF0;border:1px solid #C4C5D7;border-radius:999px;padding:6px 10px;color:#191C1E;font-size:11px;font-weight:700}
.ml-pill-dot{width:6px;height:6px;border-radius:50%;display:inline-block}
.ml-preview{height:100%;background:linear-gradient(160deg,#F2F4F6,#F2F4F6);border:1px solid #C4C5D7;border-radius:18px;padding:18px;box-shadow:0 16px 42px rgba(0,0,0,.18)}
.ml-preview-top{display:flex;align-items:center;justify-content:space-between;padding-bottom:14px;border-bottom:1px solid #C4C5D7;margin-bottom:15px}
.ml-preview-label{font-weight:700;font-size:13px;color:#191C1E}
.ml-preview-sub{font-size:11px;color:#434655;margin-top:3px}
.ml-status{display:inline-flex;align-items:center;gap:6px;background:rgba(21,128,61,.09);border:1px solid rgba(21,128,61,.24);border-radius:999px;padding:5px 8px;font-size:10px;color:#15803D;font-weight:700}
.ml-preview-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.ml-preview-kpi{background:#ECEEF0;border:1px solid #C4C5D7;border-radius:10px;padding:10px}
.ml-preview-kpi small{display:block;color:#434655;font-size:10px;margin-bottom:6px}
.ml-preview-kpi strong{font:700 20px 'Space Grotesk',sans-serif;color:#191C1E}
.ml-preview-kpi span{display:block;font-size:9px;color:#434655;margin-top:3px}
.ml-preview-flow{display:grid;gap:7px;margin-top:13px}
.ml-preview-agent{display:flex;align-items:center;gap:9px;background:#F2F4F6;border:1px solid #C4C5D7;border-radius:9px;padding:8px 10px;font-size:11px;color:#191C1E}
.ml-preview-agent b{font-weight:700}.ml-preview-agent small{margin-left:auto;color:#434655;font-size:10px}
.ml-section{margin:45px 0}
.ml-section h2{font-family:'Space Grotesk',sans-serif;font-size:26px;letter-spacing:-.035em;color:#191C1E;margin:0 0 7px}
.ml-section-lead{color:#434655;font-size:14px;max-width:700px;margin-bottom:18px}
.ml-card{height:100%;background:linear-gradient(155deg,#F2F4F6,#F2F4F6);border:1px solid #C4C5D7;border-radius:15px;padding:18px 19px;transition:transform .18s,border-color .18s,background .18s}
.ml-card:hover{transform:translateY(-2px);border-color:#434655;background:linear-gradient(155deg,#F2F4F6,#F2F4F6)}
.ml-card-icon{width:36px;height:36px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:13px}
.ml-card h3{font-size:15px;color:#191C1E;margin:0 0 6px;font-weight:700}
.ml-card p{font-size:12px;color:#434655;margin:0;line-height:1.55}
.ml-stepper{display:flex;align-items:center;gap:0;margin:20px 0 26px;padding:15px 17px;background:#FFFFFF;border:1px solid var(--ml-border);border-radius:15px;overflow-x:auto}
.ml-step{display:flex;align-items:center;gap:9px;flex:1;min-width:112px;color:#434655;font-size:12px;font-weight:700;white-space:nowrap}
.ml-step-num{display:flex;width:27px;height:27px;align-items:center;justify-content:center;border-radius:9px;border:1px solid #C4C5D7;background:#F2F4F6;color:#434655;font-size:11px;flex:none}
.ml-step.active{color:#191C1E}.ml-step.active .ml-step-num{background:#0037B0;border-color:#0037B0;color:#191C1E;box-shadow:0 0 0 4px rgba(0,55,176,.12)}
.ml-step.done{color:#15803D}.ml-step.done .ml-step-num{background:#F2F4F6;border-color:#C4C5D7;color:#15803D}
.ml-step-line{height:1px;background:#ECEEF0;flex:1;min-width:16px;margin:0 10px}
.ml-step-progress{display:flex;justify-content:space-between;color:#434655;font-size:11px;margin:-15px 1px 21px}
.ml-page-title{font-family:'Space Grotesk',sans-serif;font-size:30px;font-weight:800;letter-spacing:-.04em;color:#191C1E;margin:2px 0 5px}
.ml-page-sub{font-size:14px;color:#434655;margin-bottom:20px;max-width:780px}
.ml-usecase{min-height:175px}
.st-key-uc_market_research,.st-key-uc_competitor_analysis,.st-key-uc_feasibility,.st-key-uc_product_research,.st-key-uc_industry_deep_dive,.st-key-uc_build_charts{background:#F2F4F6;border:1px solid #C4C5D7;border-radius:15px;padding:16px 16px 13px;transition:all .18s ease;min-height:183px}
.st-key-uc_market_research:hover,.st-key-uc_competitor_analysis:hover,.st-key-uc_feasibility:hover,.st-key-uc_product_research:hover,.st-key-uc_industry_deep_dive:hover,.st-key-uc_build_charts:hover{border-color:#0037B0;transform:translateY(-2px)}
.st-key-uc_market_research:has(button:disabled),.st-key-uc_competitor_analysis:has(button:disabled),.st-key-uc_feasibility:has(button:disabled),.st-key-uc_product_research:has(button:disabled),.st-key-uc_industry_deep_dive:has(button:disabled),.st-key-uc_build_charts:has(button:disabled){background:linear-gradient(145deg,#C4C5D7,#F2F4F6);border:1px solid #0037B0;box-shadow:inset 0 0 0 1px rgba(0,55,176,.09)}
.ml-agent-row{display:flex;align-items:center;gap:13px;background:#F2F4F6;border:1px solid #C4C5D7;border-radius:12px;padding:13px 15px;margin:8px 0}
.ml-agent-icon{width:38px;height:38px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:800;flex:none;color:#FFFFFF}
.ml-agent-row b{color:#191C1E;font-size:13px}.ml-agent-row span{display:block;color:#434655;font-size:11px;margin-top:3px}
.ml-agent-state{margin-left:auto;color:#434655;font-size:10px;font-weight:700;white-space:nowrap}
.ml-agent-row.working{border-color:#0037B0;box-shadow:0 0 0 3px rgba(0,55,176,.08)}
.ml-agent-row.failed{border-color:#BA1A1A;box-shadow:0 0 0 3px rgba(186,26,26,.08)}
.ml-progress-track{height:8px;border-radius:99px;background:#ECEEF0;overflow:hidden;margin-top:20px}
.ml-progress-fill{height:100%;background:linear-gradient(90deg,#0037B0,#0037B0);border-radius:99px;transition:width .35s ease}
.ml-indeterminate{width:30%;animation:ml-sweep 1.3s ease-in-out infinite}
@keyframes ml-sweep{0%{transform:translateX(-120%)}100%{transform:translateX(360%)}}
.ml-progress-meta{display:flex;justify-content:space-between;color:#434655;font-size:11px;margin-top:8px}
.ml-callout{background:rgba(0,55,176,.08);border:1px solid rgba(0,55,176,.25);border-radius:12px;padding:13px 15px;color:#191C1E;font-size:12px;line-height:1.55}
.ml-muted{color:#434655;font-size:12px}
@media(max-width:800px){.ml-step{min-width:95px}.ml-stepper{padding:12px}.ml-hero{padding:24px}.ml-preview-kpis{grid-template-columns:1fr 1fr 1fr}.ml-section{margin:32px 0}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
</style>"""


def css():
    st.markdown(CSS, unsafe_allow_html=True)


def brand():
    st.markdown('<div class="ml-topbar"><div class="ml-brand"><div class="ml-logo">M</div><div>MarketLens AI<div class="ml-brand-sub">MARKET INTELLIGENCE WORKSPACE</div></div></div><div class="ml-muted">Research with evidence. Decide with confidence.</div></div>', unsafe_allow_html=True)


def stepper(cur):
    bits = []
    for i, name in enumerate(STEP_NAMES, start=1):
        state = "active" if i == cur else ("done" if i < cur else "")
        num = "✓" if i < cur else str(i)
        bits.append(f'<div class="ml-step {state}"><span class="ml-step-num">{num}</span><span>{html.escape(name)}</span></div>')
        if i < len(STEP_NAMES):
            bits.append('<div class="ml-step-line"></div>')
    pct = int((cur - 1) / (len(STEP_NAMES) - 1) * 100)
    st.markdown(f'<div class="ml-stepper">{"".join(bits)}</div><div class="ml-step-progress"><span>STEP {cur} OF {len(STEP_NAMES)}</span><span>{pct}% complete</span></div>', unsafe_allow_html=True)


def head(title, sub):
    st.markdown(f'<div class="ml-eyebrow">Research setup</div><div class="ml-page-title">{html.escape(title)}</div><div class="ml-page-sub">{html.escape(sub)}</div>', unsafe_allow_html=True)


def nav(S, back_to, next_label=None, next_to=None, ok=True, why=""):
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 3, 1])
    with c1:
        if st.button("← Back", key=f"back_{S.step}"):
            S.stage, S.step = ("welcome", 1) if back_to == 1 else ("wizard", back_to)
            st.rerun()
    with c2:
        if not ok and why:
            st.caption(why)
    with c3:
        if next_label and st.button(next_label + " →", type="primary", disabled=not ok, key=f"next_{S.step}"):
            S.step = next_to
            st.rerun()


# ---------- welcome ----------
def welcome(S):
    brand()
    ws = exports.list_workspaces()
    nav_links = '<a href="#product">Product</a><a href="#capabilities">Capabilities</a><a href="#how-it-works">How it works</a>'
    if ws:
        nav_links += '<a href="#research-history">Research history</a>'
    nav_left, nav_right = st.columns([5, 1.1], gap="small")
    with nav_left:
        st.markdown(f'<div class="ml-nav-links">{nav_links}</div>', unsafe_allow_html=True)
    with nav_right:
        if st.button("Start researching →", key="nav_start", type="primary", use_container_width=True):
            S.stage, S.step = "wizard", 2
            st.rerun()
    left, right = st.columns([1.08, .92], gap="large")
    with left:
        st.markdown('''<div id="product"></div><div class="ml-eyebrow">An evidence-first research workspace</div>
        <div style="font:800 clamp(38px,4.7vw,60px)/1.07 Space Grotesk,Inter,sans-serif;letter-spacing:-.055em;color:#191C1E;margin:4px 0 17px;max-width:740px">Turn complex markets into <span style="color:#0037B0">clear decisions.</span></div>
        <p style="font-size:16px;line-height:1.7;color:#434655;max-width:660px">Your AI research workflow investigates markets, analyzes competitors, validates evidence and turns your question or dataset into actionable intelligence.</p>
        <div class="ml-pills"><span class="ml-pill"><i class="ml-pill-dot" style="background:#0037B0"></i>Source traceability</span><span class="ml-pill"><i class="ml-pill-dot" style="background:#0037B0"></i>Data normalization</span><span class="ml-pill"><i class="ml-pill-dot" style="background:#15803D"></i>Code-computed metrics</span></div>''', unsafe_allow_html=True)
        if st.button("Start your research  →", type="primary", key="get_started"):
            S.stage, S.step = "wizard", 2
            st.rerun()
        st.markdown('<div class="ml-muted" style="margin-top:8px">No account required · Workspaces are saved locally · Your full data rows are not sent to the AI model</div>', unsafe_allow_html=True)
    with right:
        st.markdown('''<div class="ml-preview">
        <div class="ml-preview-top"><div><div class="ml-preview-label">Market intelligence workspace</div><div class="ml-preview-sub">A live view of your research workflow</div></div><span class="ml-status">● READY TO START</span></div>
        <div style="display:flex;justify-content:space-between;align-items:center"><div style="font-size:12px;color:#191C1E;font-weight:700">Research overview</div><div style="font-size:10px;color:#434655">YOUR EVIDENCE, ORGANIZED</div></div>
        <div class="ml-preview-kpis"><div class="ml-preview-kpi"><small>Market metrics</small><strong>—</strong><span>Populated from sources</span></div><div class="ml-preview-kpi"><small>Competitors</small><strong>—</strong><span>Only when supported</span></div><div class="ml-preview-kpi"><small>Key findings</small><strong>—</strong><span>Evidence-linked</span></div></div>
        <div style="font-size:11px;color:#434655;margin:12px 0 8px">ORCHESTRATED RESEARCH WORKFLOW</div>
        <div class="ml-preview-flow"><div class="ml-preview-agent"><b style="color:#0037B0">01</b> Planner <small>Question → research plan</small></div><div class="ml-preview-agent"><b style="color:#0037B0">02</b> Search <small>Relevant sources</small></div><div class="ml-preview-agent"><b style="color:#6B3700">03</b> Scraper <small>Structured evidence</small></div><div class="ml-preview-agent"><b style="color:#B45309">04</b> Analyst <small>Clean, calculate, check</small></div><div class="ml-preview-agent"><b style="color:#0037B0">05</b> Writer <small>Cited report and views</small></div></div>
        <div style="border-top:1px solid #C4C5D7;margin-top:13px;padding-top:12px;font-size:10px;color:#434655">Preview values stay empty until a real research run produces evidence.</div>
        </div>''', unsafe_allow_html=True)

    st.markdown('<div class="ml-section"><h2>One workflow. Five specialized roles.</h2><div class="ml-section-lead">A coordinated pipeline takes your question from planning to a traceable research output.</div></div>', unsafe_allow_html=True)
    agent_cols = st.columns(5, gap="small")
    agent_desc = ["Frames the question and identifies useful sub-questions.", "Finds relevant public sources for the research plan.", "Reads pages and extracts structured, attributed evidence.", "Cleans data and computes metrics with Python.", "Writes findings and assembles your dashboard."]
    for i, (col, agent) in enumerate(zip(agent_cols, AGENTS)):
        with col:
            st.markdown(f'<div class="ml-card"><div class="ml-card-icon" style="background:{AGENT_COLORS[i]}22;color:{AGENT_COLORS[i]}">{i+1:02d}</div><h3>{agent[0].replace(" Agent", "")}</h3><p>{agent_desc[i]}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="ml-section" id="capabilities"><h2>Built for real research work</h2><div class="ml-section-lead">Start with a question, bring your own data, or combine both without blending their evidence together.</div></div>', unsafe_allow_html=True)
    caps = [("Market research", "Market size, demand signals, growth indicators and opportunities.", "#0037B0", "◉"),
            ("Competitor analysis", "Compare named competitors, positioning, strengths and weaknesses.", "#0037B0", "◇"),
            ("Business feasibility", "Explore viability, constraints, risks and information gaps.", "#6B3700", "⌁"),
            ("Product research", "Understand product demand, customer needs and pricing evidence.", "#B45309", "✳"),
            ("Industry intelligence", "Track industry structure, regulation and emerging developments.", "#0037B0", "▦"),
            ("Custom visualization", "Build KPIs and charts from your cleaned dataset.", "#0037B0", "⌗")]
    for start in (0, 3):
        cols = st.columns(3, gap="medium")
        for j, (title, desc, color, icon) in enumerate(caps[start:start+3]):
            with cols[j]:
                st.markdown(f'<div class="ml-card"><div class="ml-card-icon" style="background:{color}20;color:{color}">{icon}</div><h3>{title}</h3><p>{desc}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="ml-section" id="how-it-works"><h2>From question to decision</h2><div class="ml-section-lead">A transparent sequence, with the research and outputs grounded in your actual inputs.</div></div>', unsafe_allow_html=True)
    journey = st.columns(3, gap="medium")
    for col, num, title, desc in zip(journey, ("01", "02", "03"), ("Frame the question", "Collect and validate", "Explore and share"),
                                     ("Choose a research goal, tell us who you are, and add a question or file.",
                                      "The pipeline searches, reads, normalizes, calculates and checks claims against evidence.",
                                      "Inspect the dashboard, open cited sources, customize analysis and export your work.")):
        with col:
            st.markdown(f'<div class="ml-card"><div style="font:800 25px Space Grotesk,sans-serif;color:#0037B0;margin-bottom:14px">{num}</div><h3>{title}</h3><p>{desc}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="ml-section"><h2>Evidence and privacy are part of the product</h2></div>', unsafe_allow_html=True)
    p1, p2 = st.columns(2, gap="medium")
    with p1:
        st.markdown('<div class="ml-card"><div class="ml-card-icon" style="background:#22D3EE20;color:#0037B0">⌕</div><h3>Know where every number came from</h3><p>Your uploaded data and external web facts stay clearly labelled. Web facts keep their source URLs, and the system does not estimate a missing fact just to fill a card.</p></div>', unsafe_allow_html=True)
    with p2:
        st.markdown('<div class="ml-card"><div class="ml-card-icon" style="background:#34D39920;color:#15803D">◈</div><h3>Keep control of your data</h3><p>The research pipeline sends a column profile, summary statistics, your role and question, and generic search queries to the AI service. Full data rows are processed locally and are not sent to the model.</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="ml-section"><h2>Outputs from one research run</h2><div class="ml-section-lead">Move from the executive readout into the underlying evidence, data, and reusable deliverables.</div></div>', unsafe_allow_html=True)
    output_cols = st.columns(4, gap="small")
    for col, icon, title, desc in zip(output_cols, ("▥", "≡", "⌕", "↓"),
                                     ("Interactive dashboard", "Cited research report", "Evidence library", "Export-ready files"),
                                     ("KPIs, charts and role-aware views.", "Structured findings and clickable citations.", "Source links, facts, confidence and gaps.", "PDF, CSV, Excel and HTML outputs.")):
        with col:
            st.markdown(f'<div class="ml-card"><div class="ml-card-icon" style="background:#7857FF20;color:#0037B0">{icon}</div><h3>{title}</h3><p>{desc}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="ml-section" id="research-history"><h2>Research history</h2><div class="ml-section-lead">Saved workspaces are stored as files on this computer. There is no account-based cloud history.</div></div>', unsafe_allow_html=True)
    if ws:
        labels = [f"{w['name']} · {w['saved_at']}" for w in ws]
        pick = st.selectbox("Saved workspace", labels, key="ws_pick")
        if st.button("Open selected workspace", key="ws_open"):
            S.open_ws = ws[labels.index(pick)]["path"]
            S.stage = "open_ws"
            st.rerun()
    else:
        st.markdown('<div class="ml-callout">No saved workspaces yet. After a research run, use <b>Save workspace</b> in the export area to keep a local copy.</div>', unsafe_allow_html=True)
    st.markdown('<div style="margin:38px 0 12px;padding:24px;background:linear-gradient(120deg,#F2F4F6,#F2F4F6);border:1px solid #C4C5D7;border-radius:17px"><div style="font:800 23px Space Grotesk,sans-serif;color:#191C1E;margin-bottom:6px">Make your next market decision evidence-led.</div><div style="font-size:13px;color:#434655">Start with a question. MarketLens will organize the research, analysis and sources into one workspace.</div></div>', unsafe_allow_html=True)
    if st.button("Start a research project →", type="primary", key="footer_start"):
        S.stage, S.step = "wizard", 2
        st.rerun()


# ---------- step 2: use case ----------
def step_usecase(S):
    brand(); stepper(2)
    head("What would you like to understand?", "Choose the research lens that best matches your decision. It guides the research plan, not the outcome.")
    sel = S.wiz["use_case"]
    for start in (0, 3):
        cols = st.columns(3, gap="medium")
        for j, item in enumerate(USE_CASES[start:start+3]):
            uid, title, desc, icon, color, example = item
            with cols[j]:
                with st.container(key=f"uc_{uid}"):
                    active = uid == sel
                    st.markdown(f'<div class="ml-card-icon" style="background:{color}22;color:{color};font-size:20px">{icon}</div><div style="font-size:15px;font-weight:800;color:#191C1E;margin-bottom:6px">{html.escape(title)}</div><div style="font-size:12px;color:#434655;min-height:38px">{html.escape(desc)}</div><div style="border-top:1px solid #C4C5D7;margin-top:12px;padding-top:10px;font-size:11px;color:#191C1E;line-height:1.5"><span style="color:#434655;font-weight:700">EXAMPLE</span><br>{html.escape(example)}</div>', unsafe_allow_html=True)
                    if st.button("✓ Selected" if active else "Choose this", key=f"pick_{uid}", disabled=active, use_container_width=True):
                        S.wiz["use_case"] = uid
                        st.rerun()
    nav(S, 1, "Continue", 3)


# ---------- step 3: about you ----------
def step_profile(S):
    brand(); stepper(3)
    head("A little context makes the research more useful", "Your region and role help shape the research focus and the amount of explanation in the results.")
    w = S.wiz
    a, b = st.columns(2, gap="large")
    with a:
        w["place"] = st.text_input("Location / region", value=w["place"], placeholder="e.g. India, Mumbai, or North America", key="w_place", help="Used to scope market research where a region matters.")
        w["profession"] = st.selectbox("Profession", PROFESSIONS, index=PROFESSIONS.index(w["profession"]), key="w_prof")
    with b:
        w["level"] = st.radio("Your role", LEVELS, index=LEVELS.index(w["level"]), horizontal=True, key="w_level")
        if w["level"] == "Other":
            w["level_text"] = st.text_input("Describe your role", value=w["level_text"], key="w_leveltext")
        w["domain_sel"] = st.selectbox("Industry / business domain", DOMAINS, index=DOMAINS.index(w["domain_sel"]), key="w_dom")
        if w["domain_sel"] == "Other":
            w["domain_text"] = st.text_input("Describe your industry", value=w["domain_text"], placeholder="e.g. traffic management", key="w_domtext")
    st.markdown('<div class="ml-callout">This context personalizes the questions and explanations. It does not change the underlying calculations or turn unsupported estimates into facts.</div>', unsafe_allow_html=True)
    nav(S, 2, "Continue", 4)


# ---------- step 4: input ----------
def step_input(S):
    brand(); stepper(4)
    head("What should the research answer?", "Write the decision or question in your own words. Add a dataset when you want the system to analyze your data as well.")
    w = S.wiz
    left, right = st.columns([1.25, .75], gap="large")
    with left:
        w["question"] = st.text_area("Research question", value=w["question"], height=190, key="w_q",
                                     placeholder="e.g. Assess the digital payments market in India. Identify the major competitors, adoption trends, pricing models, opportunities and key risks.")
        st.caption("A specific question usually produces a more useful plan. You can refine the report and dashboard later.")
    with right:
        st.markdown('<div class="ml-card"><h3>Bring your own data</h3><p>Optional · Upload a table for cleaning, normalization and code-computed analysis.</p></div>', unsafe_allow_html=True)
        f = S.get("file")
        if f:
            st.success(f"File ready: {f['name']} · {f['size'] / 1024:,.0f} KB")
            if f.get("choices"):
                f["choice"] = st.selectbox("Sheet or table to analyze", f["choices"], key="w_choice")
            if st.button("Remove uploaded file", key="rm_file"):
                S.file = None
                st.rerun()
        else:
            up = st.file_uploader("Drop a file here or browse", type=loaders.EXTS, max_upload_size=1024, key="w_file",
                                  help=f"Supported: {loaders.FRIENDLY}. Up to 1 GB.")
            if up:
                data = up.getvalue()
                mem = loaders.MemFile(up.name, data)
                S.file = {"name": up.name, "bytes": data, "size": len(data), "choices": loaders.choices(mem), "choice": None}
                st.rerun()
    st.markdown("### Research sources")
    w["fetch"] = st.toggle("Fetch external web evidence", value=w["fetch"], key="w_fetch",
                           help="Searches the web for market context. Each extracted fact keeps its source URL.")
    st.markdown('<div class="ml-callout">Privacy: only a column profile, summary statistics, your role and question, and generic search queries are sent to the AI model. Full uploaded data rows are not sent. Web facts remain separate from your uploaded data.</div>', unsafe_allow_html=True)
    ok, why = True, ""
    if not S.get("file") and not w["fetch"]:
        ok, why = False, "Turn on external research or upload a file so there is something to analyze."
    elif not S.get("file") and not w["question"].strip():
        ok, why = False, "Add a research question when using web-only mode."
    nav(S, 3, "Continue", 5, ok, why)


# ---------- step 5: output and theme ----------
def _theme_preview(name, w):
    if name == "Custom":
        bg, card, accent = ("#FFFFFF", "#F2F4F6", w["accent"])
    else:
        look_name = looks.THEME_FAMILIES[name][0]
        L = looks.choose_look(name=look_name)
        bg, card, accent = L["bg"], L["card"], L["accent"]
    return (f'<div style="background:{bg};border:1px solid #C4C5D7;border-radius:10px;padding:8px;height:74px">'
            f'<div style="height:7px;width:38%;border-radius:4px;background:{accent};margin-bottom:7px"></div>'
            f'<div style="display:flex;gap:5px"><div style="flex:1;background:{card};border:1px solid #C4C5D7;border-radius:5px;height:39px;padding:5px"><div style="height:5px;width:65%;background:{accent};border-radius:3px"></div><div style="font-size:9px;color:#191C1E;margin-top:7px">KPI · —</div></div>'
            f'<div style="flex:1;background:{card};border:1px solid #C4C5D7;border-radius:5px;height:39px;padding:5px"><div style="height:5px;width:42%;background:{accent};border-radius:3px"></div><div style="font-size:9px;color:#191C1E;margin-top:7px">Chart preview</div></div></div></div>')


def step_output(S):
    brand(); stepper(5)
    head("Choose the outputs and visual style", "Select what you want at the end of the run. You can still customize the dashboard and report afterwards.")
    w = S.wiz
    left, right = st.columns([1.02, .98], gap="large")
    with left:
        st.markdown("### Output formats")
        st.caption("Choose one or more. The interactive dashboard and cited report are available in the results workspace regardless.")
        chosen = []
        for k, label, desc, icon in OUTPUTS:
            c1, c2 = st.columns([.13, .87])
            with c1:
                st.markdown(f'<div style="width:34px;height:34px;border-radius:10px;background:#7857FF20;color:#0037B0;display:grid;place-items:center;font-size:17px">{icon}</div>', unsafe_allow_html=True)
            with c2:
                checked = st.checkbox(label, value=k in w["outputs"], key=f"o_{k}", help=desc)
                if checked:
                    chosen.append(k)
                st.markdown(f'<div style="font-size:11px;color:#434655;margin-top:-7px;margin-bottom:7px">{html.escape(desc)}</div>', unsafe_allow_html=True)
        w["outputs"] = chosen or ["dashboard"]
    with right:
        st.markdown("### Choose a theme")
        st.caption("The theme changes the presentation, not the underlying data or evidence.")
        names = looks.THEME_ORDER
        for start in range(0, len(names), 2):
            cols = st.columns(2, gap="small")
            for j, name in enumerate(names[start:start+2]):
                with cols[j]:
                    st.markdown(_theme_preview(name, w), unsafe_allow_html=True)
                    active = name == w["theme"]
                    if st.button(("✓ " if active else "Select · ") + name, key=f"th_{start+j}", disabled=active, use_container_width=True):
                        w["theme"] = name
                        st.rerun()
        if w["theme"] == "Custom":
            c1, c2 = st.columns(2)
            w["accent"] = c1.color_picker("Accent color", w["accent"], key="w_accent")
            w["mode"] = c2.radio("Canvas mode", ["dark", "light"], index=["dark", "light"].index(w["mode"]), horizontal=True, key="w_mode")
            if looks.is_reserved_hue(w["accent"]):
                st.warning("Green and red are reserved for gains and losses in charts. The accent may compete with those meanings.")
    st.markdown('<div class="ml-callout">You can export the cited report as PDF or HTML, normalized data as CSV or Excel, and the dashboard as HTML. PDF generation depends on the optional PDF package and an available system font.</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 3, 1.4])
    with c1:
        if st.button("← Back", key="back_5"):
            S.step = 4
            st.rerun()
    with c3:
        if st.button("Generate research →", type="primary", key="generate", use_container_width=True):
            S.stage = "running"
            st.rerun()


def run_step(S):
    {2: step_usecase, 3: step_profile, 4: step_input, 5: step_output}[S.step](S)


# ---------- live agent progress ----------
class Progress:
    def __init__(self, title="Your research is in progress"):
        brand()
        st.markdown('<div class="ml-eyebrow">Live research run</div>', unsafe_allow_html=True)
        self.title, self.ph, self.pct = title, st.empty(), 0
        self.progress_known = False
        self.current = "Planner"
        self.state = {a[2]: "pending" for a in AGENTS}
        self.detail = {a[2]: a[1] for a in AGENTS}
        self.activity = []
        self.render()

    def __call__(self, agent, detail="", pct=None):
        order = [a[2] for a in AGENTS]
        if agent not in order:
            return
        for k in order[:order.index(agent)]:
            if self.state[k] == "working":
                self.state[k] = "done"
            elif self.state[k] == "pending":
                self.state[k] = "skipped"
        self.state[agent] = "working"
        self.current = agent
        if detail:
            self.detail[agent] = detail
            self.activity.insert(0, detail)
            self.activity = self.activity[:4]
        if pct is not None:
            self.pct = max(self.pct, max(0, min(100, int(pct))))
            self.progress_known = True
        self.render()

    def finish(self):
        for key, value in list(self.state.items()):
            if value == "working":
                self.state[key] = "done"
            elif value == "pending":
                self.state[key] = "skipped"
        self.pct = 100
        self.progress_known = True
        self.render()

    def fail(self):
        for key, value in list(self.state.items()):
            if value == "working":
                self.state[key] = "failed"
        self.render()

    def render(self):
        rows = []
        for i, (name, _, key) in enumerate(AGENTS):
            state = self.state[key]
            color = AGENT_COLORS[i]
            state_label = {"pending": "Waiting", "working": "In progress", "done": "Completed", "skipped": "Not needed", "failed": "Failed"}[state]
            icon = "✓" if state == "done" else ("◌" if state == "working" else ("—" if state == "skipped" else ("!" if state == "failed" else f"0{i+1}")))
            rows.append(f'<div class="ml-agent-row {state}"><div class="ml-agent-icon" style="background:{color}">{icon}</div><div><b>{name}</b><span>{html.escape(self.detail[key])}</span></div><div class="ml-agent-state">{state_label}</div></div>')
        done = sum(v == "done" for v in self.state.values())
        skipped = sum(v == "skipped" for v in self.state.values())
        pct_text = f"{self.pct}%" if self.progress_known else "Working"
        fill = f'<div class="ml-progress-fill" style="width:{self.pct}%"></div>' if self.progress_known else '<div class="ml-progress-fill ml-indeterminate" style="width:30%"></div>'
        activity = "".join(f'<li style="margin:4px 0;color:#434655;font-size:11px">{html.escape(x)}</li>' for x in self.activity)
        self.ph.markdown(f'''<div class="ml-preview" style="max-width:980px;margin:12px auto;padding:24px">
        <div class="ml-preview-top"><div><div class="ml-preview-label">{html.escape(self.title)}</div><div class="ml-preview-sub">The orchestrated research workflow is processing your request.</div></div><span class="ml-status">● LIVE RUN</span></div>
        <div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><div style="font-size:13px;font-weight:700;color:#191C1E">Agent workflow</div><div style="font-size:11px;color:#434655">{done} completed · {skipped} not needed · Current phase: {html.escape(self.current)}</div></div>
        {''.join(rows)}
        <div class="ml-progress-track">{fill}</div><div class="ml-progress-meta"><span>Research progress</span><b style="color:#191C1E">{pct_text}</b></div>
        <div style="border-top:1px solid #C4C5D7;margin-top:18px;padding-top:13px"><div style="font-size:11px;color:#191C1E;font-weight:700;margin-bottom:6px">Recent activity</div><ul style="padding-left:16px;margin:0">{activity or '<li style="color:#434655;font-size:11px">Waiting for the first pipeline update…</li>'}</ul></div>
        <div style="font-size:10px;color:#434655;margin-top:15px">Progress reflects updates emitted by the research pipeline. The display does not infer missing work or fabricate a completion percentage.</div>
        </div>''', unsafe_allow_html=True)
