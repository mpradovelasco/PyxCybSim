# UX2-S2-UXR2 + UX2-D supervised compaction

Campaign date: 2026-11-02. Implementation authorized; publication not authorized.
**UX2-S2-UXR2 + UX2-D — IMPLEMENTED / VALIDATED / INDEPENDENT REVIEW PENDING.**
Base: `351c68e18de3bbb05e2b9e0fc329a38f0a703939`, matching local main,
origin/main and live GitHub main. Initial tree/index clean. Local branch:
`codex/l6-ux2-d-supervised-compaction`. Existing om_env, no dependencies added.

The author reports **UX2-S2 AUTHOR SMOKE — PASS WITH MINOR UX FINDINGS**.
UX2-S2 remains **AUTHOR APPROVED / PUBLISHED**. This successor does not rewrite
its acceptance. No screenshot was attached to the campaign message available
to the executor; named labels and native measurements provide the focal oracle.

Classification: implementation. Layers: core LLM compaction/assistance and
Workbench services/presentation. Saved modules and tests are authoritative;
captures/logs are derived evidence. Scientific units, solvers, state jumps,
datasets, exports, metrics and declarative specifications remain untouched.

## UXR2

Conversation uses two control rows/columns, with Task and the output summary in
the existing profile header. Font-aware Qt size hints/stretch allocate space to
Model, Response and Length. The Reasoning help remains accessible. Conversation has no catalog
Refresh button; its local StateStore projection contains the current route's
default and favorites only. Profile edits invalidate preparation and refresh
the local projection. Opening does not list remotely. Explicit listing remains
in Profiles → Models / favorites; failure never clears persisted favorites.
ProfileEditor installs bounded tooltips for itself and later descendants, using
Assistant guidance without global Qt changes. Sampling, deadlines, route and
credential-reference help explain effective behavior; F1 retains full text.
Persona, capability details and artifact selection have contextual help.

**UX2-S2-UXR2 — IMPLEMENTED / FOCALLY VALIDATED.**
Canonical prefix: `conda run --no-capture-output -n om_env python`.
Logs below live in `notes/agent-runs/2026-11-02/`:

- `tools/agent/env_check.py`: exit 0; required failures 0, existing interpreter
  and checkout-local core/widget imports verified. Remote Git permission failure
  succeeded through managed escalation without code changes.
- `tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_ux2_uxr2.py tests/gui/test_workbench_ux2_s2.py --timeout 240 --maxfail 1`:
  exit 0, `pytest_sandbox_tests_gui_test_workbench_ux2_uxr2.py_tests_gui_test_workbench_ux2_s2.py_111730.log`.
- Native first attempt exit 1 (`...ux2_uxr2.py_111814.log`): new test referenced
  assistant_dock instead of _assistant_dock; classified test defect, corrected.
- Native retry, `PYXCYBSIM_S3_QT_PLATFORM=windows`, same new module, timeout 120,
  `-o cache_dir=notes/agent-runs/2026-11-02/ux2d-cache`: 7 PASS, exit 0,
  `pytest_sandbox_tests_gui_test_workbench_ux2_uxr2.py_111832.log`.
  Includes Light/Dark × docked/floating; original captures under
  `pytest-temp/pytest-wuo7q_an/`, QPA/DPR printed in log. QSettings guard unchanged.

## Compaction architecture fixed before implementation

Detection examines a bounded eligible sample only when the Conversation object
changes, or when prepared budget omissions change; it never queries a provider.
The notice can be dismissed; manual review remains available. No capacity
percentage is inferred from an unknown model window.

Default selection consists of old complete eligible exchanges in the current
conversation, leaving the two most recent exchanges. The user can review/remove
whole exchanges. Explicit original ranges can also be supplied through the
existing HistorySelection contract. No other project/conversation is selected
implicitly. Selection, provenance and omissions are shown before preparation.

A distinct immutable prepared compaction binds original references, request ID,
fixed compaction persona/instructions, route/model, output policy and shared
Preview. No user persona, custom instructions, Sources, Memory, RAG or attachments
are inherited. Generation uses the existing service/client with caching disabled
for RAM-only derivations, existing permissions, budgets, fallbacks, cancellation,
receipt and freshness checkpoints. Every generation requires a new explicit
authorization and remote consent where applicable. No summary repairs run.

