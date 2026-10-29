# RDX3-SOURCE-CONTEXT-REBASE — Traceable Scientific Source Context

Date: 2026-10-29. S0: PASS / COMPLETE / AUTHOR APPROVED.
The author accepted the focal PASS WITH MINOR FINDINGS review and its two
verified documentary corrections at 9950f46f6662470dba85dca8668f56956bff3ac3,
and explicitly authorized S0 branch publication and fast-forward promotion to main.
The author's normative direction below is approved; S1–S4 implementation,
the proposed decomposition and their publication remain separately gated.
Base: published RDX-1/RDX-2 commit
6c54ab5b9c7c1f65c9cb171cf2666a858e73ba4f.
Authority and additive disposition: [roadmap](../pyxcybsim_llm_v1_roadmap.md), §37.

## Normative decision and scope

**Dependency identification is informative and potentially incomplete.
Traceability of the content of sources actually consulted or transmitted,
and consent to their transmission, remain strict.**

The Assistant shall let a user discover, select and use project sources without
requiring exhaustive certification of the Python environment. Static relations
are descriptions of observed syntax or declared relationships, not proof of
runtime dependency closure, installed ownership, scientific correctness or
absence of dependencies.

This is a clean design on published RDX-2. The historical RDX-3/OA-1 contracts,
including OA-1-R1, FS-1, owner-completeness admission and the verified/assisted
dual-policy architecture, are **SUPERSEDED FOR FUTURE IMPLEMENTATION**.
They are not retained behind a switch, hidden adapter, alternative policy,
compatibility fallback, environment certificate or prerequisite. The historical
implementation, review FAILs and evidence remain in the protected checkout and
external custody, not imported into this branch as approved code.
RC-01 is not corrected or independently closed under its old contract.
Historical RC-02/IR review dispositions retain their original limited scope.

S0 changes documentation only. No production/test/agent-wrapper changes, source
execution, simulation, notebook run, environment scanning or provider request is
part of S0. Units, time, solver, ZOH/state jumps, observables, datasets, metrics,
exports and external runtime boundaries remain unchanged.

## User-visible source states

| State | What may be asserted | Required evidence | What it does not mean |
|---|---|---|---|
| Referenced | A name, kind, candidate location or role appears in inspected syntax/metadata | Originating source revision and observed relation, with internal/external/indeterminate label and limitations | Its implementation was read, its location certified or behavior verified |
| Consulted | Specific saved content was actually inspected | Authorized acquisition, logical source ID, captured byte revision/hash, format, exact consulted extent and normalization/extraction identity | Permission to transmit it, execute it or attest a historical producing run |
| Transmitted | Exact content was sent on an actual provider operation | Prepared payload/source mapping, Preview identity, current authorization, route and dispatch outcome | Every consulted/reference source was sent or scientific validation occurred |

These states are not inferred from each other. Selection is an explicit request,
not proof of read permission. Consultation alone grants no transmission rights.
A prepared Preview is not a transmission; cache hits and cancelled/failed requests
must be reported truthfully. Failed/partial dispatch must not claim complete
delivery; preserve the existing client outcome semantics.

Reference-only rows must never receive invented content hashes. A file hash
attests the captured bytes, not unconsulted ranges or runtime behavior.
Record raw-byte identity and the exact normalized/extracted text identity separately.
For each request, bind the selected content/ranges, omissions and transformations
to the shared prepared manifest and payload. Do not imply omitted content was sent.

## Functional route

1. Open an explicitly scoped project and open Sources in Assistant. Discovery
   lists eligible source candidates within approved traversal/resource bounds;
   it neither reads excluded/private locations nor sends content.
2. Explicitly select saved files. Acquire only authorized content. Show source
   kind, scientific authority, capture revision, consulted extent and omissions.
3. Inspect static internal, external and indeterminate references. Internal
   candidates may be proposed as additional sources; adding one requires explicit
   selection and its own read authority. No automatic recursive capture.
