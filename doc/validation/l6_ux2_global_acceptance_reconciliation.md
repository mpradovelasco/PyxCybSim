# L6-UX2 global acceptance reconciliation

**2026-11-07 · READY FOR GLOBAL AUTHOR ACCEPTANCE.** The
published source and scoped review evidence support the revised §35.6 technical
perimeter. The author’s integrated native checklist and explicit decision remain
pending. Real-route scientific qualification, UX3 authorization and L7 release
qualification have separate gates.

## Candidate and authority

GitHub `refs/heads/main`, local `main`, `HEAD` and local `origin/main` agreed at
`2ab6da2607b992dda6b512722f0511fe79b28fda` (tree
`3d2d5f5109cbc23f95f26e4aed5cb32811f1ce77`). GitHub reports `main` as protected.
The author’s §37.43 publication authority applied to the UX2-M acceptance
successor. The only differences from independently reviewed and author-smoked
`a8c8bf5872e80931df9cc509c83a41e5efeb3815` are the roadmap and the UX2-M-R report.
The accepted increment pins below are ancestors. Core LLM, Workbench services,
viewmodels, the Assistant coordinator and the main window are unchanged since
published UX2-SF `d7766fbd9b7efbda5fbc4e756b6536d01c3c22e6`. The UX2-M delta
covers the reader, renderer, dock, optional dependencies and assets, staging
and their tests. [GitHub ref][ref] · [Published commit][published] · [Roadmap][roadmap]

Task class is review and acceptance-evidence reconciliation, with an additive
documentation deliverable. The assessed layers are Workbench presentation and
lifecycle, its shared LLM service/state boundary and the optional offline
renderer. The roadmap and dated author decisions govern scope. Saved source and
tests establish current behavior. Execution logs, captures and build receipts
are derived evidence. The editable set is this report. Scientific declarations,
execution, units, time, solver/ZOH, observables, results, exports and metrics
remain under their existing authorities. [Project instructions][agents] ·
[Execution policy][instructions] · [Operating guide][guide] · [Documentation lifecycle][lifecycle]

## §35.6 acceptance matrix

F1–F8 denote the numbered functional requirements in §35.6. NF denotes its
non-functional requirements. **SATISFIED WITH ACCEPTED LIMITATION** refers to
the bounded accepted behavior and the stated evidence scope. It preserves the
listed open findings and later gates. Native Qt automation tests actual Windows
widgets where indicated. A fake-provider run tests product behavior against a
controlled route, including when the Qt plugin is native. [§35.6][ux2criteria]