The proposed record extends the manual schema compatibly: schema 1 manual records
remain valid; schema 2 LLM records retain original generated text, optional user
edit, request/Preview identity and available response provenance. Completion,
original freshness and result identity are checked before admitting a proposal.
Editing clears review. Human acceptance does not establish scientific correctness
or select/send the summary. Reuse goes through existing SuppliedContext,
MessagePlan, exact Preview and separate authorization. Original History is intact.

## Remaining gates

Independent integrated review and a new express publication decision remain
required. Author smoke follows review/publication. No global L6-UX2 acceptance.
UX2-E/M pending; UX3/L7/Book Phase 10 unauthorized. Workbench shell resize is
separate. **C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**

## Implementation inventory and evidence boundary

Inspected authorities: AGENTS.md, canonical Copilot instructions, operational
guide, documentation lifecycle, roadmap §§34, 36.5/7/8/19.3/42/43 and §37,
UX2-C/S1/S2 reports. Inspected implementation: core LLM compaction/state/context/
assistance/contracts/client/profiles/prompts/provider contracts; Workbench
assistance service, viewmodel, session owner, coordinator, History, guidance,
profile editor and existing tests; canonical test/monitor/manifest/settings tools.

Changed production files: `core/llm/assistance.py`, `core/llm/compaction.py`;
Workbench `widgets/assistant_history.py`, `assistant_guidance.py`, `llm_assist.py`,
`llm_profile_editor.py`; bundled `resources/help/assistant-workflows.md`.
New tests: `tests/test_llm_supervised_compaction.py`,
`tests/gui/test_workbench_supervised_compaction.py`, `test_workbench_ux2_uxr2.py`.
Adapted existing GUI tests: `test_workbench_llm_r2.py`, `test_workbench_llm_ux2.py`,
`test_workbench_ux2_s1.py` use explicit Profiles Refresh/profile switching;
`test_workbench_llm_memory.py` waits 100 ms for deferred Qt layout before measuring
its initial viewport. Its exact before/after equality assertion is unchanged.
Documents: this report and additive roadmap §37.21. No generated source edited.

Local increments: `7d581b6` UXR2, `3231ec7` D1, `d70a737` D2, `b96c840` D3.
Integration corrections and documentary closeout follow in local successor(s).
No branch push, main promotion, real provider, author credential or scientific
runtime invocation. Evidence is **fake-first**, not real model qualification.

Detection checks at most 128 turns, recommends at 12 eligible pairs or 6,000
sampled characters or an existing conversation-budget omission (at least three
eligible pairs). It is cached by Conversation object and omission state, not
keystrokes/resize/paint. Dismissal lasts for that RAM conversation. Default
selection has at most eight complete pairs and 10,000 raw characters, excluding
the two most recent sampled pairs. More than 128 turns is explicitly a partial
sample; manual explicit spans remain available. Existing 16-reference/12,000-char
compaction bounds and all shared serialized/input/all-route budget checks apply;
oversize results are rejected, never silently truncated.

PreparedCompaction wraps the existing PreparedQuestion/Preview with a fresh
`compaction-<UUID>` request ID and frozen original derivation. Shared request
policy still owns permissions, effective profile defaults, effort, output,
fallbacks and transport. Operation-fixed persona/instructions exclude user
custom prompts and ordinary question inputs. Every destination is listed before
authorization, and exact native provider bodies are included where relevant.
Generation is never inserted into the original Conversation or saved History.
Existing Audit retains available received execution evidence in RAM.

Generated schema 2 records retain request ID, Preview hash, received-result hash,
actual/attempted RouteProvenance, reported resolved model, cache status, original
generated text and optional edited text. No absent provider revision/execution
metadata is invented. from_generated verifies completion, request/Preview and
the original content bound to that Preview. A user edit clears review and all
RAM selections; acceptance requires fresh originals. Reuse retains the existing
Compaction → SuppliedContext → MessagePlan → Preview → authorization → Send path.

## Incremental validation and defect classification