4. An unresolved import, dynamic call or incomplete environment observation is
   a visible limitation; it does not by itself block legitimate analysis of
   the selected source. Do not claim an exhaustive dependency graph.
5. Review the actual content proposed for transmission in existing Preview.
   Obtain existing route-specific consent before each required provider operation,
   including remote embedding when applicable. Reading and sending remain separate.
6. Send through existing shared assistance/client/cache machinery. A changed
   selection, source revision, route or relevant authorization invalidates stale
   preparation/consent under the shared rules. No automatic code execution or edits.

Unreadable, denied, sensitive, binary/invalidly encoded or over-limit *selected content* remains
a real acquisition/preparation failure; informative dependencies do not bypass it.
Syntax errors in readable selected source limit static relations; they do not alone forbid asking the Assistant to inspect/debug that text. Declaration authority remains even for an erroneous declaration; no automatic execution or generated repair follows.
Discovery can disclose its bounded/incomplete scope without inventing completeness.
No unselected file may be read merely to resolve an uncertain relation. If a
necessary security capability cannot be implemented under current permissions,
stop and request a separately approved security contract; do not silently expand
roots, formats, native link/hardlink policy, caps or authority.

No installed-distribution census, METADATA/RECORD scan, custom finder/loader,
module import, package execution or FS-1 certificate is required for Sources.
Optional already-authorized metadata may be labeled as a hint; it cannot become
a blocking environment-certification mechanism or be sent wholesale by default.

## Scientific authority and captured representations

| Family | Source authority | Context handling |
|---|---|---|
| .modelspec | Declarative model specification | Parse as declaration, never Python. Preserve units/order and source/codegen relationship; do not repair generated output as authority. |
| .experimentspec | Declarative experiment specification | Preserve model binding, units, time/grid/regimen and execution declarations; do not execute lowering/runners to inspect it. |
| Original Python | Saved original project source | Read inert text/static syntax; do not import it to discover dependencies. Unknown behavior remains unknown. |
| Generated Python | Derived implementation linked to its declaration/generator when recorded | Label as derived. Identify consulted declaration separately; do not invent a source relationship or freshness from path/date alone. An unknown relation is UNKNOWN, not automatically STALE. Generated text is not a substitute for declaration authority. |
| Notebook | Saved notebook document and explicitly selected cells | Use saved cell identities/order and exact content. Kernel state is not authority. Outputs are derived historical data, not proof of producer provenance or current execution. |

If an upstream declaration has not been consulted, state that fact. Present
generated-only analysis as analysis of a derived artifact, not validation of the
authoritative model. Existing workflow authority routing remains applicable.
No generator, solver, FMU, OpenModelica, R or notebook kernel is launched for
discovery/inspection. Do not reconstruct missing historical bytes or run links.

## Shared boundaries and identities

Keep Composition, ContextManifest, BudgetAssessment, PreparedAssistance,
PreparedQuestion/MessagePlan, authorization, provider client and cache as the
single shared request path. Sources supplies captured source facts and explicit
selections to it; it does not create a second planner, permission store, consent,
SQLite history/cache path or provider route.

Every actually used source revision and selected payload fragment must participate
in existing request/currentness/cache identities. Recheck at the established
preparation/use/cache boundaries. A stale or revoked read/transmission grant
cannot be rescued by a cache hit or dependency label.
Omissions, normalization and budgets must agree across Sources, Preview, Send,
Conversation/Audit and saved history. No hidden source addition or transport
of extensive packaging metadata. No promotion of referenced-only items to
consulted/transmitted status to make a display look complete.

## KEEP / MODIFY / REMOVE inventory

This is a proposed future editable set, not an S0 code patch.
Historical paths below are absent from the published clean base where noted.

