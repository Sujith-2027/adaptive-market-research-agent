# MarketLens AI

From a question to a cited, interactive market intelligence dashboard. Describe your problem, optionally upload a data file, and the agents research the web, clean and normalize your data, and build a dashboard you can then change in plain language. Every number says where it came from.

I built this to answer a question I kept running into as a data science student: what would a business analysis tool look like if it first worked out who you are and what you need to know, and only then decided what to measure? It adapts to your role, your question and your data, and it shows its work.

![App screenshot](docs/screenshot.png)

## The journey

1. **Welcome.** Start a new research or reopen a saved workspace.
2. **Select your use case.** Market research, competitor analysis, feasibility, product research, industry deep dive, or build your own charts.
3. **Tell us about you.** Place, profession, role (CEO, manager, analyst, intern) and industry. The role changes the wording, the number of items and the level of detail.
4. **Provide your input.** Your question or problem, an optional file (CSV, Excel, JSON, Parquet and more, up to 1 GB), and a switch for external web data.
5. **Choose output and theme.** Dashboard, cited report, clean summary, normalized data, key insights, and a look: modern, dark, minimal, vibrant, corporate, surprise me, or a custom accent. The look is different every time.
6. **Live agent progress.** Planner, Search, Scraper, Analyst and Writer report what they are doing.
7. **The dashboard.** Section navigation, KPI cards, charts, AI insights, and the business type the system detected, with its confidence.
8. **Customize.** Change the theme, add or edit charts, refine the report. For example: "change the theme to black".
9. **Build your own and compare.** Make your own dashboard with a point-and-click builder, then see what might be missing from it and why it matters. Your extras are credited too.
10. **Export and share.** PDF or HTML report, CSV or Excel data, an HTML dashboard to send, and local saved workspaces.

The refreshed interface uses a dark MarketLens design system, a connected five-step setup flow, live pipeline status, an evidence library, data-quality checks, and a side-by-side dashboard builder. The underlying Streamlit and Python research architecture is retained.

## Two modes

- **With a file.** The data is cleaned, normalized and analyzed. Web facts add market context, each with a source link.
- **Web only.** No file needed. The agents plan sub-questions, search, read sources, and extract sourced facts and competitors. Anything they cannot find is reported as not found, never estimated.

## How it works

```mermaid
flowchart LR
    A[Question, role, place, domain] --> B{File uploaded?}
    B -- yes --> C[Convert to a table and detect business type]
    B -- no --> D[Planner: sub-questions and facts to find]
    C --> E[Search and Scraper: sourced web facts]
    D --> E
    E --> F[Analyst: normalize, compute statistics, extract competitors]
    F --> G[Writer: cited report]
    G --> H{Critic: claims supported?}
    H -- no --> I[Rewrite once]
    H -- yes --> J[Dashboard planned for the role and question]
    I --> J
    J --> K[Customize by chat, build your own, export]
```

## How agentic is it?

Honestly: it is one orchestrated pipeline with specialized roles (planner, search, scraper, analyst, writer, critic), not a swarm of independent agents. The agentic parts are the decisions the system makes on its own: which business type it is looking at, which facts are worth finding and whether they are publicly findable, whether a lookup succeeded, how to plan a dashboard for a given reader and question, and whether its own draft survives a critique. Each role is a separate function, so moving to a graph framework such as LangGraph is a straightforward next step.

## Design decisions

- **A distinct MarketLens design system.** The application uses a navy workspace, violet and cyan accents, accessible contrast, shared card and spacing tokens, and responsive Streamlit layouts.
- **Evidence before decoration.** Empty preview metrics remain empty until an actual run produces evidence. Source cards show recorded metadata only, and report citations link to the corresponding source when a URL exists.
- **Numbers come from code, words come from the model.** This removes most of the room for invented figures.
- **Your data wins over the web.** Web facts are labeled `[Web #id]`, your numbers `[Your data]`, and the two are never blended silently.
- **The AI proposes, code disposes.** The chat returns edit requests in a fixed format. Code checks every request (real columns, numeric where needed, size limits) and runs it. No model-written code is ever executed.
- **Integrity rules built in.** Bars start at zero unless you ask otherwise, and then the chart says so. Filters and cut-off categories are printed on the chart. Incomplete months are excluded with a note. Personal-data columns are refused. Green and red are reserved for gains and losses in every look. The assistant is instructed to decline requests to hide complete unfavorable data or flatter results.
- **Different look every time, honest every time.** Looks and layouts are shuffled within your chosen theme, but charts never lose their disclosures.
- **Privacy by design.** Only the column profile, summary statistics, your role and question, and generic search queries reach the model. Full rows never do. There are no accounts: workspaces are files on your own computer.
- **Free to run.** Groq's free tier (email signup, no card). Gemini is optional. Results are cached on disk.

## Quick start

```bash
git clone https://github.com/Sujith-2027/adaptive-market-research-agent.git
cd adaptive-market-research-agent
python -m venv venv
venv\Scripts\activate          # macOS or Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS or Linux: cp .env.example .env
```

Add your free Groq key from console.groq.com to `.env`, then:

```bash
python -m streamlit run app.py
```

Run the offline core checks with:

```bash
python -m unittest discover -s tests -v
```

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Routes between the welcome page, the steps, the live run and the results |
| `wizard.py` | The landing page, five-step guided setup, themes and live agent progress |
| `jobs.py` | Runs one job in either mode and builds the dashboard and extras |
| `pipeline.py` | Data mode: detect, normalize, analyze, fetch, write, critique |
| `research.py` | Web-only mode: plan, search, read, extract sourced facts and competitors |
| `studio.py` | Question-driven dashboard planning and the compare-with-yours review |
| `dashboard.py` | KPI and chart engine, themes, validation of chat edits, integrity checks, HTML export |
| `looks.py` | The ten looks (black and purple by default), layouts, role profiles and CSS |
| `results_ui.py`, `dash_ui.py`, `research_view.py` | The results workspace, evidence library, data-quality view, customize and build tabs |
| `loaders.py` | Reads many file formats into a clean table, with notes on what was converted |
| `exports.py` | HTML and PDF reports, local workspaces |
| `playbooks.py`, `llm.py`, `tools.py` | Playbooks, provider routing and cache, web search |

## Limitations

- Web-only research is only as good as free web search. Facts can be missing, and the model's confidence score is self-reported. Verify sources before decisions.
- Sources use different definitions, regions and years, so facts from different sources may not be comparable.
- Values in a column are assumed to share one currency and unit.
- Supported formats: CSV, TSV, TXT, Excel (you pick the sheet), JSON, JSON Lines, Parquet, Feather, XML, HTML tables and SQLite. PDF, Word, images and Google Sheets links are not supported.
- Dashboards on files with millions of rows can feel slow, because every chart is recalculated from the full data.
- The "So what" lines and the market context text are suggestions written by the AI, not findings.
- There is no sign-in and no live share link. Share by sending the exported file, or deploy the app.
- There is no vector database or retrieval step yet.
- Automated offline smoke tests cover file loading, normalization/statistics, HTML report export and workspace round-tripping. UI journeys still require testing in a configured Streamlit environment.

## Roadmap

- Retrieval over the pages that were read, so answers can quote the exact passage
- Moving the pipeline to LangGraph nodes
- Forecast charts when sourced time series are found
- Currency detection and conversion
- Deployment with sign-in for team sharing
- Automated tests for the cleaning, statistics and dashboard steps

## Built by

Sujith, BSc Data Science graduate from Mumbai. Feedback and ideas are welcome through GitHub issues.