Each log contains the exact command, cwd, interpreter, timeout, return code and
pytest case results. All test commands use `tools/agent/run_tests.py --scope
sandbox --paths <listed modules> --timeout <seconds>`; no direct pytest or whole
sandbox run. Unless stated otherwise, GUI runs are offscreen.

| Check | Result / exit | Log basename under 2026-11-02 |
|---|---|---|
| D1 + UXR2 | 8 PASS / 0 | `pytest_sandbox_tests_test_llm_supervised_compaction.py_tests_gui_test_workbench_ux2_uxr2.py_112024.log` |
| D2 core | 7 PASS / 0 | `pytest_sandbox_tests_test_llm_supervised_compaction.py_112315.log` |
| D2 GUI | 2 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_supervised_compaction.py_112343.log` |
| D3 + manual compatibility + GUI | 27 PASS / 0 | `pytest_sandbox_tests_test_llm_supervised_compaction.py_tests_test_llm_compaction.py_tests_gui_test_workbench_s_112609.log` |
| D3 native Windows, factor 1, Light/Dark × dock/float, F1 | 6 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_supervised_compaction.py_112743.log` |
| Expanded compaction + adapted S1/R2 tests | 67 PASS / 0 | `pytest_sandbox_tests_test_llm_supervised_compaction.py_tests_gui_test_workbench_supervised_compaction.py_tests_113216.log` |
| Initial 42-module combined run | 1,397 PASS, 3 FAIL / 1 | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_client.py_tests_test_llm_contracts.py_tests_test_ll_113349.log` |
| Corrected selector/Memory/continuity/label subset | 10 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_memory.py_tests_gui_test_workbench_llm_continuity.py_tests_gui_tes_114233.log` |
| Windows factor 1.5, controls/summary/tooltips/F1/Light-Dark/dock-float | 14 PASS / 0 | `pytest_sandbox_tests_gui_test_workbench_ux2_uxr2.py_tests_gui_test_workbench_supervised_compaction.py_tests_gu_114351.log` |

Early failures are retained, not relabeled as passing:

- `112534` exit 1: new D3 code used `result.text`; shared DTO owns `answer`.
  Production integration defect, corrected. Incomplete fake now raises the
  adapter's canonical IncompleteGeneration diagnostic rather than arbitrary meta.
- `112719` exit 1: native fixture is remote; missing test checkbox correctly
  prevented dispatch. Corrected test now asserts denial before fresh consent.
- `113005`, `113123`, `113154` exits 1: fallback fixture had a one-attempt total
  budget; editor action ran while preparation was pending; favorite-row test
  compared decorated display text instead of UserRole. Fixtures corrected to
  respect existing attempt and busy contracts, without changing client policy.
- `113349` exit 1: old cross-profile model-selector assertion was obsolete under
  UXR2; isolated Memory (`113804`) and geometry probes (`113958`, `114127`) found
  deferred initial Qt layout and lost transcript space. Moved Task/output to the
  existing header and stabilized initial measurement. No threshold weakened.
- Ruff initial `ux2d_ruff_112804.log`, exit 1: import ordering only; scoped Ruff
  corrections pass (`ux2d_ruff_fix_112938.log`, `ux2d_final_lint_114306.log`, exit 0).

The initial 437-file source seal `ux2d/source-manifest.json`, SHA256
`0abb6e20fe3831c136c1556b890a7d491f861b81da3614201e0000dd159f1055`, verifies
UNCHANGED after the failed initial combined run (`ux2d_source_after_113844.log`,
exit 0). Corrected candidate gets a new exclusive seal, not an overwrite:
`ux2d/source-manifest-v2.json`, SHA256
`42bd4140a6be21ba6b52d1caccef50ecf3665a7d2564e34255476dbbe9b15c6b`, 437 entries,
receipt `ux2d_source_v2_before_114308.log`, exit 0. Source HEAD is the D3 parent;
the seals pin saved candidate bytes, not a claim that they equal parent bytes.

## Focal author smoke protocol after review and publication

1. Open Assistant offline; confirm only the current route's default/favorites.
   Change profile; save a favorite in Profiles; return and verify local projection.
   Confirm remote listing happens only after explicit Profiles Refresh.
