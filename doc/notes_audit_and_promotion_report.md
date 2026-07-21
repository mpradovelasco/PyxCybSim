# Notes audit and promotion report

Audit date: **2026-07-22**  
Scope: every Markdown file below `notes/` at the audit boundary, plus the new
tracked boundary file `notes/README.md`  
Result: **complete classification; no unresolved cases**

## Summary and counts

The initial inventory contained 39 Markdown files. All were ignored by Git and
none was tracked or merely untracked. This audit adds one versioned control file,
`notes/README.md`, so the final classified inventory contains 40 Markdown files.

| Primary classification | Count | Result |
| --- | ---: | --- |
| A. Promote to canonical documentation | 1 | New boundary README retained at the root of `notes/` as the documented control exception. |
| B. Merge into existing canonical documentation | 0 | Durable rules were derived across the audit, not copied from one source note. |
| C. Archive as historical context | 2 | Rewritten, labeled histories created under `doc/archive/implemented_designs/2026-07-22/`. |
| D. Keep under `notes/` as operational evidence | 37 | Existing ignored evidence retained in place. |
| E. Delete as obsolete duplication or noise | 0 | Conservative retention avoids losing provenance or breaking historical references. |
| **Total final Markdown inventory** | **40** | **Every file classified exactly once.** |

Promoted files: 1. Merged files: 0. Archived source notes: 2. Retained
operational notes: 37. Deleted files: 0. Unresolved cases: 0.

## File-by-file classification

Classification letters refer to the categories above. “Book” checks used the
current CybSim book through the repository symlink, read-only; the book was not
modified.