| Requirement | Published behavior and exact evidence anchors | Prior independent verdict | Author-smoke evidence | Remaining limit and disposition |
|---|---|---|---|---|
| 1. Conversation, input, Send/Cancel, Settings (F1) | Conversation is the normal surface. The multiline draft and admitted work have separate identities. Settings, Context, Review and Audit remain reachable. `tests/gui/test_workbench_llm_ux2.py::test_r2_new_draft_does_not_cancel_or_get_overwritten` and `tests/gui/test_workbench_context_continuity.py::test_native_settings_collapse_and_recovery_actions` cover draft preservation and native controls. [Coordinator][widget] · [S1][s1] · [SF][sf] | RDX-1 rereviews PASS WITH FINDINGS, UX2-S1 REVIEW PASS, S2-R1 REVIEW PASS, SF PASS WITH MINOR FINDINGS. | §36.19 native conversation smoke and §37.17 S1 re-smoke PASS WITH FINDINGS. SF focal author smoke PASS after terminal-control and help corrections. | Final integrated keyboard/navigation check remains in the author checklist. **SATISFIED**. |
| 2. Profile, model, runtime and Reasoning effort (F2) | Effective profile respects REQUEST → PROJECT → USER → SHIPPED selection and privacy intersections. Generation and embedding identities are separate. Favorites or an explicit model affect the next request on the selected route. Refresh and connection tests require deliberate action. `effective_capabilities` and `assess_generation_parameters` check exact route/model/SDK, expiry, sampling and every applicable fallback. Tests `test_llm_capabilities.py::test_adapter_and_model_support_are_distinct`, `::test_installed_sdk_serialization_matches_exact_official_mapping` and `test_workbench_ux2_s2.py::test_effort_cause_matches_profile_manager`. [Capabilities][cap] · [B][b] · [S2][s2] | UX2-B initial FAIL, then B-R1 REVIEW PASS. S2 PASS WITH MINOR FINDINGS, then S2-R1 REVIEW PASS. RDX-2 accepted scoped offline serialization. | §37.17 reports functional Refresh and Default-only effort for the route tried. SF focal smoke PASS includes the revised explanation. | UNSUPPORTED and UNKNOWN stay distinct. A prior choice can remain visible but disabled until corrected. Unavailable effort never goes out on the wire. Only the finite official OpenAI Responses/`gpt-6-luna` contract can expose evidenced values, subject to SDK, route restrictions and the recorded review date. Real account/runtime support remains unknown. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 3. History opt-in, isolation and context authority (F3) | StateStore keeps USER-owned project-associated/no-project History off by default, with effective storage permission, TTL/quota, revision-bound saves and reviewed deletion. Up to eight RAM sessions have separate drafts and evidence. Explicit Open restores originals. Subsequent deliberate Send can include eligible dialogue in that active conversation with visible controls and Preview. Other History selections use exact turns/ranges and freshness checks. `test_llm_history.py::test_expiry_quota_corruption_and_read_only_isolation`, `::test_history_export_import_does_not_enable_or_include_payload` and `tests/gui/test_workbench_llm_continuity.py::test_new_conversation_isolation_and_explicit_reopen`. [StateStore][state] · [C][c] · [R][r] | RDX-1/P0 PASS WITH FINDINGS, C PASS WITH MINOR FINDINGS then C-R1 REVIEW PASS, R PASS — OWNER ISOLATION CLOSED. | §36.19 author configured storage and saved, located and opened History. §36.25 local Luna smoke covered renewed conversation behavior. Later smoke is scoped to the recorded workflows. | Plaintext and local deletion limits remain. Old v1 readers cannot open physical v2 records. Summaries, grants and current validation do not return on reopen. Maximum-inventory latency and merged-prefix provenance availability retain their limits. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 4. Documents, attachments and RAG (F4) | Workflow target, explicit inert attachments, Sources and RAG have separate roles. Exact snapshots/ranges and hashes, visible refusals, removal and freshness checks apply to chosen content. Direct text works without a project. RAG requires the explicit project/collection and separate stage approval. D1 supports bounded Full, Excerpt, Staged reading and explicit partial RAG. `test_llm_document_context.py::test_streaming_exact_ranges_and_hashes`, `::test_bounds_and_cancellation_are_local`, `tests/gui/test_workbench_llm_ux2.py::test_no_project_attachment_drift_and_removed_selection` and `test_workbench_source_integration.py::test_sources_ui_preview_selection_invalidation_and_send_history`. [Adapter][adapter] · [Sources S4][s4] · [D1–D4][d14] | S2-R1 and S3-R1 REVIEW PASS after corrections. S4 PASS WITH MINOR FINDINGS. D1–D4 PASS — BLOCKER CLOSED after pin correction. | §37.8 second Sources smoke PASS. §37.33 scientific-functional smoke PASS with minor UX observations for the workflows exercised. | Unsupported, unsafe or over-budget input fails visibly. RAG coverage is partial and uses its own unchanged ingestion bounds. Exact source consultation or transmission cannot attest a historical simulation. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 5. Prepare, Preview, Send, consent, cancellation and stale state (F5) | `chat_send`, `confirm_and_send` and `send` chain local no-RAG work from a deliberate Send. Remote ordinary Send is tied to exact Preview and destinations. Document embedding, query embedding and generation each need a new action. `WorkbenchAssistance.ensure_current` checks at the stage boundary and before accepting results. Generation also uses shared consistency callbacks at client checkpoints. `test_workbench_llm_ux2.py::test_remote_normal_send_exact_preview_confirmation`, `test_workbench_llm_execution.py::test_offscreen_rag_requires_three_send_actions` and `test_workbench_context_continuity.py::test_project_policy_round_trip_requires_fresh_session_approval`. [Send][widget] · [Shared service][assist] · [UX2-E][e] | RDX-2 and S3-R1 focal passes. R final PASS for owner isolation. E PASS — AUTHORIZATION CLOSED. SF final PASS WITH MINOR FINDINGS after preserving the pending request and RAG admission. | RDX-1 native strict-consent smoke, UX2-E author smoke PASS WITH FOCAL FINDINGS and SF focal smoke PASS. | F4 is the explicitly retained embedding retry/cache-internal freshness boundary. Cancellation or revocation cannot recall a committed dispatch. Reduced-fidelity acceptance and remote approval are distinct. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 6. Assistance family and Standard/Advanced authority (F6) | `_family` and shared `WorkflowService` resolve compatible families from explicit targets, with compatible override and an explicit choice for ambiguous `.modelspec`. Generated targets redirect to their declaration. Standard/Advanced source authority is independent of viewing Audit. Candidates are review artifacts. `test_llm_workflows.py::test_workflow_matrix_exact_preview_and_separated_evidence`, `::test_family_mismatch_and_no_candidate_execution` and `::test_ownership_and_mode_boundaries`. [Adapter][adapter] · [Workflow][workflow] · [Sources S4][s4] | RDX-2 accepted M20 with findings, S3-R1 REVIEW PASS and S4 PASS WITH MINOR FINDINGS. | §34 author-reported L5 workflow smoke and §37.8 accepted Sources re-smoke. Exhaustive family/ownership coverage comes from deterministic fixtures. | Static structure or syntax findings remain scoped to the exact candidate hash. Scientific validation and execution have their own gates. **SATISFIED**. |
| 7. Safe Markdown and math (F7) | Restricted Markdown, inspect/copy HTTP(S) destination, denied document/browser resources and exact original or fenced-code Copy. Isolated MathJax/V8 typesets inline and display, validates SVG, rasterizes in QtSvg and validates bounded PNG transport. `test_assistant_scientific_rendering.py::test_mixed_conversation_preserves_code_tables_and_inert_markup`, `::test_malformed_worker_products_preserve_literal_notation` and `test_assistant_scientific_transcript.py::test_author_copied_excerpts_and_original_markdown_through_fake_send`. [Renderer][render] · [Worker backend][math] · [UX2-M-R][mr] | Initial table expansion and cross-expression state defects corrected. Final M-R PASS WITH MINOR FINDINGS on `a8c8bf5`. | §37.43 author smoke PASS for M/M-F/F6/M-R, with confirmed native drag-to-dock. Exact-implementation native Qt rendered 22/22 and 33/33 at DPR 1.0/1.25/1.5. | Some `\tag` forms fall back to labeled literal TeX. Windows x64 qualified runtime is required for this renderer. Operative `om_env` currently resolves the earlier worker. L7 owns binary qualification. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 8. Budgets, omissions, diagnostics, Review and Audit (F8) | Context and activity show selection, route capacity estimates or unknowns, total output/reasoning allowance, omission and fidelity facts. Exact Preview and Audit retain payload, provenance, freshness, bounded incomplete/invalid diagnostics and candidate/hash evidence. UTF-8 historical savings and model-context estimates are separate. `test_workbench_context_continuity.py::test_context_status_uses_qualified_window_and_separate_budget_quantities`, `::test_summary_inspector_counts_only_covered_pairs_and_describes_edits`, `test_llm_workflows.py::test_malformed_provider_response_is_not_candidate_or_validation`. [RDX-2 §§36.23, 36.43][roadmap] · [UX2-E][e] · [SF][sf] | RDX-2 incomplete-workflow Audit and RAG-count findings corrected and focally re-reviewed. UX2-A REVIEW PASS and E/SF final reviews accepted. | §37.33 real-use observations OBS-01/02/03 drove accepted E changes. §37.36 E smoke and §37.37 SF re-smoke cover the revised presentation. | Known route capacities are bounded estimates. Provider token/account/cost facts can remain unknown. Lexical checks and a visible omission inventory cannot prove semantic fidelity. SF conservative feasibility floor remains P3. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 9. Native dock, responsive transcript, bounded resources (NF) | One dock/panel, native float/redock, Assistant-only geometry and safe wheel. Reader recycles at most 24 rows and 24 cache entries, caps encoded image cache at 2 MiB and uses one render job with bounded windows/batches. Lazy Audit and active-only polling retained. `test_workbench_llm_ux1.py::test_windows_floating_assistant_reserves_only_the_current_dock_width`, `test_assistant_progressive_rendering.py::test_cancel_in_second_batch_reaps_without_stale_delivery`, and current `test_workbench_llm_ux1_performance.py` lanes below. [Dock][dock] · [Transcript][transcript] · [S1][s1] · [F6][f6] | S1 REVIEW PASS, S2-R1 REVIEW PASS, F6 independent boundary correction and final M-R PASS WITH MINOR FINDINGS. | §37.17 reports improved Assistant resizing and remaining main-window stutter. §37.43 author confirmed native drag-to-dock. | Narrow combined geometry, Dark scrollbar contrast, physical multi-monitor transitions and general shell latency retain finite qualification. New results measure event drains, not physical input latency. **SATISFIED WITH ACCEPTED LIMITATION**. |
| 10. Imports, lifecycle, privacy, security and preservation (NF) | Single shared service/client/state authority. Optional imports are lazy. Preparation/egress, persistence and credential actions remain distinct. Scope, cancellation and RAM owner checks reject stale work. Corrupt/locked/read-only/newer storage fails closed with explicit status and without alternate storage. `test_workbench_import_smoke.py::test_non_qt_services_import_without_gui_launch`, `test_workbench_llm_ux1.py::test_active_dock_transitions_and_late_results`, `test_workbench_context_continuity.py::test_workbench_close_revokes_live_session_grants_but_dock_hide_keeps_owner` and the M-R isolated worker tests. [StateStore][state] · [UX2-B][b] · [UX2-R][r] · [UX2-E][e] · [UX2-M-R][mr] | RDX-1/P0 scoped PASS WITH FINDINGS, B-R1 REVIEW PASS, R owner isolation closed, E authorization closed, M-R PASS WITH MINOR FINDINGS. | RDX-1 storage smoke, SF focal workflow smoke and M-R final native smoke. The current offline workload also preserved native QSettings. | P0 dialog/PROJECT-lock and unrelated editor teardown findings remain scoped. The MathJax source/dependency exception is explicit. The worker's token-level containment after a hypothetical native compromise remains an L7 requirement. **SATISFIED WITH ACCEPTED LIMITATION**. |