2. In narrow/wide, docked/floating, Light/Dark and relevant DPI, inspect phi4-mini,
   Extended · 8,192, Fixed max, effort help and long profile tooltips. Check F1
   for sampling, persona/capability/artifact help and keyboard navigation.
3. Create short/long synthetic conversations. Confirm bounded suggestion,
   dismissal and manual entry. Inspect old complete exchanges, exact excerpts,
   omitted/recent turns, project, destinations, input estimates and output ceiling.
4. Prepare, decline remote consent, then explicitly authorize a new summary.
   Cancel one run and reject one proposal. No extra question, file access or
   automatic context inclusion should occur. Originals remain inspectable.
5. Edit a successful proposal; confirm review is cleared. Accept it; confirm
   context is still unselected. Explicitly select from History, inspect a future
   Preview and give separate Send authorization. Change/delete an original and
   confirm stale reuse is blocked. Close the RAM session and confirm no durable
   compaction has been created. Author judges usefulness separately from tests.

## Final validation, retained limitations and local closure

The corrected single-process 42-module run (`...test_ll_114326.log`) reached the
storage-dialog native-layout test without a test failure, then stopped producing
results. At 300 seconds the monitored runner reported PROGRESSING; later manual
inspection found unchanged output at the storage-dialog transition. The 600-second
hard bound terminated the tree: **exit 124**, not a successful regression. Its
QSettings guard remains UNCHANGED. The isolated storage subset passed 5/exit 0
(`pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_115141.log`,
with faulthandler timeout 25 s and command timeout 90 s). No timeout/marker/assertion
was removed to conceal the aggregate failure.

Final combined qualification uses the **same 42 modules**, partitioned into four
bounded fresh processes to avoid the observed long-lived Qt application/order
state. Each command uses the canonical prefix and wrapper, `--scope sandbox`,
`--maxfail 2`, `-o faulthandler_timeout=60` and its own operational cache directory.
The exact per-batch path lists are preserved in each log's COMMAND header.
This is not all-sandbox validation, nor proof that the aggregate Qt stall is fixed.

