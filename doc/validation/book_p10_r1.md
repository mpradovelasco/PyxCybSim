# P10-R1 — Assistant chapter and visual guidance

The author reviewed the first Phase 10 candidate and authorized this bounded revision on 2026-12-04. The parent book is `71ea6b4fb030ea2a45213223c49f1b20d41cbcce` and the parent editorial record is `afcace1d5a0f56af0f50b4968b3fb19e3f639898`. Both candidate trees started clean. Fetch confirmed book main `cad0f20f7825455d9ce9c659abf77ec6ca3a34f7` and software main `33638182cfb853437ec9e28ec2bd71a7abd26030`. The released software tag `v1.3.0` peels to `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. The parent PDF matched 456 pages, 6,863,813 bytes and SHA-256 `60e2863cdf671c36eada05a1a81604e3eff7b197b938e931f425afb5679c76c5`.

## Functional coverage matrix

Compiled before drafting against the released Help topics `assistant-installed.md`, `assistant-profiles.md` and `assistant-workflows.md` in the Workbench Help resources. The software range from the tag to the editorial checkout has identical GUI, Core, models, experiments and tests. The last column identifies the implementation or test family used to bound each claim.

| Section | Reader's decision | Product boundary and corroboration |
|---|---|---|
| 15.6.1 | Ask for an explanation, review a proposal or authorize project work | Question and targeted tasks, mode and ownership, offline supervised LINEAR fake turn and single reviewed write. Assistant authoring widget and supervised-authoring tests. |
| 15.6.2 | Configure the service that answers and, optionally, the service that retrieves evidence | Operation-specific local/cloud/hybrid profiles, explicit routes and model IDs, stored references, selections, favourites, qualified fallback and deliberate connection tests. Profile editor, profile service and profile tests. |
| 15.6.3 | Choose how to frame a scientific question and how much output to reserve | Persona/instruction origin, additional request text, response formats, effort, sampling compatibility, effective capacity and incomplete output. Session controls, profile preferences and preparation tests. |
| 15.6.4 | Decide which sources or prior conclusions the question needs | Local source discovery/read, Monitor data and units, RAG stages, context/exact previews and explicit Scientific Memory. Source context, retrieval and scientific memory tests. |
| 15.6.5 | Establish which pages of a scientific document supplied an assertion | Local document versus public search, separate public access and model disclosure, metadata, PDF extraction coverage and receipt. Research, document/PDF services and focused tests. |
| 15.6.6 | Continue a long investigation or recover its original messages | RAM conversations, opt-in history, selection for reuse, strict compaction, loss/recovery, separate permissions and local state. History and compaction services/tests. |
| 15.6.7 | Connect, start, interrupt and inspect a project instruction | Separate optional Codex 0.167.1, managed account, project scope, model and reasoning selection, usage, disconnect versus sign-out, restricted SIWC. Workbench entry point, runtime and Gate F. |
| 15.6.8 | Identify what a project tool can do and what output proves a scientific step | File/Python/terminal/Git actions and six bounded scientific operations, input revisions, diagnostics and session result queries. Scientific tool schemas, worker and installed qualification. |
| 15.6.9 | Review disclosure, project changes and recovery | Intersecting permissions, per-request consent and narrowly scoped grants, stale preparation, Audit, source integrity, selective Undo and Monitor provenance. Profile consent, Source/Review and Gate F. |
| 15.6.10 | Use the same reviewed request contract from a terminal | NativeAssistant and IPython magic, explicit local/remote authorization, fingerprint and provenance. Native host and IPython tests. |
| 15.7 | Decide what evidence warrants a scientific conclusion | Distinguish a suggestion, an authorized action, a validated run, a restricted pilot and a future learned model. Phase 10 numerical receipt and Gate F. |

## Manuscript and source review

This is documentation and editorial evidence maintenance. The source of truth is the English TeX manuscript in the physical book. Campaign requests, immutable captures, observed provenance and executable listing checks are book-owned. Capture sheets, PNGs, manifests and the compiled PDF are derived. PyxCybSim and CybSim production code remained read-only.

Sections 15.1–15.5 retain the progression from choosing a route, asking about two declarations, changing an experiment, interpreting the observation grid, and recovering after a turn. The only insertion in those five sections is the question screenshot and its lead-in in 15.2. The original conceptual diagram, Table 15.1 and the Phase 10 checker retain their sources and values. The ten entries for §15.6 in the matrix are the ten numbered subsections in the manuscript. The section follows the scientist from choosing a task and configuring a profile through reviewing evidence, managing longer investigations, using the separate project agent and preparing the same question from a terminal. The former appendix's compatibility label now points to §15.6. Section 15.7 explains scientific responsibility, the scope of the installed trial and the distinct requirements of a possible future learned model.

The User Guide points separately to the worked change and the configuration reference. The Workbench chapter links to the systematic reference and agent connection. The Introduction and software architecture were checked against this structure and their general descriptions remain accurate. Product evidence included the three published Help files, the model/profile/consent implementation, scientific memory and history, the native host and IPython extension, the Workbench scientific tool schemas and the 1.3.0 qualification cited by the parent audit. Editorial sources inspected include AGENTS.md, the Copilot instructions, the operational guide, roadmap execution and LaTeX prompts, the canonical roadmap, Phase 10 report, 1.3.0 consolidation and release notes, and the book figure operations contract. In the book the chapter, its four cross-reference candidates, builder, layout, historical figure records, demonstration fixture and Phase 10 example/report supplied the working context.

## Scientific evidence

The checked 30 mg comparison has 3 h central concentrations of 1.17354 mg/L (IV) and 1.43660 mg/L (depot). Sampled AUC over 0–24 h changes from 16.30435 to 16.24003 and from 15.62694 to 15.66632 mg h/L, respectively. The model, equations, parameters, regimens, simulation grid and metric definitions retain their parent revisions. The additional observation changes the observation dataset and its sampled trapezoidal estimate. A source comparison against the parent verified that the change, interpretation and recovery sections, including the complete numerical table, are verbatim. The book-owned checker, two declarations and the original native execution receipt were reused. The original 78 focused tests and paired four-case native studies remain historical Phase 10 evidence. The current revision did not repeat an external scientific runtime or authenticate a new Codex turn.

## Figures

Genuine screenshots of the local scientific question and the local profile dialog are in the development PDF. Their manifests bind the actual image bytes and current source. Effective resolutions are 307.20 dpi at 6.25 in and 323.21 dpi at 4.74 in. The profile target corrects a host-mode mismatch detected during review. It reuses the actual Advanced-mode capture with identical raw and provenance bytes at a revised print width. The original 3.9 in Standard target was excluded. The immutable capture time and actual UI state were preserved. The visual check found the two regimen doses and the question in the first acquisition, and the name, provider, model, endpoint, generation and embedding controls in the second. Neither illustration sends a question, starts a connection test or exposes a credential.

The third target is the saved fixed-dose validator in Codex Agent Activity, §15.6.7. The loopback demonstration launcher, prepared request and capture sheet are in the physical book. The author offered to change the desktop resolution and signal when it is ready. Desktop acquisition was paused before an instruction and verified outcome could be captured. No image, inferred tool outcome, or author decision was substituted. The book handoff in `figures/reports/p10-r1/README.md` gives the exact project, state, minimum native dimensions, tool invocation, privacy exclusions, processing and author decision steps for resumption or AUTHOR_MANUAL acquisition. The five historical approved screenshots retain their original bytes and decisions.

## Focused validation and build evidence

All paths below are under `notes/agent-runs/2026-12-04/` in the editorial checkout. Canonical software commands ran from its root in `om_env`. No provider-facing online request was made for this evidence.

| Check | Result and saved log |
|---|---|
| Focused Assistant regression tests | 20 passed, 239 deselected, two warnings, exit 0. `pytest_sandbox_tests_test_llm_ipython.py_tests_test_llm_ipython_kernel.py_tests_gui_test_workbench_llm_profile_101126.log`. Includes native terminal flows, profile saving and consent, PDF pages, scientific memory, compaction and supervised authoring. |
| Actual three terminal listings | Book checker read the manuscript, executed both Python blocks and the IPython sequence against an isolated fake generation service. Two explicitly authorized generations, no hidden call during preview. Exit 0, `p10r1_native_examples_103357.log`. The first run identified that the ordinary IPython preview supplies the copyable send command; after correcting the listing, the literal-text replay passed. |
| Scientific question figure | Canonical build, verify, second immutable build each exited 0. `p10r1_assistant_workspace_build_102950.log`, `p10r1_assistant_workspace_verify_103026.log`, `p10r1_assistant_workspace_build_103046.log`. |
| Profile figure | Prepare, build, verify and second immutable build each exited 0. `p10r1_assistant_profile_r2_prepare_102950.log`, `p10r1_assistant_profile_r2_build_102955.log`, `p10r1_assistant_profile_r2_verify_103030.log`, `p10r1_assistant_profile_r2_build_103050.log`. |
| Development build | Physical book `powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean`, exit 0. First proof `p10r1_development_103108.log`, final corrected proof `p10r1_development_checked_103353.log`. No unresolved references or citations. The inherited 36.67894 pt float warning matches the Phase 10 baseline. |
| Release build | Same clean command with `-Release`, exit 1, `p10r1_release_103555.log`. The unchanged guard detected the named pending Agent figure in Chapter 15 before compilation. The retained PDF is the development proof. |

The focused test invocation was:

```powershell
conda.exe run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py tests/test_llm_ipython_kernel.py tests/gui/test_workbench_llm_profile_editor.py tests/test_llm_research_pdf.py tests/test_llm_scientific_memory.py tests/test_llm_supervised_compaction.py tests/gui/test_workbench_a1_source_authoring.py --timeout 480 '--' -k 'python_preview_authorization or line_cell_prepare or saved_assistant_smoke or new_form_save or connection_preview_consent or page or explicit or distinct_exact_authorization or candidate'
```

The figure commands use `tools/agent/pyxcybsim_book_figures.py <prepare|build|verify> --request <physical campaign JSON> --book-root <physical book root> --pyx-root .`. The native listing command uses `python <physical book root>/figures/reports/p10-r1/check_native_examples.py --pyx-root .`. The exact resolved commands and working directories are present in the named wrapper logs. Python/IPython evidence is fake-first. The trusted 3 h scientific results are real native PyxCybSim execution from Phase 10. Modelica/FMU, R/PKNCA and new authenticated model inference were outside this revision.

## Editorial gates

P10-R1 is an editorial candidate. Remaining work includes the genuine Agent capture, technical verification, replacement of its named figure slot, both clean builds and print-size review, then the author's fingerprint-bound decisions and overall acceptance. Publication or promotion requires separate authorization. P11-pre is PLANNED / AUTHOR DESIGN DECISION REGISTERED / NOT STARTED; Phase 11 and Phase 12 have not started. The roadmap adds packages A–E, an author-reviewed Castilian pilot, equivalence and ongoing maintenance for both language editions, bilingual Phase 11 and 12 acceptance and a ready-to-use P11-pre prompt. The four mandatory Phase 11 repairs retain their existing identities and scope. No Spanish manuscript or bilingual infrastructure was created.

## Development PDF and visual QA

The local book commit is `473f6fec71521c62f845eb9445881390551db8e8` on `codex/book-phase10`, directly above the original candidate. The tracked development PDF is `pyxcybsim/build/book/pyxcybsim-book.pdf`, 466 pages, 7,400,422 bytes, SHA-256 `8852cede8ceebc36d2df7864812a3137a43ac522bc46fa17da950ad03c51b408`. Chapter 15 occupies printed pages 415–432 (physical 435–452). The parent occupied physical pages 435–442. The revised contents and release guard reflect ordinary numbered §§15.6 and 15.7 and the ten configuration subsections.

The canonical `tools/agent/audit_book_pdf.py` inventoried all 466 pages and rendered physical pages 15, 35, 420 and 434–454 at 130 dpi (24 pages). It ran via `tools/agent/run_monitored.py` using the bundled document Python, exit 0, log `p10r1_pdf_qa_103655.log`. The selection covers the relevant contents page, both revised cross-references, the complete chapter and both adjacent transitions. The first sandboxed text extraction met a Windows MiKTeX registry access denial. Repeating under managed escalation succeeded without a source change. All page boxes are 432 × 648 pt, with zero rotated pages. The scripted possible-blank flag on physical page 453 is the intentional Scientific Foundations divider. Extracted text contains no unresolved double-question-mark references.

Inspection of every rendered page and of both full-size image pages found the original workflow diagram, the unchanged numerical table, the two distinct screenshot placements, the marked third figure slot and the listings within the page area. The whole-window overview rotates the content within a portrait page (physical 438), and the profiles dialog fits the portrait text area (444). Fine interface text is small, especially secondary fields; the captions spell out the scientific question and the configuration choices. The author's print-size decision remains outstanding. The third slot is on physical page 449. The four unrelated Phase 11 repairs retain their existing priority.

## File and branch inventory

The book commit contains exactly the following paths.

```text
pyxcybsim/build/book/pyxcybsim-book.pdf
pyxcybsim/chapters/00a_pyxcybsim_user_guide.tex
pyxcybsim/chapters/12_pyxcybsim_workbench.tex
pyxcybsim/chapters/13_llm_support.tex
pyxcybsim/figures/campaigns/p10r1-agent-science.json
pyxcybsim/figures/campaigns/p10r1-assistant-profile-r2.json
pyxcybsim/figures/campaigns/p10r1-assistant-profile.json
pyxcybsim/figures/campaigns/p10r1-assistant-workspace.json
pyxcybsim/figures/capture-sheets/p10r1-assistant__agent-science.json
pyxcybsim/figures/capture-sheets/p10r1-assistant__assistant-profile-r2.json
pyxcybsim/figures/capture-sheets/p10r1-assistant__assistant-profile.json
pyxcybsim/figures/capture-sheets/p10r1-assistant__assistant-workspace.json
pyxcybsim/figures/generated/p10r1-assistant/assistant-profile-r2.png
pyxcybsim/figures/generated/p10r1-assistant/assistant-workspace.png
pyxcybsim/figures/manifests/p10r1-assistant__assistant-profile-r2.json
pyxcybsim/figures/manifests/p10r1-assistant__assistant-workspace.json
pyxcybsim/figures/manual-input/p10r1-assistant/assistant-profile-r2_raw.jpg
pyxcybsim/figures/manual-input/p10r1-assistant/assistant-profile_raw.jpg
pyxcybsim/figures/manual-input/p10r1-assistant/assistant-workspace_raw.jpg
pyxcybsim/figures/provenance/p10r1-assistant/assistant-profile-r2.json
pyxcybsim/figures/provenance/p10r1-assistant/assistant-profile.json
pyxcybsim/figures/provenance/p10r1-assistant/assistant-workspace.json
pyxcybsim/figures/reports/p10-r1/README.md
pyxcybsim/figures/reports/p10-r1/agent_figure.py
pyxcybsim/figures/reports/p10-r1/check_native_examples.py
```

The software editorial commit changes exactly `doc/docsource_extension_external_layer.md` and `doc/validation/book_p10_r1.md` on `codex/book-phase10-records`. Its Git identity is available from the delivered commit reference and `git log -1 --format=%H -- doc/validation/book_p10_r1.md`. Both repositories retain their parent candidates in their local history. This revision is a local checkpoint pending the author's desktop signal for the remaining capture. Only the two technical figure fingerprints in the book record currently exist. No publication authorization, push or update to either main branch accompanied the checkpoint.
