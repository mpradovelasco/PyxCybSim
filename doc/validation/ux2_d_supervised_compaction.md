# UX2-S2-UXR2 + UX2-D supervised compaction

Campaign date: 2026-11-02. Implementation authorized; publication not authorized.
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

Conversation uses two control columns, a full-width Model row and separate
output summary. Font-aware Qt size hints/stretch allocate space to Response
and Length. The Reasoning help remains accessible. Conversation has no catalog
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