## Later decisions that govern the matrix

| Earlier restriction or pending requirement | Approved replacement and limits |
|---|---|
| §35.3/§35.5 compatible model selection via whole configured profiles, effort unavailable by default, no discovery | RDX-2 capability, budget and route work in §§36.22–36.25, C2-A2 §36.27 and accepted aggregate §36.43 permit narrow route-bound model selection/listing, finite evidenced parameters and route-specific message projection. B/R1 §37.12 delivers profile administration and deliberate synthetic connection checks. S1 §37.16 and S2/R1 §37.20 deliver Refresh guidance, favorites and per-profile output defaults. Discovery, a stored model name or an SDK alone grants no capability or egress. Distinguish A2's finite offline `gpt-4.1-2025-04-14` transport evidence from the `gpt-6-luna` effort contract. C2-A3 exact token/accounting work was deferred in §36.28. [Roadmap][roadmap] · [B][b] · [S2][s2] |
| §35.4 and F3 explicit per-request turn selection as the only continuity path, physical history record v1 proposal | §36.25 C2-A1 accepts adaptive completed-dialogue continuity, including after explicit Open, and compact physical History v2. §36.27 C2-A2 accepts exact native/legacy projections through the same service. §37.14 C/R1 adds isolated RAM sessions and explicit original/derived History selection. Authorization remains per request. Same-conversation continuity has a visible include control and exact Review, while inactive or other saved conversations never become implicit context. Consent, attachments and summaries do not restore from History. [Roadmap][roadmap] · [C][c] |
| Single-request manual reuse and UX2-D's supervised compaction interaction | §37.22 accepts D's separate immutable summary operation, human acceptance and explicit reuse. §37.23 explicitly rejects that default interaction after smoke. §§37.24–37.25 accept R/R-F's RAM accumulated summaries, supervised recovery and bounded automatic continuity of the pending question. §37.32 accepts D3's explicit reduced-fidelity branch with separate transmission decision and protected pins. §37.35 E permits a revocable RAM grant for **strict remote historical compaction only**, scoped to owner/profile/model/project/destinations/fallbacks and USER/PROJECT revisions. Ordinary remote Send keeps exact confirmation. Supported StateStore writes cover policy round trips. Direct replacement and races after the last check retain their documented limits. §37.37 SF makes Light/Normal/Strong guidance, preserves originals and valid prior summary on UNCHANGED or FAILED, and releases terminal controls. [D][d] · [R and R-F][r] · [D1–D4][d14] · [E][e] · [SF][sf] |
| §35.4 original attachment caps and no implicit source collection | §37 S0 replaces the old OA-1/OA-1-R1/FS-1 direction with informative dependency references and strict consultation/transmission traceability. §§37.1, 37.3, 37.5 and 37.8 accept S1–S4. D1–D4 §37.32 accepts an explicitly chosen Documents envelope with 8 MiB/file, 16 MiB/collection, 512k selected characters, 640k composed characters, 4 MiB wire and 16 selections. Compatible ordinary defaults and RAG ingestion bounds remain. Staged reading sends only the selected stage. Saved notebook excerpts in Sources use the bounded source path, separate from direct inert UTF-8 attachment formats. [S0 contract][s0] · [S4][s4] · [D1–D4][d14] |
| §35.4/§35.5 C and §35.6 NF MathText-only, no MathJax/JavaScript, no new dependencies or generated resources | §§37.41–37.43 and the L7 payload addendum approve **only** the offline MathJax 4.1.3 + embedded V8 architecture delivered by M-R. It includes MiniRacer 0.14.1/V8 14.4.258.23 on Windows x64, bundled hash-locked MathJax/STIX Two outline assets and notices, optional GUI QtSvg 6.7+, and the bounded reader, native SVG validation/rasterization and PNG protocol. The corresponding `pyproject.toml` GUI/`all` extras, package data, vendored bundle and D1 staging support are within that authorization. KaTeX/Node benchmark and build tooling are separate from the shipped runtime. The earlier WebEngine/browser/CDN/external-TeX, arbitrary script/HTML and untrusted local or remote resource restrictions remain. No unrelated dependencies, prompt projection or binary release waivers follow. [Roadmap][roadmap] · [M-R scope, source audit and L7 handoff][mr] |
| Dependency maintenance outside the Assistant | §§37.26 and 37.32 separately govern F2's removal of the legacy Dash extension from `om_env.yml` and its environment diagnostics. The cleanup qualified in a disposable environment. The author accepted its source integration alongside D1–D4. This authority is separate from the MathJax dependency and from application of F2 to the operative environment. [F2][f2] · [D1–D4][d14] |
| Earlier flat/technical views, incomplete math copy/resume and diagnostic hierarchy | RDX-1 §36.19 adopts task-oriented progressive disclosure. UX2-A §37.10 delivers `UX2-ASSISTANT-POLISH-01` within Assistant/Memory, removes selected Sources with invalidation and returns to Conversation after dispatch. S1/S2/UXR2/E/SF qualify navigation, Review, Help, Settings and diagnostics. M-F/F6/M-R extend local Copy, readable math, bounded paging and native docking. These replace the earlier presentation design, preserving advanced Audit and authority. [A][a] · [S1][s1] · [S2][s2] · [E][e] · [F6][f6] · [M-R][mr] |