| Source note | Classification | Canonical destination | Action | Current authority checked | Conflicts/staleness | Final status |
| ----------- | -------------- | --------------------- | ------ | ------------------------- | ------------------- | ------------ |
| `notes/README.md` | A | `notes/README.md` control exception; policy in `doc/documentation_lifecycle.md` | Create durable boundary and retention instructions | `.gitignore`, agent log paths, operational guide | New file; no prior boundary README | Tracked policy pointer in place |
| `notes/model-spec-release-readiness-2026-06-05.md` | C | `doc/archive/implemented_designs/2026-07-22/model_spec_release_readiness_history.md` | Rewrite durable architecture and gap disposition as history | `models/models_py/*.modelspec`, `core/models_py/specs/`, generator wrappers, generated model, current tests and guides | Old source path removed; runtime `Cs` gap resolved; two persisted-source test paths are currently stale; old counts expired | Ignored source retained; labeled canonical archive created |
| `notes/dev-sessions/2026-05-05_metrics-pknca-bioavailability.md` | C | `doc/archive/implemented_designs/2026-07-22/metrics_pknca_bioavailability_implementation_history.md` | Preserve rationale and mark API evolution | `core/metrics/moments.py`, `core/models_r/pknca_wrapper.py`, exports and tests | Historical `VCLz_moments` bioavailability API superseded by mandatory external `CLz` and depot arguments; counts expired | Ignored source retained; labeled canonical archive created |
| `notes/dev-sessions/2026-04-20_tooling-ai-shell-ps5-ps7.md` | D | — | Retain legacy tooling-session evidence | Current agent wrappers, operational guide, shell tooling | Machine/shell-specific session details; not current guidance | Ignored operational evidence retained |
| `notes/copilot-sessions/2026-04-10_tmdd-straube-vz-vss_notebook.md` | D | — | Retain notebook-session evidence | Current notebooks, metrics source/tests and guidance | Live-kernel/session claims and old paths are not current validation | Ignored operational evidence retained |
| `notes/copilot-sessions/2026-04-10_bjornsson-vztrue-slowest-branch_notebook.md` | D | — | Retain notebook-session evidence | Current notebooks, metrics source/tests and guidance | Branch-specific exploratory output is transient | Ignored operational evidence retained |
| `notes/copilot-sessions/2026-04-10_bjornsson-vz-vss-routes_notebook.md` | D | — | Retain notebook-session evidence | Current notebooks, route/metrics implementation and tests | Session-specific execution state is stale | Ignored operational evidence retained |
| `notes/copilot-sessions/2026-04-13_vdstudy-straube-lti-lymph_notebook.md` | D | — | Retain notebook-session evidence | Current notebook/model/metrics sources | Partial notebook execution is not authoritative | Ignored operational evidence retained |
| `notes/copilot-sessions/2026-04-29_vdstudy-straube-hybrid-zoh-pknca_notebook.md` | D | — | Retain notebook-session evidence | Current ZOH, PKNCA, notebook and validation contracts | Runtime/environment-specific and superseded by current sources | Ignored operational evidence retained |
| `notes/copilot-sessions/2026-04-30_vdis-lti-straube-viz-cleanup_notebook.md` | D | — | Retain notebook-session evidence | Current notebook and visualization files | Conversational cleanup record, not a maintained contract | Ignored operational evidence retained |
| `notes/session-compress/2026-04-29_moments-sandbox-handoff.md` | D | — | Retain expired handoff | Current moments implementation/tests and metrics roadmap | Old commands, counts and next steps are session-bound | Ignored operational evidence retained |
| `notes/session-compress/2026-04-29_sandbox-api-compat-validation.md` | D | — | Retain validation handoff | Current APIs, tests and canonical wrappers | Point-in-time sandbox evidence only | Ignored operational evidence retained |
| `notes/session-compress/2026-06-27_pyxcybsim_external_driver_notebook_phase9_handoff.md` | D | — | Retain expired phase handoff | Current external-driver code/docs and active roadmap | Phase language and next-step state superseded | Ignored operational evidence retained |
| `notes/session-compress/pyxcybsim_docs_llm_metrics_handoff_2026-06-28.md` | D | — | Retain referenced handoff | `doc/book_doc_llm_metrics_roadmap.md`, current docs and book state | Campaign coordination, not canonical design; active roadmap still cites it as provenance | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-12/c8_real_runtime_20260712/cybsim_om1_readiness_report.md` | D | — | Retain dated external-runtime evidence | Current CybSim wrappers, source and runtime evidence policy | Real-runtime result is bound to recorded checkout/environment and is not current validity | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-12/c8r1_real_runtime_20260712/cybsim_om1_readiness_report.md` | D | — | Retain dated external-runtime evidence | Current CybSim wrappers, source and runtime evidence policy | Point-in-time retry/readiness evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-12/c8r2_real_runtime_20260712_retry/cybsim_om1_readiness_report.md` | D | — | Retain dated external-runtime evidence | Current CybSim wrappers, source and runtime evidence policy | Point-in-time retry/readiness evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r1_architecture_audit/phase8r1_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim book plan/source audit | Keep phase closeout as provenance; do not duplicate in PyxCybSim `doc/` | Current CybSim book plan, outline, terminology and source audit | Phase status already incorporated in the book | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r1_architecture_audit/pre_edit_backup/outline.pre8r1.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim book outline | Keep pre-edit backup only | Current CybSim book outline | Superseded pre-edit copy | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r1_architecture_audit/pre_edit_backup/plan_libro_cybsim.pre8r1.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim book plan | Keep pre-edit backup only | Current CybSim book plan | Large superseded backup; not a PyxCybSim design source | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r1_architecture_audit/pre_edit_backup/terminology.pre8r1.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim book terminology | Keep pre-edit backup only | Current CybSim terminology | Superseded pre-edit copy | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r2_operational_review/phase8r2_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim book operational material | Retain phase evidence | Current book plan/source audit and repository wrappers | Conclusions already incorporated; phase framing is historical | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r2i_operational_implementation/phase8r2i_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim book operational material | Retain implementation closeout | Current book plan/source audit and wrappers | Point-in-time implementation evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-16/phase8r3_tutorial_specification/phase8r3_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim tutorial specification | Retain phase evidence | Current book plan/tutorial sources/source audit | Incorporated into current external book | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-17/phase8a_gui_approval_closeout/closeout_summary.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim GUI/book sources | Retain approval evidence | Current book plan/source audit and GUI source | Approval is already represented in current book state | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-17/phase8r3_author_approval/phase8r3_author_approval_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim tutorial/book sources | Retain author-approval evidence | Current book plan/tutorial sources/source audit | Historical approval record, not PyxCybSim guidance | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-17/phase8r4_tutorial_reset/before_inventory.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim tutorial inventory | Retain pre-change inventory | Current tutorial/source-audit inventory | Superseded before-state snapshot | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-17/phase8r4_tutorial_reset/phase8r4_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim tutorials/book plan | Retain phase closeout | Current tutorials, book plan and source audit | Implementation status incorporated in current book | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-18/phase8a_absolute_qualification/phase8a_absolute_qualification_review.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim GUI/book sources | Retain qualification evidence | Current book plan/source audit and GUI source | Historical acceptance evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-18/phase8b_tutorials_revision/phase8b_corrective_recovery_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim tutorials/book plan | Retain recovery narrative | Current tutorials, plan and source audit | Recovery result incorporated; narrative remains evidentiary | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-18/phase8c_applications_and_experiments/preedit_audit_and_freeze.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim applications/experiments chapters | Retain pre-edit evidence | Current chapters, plan and source audit | Pre-edit freeze superseded by completed edits | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-18/phase8c_applications_and_experiments/phase8c_automatic_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim applications/experiments chapters | Retain closeout evidence | Current chapters, plan and source audit | Automated closeout is point-in-time evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-19/phase8c_architectural_redesign/preedit_architecture_gate.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim architecture/GUI material | Retain pre-edit gate | Current book sources, plan and source audit | Superseded before-state and campaign gate | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-19/phase8c_architectural_redesign/closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim architecture/GUI material | Retain redesign closeout | Current book sources, plan and source audit | Design is represented in current book; closeout is historical evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-19/phase8c_gui_approval_finalization/closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim GUI/book sources | Retain approval closeout | Current book sources, plan and source audit | Historical approval evidence | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-20/phase8q_r1_provenance_recovery/phase8q_r1_final_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim source audit/provenance records | Retain recovery evidence | Current source audit, book plan and repository state | Recovery narrative incorporated; hashes/results are point-in-time | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-20/phase8q_r1_source_corrections/phase8q_r1_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim source audit/provenance records | Retain correction closeout | Current source audit, book plan and repository state | Superseded by final recovery/closeout state | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-20/phase8q_deep_knowledge_audit/phase8q_closeout.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim source audit/book plan | Retain audit closeout | Current source audit, book plan and book sources | Audit conclusions incorporated; validation bound to recorded sources | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-20/phase9a_pilot_editorial_contract/phase9a_execution_report.md` | D; BOOK_CANDIDATE (CybSim) | Current CybSim Phase 9A pilot/book plan | Retain execution report | Current Phase 9A pilots, plan and source audit | Pilot remains author-review gated; report is not approval | Ignored operational evidence retained |
| `notes/agent-runs/2026-07-20/pre9a_tooling_operational_hardening/report.md` | D | Current PyxCybSim agent instructions, guide, wrappers and tests | Retain tooling implementation evidence | `.github/copilot-instructions.md`, operational guide, `tools/agent/` and focused tests | Durable watchdog/package-order rules already canonical; counts are point-in-time | Ignored operational evidence retained |

