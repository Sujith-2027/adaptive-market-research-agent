# MarketLens AI UI redesign — implementation notes

## Architecture decision

The project is a Python + Streamlit application, and the requested redesign can be delivered within the existing framework. No React/Next.js migration or backend rewrite was made.

The existing boundaries remain:

- `app.py` routes between welcome, onboarding, running, workspace loading and results.
- `wizard.py` owns the landing experience, the five-step setup and the live progress panel.
- `jobs.py` coordinates the uploaded-data and web-only runs.
- `pipeline.py` and `research.py` contain the data and web research workflows.
- `llm.py` routes model calls to the configured provider(s); `tools.py` handles cached search and page reading.
- `dashboard.py` validates dashboard specifications, calculates KPIs, builds charts, checks integrity and exports HTML.
- `studio.py` plans and compares dashboard specifications.
- `loaders.py` handles supported uploads and data conversion.
- `exports.py` produces reports and local workspace files.
- `results_ui.py`, `dash_ui.py` and `research_view.py` render the research workspace and dashboard tools.

## Screen and interaction map

1. **Landing:** product positioning, evidence-first product preview with empty/unpopulated metrics, five workflow roles, capabilities, process, privacy and evidence notes, output formats, local workspace history, and working start-research actions.
2. **Use case:** six selectable cards, with the selected use case visibly highlighted.
3. **Profile:** region, profession, role and industry inputs retained from the original wizard.
4. **Research input:** question editor, upload and sheet/table selection, file removal, external-evidence toggle and privacy explanation.
5. **Output and theme:** selectable deliverables and theme previews; custom accent and canvas mode remain available.
6. **Research progress:** agent states and activity are driven by pipeline callbacks. Unused stages are labeled “Not needed” rather than incorrectly reported as completed; failures are represented as failures.
7. **Results workspace:** overview, cited report, evidence, data quality, dashboard customization and build/compare tools.
8. **Evidence library:** searchable sources, domain filtering, sorting, extracted facts, recorded confidence/date fields, and explicit research gaps. Missing publication dates are not made up.
9. **Data quality:** original and processed row/column counts, missing values, duplicate handling, integrity checks, cleaning log and a sample of the processed table.
10. **Build and compare:** existing validated chart/KPI builder retained; added keyboard-accessible card reordering, undo/redo for the custom dashboard, and side-by-side dashboard review.

## Preserved application behavior

The research engine and its validation paths were not replaced. The redesign keeps:

- The Planner, Search, Scraper, Analyst and Writer workflow and its orchestration.
- Groq/Gemini provider routing and disk caching in `llm.py`.
- DuckDuckGo/Tavily search fallback and cached page reading in `tools.py`.
- Uploaded-file parsing, normalization, duplicate removal, type conversion and cleaning logs.
- Web-only source discovery, fact extraction, competitor extraction and report writing.
- Code-computed statistics and KPIs, Altair chart generation, data-quality/integrity safeguards and personal-data charting guards.
- Dashboard chat actions validated through the fixed operation schema; no arbitrary model-generated code is executed.
- Report, PDF/HTML, CSV/Excel and dashboard HTML exports.
- Local workspace save/load and session-level research state.

Workspace metadata now also retains upload and data-quality summaries so a reopened workspace can show the same quality context.

## Files changed

- `.streamlit/config.toml` — aligned Streamlit's base theme with the MarketLens navy/violet palette.
- `wizard.py` — replaced the prototype presentation with the landing page, design system, redesigned wizard steps and pipeline-aware progress panel.
- `looks.py` — aligned the default dark dashboard look and typography with the new design tokens.
- `jobs.py` — captures original/processed data-quality metadata for uploaded-data runs and marks failed progress visibly.
- `results_ui.py` — redesigned the research shell, clickable report citations, evidence center, quality workspace and export actions.
- `dash_ui.py` — added side-by-side comparison and accessible card ordering with undo/redo for the user-built dashboard.
- `exports.py` — persists quality and upload metadata in local workspaces.
- `README.md` — updated product/design and test documentation.
- `tests/test_core_pipeline.py` — added offline core smoke tests.

## Verification performed

Passed in this environment:

- Python compilation check across all project modules.
- CSV loading smoke test.
- Normalization and statistics smoke test, including duplicate removal.
- HTML report export smoke test.
- Workspace save/load round-trip, including the new quality/upload metadata.
- Four offline `unittest` cases in `tests/test_core_pipeline.py`.

Not performed here:

- A live Streamlit browser run and visual regression pass. The execution environment used for this implementation does not have the Streamlit and Altair packages installed.
- A real Groq/Gemini run or live web-research run. No configured API credentials were provided to this execution environment.
- End-to-end PDF rendering and browser/mobile interaction tests.

## Known constraints

- Research is still synchronous in the current Streamlit process. A safe, genuinely interruptible “Stop research” control would require a cancellable job boundary; no decorative stop button was added.
- Drag-and-drop reordering is not added. The dashboard builder provides keyboard-accessible up/down controls instead.
- Source publication dates and favicons are not supplied by all current retrievers. The UI displays available facts and URLs and labels unavailable metadata instead of inventing it.
- Streamlit's responsive behavior and browser styling should be checked in the target deployment version after installing `requirements.txt`.