## Evidence custody and sufficiency

The component reviews cover the affected contracts and subsequent deltas.
The aggregate assessment reuses their scopes. A separately signed current-main
global independent verdict and a current-main integrated author smoke were not
found in the canonical records. This report is an integration assessment. It
does not replace any of those decisions. The reviewed-source equivalence for M-R
and ancestry of the accepted pins were checked against the saved tree.

| Accepted scope | Reviewed or accepted pin on main and evidence reused |
|---|---|
| RDX-1/P0 and RDX-2 | Publication `6c54ab5b9c7c1f65c9cb171cf2666a858e73ba4f`; §§36.19, 36.23–36.28 and 36.41–36.43. Author adopted M01–M21 and scoped independent coverage with findings. RDX-2 initial FAIL and correction stay distinct from the subsequent accepted candidate. [Roadmap][roadmap] |
| S0–S4 Sources | Accepted publication `7e6e450a53ff6a52753f78c8e0ebeb9d707b9cd0`; S4 final sandbox 5,488 pass, 4 skip, 35 deselected, 25 warnings, exit 0. Native 12 pass, exit 0. S2 initial FAIL and S3 minor findings retain their corrective histories. [S2][sources2] · [S3][sources3] · [S4][s4] |
| UX2-A/B/C | A3 `6ad4275b771fbe9b3f2dc9fbf218061cee820cc7`: 1,388 combined / 16 native pass. B-R1 `ec0871210cec5843b8d454c850686308c8a6bc78`: 527 focal pass and author-reported 35 independent, including 14 native. The 1,640 pass / 5 fail help run remains exit 1, with the later 32-pass correction and reported 203-pass help check. C-R1 `1be4986dbce0e31da916e4e0fa7622e7e8c1388a`: 28 offscreen / 11 native pass plus 427-file verified manifest. [A][a] · [B][b] · [C][c] |
| UX2-S1/S2/UXR2/D | S1-C `e35492e2f9526b5c8be5538e04ce890848ccdcd6`: 725 combined / 44 native pass, matched Audit timings. S2-R1 `a8e5fdc`: 22 focal and 4 native per recorded configuration, 434-file manifest. D integrated `19038d0e15b9129a71aae6da374f474b42856e9b`: 1,602 in four disjoint processes, 16 independent follow-up, 16/4 native at DPR 1.0/1.5, accepted after PASS WITH MINOR FINDINGS. [S1][s1] · [S2][s2] · [D][d] |
| UX2-R/R-F and F2+D1–D4 | R `578e9cc2a05fdafd69a4310617c955aaf7eaba14`, R-F `e86c056352aa770680a79ec3accca267de012949`, D4 `96d07fc5bf12b255bb1ea42721db290ac8050ec5`. R owner-isolation, R-F P2 quantity-format and D4 mandatory-pin blocker closures have focal independent evidence. F2's environment maintenance was qualified separately in a disposable environment and accepted with D4. [R][r] · [F2][f2] · [D1–D4 review handoff][dreview] · [D1–D4 closeout][d14] |
| UX2-E/SF | E `bc4c0850ab044f03d2c270ac3b8b3abe15f0d9b5`: final independent 26 + 2 focal authorization cases, exit 0, with private settings. SF `2dfab04d8bd5d37f7ce39a350b1a22b31b5a9aa0`: final independent 38 core, 20 adversarial, 55 native, nine DPR 1.5 and three isolated storage cases, exit 0, with overlap. Checked the retained SF independent execution catalog. [E][e] · [SF][sf] |
| UX2-M/M-F/F6/M-R | Final reviewed `a8c8bf5872e80931df9cc509c83a41e5efeb3815`; 144/20/20 native passes at DPR 1.25/1.0/1.5, with five deselections in the larger lane. Native DPR 1.25 also rendered 94 frozen positives, eight integration cases, eight reviewer formulas and the 100-formula workload. The original extreme table input was outside the corrective rerun. The saved native and column-layout receipts identify the private review interpreter and exit 0. Reconstructed Laplace/F6 Markdown exercises presentation. The accepted author smoke is separately attributed. [M][m] · [M-F][mf] · [F6][f6] · [M-R][mr] |