| Disposition | Artifact or boundary | Future action |
|---|---|---|
| KEEP | core/llm/contracts.py, prompts.py, context.py, messages.py | Shared identities, composition, budget and MessagePlan authority; no duplicate request model |
| KEEP | core/llm/client.py, state.py, cache.py, profiles.py | Existing authorization/currentness/provider/cache contracts; no parallel machinery |
| KEEP | core/models_py/specs/, core/scenarios/experiment_specs/ | Scientific/declarative authority and generation/lowering boundaries; read-only context |
| MODIFY, bounded | core/llm/rag.py | Reuse existing explicit selection/content identity concepts; only separately justified source-input adaptation, no new retrieval/embedding policy |
| MODIFY, bounded | core/llm/assistance.py | Feed captured Sources selections into existing request path; preserve RDX-1/RDX-2 contracts |
| MODIFY, bounded | gui/pyxcybsim_workbench/services/llm_assist_service.py and viewmodels/llm_assist.py | Project source selection/presentation adapter; no I/O in pure view models |
| MODIFY, bounded | gui/pyxcybsim_workbench/widgets/llm_assist.py and assistant_context.py | Usable Sources selection and existing Preview integration, preserving focus/lifecycle/ownership |
| MODIFY/ADD, proposed | core/llm/source_context.py, core/llm/source_relationships.py | New minimal capture-state contracts and inert relationship inspection, not copied old ownership admission |
| MODIFY/ADD, proposed | focused tests/test_llm_source_context.py and tests/gui/test_workbench_source_context.py | Functional source-state/consent/currentness tests plus shared regressions |
| REMOVE from future design | Historical core/llm/dependency_metadata.py, context_selection.py, repository.py, source_inspection.py, source_provenance.py | Do not copy the old implementation into the new branch or retain its admission contract as a hidden dependency |
| REMOVE from future design | Historical tests/test_llm_source_*.py, tests/gui/test_workbench_llm_sources.py, test_workbench_llm_source_modes.py and tools/agent/qualify_llm_*.py/rdx3_ownership_campaign.py from RDX3 custody | Do not import old completeness oracles wholesale; preserve evidence, author new functional tests |
| KEEP in custody | Historical doc/design/rdx3_* and doc/validation/rdx3_*, notes/, dist/, original FAILs | Immutable history, not deletion targets or current Sources execution requirements |
| KEEP, separate obligation | C3 / RDX3-RESULT-PROVENANCE-01 | Scientific producer provenance remains open, unimplemented and not waived |

The existing published tests named similarly to historical patterns are not
blanket deletion candidates. Resolve every exact path and dependency before a
future patch; no pattern-based removal is authorized by this table.

## C3 separation proposal and author gate

Propose a separately governed Scientific Producer Provenance workstream with
native LTI/nonlinear/hybrid, metrics-only and external Modelica/FMU/R owners.
It must specify producer/run/case/source/configuration/result/dataset/metric
identities, units, actual runtime facts and integrity/currentness links at their
real producing boundaries. Current-file hashes or LLM reader labels cannot create
missing historical producing facts. Preserve UNKNOWN/UNAVAILABLE honestly.

The historical RDX3-RESULT-PROVENANCE-01 proposal and its producer gaps remain
preserved in custody; no producer code is present in this S0 patch. Separating
its governance/acceptance from Sources requires an explicit author decision
on owner, scope, schema, scientific validation, review and acceptance gates.
S0 proposes that separation; it does not implement, dispense with or close C3,
nor redefine global scientific/code-readiness gates.

## Proposed S1–S4 plan (NOT AUTHORIZED)

Common read-only context: this contract, roadmap, AGENTS/Copilot/operational
instructions, shared contracts/client/authorization/cache and existing relevant
tests. Use the explicitly authorized checkout/environment and canonical tools,
with verified import origin; no new checkout or Conda environment is implicit.
Each phase requires bounded implementation, focal and combined validation,
a local commit, technical review and explicit author approval before publication
and fast-forward promotion to main. Complete that cycle before starting the next
phase; do not accumulate unpublished phases. No subsequent phase starts automatically.