| Final batch / module count / timeout | PASS / exit | Log basename |
|---|---|---|
| Core LLM contracts, transport, budgets, History, Memory, profiles, credentials, Sources and compaction / 19 / 240 s | 966 / 0 | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_client.py_tests_test_llm_contracts.py_tests_test_ll_115439.log` |
| GUI execution/configuration, RDX/UX2/S1/S2/R1, UXR2 and supervised compaction / 11 / 240 s | 279 / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_execution.py_tests_gui_test_workbench_llm_budgeting.py_tests_gui_t_115452.log` |
| GUI Memory, sessions, semantic History, compaction, continuity and persistence / 7 / 240 s | 180 / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_memory.py_tests_gui_test_workbench_llm_memory_ux.py_tests_gui_test_115505.log` |
| Secondary views/storage dialogs, source context/integration/UX, attachments / 5 / 180 s | 177 / 0 | `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_tests_gui_test_workbench_source_context.py_test_115518.log` |

**1,602 PASS across the four disjoint module batches; every batch exits 0.**
All four QSettings/HKCU before/after guards are UNCHANGED. New tests cover exact
payload, remote denial, cross-operation consent, model/profile/source changes,
source deletion, complete/incomplete/failure, cancel/late result, adversarial
History instructions, bounded input, actual fallback-model provenance and disabled
cache, editing/review revocation and explicit-only reuse. Existing shared suites
supply Sources/RAG, scientific Memory, settings/credentials, session and cache
regressions. No real provider/model, scientific competence or physical resize
performance is qualified by these fakes.

Final native evidence:

- `...tests_gu_114432.log`: 16 PASS/exit 0, Windows factor 1; 14 PASS/exit 0 at
  factor 1.5 in `...tests_gu_114351.log`. These earlier captures exposed a Dark
  summary-checkbox contrast defect despite functional assertions passing. The
  initial palette(text) stylesheet did not inherit the editor's effective color.
- A feature-local palette follower now uses the polished editor's text color for
  the checkbox WindowText and coalesces palette/style changes; no global Workbench change.
  A contrast assertion was added. Final Windows factor 1.5/DPR 1.5 summary review:
  **4 PASS/exit 0**, `pytest_sandbox_tests_gui_test_workbench_supervised_compaction.py_115617.log`.
  Original captures: `pytest-temp/pytest-wadnp4tb/`; Dark docked capture visually
  inspected, including readable review checkbox and plain inert adversarial text.
- Final Windows factor 1/DPR 1.0, Light/Dark × docked/floating, controls, keyboard,
  favorites, F1 and tooltips: **16 PASS/exit 0**,
  `pytest_sandbox_tests_gui_test_workbench_ux2_uxr2.py_tests_gui_test_workbench_supervised_compaction.py_tests_gu_115657.log`.
  Original captures: `pytest-temp/pytest-qew2qcx7/`. These are new synthetic native
  captures, not reconstructions of the author's unavailable screenshot. Counts
  overlap and are not added to combined coverage. No all-DPI/multimonitor claim.

The four-batch executable seal is `ux2d/source-manifest-v3.json`, 437 files, SHA256
`6bd8c5d012f8b9483f2bc09bb431a432a7752bcbad6c3d93f0bc6fe0f78e199b`.
Create receipt `ux2d_source_v3_before_115422.log`; post-all-tests verify
`ux2d_source_v3_after_115816.log`: both exit 0, **UNCHANGED**. v2 also verified
unchanged before the local palette correction (`ux2d_source_v2_after_115309.log`).
All seals use `run_monitored.py --hard-timeout 120 -- python
tools/agent/source_manifest.py create|verify <path>`; verify supplies the digest.

Final scope check: the shared operation explicitly rejects an original derivation
whose project differs from the resolved request project. Default selection still
uses only the current conversation; existing deliberately selected History spans
may include other conversations in that same project, with exact IDs/ranges and
omissions visible. No implicit cross-conversation selection was added. The final
three-module compaction regression (supervised core, manual compatibility, GUI)
has **36 PASS**, exit 0: `pytest_sandbox_tests_test_llm_supervised_compaction.py_tests_test_llm_compaction.py_tests_gui_test_workbench_s_120122.log`.
This focused follow-up covers the only behavioral change after the 42-module
batches; it is not counted again as independent combined coverage. Final seal:
`ux2d/source-manifest-v4.json`, 437 files, SHA256
`f2dab7c8180da390062620b1c52d0de851c1a1184793f41007d12f431ab7b22b`, create
`ux2d_source_v4_before_120120.log`, exit 0; closeout verify supplies this digest.

Other exact checks through run_monitored (120-second hard bounds):

- `python -m ruff check <all 13 changed Python paths>`: exit 0, no modifications,
  `ux2d_ruff_gate_115817.log` (exact path list in COMMAND).
- Narrow interpreter/core/compaction/assistance/History import check: exit 0,
  `ux2d_imports_114856.log`, all imports from this checkout and existing om_env.
- `python -m pip check`: **exit 1**, `ux2d_dependencies_114851.log`:
  `jupyterlab-dash 0.1.0a3 is not supported on this platform`. This is an existing
  environment/platform qualification limit; dependency metadata and installed
  packages were not changed. No code workaround, installation or UX3 expansion.
  Required env_check imports and all campaign test batches pass independently.
- `git fsck --no-reflogs`: exit 0, `ux2d_git_integrity_115040.log`.
- `python tools/agent/check_notes_lifecycle.py`: exit 0,
  `ux2d_lifecycle_115045.log`. Durable content is in this report/roadmap; ignored
  raw logs/captures and the temporary continuation note remain operational evidence.

Retained validation limitations: the single-process aggregate Qt stall remains
unattributed/unfixed; bounded fresh-process coverage is the accepted executor
evidence, pending independent review. No leak, global lifecycle fix or scientific
correctness is inferred. Summary fidelity/usefulness, real transport/model/effort
qualification, broader native/DPI/long-session performance and author usability
acceptance remain outside this fake-first closeout. No new durable compaction,
Scientific Memory approval or unattended consent policy is present.

Final documentary/Git receipts are under the `ux2d_closeout_*` labels in the same
operational folder, with the definitive successor SHA and per-file byte/hash
inventory recorded after commit, avoiding a self-referential committed SHA.
Require base ancestry, main/origin/main unchanged, final tree/index clean and
whitespace/integrity/lifecycle gates. No push or promotion. **STOP after local
delivery; one integrated independent review remains pending.**

## 2026-11-02 — Author acceptance and direct publication authority

**UX2-S2-UXR2 + UX2-D — PASS / COMPLETE / AUTHOR APPROVED WITH RETAINED FINDINGS.**
This additive record supersedes only pending review/author/publication gates.
Earlier implementation evidence, failed runs and limitations remain historical.
The author expressly accepts the complete integrated chain:

- UXR2: `7d581b6e69d16669e8651dfb78cd1c4bd9a173df`.
- D1: `3231ec78cb57b9f3fb9ab9b5d41456dff1011793`.
- D2: `d70a7377b5ea0e2704421a97c54f7873dbdf571d`.
- D3: `b96c84033bb5aecf3048c613437941a693f05749`.
- Integration/closeout: `19038d0e15b9129a71aae6da374f474b42856e9b`.

The author reports independent review **PASS WITH MINOR FINDINGS**, no new
blocking defects, and an independent **16 PASS** follow-up. This records supplied
review evidence; the publication executor does not perform a new review or suite.
Accepted evidence: original **1,602 PASS in four disjoint batches**, each exit 0;
focal **36 PASS** and independent **16 PASS**, without adding overlapping suites;
Windows native **16 PASS at DPR 1.0 / 4 PASS at DPR 1.5**; 437-file manifest without
differences; satisfactory Ruff, import provenance, lifecycle and Git integrity.

Accepted contracts: automatic detection makes no provider call. Summary generation
is a separate shared-service operation with immutable Preview and specific new
authorization. Human review, editing, acceptance and later context selection are
independent actions. Originals stay intact; provenance remains verifiable and
compactions remain exclusively in RAM. Fake-first tests do not qualify real models.

**F1 — MINOR / OPEN / cause undetermined.** Retain the single-process aggregate Qt
timeout, exit 124. Subsequent batches and the independent probe support focal
acceptance; they neither repair that failed run retrospectively nor establish a
specific cause. The timeout is not declared fixed.

**F2 — inherited environment incident.** Retain pip check exit 1 for
`jupyterlab-dash 0.1.0a3`; the author's disposition identifies incompatibility with
Python 3.12. The original diagnostic states unsupported platform. UX2-D introduced
no new dependency. Assign verification to environment maintenance and the relevant
future UX3 scope. No dependency change or clean-Jupyter-environment claim here.

UX2-A/B/C/S1/S2: **AUTHOR APPROVED / PUBLISHED**. UXR2 + UX2-D: **AUTHOR APPROVED**,
publication pending verification. **L6-UX2 global: PENDING AUTHOR SMOKE / FINAL
ACCEPTANCE**. UX2-E conversational consent and UX2-M LaTeX remain pending. UX3
IPython/Jupyter/real-model qualification, L7 and Book Phase 10 remain unauthorized.
**C3 / RDX3-RESULT-PROVENANCE-01: OPEN / UNIMPLEMENTED / NOT WAIVED.**

Publication-only scope: one successor commit changes exclusively this roadmap and
the UX2-D validation report. Verify documentary diff, lifecycle, whitespace and
Git integrity; do not repeat suites or modify code/tests. The author authorizes
normal direct fast-forward publication to main and the UX2-D branch, atomic when
supported, without mandatory PR; administrative PR bypass is permitted. Require
fetched origin/main exactly `351c68e18de3bbb05e2b9e0fc329a38f0a703939` and linear
ancestry through the accepted chain. No force, rebase, squash or protection change.
Unexpected remote divergence stops publication. Explicit post-push fetch verifies
both remote refs, then local main fast-forwards. Preserve all prior commits/branches.
The post-publication receipt under `notes/agent-runs/2026-11-02/ux2d_publication_*`
records definitive SHA, commands/exits and clean final Git state, avoiding a commit
that embeds its own SHA. **STOP after verified publication.**