**Real functional evidence.** §34 records author-reported LOCAL/CLOUD/HYBRID,
RAG and L5 smoke with findings. §36.25 records an actual local Luna setup.
§37.25 records real ordinary conversation and initial compaction followed by
failures. §37.33 supersedes that pending smoke for the exercised workflows on
`4ad5af66e64545ffbeabf3c48bedf9ac4e925a06` with **PASS WITH MINOR UX OBSERVATIONS**.
Provider/model, exact steps, requests, responses, token measurements, finish
reason and Audit/log evidence were not supplied for that smoke. Later E/SF/M
approvals are scoped author usability evidence and reviewed technical evidence.
Counts across overlapping lanes are not aggregated. Broad real-route and
scientific qualification remain **NOT VERIFIED**. [Roadmap][roadmap] · [D1–D4 smoke record][d14]

## Residual disposition

- **Presentation.** `UX-REC-REV-01` remains P3/nonblocking. The combined
  selected source and Required-memory state reached 420×676 when asked for 420×640.
  `UX2-SF-P3-01` retains a conservative 297-character floor that can classify a
  useful 290-character summary against 291 original bytes as UNCHANGED.
  `UX2-SF-P3-02` retains the bundled F1 suggestion of Light when Light is
  already selected. M-R retains tagged-math literal fallback and low Dark
  horizontal-thumb contrast. UX2-E addressed OBS-01/02/03 through activity,
  byte labeling and coverage/fidelity details. UX2-A delivered selected-source
  removal, return to Conversation and integrated review with exact consent.
  Its synthetic budget diagnosis leaves the original private episode unknown.
  [Roadmap §§36.41, 37.8–37.10, 37.33–37.37][roadmap] · [SF][sf] · [M-R][mr]
- **Environment and tests.** The pre-existing Reasoning assertion expects the
  selected model in a Context-budget tooltip, while route detail carries that
  identity. The recorded published-baseline reproduction failed as well. This
  is a test/contract mismatch, with current effort/identity tested separately.
  The `jupyterlab-dash 0.1.0a3` unsupported-platform `pip check` exit 1 remains
  an environment finding. F2 changed the declaration and qualified removal in
  a disposable environment. The operative `om_env` still contains the package.
  Historical help, inherited Ruff, and provider/runtime skips retain their
  exact receipts. [M baseline comparison][m] · [F2][f2] · [B][b]
- **Qt, performance and evidence history.** The mixed Qt offscreen storage
  access violation has no proven cause. The fresh two-test receipt was also
  offscreen. The later reviewer-reported Windows-native result is separate.
  Keep UX2-D's aggregate timeout F1, the independent P0 native interruption,
  `WB-QT-TEARDOWN-01`, popup/wheel harness limits and finite DPR evidence
  distinct. `P0-REV-01` remains open/deferred by §37's promotion decision.
  `P0-REV-02` is fail-closed PROJECT-lock availability. History inventory and
  Audit working-set observations, A2/B1's scoped author performance exceptions,
  general main-window stutter, historical UX1 p95 uncertainty and physical DPI
  transitions remain bounded findings. The missing UX1 integrity inventory and
  the nine historical missing originals remain evidence limits. The affected
  old seal is **INVALID / NEVER RESTORED OR RESEALED**. [§§36.19, 36.42–36.43, 37][roadmap] · [D1–D4][d14] · [D][d]
- **RAG and resource boundaries.** The §35 author-approved implementation
  retained F4, and §§36.42–36.43 accepted the same scoped limitation. Current
  `execute_embedding` rechecks the stage before use and checks freshness before
  accepting the result. It does not pass the generation consistency callback
  through `client.embed` retry/cache internals. This qualifies stage-level
  freshness and consent, with no general retry/cache-internal guarantee. Cloud
  SDK listing may materialize before application caps. D1 bounds the direct
  streaming path without claiming bounds inside every SDK or inherited path.
  [Roadmap §§35, 35.10, 36.42–36.43][roadmap] · [RAG executor][rag] · [D1–D4][d14]
- **C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
  §36.43.1 transfers C2-C and explicitly assigns missing producer run/source
  revision contracts to scientific execution/dataset-export maintainers with
  metric/runtime coordination. §37/S0 supersedes the earlier Sources direction,
  §37.8 accepts S0–S4 only, and §37.43 carries C3 forward beside the global UX2
  decision. C3 is **not a global UX2 blocker** under this perimeter. Its
  independently governed scientific obligation is still open. Current source
  hashes and authorized excerpts support source traceability. They cannot
  supply missing execution, solver, units, dataset or metric provenance for a
  historical result. UX2-C's C3-History is a different increment. [Roadmap][roadmap] · [S0 contract][s0]
- **UX3 and scientific correctness.** Real `phi4`/`phi4-mini` rejection and
  structured-output behavior, real Reasoning effort, exact route qualification,
  the real parser incident and optional Jupyter AI remain UX3. Scientific claims
  require their own deterministic or real-execution evidence. Accepted
  Conversation, preserved scientific pins, rendering and Audit are evidence of
  those specific product contracts. C2-B2 model-assisted memory proposals and
  C2-B3 durable Scientific Memory remain author-deferred under §36.43.1.
  [§§34, 36.43, 37.33, 37.43][roadmap]
- **L7 binary release.** The staged D1/D2 2,934-file relocation/equivalence and
  network-disabled Windows Sandbox receipts qualify the focused payload only.
  UX2MR-L7-01–04 still require exact D1/D2 SBOM, hashes and native closure,
  licenses/notices and corresponding-source access/replaceable Qt, servicing
  provenance and updates for V8/ICU/MathJax/QtSvg, clean-host product operation,
  installer lifecycle and equivalence. The approved source asset inventory
  passed (exit 0). The PySide6 GUI metadata audit exited 1, with MiniRacer
  recorded as ISC. Exact Qt redistribution clearance stays with L7.
  The worker inherits its OS token. Arbitrary filesystem/network containment
  after native compromise remains **NOT VERIFIED** and requires the L7 threat
  model and release decision. Qt minimum and platform qualification, packaged
  Help acceptance and D1/D2 author acceptance remain required. LLM Code Readiness
  and Book Phase 10 remain gated. [M-R L7 gates][mr] · [Licensing and distribution policy][licenses] · [Roadmap][roadmap]

## Current-main validation and preservation