| Phase | Objective and rationale | Smallest proposed editable set | Validation and acceptance | Risk/mitigation and exclusions |
|---|---|---|---|---|
| S1: inert source facts | Define the three states and informative static relations without I/O, environment admission or execution | New source_context.py/source_relationships.py and focused tests | Canonical run_tests.py on tests/test_llm_source_context.py; original/declared/generated/notebook representations, internal/external/unknown relations; no false consultation/completeness claims | Parser limitations remain explicit. No GUI, provider, filesystem-policy expansion, producer changes or old code import. Author approves the exact schema/file set before code. |
| S2: explicit Sources acquisition/UI | Discover within granted scope, select saved sources, inspect/propose additional internal sources and show limitations without blocking valid selected content | S1 modules; bounded RAG/input adapter; Workbench service/viewmodel/widgets and focused GUI test | Canonical focal source-context/GUI tests in isolated Qt storage; no read/send without grant; denied/capped selected content fails; unknown reference alone does not fail; authority and keyboard usability | Stop if security extension is needed. No automatic recursion, execution, installed environment census or alternate mode. |
| S3: shared Preview/Send integration | Carry exact captured selections and identities through the existing common path | Bounded assistance.py, shared adapter and focused tests; client/cache only if proven necessary and separately reviewed | Focal shared context/history/message/authorization/cache tests plus source tests; mutation/revocation/route/budget changes invalidate preparation; every transmitted source matches Preview; cache outcome truthful | No duplicate planner/provider/store, broad security rewrite or weakening of RDX-1/RDX-2. Embedding transmission retains its distinct existing consent. |
| S4: qualification and review | Demonstrate usable end-to-end Sources and preserve accepted shared regressions | Tests, evidence and documentary reconciliation; production corrections only within reviewed phase scope | Focal offscreen and actual Windows GUI, combined sandbox --maxfail 0, documentation/integrity/whitespace/import provenance; classify every skip/warning/error; independent review and author smoke | No scientific acceptance, external-runtime claims, C3 producers, RDX3-old, UX3, L7 or Book Phase10. Separate authority before publication. |

Planned commands (paths marked proposed exist only after their authorized phase):
- S1: canonical run_tests.py --scope sandbox --paths tests/test_llm_source_context.py
- S2: canonical run_tests.py --scope sandbox --paths tests/test_llm_source_context.py tests/gui/test_workbench_source_context.py
- S3: canonical run_tests.py --scope sandbox --paths tests/test_llm_context.py tests/test_llm_assistance.py tests/test_llm_message_transport.py tests/test_llm_history_codec.py tests/test_llm_source_context.py
- S4: canonical run_tests.py --scope sandbox --maxfail 0; current canonical Qt/private-settings and runtime provenance procedures apply.
Invoke from the authorized repository root through
conda run --no-capture-output -n om_env python tools/agent/<tool>.py.
Verify import origin first; run env_check when required by the canonical
validation policy and respect watchdogs. Environment changes require separate authority.

## Functional test matrix for review

