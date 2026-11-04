# Assistant D1–D4 — local implementation evidence

## Integration gate — 2026-11-04

Implementation authorized with `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.
The earlier design-only stop is superseded by the author's explicit resume task.
This report records local implementation, not publication, independent acceptance,
or real-provider scientific-functional acceptance.

Fetched `origin/main`: `6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`.
The published quantity-normalization correction is present. No UX2-R-F commit
was cherry-picked or rewritten. Dedicated worktree:
`notes/worktrees/assistant-d1-d4`, branch `codex/assistant-document-context-d1-d4`.
The primary design and existing review worktrees remain unchanged.

Controlled `git cherry-pick -x` integration:

| Original | Integrated | Scope |
|---|---|---|
| `e426fa9603cd68ec399b6edab329d233b87855c2` | `d57f852f4dc7c16c9a4e03063988265a45e78b6d` | Independent F2 maintenance |
| `cdb0e2cd38a4077ff0451586d923e102fb51ff8b` | `73a1d7a68a19ba6bbdf4cc8d8821aae8efc11f06` | D1–D4 design |

The roadmap append conflict retained both published UX2-R-F acceptance and local
F2/design records. History is linear; both source commit footers are retained.
F2 remains unpublished and not author accepted.

### Reproducible environment and baseline

Validation uses a disposable offline clone at
`$env:TEMP/pyx-d1d4-20261104` of `C:/DesarrolloyDatos/Areas/Working/Python/om_env`.
The operative environment and its editable installation were not changed.
In the clone only, the canonical editable installer selects this feature worktree;
F2's removal plan unlinked only `jupyterlab-dash` 0.1.0a3, then removal was applied.
No dependency upgrade or provider qualification is claimed.

Logs below are relative to this worktree's `notes/agent-runs/2026-11-04/`.
All commands use `conda run --no-capture-output --prefix $dPrefix`, where
`$dPrefix = Join-Path $env:TEMP 'pyx-d1d4-20261104'`, unless specified.

| Command (after Conda prefix) | Exit | Receipt |
|---|---|---|
| `python tools/agent/install_editable.py --no-deps` | 0 | `install_editable_173031.log` |
| `python tools/agent/run_monitored.py --label d1d4_remove_plan --hard-timeout 120 -- conda remove --prefix $dPrefix --offline --dry-run --json jupyterlab-dash` | 0 | `d1d4_remove_plan_173044.log` |
| `python tools/agent/run_monitored.py --label d1d4_remove_clone --hard-timeout 120 -- conda remove --prefix $dPrefix --offline --yes jupyterlab-dash` | 0 | `d1d4_remove_clone_173120.log` |
| `python tools/agent/run_monitored.py --label d1d4_env --hard-timeout 120 -- python tools/agent/env_check.py` | 0 | `d1d4_env_173133.log` |
| `python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_continuity_smoke_recovery.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d1d4-cache` | 0; 143 PASS | `pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_173136.log` |

Clone creation used operative `om_env` only to launch the monitor:
`python tools/agent/run_monitored.py --label d1d4_clone --hard-timeout 1200 -- conda create --yes --offline --prefix $dPrefix --clone C:/DesarrolloyDatos/Areas/Working/Python/om_env`.
Exit 0; `d1d4_clone_171927.log`. Baseline test QSettings snapshots are retained
beside the test log; no settings mutation was reported. Worktree/index were clean
at the integration gate, before this implementation increment.

**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**

## D1 — resource policy, streaming acquisition and explicit strategies

Implemented in core LLM contracts/admission, Workbench service/viewmodel and
secondary document-strategy presentation. No scientific/runtime layer changes.
`DocumentResourcePolicy` is frozen in BudgetPolicy/preparation/authorization
identity. Defaults remain compatible; Documents is a separately selected preset.
Every authorized fallback intersects the RDX estimate, output reservation,
framing/margin, complete-input and actual serialized-body guards, including the
client's final checkpoint. Declarations remain distinct from qualification.

| Resource | Documents hard maximum / default | Compatibility |
|---|---|---|
| Physical UTF-8 bytes per file / collection | 8,388,608 / 16,777,216 | 512,000 / 2,000,000 |
| Mandatory item / aggregate characters | 512,000 / 512,000, at most 16 items | Existing Compact/Full files |
| Complete composed input characters | 640,000 | 160,000 |
| Canonical and every native wire body bytes | 4,194,304 | 1,048,576 |
| Read/decoder buffer | 65,536 bytes | Streaming also used by compatibility |
| Staged range plan | at most 64 ranges, each 64–512,000 characters | Explicit ordinary requests only |
| Resident sessions / total retained RAM | unchanged: 8 / 32 MiB | Existing owner/residence admission |

Typed callers can lower resource bounds, never raise installation maxima. The
selection and wire limits are independent; worst-case escaping may hit wire
admission before character admission. No bytes-to-tokens equality is assumed.
Output/reasoning product quotas and provider qualification were not raised.

Pre-policy benchmark: `python tools/agent/run_monitored.py --label d1_measure
--hard-timeout 120 -- python tools/agent/benchmark_document_context.py`, exit 0,
`d1_measure_173603.log`. On native Windows/clone Python, 512,000-character ASCII,
mixed Unicode and escaped samples peaked at 3,475,472 / 12,874,898 / 4,678,994
traced bytes, with 560,826 / 804,640 / 977,526 serialized bytes; 0.0029–0.0064 s.
These are measured sample allocations, not worst-case process RAM or tokenizer
bounds. The selected ceiling leaves preparation headroom within bounded process
work; separate 32 MiB residence admission remains authoritative. No invisible
spool or persistent document store was added.

Acquisition hashes the complete inert source in 64 KiB blocks, validates UTF-8
and control content, keeps BOM/newline character offsets exact, and retains only
chosen ranges. One identity pass serves multiple ranges of the same selected
file at each freshness checkpoint. Secret scanning runs on complete bounded
selected strings, so chunk boundaries cannot bypass it. Cancellation propagates
from local acquisition/preparation/execution workers. Exact hashes remain the
freshness authority. Sparse decoder checkpoints are bounded diagnostic facts;
no unchecked random byte seeking is introduced.

Full/excerpt inclusion stays mandatory. The document chooser explicitly replaces
a chosen mandatory file with partial RAG only on its corresponding user action;
the existing RAG extraction/embedding limits and separate authorizations are
preserved. Large-file RAG is **not** silently expanded. Staged reading plans whole
coverage but sends only the explicit chosen stage via ordinary independently
authorized Send. It does not autonomously issue calls, synthesize across stages,
or claim the plan is completed analysis. Scope/hash/range are rechecked. These
deliberate limits avoid borrowing compaction authority for documents.

Focused command (same Conda prefix as above):
`python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_document_context.py tests/gui/test_workbench_document_context.py tests/gui/test_workbench_llm_attachment_recovery.py tests/gui/test_workbench_llm_budgeting.py tests/test_llm_context_plan.py tests/test_llm_message_budget.py --timeout 240 --maxfail 1 -- -o cache_dir=notes/agent-runs/2026-11-04/d1d4-cache`.
Exit 0, **277 PASS**, receipt `pytest_sandbox_tests_test_llm_document_context.py_tests_gui_test_workbench_document_context.py_tests_gui_test__174512.log`.
An earlier development run (`...174358.log`, exit 1, 25 pass) detected an overly
broad acquisition item guard; it is now scoped to the new preset, preserving
the existing explicit collection-recovery regression. QSettings guard unchanged.
The new tests exercise >96k items, multiple large files, multibyte UTF-8, exact
ranges/hashes, cancelled reads, bounded excerpt allocation, staged/partial
coverage, every fallback, unknown capacity, resource refusal, drift and denied
remote authorization. Synthetic fakes are not real-provider qualification.

Ruff: initial diagnostic exit 1 (`d1_ruff_174437.log`), modified import blocks
sorted (`d1_import_sort_174506.log`, exit 0). The canonical monitored
`check_changed_ruff.py --base 73a1d7a68a19ba6bbdf4cc8d8821aae8efc11f06` over all
changed Python paths reports **0 new diagnostics**, exit 0,
`d1_ruff_delta_174624.log`; 8 inherited client diagnostics remain untouched.
Whitespace/lifecycle and final continuity compatibility receipts are recorded
at D1 closeout before commit. The sandbox Conda launch initially returned
"system cannot execute" (exit 1); unchanged managed-escalation retry passed.

D1 closure: the same test prefix with paths
`tests/test_llm_context_continuity.py tests/gui/test_workbench_context_continuity.py tests/gui/test_workbench_document_context.py tests/test_llm_rag.py`
and unchanged timeout/cache options returned exit 0, **191 PASS**;
`pytest_sandbox_tests_test_llm_context_continuity.py_tests_gui_test_workbench_context_continuity.py_tests_gui_t_174816.log`.
These runs overlap and are not summed as unique tests. This includes disposed-
owner delayed/queued notifications, active-owner switching, cancellation and
independent RAG stage authorization. `run_monitored.py --label d1_lifecycle
--hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` exited 0,
`d1_lifecycle_174830.log`; `git diff --check` exit 0. The next phase is D2,
with its executable prompt written into roadmap 37.28. No provider calls beyond
fakes, operative environment mutations or remote writes occurred.