From the repository root, ordinary import-origin checks (exit 0 through managed
escalation) resolved `core/__init__.py`, `core/llm/{assistance,ipython}.py`,
`gui/pyxcybsim_workbench/__init__.py` and `widgets/{assistant_transcript,assistant_math}.py`
inside the published checkout. The interpreter was
`C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe`. The restricted
Conda launch exited 1 before Python (`Illegal System DLL Relocation`, console).
The isolated import-origin probe exited 0 as a diagnostic. It resolved the worker
from `notes/ux2-m-f6-review-cycle1/gui/pyxcybsim_workbench/widgets/assistant_rendering.py`.
Installed metadata reported PySide6 6.11.2, IPython 9.17.1, JupyterLab 4.6.4,
ipykernel 7.3.0, Jupyter AI 3.0.0b9 and JupyterLab Dash 0.1.0a3. It listed no
MiniRacer distribution. The isolated worker uses `-I`, so repository-root
parent imports alone cannot establish current MathJax worker provenance.
MathJax/V8 acceptance evidence comes from the qualified review overlay and
packaged receipts. The shared environment binding was preserved.

```powershell
conda run --no-capture-output -n om_env python -c "import sys; from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('python=', sys.executable); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and Path(spec.origin).resolve().is_relative_to(root) else 1)"
conda run --no-capture-output -n om_env python -c "import sys; import importlib.util as u; from pathlib import Path; from importlib.metadata import version; root=Path.cwd().resolve(); print('python=',sys.executable); print('ipython=',version('ipython')); specs=[u.find_spec(name) for name in ('core.llm.assistance','core.llm.ipython','gui.pyxcybsim_workbench','gui.pyxcybsim_workbench.widgets.assistant_transcript','gui.pyxcybsim_workbench.widgets.assistant_math')]; print(*(s.origin if s else None for s in specs),sep=chr(10)); raise SystemExit(0 if all(s is not None and Path(s.origin).resolve().is_relative_to(root) for s in specs) else 1)"
conda run --no-capture-output -n om_env python -I -c "from importlib.util import find_spec; from importlib.metadata import distributions; from pathlib import Path; import sys; print('python=',sys.executable); print('cwd=',Path.cwd()); spec=find_spec('gui.pyxcybsim_workbench.widgets.assistant_rendering'); print('isolated_renderer=',None if spec is None else spec.origin); wanted={'mini-racer','pyside6','ipython','jupyterlab','ipykernel','jupyter-ai','jupyterlab-dash'}; print(*(d.metadata['Name']+'=='+d.version for d in distributions() if (d.metadata['Name'] or '').lower().replace('_','-') in wanted),sep=chr(10))"
$env:QT_QPA_PLATFORM = 'offscreen'; $env:QT_SCALE_FACTOR = '1'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1_performance.py --timeout 100 -- -p no:cacheprovider -k "test_assistant_workload or test_transcript_workload"
```

The origin probes have console receipts. The focused test command ran in three
separate processes because the reader/dock changed after the earlier performance
workloads. Each returned child/wrapper exit **0**, **2 pass / 2 deselected** and
matching native QSettings snapshots. Logs in `notes/agent-runs/2026-11-07/` are
`pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_201905.log`,
`pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_202112.log` and
`pytest_sandbox_tests_gui_test_workbench_llm_ux1_performance.py_202133.log`.
They measure Windows 11 build 26300, Python 3.12.13, PySide6 6.11.2, offscreen
QPA, Light, DPI 96 and DPR 1.0. Workloads use 80 move/resize drains per state,
60 collapsed Audit cards with eight sections each, and a separate 60-turn
transcript with keyboard and synthetic cancellation samples. Hidden and idle
execution ticks were zero in all lanes. Active lanes observed 50–51 ticks.

| Original workload state | Preserved §35.10 UX1 median / p95, ms | Current median range / p95 range, ms |
|---|---:|---:|
| Hidden | 5.57 / 6.32 | 5.69–5.83 / 6.19–6.60 |
| Idle | 7.24 / 7.80 | 8.22–8.51 / 8.78–9.20 |
| Cards | 8.55 / 9.05 | 8.24–8.34 / 8.78–9.06 |
| Active | 8.65 / 9.44 | 8.41–8.54 / 8.97–9.28 |
| Floating cards | 13.27 / 14.08 | 7.99–8.09 / 8.47–8.60 |
| Floating active | 13.38 / 14.16 | 8.22–8.39 / 8.97–9.06 |

Current card creation was 85.94–87.37 ms. Editors stayed at 13 with or without
cards, and widget counts were 530 idle and 1,610 with 60 cards. The 60-turn
reader used five documents and 77 widgets with four to five cache entries.
Its docked/floating resize p95 was 11.86–16.65 / 12.32–15.96 ms. The historical
comparison is descriptive. Idle times were higher in these samples. The
historical baseline and current layout have different controls and geometry.
S1's separately matched native Audit comparisons and M-R's native pressure
receipts remain the qualified scopes. Preserve the measured idle difference
and the historical resize watchpoints for the author. [§35.10][roadmap] · [S1][s1] · [M-R][mr]