| Case | Required observation |
|---|---|
| Explicit original Python selection | Consult only authorized selected bytes; preserve revision and exact payload mapping |
| Internal import candidate | Display reference; read/add only after explicit additional selection/grant |
| External or ambiguous import | Label informative relation/UNKNOWN; no package import, census or invented library-content hash |
| Syntax error in selected readable Python/declaration | Allow bounded text analysis, show parse limitations; no syntax/closure certificate required |
| Dynamic/unsupported syntax | Explain limited static relation; do not reject otherwise valid selected-source analysis solely for incompleteness |
| Missing/denied selected source | Fail acquisition honestly; no silent substitute or permission bypass |
| Declaration and generated artifact | Correct authority labels, independent consulted states and known/unknown relationship/freshness |
| Notebook | Saved cells/content selected; no live kernel or automatic execution; outputs retain derived/historical status |
| Changed bytes, same filename/stat | Captured identity/currentness prevents stale preparation or cache publication |
| Referenced-only source | Never count as consulted or transmitted; no false completeness in Sources/Audit |
| Consulted but deselected source | Exclude payload; invalidate old selection/consent; retain truthful consultation facts |
| Read granted, Send denied | No transmission; Preview/selection cannot grant egress |
| Revoked permission/route change | Existing shared authorization/currentness rules refuse stale dispatch/cache publication |
| Local/remote embedding | No implicit provider call at discovery/inspection; existing stage-specific consent remains |
| Unicode, BOM, CRLF, ranges, truncation | Raw identity and exact normalized/extracted payload extent agree with Preview and transport |
| Limits/private/link/path escape | Existing protections remain effective; no automatic cap/root expansion |
| Cache hit/cancel/partial dispatch | Report actual outcome, not fabricated transmission or delivery |
| Existing RDX-1/RDX-2 workflows | Shared context/history/RAG/metrics boundaries, focus restoration and QObject lifetime remain intact |
| Historical data/C3 absent | UNKNOWN producing provenance remains UNKNOWN; no new scientific PASS or reconstruction |

## Review handoff

S0 documentary acceptance is recorded above. Author approval of the exact S1
schema/file set and the separate C3 governance decision remain pending.
S1 remains NOT AUTHORIZED.
Future executor: .github/prompts/action-execute-roadmap-phases.prompt.md;
ROADMAP_EXECUTION_MODE = stop_after_each_phase. No automatic S1–S4 continuation.

Proposed S1 instruction for later explicit authorization: read this contract,
roadmap and current operational instructions; approve the exact minimal new
source-fact/static-relation module/test set; implement S1 only with captured
inputs, three truthful states and informative internal/external/indeterminate
relations. Do not import old RDX3/OA1/FS1, scan installed distributions, acquire
unselected files, call providers or change scientific/security contracts.
Validate through canonical focal wrappers/private import origin, then stop for
review with diff, exact source/evidence hashes and command exit codes.

## S1 author acceptance and publication authority — 2026-10-29

**S1 — PASS / COMPLETE / AUTHOR APPROVED.** The author explicitly accepted
commit 838ff6de46642ecda696295df45def45c9ae04de, whose sole parent is approved
S0 57cd43b096bef3bca3e8793226b3958e8fd1e99b. Its exact accepted file set adds
core/llm/source_context.py, core/llm/source_relationships.py and
tests/test_llm_source_context.py. Independent review: **S1 REVIEW PASS**,
without material defects; S1-R1 is not required. This records the author's
reported independent review; it does not create a new review campaign.

Reuse the accepted-byte evidence: 28 focal and 226 combined PASS, Ruff,
lifecycle and diff checks. This additive documentary successor changes none of
those three files and requires only integrity, diff and lifecycle checks.
The author authorizes a normal direct fast-forward push of this acceptance
successor to main from exactly 57cd43b096bef3bca3e8793226b3958e8fd1e99b,
using owner/administrator privileges without a PR, force push or protection
change. A changed remote or integrity discrepancy stops publication.

After publication is verified through Git and GitHub and local main is advanced
by fast-forward, **S2 IMPLEMENTATION IS AUTHORIZED** on
codex/rdx3-source-context-s2 from that main. Its scope is explicit bounded
acquisition and Sources UI under this contract; no shared security/consent or
scientific policy changes. Stop after a validated local S2 commit pending
independent review. **S2 PUBLICATION IS NOT AUTHORIZED.** This dated decision
supersedes earlier pending S1/S2 gates only within its explicit scope.
S3/S4, providers/automatic sending, C3 producers, old OA-1/FS-1, L7 and Book
Phase 10 are excluded. C3 remains **OPEN / UNIMPLEMENTED / NOT WAIVED**;
no LLM Code Readiness is declared.