## Book candidates

Twenty-two agent-run Markdown files are marked `BOOK_CANDIDATE` for the **CybSim
book**. They cover Phases 8R1–8R4, 8A–8C, 8Q, and the Phase 9A pilot. Their
natural subject is the architecture, tutorials, GUI, applications, validation,
or editorial status of that external book, not the maintained operation of the
PyxCybSim repository. The current book plan and source-audit tree already
incorporate their useful results, so copying them into `doc/` would create a
second and weaker book. No PyxCybSim-book candidate requiring external action
was found.

## Conflicts, staleness, and gaps

- The model-spec readiness note names the removed
  `core/models_py/model_specs/` source location. Current declarations live under
  `models/models_py/`.
- Its runtime-observable limitation is obsolete: current linear generation
  emits `Cs` and rejects unsupported observable forms.
- Two current persisted-model-spec tests still construct removed or nonexistent
  source paths. This is recorded as a test-maintenance gap; the audit does not
  repair unrelated declarative tests.
- The historical `VCLz_moments` bioavailability signature is obsolete. Current
  code requires externally supplied `CLz` and uses explicit depot-correction
  inputs.
- Older notebook notes depend on live kernels, partial execution, and historical
  paths; none was promoted as current validation.
- Before this change, the repository had no tracked `notes/` boundary README,
  canonical lifecycle policy, or continuous objective check.

## References and external repositories

Repository-wide reference searches found historical references to several notes
in `arbol.txt`, archived roadmaps/reports, and the active documentation roadmap.
Because no source note was moved or deleted, there are **zero broken references
and zero note-path updates**. The user-modified `arbol.txt` was not edited.

Both repository links were resolved before work:

- `book` -> `C:/DESARROLLOYDATOS/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim`
- `cybsim_book` -> `C:/DESARROLLOYDATOS/Areas/PublicacionesYCharlas/Libros/Simulation/cybsim`

The CybSim book was inspected only to reconstruct current authority. No external
book file or symbolic-link target was edited.

## Permanent prevention measures

- `.gitignore` now keeps `notes/` ignored except for `notes/README.md`.
- `notes/README.md` defines operational directories, expiry, and optional
  lifecycle metadata for intentionally versioned notes.
- `doc/documentation_lifecycle.md` defines authority, promotion, archive,
  deletion, derived evidence, closure, book candidates, external-runtime
  evidence, and quarterly review.
- Agent instructions and the operational guide now require closure disposition;
  the guide contains the reusable documentation-closure checklist.