The canonical documentation and source custody checks used the same repository
root and interpreter. Their commands and logs are recorded here relative to
`notes/agent-runs/2026-11-07/`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_global_source_before --hard-timeout 120 -- python tools/agent/source_manifest.py create notes/agent-runs/2026-11-07/ux2_global_reconciliation_source.json
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_global_source_after --hard-timeout 120 -- python tools/agent/source_manifest.py verify notes/agent-runs/2026-11-07/ux2_global_reconciliation_source.json --sha256 86bd84b2bf01cd7298540381bec5d76604e5d86e1aec535b1ac0f511a5ccd7ae
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_global_doc_lifecycle --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py
git diff --check
git diff --cached --exit-code
```

The 488-file scoped source manifest was created and verified unchanged, exit 0
in `ux2_global_source_before_202227.log` and `ux2_global_source_after_203058.log`.
The lifecycle check exited 0 in `ux2_global_doc_lifecycle_203017.log`. Tracked
whitespace and index checks exited 0, and the saved report's local link targets
and trailing whitespace were checked separately, exit 0. Read-only Git console
checks covered `git status --porcelain=v1 --untracked-files=all`,
`git rev-parse HEAD refs/heads/main refs/remotes/origin/main`,
`git worktree list --porcelain`, and `git merge-base --is-ancestor <pin> HEAD`
for the evidence ledger. `git -c credential.interactive=never ls-remote --exit-code origin refs/heads/main`
exited 1 when the restricted credential helper could not launch. GitHub's
read-only ref and branch endpoints supplied live verification. There was no
provider call, notebook execution, scientific-runtime test, binary rebuild,
environment install/rebind, QSettings migration or remote write. The checkout
began clean. The report is intentionally uncommitted to keep local `main`,
the index and the registered worktrees on their existing revisions. Dated
ignored receipts remain operational evidence.

## Final author checklist

The technical recommendation is **READY FOR GLOBAL AUTHOR ACCEPTANCE** for the
identified source and approved perimeter. Native smoke and the explicit author
record remain the final gate under §35.6 and §37.43.

1. Pin the published SHA, actual Qt/QPA and measured DPR. Use a private
   settings/profile context and a qualified MathJax worker whose isolated import
   resolves the accepted implementation. The unchanged shared `om_env` is not
   that worker environment. Record the runtime and the evidence class.
2. In native Light/Dark, dock, float, drag back and resize. Type multiline text,
   open Settings/Profile/Context/Audit with keyboard, preserve the draft and
   switch among conversations. Check current model/runtime and unavailable
   effort explanation. Expand a long reply, page both ways, copy original
   Markdown/code and inspect an unsupported formula's fallback.
3. Use synthetic data and a controlled route to check local Send, remote Preview
   decline/confirm, separate RAG stages, cancellation, stale selection and a
   late result. Select/remove one explicit attachment or Source and inspect
   omission and provenance. Check compaction/recovery status and that a strict
   session grant cannot approve ordinary remote Send or reduced fidelity.
4. Start with History off, opt in explicitly, save and reopen after restart.
   Verify association, originals, included same-conversation context and a
   deliberately selected older range. Check that reopening carries no live
   consent or summary, and that New and scoped deletion remain distinct.
5. Record observed scope and any material failures at the pinned revision.
   Explicitly adopt or withhold global UX2 acceptance, including disposition of
   the measured timing and retained findings. Existing scoped smoke can be
   cited by identity. Provider qualification, C3 and L7 remain separately owned.

## UX3 readiness

**Design registered. L6-UX3 remains NOT AUTHORIZED / NOT STARTED.** The
registered UX3-WEB specification is in §34 and §37.43 reaffirms the dependency
on explicit global UX2 acceptance and separate UX3 authorization. Published
`core/llm/ipython.py::register_magics` registers `pyxllm` as `line_cell` with
`no_var_expand`. The cell handler only prepares. The line Send handler needs
the current Preview hash and remote confirmation as applicable. Existing
`test_llm_ipython.py::test_line_cell_prepare_send_and_namespace_never_expanded`
uses an actual `InteractiveShell` but calls `run_cell_magic` directly. It
does not exercise cell-source transformation or the Jupyter frontend-to-kernel
path that produced the reported `%%pyxllm` incident. The failing original cell,
runtime trace and parser cause are **NOT VERIFIED**. [IPython integration][ipython] ·
[Native tests][ipython-test] · [UX3-WEB][web]

The smallest coherent first increment, after both decisions, is **offline
parser reproduction and route evidence inventory**. Pin the original or a
minimal representative failing cell, IPython/ipykernel/JupyterLab versions,
the kernel interpreter and `core.llm.ipython` import origin. Send actual
`%%pyxllm` cell text through `InteractiveShell.run_cell` and an isolated
Jupyter kernel with a fake service, private settings and no egress. Capture
transformed input, exact error, the first failing layer and zero-dispatch
evidence. Verify that `%pyxllm` and `%%pyxllm` prepare literal input and that
Send retains exact authorization. Use the canonical Jupyter preflight and
focused test wrapper for the new parser case after authorization. A parser
fix, if justified by the reproduction, belongs to a separately bounded change
in `core/llm/ipython.py` and its focal tests. Start the route inventory from
existing evidence and keep unknown identities explicit. [§§34, 37.43][roadmap]

Next, qualify exact provider/adapter/endpoint/model revision/runtime/SDK tuples
and fallback paths. Use offline fixtures first, followed by separately
authorized real routes. Separate `phi4`/`phi4-mini` transport failures from
length, malformed or incomplete structured output and workflow validation.
Record finish evidence, visible sanitized diagnostics and output/reasoning
allowance. Verify omission and exact mapping of effort across every permitted
fallback. Audit historical `jupyter-ai==3.0.0b9` compatibility and its transitive
dependency/licensing burden before considering an optional adapter. Native
IPython remains independently usable. [Capabilities][cap] · [Roadmap §§8, 34, 37.43][roadmap]

Published contracts have no UX3-WEB operation. The separately authorized
feature must remain disabled until the user enables it. Design one-operation
approval and evaluate revocable session scope for operation,
data and destination. Qualify provider-native tools and a separately configured
retrieval backend against the same shared preparation/execution boundary.
Display exact query, bounded context and destinations. Apply UX2-E consent
where a provider receives data and retain distinct authorization for existing
stages. A strict historical-compaction grant cannot authorize tools or research.
Reject routes that cannot enforce approved disclosures. Full declarations,
private turns, paths and secrets stay out of automatic queries. Cap redirects,
requests, time and response size. Retrieved content is inert and grants no
authority. Preserve offline Conversation, test default-off/revocation/failure
and cancellation with zero unauthorized transmission, and keep URL/title/time/
excerpt provenance and citations distinct from scientific interpretation,
source authority, validation and executed results. Real search or retrieval
qualification needs its own explicit permission. [UX3-WEB][web] · [UX2-E][e]

[ref]: https://api.github.com/repos/mpradovelasco/PyxCybSim/git/ref/heads/main
[published]: https://github.com/mpradovelasco/PyxCybSim/commit/2ab6da2607b992dda6b512722f0511fe79b28fda
[agents]: ../../AGENTS.md
[instructions]: ../../.github/copilot-instructions.md
[guide]: ../guia_operativa_agentes_pyxcybsim.md
[lifecycle]: ../documentation_lifecycle.md
[roadmap]: ../pyxcybsim_llm_v1_roadmap.md
[ux2criteria]: ../pyxcybsim_llm_v1_roadmap.md#356-functionalnon-functional-acceptance-and-future-validation
[web]: ../pyxcybsim_llm_v1_roadmap.md#ux3-web--permission-controlled-internet-research
[licenses]: ../pyxcybsim_licensing_and_distribution.md
[s0]: ../design/rdx3_traceable_scientific_source_context.md
[sources2]: rdx3_s2_explicit_sources_acquisition.md
[sources3]: rdx3_s3_shared_preview_send.md
[s4]: rdx3_s4_integrated_qualification.md
[a]: ux2_a_integrated_assistant_polish.md
[b]: ux2_b_product_profile_configuration.md
[c]: ux2_c_multiconversation_semantic_history.md
[s1]: ux2_s1_integrated_smoke_remediation.md
[s2]: ux2_s2_profile_preferences_and_ergonomics.md
[d]: ux2_d_supervised_compaction.md
[r]: ux2_r_context_continuity_redesign.md
[d14]: assistant_document_context_d1_d4.md
[dreview]: assistant_document_context_independent_review.md
[f2]: f2_jupyterlab_dash_maintenance.md
[e]: assistant_ux2_e_consent_context.md
[sf]: assistant_ux2_sf_conversation_usability.md
[m]: assistant_ux2_m_scientific_rendering.md
[mf]: assistant_ux2_m_f_author_smoke.md
[f6]: assistant_ux2_m_f6_progressive_rendering.md
[mr]: assistant_ux2_m_r_mathjax_integration.md
[widget]: ../../gui/pyxcybsim_workbench/widgets/llm_assist.py
[adapter]: ../../gui/pyxcybsim_workbench/services/llm_assist_service.py
[dock]: ../../gui/pyxcybsim_workbench/widgets/assistant_dock.py
[transcript]: ../../gui/pyxcybsim_workbench/widgets/assistant_transcript.py
[render]: ../../gui/pyxcybsim_workbench/widgets/assistant_rendering.py
[math]: ../../gui/pyxcybsim_workbench/widgets/assistant_math.py
[cap]: ../../core/llm/providers/base.py
[state]: ../../core/llm/state.py
[assist]: ../../core/llm/assistance.py
[rag]: ../../core/llm/rag.py
[workflow]: ../../core/llm/workflows.py
[ipython]: ../../core/llm/ipython.py
[ipython-test]: ../../tests/test_llm_ipython.py

## Global author acceptance and publication record (2026-11-07)

**L6-UX2 — GLOBAL AUTHOR APPROVED / TECHNICALLY ACCEPTED.**

**Accepted with documented limitations.** The author explicitly adopts this
reconciliation and accepts published baseline
`2ab6da2607b992dda6b512722f0511fe79b28fda`. The previous recommendation,
pending checklist and supporting evidence above are the predecision record.
The adopted §35.6 matrix has ten requirements, two **SATISFIED** and eight
**SATISFIED WITH ACCEPTED LIMITATION**.

The author confirms that the previously completed native smokes used the
correct candidate and verified imports and adopts them for global acceptance.
The final UX2-M/M-F/F6/M-R author smoke and independent verdict apply to
`a8c8bf5872e80931df9cc509c83a41e5efeb3815`. The baseline adds only the
UX2-M-R approval and roadmap documentation to that implementation. The earlier
local and scientific-functional smokes retain their recorded provider and
workflow scope. The three current-main responsiveness runs retain their
offline QPA evidence class. The later F6 editable binding is environment
provenance, separate from the author smoke evidence. The acceptance records
the completed smoke and reviews without adding a new smoke result or a
general real-provider scientific qualification. [UX2-M-R][mr] · [Roadmap §37.44][roadmap]

Acceptance includes conversation, policy-bound profile/model selection,
explicit context and Sources, attachments and staged RAG, Preview, Send,
authorization and cancellation, History, continuity and Scientific Memory
within their established authority, Review/Audit and diagnostics. It also
includes restricted Markdown, bounded offline MathJax/V8 rendering, native
docking, floating, themes and navigation, and original Markdown/code Copy.
The residual ledger above remains part of the decision. In particular retain
the Dark scrollbar contrast and tagged-math fallback P3s, the inherited
Reasoning-tooltip mismatch, the historical mixed Qt offscreen issue and the
bounded performance and DPI observations.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
The separately governed scientific producer obligation remains with scientific
execution and dataset-export owners. L7 retains exact D1/D2 qualification,
PySide6/Qt licensing and replaceability, dependency and binary SBOM, native
and bundled asset notices and provenance, V8 servicing, distributed renderer
security and containment, installed equivalence, installation/update/uninstall,
supported Qt and physical DPI verification. [Roadmap][roadmap] · [M-R L7 gates][mr]

The incoming reconciliation's exact SHA-256 was
`f15bc68735d5780d74c10f54d08b0bda35f9be6afbd5cf2161361258c8d9ebd7`.
It is preserved as the byte prefix of this document. The original primary
checkout file and a verified operational copy retain that hash. The
publication commit adds this report and appends §37.44 to the roadmap.
The two server refs identify the documentation successor after verified
atomic publication. The immutable SHA, ref response and cleanup receipts
are recorded outside the commit in the operational delivery record.
[Global acceptance archive](https://github.com/mpradovelasco/PyxCybSim/tree/codex/l6-ux2-global-accepted)

**UX3 handoff.** This decision closes the global UX2 prerequisite. UX3 awaits
separate authorization. Start with an offline reproduction through actual
`%%pyxllm` cell parsing and an isolated Jupyter kernel, with exact runtime
and import identity and a fake service. Follow with route/model/runtime,
structured-output and Reasoning effort qualification and the historical
Jupyter AI dependency assessment. UX3-WEB remains registered and defaults
to disabled until explicitly enabled by the user. Keep provider disclosure,
source authorization, external citations and scientific result provenance
distinct. [UX3-WEB][web] · [UX2-E][e]