- `tools/agent/check_notes_lifecycle.py` provides a deterministic, CI-ready
  check with focused sandbox tests. It deliberately excludes ignored raw logs
  and makes no semantic claims.

## Files changed by this audit

Edited:

- `.gitignore`
- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `tools/agent/README.md`

Created:

- `notes/README.md`
- `doc/documentation_lifecycle.md`
- `doc/notes_audit_and_promotion_report.md`
- `doc/archive/implemented_designs/2026-07-22/metrics_pknca_bioavailability_implementation_history.md`
- `doc/archive/implemented_designs/2026-07-22/model_spec_release_readiness_history.md`
- `tools/agent/check_notes_lifecycle.py`
- `tests/test_notes_lifecycle.py`

Moved: none. Archived by moving: none; the two archives are canonical rewrites
and their ignored provenance notes remain in place. Deleted: none. External book
files edited: none.

## Validation record

All results below concern saved files in the PyxCybSim checkout.

1. Import-origin check — **static environment precondition, exit 0**:

   ```powershell
   conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
   ```

   `core` resolved to this checkout. The restricted first attempt could not
   start `conda.exe` (`Acceso denegado`); the unchanged command succeeded through
   managed escalation. No log file is produced by this one-line check.

2. Lifecycle checker — **focal static check, exit 0**:

   ```powershell
   conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py --today 2026-07-22
   ```

   Result: `PASS: notes lifecycle policy satisfied`. The command writes no log.

3. Focused sandbox tests — **focal test, final exit 0**:

   ```powershell
   conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --basetemp .pytest_tmp_notes_lifecycle_final_20260722 --paths tests/test_notes_lifecycle.py
   ```

   Result: 7 tests passed. Log:
   `notes/agent-runs/2026-07-22/pytest_sandbox_tests_test_notes_lifecycle.py_002935.log`.
   The first wrapper attempt used its default `.pytest_tmp`, returned exit 1
   before running a test because that directory was locked by another process,
   and wrote
   `notes/agent-runs/2026-07-22/pytest_sandbox_tests_test_notes_lifecycle.py_002247.log`.
   The isolated retry avoided the external lock without deleting the directory.

4. Python style — **focal static check, exit 0**:

   ```powershell
   conda run --no-capture-output -n om_env python -m ruff check tools/agent/check_notes_lifecycle.py tests/test_notes_lifecycle.py
   conda run --no-capture-output -n om_env python -m ruff format --check tools/agent/check_notes_lifecycle.py tests/test_notes_lifecycle.py
   ```

   Result: all checks passed; both files were already formatted after the
   mechanical formatting pass.

5. Classification completeness — **static inventory, exit 0**:

   ```powershell
   $inventory = Get-ChildItem notes -Recurse -File -Filter *.md | ForEach-Object { $_.FullName.Substring((Get-Location).Path.Length + 1).Replace('\','/') } | Sort-Object
   $rows = Get-Content doc/notes_audit_and_promotion_report.md | Where-Object { $_ -match '^\| `notes/[^`]+` \|' } | ForEach-Object { if ($_ -match '^\| `([^`]+)` \|') { $Matches[1] } } | Sort-Object
   $delta = Compare-Object $inventory $rows
   if ($delta) { $delta; exit 1 }
   Write-Output "PASS: $($inventory.Count) notes Markdown files match $($rows.Count) audit rows"
   ```

   Result: 40 filesystem Markdown files matched 40 report rows exactly.

6. Ignore/versioning boundary — **static Git checks, exit 0 for the combined
   inspection**:

   ```powershell
   git check-ignore -q notes/README.md
   git check-ignore -q notes/agent-runs/2026-07-20/pre9a_tooling_operational_hardening/report.md
   git ls-files --cached --others --exclude-standard -- notes
   ```

   `notes/README.md` returned 1 from `check-ignore` (not ignored); the raw report
   returned 0 (ignored); the versionable inventory contained only
   `notes/README.md`.

7. Reference and whitespace review — **static, exit 0**:

   ```powershell
   rg -n "notes/(model-spec-release-readiness-2026-06-05\.md|dev-sessions/2026-05-05_metrics-pknca-bioavailability\.md)" --glob "!notes/**" .
   git diff --check
   ```

   The search found only the new archives/report and one older archived compile
   report; because the source paths remain, no reference is broken. The diff
   check passed and emitted only an existing CRLF warning for the unrelated
   user-modified `arbol.txt`.

No full-scope test suite was run. External Modelica, FMU, R/PKNCA, LLM,
notebook, GUI, and book-build validations were skipped because this change is
documentation plus a pure-Python static checker and does not modify those
runtimes or artifacts.
