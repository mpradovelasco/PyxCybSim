# PyxCybSim: pre-Metrics transition and next product stage

## POST-BOOK-01 — Software Roadmap Consolidation and Technical Debt Reconciliation

**COMPLETE / AUTHOR APPROVED.** The [book's bilingual Version 1 closure](docsource_extension_external_layer.md#2026-12-09--version-1-final-author-acceptance-and-publication) satisfies the editorial dependency. The author authorized recovery and evidence preparation in PB01.A on 2026-12-10.

1. Recover outstanding findings from the complete book campaign and previous software qualification records.
2. Compare the findings against the current implementation and existing software roadmaps.
3. Classify unresolved defects, known limitations, enhancements, regression gaps and distribution problems.
4. Identify duplicates and verify which findings subsequent software changes already resolved.
5. Prioritize scientific correctness, reproducibility, functional impact and user experience.
6. Define bounded maintenance tasks with regression tests and explicit acceptance criteria.

The initial corpus is the [Phase 11 software findings inventory](validation/book_phase11_software_findings.md), which retains the PyxCybSim 1.3.0 source identity, original findings and evidence. The [editorial roadmap](docsource_extension_external_layer.md) owns Book Phase 12. Software maintenance remains outside the scope of Book Phases 11 and 12. Previously closed software campaigns retain their dispositions until review produces evidence that warrants reconsidering them.

### PB01.A — Recovery record, 2026-12-10

The author authorized PB01.A in `stop_after_each_phase` mode with `MAX_PHASES_PER_RUN = 1`. The candidate uses PyxCybSim/main `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673`, the annotated `v1.3.0` object `6d2eccfd4623336b403bff5791c30c12b35fdcb2` and its scientific reference `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. The physical and remote book baseline is `simulation_books/main@1ca06821c06279d54e9c2f0ae6a8f438dffe11b3`. The physical and remote external-model reference is `CybSim/workingMPV@9b579ecaf7c901230f01ef1292d2bc37c36c9628`.

The recovery records contain 109 historical observations and dispositions, with 178 sources and 80 evidence records. The published software archive passed the 50-member integrity check and all 24 referenced historical book documents matched the published book. Coverage of the original operational receipts for RC5 and specific qualification gates is partial. The [recovery report](validation/post_book_01/PB01-A-recovery.md), [findings inventory](validation/post_book_01/findings-recovery.tsv), [source register](validation/post_book_01/source-register.tsv), [evidence register](validation/post_book_01/evidence-register.tsv), [coverage matrix](validation/post_book_01/coverage-matrix.tsv), [technical record](validation/post_book_01/phase11-details.md) and [evidence gaps](validation/post_book_01/recovery-gaps.md) preserve those distinctions.

| Work package | Scope | Status |
| --- | --- | --- |
| PB01.A | Recover historical observations, decisions and evidence | Author approved. Documentary validation passed. Specific evidence gaps retained. |
| PB01.B | Classify findings using the recovered historical record | Classification complete. Documentary validation passed. Author approved. |
| PB01.C | Reconcile findings against the selected current source, tests and media | PB01.C1 and PB01.C2 author approved. Reconciliation complete and documentary validation PASS. Specific qualification and evidence gaps retained. |
| PB01.D | Assess impact, dependencies and priority after reconciliation | Prioritization complete. Strategic consolidation delivered. Documentary validation passed. Author approved. |
| PB01.E | Define bounded work and regression criteria | Consolidated development roadmap complete. Documentary validation passed. Author approved. |

The PB01.A review handoff used the inventory, evidence register and gap record. Each accepted row retains the unreconciled status of the current implementation.

### PB01.A acceptance and PB01.B authorization, 2026-12-10

The author accepted PB01.A at `f70e674dda3cc37782848ce028fa4d35d5b8823e`, including its documentary PASS, its ten areas complete for the identified source corpus, its six partial areas and the specific evidence gaps. The accepted 109 records are the historical checkpoint. Current implementation remains unreconciled. The author authorized PB01.B alone in `stop_after_each_phase` with `MAX_PHASES_PER_RUN = 1`.

The [RC5 recovery supplement](validation/post_book_01/RC5-supplement.md) records the manifest match at the author's backup location, metadata checks on 230 members and selective SHA-256 checks on 29 receipts. [Supplementary sources](validation/post_book_01/rc5-source-supplement.tsv), [receipts](validation/post_book_01/rc5-evidence-supplement.tsv) and [gap dispositions](validation/post_book_01/rc5-gap-supplement.tsv) are append-only relative to the accepted PB01.A dossier. Some D receipts and the direct B1 receipts are still unlocated. The offline F receipts and the redacted F-LIVE receipt retain their recorded scopes. This supplement adds zero findings and changes zero historical dispositions.

### PB01.B — Classification record, 2026-12-10

**CLASSIFICATION COMPLETE / DOCUMENTARY VALIDATION PASS / AUTHOR APPROVED.** The candidate classifies all 109 accepted records, with 109 corresponding reconciliation questions, zero additional findings and zero changes to historical dispositions. Current implementation remains unreconciled for every record. The [classification report](validation/post_book_01/PB01-B-classification.md), [schema](validation/post_book_01/classification-schema.md), [master register](validation/post_book_01/findings-classification.tsv), [classification matrix](validation/post_book_01/classification-matrix.tsv) and [reconciliation questions](validation/post_book_01/reconciliation-questions.tsv) constitute the handoff. The documentary checker is [check_post_book_01_classification.py](../tools/agent/check_post_book_01_classification.py). The supplement is anchored at `fea4bb33e1ab176caa9fe47e05c2fc7b35155f22`. Its manifest and 29 selected receipts were checked by SHA-256, with metadata checked for all 230 manifested members.

The remaining evidence limits include the direct B1 receipts, three Gate D originals, D2 XLSX qualification, matched visible runs for the ten Qt nodes, the transient v41 manifest, the complete R170 state vector and granular historical .modelspec/Ryu evidence. Neither a shared defect mechanism for R208 nor a cause of the ten Qt failures has been established. Documentary and static work preserved production source, declarations, tests, tutorials, published artifacts and the primary environment.

### PB01.B — Author acceptance and PB01.C authorization, 2026-12-10

The author accepted PB01.B at b94663a607bedb9531d4eaba2635323f76cbc67c, including its documentary validation, the RC5 manifest verification, metadata for all 230 manifested members, SHA-256 for 29 receipts and the specific remaining gaps. The accepted A, supplement and B checkpoints retain their original records. No B corrective iteration or general RC5 recovery was authorized. The author authorized PB01.C only in stop_after_each_phase with MAX_PHASES_PER_RUN = 1, limited to static and documentary reconciliation.

### PB01.C — Proposed phase prompt

**Authorized execution contract.** The author accepted the proposed prompt and authorized the static and documentary level only. The clarifications recorded below bind this execution. The empirical verification gate remains separate.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Roadmap: doc/pyxcybsim_next_product_stage_roadmap.md
Phase: PB01.C — Reconcile recovered findings against selected current references.
Phase prompt: POST-BOOK-01 / PB01.C — Proposed phase prompt, in that roadmap.

Record the explicit author acceptance of PB01.B and authorization for PB01.C.
Read AGENTS.md, .github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, and
.github/prompts/session-handoff-continue.prompt.md, and the local handoff notes/session-compress/pb01-b-classification.md. Use the layer-specific workflow
prompts for the applicable static inspections, within the documentary scope here.

Continue in the existing codex/post-book-01 worktree at the accepted PB01.B commit.
Record its clean state, ancestry, and local/remote published references. Pin current
comparison sources, tests, declarations, and media by commit or artifact digest.
Explain any divergence from the historical references before interpreting results.
Keep PB01.A, PB01.B, the book, CybSim, and original archives read-only.

Read PB01-A-recovery.md, PB01-B-classification.md, classification-schema.md,
findings-recovery.tsv, findings-classification.tsv, reconciliation-questions.tsv,
the original source and evidence registers, and the RC5 supplements under
doc/validation/post_book_01/. Use the 109 stable IDs. Compare relevant current code,
declarations, tests, authoritative scope decisions and identified artifacts against
each historical contract, fixture and proposed criterion. Start with the accepted
evidence and static inspection. Record current applicability or uncertainty with
current reference, existing proof, missing evidence and rationale per ID. Identify
corrected, superseded, duplicate, retained limitation and unresolved cases with
traceable relationships. Preserve the two R208 cases, the ten Qt nodes, and the
separate D1/D2, fake-first, native, external and authenticated scopes.

Use the science and input invariants as a group, then declarative/study/data
contracts, Qt/Workbench, distribution, runtimes, assistance and operations.
Consult binding scientific definitions where the estimators or domain differ.
Resolve duplicate relationships only when the actual commitment, contract and
conditions warrant it. Carry any unresolved scientific decision or unavailable
test or media into the reconciliation record with the smallest proposed check.
New runtime, GUI, notebook, artifact or provider qualification requires separate
authorization. Keep source, production tests, tutorials, published artifacts
and the primary om_env installation read-only.

Editable scope: new PB01.C reconciliation records under doc/validation/post_book_01/,
the POST-BOOK-01 section of the coordinating roadmap, any complementary documentary
checker needed for C, and local execution and handoff records. Classify no new priority,
version, schedule, or effort. Execute no production corrections, PB01.D or PB01.E.

Validate the accepted B dossier before editing by using the existing documented
roots and the canonical wrapper:
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label pb01c-admission --review-after 300 --hard-timeout 240 -- python -B tools/agent/check_post_book_01_classification.py --book-root <book-root> --cybsim-root <cybsim-root> --evidence-root <evidence-root> --rc5-root <located-rc5-root>
Check all 109 C outcomes and reciprocal IDs, pinned current references, preservation
of A/B identities, unresolved limitations and scope through a focused documentary
check, tools/agent/check_notes_lifecycle.py under the wrapper and git diff --check.
Record exact commands, exit codes, log paths and scope. Commit locally and stop for
author review. In State A propose PB01.D only if no essential author decision or
verification remains. In State B retain PB01.C and propose one bounded verification
and decision batch. Preserve published branches and campaign ancestry.
```

#### Binding PB01.C clarifications

- Perform level 1 only. Record source, historical revision, applicability conditions and existing proof by stable recovery ID. Verify current comparisons by Git object and distribution identity, with separate D1/D1R/D2, source, book, external-runtime, developer-environment and authenticated scopes. A matching source tree supports a conclusion only under its relevant conditions.
- Account for the seven A defect records representing six book incidents, eight B primary defect classifications and seven B potential corrective implementations. Preserve every historical classification and keep current disposition, evidence, duplicate relationships and eligibility independent.
- Trace R170 segment boundaries and prior LTI/split coverage, R197 duration and pulse support, separate R208 routes and observables, R236 expert compilation and R40/R202 exact tutorial identity. Reconcile R249 against M0.D, M1/M2 compatibility and current per-interface domains, including the strict rejection of a nonpositive final sample and the separate structural estimators.
- Preserve the ten independent Qt nodes and three attachment heights 183 versus 195. Reconcile Monitor retention, provenance, stale/failure status, preview and full export separately. Resolve XLSX availability by identity and dependency declaration, with effective fallback and D2 execution scope separate.
- Preserve latest unambiguous closures, deferrals and restrictions. Establish duplicates only by equivalent contract and applicability. Keep distinct regression requirements when an implementation cause or proposed qualification is shared. Confirmed cause, narrowed scope and closure are evidence-based dispositions.
- Record a single level-2 proposal for material uncertainties, with fixture, reference, runtime, oracle and tolerance, canonical command, isolation, outputs, interpretation and dependencies per proposed check. Supplement it with any scientific-contract decision. Level 2 execution, provider authentication/traffic, external cost, installation changes and permission expansion are outside this authorization. Preserve source, tests, notebooks, artifacts and the primary environment.
- Assess which open issues are essential, desirable or deferrable before prioritization. Assign no priority, effort, release or schedule. Select State A only with no essential empirical check or author decision remaining. In State B retain PB01.C as the current phase and submit the consolidated verification/decision proposal for review. Leave PB01.D and PB01.E unopened.

### PB01.C — Static reconciliation record, 2026-12-10

**STATIC RECONCILIATION COMPLETE / DOCUMENTARY VALIDATION PASS / EMPIRICAL VERIFICATION AND AUTHOR DECISION PENDING.** The selected comparison source is PyxCybSim/main `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673`, with release `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` pinned by the annotated `v1.3.0` tag. The reports preserve the book, CybSim, RC5 and product-artifact identities verified at admission. All 109 IDs and both accepted dossiers remain intact. Seven source defect records are confirmed under stated conditions, representing six incidents. Both R208 routes share an evidenced grouping mechanism and retain independent oracles. No definitive duplicates were found.

The [reconciliation report](validation/post_book_01/PB01-C-reconciliation.md), [authorities](validation/post_book_01/reconciliation-authorities.tsv), [register](validation/post_book_01/findings-reconciliation.tsv), [matrix](validation/post_book_01/reconciliation-matrix.tsv), [relationships](validation/post_book_01/reconciliation-relationships.tsv), [verification and decision proposal](validation/post_book_01/reconciliation-verification-plan.md) and [verification register](validation/post_book_01/reconciliation-verification-plan.tsv) are the State B handoff. The documentary checker is [check_post_book_01_reconciliation.py](../tools/agent/check_post_book_01_reconciliation.py). The proposal is unexecuted and contains 15 checks for 37 linked IDs, including regression oracles which can be deferred.

Decision `CDEC-01` is essential to define any change to the compatible legacy moment estimators affected by R249 before prioritizing that change. Decisions `CDEC-02` and `CDEC-03` and the paired Qt and exact-product checks have the readiness limits documented in the proposal. C stays current for author review and the single decision on any further empirical work. PB01.D remains not started and PB01.E remains not started. The candidate records documentary work only.

### PB01.C1 acceptance and PB01.C2 authorization

The author accepted PB01.C1 at `600bbd576d91eafb96d99a88d814a07323edd0c7`, **COMPLETE / DOCUMENTARY VALIDATION PASS / AUTHOR APPROVED**, and authorized PB01.C2 as the remaining stage of PB01.C. The authorization covers exactly PB01-CV01–PB01-CV15, the bounded R40/R202 supplement and CDEC-01–03. It uses `ROADMAP_EXECUTION_MODE=stop_after_each_phase` and `MAX_PHASES_PER_RUN=1`. Production changes were outside the authorization. The earlier State B record is the accepted baseline.

### PB01.C2 — Dynamic reconciliation record

**EMPIRICAL VERIFICATION ACCOUNTED FOR / DOCUMENTARY VALIDATION PASS.** PB01.C is **RECONCILIATION COMPLETE / AUTHOR REVIEW PENDING**. PB01.A, PB01.B and PB01.C1 are **AUTHOR APPROVED**. PB01.D and PB01.E are **NOT STARTED**. Production software changes **NONE**.

The final register preserves 109 original IDs and their complete static dispositions, 255 relationships and zero definitive duplicates. It traces fifteen disposition changes and preserves the fifteen authorized verification outcomes plus the isolated tutorial reproduction. Seven current source defect records remain confirmed, from six incidents. Eighteen findings retain their verified historical resolutions. Fourteen retain the qualification-gap disposition and three receive new bounded qualification. [Dynamic reconciliation](validation/post_book_01/PB01-C2-dynamic-reconciliation.md) · [Final register](validation/post_book_01/findings-reconciliation-final.tsv) · [Disposition deltas](validation/post_book_01/reconciliation-disposition-delta.tsv) · [Verification results](validation/post_book_01/empirical-verification-results.tsv) · [Evidence register](validation/post_book_01/empirical-evidence-register.tsv)

CDEC-01 permits preparation for removing the overlapping legacy moment domains while preserving valid contracts and pending review of the final-sample policy. CDEC-02 delimits numerical positivity and accuracy by physical domain and tolerance. CDEC-03 retains the decision on comparability, horizon and annotations by format. The exact D2, external reader, current embedded R, active session cancellation and scope beyond the covered fixtures retain their qualifications or evidence gaps. [Contract decisions](validation/post_book_01/contract-decisions.md)

### PB01.D — Proposed phase prompt for later authorization

Proceed only after the author reviews PB01.C and explicitly authorizes PB01.D. Use this roadmap and the integrated register as the coordinating authority. Work in `stop_after_each_phase` mode with `MAX_PHASES_PER_RUN=1`.

Assess scientific correctness, invariants, reproducibility, impact, dependencies and qualification scope per finding. Preserve every stable ID, accepted checkpoint, existing scoped maintenance decision and CDEC boundary. Consider separately the common R208 mechanism and its two required regression oracles. Treat the confirmed Qt fixture failures and the three scoped non-reproductions under their recorded conditions. Identify where unresolved scientific policies or missing evidence limit a recommendation. Treat the D2, reader, embedded R, cancellation and other-backend gaps within their documented boundaries.

Deliver a traceable prioritization proposal and its rationale for author review. Keep production, tests and accepted scientific artifacts intact. Leave PB01.E unopened. Stop after the PB01.D proposal for separate review.

### PB01.C author acceptance and PB01.D authorization

The author accepted PB01.C at `161ecadd877645e5c9dcb01863d5c63617c95554` on `codex/post-book-01`. Book Version 1 remains **COMPLETE / AUTHOR APPROVED / PUBLISHED**. PB01.A, PB01.B, PB01.C1 and PB01.C2 are **AUTHOR APPROVED**. PB01.C is **RECONCILIATION COMPLETE / AUTHOR APPROVED / SPECIFIC QUALIFICATION AND EVIDENCE GAPS RETAINED**. The acceptance covers the 109 reconciled records, CV01–CV15, the R40/R202 supplement, CDEC-01–03, the distinct disposition of current test failures and the separately recorded incidental evidence. It includes the documented QSettings incident, verified restoration and controlled repeat. Acceptance closes PB01.C with no C3 stage.

The author authorized PB01.D only in `ROADMAP_EXECUTION_MODE = stop_after_each_phase` with `MAX_PHASES_PER_RUN = 1`. PB01.D uses the existing candidate worktree and the accepted integrated C register. Before editing, verify immutable ancestry and local/remote published references, RC5 identity and the admitted C2 documentary check. Read AGENTS.md, the project and prompt guides, the action planning, phase execution and handoff prompts, and applicable workflow prompts. The primary om_env binding, accepted A/B/C records and receipts, Python, tests, declarations, tutorials, notebooks, generated files, published artifacts, book and CybSim are protected. Authorized work covers documentary prioritization records, related documentary verification and this POST-BOOK-01 section. Empirical campaigns, implementation, publication and PB01.E remain outside the authorization.

#### Binding PB01.D execution contract

- Assess every original ID using current C2 disposition and independent scientific, functional and operational consequences, exposure/detectability, strength of evidence, uncertainty, prerequisites, compatibility risk and qualitative relative scope. Unknown prevalence remains UNKNOWN. Preserve the 109 dispositions, 255 relationships, zero duplicates, fifteen C1→C2 changes, CV01–CV15 and S01. Account for Qt isolation, FMI cleanup and Direct OM event side separately.
- Consolidate by scientific correctness, functional/regression maintenance, qualification/operations, architectural contracts and strategic development. Distinguish correction, investigation, contract design, qualification and existing ownership. Preserve threshold/fixture identity for ten Qt nodes and seven test failures, CDEC-01–03, D-FIX-01, Metrics M0–M4 and D1–D7, product/runtime boundaries, Source integrity, and strategic commitments and deferrals under their latest authority.
- Assess R197 and each R208 route with independent delivery/causality oracles, R170 independently of R171, R249 by affected routes after a contract decision, R236 with positive case identity and the distributed R40/R202 tutorial independently of the book. Separate safe fixture controls from potential product-wide workaround claims. Specify qualitative ordering and typed dependencies, detect hard cycles and keep scientific/product/publication choices for author review.
- Use the existing dossier for the prioritized register, intervention candidates, incidentals, dependency model, methodology and decision record. Recommend reusable validation modalities without drafting executable implementation phases. Prepare interim known-issues recommendations only. Run documentary, notes-lifecycle and Git scope/diff checks, commit the authorized records locally, propose PB01.E and stop for author review. No push, merge, rebase or promotion.

### PB01.D — Impact assessment and prioritization record

**PRIORITIZATION COMPLETE / STRATEGIC CONSOLIDATION DELIVERED / DOCUMENTARY VALIDATION PASS / AUTHOR REVIEW PENDING.** The dossier assesses all 109 original IDs under the accepted dispositions. It accounts separately for three incidental observations. It proposes 25 planning candidates across five families, including four bounded corrections and one legacy-moments correction gated by scientific contract definition. The 38 typed planning relationships include 22 blocking links within their stated scopes and no hard cycle. Production software changes **NONE**.

Recommend R197 and both R208 routes first under one input-infrastructure campaign with separate mechanisms and three oracles. Prepare R249's contract at the outset and address R170 through the NL engine with a shared temporal acceptance standard and independent execution. Maintain focal StudyPlan, distributed tutorial and stale ModelSpec regressions. Use six theme-node and one viewport-node failures as targeted investigations. Qualify deployment, runtime, FMU and accessibility claims by actual product/configuration. Preserve the separate strategic tracks for LLM, external binding and Workbench backend. [Prioritization report](validation/post_book_01/PB01-D-prioritization.md) · [Methodology](validation/post_book_01/prioritization-methodology.md) · [Individual assessments](validation/post_book_01/findings-prioritization.tsv) · [Candidate interventions](validation/post_book_01/candidate-interventions.tsv) · [Dependencies](validation/post_book_01/intervention-dependencies.tsv) · [Planning matrix](validation/post_book_01/prioritization-matrix.tsv) · [Incidental observations](validation/post_book_01/incidental-observations.tsv)

CDEC-01 requires a scientific design gate before the legacy correction. CDEC-02 and CDEC-03 delimit scale-sensitive numerical accuracy and comparable data/temporal semantics. OM event-side handling needs a local producer-consumer contract if a chosen workflow depends on it. The published-product notice is a recommendation for review, with applicability and verified alternatives per fixture. PB01.E admission requires recorded author acceptance of D, selection and organization of the core and optional work, and explicit E authorization. R249's terminal contract and defined qualification resources may remain future gates. [Author decision register](validation/post_book_01/planning-decisions.md) · [Documentary verifier](../tools/agent/check_post_book_01_prioritization.py)

### PB01.E — Proposed phase prompt for later authorization

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Roadmap: doc/pyxcybsim_next_product_stage_roadmap.md
Phase: PB01.E — Consolidate the author-approved prioritization into an executable roadmap.
Phase prompt: POST-BOOK-01 / PB01.E — Proposed phase prompt for later authorization.

Admission requires explicit author acceptance of PB01.D at its recorded local commit,
decisions on the selection and organization of DG01/DG02, and separate authorization
for PB01.E. Record these and any constraints on product communication. Unresolved
scientific, architecture and qualification decisions can remain gates where they
do not prevent definition of a coherent roadmap. Never infer authorization from a
recommended candidate, evidence grade, qualification or planning urgency.

Read AGENTS.md, .github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
doc/guia_prompt_files_copilot_codex.md, .github/prompts/action-plan-roadmap.prompt.md,
.github/prompts/action-execute-roadmap-phases.prompt.md and
.github/prompts/session-handoff-continue.prompt.md. Read the applicable flow-* prompts
for the selected layers. Use the existing isolated candidate worktree, verify the
accepted ancestry and published references, and admit the D dossier before editing.

Use doc/validation/post_book_01/PB01-D-prioritization.md, findings-prioritization.tsv,
candidate-interventions.tsv, intervention-dependencies.tsv, planning-decisions.md
and the rest of the accepted A–D dossier. Preserve all stable IDs and distinguish
active phases, prerequisites, protected controls and work retained in another roadmap.
Read the exact authoritative source artifacts of each selected intervention before
proposing an editable set. Pin declarations, generated responsibilities, tests,
implementation and evidence to the corresponding owner.

Translate only the author-approved selection into bounded phases. Each definition
must specify architectural ownership, approved scope, source vs. generated roles,
editable and protected paths, tasks, dependencies, phase gates, preserved contracts,
scientific/operational oracles, focused canonical validation and exact acceptance
and qualification criteria. Include independent channel/trajectory tests for the two
R208 routes, event-time propagation for R170, and contract approval before the R249
correction. Keep tests of supported routes, historical controls and qualifications
identified by actual fixture, artifact, backend and configuration. Define release and
publication gates, consent and diagnostics where selected, without publishing anything.

Allowed edits: PB01.E planning records within doc/validation/post_book_01/, only the
POST-BOOK-01 section of this coordinator, and complementary documentary validation
and local handoff records if required. All A–D records and protected sources, tests,
generated artifacts, tutorials, notebooks, product, book, CybSim and environment
bindings remain read-only. This authorization would cover planning only. Do not start
any implementation, real-runtime, GUI, provider, release, or product campaign.

Admission from candidate root:
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label pb01e-admission --review-after 300 --hard-timeout 180 -- python -B tools/agent/check_post_book_01_prioritization.py --main-root 'C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim'
Use the pinned paths and validators for accepted authorities. At closeout validate
traceability, candidate scope, hard gates, no-op on protected files, notes lifecycle
and Git working/staged/committed diffs. Use tools/agent/check_notes_lifecycle.py under
the monitored wrapper. Record exact invocations, exits and receipts. Write the first
proposed ready-to-use maintenance prompt and execution handoff into the coordinator,
with separate future authorization to execute it. Commit the documentary result
locally under codex/post-book-01; do not promote or publish. STOP for author review.
```

### PB01.D author acceptance and PB01.E authorization, 2026-12-11

The author accepted PB01.D at `d1468d7226ec2df202f38cb78b85d8a5ac5b7754` on `codex/post-book-01`, including the prioritization, strategic consolidation and documentary PASS. PB01.D-R1 is **NOT REQUIRED**. PB01.A, PB01.B, PB01.C and PB01.D are **AUTHOR APPROVED**. The clean candidate passed PB01.D admission with the published reference identities verified.

The subsequent author instruction authorized PB01.E alone in `stop_after_each_phase` with `MAX_PHASES_PER_RUN = 1`. It confirmed DG01–DG11, required proportionate governance, added a planned stable OpenModelica migration and the two strategic scientific objectives, and authorized the actual 1.3.0 notice and README link. The preceding proposed prompt is the historical entry record. This authorization defines the final scope. [Accepted decisions and admission](validation/post_book_01/PB01-E-development-roadmap.md)

### PB01.E — Consolidated development roadmap and technical notice

**CONSOLIDATED DEVELOPMENT ROADMAP COMPLETE / DOCUMENTARY VALIDATION PASS / AUTHOR APPROVED.** The author accepted PB01.E and the complete campaign at `3817dfed86085c7b3e2e8e57fe7967596faf689f` on `codex/post-book-01`. PB01.E-R1 is **NOT REQUIRED**. POST-BOOK-01 is **COMPLETE / AUTHOR APPROVED**. Production software changes **NONE**. This acceptance authorizes publication of the documentary campaign and notice by verified fast-forward to `main`.

PB01.A recovery and PB01.B classification are complete. PB01.C reconciliation is complete with specific qualification and evidence gaps retained. PB01.D prioritization and strategic consolidation are complete. All five phases are **AUTHOR APPROVED**. The accepted baseline contains 109 original records, seven confirmed defect records at reconciliation, 25 assessed interventions, nine planned corrective phases, three separately recorded incidentals, and two new strategic objectives, EST-POP and OPT-DYN. These counts describe the campaign baseline. Future maintenance uses the accepted evidence and phase-specific checks.

PBM-01 (R197) is **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED**. The independent scientific and technical review passed, and **PBM-01-R1 is NOT REQUIRED**. The publication record is `18785b86b60d59a307b9c137fb967a693dfbed65`. [PBM-01 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-01--2026-12-11)

PBM-02 (R208) is **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS**. The author accepted the independent review of published baseline `3d70dc5ee512f1c102f437a3883419ef62bea0d9`. **PBM-02-R1 is NOT REQUIRED. I01 is COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** [PBM-02 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-02--2026-12-11)

PBM-03 (R170) is **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS**. The author accepted the independent scientific and technical review on published baseline `d55afac2d6dabd1621b275852595c71fec01ce0a`. **PBM-03-R1 is NOT REQUIRED. I02 is COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** [PBM-03 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-03--2026-12-11)

PBM-04 and I03 are **COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS**. **PBM-04-R1 is NOT REQUIRED. DG03 is APPROVED, including Strategy B.** The contract applies one admissibility policy to integrated sampled exponential tails, including the bounded M1/M2 expansion. The author accepts `ValueError` for inadmissible infinite-horizon requests that formerly returned finite results. [Approved PBM-04 contract](pyxcybsim_corrective_maintenance_roadmap.md#pbm-04--contrato-de-cola-de-momentos-legacy)

PBM-05 is **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS** with implementation `cea89db782f191d2ca66a5e1b3f81919447ac081` and 452 passing focused checks. The author accepted the independent review of published baseline `0e134fca146ef7431892c231e0f8fddf677e716c`. **PBM-05-R1 is NOT REQUIRED. I01–I04 are COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** R249 is corrected in development source. The published v1.3.0 artifacts remain affected. [PBM-05 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-05--2026-12-11) · [R249 notice](operations/known_issues_1_3_0.md#r249--overlapping-domains-in-legacy-sampled-moments)

PBM-06 (R236) is **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS**. The author accepted implementation `ade19ccb33c5ce8d9dbdd24b77500902b88ad495`, its 15 passing focused checks, and the independent review of published baseline `5beb785237ddb16953601d952b81bd0b374f1ff9`. **PBM-06-R1 is NOT REQUIRED. I01–I05 are COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** [PBM-06 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-06--2026-12-11) · [R236 notice](operations/known_issues_1_3_0.md#study-construction-and-tutorial)

PBM-07 (R40/R202) is **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS**. The author approved `9e8878ae0aa73bde9446e4fd18ff785f13cb6e5e` and the validated `DiseaseGrade` refinement. All ten correlated pairs matched exactly. The source tutorial ran all 22 code cells with 18 successful grouped results and 918 passing analytical comparisons. The author accepted the independent review of published baseline `0eb1df6acaf1c0b42ecaa274d3cc73c9208cc881`. **PBM-07-R1 is NOT REQUIRED. I01–I06 are COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** The published v1.3.0 artifacts remain affected. [PBM-07 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-07--2026-12-11) · [R40/R202 notice](operations/known_issues_1_3_0.md#study-construction-and-tutorial)

PBM-08 (ModelSpec CLI regression maintenance) is **PASS / COMPLETE / AUTHOR APPROVED**. The author approved implementation `56ab85569bd1604a594676197fcebf2160bdbb5b` and its publication by fast-forward from `0eb1df6acaf1c0b42ecaa274d3cc73c9208cc881`. The evidence comprises 10 CLI and four consolidation passes with zero skips or deselections. Both persisted-source dry runs left empty temporary directories. **PBM-08-R1 is NOT REQUIRED AT THIS CHECKPOINT. I07 is IMPLEMENTED / VALIDATED / AUTHOR APPROVED / PENDING INDEPENDENT REVIEW OF PUBLISHED SOURCE.** [PBM-08 closeout](pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-08--2026-12-12)

- **Block A corrective delivery.** The author approved PyxCybSim `1.3.1` as the target stable release for PBM-09. Its five internal stages cover (a) integrated acceptance of PBM-01–PBM-08, (b) version evolution and construction of new Windows D1/D2, SOURCE, compliance materials and checksums, (c) qualification of the new media, (d) stable GitHub publication and subsequent verified-documentation updates, and (e) Block A closure and the Block B handoff. **PBM-09 SCOPE APPROVED / EXECUTION NOT AUTHORIZED.** The future execution authorization includes publication conditional on meeting the existing release gates. [PBM-09 technical scope](pyxcybsim_corrective_maintenance_roadmap.md#pbm-09--integración-y-preparación-de-entrega)
- **Block B, Robustness and Consolidation.** The [consolidated POST-BOOK-01 program](validation/post_book_01/PB01-E-development-roadmap.md#consolidación-y-calificación-condicional) retains I08–I21 and I25 where applicable, their dependencies and decision gates. The handoff should recommend accreditation of I25 before instrumental work on I08/I09/I16. Migration to the latest suitable stable OpenModelica version remains a prerequisite for OM-specific remediation. Block B execution requires separate authorization. [Accepted dependencies](validation/post_book_01/intervention-dependencies.tsv)
- **Strategic evolution.** [EST-POP and OPT-DYN](validation/post_book_01/PB01-E-development-roadmap.md#evolución-estratégica) are **STRATEGIC OBJECTIVES APPROVED / DESIGN AND IMPLEMENTATION NOT AUTHORIZED**. The existing LLM, Codex-managed/SIWC, Workbench/database, Metrics and external-execution owners retain their respective authorities. Workbench database integration requires real backend APIs. The declarative optimization extension requires an approved optimization package/API contract.
- **Technical known-issues notice — AUTHOR APPROVED FOR PUBLICATION / LINKED FROM README.** [Notice 1.3.0](operations/known_issues_1_3_0.md) · [README](../README.md)

Book Version 1 retains its accepted editorial and repository publication. The author states that distribution to its intended audience has yet to take place and intends to correct the pertinent software first. Any later synchronization is a separately authorized editorial review under the [book roadmap](docsource_extension_external_layer.md#2026-12-09--version-1-final-author-acceptance-and-publication).

### Roadmap execution handoff — corrective maintenance

After separate author authorization for PBM-09, use the phase executor and the saved prompt for the stable 1.3.1 corrective release. The prompt uses `stop_after_each_phase` with `MAX_PHASES_PER_RUN = 1`, including all five internal stages of PBM-09. [Phase executor](../.github/prompts/action-execute-roadmap-phases.prompt.md) · [Saved PBM-09 prompt](pyxcybsim_corrective_maintenance_roadmap.md#pbm-09--prompt-para-autorización-separada)

### Proposed PBM-01 execution prompt

Historical execution prompt for the accepted PBM-01 phase.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Roadmap: doc/pyxcybsim_next_product_stage_roadmap.md, POST-BOOK-01.
Phase: PBM-01 — Duración física del bolo aproximado, I01 / R197 / PB01-F0002.
Phase prompt: Proposed PBM-01 execution prompt in that coordinator.
Technical contract: PBM-01 in doc/pyxcybsim_corrective_maintenance_roadmap.md.

Execute PBM-01 only on a clean maintenance branch descending from the published
POST-BOOK-01 closeout. Prefer a dedicated codex/pbm-01 branch in an isolated
worktree from that source. Record the branch, source and interpreter.
Read AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-sim-lti.prompt.md and
.github/prompts/flow-sim-hybrid.prompt.md. If resuming from a handoff, apply
.github/prompts/session-handoff-continue.prompt.md.

Read core/scenarios/input_compiler.py, core/scenarios/input_options.py,
core/scenarios/dose_events.py and the three tests selected below. Use
doc/validation/post_book_01/PB01-C2-dynamic-reconciliation.md, CV05 in
empirical-verification-results.tsv and PB01-E2-0155 in empirical-evidence-register.tsv
in that dossier. Treat their saved evidence as the pre-correction reference.

Editable paths are core/scenarios/input_compiler.py,
tests/test_canonical_units_followups.py and a concise PBM-01 closeout in
doc/pyxcybsim_corrective_maintenance_roadmap.md. The other files above, engines,
grouping, A–E dossiers, declarations, media, and book/CybSim are read-only.

Reproduce the mixed-unit 6 min case and its 0.1 h control on the admitted source.
Correct the short-infusion boundary in the model's time coordinate. Preserve rate
dimension, public shapes, duration selection precedence, exact jumps, ordinary
infusion and behavior in a coherent time coordinate. Verify with a positive
regression for a 60 mg rectangular input of 0.1 h, 6 min, 360 s and 1/240 d.
Check amplitude 600 mg/h, duration 0.1 h, start and stop, support and integrated
amount 60 mg with independent unit and rectangle calculations. Include a nonzero
start and retain the established state-jump and rate-unit controls. Exercise
event-specific, tag-specific and default durations with distinct values to
establish precedence and preserve valid behavior of each path. Include a
supported non-hour model coordinate, such as days, and verify physical support,
rate and dose after conversion. A different mechanism or an unresolved duration
contract affecting the patch needs review.

Run from the candidate root with the approved project interpreter and check
that both core and core.scenarios.input_compiler resolve to the candidate in the
interpreter used for regression. A mismatch requires the canonical
worktree/environment procedure in AGENTS.md with authorization for any binding
change before attributing evidence. Use the actual collected tests and exits.

conda run --no-capture-output -n om_env python -c "import sys, core; import core.scenarios.input_compiler as input_compiler; print(sys.executable); print(core.__file__); print(input_compiler.__file__)"
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_canonical_units_followups.py tests/test_u_units_regression.py tests/test_input_compiler_and_state_jumps.py
git diff --check

Record one phase closeout with the measured values, assertions, exits and log
paths, limitations and the local commit for review. R208 belongs to PBM-02.
Runtime upgrades, installed-product qualification, promotion, publication,
and every other maintenance phase require separate action. STOP for author review.
```

## Historical LLM planning record — 2026-10-05

The status statements below describe the October planning checkpoint. The latest accepted LLM status is in the L7/RC13 and C3 closeouts. For Codex-managed and SIWC use the scoped accepted product closeouts identified in PB01.E, including C2.3 and Gate F. [LLM, Codex-managed and SIWC authorities](validation/post_book_01/PB01-E-development-roadmap.md#dueños-vigentes)

The separately authorized LLM V1 consolidation is recorded in
[PyxCybSim LLM V1 — canonical software roadmap](pyxcybsim_llm_v1_roadmap.md).
That document is the sole executable LLM phase/contract/code-readiness authority;
this roadmap remains the cross-campaign coordinator. A dedicated document avoids
overloading the accepted Metrics history with the LLM inventory, architecture,
eight implementation phases and first implementation prompt.

LLM consolidation and corrective **PLANNING-R1: PASS / COMPLETE /
AUTHOR APPROVED** (2026-10-05), following independent focal review PASS;
**PLANNING-R2 NOT REQUIRED**. L0: **READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED**;
L0–L7 remain **PLANNED / NOT STARTED / NOT AUTHORIZED**.
The canonical roadmap now binds installed-product, A–E distribution and
user-state contracts from L0, an early dependency/licensing gate before
implementation commitment, and an exact-artifact licensing audit plus D1/D2
functional/lifecycle acceptance before code readiness.
LLM CODE-READINESS: **NOT SATISFIED**. The historical LLM
handoff below is retained as provenance, not a competing executable plan.
Book Phase 9/P9-R1/SF-PK-01 author approval remains as recorded in the latest
closeout below. Book Phase 10 remains **BLOCKED / NOT STARTED**, pending author
code-readiness approval and separate authorization under its editorial roadmap.
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`; planning does not execute L0
or authorize Book Phase 10. The author separately authorized publication of the
three planning documents only; no implementation phase is authorized.

## Inherited transition and Metrics record

Status: canonical transition/control roadmap; PM1 and P9-pre PASS / COMPLETE /
AUTHOR APPROVED. Metrics: **M4 PASS / COMPLETE / AUTHOR APPROVED**.
M0: **PASS / COMPLETE / AUTHOR APPROVED** (2026-10-03).
M0C: **PASS / COMPLETE / AUTHOR APPROVED**.
M1: **PASS / COMPLETE / AUTHOR APPROVED** (2026-10-04).
M2: **PASS / COMPLETE / AUTHOR APPROVED** (2026-10-04).
M3: **PASS / COMPLETE / AUTHOR APPROVED** (2026-10-04).
M4: **PASS / COMPLETE / AUTHOR APPROVED** (2026-10-04).
**METRICS CODE-READINESS — AUTHOR APPROVED** (2026-10-04).
Created: 2026-09-28. Authority: current code/tests, canonical design documents,
`.github/copilot-instructions.md` and `action-plan-roadmap.prompt.md`.
Executor: `.github/prompts/action-execute-roadmap-phases.prompt.md`.
Historical authorized mode (2026-09-28):
`ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`, bounded to PM1 and book
P9-pre only; that authorization is exhausted. The current handoff defaults to
`stop_after_each_phase`. M4 execution and the subsequent single-file publication
were separately explicitly authorized. Stop after M4 publication; no automatic
continuation or Book Phase 9 execution is authorized.

Metrics consolidation: 2026-10-01, planning/documentation only, dominant layer
`flow-metrics-lti`; `flow-pknca` is secondary only for sampled/NCA/bioavailability
contracts and optional R comparisons. The sole edited artifact is this roadmap.

## Historical context, audit and ownership — 2026-09-28

Task classification: implementation preceded by planning inheritance audit.
Primary layer: distribution/developer tooling and packaged functional help.
Secondary layer: book documentation, independently owned by
`doc/docsource_extension_external_layer.md`. No scientific flow dominates.
Scientific modules, source declarations, tests and runtime contracts are context.

Both remotes were fetched before editing. Software started clean on main at
`55274ecb26fd014d613247626991a2a9f339ac55` (also origin/main); book repository
started clean on main at `2ef59687dcd9659049fcc7bfafd726a084f4e5dc` (also origin/main).
Upstreams were origin/main. Work branches: `codex/pre-metrics-distribution-guide`
and `codex/pre-metrics-user-guide`, respectively. PyxCybSim `book/` is a symlink
to the physical `simulation_books` checkout at
`C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation/pyxcybsim`.
Only the physical book tree is edited. Neither main is a publication target.

At that historical handoff the author confirmed that no active canonical Metrics
development roadmap existed on main. Metrics was the next software campaign,
but remained PLANNED / DEFINITION PENDING / NOT STARTED. The separately authorized
2026-10-01 consolidation below now defines its phases without executing them.

### Relationship to earlier authorities and conflicts

- Operational Readiness: CLOSED for new execution by the author's 2026-09-28
  instruction; historical acceptance and the operational design remain binding
  where current code confirms them. Its stale opening/remaining-phase prose is
  retained as history, not repaired or reopened here.
- Workbench Phase 1–18: existing product roadmap retained. Phases 1–17 have
  closeouts; Phase 18 still belongs there and requires backend read APIs. Its
  first cycle must not be described as fully closed before that gate closes.
  Phase 19+ is explicitly outside its executable chain.
- UX stabilization: CLOSED / DO NOT REOPEN.
- `book_doc_llm_metrics_roadmap.md`: completed 2026-06-28, despite its old
  introductory “live” label. Its final closeout wins; provenance/design input
  only, not a metrics or LLM execution authority.
- `doc/design/pyxcybsim_active_design_notes.md` consolidates historical external
  designs. Old “future” statements do not override implemented external APIs
  and VERSION 1.1/1.2 support. Re-audit residuals before defining a campaign.
- At initial audit the metrics chapter called `acc.py` work in progress, but current
  `core/metrics/` contains only `ltimetrics.py`, `moments.py` and `__init__.py`.
  This was an editorial discrepancy, not proof of a software implementation.
  The author's explicit correction removes that module reference in P9-pre;
  accumulation itself remains pending, without implying a future module name.
- The archived 2026-05-05 VCLz bioavailability signature is superseded by
  current mandatory external `CLz` and depot corrections. Preserve the archive
  as provenance; never restore its API from prose.

## Planning inheritance / Future capability map

This is the retained 2026-09-28 planning-evidence map, not a technical design or
ordered phase list. The current Metrics contracts and post-V1 decisions below
supersede its future-planning status, without reopening its historical closeouts.
All implementation statements below are static source/test inspection, not new
runtime validation. “Future planning” applies to the remaining work.

| Capability | Source documents / context | Previous status | Implemented foundation | Remaining planned work / dependencies | Authority classification | Relationship to this roadmap | Future planning |
|---|---|---|---|---|---|---|---|
| Scientific boundaries | copilot instructions; flow-metrics-lti; flow-pknca; operational guide and prompt guide | Canonical | Separate model, execution, dataset, metric and R boundaries | Preserve units, observable, route, matrix and source ownership contracts in every campaign | CURRENT_BINDING_DECISION | Invariants inherited, not rewritten | No for existing contracts |
| Metrics: matrix and sampled PK | `core/metrics/{ltimetrics,moments,__init__}.py`; `tests/test_ltimetrics_terminal_mode.py`, `tests/test_moments_{adaptive_tail,iv_bolus,extended}.py`; closed docs roadmap Phase 7 | Implemented functions and tests | Matrix volumes/clearances, AUC/AUMC, terminal/flip-flop analysis; sampled moments, adaptive tails, IV origin handling and semi-NCA VCLz | Define campaign against actual current API and scientific priorities; no architecture or phases selected | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Metrics development — PLANNED / DEFINITION PENDING | Yes |
| Previously discussed metric extensions | book `chapters/08_pk_metrics.tex`; book roadmap Phase 9; closed docs roadmap | Standalone MRT, accumulation and dedicated bioavailability described as future | MRT intermediates and bioavailability-aware clearance exist; these do not prove dedicated extension APIs | Reconcile each proposed capability with current code; absent `acc.py` reference removed editorially | UNCERTAIN_REQUIRES_FUTURE_REVIEW | Inherited evidence only, not an executable backlog | Yes |
| R/PKNCA integration | `core/models_r/pknca_wrapper.py`; `tests/test_pknca_helpers.py`, `test_pknca_units_resolution.py`; flow-pknca; archived `metrics_pknca_bioavailability_implementation_history.md` (2026-07-22) | Implemented boundary; older signature superseded | Pure Python table/route preparation; optional R runtime bridge | Preserve dimensional F and current CLz/depot contract; any expansion needs separate scope and R preflight | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Input to metrics consolidation, no R execution now | Yes |
| Old metrics session evidence | notes audit/promotion report; April/May handoffs and July archive | Expired run/API evidence | Rationale retained by current sources/tests | No old test counts, commands or API signatures become current evidence | HISTORICAL_OR_SUPERSEDED | Provenance only | Yes before reuse |
| LLM infrastructure | `core/llm/{client,config,cache,rag,ai_helper}.py`, providers and tests; closed docs roadmap | Infrastructure exists | Provider clients, routing, caching, RAG and notebook helpers | Reassess evolution without selecting final providers/architecture here | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | LLM evolution track, separate planning pass | Yes |
| Workbench LLM assistance | Workbench roadmap Phase 15 closeout (2026-06-29); llm_assist service/viewmodel/widgets and prompt assembly tests | Completed review-first baseline | Deterministic bounded prompt/context and draft planning | Provider execution, insertion/writeback, richer editing/UX separate; no silent execution or mutation | CURRENT_BINDING_DECISION | Preserve baseline; no new LLM campaign | Yes |
| Extension/service registry | Workbench Phase 16; plugin_registry service/viewmodel and tests | Completed descriptive registry | Stable IDs, compatibility and availability metadata | Runtime dispatch, richer GUI integration and third-party mechanics deferred; no automatic dynamic loading | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Shared input to later tools, not authorization to implement them | Yes |
| Database backend and protected library | `pyxcybsim_database_backend_design.md`; Workbench Phase 17 (2026-06-29) | Design complete, backend not delivered by that phase | Source/provenance contracts and backend-first design | PostgreSQL-first; append-only revisions, protected/locked validated models, explicit clones; stack/migrations/storage/auth/vocabularies unresolved | CURRENT_DESIGN_INPUT | Inherit design by reference; implementation planning required | Yes |
| Parameter database | Same database design: Parameter Database Semantics | Planned | Logical parameter concept/value/evidence distinction | Units, species, uncertainty, applicability, evidence and provenance; backend before GUI | PLANNED_BUT_NOT_IMPLEMENTED | Coordinated DB track; no new schema here | Yes |
| Publications, research notes and frozen studies | Same design: Frozen Study Policy, Publications, Migration/Backup/Export | Planned | File-owned sources and result manifests exist | Immutable copied inputs/source snapshots; outputs omitted by default with explicit copy policy; linked publications/notes; storage, export and access policy deferred | CURRENT_DESIGN_INPUT | Dependency for database-backed publishing | Yes |
| Database browser / Workbench integration | Workbench Phase 18 and its ready-to-use prompt | Planned, backend gate | Existing artifact/source-status services | Real importable backend read APIs for search/detail/provenance/clone planning; no fake GUI persistence | CURRENT_BINDING_DECISION | Existing roadmap retains ownership; this document coordinates only | No new roadmap for existing Phase 18 scope; gate re-audit required |
| Population/parameter estimation | Workbench Phase 19+; Phase 16 registry rationale | Candidate outside first cycle | Simulation/study execution and registry foundations | Algorithm, API, scientific contract and integration scope not chosen | PLANNED_BUT_NOT_IMPLEMENTED | Separate candidate track, no ordering imposed | Yes |
| Optimization / optimal design | Workbench Phase 19+ | Candidate | Execution and metrics foundations | Scientific/design objectives and algorithms require definition | PLANNED_BUT_NOT_IMPLEMENTED | Separate candidate track | Yes |
| Sensitivity analysis | Workbench Phase 19+ | Candidate | Sweeps and local metric diagnostic sensitivities exist | Product-level analysis is not established by those local diagnostics | PLANNED_BUT_NOT_IMPLEMENTED | Separate candidate track | Yes |
| Reporting | Workbench Phase 19+ | Candidate | Monitor plots, tables and explicit result exports | General report generation and product UX | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Separate candidate track | Yes |
| Batch/comparison workflows | Workbench Phase 19+; current runners/sweeps/study API; book Phase 8 | Candidate product extension | Batch execution and validated tutorial performance evidence | User-facing comparison capability, assumptions and provenance need own scope | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Do not confuse existing execution with future comparison UI | Yes |
| Database-backed study publishing | Workbench Phase 19+ and database frozen-study design | Candidate | File artifacts/manifests and design only | Depends on backend snapshot/read/write/authorization contracts | PLANNED_BUT_NOT_IMPLEMENTED | DB-dependent candidate; no order among unrelated tracks | Yes |
| Tutorial/book integration | Workbench Phase 19+; book roadmap Phases 8–12 | Phase 8 complete; later book phases gated | Tutorial outputs and manuscript | P9-pre here is bounded synchronization; metrics Phase 9 and LLM Phase 10 retain separate readiness gates; Phase 11 whole-book review and Phase 12 release closure retained | CURRENT_BINDING_DECISION | Book roadmap remains sole editorial execution authority | Yes for wider software integration; no new definition for existing book phases |
| External-layer residuals | consolidated active design notes, archived external roadmaps, current `core/models_mo` and experiment-spec sources | Mixed historical “future” statements and later implementation | Direct OM/FMU, external outcomes/datasets, declarative external workflows exist | Residual wrapper, runtime/parallel and product hardening must be reconciled against current code before selection | UNCERTAIN_REQUIRES_FUTURE_REVIEW | Preserve pointers; no inherited execution permission | Yes |
| Multi-user DB operations | Database design Product Boundary/Open Questions | Deferred beyond first product cycle | Design constraints only | Administration, deployment, regulated authorization, validation operations, backup/export and blob storage | CURRENT_DESIGN_INPUT | Additional candidate found beyond the supplied list | Yes |
| Declarative editor evolution | Workbench roadmap section 11.2 and Phase 7 closeout | Stage A/B completed; staged C/D intention | Static completions, parser diagnostics and Qt-independent service | IR-aware semantic completion and broader reusable language service require re-audit of current editor; no full LSP commitment | IMPLEMENTED_FOUNDATION_WITH_FUTURE_WORK | Additional inherited direction, not a new executable phase | Yes |
| Notebook/editor strategy | Workbench roadmap section 12; current notebook services and packaged help | Early external-editor preference, later embedded support | Persistent kernel integration and generated/detached ownership | Early preference is not a prohibition on implemented embedded notebooks; richer future UX requires a separate plan | HISTORICAL_OR_SUPERSEDED | Current product contracts supersede early implementation staging | Yes for further evolution |

Inspected planning sources also include `doc/guia_operativa_agentes_pyxcybsim.md`,
`doc/guia_prompt_files_copilot_codex.md`, `.github/prompts/` inventory,
`doc/notes_audit_and_promotion_report.md` and `doc/documentation_lifecycle.md`.
Archived designs and ignored handoffs remain subordinate to current code/tests.

## PM1 — Pre-Metrics distribution/help synchronization

Status: PASS / COMPLETE / AUTHOR APPROVED (2026-09-28). This is the only newly executed software phase.

Author decision — 2026-09-28: PM1 and P9-pre are PASS / COMPLETE / AUTHOR APPROVED.
The reviewed software commit is `11c4c07d3bb041e6530ebf569219332057eb5e91`;
the reviewed book commit is `2a6f532d4e134d8d520b5ee2fedba0e6346213a0`.
The author authorizes status/provenance-only approval commits followed by
fast-forward-only promotion, physical book first and orchestration second.
This supersedes the original feature-branch-only publication boundary below,
without authorizing any later phase. Detailed approval scope and the unchanged
approved PDF identity are recorded in `pre_metrics_distribution_book_closeout.md`.

Objective: ship tracked experiments with the portable and installed product and
teach installation, shipped reference material and external user projects accurately.
Rationale: users need tutorial sources without a developer checkout before the
metrics campaign and the book's Phase 9; upgrades must not own their work.

### Scope and smallest coherent editable set

- `packaging/build_portable.py`: deterministic explicit tracked-file copying to
  `app/experiments`, with sorted path/size/hash provenance. No Python package or
  generic wheel contract change. No ignored/untracked files copied.
- `packaging/clean_host_acceptance.py`, `packaging/d2_installer_checks.py` only
  as necessary, focused packaging/help tests, and bounded acceptance helper(s).
- Affected topics in `gui/pyxcybsim_workbench/resources/help/`; index only if
  navigation changes. Audit every topic, preserve command/action truthfulness.
- This roadmap and a durable closeout report. Book phase contract is recorded
  separately before PM1 starts.

Read-only: packaging `.iss`, payload-equivalence checker, pyproject package data,
operational design/history, all experiment/model scientific sources, core,
generation/project-context services and their existing regression tests.
Derived artifacts: portable tree/archive, installer, manifests, logs and reports;
never hand-patch an accepted payload or generated scientific Python.

### Invariants and acceptance

D2 = accepted D1 copied byte-for-byte. No Conda runtime dependency; no install-local
user state; external project and model binding semantics unchanged; no licensing
boundary change. Standard/Advanced are independent of modeler/developer status.
The project tree shows one selected project, not a merged installation view.
Examples are reference/tutorial material: copy to an external project before
editing or generating output; upgrades may replace shipped copies.

Ship all 122 currently tracked experiment files (28,009,806 bytes at audit),
including tracked study/result/reference material. No authoritative exclusion
policy was found; tracked results are retained, not confused with ignored
developer runtime output. Recompute inventory at build time.

Acceptance requires representative specchap, ryu2022 and bicmpk paths; complete
inventory/hash equality; unchanged shipped models; help loads; actual Workbench
launch with an external project; no `.pyxcybsim` under installation; existing
project-local and shipped model resolution checks; real installer install,
upgrade/reinstall and uninstall with external project preserved. Unit/static
checks alone cannot close this phase. No scientific source changes for packaging.

### Validation and dependencies

Use `conda run --no-capture-output -n om_env python tools/agent/` for
`env_check.py`, import-origin verification, `run_tests.py --scope sandbox --paths
tests/test_portable_experiments.py tests/test_d2_installer_contract.py
tests/gui/test_workbench_info_service.py tests/gui/test_workbench_explicit_project_root.py
tests/gui/test_workbench_generation_installed_layout.py`, then `run_tests.py --scope sandbox`.
Static: `git diff --check`, focused Ruff and `check_notes_lifecycle.py`.

Build through `run_monitored.py --review-after 300 --hard-timeout 1800 -- python
packaging/build_portable.py --out dist/pre-metrics/portable --conda-prefix
C:/DesarrolloyDatos/Areas/Working/Python/om_env`. Use a fresh, checked workspace
output path. Freeze/archive and verify the accepted portable payload; run the
canonical `packaging/clean_host_acceptance.py --auto-close 3` on a clean Windows
guest. Build Inno Setup 6 with `/DPayloadDir=<accepted extracted payload>` and
`/DOutDir=<campaign output>`; run existing clean-host and installer lifecycle
harnesses, including payload equivalence and external project sentinels.
Record actual full commands, exit codes, logs, hashes and all skips at closeout.
An unavailable required acceptance host leaves PM1 BLOCKED, never PASS.

Dependencies: initial audit, current portable/installer toolchain and usable clean
Windows acceptance environment. Risks: tracked reference results increase size;
path-sensitive external tutorials may require supplied external libraries/toolchains;
shipping a source is not a guarantee that every tutorial runs without preparation.
Mitigation: preserve paths/content, record inventory, and explain runtime boundaries.

Exclusions: metrics/LLM/DB implementation, GUI expansion, scientific values,
units/order/events/ZOH/solver/schema/DSL grammar and external runtime changes.
No merge, rebase or promotion to main.

### Ready-to-use PM1 execution prompt

Read current AGENTS/copilot instructions, action-execute-roadmap-phases and this
roadmap. Execute PM1 only with `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`.
Inspect the named editable/read-only files. Implement explicit tracked experiment
copying and provenance, focused acceptance and help updates. Run all validation
above; do not weaken unavailable clean-host gates. Record evidence and status here.
After PM1 PASS, re-read this roadmap and the book roadmap, then execute only
P9-pre under its complete contract. Stop before Metrics and Book Phase 9.

### PM1 execution closeout — 2026-09-28

Implemented explicit tracked experiment copying/provenance in
`packaging/build_portable.py`; full experiment/help/state verification in
`packaging/clean_host_acceptance.py`; focused tests in
`tests/test_portable_experiments.py` and `tests/gui/test_workbench_info_service.py`.
Changed six help topics: launch, project-layout, start-here, experimentspec,
notebooks-scripts and external-modelica-fmu. Added source-fingerprinted archive
helper `tools/agent/freeze_portable_candidate.py`. Wheel contract, installer
recipe, scientific sources and runtime semantics unchanged.

All validation exits below are 0. Exact expanded commands and artifact hashes
are retained in the named logs and `pre_metrics_distribution_book_closeout.md`.
Log root: `notes/agent-runs/2026-09-28/`.

| Class | Canonical command / result | Log or report |
|---|---|---|
| Environment | `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label pre_metrics_environment --hard-timeout 180 -- python tools/agent/env_check.py`; required failures 0 | `pre_metrics_environment_132040.log` |
| Focused | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_portable_experiments.py tests/test_d2_installer_contract.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_explicit_project_root.py tests/gui/test_workbench_generation_installed_layout.py`; 77 passed | `pytest_sandbox_tests_test_portable_experiments.py_tests_test_d2_installer_contract.py_tests_gui_test_workbench_131222.log` |
| Sandbox | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox`; 2742 passed, 1 optional local LLM skip | `pytest_sandbox_all_testpaths_131306.log` |
| Static | Focused Ruff with inherited UP017 excluded; notes lifecycle; diff hygiene | `pre_metrics_new_code_hygiene_131624.log`; final static record in integrated report |
| Portable build | `python packaging/build_portable.py --out dist/pre-metrics/portable --conda-prefix C:/DesarrolloyDatos/Areas/Working/Python/om_env`, through run_monitored | `pre_metrics_portable_build_131317.log` |
| Freeze | `python tools/agent/freeze_portable_candidate.py dist/pre-metrics/portable dist/pre-metrics/artifacts`, through run_monitored | `pre_metrics_freeze_131533.log`; `dist/pre-metrics/artifacts/portable-manifest.json` |
| Clean-host portable | Existing `d1p0_guest.ps1` through the staged `run_sandbox_gate.ps1`, `pwsh`, gate `pre-metrics-d1p0` | `pre_metrics_d1_clean_host_pwsh_131824.log`; `C:/PyxAcc/pre-metrics-d1p0-20260928-131824-results/` |
| Installer input | Accepted ZIP extraction by existing `stage_d2_payload.py`; `packaging/verify_payload_equivalence.py`: 14,360 identical files, no extras | `pre_metrics_d2_staging_132316.log`; `pre_metrics_d2_input_equivalence_132401.log` |
| Installer build | Inno Setup 6 ISCC, `/DPayloadDir=C:/PyxAcc/pm1-payload/PyxCybSim-1.2.0-portable`, current `.iss`; separately labelled upgrade fixture | `pre_metrics_installer_build_132611.log`; `pre_metrics_installer_upgrade_fixture_132720.log` |
| Installer acceptance | Existing `d2p0_guest.ps1` through `run_sandbox_gate.ps1`, `pwsh`, gate `pre-metrics-d2p0`: PASS | `pre_metrics_d2_acceptance_132922.log`; `C:/PyxAcc/pre-metrics-d2p0-20260928-132922-results/` |

Portable archive SHA-256:
`21e38e3b06f4c2780681f820e42d60df947f9be4b475044797d8d6ffd4d52706`.
Installer SHA-256:
`e2e54577e56b612c742d3a14d3ec90baefc8cd0405b4b02475638d626c680f2f`.
Artifacts: `dist/pre-metrics/artifacts/PyxCybSim-1.2.0-portable-win64-d1-pre-metrics.zip`
and `PyxCybSim-1.2.0-installer-win64.exe` in that same directory.
Experiments: 122 files / 28,009,806 bytes, no exclusions; specchap fixed-dose,
ryu2022 FMU and bicmpk OpenModelica source families verified in both products.

Real clean-host evidence includes Qt launches, packaged help, both shipped FMU
backends, model resolution, external-project generation, full installed-payload
equivalence, upgrade/reinstall and uninstall. The entire installation including
experiments was removed; external configuration, sentinel and generated sources
remained byte-identical. No installation `.pyxcybsim` or PATH mutation.
Persistent Hyper-V/reboot and optional R bridge checks were not rerun and are
not claimed. Sources still need their documented optional external dependencies.
Initial PowerShell host module resolution and pre-existing Ruff warning are
classified explicitly in the integrated report, not hidden as product failures.

Continuation gate: PASS. P9-pre may now execute under the book roadmap; scientific
and architectural exclusions remain intact. After the two bounded phases, the
next software campaign is Metrics definition/consolidation, never implementation
from the inheritance table alone.
Subsequent integrated closeout: P9-pre also PASS / COMPLETE on 2026-09-28,
with both canonical book builds and PDF QA. No further execution is authorized
by this transition phase; the next handoff below requires fresh planning.

## Next-stage handoff

NEXT SOFTWARE CAMPAIGN: **Metrics — M0C PASS / COMPLETE / AUTHOR APPROVED**.
M0 is **PASS / COMPLETE / AUTHOR APPROVED**, following static verification of
the author-corrected F1 on 2026-10-03. M0C is **PASS / COMPLETE / AUTHOR APPROVED**.
M1 is **READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED**; M2–M4 remain NOT STARTED.
PM1 and P9-pre remain accepted history.

### Authority, baseline and scientific sources

This document is the canonical campaign and transition authority.
`doc/SituacionMetrics_actualizado.md` supplies detailed scientific/technical
planning context, not a second roadmap or implementation authorization.
`doc/docsource_extension_external_layer.md` retains sole ownership of Book
Phases 9–12. No rule discovered requires editing either supporting document.

Instruction precedence for this consolidation was: `AGENTS.md`,
`.github/copilot-instructions.md`, `.github/prompts/action-plan-roadmap.prompt.md`,
`.github/prompts/flow-metrics-lti.prompt.md`, `.github/prompts/flow-pknca.prompt.md`,
`doc/guia_operativa_agentes_pyxcybsim.md`, and
`doc/guia_prompt_files_copilot_codex.md`. The lifecycle and execution handoff
requirements also apply; they do not authorize scientific work now.

Live provenance recorded on 2026-10-01 after `git fetch origin main`:

| Item | Observed state |
|---|---|
| Branch | `main` |
| HEAD and fetched `origin/main` | Both `cffc6d8f6e9ba8c872b9336b4732c8c407eb50c7` |
| Handoff comparison | Same as the supplied handoff SHA; commit adds the situation document |
| Starting `git status --short` | Empty, clean before the author supplied the PDFs |
| Later user additions | `?? doc/CybSimPKMetrics.pdf` and `?? doc/MainRevisitingVd.pdf`; understood, preserved user work |
| Reference tracking | Neither PDF returned by `git ls-files` or `git ls-tree origin/main` for those exact paths; local untracked sources, not remote-main evidence |
| Situation baseline | `55274ecb26fd014d613247626991a2a9f339ac55`; diff to current HEAD is empty for the audited metric/API/adapter/test/VdStudy paths |

The exact local scientific reference paths are
`C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/doc/CybSimPKMetrics.pdf`
and
`C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/doc/MainRevisitingVd.pdf`.
Both became available during consolidation and were inspected read-only. They
are not staged, modified, or assumed to be versioned by this task.

| Source | Identity and relevant locators (PDF page numbers) |
|---|---|
| `doc/CybSimPKMetrics.pdf` | 116 pages; SHA-256 `746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1`; S1.1.2 pp.25–31 MRT; S1.1.3 pp.31–41 accumulation; S1.1.4–6 pp.41–45 bioavailability; S1.3.2–3 p.67 sampled interpretation. MLMA and dosage sections supply context only, outside V1. |
| `doc/MainRevisitingVd.pdf` | 38 pages; SHA-256 `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435`; scenarios pp.4–6; observable/input-dependent volumes pp.8–11; Appendix A p.31; Appendix C pp.35–36 clearance/forced balance. |

Hashes match the identities recorded by the situation document. Text inspection
and rendered checks of the accumulation/bioavailability equations and general
observable volume expression establish source locations, not approved derivations.
M0 must recheck source availability and hashes; missing sources block dependent
scientific acceptance unless the author explicitly defers that capability.

### Live implementation evidence and reconciliation

All evidence here is static inspection of saved files. No scientific tests or
VdStudy notebooks were executed, and no historical test counts are current evidence.

| Classification | Current evidence and consequence for planning |
|---|---|
| Implemented: input direction | `core/metrics/ltimetrics.py` already implements `B`, one-based `j`, `u`, and `_u_direction(...)`, including mutually exclusive selection, L2 normalization of `u`, and `B @ u_hat`. Forced `CLz_general_matrix` also accepts the input direction. Arbitrary effective input direction is not missing. |
| Implemented / architectural debt: observable | Public general volume/clearance/moment matrix routes still select central concentration through `V1`/`Vc` and `central_idx`. Private `_sanitize_KBC(..., C=...)` and model `Cs` metadata do not establish a public general scalar `C` API. M0C addresses the approved public boundary. |
| Implemented: structural metrics | AUC/AUMC, Vss, terminal/flip-flop Vz and CL/CLz routes exist. Intrinsic and forced terminal balances differ. Existing mode-selection options are not evidence that all stability, excitation and observability conditions have been proved. |
| Implemented: sampled metrics | `core/metrics/moments.py` provides LULD integration, moment/clearance/volume estimators, tail policies and diagnostics. `Vss_moments` returns `(Vss, AUC_inf, AUMC_inf, MRTsys, CL)` with optional extensions; its `MRTsys` is the observable moment ratio minus the infusion correction, not proof of general amount-based MRT_system. Preserve tuple order and existing behavior. |
| Implemented: IV and semi-NCA contracts | `iv_bolus=True` excludes the initial near-zero sample and its first segment; it does not reconstruct the missing origin interval. `VCLz_moments` requires external keyword-only `CLz` and has its current depot/anchor corrections. Old dose/tail/bioavailability signatures must not return. |
| Implemented / integration debt: declarative MRT | `core/scenarios/experiment_specs/metrics.py` computes `mrt_matrix` as an inline AUMC/AUC ratio from core impulse moments. Its central selector requires the eligible single-state positive `Cp` observable. Dynamic `mrt_moments` uses finite-profile trapezoidal AUMC/AUC; the non-dynamic moment dispatcher only handles CL/Vss and rejects MRT. Inclusion in accepted metric-kind lists alone is not complete execution support. |
| Implemented: export boundaries | `core/metrics/__init__.py` and `core/api.py` expose different selected subsets. A function in the implementation module is not automatically exported by both facades. M0 inventories each surface before promising new exports. |
| Proposed / unresolved | Standalone MRT, distinct Rbar and R(t), dedicated identifiable Frel/Fabs and optional auxiliaries are campaign candidates. Names and signatures in the situation document are proposals for M0, not frozen public APIs. |
| Historical / superseded | The situation baseline and inherited book `acc.py` discrepancy predate the accepted P9-pre correction. Preserve that closeout; do not reopen it. Older API descriptions do not override the current required `CLz` signature. |

The live audit supports the proposed phase split. Its material qualifications to
the situation document are the path-dependent declarative MRT support, precise
finite-window versus extrapolated estimators, export differences, and the current
P9-pre closeout. These are migration constraints, not defects repaired here.

Inspected science/API files: `core/metrics/ltimetrics.py`,
`core/metrics/moments.py`, `core/metrics/__init__.py`, `core/api.py`, and
`core/scenarios/experiment_specs/metrics.py`. Test evidence:
`tests/test_ltimetrics_terminal_mode.py`, `tests/test_moments_extended.py`,
`tests/test_moments_adaptive_tail.py`, `tests/test_moments_iv_bolus.py`,
`tests/test_experiment_spec_metrics.py`, and the directly relevant dynamic-MRT
case in `tests/test_experiment_spec_nonlinear_hybrid.py`.
`pyproject.toml`, `tests/conftest.py` and the canonical test/notebook/lifecycle
wrappers were checked for validation selection and output behavior.

### Binding scientific and architectural invariants

- **Ownership:** exact/structural LTI metrics stay in
  `core/metrics/ltimetrics.py`; sampled profiles, moments, NCA and semi-NCA stay
  in `core/metrics/moments.py`. No new production metric modules in V1:
  no `acc.py`, `accumulation.py`, or `mrt.py`. Export facades only expose approved APIs.
- **Layering:** model/source declarations and simulation execution produce
  systems, datasets and provenance; `core.metrics` owns scientific definitions.
  The `.experimentspec` adapter binds, validates and delegates. It must not
  develop independent MRT, R or bioavailability formulas. No model/parser/runtime
  workaround for an invalid source or a metric assumption.
- **Matrices and amounts:** retain `K[dest, origin]`, state ordering, amount/balance
  definitions, unit conversions, rate/time conventions, dose scaling, subsystem
  and depot boundaries. M0 specifies stability/invertibility, finite moments,
  positivity and nonzero denominators per estimand. A general scalar output is
  not automatically a concentration with volume/clearance dimensions.
- **Input direction:** preserve `B`, `j`, `u`, `_u_direction(...)` and their current
  compatibility/normalization behavior unless a later approved phase demonstrates
  a defect. Distinguish the helper's L2 direction convention from a paper's
  system-normalized `1^T b = 1`; retain effective dose factors in nonhomogeneous
  AUC/AUMC calculations. No redesign of `b` is planned.
- **Observable:** explicit scalar `C` is the public architectural debt. M0 freezes
  shape, dimensional/physical admissibility, compound/non-central outputs,
  nonfinite/zero output rejection, and ambiguous combinations with legacy
  `V1`/`Vc`/`central_idx`. Exact signatures, defaults and errors remain M0 decisions.
  Legacy central-observable calls remain compatible within justified numerical
  tolerance, including forced-terminal and depot conventions.
- **MRT:** distinguish `MRT_system` (amount/balance residence), `MRT_y`
  (observable moments), `MRT_y,system` (observable moments corrected for input),
  and `MRT_u` (input timing). Final function names are not selected here.
  Input correction requires its stated convolution/initial-state assumptions;
  a finite-window ratio must not silently become an infinite-horizon estimate.
- **Volume identity:** under the stated stable LTI amount/balance definitions,
  `Vss^(C)(b) = CL^(C)(b) * MRT_system(b)` is distinct from replacing
  `MRT_system` with `AUMC_y/AUC_y`. Peripheral elimination alone is not a blanket
  reason to reject the former identity. M0 must reconcile the PDF's restricted
  observable-MRT statements (pp.30–31) with this distinction, without rewriting
  either scientific source in this campaign.
- **Accumulation:** Rbar compares interval-average exposure; R(t) compares
  steady-state and single-dose outputs at a fixed common phase. Peak ratios,
  trough/pre-dose ratios and extrema of R(t) are not interchangeable. M0 decides
  phase endpoints and jump sides, zero denominators, extrema timing, and finite
  versus infinite single-dose input support. Do not truncate input at tau silently.
- **Bioavailability:** conventional identifiable Frel/Fabs only after M0 approval.
  Known-F scaling in an existing estimator is not estimation of F. Require
  compatible dose, route, observable, clearance assumptions and independent
  identifying information; deriving CL from the same dose/AUC cannot identify F.
  Frel may exceed one; conventional Fabs is distinct from cumulative regional
  passage counts. MLMA is CybSim-only: no components, regional tracking,
  Modelica mechanisms or mechanistic tissue Fabs port.
- **Scope:** Metrics precedes LLM. Dosage prescription, regimen design and
  optimization are not `core.metrics` V1 completion criteria. Scientific papers
  motivate reproducible software foundations; manuscript editing/publication
  is not authorized and is not a software acceptance gate.

### M0 scientific decision register

At consolidation all seven entries were **UNRESOLVED — OWNER M0**. The register
below preserves that audit assignment. Current dispositions, derivations and
remaining approval/validation gates are in the M0 execution decision record.

| ID | Decision required | Source/acceptance evidence to establish in M0 | Downstream gate |
|---|---|---|---|
| Q-01 | R(t) matrix sign / geometric-series consistency: audit `I - exp(K tau)` versus `I - exp(-K tau)` | `CybSimPKMetrics.pdf` pp.39–40, equations (221), (223), (225), (227); reconcile matrix series, scalar limit and causal response | M2 exact R(t) |
| Q-02 | Rbar asymptotic expansion and tau/MRT regime assignment | Same PDF pp.34–37, especially (210) and its following regime statement; derive the domain and remainder/approximation policy | M2 approximations |
| Q-03 | Dimensional/conceptual rederivation of proposed Fabs matrix expression | Same PDF p.44, (239)–(240); distinguish stock, flow, integrated mass and dimensionless fraction; establish identifiability or defer | M3 Fabs |
| Q-04 | Rigorous separation of MRT_system, MRT observable, MRT observable corrected for input, MRT_input | Same PDF pp.25–31 and p.67; current matrix/sample/adapter semantics; reconcile the volume identity and elimination-observable assumptions | M1 and consumers |
| Q-05 | Fixed-phase R(t) versus peak/trough/extrema definitions | Same PDF pp.38–41; different peak times, pre-dose side, interval and phase conventions must be explicit | M2 estimands/API |
| Q-06 | Limits of MRT-based accumulation approximations | Same PDF pp.34–37; input, modal weights, observation/elimination restrictions and counterexamples; no universal MRT surrogate | M2 optional approximation paths |
| Q-07 | Recalculation/validation of relevant infusion examples before test-oracle use | Situation document examples and PDF S1.2 infusion material (starting pp.47–50); M0 derives/checks assumptions and dimensions on paper and specifies independent later numerical validation | Any affected M1/M2/M3 expected values |

M0 may resolve an entry or propose an explicit author-approved deferral with its
dependent capability excluded. A necessary unresolved contract is a blocker,
not a PASS hidden behind M4. M0 remains static/read-only for scientific/runtime
artifacts: it specifies later numerical checks for Q-07 and cannot claim those
checks have run. Their successful validation is required before such values
become test expectations. No conjectural numbers are frozen here.

### Declarative integration and VdStudy preservation

M0 records a migration row for each `mrt_matrix` / `mrt_moments` path: mathematical
meaning, integration method, horizon, input correction, units, supported route,
option defaults, error behavior and result/provenance schema. Delegation must
preserve these contracts, including existing unsupported-path errors, until an
explicit approved extension is introduced. Existing names cannot silently switch
from observable MRT to amount-based MRT_system. Preserve finite trapezoidal
dynamic behavior separately from LULD/tail-based sampled estimates. Formula
extraction or new shared helpers belong in `core.metrics`, even when an adapter
first needs them. Any declarative naming/deprecation strategy is an M0 decision;
new syntax or changed source semantics needs explicit scope approval.

`experiments/VdStudy/` is regression/scientific evidence, not an editable fixture
to make a new API pass. Static inspection covered its inventory, `readme.md`,
`results/readme.md`, and source cells of `Vdis_LTIStraubeFull.ipynb`,
`Vdis_LTIStraubeLymphFull.ipynb`, `Vdis_LTIStraubeLymphStrVal.ipynb`, and
`Vdis_BjornssonFull.ipynb`. The results directory contains accepted/manual
consolidations and notebook copies; stale saved outputs are not new runtime proof.

In the Lymph case preserve **simulation input direction == metric input direction**
while observation remains central (free central concentration). The initial
Lymph bolus and event metadata must not become duplicate administration. Keep
core/depot subsystem boundaries and sampled all-amount versus central-profile
estimators distinct. Do not change accepted scientific inputs, doses, observables,
datasets or article results to fit explicit C or a renamed metric.

M0 defines source hashes, comparison fixtures, independent oracles, tolerances and
safe output destinations for later regressions. Static checks precede execution.
Future notebook execution requires canonical wrappers in an isolated/staged
evidence workspace with export destinations checked: `--no-inplace` protects the
notebook file but does not by itself protect relative XLSX/other exports. Never
run accepted studies in place if their outputs could be overwritten. Optional
R-dependent branches must be reported as static, fake-first, skipped or real
runtime, as applicable; no skipped result is real-runtime evidence.

### Campaign overview and common validation contract

The situation document's sequence is retained because explicit C is a bounded
compatibility prerequisite, followed by distinct MRT, accumulation and
bioavailability contracts. M0C is not part of M0 and is not Book Phase 9.

| Phase | Objective | Entry/exit control | Current status |
|---|---|---|---|
| M0 | Scientific/API contract audit | Approved contracts and source-verification closeout below | PASS / COMPLETE / AUTHOR APPROVED |
| M0C | Backward-compatible explicit scalar C | Approved M0 signatures/scope; central and general-observable regression acceptance | PASS / COMPLETE / AUTHOR APPROVED |
| M1 | MRT, including MTTi/MRNi partition mathematics | Approved terminology/input contracts and M0C; structural/sample/declarative semantics accepted | PASS / COMPLETE / AUTHOR APPROVED |
| M2 | Accumulation Rbar / R(t) | M1 and disposition of Q-01/02/05/06/07 as applicable; exact and sampled paths distinguished | PASS / COMPLETE / AUTHOR APPROVED |
| M3 | Bioavailability and approved auxiliaries | M2; Q-03/04/07 disposition as applicable; identifiable scope only | PASS / COMPLETE / AUTHOR APPROVED |
| M4 | Integration/regression/code-readiness closure | Accepted prior phases; Metrics code-readiness explicitly author approved | PASS / COMPLETE / AUTHOR APPROVED |

Every future phase requires a fresh authorized start under the default mode and
records inspected/changed files, preserved contracts, actual commands, exit
codes/logs, evidence type, failures and deferrals. The editable sets below are
future planning bounds, not permission to edit them in this consolidation.
M0 chooses exact additional test files from the stated categories before
implementation; no new production module follows from a new test category.

Canonical validation selections available at consolidation:

```powershell
# V-static: documentation/scope checks, no scientific execution
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

# V-terminal: this existing file has no sandbox marker; bounded marker override
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py

# V-profile: existing sandbox profile contracts
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py

# V-adapter: these cross-layer cases currently carry sandbox, not integration
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
```

These are planned scientific commands, not execution evidence. M0 adds narrow
`--scope sandbox --paths` selections for the new test categories. Use
`--scope sandbox-integration` only for selected tests actually marked both
`sandbox` and `integration`; the scope does not automatically select all adapter
tests. Check collection/selection and unexplained skips, rather than inferring
coverage from a zero exit code with relevant cases deselected.

Acceptance principles: retain existing justified tolerances, separate algebraic
roundoff/conditioning from time-grid quadrature, finite-window truncation and
tail-fit uncertainty; specify unit/scale transformations, independent analytic or
balance-based references, and invalid-domain errors. The function under test
cannot be its only oracle. M0 sets per-test tolerances after derivation, without
inventing study expected values or widening tolerances to hide regressions.

No OpenModelica/FMU dependency is established for these matrix/profile phases.
R/PKNCA is optional comparison evidence only where the same estimand, units,
route, horizon and estimator can be matched. Before any approved real-R check,
use `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca`,
then the canonical R test selection approved in M0. Unavailable optional runtime
is classified separately from a production regression. Environment/import-origin,
permission, stale-test/API, missing-source and scientific/modeling failures must
also be classified before changing code. Worktree execution must obey the
repository editable-install rule. Do not alter sandbox policy or dependencies
to validate this document.

### M0 — Scientific/API contract audit

- **Objective:** freeze executable scientific/API decisions and acceptance tests
  before any Metrics implementation.
- **Rationale:** public C debt, MRT naming/adapter differences and unresolved PDF
  formulas make direct implementation premature.
- **Scope:** static reconstruction of current contracts, Q-01–Q-07 disposition,
  exact signatures, compatibility and approved V1 capability boundaries.
- **Editable files:** this roadmap only, with an M0 decision/traceability and
  acceptance-specification section. Another required deliverable location is a
  scope conflict to report, not permission to create a competing roadmap.
- **Read-only context:** all instruction layers, situation document, both local
  PDFs, live code/tests and VdStudy evidence listed above; book roadmap for gates.
- **Tasks:** inventory every relevant function/helper and export; distinguish
  implemented behavior from proposals; derive/check scientific assumptions on
  paper; disposition each Q; freeze C ambiguity rules, B/j/u preservation, MRT
  vocabulary, Rbar/R(t), phase/extrema semantics, allowed temporal inputs,
  Frel/Fabs identifiability, adapter migration, errors and public exports; specify
  independent test oracles and later numerical validation of infusion examples.
- **Public/internal contracts:** classify each proposed function as public,
  internal helper, diagnostic or deferred. Freeze exact names/signatures here,
  including return shapes/metadata and deprecation policy; no suggested name in
  the situation document is adopted implicitly. Scope input forms explicitly
  (impulse, rectangular infusion, first-order depot, or other approved fixed-
  direction profiles); do not generalize scalar convolution to arbitrary
  independently varying multichannel inputs without proof.
- **Required deliverable:** a traceability matrix containing at least definition;
  scientific assumptions; units/dimensions; matrix or sampled formulation;
  current function/helper; proposed function/helper; tests; `.experimentspec`
  adapter; VdStudy/example evidence; paper relevance; public/internal/deferred
  status. Add source page/equation, Q disposition, compatibility and approval
  columns. Include exact planned validation selections and output protections.
- **Validation:** V-static plus source/path/signature/marker inspection only;
  sandbox and sandbox-integration execution are not appropriate in M0. No
  notebooks, simulation, numeric test execution, R preflight or external runtime.
- **Acceptance:** complete traceability and decision record; all required
  unresolved items resolved or explicitly proposed for author-approved deferral;
  test categories/oracles/tolerance principles defined; no artifacts changed
  except this roadmap. **Author approval of M0 is mandatory before M0C starts.**
- **Risks/mitigations:** missing references, conflicting terminology or insufficient
  identifiability block affected scope; preserve source statements and record the
  reasoned disposition. Q-07 runtime checks remain specified future evidence.
- **Exclusions:** code/tests/notebook edits or execution, scientific source edits,
  generated outputs, book and LLM work. This consolidation is not M0 execution.
- **Dependencies:** explicit later M0 authorization and live baseline audit;
  author acceptance of decisions, then separate M0C execution authorization.

### M0 execution decision record — 2026-10-01

**Ratification — 2026-10-03:** the author has approved M0 as a whole, including
the scientific/API, compatibility, traceability and oracle contracts in
M0.B–G. Audit-time wording such as proposed/pending below records the
2026-10-01 decision history; it is superseded by this ratification, M0.G and
the dated approval closeout. It does not describe implemented APIs. F1 page
and equation locators in the original audit refer to the 116-page M0 input;
the correction ledger's section 9 maps the current 123-page canonical F1.
M0.A and the original documentation closeout remain historical evidence.

#### M0.A — Authority, provenance and evidence limits

This is the deliverable of the author's separate M0-only instruction with
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`, using
`.github/prompts/action-execute-roadmap-phases.prompt.md`. Classification:
review/audit with an authorized documentation update. Scientific, runtime and
study artifacts remain read-only. Only this roadmap is edited. No second
contract document or scope conflict was required.

Status: **AUDIT DELIVERED / AUTHOR REVIEW REQUIRED**. The contracts below are
specific proposals for approval, not implemented APIs or an author acceptance.
Existing behavior, binding author decisions, analytic derivations, future tests
and proposed deferrals are distinguished explicitly. No scientific tests,
simulations, notebooks, R/PKNCA, OM/FMU, providers or book builds ran in M0.

Author scope clarification during M0: include the mathematical MTTi/MRNi
expressions in F1 S1.4.2 in the Metrics implementation campaign. Their position
inside the MLMA chapter does not exclude their mathematics. M1 therefore
includes the structural partition API specified below. The MLMA components,
Modelica mechanisms and regional tracking infrastructure remain excluded.
This clarification expands the planned M1 mathematics, not M0's editable or
execution scope, and supersedes any earlier blanket treatment of S1.4 as only
excluded context. The detailed API remains subject to M0 author approval.

**2026-10-01 documentary follow-up — AUTHOR APPROVED M0 scope decision:**
MTTi, MRNi and MRTi are mandatory M1 capabilities. This approval covers their
mathematical/regional LTI residence-time scope within the existing Metrics
architecture; it does not approve the complete M0 contract or authorize M0C/M1.
CybSim MLMA infrastructure, regional tracking components, Modelica mechanisms
and multi-layer execution machinery remain excluded from the PyxCybSim port.

The author separately expanded this follow-up's editable set to this roadmap
and [the M0 manual scientific-source correction ledger](CybSimPKMetrics_M0_corrections.md).
The ledger is advisory evidence for the author's manual revision of
`doc/CybSimPKMetrics.pdf`, not a replacement scientific source; no PDF has been
altered. It records Q-01–Q-07 and the additional source issues established by
M0, separating analytic corrections from numerical holds and author choices.
Both tracked PDF hashes in the source table below remain the published identities. This
follow-up began on `main`, HEAD = fetched `origin/main` =
`2a9921cd540d34037697bfbbc0a11241266aea80`, with only the existing M0 roadmap
edit present. The original M0 sole-file account above is historical provenance.
M0 remains **AUDIT DELIVERED / AUTHOR REVIEW REQUIRED**; D1–D7 remain
**PROPOSED DEFERRAL — PENDING AUTHOR APPROVAL**, unchanged by this scope approval.

After `git fetch origin` (exit 0): branch `main`; HEAD and `origin/main` both
`2a9921cd540d34037697bfbbc0a11241266aea80`; starting
`git status --short --untracked-files=all` empty. Neither reference advanced
beyond the accepted publication commit. The earlier consolidation's statements
about untracked PDFs are historical provenance, not their present status.

| Current tracked scientific source | Size / pages | Reverified SHA-256 |
|---|---|---|
| `doc/CybSimPKMetrics.pdf` (F1) | 1,461,578 bytes / 116 pages | `746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1` |
| `doc/MainRevisitingVd.pdf` (F2) | 1,450,626 bytes / 38 pages | `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435` |

Both exact paths are tracked regular files in HEAD and fetched origin/main,
with no working changes. Their absolute paths are those recorded under
Authority, baseline and scientific sources above. F1/F2 below always mean
these identities, using their printed PDF page/equation numbers. Source
extraction was read-only; no corrected PDF or manuscript was produced.

Inspected sources for this execution:

- All eight required instruction layers: AGENTS, copilot instructions,
  action-plan-roadmap, action-execute-roadmap-phases, flow-metrics-lti,
  flow-pknca, operational guide and prompt guide at their canonical paths.
- This roadmap; `doc/SituacionMetrics_actualizado.md`;
  `doc/docsource_extension_external_layer.md` for editorial gates; both PDFs.
- `core/metrics/ltimetrics.py`, `core/metrics/moments.py`,
  `core/metrics/__init__.py`, `core/api.py`, and
  `core/scenarios/experiment_specs/metrics.py`.
- `tests/test_ltimetrics_terminal_mode.py`, `tests/test_moments_extended.py`,
  `tests/test_moments_adaptive_tail.py`, `tests/test_moments_iv_bolus.py`,
  `tests/test_experiment_spec_metrics.py`; directly relevant dynamic-MRT cases
  in `tests/test_experiment_spec_nonlinear_hybrid.py`.
- VdStudy directory inventory, its two readme files and saved source cells of
  `Vdis_LTIStraubeFull.ipynb`, `Vdis_LTIStraubeLymphFull.ipynb`,
  `Vdis_BjornssonFull.ipynb`, `Vdis_LTIStraubeLymphStrVal.ipynb`.
  Accepted spreadsheets, figures and copied result notebooks were inventoried,
  not recalculated or treated as fresh runtime evidence.
- `tools/agent/run_tests.py`, `tools/agent/check_notes_lifecycle.py` and the
  pytest markers in `pyproject.toml`, solely to define/perform allowed checks.

The situation document's central findings are confirmed, with these execution
refinements: the public-general C interface is still absent; `_sanitize_KBC`
does not by itself enforce a single output row; matrix MRT is an observable
impulse ratio; dynamic declarative MRT is a finite trapezoidal ratio. The
non-dynamic CL/Vss adapter has no executable `mrt_moments` branch despite its
membership in the supported-kind set. This is not an implemented universal
sampled MRT API. `iv_bolus=True` drops the origin sample and its first interval;
it does not reconstruct exposure from zero. Its existing test explicitly
expects the truncated monoexponential ratio `t_first + 1/k`. No PKNCA-equivalence
claim follows from this behavior or from comments in the implementation.

Two additional static compatibility findings are retained, not repaired here.
The clearance-pair wrapper strips K units before delegating CLz; a quantity ka
therefore still needs an explicit rate_unit at that wrapper boundary. Do not
claim that the direct CLz unit-inference behavior is already identical there.
For moments, F1 p.61 (332) prints a final tail term with one power of lambda;
direct integration gives `c_last*(t_last/lambda + 1/lambda^2)`, consistent with
the current `_exp_tail`. Also, the implementation integrates `t^m*c(t)` on
linear/log-linear c segments; that is not generally LULD applied to the sampled
values of t*c as the surrounding PDF prose suggests. Preserve the implemented
method and state it in comparisons rather than assert identical NCA estimators.

#### M0.B — Shared scientific domain and compatibility decisions

For the new physical LTI contracts, K is a stable (Hurwitz), finite amount-based
compartmental generator, in the existing destination/origin convention. States
represent the same conserved drug-amount basis, without synthesis, trapping,
or double-counting complexes. The analyzed subsystem and excluded depots must
be stated. Zero predose state and a causal single administration are assumed
unless the contract explicitly consumes an observed steady-state cycle.

Let `d = B @ _u_direction(B, u, j, eps=eps)`, `s = 1^T d > 0`,
`b = d/s`, `G = -K^-1`, and `ell^T = -1^T K`. New physical paths require
nonnegative d; this is a domain check, not a replacement normalization.
Existing `B`, one-based `j`, `u`, and `_u_direction(...)` remain intact.
Supplying u still requires `j=None`; its Euclidean normalization is preserved.
The existing channel impulse has amplitude d, not b: AUC/AUMC must retain that
scale. For a scalar amount multiplier D, effective administered amount is D*s.
Neither that amount nor the temporal shape is the direction argument u.

For a nonnegative scalar observation row C, write `h(t)=C exp(Kt)d`,
`H0=CGd` and `H1=CG^2d`. AUC/AUMC have units output*time and
output*time^2 for this channel impulse. A concentration C has units 1/volume;
then Vss has volume and CL/CLz volume/time. A quantity/flow observation can
define a time-moment ratio, but cannot be advertised as a concentration-derived
volume/clearance. An arbitrary signed signal is outside these new PK APIs.

Proposed explicit-C selection rules (M0C):

1. `C=None`: require positive finite V1/Vc; `central_idx=None` means the legacy
   default index 1. An explicit index remains one-based. All valid legacy calls
   retain their numerical and return-shape behavior.
2. Explicit C: accept a numeric `(n,)` or `(1,n)` row, finite, nonnegative and
   not all zero. Reject `(n,1)` for n>1, multiple rows, wrong length, NaN/Inf
   and signed/zero rows. Require V1/Vc and central_idx both None. Even an
   equivalent explicitly supplied central selector plus C is ambiguous and
   raises ValueError; no silent precedence or second volume scaling.
3. The default token of central_idx changes from 1 to None to make omission
   distinguishable from an explicit central selection. Omitted behavior stays
   index 1. This deliberate signature/introspection change requires M0 approval;
   no private sentinel becomes public API. Omitted volume without C is an error.
4. The explicit C row uses numerical coefficients in the caller's coherent
   amount/output coordinates, as current model `Cs` rows do. Quantity-valued
   C or mixed-unit rows are rejected in this bounded V1 extension; callers must
   convert to coherent numerical coordinates explicitly. Existing K/B/V1/Vc
   quantity handling, numeric returns and CLz `rate_unit` behavior are preserved.
   This does not claim general dimension inference from a numeric row.
5. For `Vz_flipflop_matrix`, C has the full K_ext width and zero coefficients
   on every detected parallel depot; project it with exactly the existing core
   mask. Reject a core-width shorthand or depot-observing C. Keep depot selection
   and exclusion from systemic amount. Other functions use their supplied K
   subsystem width. No depot relabeling or new input-direction mechanism.
6. A zero/nonpositive relevant exposure or mode projection is not repaired by
   epsilon division. Preserve legacy central error behavior; new explicit-C
   paths raise ValueError for an undefined metric. Terminal C support uses the
   selected existing mode, never silently a faster visible mode. The physically
   supported terminal case is a simple real dominant mode with nonzero C
   projection; reject an unobservable/degenerate case on the new C path. With
   no input/initial state in the intrinsic Vz signature, excitation is a stated
   caller assumption, not a computed guarantee. Existing optional real-mode
   projection and near-resonance legacy behavior are not newly certified.

No legacy function is removed or deprecated in V1. Mammillary reductions and
`detect_flipflop_matrix` keep their present specialized signatures. New C
validation must not become an unrelated rewrite of legacy K/B admissibility.
For exact new MRT/R paths, reject unstable/singular systems and invalid domains;
do not use a pseudoinverse to manufacture finite residence or accumulation.

#### M0.C — Q-01 through Q-07: analytic dispositions for author review

All analytic resolutions in this subsection are **PROPOSED CONTRACT RESOLVED —
AUTHOR REVIEW REQUIRED**. They are not numerical validation or author approval.
Where capabilities are excluded pending approval, the explicit deferral status
below applies. The source PDFs themselves remain unchanged.

**Q-01 — Geometric-series sign.** F1 p.39 (220)–(222), p.40 (223), (225),
(227), p.41 (228). For E=exp(K*tau), stability gives spectral radius(E)<1 and
`sum_{k>=0} E^k = (I-E)^-1`. Thus for repeated boluses
`y_ss(t)=C exp(Kt)(I-exp(K*tau))^-1 d` and
`R(t)=y_ss(t)/(C exp(Kt)d)`. The negative-K exponent printed in the matrix
parts of (223)/(225) conflicts with (221), the spectral side of (225), (227)
and the positive scalar limit `1/(1-exp(-k*tau))`. It is rejected for the new
contract. A causal single-dose response is zero before its input starts;
infinite-support input cannot use (222) as though all input ended before tau.
Downstream: exact M2 uses the positive K exponent and causal propagation.
Oracle: scalar closed form plus an independently bounded sum of past causal
dose responses; do not test one resolvent wrapper against another.

**Q-02 — Asymptotic regimes.** F1 pp.34–37 (199)–(214), especially p.36
(208)–(210) and the opening statement on p.37. For a monoexponential bolus,
let x=k*tau=tau/MRT_y. Series division gives
`1/(1-exp(-x)) = 1/x + 1/2 + x/12 - x^3/720 + O(x^5)` as x tends to zero.
The leading MRT/tau approximation therefore needs tau much smaller than MRT,
not the reverse printed after (210). For large x the limit is 1; for x of
order one use the exact expression. Terminal dominance does not invalidate
the monoexponential exact formula at x of order one; a Taylor truncation has
its own small-x restriction. Downstream: no regime-switching approximation
is the M2 default. Oracle: independently evaluate scalar limits and a remainder
bound on any subsequently approved approximation range. A public approximation
API is **AUTHOR APPROVED DEFERRAL** (see Q-06).

**Q-03 — Fabs dimensions and identifiability.** F1 pp.41–44 (229)–(240),
especially p.44 (239)/(240); p.45 (243)/(244); F2 pp.35–36 (C32)–(C41).
With C selecting amount and normalized amount direction b, `CGb` has units
time; with concentration C it has time/volume. Neither is an absorbed fraction.
At steady state, mean stock divided by dose has a residence/period factor;
stock is not cumulative first-pass entry. Replacing C by a loss-rate row can
give a dimensionless integrated loss, but only for that specified loss boundary;
it is not general first-pass tissue bioavailability. Recirculating entry flows
can count the same material repeatedly, as (230)–(234) themselves acknowledge.

Approved-for-review V1 inference is conventional dose-normalized exposure
comparison with a justified common disposition/clearance and the same
observable. `Frel = (AUC_test/D_test)/(AUC_ref/D_ref)`; absolute F additionally
needs independently known `F_ref`, giving `Fabs = F_ref*Frel`. The IV label
alone does not prove that reference fraction for every chosen boundary.
An isolated AUC/dose identifies F/CL, not F and CL separately. Deriving CL
from that same unknown-F exposure and feeding it back is circular. Existing
known-F scaling in CL/Vss and mandatory external CLz in VCLz remain unchanged.
Downstream: M3 implements only the paired-exposure contract below; no matrix
Fabs from (240). General structural/regional Fabs and a separate known-CL
inference API are **AUTHOR APPROVED DEFERRAL**. Oracle:
independent one-compartment reference/test profiles with known disposition
and known input fractions, plus a pair of different F/CL combinations yielding
the same exposure to establish non-identifiability. No MLMA implementation.

**Q-04 — Four MRT objects and the volume identity.** F1 pp.25–28 (142)–(159),
pp.30–31 (171)–(182), p.67 S1.3.2; F2 p.8 (8)/(9), p.35 (C32)/(C33).
For fixed direction d and normalized temporal input q of integral one,
the following definitions are separate:

| Object | Definition / derivation | Interpretation |
|---|---|---|
| MRT_system | `1^T Gd/s = integral A_total(t) dt / D_effective` | Time actually spent in the declared amount subsystem; zero initial amount, no synthesis, complete elimination, same fixed direction |
| MRT_y | `integral t*y(t)dt / integral y(t)dt` | Time centroid of the observable after administration, relative to the stated origin |
| MRT_y,system | `H1/H0 = CG^2d/CGd` | Impulse observable centroid; for complete scalar convolution also `MRT_y - MRT_u` |
| MRT_u | `integral t*q(t)dt / integral q(t)dt` | Effective temporal input centroid; bolus 0, rectangle T/2, first-order input 1/ka |

The convolution derivation is `AUC=H0*Q0`,
`AUMC=H1*Q0+H0*Q1`, hence the additive centroid rule. It requires finite
moments, the same fixed direction at every input time and complete integration.
Independently varying channel shapes have channel/observable-dependent weights;
they are not described by the current direction u or one scalar MRT_u.
For elimination observation use the scalar row `ell^T=-1^T K`, not the matrix
`-K` abbreviated in F1 (147)/(159) and p.67. Then `ell^T Gd=s` and
`ell^T G^2d=1^T Gd`, establishing the systemic centroid for an impulse.

For concentration C, `CL=s/(CGd)` and `Vss=(1^T Gd)/(CGd)` give
`Vss^(C)(b)=CL^(C)(b)*MRT_system(b)` without requiring only central
elimination. Replacing MRT_system with H1/H0 additionally requires proportional
total elimination and observation (or a separately demonstrated restricted
identity). Peripheral elimination alone does not invalidate the former identity.
Downstream: distinct M1 names below, no relabeling of Vss_moments tuple position
4 or declarative MRT as true systemic MRT. Oracle: analytic diagonal and
two-state balance examples with non-central input/C, proportional-elimination
equality and a counterexample where observable and amount centroids differ.

**Q-04 extension — Regional transit and visit decomposition (required M1).**
F1 S1.4.2 pp.73–74 (359)–(364), pp.78–81 (382)–(397) establishes mathematical
objects independent of MLMA. For a disjoint exhaustive partition of the amount
states into regions i, define regional amount area `a_i=integral A_i,total`,
positive boundary-entry amount `E_i=integral r_i,in`, and total external input
amount D_eff. Then `MTTi=a_i/E_i` (mean time per visit),
`MRNi=E_i/D_eff` (mean number of visits),
`MRTi=a_i/D_eff=MTTi*MRNi`, and `MRT_system=sum_i MRTi`.
MRNi can exceed one through recirculation and is not a probability or Fabs.
The per-visit time MTTi is not the centroid AUMC_i/AUC_i of regional stock.

For the existing amount-based LTI convention and channel impulse d, let
`g=Gd`. If S indexes region i and T its complement, integrate (383)/(384):
`J_i=d_S+K[S,T]g_T`, `E_i=1_S^T J_i`, `a_i=1_S^T g_S`.
Block balance gives `K[S,S]g_S+J_i=0`, so
`MTTi=1_S^T(-K[S,S]^-1)(J_i/E_i)` when E_i>0, recovering (385)–(389).
This counts only boundary crossings into the region; internal transfers within
S must not be counted as new regional visits. Regional true exit includes
elimination and outward transfer, with integrated amount
`-1_S^T K[S,S]g_S=E_i`. The external bolus is an entry atom at 0; use zero
predose state and count d in J_i, rather than assume the post-bolus state is
zero in (386). Arbitrary pre-existing amount is not an unrecorded source.
For one state, MTTi is `1/(-K_ii)` when visited, as in (390)/(391).

The general integral decomposition is broader than LTI, but V1 implements its
exact structural LTI form: nonnegative conserved amounts, finite external input,
stable K, no synthesis/traps and positive true flow rates. Fixed temporal shape
and amount scale cancel as shown in (387)/(388); entry distribution and input
direction can still change a multi-state region's MTT. Endogenous synthesis or
nonlinear regional inference requires an additional source/balance contract,
not a silent extension of B/j/u. The author-required MTT/MRN capabilities are
included, not deferred with optional sampled regional instrumentation.

The circulation-specific expressions on pp.75–78 (365)–(381) are supporting
reductions, not a second algorithm or a new network representation. Their
branch/arterial-pass assumptions must be explicit before use as an oracle:
(367) reverses the inlet/outlet ratio relative to its following positive-loss
balance; (380)'s first-hit probability is not generally the expected visit count
if repeated visits occur within a pass. The general K/block-flow calculation
avoids relying on those unqualified reductions. No first-pass F inference is
deduced from MRN, and no MLMA tracking machinery is needed.

Independent M1 oracle: for two communicating states with total exit rates
`r1=a+e1`, `r2=b+e2`, transfer probabilities `p=a/r1`, `q=b/r2`, external
entry into state 1 and pq<1, the embedded jump-chain series gives
`MRN1=1/(1-pq)`, `MRN2=p/(1-pq)`, `MTT1=1/r1`, `MTT2=1/r2`.
Compare regional residence to these independently derived visit/holding-time
products and to independently integrated amount/positive boundary flows.
Also test a nonvisited region, changing input direction, a multi-state region,
and merging the full system into one region (MRN=1, MTT=MRT_system). Merely
checking that the helper's own products sum to its own MRT is insufficient.

**Q-05 — Phase and extrema.** F1 pp.38–41 (215), (219)–(228). V1 R(t) is
the ratio at the same phase of two aligned cycles. `max(y_ss)/max(y_sd)`
allows different maximizing times and is not `max(R(t))` or R evaluated at
either peak in general; likewise for minima. The pre-dose trough is specifically
tau-minus, not an assertion that this is the global cycle minimum. For bolus,
0-plus and tau-minus are distinct one-sided observations. With no observable
first-dose signal at a selected phase the ratio is undefined, even when the
steady-state signal is positive. Downstream: explicit phase/side arguments,
ValueError for zero denominator; no peak/trough aliases. Oracle: analytic
two-exponential or absorption profiles with different peak phases, independently
located extrema and direct ratios. Public extrema search APIs are
**AUTHOR APPROVED DEFERRAL**; phase/trough evaluation remains
in V1, while extrema comparisons are validation/diagnostic objects only.

**Q-06 — Limits of MRT approximations.** F1 pp.34–37 (199)–(214), and
pp.51–53 (279)–(289). For an impulse with h(0)>0,
`integral_0^tau h = h(0)*tau + h'(0)*tau^2/2 + ...`, so
`Rbar ~ H0/(h(0)*tau)`, not generally `(H1/H0)/tau` or MRT_system/tau.
If h(0)=0 (possible for Lymph input and central observation), even that leading
form changes order. For example, the analytic positive response
`h(t)=exp(-t)+exp(-2*t)` has `H0/h(0)=3/4` and `H1/H0=5/6` in the
chosen time unit. It disproves a universal observable-MRT coefficient without
any simulation. Fast administration, Vc approximately Vss, matching observation
and elimination, and modal-area dominance are extra assumptions, not consequences
of a long terminal half-life. In F1 (280)–(283), beta_z tending to one requires
the terminal area to dominate the other areas; the printed reversed inequality
in (283) cannot be adopted. Nonnegative modal-weight bounds also require
nonnegative residues, which a positive compartmental realization alone does not
guarantee for every input/output transfer.

Downstream: exact structural and explicitly sampled R only; public MRT/terminal
accumulation shortcuts are **AUTHOR APPROVED DEFERRAL**.
Oracle: the analytic counterexample, h(0)=0 case, and independent full-response
integration against any later justified approximation/error estimate. No universal
range or error tolerance is inferred from MRT alone.

**Q-07 — Infusion examples.** F1 p.47 (251)–(255), p.50 (270)–(274),
pp.51–52 (279)–(284), pp.67–68 S1.3.2/S1.3.3, especially (353)/(354).
For a single rate k, dose D, volume V and constant infusion of duration T>0,
integration of the input gives
`c(t)=D/(V*k*T)*(1-exp(-k*t))` for 0<=t<=T and
`c(t)=D/(V*k*T)*(1-exp(-k*T))*exp(-k*(t-T))` thereafter.
Thus `AUC_inf=D/(V*k)`, `MRT_y=1/k+T/2`; the input mean is T/2,
not the inverted intermediate fraction printed in (270). Convolution with a
normalized first-order input adds 1/ka; rectangle into that depot has input
mean T/2+1/ka, provided the subsystem excludes the depot.

For 0<T<=tau, integrating this single-dose response yields
`Rbar = 1/[1-F_inf*exp(-k*(tau-T))]`,
`F_inf=(1-exp(-k*T))/(k*T)`. The end-infusion coefficient is
`D/(V*k*T)`, not the actual c(0)=0. The geometric factor for fixed-phase R
after infusion is a different object. The page-68 examples use
`k=ln(2)/(8 hours)`, `tau=12 hours`, `T=2 or 4 hours`. Retain these as
source parameters only. Its printed numerical comparisons/percentages are not
accepted expected values: in particular Rbar must increase with T at fixed
k and tau because the mean surviving fraction increases; the listed Rbar values
decrease. No replacement decimal result was calculated or frozen in M0.

Disposition: **ANALYTIC CONTRACT PROPOSED / NUMERICAL VALIDATION OPEN IN M1/M2**.
Later independent piecewise quadrature and an independently integrated linear
ODE with explicit stop times must agree with the analytic expressions before
any infusion example becomes a test oracle. Validate dose balance, T->0,
T=tau, and absorption/disposition rate coincidence by a continuous limit;
the resonant response is proportional to `t*exp(-k*t)`, not growing `t*exp(k*t)`
as the second branch of (255) prints. This is a required future test gate,
not a runtime test silently waived by M0. Overlapping infusions T>tau and
rectangle-into-depot accumulation are proposed deferrals below.

#### M0.D — Exact proposed API and return contracts

These are proposed signatures frozen for M0 author review, not current saved
Python signatures. Optional type annotations may express the stated domain;
parameter names, positional/keyword boundaries, defaults and return contracts
below are normative once approved. Internal helpers stay in the two owned
modules. No production `mrt.py`, `acc.py` or `accumulation.py` is proposed.

**API-C (M0C): existing general functions in ltimetrics.py.** The eight
signatures below add only the explicit-C selection boundary described in M0.B.
Do not add a C argument to specialized mammillary formulas or to sampled
profiles that already represent a measured observable.

```python
AUC_AUMC_impulse_matrix(K, B, V1=None, *, C=None, central_idx=None,
                       u=None, j=1, eps=1e-12)
Vss_general_matrix(K, B, V1=None, *, C=None, central_idx=None,
                   u=None, j=1, eps=1e-12)
Vss_channel_matrix(K, B, V1=None, j=1, *, C=None, central_idx=None,
                   eps=1e-12)
Vz_no_flipflop_matrix(K, Vc=None, *, C=None, central_idx=None,
                     eps=1e-12, imag_tol=1e-10, require_real_terminal=True)
Vz_flipflop_matrix(K_ext, Vc=None, *, C=None, central_idx=None,
                  depot_idx=None, eps=1e-12, rcond=1e-12, check_structure=True)
CL_general_matrix(K, B, V1=None, *, C=None, central_idx=None,
                  u=None, j=1, eps=1e-12)
CLz_general_matrix(K, V1=None, *, C=None, central_idx=None, ka=None,
                   B=None, u=None, j=1, eps=1e-12, imag_tol=1e-10,
                   check_convention=True, require_real_terminal=True,
                   rate_unit=None)
clearances_general_matrix(K, B, V1=None, *, C=None, central_idx=None,
                          u=None, j=1, ka=None, eps=1e-12, imag_tol=1e-10,
                          check_convention=True, require_real_terminal=True,
                          rate_unit=None)
```

Returns remain two floats `(AUC, AUMC)`, scalar floats for volumes/clearances,
and `(CL, CLz)` for the pair. New C changes the denominator/projection, not
the quantity counted in the numerator. Intrinsic terminal ratios are
`sum(v)/Cv` and `ell^T v/Cv`; forced core ratios use
`w=-(K+ka*I)^-1 d`, `sum(w)/Cw`,
`CLz=(s+ka*sum(w))/Cw=ell^T w/Cw` where the admissible nonresonant
forced balance holds. Do not replace the forced expression by ka*Vz.
The existing flip-flop helper obtains its direction from depot coupling in K_ext.

Internal boundary: `_resolve_scalar_observable(n, volume, central_idx, C,
*, volume_name)` returns the single numeric row; it is not exported. Preserve
the existing numerical central route and `_u_direction`. M0C requires no new
export: its functions are already public at their existing import locations.

**API-M (M1): minimum MRT surface.** Matrix functions live in ltimetrics.py;
the sampled function lives in moments.py.

```python
MRT_system_matrix(K, B, *, u=None, j=1, eps=1e-12)
MRT_observable_matrix(K, B, V1=None, *, C=None, central_idx=None,
                      u=None, j=1, eps=1e-12)
MRT_partition_matrix(K, B, regions, *, u=None, j=1, eps=1e-12)
MRT_moments(t, c, *, method="luld", tail=True, tail_method="fraction",
            tail_fraction=0.75, tail_fraction_grid=None, min_tail_points=3,
            max_auc_extrap_fraction=None, max_aumc_extrap_fraction=None,
            input_mrt=None, assume_lti=False, return_info=False)
```

The matrix returns are respectively `sum(Gd)/s` and `H1/H0`, numeric times
in K's time coordinate. MRT_observable_matrix is explicitly an impulse
observable centroid, equal to MRT_y,system; it does not add an input delay.
Concentration, amount or loss-rate numerical C may be used for this time ratio
if the chosen scalar signal is nonnegative and has positive finite exposure.

MRT_partition_matrix computes MTTi, MRNi and MRTi together from the Q-04
regional balance; it is a public M1 capability mandated by the author's scope
clarification. `regions` is an ordered sequence of nonempty sequences of
one-based state indices, disjoint and covering every state of the supplied K
exactly once. Reject duplicates, missing states, booleans/noninteger indices
and out-of-range indices. A caller analyzes a subsystem by supplying its
explicit K/B, not by silently dropping amount states from the partition.
No C is accepted: these are amount/boundary metrics, not observable centroids.

Return a dictionary with keys `regions` (tuple of index tuples), `mtt`, `mrn`,
`mrt`, `entry_amount`, `amount_area`, `visited` (one-dimensional arrays in
region order), and `mrt_system` (scalar). MTT/MRT arrays and mrt_system are
numeric times in K's time coordinate; MRN is dimensionless; entry_amount and
amount_area retain the d impulse scale and its time integral. `mrt_system`
is sum(g)/s, while each regional `mrt` is computed as a_i/s, not by
multiplying an undefined MTT. For a structurally unvisited region E_i=a_i=0,
return mrn=0, mrt=0, mtt=NaN and visited=False. Do not assign zero per-visit
time or force division by eps. Determine unvisited regions from the positive
K/d connectivity, not by rounding a small physically reachable entry to zero;
a reachable region with numerically nonpositive entry is a conditioning/error
case. Report no probability/Fabs interpretation for mrn>1.

One internal helper in ltimetrics.py may share the block algebra:
`_region_residence_balance(K, d, g, region, *, eps)` returns
`(entry_vector, entry_amount, amount_area)` for a validated region; it is not
exported. There are no separate MTT/MRN formula forks or new production modules.

MRT_moments returns the observed ratio when input_mrt is None, and the
observable ratio minus the supplied input centroid otherwise. The corrected
result is named MRT_y,system, never automatically MRT_system. With
`return_info=True` return `(value, info)` including uncorrected/corrected/input
centroids, method, actual integration start/end, tail policy and diagnostics,
units and the asserted LTI assumption. Input correction requires
`assume_lti=True`, a complete origin at t=0 and an infinite-horizon estimate
(`tail=True`); reject correction of a finite/truncated window. No dose/route
label infers input_mrt. A nonpositive corrected centroid is an error.

Numeric sampled times are in a declared common coordinate; quantity inputs use
the existing moments unit convention (including documented hour and mg/L
defaults when only one profile array carries units). A quantity input_mrt must
convert to that time unit; a numeric value uses the profile's time coordinate.
Reject a dimensional correction against an entirely unitless profile. AUC/AUMC
share the same selected tail and filtered data; no two independent tail fits.
New MRT does not expose iv_bolus filtering: it integrates the supplied samples.
For t_first>0, report a truncated-start centroid even if a right tail is added;
do not imply an integral from zero. Time origin is never silently shifted.
New PK profiles must be finite, nonnegative and strictly time ordered with at
least two samples. These stricter new-API checks do not change legacy helpers.

`method="trapezoid"` is supported only with `tail=False`: AUC trapezoids use c,
AUMC trapezoids use t*c, exactly the existing declarative dynamic method.
This differs from integrating t times a linearly interpolated c exactly.
`method="luld"` preserves the existing linear-up/log-down moments and supports
fraction/adaptive tails. Adaptive quality and extrapolation fractions are
diagnostics, not structural truth or guaranteed PKNCA agreement.

Keep CL_moments, Vss_moments and VCLz_moments signatures/tuple orders intact.
Vss_moments position 4 remains its legacy observable centroid minus t_inf/2,
including existing finite-window and origin-filter behavior. Explain that
interpretation in its documentation; do not relabel stored study outputs or
silently recompute the tuple by applying the stricter new MRT validation.
Any extraction of shared internals must preserve the legacy numerical path.

Internal helpers proposed in the existing modules:

```python
# ltimetrics.py: temporal mean only; u remains the channel direction
_input_mean(input_kind, *, t_inf=0.0, ka=None)
# moments.py: values plus one shared diagnostics record
_profile_moment_pair(t, c, *, method, tail, tail_method, tail_fraction,
                     tail_fraction_grid, min_tail_points,
                     max_auc_extrap_fraction, max_aumc_extrap_fraction)
_legacy_dynamic_moments(t, c, dose)
```

_input_mean returns 0, T/2 or 1/ka for the three approved shapes below.
_profile_moment_pair returns `(AUC, AUMC, info)` using existing integration
and tail primitives. _legacy_dynamic_moments returns `(CL, MRT, Vss)` from
the exact finite trapezoids of the current dynamic adapter, with its established
validation behavior. It is a compatibility helper, not a new systemic inference
API. A dedicated public sampled amount-residence or sampled-input function is
not necessary for V1; their proposed deferral is recorded in M0.G.

For the new MRT/R infinite-horizon APIs, require a positive final sample and
an admissible declining fit with at least min_tail_points (minimum three).
Reject a missing/invalid tail instead of inheriting `_exp_tail`'s legacy silent
zero-tail fallback. This also prevents extending a tail from the last positive
sample while counting later zero-valued intervals again. Legacy moment/CL/Vss
handling of short suffixes, nonpositive samples and origin filtering is preserved;
do not route it through stricter checks as a side effect of extracting helpers.

**API-R (M2): separate accumulation objects.**

```python
# ltimetrics.py
Rbar_matrix(K, B, V1=None, *, tau, C=None, central_idx=None,
            input_kind="bolus", t_inf=0.0, ka=None,
            u=None, j=1, eps=1e-12)
R_matrix(K, B, V1=None, *, tau, phase, C=None, central_idx=None,
         input_kind="bolus", t_inf=0.0, ka=None, side="right",
         u=None, j=1, eps=1e-12)
# moments.py
Rbar_moments(t, c, tau, *, mode="single_dose", t_ss=None, c_ss=None,
             method="luld", tail=True, tail_method="fraction",
             tail_fraction=0.75, tail_fraction_grid=None, min_tail_points=3,
             max_auc_extrap_fraction=None, max_aumc_extrap_fraction=None,
             assume_lti=False, steady_state=False, return_info=False)
R_from_profiles(t, c, t_ss, c_ss, tau, phase, *, method="luld",
                side="right", steady_state=False, return_info=False)
```

All return dimensionless floats; profile functions return `(value, info)` when
requested. The matrix parameters tau, phase, t_inf and ka are finite numerical
values in the supplied K time coordinate; reject quantity-valued temporal
parameters in these new low-level functions rather than strip mismatched units.
This leaves existing CLz/detection unit conversion unchanged. Sampled functions
accept compatible quantities, convert both profiles to the same time/output
units, and reject partial/mismatched units across a pair. Numeric tau/phase
uses that common time coordinate. Source units and actual windows enter info.

Rbar_matrix is `AUC_single(0,infinity)/AUC_single(0,tau)` for one normalized
administration repeated every tau. R_matrix is `y_ss(phase)/y_single(phase)`.
The scientific definitions accept a general nonnegative scalar observable;
the C/central selection rules are API-C, with a stated output interpretation.
No implicit finite number of doses stands in for steady state.

The approved-for-review temporal shapes share one fixed d and unit total input:

| input_kind | Shape q(t) and allowed parameters | M1 input mean / M2 handling |
|---|---|---|
| bolus | delta at zero; t_inf=0 and ka=None | 0; geometric-series solution |
| infusion | 1/T on [0,T]; 0<T<=tau for accumulation; ka=None | T/2; causal piecewise forcing, including T=tau |
| first_order | ka*exp(-ka*t) for t>=0; ka>0, t_inf=0 | 1/ka; retain infinite input support, using an auxiliary filter/augmented linear calculation internally |

For MRT_input alone, an infusion duration need not be bounded by tau, since
there is no dosing period in that calculation. The first-order filter is a
mathematical input representation, not a new model, MLMA component or addition
to the amount counted in the PK subsystem. Incompatible extra shape parameters
raise ValueError. Arbitrary trajectories, independent multichannel time shapes,
overlapping rectangles T>tau and rectangle-into-depot accumulation are not V1
matrix API options (M0.G). Known F scales input amplitude and cancels in an
accumulation ratio; accumulation does not estimate it.

For bolus, phase=0 with side=right means 0-plus; phase=tau with side=left means
tau-minus. Reject other endpoint/side combinations, phase outside [0,tau],
tau<=0 and a zero denominator. Within the open cycle the approved responses
are continuous; either side has the same value. Do not wrap tau to zero or
infer a peak from the word trough. R_from_profiles uses the same conventions;
its caller must supply correctly aligned post-dose/start and pre-dose/end data,
with no unresolved interior jumps. No automatic baseline subtraction.

Rbar_moments has two deliberately different provenance modes:

- `single_dose`: require assume_lti=True, t starting at zero, coverage through
  tau, method=luld, tail=True and no second profile. Integrate the complete
  supplied single-dose profile plus an admissible right-tail estimate for the
  numerator; integrate only [0,tau] without a tail for the denominator.
  Insufficient coverage/failed tail blocks estimation; no silent finite-AUC
  substitute. The asserted assumption includes repeatability of dose, direction
  and temporal shape. This path predicts steady state through superposition.
- `observed_cycles`: require both t_ss/c_ss, steady_state=True and tail=False.
  Both aligned profiles must cover [0,tau]; integrate precisely that interval
  with the same selected method. No LTI assumption is needed for this descriptive
  ratio, but steady state and matched administration are caller assertions,
  not diagnosed from one cycle. Do not infer an infinite single-dose AUC.

R_from_profiles likewise requires steady_state=True and matched cycle coverage.
Its result is a descriptive phase ratio, not a prediction from a single sampled
dose. Info identifies mode, selected phase/side, numerator/denominator, methods,
coverage, tail diagnostics where applicable, units and asserted assumptions.

Interval/evaluation helpers are internal, not another public family:

```python
# moments.py
_moment_interval(t, c, a, b, *, moment_order=0, method="luld")
_profile_at_phase(t, c, phase, *, method="luld")
# ltimetrics.py (numeric, already validated subsystem/direction/observation)
_single_dose_response(K, d, C, t, *, input_kind, t_inf, ka)
_periodic_response(K, d, C, tau, phase, *, input_kind, t_inf, ka, side)
_first_dose_auc(K, d, C, tau, *, input_kind, t_inf, ka)
```

At off-grid boundaries use the enclosing segment's interpolation: linear for
trapezoid; exponential interpolation on a positive falling LULD segment, linear
otherwise. Then integrate the clipped segment with that same rule. No nearest
sample rounding, discarded partial interval, left extrapolation or invented
post-coverage data. The pair/interval/phase functions must use this same policy.
Trapezoidal AUMC retains the legacy endpoint rule stated under API-M.
Matrix helpers use stable solves/exponentials or equivalent augmented algebra;
rate coincidence must use a continuous limit, not divide by a vanishing
eigenvalue difference. No public eigen-decomposition or peak-search helper.

**API-F (M3): identifiable comparison using already established exposures.**
Both functions live in moments.py, the owner of NCA/semi-NCA estimators. They
consume scalar AUCs rather than hiding a second profile/tail selection API.
Matrix-derived AUCs can be supplied with their actual administered dose scale;
an impulse-normalized AUC cannot silently be paired with an unrelated dose.

```python
Frel_from_auc(auc_test, dose_test, auc_reference, dose_reference, *,
              same_disposition=False, return_info=False)
Fabs_from_auc(auc_test, dose_test, auc_reference, dose_reference, *,
              reference_fraction, same_disposition=False, return_info=False)
```

Require same_disposition=True as an explicit assertion of the common-clearance,
same-observable, comparable full-exposure contract. The function cannot prove
those scientific assumptions from four scalars. Both AUCs must be complete
single-dose exposures or appropriately matched per-dose stationary-cycle
exposures; partial-window ratios are relative exposure, not claimed Frel/Fabs.
Allow zero test exposure, require positive finite reference exposure and doses,
and reject negative/nonfinite/incompatible-unit inputs. Either all four inputs
are numeric in coherent coordinates or all carry compatible quantity units;
convert before division. Return a dimensionless float (or value/info pair).
Frel may exceed one. Independently known reference_fraction is required and
must be in (0,1]; it is not inferred from an IV label. Fabs outside [0,1]
raises ValueError with the computed ratio, since the assumptions/data do not
identify a physical fraction under this contract; never clamp it. Frel remains
available for reporting the exposure comparison. Info states the reference
fraction, normalized exposures, units and unverified scientific assertions.

**Public exports:** add the ten new public functions in API-M/API-R/API-F to
`core.metrics` and `core.api` during their respective authorized phases. Keep
every existing import location working; do not opportunistically reexport all
older helpers. API-C requires no facade edit in M0C. All underscore functions
above are internal. Tail fits, confidence flags, extrapolated fractions, input
centroids and phase/extrema comparisons are diagnostics, not new public
estimator functions. General structural Fabs, state metrics, new terminal
estimator exports and approximation APIs remain deferred under M0.G.

#### M0.E — Declarative migration and protected regression evidence

Scientific definitions stay in core.metrics. The adapter binds model matrices,
observable/input selections, profile rows, dose units and provenance; it must
not retain or add an independent MRT, R or F formula. Preserve existing dataset
column names and established dose/binding validation. No .experimentspec source
is rewritten to accommodate these changes.

| Current declarative path | Estimand/method/horizon to preserve | Proposed M1 migration |
|---|---|---|
| `mrt_matrix`, source=model | Central Cp impulse H1/H0, selected input channel, infinite structural horizon, positive-value checks | Delegate to MRT_observable_matrix using the same reconstructed K/B, central volume/index and j; retain the name and central-only observable restriction |
| Dynamic `mrt_moments` | Trapezoids of c and t*c on the actual available window, no tail and no input correction; explicit dose validation although the ratio cancels dose | Delegate to _legacy_dynamic_moments; keep the old validation, output, units and group handling; add provenance identifying finite observable centroid |
| Non-dynamic `mrt_moments` | Kind recognized but no executing branch in _moment_metric_value | Preserve the explicit unsupported error; do not silently enable it with different LULD/infinite-horizon semantics |
| Dynamic CL/Vss moment paths sharing _profile_auc_aumc | Dose/AUC and Dose*AUMC/AUC^2 using the same finite trapezoids, including amount-observation examples | Move those compatibility calculations to _legacy_dynamic_moments; do not substitute CL_moments/Vss_moments defaults or call them systemic volume/clearance without the required dimensions |
| Existing non-dynamic CL/Vss and paired VCLz | Current delegated LULD tail=False, known F, t_inf/origin policy and mandatory CLz dependencies | Preserve existing delegation, tuple selection, dose/route restrictions and error behavior |

Add metadata where a metric artifact is already constructed: estimand,
integration method, actual horizon, input correction (none for the legacy MRT
names), observable/input identity and compatibility-path identity. Preserve
existing metadata keys and values. Do not rename the legacy declarative kinds,
change the time origin or introduce automatic deprecation warnings in V1.
Delegation assertions alone are not the scientific oracle: use independently
calculated expected matrices/areas in addition to call-binding checks.

New declarative MRT_system/R/F kinds and general-C model binding are
**AUTHOR APPROVED DEFERRAL**. V1 would expose the new science
through Python and preserve/delegate the existing DSL surface. This is an
explicit bounded proposal, not a claim that the DSL exposes every new API.
No parser/validator/lowering file change is needed for the proposed scope.
If the author requires those new DSL capabilities for V1, M0 must be revised
with their schema/unit/reference contracts before the affected phase starts;
M4 cannot invent that migration retrospectively.

VdStudy preservation is binding, independent of proposed API approval:

- Keep its model/state order, free-drug central observables, doses, routes,
  matrices, cohorts, datasets, figures and article results unchanged. The results
  readme describes manual consolidated copies, not regenerable scratch outputs.
- In the lymphatic study, simulation input direction equals metric input
  direction Lymph while the observation remains central free D_c. Bcore remains
  model-central; the notebook's local Bcore_lymph_input/B_override is intentional.
  A0 administers that bolus with zero continuous input; dose-event metadata
  must not administer it again.
- The notebook's _standard_vss_nca_formula_from_matrix is an observable-moment
  formula; _vss_all_amount_exact_from_matrix is the amount/observation ratio.
  _vss_all_amount_sampled_with_tail uses states and structural tail information,
  so is not purely observational NCA. All are useful characterization evidence,
  but must not be their own acceptance oracle for the proposed public functions.
- Future M0C/M1 tests should construct the same saved model/direction/central C
  read-only and compare old central calls with explicit equivalent C. Separate
  small analytic fixtures supply independent expected results. Record hashes
  of protected source/result artifacts before/after any later regression run.
  Do not refit or change the study to make an arbitrary-C API pass.
- M4's reproducible examples should be small isolated tests/examples, with static
  VdStudy source/hash preservation. No accepted VdStudy notebook needs execution
  or output overwriting for the proposed V1 gate. A request for full reruns
  requires a separately approved isolated output plan under the canonical wrapper.

#### M0.F — Traceability matrix and independent acceptance design

The following three joined tables form one traceability matrix: the same T-ID
joins definition, delivery and evidence fields. Signature references mean the
exact complete declarations in M0.D, not names still to be invented. Scientific
assumptions in M0.B apply unless a row explicitly describes a finite descriptive
or compatibility calculation. A deferred row has no approved public signature.

| ID / metric or object | Definition | Scientific assumptions | Units / dimensions | Matrix or sampled formulation |
|---|---|---|---|---|
| T01 direction / scalar C | Fixed spatial direction and one observation | B/j/u preserved; C admissibility in M0.B | d carries effective impulse scale; C output/amount | d=B*uhat, s=sum(d), b=d/s; y=C*A |
| T02 impulse moments | Areas H0 and H1 of observable response | Stable K, zero predose, causal channel impulse | output*time; output*time^2 | H0=CGd; H1=CG^2d |
| T03 structural Vss / CL | Mean amount/observation and dose/exposure | Same conserved subsystem, d and concentration C | volume; volume/time | Vss=sum(Gd)/CGd; CL=s/CGd |
| T04 terminal Vz / CLz | Terminal subsystem amount/elimination per observation | Simple observable mode; forced core excludes depot; no universal ordering | volume; volume/time | sum(v)/Cv, ell*v/Cv; forced w balance in API-C |
| T05 MRT_system | Integral amount per effective administered amount | Full elimination, fixed input direction, no synthesis/trap | time | sum(Gd)/s |
| T06 MRT_y,system | Impulse observable centroid | Positive exposure; same C/d; not necessarily elimination observation | time | CG^2d/CGd |
| T07 sampled MRT_y / corrected MRT_y,system | Signal time centroid; optional input-centroid subtraction | Actual window reported; full fixed-direction LTI convolution required for correction | time | AUMC/AUC; minus input_mrt only when admissible |
| T08 MRT_u | Temporal input centroid | Normalized q, fixed direction; three selected shapes | time | integral(t*q)/integral(q); 0, T/2, 1/ka |
| T09 interval moments / phase evaluation | Integral or signal at covered endpoints | No missing-interval extrapolation; same interpolant as chosen method | output*time^(m+1); output | Clip segments and integrate/evaluate under API-R rules |
| T10 exact Rbar | Stationary-cycle area / first-cycle area | Stable LTI, repeated identical administration; complete q | dimensionless | H0/AUC_single(0,tau) for normalized q |
| T11 exact R(phase) | Same-phase stationary / first-dose response | Same q,d,C, origin and side; positive denominator | dimensionless | Periodic causal response / single-dose response |
| T12 sampled Rbar | Predicted full/first-window exposure or directly observed cycle ratio | Explicit single-dose LTI or observed-steady-state assertion | dimensionless | Shared integration on [0,tau]; only prediction uses an infinite tail |
| T13 sampled R(phase) | Direct ratio of two aligned sampled profiles | Steady-state assertion; sufficient coverage; valid side | dimensionless | Same-phase interpolation ratio, never ratio of extrema |
| T14 conventional Frel / Fabs | Dose-normalized exposure comparison / known-reference absolute fraction | Same observable and disposition, complete matched exposure, independent F_ref for Fabs | dimensionless | (AUC_test/D_test)/(AUC_ref/D_ref); multiply by F_ref |
| T15 legacy declarative MRT / CL / Vss | Existing finite or impulse estimands, explicitly labeled | Preserve current validation and declared dimensions, including amount observations | Current declared units; do not infer physical volume from names | Central matrix H1/H0; dynamic trapezoids and dose formulas |
| T16 tails / terminal diagnostics | Fit, extrapolation burden and uncertainty description | Positive declining terminal data; estimator-specific assumptions | rate, output intercept, dimensionless fit/burden indicators | Shared fit and analytic exponential tail; existing VCLz diagnostic path |
| T17 unselected candidates | Optional amount/input estimators, state metrics, structural F and approximation APIs | Scope/identifiability not established as necessary V1 public surface | Depends on object; no blanket F or volume label | Deferred; no implicit production formula |
| T18 MTTi / MRNi / MRTi | Time per visit; number of visits; regional amount-residence contribution | Conserved positive LTI partition; true boundary entries/exits; no synthesis/traps | time; dimensionless; time | J_i=d_S+K_ST*g_T; E_i=sum(J_i); a_i=sum(g_S); MTTi=a_i/E_i, MRNi=E_i/s, MRTi=a_i/s |

| ID | Current function/helper | Proposed function/helper | Exact proposed signature | Public / internal / diagnostic / deferred | .experimentspec adapter/migration | Compatibility/deprecation implications |
|---|---|---|---|---|---|---|
| T01 | _u_direction; _C_central_conc_row; _sanitize_KBC | Preserve direction; _resolve_scalar_observable | API-C and its exact resolver declaration | Public C boundary; internal resolver | Existing central/input binding retained | No b redesign; deliberate central_idx default-token change; no deprecation |
| T02 | AUC_AUMC_impulse_matrix | Same function plus C | API-C first signature | Existing public, extended | Existing matrix consumers keep normalization | Preserve channel-impulse amplitudes and tuple |
| T03 | Vss_general_matrix, Vss_channel_matrix, CL_general_matrix | Same functions plus C | Three API-C signatures | Existing public, extended | Existing names remain delegated | No substitution of concentration MRT for amount MRT |
| T04 | Vz_no_flipflop_matrix, Vz_flipflop_matrix, CLz_general_matrix, clearances_general_matrix | Same functions plus C | Four terminal/pair API-C signatures | Existing public, extended | Existing central restriction retained | Preserve depots/forced balance, legacy units/errors; no Vz>=Vss enforcement for arbitrary C/d |
| T05 | Vss/CL ingredients; no dedicated public MRT | MRT_system_matrix | API-M first signature | New public | New DSL kind deferred (D6 approved) | New name; no old MRT renamed |
| T06 | AUC_AUMC_impulse_matrix; inline adapter ratio | MRT_observable_matrix | API-M second signature | New public | Existing mrt_matrix delegates here | Impulse observable semantics preserved |
| T07 | moment/auc/aumc; Vss_moments intermediate | MRT_moments; _profile_moment_pair | Exact API-M MRT_moments and pair-helper declarations | New public; internal pair | Dynamic MRT uses compatibility helper, not new defaults | Preserve legacy tuple/filtering; stricter new-API tail checks |
| T08 | Vss t_inf/2; VCLz depot-shape logic (different purpose) | _input_mean | Exact internal API-M declaration | Internal; reported input mean diagnostic | No inferred correction to old kinds | No reinterpretation of u or route label |
| T09 | _segment_moment_luld, _luld_segments; adapter trapezoids | _moment_interval, _profile_at_phase | Exact internal API-R declarations | Internal | Existing finite method preserved | No public auc_interval or altered moment default |
| T10 | No public Rbar | Rbar_matrix; _first_dose_auc | API-R matrix signature/helper | New public; internal integration | New DSL kind deferred (D6 approved) | No terminal approximation default |
| T11 | No public phase R | R_matrix; _single_dose_response; _periodic_response | Exact API-R declarations | New public; internal responses | New DSL kind deferred (D6 approved) | No peak/trough aliases |
| T12 | auc/tail ingredients only | Rbar_moments | Exact API-R sampled signature | New public | New DSL kind deferred (D6 approved) | Two explicit provenance modes, no implicit steady state |
| T13 | No public sampled R | R_from_profiles | Exact API-R sampled signature | New public | New DSL kind deferred (D6 approved) | Phase/side defined; no hidden extrapolation |
| T14 | Known F in CL/Vss; external CLz in VCLz | Frel_from_auc, Fabs_from_auc | Exact API-F declarations | New public | New DSL kinds deferred (D6 approved) | Existing known F unchanged; no matrix Fabs alias |
| T15 | _matrix_metric_value, _dynamic_moment_value, _profile_auc_aumc, _moment_metric_value | Core delegates; _legacy_dynamic_moments | API-M and exact compatibility-helper signature | Adapter internal / legacy public DSL | Per-path table M0.E; unsupported non-dynamic MRT stays unsupported | No silent finite-to-infinite or trapezoid-to-LULD migration |
| T16 | _exp_tail, _select_terminal_tail_adaptive, _estimate_lambdaz, VCLz_moments | Preserve existing diagnostics; new pair info | Existing signatures unchanged; API-M info contract | Internal / diagnostic; existing VCLz public | Existing VCLz delegation unchanged | No new lambda_z/half-life public export or fallback truth claim |
| T17 | Situation LT/NC proposals; local VdStudy helpers | None for deferred public candidates | None: not approved for implementation | Deferred, AUTHOR APPROVED DEFERRAL | No new DSL schema by implication | Existing capabilities remain available; none deleted |
| T18 | No current MTT/MRN API; resolvent ingredients exist | MRT_partition_matrix; _region_residence_balance | Exact API-M partition signature and block-helper declaration | Required new public mathematical capability; internal balance helper | Python V1; new declarative kinds remain D6 | No observable MRT relabeling; unvisited MTT explicitly undefined; MLMA machinery excluded |

Evidence codes below are future acceptance specifications, not run results.
Tolerances A–E and test selections V-C/V-M/V-R/V-F are defined immediately
after the table. Every implementation row also requires author-approved M0 and
authorization of its phase; those common blockers are not repeated per cell.

| ID | Tests | Independent acceptance oracle | Tolerance principle | VdStudy/example evidence | Scientific source locator | Paper relevance | Q disposition | Additional blockers |
|---|---|---|---|---|---|---|---|---|
| T01 | V-C shape/ambiguity, scaling, j/u | Hand-constructed one/two-state rows and effective-dose calculation | A | Lymph direction with central D_c | F2 p.8 (8)–(10) | Vd preservation; MRT/R input foundation | Q-04 | Wrong C width/depot projection; any b normalization change |
| T02 | V-C central/general moments | Scalar exponent integrals; independently integrated two-state response | A/B | Saved matrix helper comparison is secondary only | F1 pp.27–28 (150)–(157) | MRT/R foundation | Q-04 | Unstable K, zero exposure, lost impulse scale |
| T03 | V-C identity/counterexamples | Total-amount balance and independently derived analytic exposure | A/B | Lymph all-amount versus standard NCA helpers | F2 p.8 (9), p.35 (C33); F1 p.31 (181) | Vd/MRT | Q-04 resolved analytically | False central-elimination requirement or substituted observable MRT |
| T04 | V-terminal plus V-C | Analytic two-state eigenvector and forced mass balance; existing fixtures retained | A/E | Central/free versus forced Lymph core, depot excluded | F2 pp.9–11 (15)–(30), p.36 (C36)–(C41) | Vd continuity | Q-04; Q-07 for new input examples only | Unobservable/tied mode; forced resonance not certified by legacy least squares |
| T05 | V-M amount MRT and s scaling | Independent total-amount integral; elimination-flow centroid for bolus | A/B | Lymph amount helper as regression, not sole oracle | F1 p.26 (144)–(146), p.28 (159) | MRT paper core | Q-04 | Trap/synthesis/inconsistent conserved-amount coordinates |
| T06 | V-M observable/system separation | Analytic diagonal and two-state centroids, proportional loss observation | A/B | Different observable versus all-amount values retained | F1 pp.27–31 (150)–(182) | MRT paper core | Q-04 | H0 zero, unsupported physical signal |
| T07 | V-M finite/infinite, units, corrections | Analytic exponential/piecewise polynomial integrals and independent convolution | C/D/E | IV-origin tests and protected sampled study conventions | F1 p.26 (147), p.61 (330)–(332), p.67 | MRT/NCA paper foundation | Q-04; Q-07 future numerical gate | Invalid tail, truncated origin with correction, unknown input mean |
| T08 | V-M three input means | Direct integral of normalized temporal density | A/B | Existing infusion test formula; no new study values | F1 p.50 (270)/(271), p.67 | MRT paper | Q-04/07 | General multi-channel shape or unmodeled lag |
| T09 | V-R off-grid tau and phase | Hand-integrated linear/log-linear segments, independent fine quadrature | C | Saved time grids include irregular spacing | F1 p.61 (330)/(331); M0 derivation of clipped segments | Accumulation sampling | Q-05 | Insufficient coverage, duplicates or unresolved jumps |
| T10 | V-R scalar/multimode/input limits | Independent single-dose integral and periodic-cycle integration | A/B | Small fixtures, not altered Vd study outputs | F1 pp.32–33 (183)–(194), pp.50–52 (274)/(284) | Accumulation paper core | Q-01/02/06/07 | Invalid denominator, unsupported q, missing Q-07 numerical evidence |
| T11 | V-R series, side, phase variation | Bounded causal dose sum and analytic scalar factor; independent peak times | A/B | Lymph input can have zero phase-zero denominator | F1 pp.38–41 (215), (219)–(228) | Accumulation paper core | Q-01/05/06/07 | Phase zero signal; no extrema substitution |
| T12 | V-R predicted/observed modes | Analytic profile areas or independently measured cycle integrals | B/C/D | New synthetic profiles, accepted study inputs unchanged | F1 p.32 (183)/(184), p.68 S1.3.3 | Accumulation/NCA | Q-02/06/07 | Missing LTI/steady-state assertion; insufficient tail/coverage |
| T13 | V-R off-grid ratios and extrema differences | Direct analytic profile values at the same phase | C | Central observable with delayed Lymph response | F1 pp.38–41 (215)/(219) | Accumulation interpretation | Q-05 | Unknown phase side/alignment, zero denominator |
| T14 | V-F identifiability/unit/dose cases | Independently parameterized common-CL exposure examples; F/CL confounding pair | A/C/D according to AUC source | Existing F-scaled CL and VCLz tests remain regressions | F1 pp.41–45 (229)–(244) | Supporting conventional NCA; not MLMA | Q-03; Q-04 assumptions | Unknown reference fraction/disposition or partial exposure |
| T15 | V-adapter legacy paths and delegation | Hand-calculated finite trapezoids; analytic impulse reference, plus binding spies | A/C | Existing model/route metadata retained | F1 (147)/(157); current adapter is historical software authority | Reproducible MRT/DSL semantics | Q-04 | Renaming estimand, changing horizon, silently enabling unsupported path |
| T16 | V-profile and tail cases in V-M/V-R | Independent log-linear least squares and analytic tail integral | D/E | Existing tail/VCLz diagnostics; no R execution evidence | F1 pp.61–67 (330)–(352); F2 Appendix C | Reliable sampled interpretation | Q-04/07 | Confidence used as proof; silent zero-tail fallback in new infinite APIs |
| T17 | Static exclusion/export checks in M4 | Author scope decision, not an invented test value | Not applicable to deferred implementation | Keep local research helpers local | Situation LT-06–11, NC-05/07/10/12/16/19; F1/F2 locators above | Future work only | Q-02/03/05/06 plus M0.G | D1–D7 deferrals author approved; no implementation coverage claimed |
| T18 | V-M singleton, cyclic visits, multi-state regions, partition errors, unvisited/input scaling | Embedded jump-chain geometric series and holding times; independently integrated positive boundary flows/amounts | A/B | Lymph versus central d and read-only amount-state partitions; no new article outputs | F1 S1.4.2 pp.73–74 (359)–(364), pp.78–81 (382)–(397) | MRT paper: local transit versus recirculation | Q-04 extended; mathematical scope explicitly required by author | Nonconserved state basis, incomplete/overlapping partition, traps, unmodeled source or unknown true flows |

**Tolerance and oracle principles (preconditions for future test writing):**

- **A — exact matrix algebra:** analytic scalar, diagonal and hand-derived
  two-state cases first. For well-conditioned double-precision fixtures use a
  relative budget of 1e-10 and an absolute budget of 1e-12 times the stated
  output-unit scale; check solve residuals/conditioning separately. Scale-aware
  budgets must be justified before running harder cases. eps is a denominator
  guard in input coordinates, not a license to accept a scientific discrepancy.
  Legacy equivalent-C comparisons retain any tighter existing justified bounds.
- **B — independent numerical integration:** use piecewise quadrature of a
  separately derived response, and where required an independent ODE solver
  with explicit input discontinuities. Bound quadrature and finite-horizon tail
  errors and demonstrate convergence under tighter solver/grid settings. Their
  combined error budget determines comparison tolerance; a single solver run
  or another wrapper over the same matrix helper is not an oracle. No bitwise
  comparison across algorithms and no unvalidated PDF decimals.
- **C — sampled trapezoidal/LULD integration:** first test known linear and
  exponential segments against analytic antiderivatives, including off-grid
  boundaries. Preserve the separate t*c trapezoid rule for legacy dynamic AUMC.
  For smooth multiexponential profiles use grid refinement and a declared
  discretization-error budget, separate from floating-point error; no arbitrary
  broadening to match sparse-grid structural truth. Test missing-window failures.
- **D — tail extrapolation:** test exact monoexponential tails with
  `AUC_tail=c_last/lambda` and
  `AUMC_tail=c_last*(t_last/lambda+1/lambda^2)`, independent of the production
  helper. Separate quadrature, truncated-horizon, fit-selection and extrapolation
  burden errors on multimodal/noisy profiles. Explicit acceptance limits and
  diagnostic expectations precede a run; large AUMC tail uncertainty cannot be
  concealed by agreement in AUC or by a larger all-purpose tolerance.
- **E — terminal slope:** independently derive log-linear regression on a
  selected window; exact noiseless slopes use floating-point budgets, noisy
  examples use stated perturbation/fit uncertainty and window sensitivity.
  Identifiability, mode ties, flip-flop classification and fallback provenance
  are separate assertions. An estimated terminal slope is not proof of systemic
  elimination. Preserve existing test tolerances unless independent evidence
  justifies an explicitly reviewed change.

**Marker-aware future selections.** V-terminal, V-profile and V-adapter are the
canonical commands already listed in the common validation contract. The
following test files are **planned new test files, absent at the M0 baseline**;
they are not new production modules. Mark the new cases sandbox and use:

```powershell
# V-C, only after M0 approval and explicit M0C authorization
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
# V-M, only in M1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_mrt.py
# V-R, only in M2
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_accumulation.py
# V-F, only in M3
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_bioavailability.py
```

M0C: V-C + V-terminal + V-adapter. M1: V-M + V-profile + V-adapter, plus
affected C regressions. M2: V-R + affected MRT/profile cases; V-adapter only
if touched. M3: V-F + V-profile; V-adapter only if touched. M4: all four new
files, V-terminal, V-profile, V-adapter and source/hash protection checks.
Existing terminal tests are unmarked: use the explicit marker override in
V-terminal, not default sandbox selection. Existing adapter/dynamic tests carry
sandbox, not integration; do not select them only with sandbox-integration.
No new integration-only marker is needed for this bounded scope. Check actual
collected cases; unexplained skips/deselection block a relevant acceptance claim.

All phases use static VdStudy evidence and isolated analytic/profile regression
fixtures; no study notebook execution is required by these proposed contracts.
R/PKNCA comparison is optional and report-only after the common R preflight and
an explicit matching-estimand selection; none is required or authorized by M0.
There is no OM/FMU dependency. No skipped optional test is real-runtime evidence.
Missing source identity, changed protected study artifacts, a scientifically
undefined estimand, an incompatible unit conversion or a failed independent
oracle blocks its dependent phase; do not defer the ambiguity to M4.

#### M0.G — Scope decisions approved by the author

All ten new public functions and eight explicit-C extensions above are
**AUTHOR APPROVED V1 API CONTRACTS — IMPLEMENTATION NOT STARTED**.
Their concrete names supersede the situation document's working-name
suggestions. All D1–D7 below are **AUTHOR APPROVED DEFERRAL**, exactly as
defined in the M0 audit, without enlargement or reinterpretation. Approval
was explicitly supplied by the author and became effective after successful
static verification of the revised F1 on 2026-10-03. The conditional
consequences in the preserved table describe any future scope reconsideration.

| ID | Candidate capabilities / rationale | Consequence if accepted; consequence if rejected |
|---|---|---|
| D1 | Public lambda_z_matrix/half-life, Vd_state, Vc_general_matrix, CLinst_state, Vz_moments and public sampled terminal-fit helpers: not required for the selected MRT/R/F contracts | Existing terminal/VCLz behavior and internal diagnostics retained; new auxiliary public APIs excluded from V1. If required, revise M0 with modal/state/unit/identifiability contracts before M3 |
| D2 | Public MRT_input_moments and MRT_system_moments: sampled input completeness and sampled total-amount ownership need separate contracts | Internal analytic input mean plus explicit input_mrt and exact structural MRT_system cover V1; no claim of purely observational systemic-MRT inference. If required, define missing-window/tail/effective-dose handling before M1 |
| D3 | Separate Frel_matrix/Fabs_matrix, regional/first-pass F, known-CL Fabs API, automatic exposure-to-F interpretation | Only paired conventional identifiable exposure APIs in M3; general (240) is rejected, not waiting to be copied. If required, independent identification and boundary information must be established first |
| D4 | Public MRT/terminal accumulation approximations and peak/minimum search APIs | Exact Rbar/R and observed ratios proceed; extrema remain explicitly distinct diagnostics. If required, prove regimes/error bounds and search/side semantics before M2 |
| D5 | General temporal trajectories, independently varying multichannel shapes, T>tau rectangular accumulation and rectangle-into-depot accumulation | V1 matrix R accepts bolus, non-overlapping infusion and first_order only, including first_order support beyond tau. If required, extend causal representation/oracles before M2; never silently truncate input |
| D6 | New declarative metric kinds and general-C DSL binding | Existing DSL meanings preserved/delegated; new capabilities public in Python. If required for V1, approve an explicit schema/units/provenance migration before its phase; M4 cannot decide it |
| D7 | Quantity-valued C and new low-level temporal-parameter unit inference | Numeric coherent-coordinate C/R boundary; sampled Pint and existing matrix/CLz conventions retained. If required, define conversion and mixed-coordinate errors before M0C/M2 |

MLMA components/regional tracking machinery and mechanistic tissue-Fabs remain **binding author
exclusions**, not pending proposals. Dosage prescription, dynamic/regimen
optimization, population estimation/optimization, database implementation and
advanced later Workbench development remain the existing post-V1 decisions.
Their design authorities are preserved; this audit does not edit those roadmaps.
LLM is NOT STARTED. Book Phase 9 is still gated by successful Metrics M4,
the author's separate code-readiness confirmation and its own authorization.
PM1/P9-pre remain PASS / COMPLETE / AUTHOR APPROVED.

MTTi/MRNi/MRTi mathematics is **AUTHOR APPROVED — MANDATORY M1 SCOPE**,
represented by T18 and the approved MRT_partition_matrix contract. It is
not part of D1/D2 or the MLMA exclusion. Whole-M0 approval accepts its
recorded API/assumptions as well as the unchanged D1–D7 dispositions.

M0 is **PASS / COMPLETE / AUTHOR APPROVED**. Q-07 remains a mandatory future
numerical-validation obligation. M0C is ready for separate author
authorization and NOT STARTED; whole-M0 approval is not that instruction.

### M0C — Backward-compatible explicit C

- **Objective:** add the scalar observable boundary approved by M0.
- **Rationale:** later general metrics need consistent observables while accepted
  central calls and existing input-direction behavior must survive unchanged.
- **Scope:** approved relevant general LTI APIs and required internal helpers.
- **Editable files:** `core/metrics/ltimetrics.py`; export facades only if M0
  explicitly requires them; focused terminal/observable tests (existing
  `tests/test_ltimetrics_terminal_mode.py` and M0-selected additional cases), and
  this roadmap's closeout. No new production metric module.
- **Read-only context:** moments and adapter contracts/tests, both PDFs, VdStudy
  source cells and accepted data/results, M0 decisions.
- **Implementation tasks:** implement approved C selection/validation and central
  compatibility path; exercise non-central/compound observables and non-central
  inputs independently; document errors and unchanged defaults.
- **Public/internal contracts:** use exactly the approved signatures and scalar
  output units; preserve V1/Vc/central_idx calls, B/j/u/_u_direction normalization,
  tuple/metadata behavior, intrinsic versus forced/depot boundaries.
- **Validation:** V-terminal; sandbox tests for equivalent explicit central C,
  admissible non-central/compound C, incompatible C and ambiguous selections,
  non-central input and VdStudy-derived direction/central-observable regressions;
  V-adapter for legacy behavior. No sandbox-integration requirement unless M0
  adds a real integration-marked case. Static VdStudy evidence; no R/OM/FMU gate.
- **Acceptance:** legacy versus equivalent-C agreement within predeclared
  tolerances; independent expected values for new C cases; invalid/ambiguous
  combinations behave as specified; unchanged study sources and input direction.
- **Risks/mitigations:** accidental double scaling or C/central precedence changes
  block acceptance; isolate observable mapping and test unit/shape failures.
- **Exclusions:** new MRT/R/F algorithms, input-direction redesign, study edits.
- **Dependencies:** approved M0 and explicit phase authorization; accepted M0C
  is the implementation prerequisite for M1.

### M1 — MRT

- **Objective:** deliver approved structural and sampled MRT contracts as a
  reproducible software foundation for the future MRT paper.
- **Rationale:** current intermediates/adapter ratios do not distinguish all four
  residence-time concepts in a coherent public boundary.
- **Scope:** M0-approved MRT_system, MRT_y, MRT_y,system and MRT_u capabilities;
  matrix/profile formulations and declarative delegation; mathematical MTTi,
  MRNi and MRTi partitioning from F1 S1.4.2: **AUTHOR APPROVED — MANDATORY M1
  SCOPE**. This scope decision does not authorize execution or approve the
  remaining M0 API/compatibility choices.
- **Editable files:** `core/metrics/ltimetrics.py`, `core/metrics/moments.py`,
  `core/scenarios/experiment_specs/metrics.py`, approved exports in
  `core/metrics/__init__.py` / `core/api.py`, relevant existing profile/adapter
  test files plus M0-selected MRT test cases, and this roadmap.
- **Read-only context:** PDF MRT/balance material, M0/M0C decisions, VdStudy and
  model/spec/runtime sources; old MRT return labels are compatibility evidence.
- **Implementation tasks:** add approved structural/sample helpers; preserve
  dose/input/observable distinction; support only approved temporal corrections;
  extract/delegate adapter science with explicit legacy method/horizon behavior;
  retain errors or introduce approved separately named extensions for previously
  unsupported paths; implement MRT_partition_matrix and its positive boundary
  balances; document the four centroids and transit/visit decomposition with
  reproducible test examples. Do not port MLMA components or tracking machinery.
- **Public/internal contracts:** names/signatures from M0; no silent reinterpretation
  of `MRTsys`, `mrt_matrix` or `mrt_moments`; distinguish uncorrected, corrected,
  finite-window and tail-extrapolated results and required assumptions.
- **Validation:** sandbox MRT categories for independent amount/balance and
  observable solutions, bolus/approved infusion/depot corrections, non-central
  input/C, units, singular/unstable/zero-denominator cases; V-profile and V-adapter.
  Include independent jump-chain/holding-time oracles for MTTi/MRNi, partition
  aggregation, changed input direction and undefined MTT for unvisited regions.
  Use sandbox-integration only for M0-selected marked end-to-end cases. Static
  VdStudy comparisons; optional R preflight/comparison only for matched NCA
  contracts, never required to establish matrix identities.
- **Acceptance:** all four terms documented and distinguished; approved Q-04
  disposition implemented; applicable Q-07 numerical checks completed before
  expected values are used; adapter delegates without estimator drift; numerical
  agreement meets M0's separate algebraic and sampling/tail tolerances.
  MTTi/MRNi/MRTi are implemented with the T18 oracles; their mathematical
  implementation is required, not waived by the MLMA exclusion.
- **Risks/mitigations:** observable ratio mislabeled as system residence or changed
  IV-origin behavior blocks acceptance; test explicit counterexamples and legacy
  tuples. Unsupported convolution assumptions are rejected/deferred.
- **Exclusions:** accumulation/F estimation, generic nonlinear residence inference,
  manuscript edits, mandatory R implementation or published-paper acceptance.
- **Dependencies:** accepted M0C, approved Q-04/input/adapter contracts and M1 start.

### M2 — Accumulation Rbar / R(t)

- **Objective:** deliver two distinct exposure accumulation objects as a software
  foundation for the future accumulation paper.
- **Rationale:** average exposure and fixed-phase ratios answer different questions;
  neither a terminal half-life nor MRT alone supplies a universal substitute.
- **Scope:** M0-approved exact structural and sampled-profile paths for Rbar and
  R(t); explicit related phase/peak/trough/extrema estimands and input support.
- **Editable files:** the two existing metric implementation modules, approved
  export facades and declarative adapter, existing profile/adapter tests plus
  M0-selected accumulation test cases, and this roadmap.
- **Read-only context:** PDF accumulation sections, M0 Q dispositions, accepted
  MRT/C contracts, saved VdStudy sources and execution/dataset semantics.
- **Implementation tasks:** implement approved exact solutions and profile
  integration/evaluation; handle tau between sample points by the approved
  interval integration rule; record dose/phase/time origins and jump sides;
  delegate declarative formulas; expose approximation diagnostics only if approved.
- **Public/internal contracts:** distinct Rbar and R(t) names/results; fixed-phase
  ratio is not ratio of separate maxima or cycle extrema. Define denominator-zero
  behavior, cycle alignment, tail sufficiency, grids and input extending beyond
  tau. Final signatures and approximation availability come from M0.
- **Validation:** sandbox categories for independently derived scalar and
  multicompartment limits, geometric-series consistency, phase-varying ratios,
  peak/trough differences, non-central inputs/C, off-grid tau, infusion/depot
  support, unit/scaling invariance and invalid domains; V-profile/V-adapter for
  touched paths. Marked cross-layer cases use sandbox-integration. Static study
  evidence; isolated saved-profile/notebook checks only if specified by M0.
  No R/OM/FMU prerequisite; any optional comparator must match the estimand.
- **Acceptance:** Q-01/02/05/06 and applicable Q-07 dispositions satisfied;
  exact versus sampled agreement follows declared grid/tail tolerances; limits
  and counterexamples establish approximation scope; no conjectural PDF formula
  or copied unvalidated infusion number serves as an oracle.
- **Risks/mitigations:** sign errors, false steady state, off-grid truncation and
  peak-time substitution block acceptance; independent definitions and convergence
  evidence test each separately. Undefined ratios must not become plausible values.
- **Exclusions:** regimen/loading-dose prescription, optimization, MLMA,
  universal MRT-based approximation and manuscript editing.
- **Dependencies:** accepted M1, approved accumulation scientific contracts and
  explicit M2 start; unresolved required Qs prevent implementation of that path.

### M3 — Bioavailability and approved auxiliaries

Current status: **PASS / COMPLETE / AUTHOR APPROVED** (2026-10-04).
The separately authorized M3-only prompt below narrows the original planning
envelope in this section to API-F and its five-file editable set. D1–D7 remain
author-approved deferrals; no auxiliary or adapter expansion was performed.

- **Objective:** provide conventional identifiable Frel/Fabs capabilities and only
  auxiliary metrics demonstrated by M0 to be necessary for V1.
- **Rationale:** existing known-F scaling and semi-NCA corrections are not a
  dedicated inference API; arbitrary matrix expressions cannot identify F.
- **Scope:** approved dose-normalized reference comparisons or independently
  identified Fabs contracts. Vd/Vc/instantaneous-clearance/terminal helpers enter
  only with M0's explicit necessity and public/internal classification.
- **Editable files:** the two existing metric modules, approved export facades,
  declarative adapter, `tests/test_moments_extended.py` and relevant profile/
  adapter files plus M0-selected Frel/Fabs/auxiliary tests, and this roadmap.
- **Read-only context:** PDF pp.41–45, MainRevisitingVd observable/clearance
  boundaries, existing known-F/CLz behavior, optional PKNCA boundary and VdStudy.
- **Implementation tasks:** implement approved reference pairing, unit/dose/
  observable checks and identifiable estimation; delegate adapter science;
  document unavailable-information errors and apparent-versus-absolute results;
  add only approved auxiliaries without changing accepted VCLz behavior.
- **Public/internal contracts:** M0 defines naming, estimand bounds, equal-clearance
  assumptions, independent identifying information and provenance. Do not clamp
  valid Frel above one or present cumulative tissue passage as conventional Fabs.
- **Validation:** sandbox F categories for matched references, dose/unit scaling,
  Frel above one, reference assumptions, nonidentifiability/circular information,
  zero exposure, invalid denominators and current known-F/CLz regressions;
  V-profile/V-adapter and M0-selected marked sandbox-integration cases. Static
  VdStudy evidence; R preflight only for an approved equivalent PKNCA comparison,
  with runtime status reported separately and no wrapper expansion assumed.
- **Acceptance:** Q-03 and applicable Q-04/07 disposition approved; dimensions
  and information sufficiency explicit; independent oracles and predeclared
  tolerances pass; any omitted auxiliary is recorded as deferred, not implied done.
- **Risks/mitigations:** confounding F with CL, concentration with amount, or
  repeated circulation with first-pass mass blocks acceptance; reject unsupported
  inference instead of adding mechanisms or fitting to study results.
- **Exclusions:** MLMA port/regional tracking, mechanistic tissue Fabs, dosage or
  regimen optimization, R/PKNCA campaign and merely interesting auxiliaries.
- **Dependencies:** accepted M2, author-approved identifiable scope and M3 start.

### M4 — Integration / regression / code-readiness closure

- **Current status (2026-10-04):** PASS / COMPLETE / AUTHOR APPROVED; METRICS
  CODE-READINESS — AUTHOR APPROVED. See the dated M4 evidence and subsequent
  author approval/publication records below. No code correction was required.
  Book Phase 9 remains separately gated.
- **Objective:** assemble an accepted, reproducible Metrics V1 evidence package
  for the author's code-readiness decision.
- **Rationale:** individually passing functions do not prove consistent public
  exports, declarative delegation, units/provenance or scientific regressions.
- **Scope:** closure of the M0 traceability matrix, approved exports, adapter
  behavior, focused/cross-layer evidence, examples and explicit deferred items.
- **Editable files:** approved export facades, adapter and focused integration/
  regression tests; this roadmap for examples, API usage and closeout. The two
  existing metric modules may receive bounded integration corrections only within
  approved contracts. A newly required documentation/example location needs an
  explicit bounded scope decision; accepted VdStudy files remain read-only.
- **Read-only context:** prior phase closeouts, scientific sources, VdStudy inputs/
  outputs/article evidence and book Phase 9 gate; separate future-track roadmaps.
- **Implementation tasks:** audit exports and core ownership; verify no adapter
  formula fork; confirm units, method/horizon and provenance; execute the
  approved regression matrix and protected example workflow; record exact source
  revisions, commands/logs, optional-runtime status and remaining deferrals.
- **Public/internal contracts:** only previously approved APIs and migration policy;
  documentation examples agree with saved-file execution. No retroactive
  interpretation of ambiguous science to obtain PASS.
- **Validation:** V-terminal, V-profile, V-adapter and all M0-approved new focused
  categories, followed by selected sandbox-integration cases actually marked for
  that scope. VdStudy static/source-hash checks and the isolated fixtures selected
  in M0.F keep accepted study notebooks/results protected. Full notebook reruns
  require a separately approved isolated output plan through
  `tools/agent/run_notebook.py`; no live-kernel or historical-output evidence.
  Optional R preflight/real comparisons
  only for approved cases; no required OM/FMU. V-static closes documentation.
- **Acceptance:** traceability rows closed or explicitly author-approved deferred;
  legacy and new APIs pass their justified tolerances; VdStudy directions,
  observables and accepted artifacts preserved; examples reproducible; no silent
  skips or duplicated science; author can assess code readiness from saved evidence.
- **Risks/mitigations:** source/output mutation or insufficient regression evidence
  blocks closeout; guard inputs and destinations. A contract ambiguity returns
  to an author-approved decision, not a late undocumented implementation change.
- **Exclusions:** declaring author code readiness on their behalf, completing
  Book Phase 9, LLM/DB work, manuscript or accepted scientific-input changes.
- **Dependencies:** accepted M0C–M3, approved M0 dispositions and explicit M4
  authorization. Exit is ready for author decision, not automatic book execution.

### Book gate, LLM handoff and post-V1 ownership

The ordered transition is:

```text
Metrics M0–M4
  -> author Metrics code-readiness confirmation
  -> Book Phase 9 (separate execution authorization)
  -> LLM planning/execution
  -> Book Phase 10 (after its LLM code-readiness gate)
  -> Book Phase 11
  -> Book Phase 12
```

Book Phase 9 remains **NOT STARTED / SEPARATE AUTHOR EXECUTION AUTHORIZATION REQUIRED**.
Metrics code-readiness was explicitly author approved at the M4 publication
closeout below; that approval does not execute Book Phase 9 or mark it complete.
P9-pre remains PASS / COMPLETE / AUTHOR APPROVED;
it was preliminary synchronization, not Metrics code readiness or Book Phase 9.
The book roadmap retains its own later review/release gates.

The LLM handoff is non-executable future context, inherited from the situation
document and existing ownership evidence, not a new technical audit:
`context/prompt selection -> explicit provider invocation -> response with provenance -> human review`.
The modern path uses `LLMClient/providers`; `ai_helper.py` is historical/
experimental and requires a later audit rather than assumed deletion. Workbench
currently assembles deterministic LLM-assist prompts/context with provider
execution disabled there. No L0–L7 audit, implementation or provider invocation
is authorized by this consolidation. LLM receives a separately authorized plan
after Metrics and Book Phase 9; do not activate it from this pointer.

| Track | Binding disposition | Retained authority |
|---|---|---|
| Database backend / Workbench DB integration | **DEFERRED POST-V1 by author decision** | Existing database design and Workbench Phase 18 backend gate; no backend implementation or fake persistence here |
| Dynamic optimization / regimen design | **POST-V1** | Existing optimization/design intentions; dosage prescription is not Metrics completion |
| Population estimation/optimization | **POST-V1** | Existing Workbench Phase 19+ / estimation design context |
| Advanced later Workbench development | **POST-V1** | Existing Workbench roadmap, preserving completed phases and separate residual ownership |

No separate roadmap is modified or deleted. Other inherited tracks retain their
owners and dependency gates; this ordering is not permission to reopen them.

### Consolidation validation — 2026-10-01

This is documentation evidence only, not an M0 closeout. `git diff --check`
completed with exit 0. The canonical documentation check,
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`,
completed with exit 0: `PASS: notes lifecycle policy satisfied`. Neither command
produced a persistent log file; output was captured in the task transcript.
Static path/phase-field checks passed, the PM1/P9-pre historical block matched
HEAD exactly after newline normalization, and both PDF hashes remained unchanged.
Focused searches confirmed the module/input/C/MLMA/book/LLM/post-V1 boundaries.
Only this roadmap is a tracked-file modification; the two untracked PDFs are
the author's additions. No scientific suite, notebook, external preflight or
runtime workflow was executed. No commit, push, promotion or book edit occurred.

### Historical ready-to-use M0 execution prompt

The prompt below records the original M0 handoff, subsequently authorized by
the author and executed as the static audit above. It is retained as history;
the current next-phase handoff is the held M0C prompt below.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Use .github/prompts/action-execute-roadmap-phases.prompt.md to execute ONLY
M0 — Scientific/API contract audit from
doc/pyxcybsim_next_product_stage_roadmap.md, section
"M0 — Scientific/API contract audit".

Read AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (secondary only where relevant),
doc/guia_operativa_agentes_pyxcybsim.md and
doc/guia_prompt_files_copilot_codex.md; follow the executor's phase gates.

Fetch/inspect current main; record branch, HEAD, origin/main and git status.
Understand and preserve all user work; do not reset, clean, stash, merge,
rebase or overwrite it. The sole editable file is the canonical roadmap.
Stop and report any rule requiring another planning document to change.

Read the canonical roadmap, doc/SituacionMetrics_actualizado.md, and the
Book Phase 9 dependency in doc/docsource_extension_external_layer.md.
Inspect doc/CybSimPKMetrics.pdf and doc/MainRevisitingVd.pdf; record exact
paths, hashes and tracking status. They were local untracked user additions
at consolidation, not files known to exist on remote main. Report missing
sources; do not substitute memory or a bundle for them.

Re-audit the roadmap's listed live core.metrics, core/api.py, declarative
adapter, test files and VdStudy source cells read-only. Resolve or propose
explicit author-approved deferral of Q-01 through Q-07. Reconstruct
definitions, assumptions and dimensions; do not execute numerical tests or
infusion examples. Specify the later independent numerical checks required
before any proposed infusion values become test expectations.

Freeze scalar C signatures/admissibility/ambiguity rules; preserve existing
B/j/u/_u_direction and normalization. Distinguish MRT_system, MRT_y,
MRT_y,system and MRT_u; preserve the amount-based Vss/CL/MRT identity without
substituting an arbitrary observable moment ratio. Freeze Rbar versus R(t),
fixed phase versus peaks/troughs/extrema, allowed temporal input forms,
identifiable Frel/Fabs scope, compatibility, public exports and the
.experimentspec delegation/migration strategy. No separate production
metric modules, MLMA port, regimen optimization or changed study science.

Record the M0 traceability matrix in this roadmap: definition, scientific
assumptions, units/dimensions, matrix or sampled formulation, current helper,
proposed helper, tests, .experimentspec adapter, VdStudy/example evidence,
paper relevance, and public/internal/deferred status. Include source
locators, Q dispositions, exact proposed signatures, acceptance oracles,
tolerance principles, marker-aware test selections, protected regression
outputs and blockers. Preserve existing MRT path/horizon/method semantics.

Validate only documentation scope, references and static contracts:
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

Do not edit or execute tests, notebooks, models/specifications, scientific
sources, runtime code, generated artifacts or the book. Do not run external
preflight or start M0C, M1, LLM or DB work. Do not commit, push or promote.
Report inspected/changed files, decisions, unresolved/deferred items,
validation commands/exits/logs and Git status. Stop for author approval
of M0. Automatic continuation is not authorized.
```

### Historical M0 documentation closeout — 2026-10-01

Only `doc/pyxcybsim_next_product_stage_roadmap.md` changed. Added the M0.A–G
decision/traceability record, updated current M0 status and M1's required
MTTi/MRNi scope, and recorded a bounded M0C prompt. Historical PM1/P9-pre,
consolidation evidence and initial untracked-PDF provenance remain retained.
No runtime or scientific implementation was performed. Validation results are
recorded below; no author approval is inferred from them.

| Executed M0 validation / provenance command | Exit | Result / log |
|---|---|---|
| `git fetch origin` | 0 | Accepted publication baseline unchanged; transcript only |
| `git diff --check` | 0 | No whitespace errors; no persistent log |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` | 0 | PASS: notes lifecycle policy satisfied; no persistent log |
| `git status --short` | 0 | Only this roadmap modified |
| `git diff --name-only` and `git diff --stat` | 0 | Sole changed path is this roadmap |
| `git ls-files --stage -- doc/CybSimPKMetrics.pdf doc/MainRevisitingVd.pdf` | 0 | Both references tracked, mode 100644 |
| `Get-FileHash -Algorithm SHA256 doc/CybSimPKMetrics.pdf,doc/MainRevisitingVd.pdf` | 0 | Both published identities unchanged |
| `git branch --show-current` and `git rev-parse HEAD origin/main` | 0 | main; both references remain 2a9921cd540d34037697bfbbc0a11241266aea80 |

Focused static PowerShell/source checks also passed: all T01–T18 rows occur in
each of the three joined traceability tables; the four designated future test
files do not yet exist; fenced blocks are balanced; the entire historical
context/PM1/P9-pre block matches HEAD after newline normalization. Scope/path,
signature and marker inspection support the future commands, not test-pass
claims. Read-only PDF extraction initially encountered an absent bundled
pdftotext path (exit 1); the installed `pdftotext` command successfully read
the requested pages (exit 0), without installing tools or changing sources.

Final M0 Git status:

```text
 M doc/pyxcybsim_next_product_stage_roadmap.md
```

Outcome: **STATIC VALIDATION PASS / AUDIT DELIVERED / AUTHOR REVIEW REQUIRED**.
No scientific/runtime validation was executed, and no commit, push, promotion,
book edit or implementation occurred. M0C–M4, Book Phase 9 and LLM remain
unstarted; the book gate and post-V1 deferrals remain in force. Stop here under
the requested execution mode. Author approval of M0 and separate M0C execution
authorization are still required.

### M0 author-approved closeout — 2026-10-03

**M0 — PASS / COMPLETE / AUTHOR APPROVED.** Classification: documentation
maintenance and static scientific-source verification, followed by authorized
publication. The author's whole-M0 approval was conditional on verification
of the manually revised F1. That condition is satisfied: Q-01–Q-06 and
E-01–E-07 are APPLIED AND VERIFIED IN REVISED F1. Verification is static,
not numerical/runtime validation. No Metrics implementation was executed.

Baseline: branch main; HEAD and fetched origin/main both
`2a9921cd540d34037697bfbbc0a11241266aea80`. Starting changes were this roadmap,
the author-revised F1 and the untracked correction ledger, with no unrelated
work. Closeout revision: the commit containing this dated record, titled
`Close Metrics M0 and revise scientific reference`, on
`codex/metrics-m0-closeout`; its immutable SHA is recorded by Git and the
publication report. Promotion requires unchanged origin/main and fast-forward
only. This record does not embed its own commit hash.

| Scientific identity | SHA-256 / provenance |
|---|---|
| F1 M0 input / pre-correction revision | `746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1`; 116 pages, retained as historical audit identity |
| F1 post-M0 author-corrected canonical revision | `3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626`; `doc/CybSimPKMetrics.pdf`, 1,697,943 bytes, 123 pages, 2026-10-03 |
| F2 unchanged canonical revision | `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435`; `doc/MainRevisitingVd.pdf`, 38 pages |

The durable manual-revision evidence is
`doc/CybSimPKMetrics_M0_corrections.md`, section 9. It preserves the original
issues, derivations, recommendations and unsuccessful intermediate verification
as history, and maps verified corrections to the current PDF. The ledger is
advisory evidence, not a replacement scientific source; it did not alter either
PDF. The author supplied the revised F1. The situation document receives F1
provenance only; its September analysis and historical source locators remain.

Q-01–Q-06 dispositions in M0.C are accepted, with the corrected source now
explicit about the stable resolvent, small-period regime, observable gain
versus Fabs, the four MRT objects, fixed phase versus extrema and conditional
accumulation approximations. Both residual Q-02 passages identified in the
intermediate ledger review are corrected (current F1 pp.35, 38).

**E-07 adopts option (b): repeated visits are treated consistently.** Current
F1 pp.80–82, (380)–(384), uses the fundamental-matrix expected count N_ji,
an explicit arterial restart distribution and renewal across passes:
v_i|art = m_i|art/(1-p_art), with positive absorption probability, then
v_i|j = N_ji + B_j,art v_i|art. Initial occupancy counts when j=i.
First-access probability is only the explicitly restricted at-most-one-visit
special case. This resolves the previous ambiguity without adding MLMA
infrastructure to PyxCybSim or expanding the approved public API.

**MTTi, MRNi and MRTi are mandatory, AUTHOR APPROVED M1 capabilities.**
The M0.B–G contracts are approved, including D1–D7 as **AUTHOR APPROVED
DEFERRAL**, exactly as recorded, without enlargement. CybSim MLMA components,
regional tracking, Modelica mechanisms and multi-layer execution remain
excluded. Mathematical regional residence metrics are not that machinery.

**Q-07 remains HOLD_FOR_NUMERICAL_VALIDATION.** Revised infusion decimals in
F1 pp.70–71 are author source content, not validated expected test values.
M1 must independently check input-centroid assumptions; M2 must validate the
infusion examples with independent piecewise quadrature and ODE integration
with explicit infusion boundaries. No replacement numbers were generated.
N-01 remains NO_DOCUMENT_CHANGE_REQUIRED.

Only the four authorized publication paths are included: this roadmap, the
correction ledger, F1 and the provenance-only situation document. Validation
is limited to static PDF/source inspection, SHA-256/tracking checks,
`git diff --check`, `check_notes_lifecycle.py`, Git scope and staged-diff
checks. Exact command results are recorded in the publication report.

Closeout static results: notes lifecycle checker PASS (exit 0); Markdown
whitespace check PASS (exit 0). The literal `git diff --check` returned 2
solely on raw PDF bytes because the Windows Git system attributes select
the `astextplain` driver. The command-scoped binary-aware check
`git -c diff.astextplain.binary=true diff --check` returned 0. No PDF bytes,
repository attributes or persistent Git settings were changed to silence
this diagnostic. D1–D7 table definitions and the complete historical
PM1/P9-pre block were compared with the pre-closeout roadmap and preserved.

Next state: **M0C — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED**.
M1, M2, M3 and M4 remain NOT STARTED. Book Phase 9 remains gated on Metrics
code readiness and its separate authorization. LLM is NOT STARTED; DB,
optimization and later Workbench deferrals remain unchanged. No scientific
tests, notebooks, R/PKNCA, OpenModelica/FMU, providers or book builds ran.
Automatic continuation is not authorized.

### Historical ready-to-use M0C execution prompt

This prompt records the separately authorized M0C scope. Its execution evidence
and the current M1-only handoff follow below. MTTi/MRNi/MRTi implementation
belongs to M1, not M0C.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Execute ONLY M0C — Backward-compatible explicit C from
doc/pyxcybsim_next_product_stage_roadmap.md using
.github/prompts/action-execute-roadmap-phases.prompt.md.

M0 scientific/API contracts, compatibility choices and exact D1–D7
dispositions were AUTHOR APPROVED at the 2026-10-03 closeout.
Prerequisite: separate explicit author authorization to execute M0C.
This recorded prompt is not execution authorization. If that gate is absent
or the approved record differs from this prompt, stop and report the missing
gate/mismatch before editing implementation files.

Read AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (secondary context only),
doc/guia_operativa_agentes_pyxcybsim.md and
doc/guia_prompt_files_copilot_codex.md.

Fetch/inspect the live repository. Record branch, HEAD, origin/main and
git status --short; inspect changes since M0 baseline
2a9921cd540d34037697bfbbc0a11241266aea80. Understand and preserve all work.
Stop on unrelated/unexplained modifications. Do not reset, clean, stash,
merge, rebase, discard or overwrite user work. Follow the editable-install
rule if the approved execution runs in a different worktree/import location.

Read the roadmap's approved M0.B–G, 2026-10-03 closeout and M0C phase contract,
doc/CybSimPKMetrics_M0_corrections.md section 9, the situation document,
and the Book Phase 9 gate in doc/docsource_extension_external_layer.md.
Verify the tracked scientific sources and hashes:
doc/CybSimPKMetrics.pdf
3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626
doc/MainRevisitingVd.pdf
409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435
Stop on a mismatch. Use the PDFs as scientific context, not source edits.

Editable files for this phase only:
core/metrics/ltimetrics.py
tests/test_ltimetrics_terminal_mode.py
tests/test_ltimetrics_observable.py (the M0-designated new sandbox test file)
doc/pyxcybsim_next_product_stage_roadmap.md (phase closeout/next prompt)

Read-only context: core/metrics/moments.py, core/metrics/__init__.py,
core/api.py, core/scenarios/experiment_specs/metrics.py,
tests/test_moments_extended.py, tests/test_moments_adaptive_tail.py,
tests/test_moments_iv_bolus.py, tests/test_experiment_spec_metrics.py,
tests/test_experiment_spec_nonlinear_hybrid.py, and saved sources/results in
experiments/VdStudy/, especially Vdis_LTIStraubeLymphFull.ipynb.

Implement exactly the eight API-C signatures and scalar-observable contract
in M0.B/M0.D. Preserve valid legacy V1/Vc/central_idx calls, return shapes,
existing input B/j/u/_u_direction normalization and effective-dose scaling.
Use central_idx=None as the documented omitted-selection token, mapping to
legacy index 1 only when C=None. Explicit C forbids a simultaneous non-None
volume or central index. Respect numeric-row shape, positivity, coordinate
units, undefined denominator/mode rules and the full-width depot-zero C
contract for Vz_flipflop_matrix. Preserve intrinsic/forced terminal balances
and existing core/depot selection; do not replace forced CLz by ka*Vz.
Do not expand this phase to unrelated legacy numerical or unit-policy repairs;
report a concrete newly exposed defect against the approved contract first.

Add independent analytic tests for central equivalence, non-central and
compound C, incompatible/ambiguous selections, non-central input, j/u scale
behavior, undefined projections and VdStudy-relevant Lymph/central-C evidence.
Use M0.F tolerance categories and independent oracles. Do not validate a
wrapper only against the helper it calls. Keep study inputs/results unchanged.

Required saved-file validation using canonical wrappers:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

Verify selected/collected cases and unexplained skips. The existing terminal
file is unmarked; adapter tests carry sandbox, not integration. No optional
runtime is needed. Do not run VdStudy notebooks, R/PKNCA, OM/FMU, providers
or book builds. No scientific-PDF, model/spec, dataset or generated edit.
No new production metric module; no MRT/MTT/MRN, accumulation or F algorithms
in M0C; no MLMA port, optimization, LLM, DB or book work. No commits/pushes.

Close M0C with files inspected/changed, compatibility evidence, independent
oracle results, commands/exits/logs, skips/risks and final Git state. Update
this roadmap with the actual outcome and a complete M1-only prompt including
the required MTTi/MRNi/MRTi mathematical scope. Re-read the saved roadmap. STOP.
M1 requires explicit author authorization; automatic continuation is forbidden.
```

### M0C implementation closeout — 2026-10-03

**PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.** The author
explicitly authorized M0C only with `stop_after_each_phase`. Classification:
implementation and validation; affected layer: structural LTI Metrics, its
focused tests and this execution record. M0.B/D/F/G are the source of truth.
No scope adjustment, generated artifact edit, export repair or M1 work occurred.
This technical acceptance is not a claim of subsequent author approval.

**Live provenance.** Initial and final branch `main`; HEAD and fetched
`origin/main` both `2bcbda09a57eb9a5091584acf235e06cfb5d7b24`,
`Close Metrics M0 and revise scientific reference`. Initial status was empty.
`git fetch origin` initially returned 1 because the sandbox denied writing
`.git/FETCH_HEAD`; the unchanged command through managed escalation returned 0.
There were no intervening remote commits. The difference from the historical
M0 audit baseline `2a9921cd540d34037697bfbbc0a11241266aea80` contains only the
four approved M0 closeout/reference documents; no code/test drift. Both tracked
PDFs match the canonical hashes in the 2026-10-03 M0 closeout. They remain
unmodified, as do all VdStudy sources/results and book sources.

**Files inspected.** AGENTS.md; .github/copilot-instructions.md; the four
required prompts action-plan-roadmap, action-execute-roadmap-phases,
flow-metrics-lti (dominant) and flow-pknca (secondary); the operational and
prompt guides; this roadmap; CybSimPKMetrics_M0_corrections.md (including
section 9); SituacionMetrics_actualizado.md; the Book Phase 9 gate in
docsource_extension_external_layer.md; documentation_lifecycle.md. Scientific
read-only context: F1 pp.26–29/32 and F2 pp.8–11/35–36, extracted from the
verified PDFs. Code: core/metrics/ltimetrics.py, moments.py, __init__.py,
core/api.py, core/scenarios/experiment_specs/metrics.py. Tests:
test_ltimetrics_terminal_mode.py, test_moments_extended.py,
test_moments_adaptive_tail.py, test_moments_iv_bolus.py,
test_experiment_spec_metrics.py, test_experiment_spec_nonlinear_hybrid.py,
and the new test_ltimetrics_observable.py. Also inspected pyproject.toml,
tests/conftest.py, tools/agent/run_tests.py, run_monitored.py and the PDF audit
wrapper; VdStudy tracked inventory, both readmes and saved source cells of
Vdis_LTIStraubeLymphFull.ipynb. The optional Metrics_Pattern.ipynb and
PKNCA_dataset.ipynb references were not found in the tracked repository or
experiments tree; neither is load-bearing for the approved API-C contract.

**Files changed (exactly four).** core/metrics/ltimetrics.py;
tests/test_ltimetrics_observable.py (new); tests/test_ltimetrics_terminal_mode.py;
doc/pyxcybsim_next_product_stage_roadmap.md. Facades required no repair.

**Implemented compatibility.** All eight API-C signatures are covered by
signature assertions. The internal, unexported _resolve_scalar_observable is
the single selector. C=None retains positive finite volume selection and the
legacy index 1 when central_idx is omitted/None. Explicit C accepts only one
finite nonnegative nonzero numeric row, shaped (n,) or (1,n); quantities,
complex/text coefficients, columns, multiple rows and wrong widths are errors.
Non-None V1/Vc or central_idx with C raises ValueError. No second volume scaling
is applied. Numeric return types, tuple order, existing quantity handling and
CLz rate_unit behavior are preserved. In particular, the pre-existing pair
wrapper still strips K units before CLz; a quantity ka requires rate_unit there.
This limitation was not silently repaired.

B/j/u, the one-based channel convention, _u_direction and L2 normalization
remain unchanged. New physical C paths check stable finite K and a finite,
nonnegative, nonzero effective direction without renormalizing it. AUC/AUMC
retain its amplitude; CL retains effective dose. Invalid/zero observable
exposure raises ValueError on the new path; legacy zero-exposure behavior is
preserved (including Vss ZeroDivisionError and zero impulse moments).
The caller supplies coherent numeric C coordinates; concentration dimensions
are an assumption for interpreting ratios as volumes/clearances, not inferred.

Explicit terminal C checks the already selected mode, requiring a simple real
dominant mode and nonzero observable projection; it never switches to a faster
visible mode. Intrinsic excitation remains a caller assumption. Forced paths
require the selected depot/routing mode to be dominant and nonresonant; ties,
resonance and invisible forced outputs are rejected without epsilon division
or a pseudoinverse fallback. Legacy terminal selection/fallback branches retain
their behavior. Vz_flipflop uses full-width C, exact zeros on every detected
depot and the unchanged core mask. Intrinsic and forced balances stay separate:
forced CLz=(sum(d)+ka*sum(w))/(Cw), not ka*Vz. Specialized mammillary functions,
detect_flipflop_matrix and depot detection are unchanged.

**Independent evidence.** The exact two-state fixture has rates 1 and 3 and
responses ((a+b)exp(-t) +/- (a-b)exp(-3t))/2; scalar exponential integrals give
the AUC/AUMC oracles. Total-amount balance supplies Vss/CL numerators; the
analytic (1,1) eigenvector supplies intrinsic terminal ratios. Two scalar
forced-balance equations supply the forced oracle. Checks include noncentral
and compound C, input-channel/L2 and B-scale transformations, single-state
limits, state-permuted parallel depots, unobservable outputs and tied/defective
modes. Algebraic tolerances are rtol=1e-10 and atol=1e-12 in the fixture output
units; the existing tighter terminal tolerances were not widened.

VdStudy evidence is **static only**: saved cells 7–9 retain input=Lymph via
Bcore_lymph_input/B_override, central free-drug observation, route-matched
initial bolus and zero continuous input. A separate two-state route fixture
has Lymph=exp(-t), central=exp(-t)-exp(-2t), central C=0.1, giving AUC=0.05,
AUMC=0.075, Vss=30 and CL=20. It verifies the direction/observation distinction;
it does not claim to rerun or reproduce the accepted study's numerical results.

**Validation against saved files.** Commands were run from this checkout in
om_env using canonical wrappers. Conda initially returned 1/NotWritableError
for its environment-directory probe; managed escalation of the unchanged
import-origin command returned 0 and resolved core to this checkout. No install,
environment workaround or project-code repair was needed. All scientific
validation commands below completed with exit 0:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

| Selection | Collected / passed | Skipped / deselected | Exit | Log under notes/agent-runs/2026-10-03/ |
|---|---|---|---|---|
| V-C | 242 / 242 | 0 / 0 | 0 | pytest_sandbox_tests_test_ltimetrics_observable.py_235029.log |
| V-terminal | 10 / 10 (6 existing + 4 new) | 0 / 0 | 0 | pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_235243.log |
| V-adapter | 242 / 242 | 0 / 0 | 0 | pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_235107.log |

The initial terminal run also passed 10/10 (235059.log); it was repeated only
after adding sandbox markers to the four new cases. The six existing cases
remain unmarked and were selected by the required override. No warnings or
unexplained omissions appeared. PDF read commands used run_monitored.py with
120-second hard limits and bundled pdfplumber.cli; both exited 0, with full
commands/text in m0c_f1_read_234126.log and m0c_f2_read_234133.log. Initial
discovery found neither a Poppler CLI nor a usable pymupdf module; bundled
pdfplumber supplied read-only extraction. A broad executable-path search was
cancelled; it was not scientific validation and caused no source changes.

Final static checks: git diff --check returned 0 with no diagnostics;
git status --short returned 0 with exactly the four paths below, no staged
changes and no unrelated work. check_notes_lifecycle.py returned 0 and
`PASS: notes lifecycle policy satisfied` (console output; no separate log
emitted by that wrapper). Protected-path diffs were empty, both scientific
hashes were reverified, and HEAD/origin/main remain the baseline above.

```text
 M core/metrics/ltimetrics.py
 M doc/pyxcybsim_next_product_stage_roadmap.md
 M tests/test_ltimetrics_terminal_mode.py
?? tests/test_ltimetrics_observable.py
```

Raw logs remain operational evidence under notes; this roadmap owns the
durable closure. BOOK_CANDIDATE: scalar-observable API
and input/observation distinction for the future Metrics chapter, still behind
M4, author code-readiness and separate Book Phase 9 authorization.

**Limits and exclusions.** No VdStudy notebook, sampled-profile suite, R/PKNCA,
OpenModelica/FMU, LLM or book build ran. External-runtime evidence is not claimed.
The required adapter suites exercised existing sampled/dynamic behavior; moments.py
itself was unchanged. General unit inference and D1–D7 remain deferred. No
MRT/MTT/MRN, accumulation or bioavailability algorithm was implemented. Q-07's
future numerical obligations remain with M1/M2. M1–M4 are NOT STARTED. Work is
left uncommitted and unstaged for author review, with no push or promotion.

#### M0C-R1 author-review corrective iteration — 2026-10-04

**PASS / CORRECTED AND VALIDATED / AUTHOR REVIEW PENDING.** This is the
explicitly authorized bounded correction of M0C, not a new phase. The original
closeout above records its historical validation; this R1 record supersedes its
absolute observable-projection threshold and full-extended-system terminal
admissibility behavior. Approved M0 scientific/API contracts are unchanged.
Classification: implementation and validation in structural LTI Metrics.

**Starting provenance and inspected scope.** Branch main, HEAD and fetched
origin/main all remain at 2bcbda09a57eb9a5091584acf235e06cfb5d7b24,
`Close Metrics M0 and revise scientific reference`. git fetch origin completed
with exit 0 through managed escalation; no intervening commits required
reconciliation. Initial status contained precisely the four uncommitted M0C
paths listed below. That work was retained. R1 inspected AGENTS.md,
.github/copilot-instructions.md, action-execute-roadmap-phases.prompt.md,
flow-metrics-lti.prompt.md (dominant), the operational guide, this roadmap's
approved contracts/closeout, core/metrics/ltimetrics.py, both focal LTI test
files and tools/agent/run_tests.py. Both canonical PDF SHA-256 values were
reverified against the approved values; neither PDF was modified. The om_env
import-origin check returned 0 and resolved core to this checkout.

**R1-1 cause and correction.** The explicit-C projection helper used value <= eps,
and Vss/CL then applied additional legacy absolute AUC thresholds. Thus changing
only C's numeric scale could reject a finite positive observable. The helper now
requires finite value > 0, without an eps argument. Vss's historical denominator
threshold and CL's historical AUC threshold apply only to C=None. Explicit C
is neither normalized nor rescaled. AUC/AUMC scale linearly with C; Vss, Vz,
CL and CLz scale inversely. Zero/nonpositive/nonfinite projections still fail.
All central-path error thresholds, terminal spectral tolerances, C admissibility,
input B/j/u/_u_direction, L2 normalization and effective-dose behavior remain.

**R1-2 cause and correction.** Vz_flipflop validated ka against all of K_ext,
so an unrelated slower/tied parallel depot invalidated the selected route.
The explicit path now builds the terminal matrix from the unchanged extracted
core K and selected coupling b_r: top-left K, top-right b_r, bottom-right -ka,
with a zero last row otherwise. The existing simple-real-dominant validator
checks this selected-route system. A selected depot faster than the core or
resonant with it still fails. Depot detection, one-based depot_idx, core mask,
full-width C, zeros on every depot and legacy solve/lstsq/pinv remain unchanged.
Forced CLz still uses (sum(d)+ka*sum(w))/(Cw), not ka*Vz. The module formula now
names ell^T=-1^T K; Vz_flipflop's return documentation describes an
amount-to-observable ratio, with volume units when C represents concentration.

**Independent R1 oracles.** For the two-state rates-1-and-3 fixture with input
(1,0), direct exponential integration gives AUC=(2*c1+c2)/3 and
AUMC=(5*c1+4*c2)/9; total amount area and dose are 1. The intrinsic terminal
vector is (1,1). All eight APIs are checked at alpha=1e-14, 1 and 1e14 for
central and compound C. Forced CLz and the clearance pair also cover a
noncentral route, whose scalar balance gives w proportional to (1,2-ka).
Assertions restore the base output scale before using rtol=1e-10/atol=1e-12,
so small expected results cannot pass just through the absolute tolerance.
Separate tests retain legacy small-positive-AUC errors and reject negative or
overflowed projections from finite C; original zero/unobservable tests remain.

The two-depot fixture has core decay 1, selected route 3 with ka=.5 and
unselected route 4 with ka=.25. With C=(.1,.2,0,0), independent balance gives
Vz(route 3)=2.5/.4 and Vz(route 4)=2.75/.375. Both routes pass. A tied unrelated
depot also passes; this replaces the former assertion that incorrectly rejected
that case. Unobservable core rejection remains. Both selected depots are tested
for resonance/too-fast rates and full-width/zero-on-all-depots C requirements.
No other original acceptance case was removed.

**Changed in R1:** core/metrics/ltimetrics.py,
tests/test_ltimetrics_observable.py and this roadmap closeout only.
tests/test_ltimetrics_terminal_mode.py retains its pre-R1 M0C changes verbatim.
The existing M1-only prompt below is preserved verbatim. No exports, adapters,
models, notebooks, scientific sources or generated artifacts were edited.

**Complete saved-file validation.** All commands below exited 0. The terminal
override selects its six unmarked legacy cases and four sandbox M0C cases;
adapter tests use sandbox, not integration. The 75 additional collected R1
cases increase the observable suite from 242 to 317. No skips, deselections,
warnings or unexplained omissions occurred.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

| Selection | Collected / passed | Skipped / deselected | Exit | Log under notes/agent-runs/2026-10-04/ |
|---|---|---|---|---|
| V-C including R1 | 317 / 317 | 0 / 0 | 0 | pytest_sandbox_tests_test_ltimetrics_observable.py_003402.log |
| V-terminal | 10 / 10 | 0 / 0 | 0 | pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_003422.log |
| V-adapter | 242 / 242 | 0 / 0 | 0 | pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_003454.log |

Static checks: git diff --check returned no diagnostics; the lifecycle wrapper
reported `PASS: notes lifecycle policy satisfied` (console output, no separate
log). Saved-text comparison confirms unchanged input-direction machinery,
observable resolver, depot detector, terminal validator, specialized mammillary
APIs and detect_flipflop_matrix. The saved roadmap was reread after updating.
Final branch/HEAD/origin/main are unchanged; staged diff is empty. Final status:

```text
 M core/metrics/ltimetrics.py
 M doc/pyxcybsim_next_product_stage_roadmap.md
 M tests/test_ltimetrics_terminal_mode.py
?? tests/test_ltimetrics_observable.py
```

No unrelated changes, residual R1 failures or widened tolerances were found.
Ordinary finite-precision representability still applies; overflow is rejected,
not repaired by silently rescaling C. No VdStudy execution, R/PKNCA,
OpenModelica/FMU, LLM provider or book build ran. D1–D7, MLMA and all future
capabilities remain excluded. **M1 remains NOT STARTED** and needs separate
explicit author authorization. No staging, commit, push or promotion occurred.
Execution stops here with the corrected M0C working tree for author review.

#### M0C author-approved closeout — 2026-10-04

**M0C — PASS / COMPLETE / AUTHOR APPROVED**, including corrective iteration
M0C-R1. This author approval supersedes the historical review-pending and
uncommitted-state records above. **M1 — READY FOR SEPARATE AUTHOR AUTHORIZATION /
NOT STARTED**. The complete M1 prompt below remains unchanged, including its
mandatory MRT/MTTi/MRNi/MRTi partition scope, MLMA exclusion and Q-07 future
independent numerical-validation obligation.

Publication review verified the complete four-file diff and the saved M0C/R1
contracts: legacy central compatibility and exclusive C/volume/index selection;
unchanged B/j/u/_u_direction and effective-dose scaling; finite strictly positive
explicit projections without an absolute eps cutoff, with nonpositive/nonfinite
projections rejected; linear AUC/AUMC and inverse Vss/Vz/CL/CLz scaling;
selected-route core-plus-depot terminal validation, ignoring unrelated slower
or tied depots while rejecting selected-route resonance/faster-than-core cases;
and unchanged forced CLz balance. No MRT/MTT/MRN, accumulation, F, MLMA, DSL or
D1–D7 deferred implementation entered M0C.

The saved R1 logs confirm observable 317/317, terminal 10/10 and adapters
242/242 collected/passed: **569 passed**, zero skipped/deselected, all exits 0.
Publication closeout reran git diff --check, check_notes_lifecycle.py through
the canonical om_env command and git status --short successfully. The only
authorized publication paths are core/metrics/ltimetrics.py,
tests/test_ltimetrics_terminal_mode.py, tests/test_ltimetrics_observable.py and
this roadmap. The fetched origin/main baseline was
2bcbda09a57eb9a5091584acf235e06cfb5d7b24. The author authorized publication via
codex/metrics-m0c-closeout and fast-forward-only promotion to main, subject to
an unchanged remote baseline; no M1 execution is authorized.

### Ready-to-use M1-only execution prompt — REQUIRES SEPARATE AUTHOR AUTHORIZATION

This prompt defines the next authorized boundary; saving it does not start M1.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Execute ONLY M1 — MRT from doc/pyxcybsim_next_product_stage_roadmap.md,
using .github/prompts/action-execute-roadmap-phases.prompt.md.
Do not execute M2 or later phases. Prerequisites: M0 PASS / COMPLETE /
AUTHOR APPROVED; author's acceptance of the M0C implementation closeout;
separate explicit author authorization for M1. If missing, stop before edits.

Read and follow AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md (planning context only),
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (secondary context only),
doc/guia_operativa_agentes_pyxcybsim.md,
doc/guia_prompt_files_copilot_codex.md, and the latest canonical roadmap.

Fetch origin; inspect live branch, HEAD, origin/main and git status --short.
M0C execution began and ended on main at published baseline
2bcbda09a57eb9a5091584acf235e06cfb5d7b24, with four implementation/review files
left uncommitted. Do not assume that is still the M1 publication state.
Identify the reviewed/published M0C revision and inspect intervening changes.
Reconcile Metrics, tests, scientific references and approved contracts, or
stop on a mismatch. Unexplained/unrelated local work is a blocker. Never reset,
clean, stash, merge, rebase, discard or overwrite user work. Check core import
origin; use tools/agent/install_editable.py --no-deps only if required by the
worktree/import-origin rule. Managed escalation handles sandbox permissions.

Read M0.B–G in full, especially Q-04 and its regional extension, Q-07,
API-M and its internal helpers/exports, M0.E migration, M0.F oracles/tolerances,
M0.G approved D1–D7 deferrals, the 2026-10-03 M0 closeout, M0C closeout and M1.
Verify the tracked canonical sources, stopping on unexplained hash mismatch:
doc/CybSimPKMetrics.pdf
3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626
doc/MainRevisitingVd.pdf
409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435
Read both PDFs as scientific context, the corrected F1 locator map in
doc/CybSimPKMetrics_M0_corrections.md section 9,
doc/SituacionMetrics_actualizado.md and the Book Phase 9 gate in
doc/docsource_extension_external_layer.md. Do not edit these sources.

Editable M1 files only:
core/metrics/ltimetrics.py
core/metrics/moments.py
core/metrics/__init__.py
core/api.py
core/scenarios/experiment_specs/metrics.py
tests/test_metrics_mrt.py (M0-approved new sandbox test file)
tests/test_moments_extended.py
tests/test_moments_adaptive_tail.py
tests/test_moments_iv_bolus.py
tests/test_experiment_spec_metrics.py
tests/test_experiment_spec_nonlinear_hybrid.py
doc/pyxcybsim_next_product_stage_roadmap.md (M1 closeout/next prompt)
Stop and report before editing outside this set.

Read-only context: M0C tests/test_ltimetrics_observable.py and
tests/test_ltimetrics_terminal_mode.py; relevant unit/model/spec/runtime code;
experiments/VdStudy/ saved sources/results, especially
Vdis_LTIStraubeLymphFull.ipynb. Do not execute or modify these notebooks.
Preserve Lymph simulation and metric input, central free-drug observation,
Bcore_lymph_input/B_override, state ordering, initial bolus/dose-event semantics,
matrices, doses, datasets, figures and accepted results.

Mandatory M1 scope: distinguish MRT_system, MRT_y, MRT_y,system and MRT_u;
implement mathematical MTTi, MRNi and MRTi through MRT_partition_matrix.
Use exactly the approved API-M names/signatures/returns in M0.D:
MRT_system_matrix, MRT_observable_matrix, MRT_partition_matrix and MRT_moments.
Export these four new public functions from core.metrics and core.api only.
Keep _input_mean, _profile_moment_pair, _legacy_dynamic_moments and
_region_residence_balance internal in the existing owned modules.
Preserve M0C's scalar resolver and all legacy C/volume/input contracts.

Let d=B@uhat, s=sum(d), G=-K^-1. Preserve B/j/u/_u_direction and its L2
normalization; no effective-dose redesign. MRT_system=sum(Gd)/s;
MRT_observable=C G^2 d/(C G d), the impulse observable centroid. Do not
equate it with systemic residence without the approved elimination condition.
Reject invalid physical domains, unstable/singular K and undefined exposure.
The input centroid is separate from the spatial direction: bolus 0,
rectangle T/2, first_order 1/ka under the approved fixed-direction assumptions.

MRT_partition_matrix uses ordered, nonempty, disjoint, exhaustive regions of
one-based integer indices; reject boolean/noninteger/out-of-range/duplicate
or omitted states. For S and complement T, J=d_S+K_ST(Gd)_T,
E=sum(J), a=sum((Gd)_S): MTT=a/E, MRN=E/s, MRT=a/s. Internal regional
transfers are not entries. Count the external impulse at zero predose.
Return exactly the M0.D dictionary/array schema and region order. A
structurally unvisited region returns MTT=NaN, MRN=MRT=0, visited=False;
use positive connectivity, not an epsilon cutoff on a reachable small entry.
MRN may exceed one and is neither a probability nor Fabs. Preserve no-synthesis,
conserved amount, finite-residence assumptions. Do not build MLMA machinery.

MRT_moments must share its AUC/AUMC data and selected tail, expose approved
diagnostics/units and preserve time origin. Uncorrected output is MRT_y;
input_mrt correction requires assume_lti=True, origin t=0 and tail=True,
and returns MRT_y,system, not automatically MRT_system. Reject nonpositive
corrections and incompatible units. Follow exact API-M profile, tail and
method validation, including positive final sample and at least three valid
declining tail points. Trapezoid is finite-only and applies to c and t*c.
Preserve CL_moments/Vss_moments/VCLz_moments signatures, tuple order, units,
origin filtering, old tail fallback and established errors; stricter new
checks must not alter legacy APIs. Explain Vss_moments' existing MRTsys label.

Implement exactly M0.E delegation and additive provenance: mrt_matrix remains
central Cp impulse observable MRT; dynamic MRT/CL/Vss retain actual-window
trapezoids and dose validation via _legacy_dynamic_moments; non-dynamic
mrt_moments remains explicitly unsupported. Preserve grouping, outputs,
units, metadata keys, dataset semantics and validation. No new DSL kinds,
general-C DSL binding, parser/lowering/schema edits or deprecation warnings.

Independent acceptance: use M0.F T05–T08/T15/T18 and tolerance categories
A–E. Test amount/observable counterexamples and their restricted equality,
non-central input/C, scale and unit transforms, temporal centroids, valid/
invalid tails, finite/truncated windows and legacy tuples/errors. Verify
Q-07 input moments independently before adopting any example expectations;
revised source decimals are not oracles. Include jump-chain visit counts
and holding times, recirculation MRN>1, changed entry direction, multistate
regions, partition aggregation and unvisited/invalid partitions. The same
production helper must not be its own oracle. Preserve tolerances and report
conditioning, quadrature, truncation and tail-fit error separately.

Required canonical validation from the repository root in om_env:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_mrt.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
Inspect collection counts and skips/deselections. Adapter tests are sandbox,
not integration-only. Record exact commands, exits and log paths. Recheck
protected source hashes and unchanged VdStudy paths. Classify environment,
permission, API, scientific or production failures before changing code.

Exclusions: M2/M3/M4 algorithms, Rbar/R(t), Frel/Fabs, all D1–D7 deferred
capabilities, MRT/accumulation production modules, MLMA components, regional
tracking infrastructure, Modelica mechanisms and multilayer execution.
MTTi/MRNi/MRTi mathematics is mandatory and is not excluded by that MLMA
boundary. No model/spec/dataset/generated/PDF/book edits; no R/PKNCA,
OpenModelica/FMU, LLM, book build or VdStudy notebook execution. No commits,
push, merge, rebase or promotion; leave validated work for author review.

On successful M1 acceptance, update only this canonical roadmap's closeout
and next handoff with inspected/changed files, implemented/preserved contracts,
independent evidence, commands/exits/logs, counts/skips, residual risks and
final Git state. Write a complete M2-only ready-to-use prompt bounded by the
approved M0 contracts. Re-read the saved roadmap and STOP. M2 requires separate
explicit author authorization; automatic continuation is forbidden.
```

### M1 implementation closeout — 2026-10-04

**PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.** Executed only
M1 under the author's explicit `stop_after_each_phase` authorization, including
the mandatory regional MTTi/MRNi/MRTi contract. M0 and M0C remain author approved;
D1–D7 remain AUTHOR APPROVED DEFERRAL. M2–M4 were not executed.

#### Ownership, inspected sources and changed files

Classification: implementation. Dominant layer: `core.metrics` structural LTI
and sampled moments; secondary layer: existing experiment-spec metric binding
and additive artifact provenance. Scientific authority is the approved M0.B–G,
API-M/M0.E/M0.F and corrected tracked PDFs. Python implementations are source;
no generated artifact or declarative source needed editing.

Inspected instruction/control sources: `AGENTS.md`,
`.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`,
`doc/guia_prompt_files_copilot_codex.md`, `doc/documentation_lifecycle.md`,
`.github/prompts/action-plan-roadmap.prompt.md`,
`.github/prompts/action-execute-roadmap-phases.prompt.md`,
`.github/prompts/flow-metrics-lti.prompt.md` (dominant),
`.github/prompts/flow-pknca.prompt.md` (sampled context only), and this roadmap,
including M0.B–G, Q-04/regional extension, Q-07, M1 and M0C closeouts.

Inspected scientific/editorial sources: `doc/CybSimPKMetrics.pdf`,
`doc/MainRevisitingVd.pdf`, `doc/CybSimPKMetrics_M0_corrections.md`,
`doc/SituacionMetrics_actualizado.md`, and
`doc/docsource_extension_external_layer.md`. Relevant PDF equations and context
were read through text extraction; their printed example decimals were not
acceptance oracles. Read-only extraction evidence is in
`notes/agent-runs/2026-10-04/m1_f1_read_090939.log` and
`notes/agent-runs/2026-10-04/m1_f2_read_091001.log` (both exit 0).

Inspected production/regression sources: all nine changed files below; existing
`tests/test_moments_extended.py`, `tests/test_moments_adaptive_tail.py`,
`tests/test_moments_iv_bolus.py`, `tests/test_ltimetrics_observable.py`,
`tests/test_ltimetrics_terminal_mode.py`; saved sources under
`experiments/VdStudy/`, especially `Vdis_LTIStraubeLymphFull.ipynb` and
`results/readme.md`; and `models/models_py/straubeLTI_lymph.py` for the protected
input/observable regression fixture. Canonical validation wrapper behavior and
the existing unit/tail helpers were inspected before reuse.

Changed files (the complete editable result):

- `core/metrics/ltimetrics.py`: structural MRTs, regional balance, input mean.
- `core/metrics/moments.py`: shared strict profile moments, MRT and legacy adapter helper.
- `core/metrics/__init__.py` and `core/api.py`: exactly four new API-M exports.
- `core/scenarios/experiment_specs/metrics.py`: approved delegation and provenance.
- `tests/test_metrics_mrt.py`: new sandbox M1 scientific and compatibility cases.
- `tests/test_experiment_spec_metrics.py` and
  `tests/test_experiment_spec_nonlinear_hybrid.py`: adapter evidence.
- `doc/pyxcybsim_next_product_stage_roadmap.md`: this closeout and next prompt.

No other production/test/document file was changed. In particular, existing
moments, observable and terminal-mode regression files were run without edits.

#### Implemented contracts and independent evidence

Exactly `MRT_system_matrix`, `MRT_observable_matrix`, `MRT_partition_matrix`
and `MRT_moments` are new public functions in both facades, with the approved
signatures. `_input_mean`, `_profile_moment_pair`, `_legacy_dynamic_moments`
and `_region_residence_balance` remain internal to the two existing modules.
No `mrt.py`, accumulation module or additional public helper was created.

With `d=B@uhat`, `s=sum(d)`, `G=-K^-1`, the amount/balance MRT is
`sum(Gd)/s`; the impulse observable centroid is `CG^2d/(CGd)`. Positive,
stable, conserved-amount subsystem checks reject synthesis/traps/invalid
inputs rather than using a pseudoinverse. M0C observable selection and spatial
input-direction conventions are preserved. Analytic scalar, diagonal and
two-state oracles establish unequal observable/amount MRTs and the restricted
proportional-loss-observation equality, noncentral input, noncentral/compound
C, direction scaling, and compatible time-coordinate transformations.

Regional outputs preserve ordered one-based partitions and exactly the eight
approved keys. For each region, boundary entries include the external impulse
and `K_ST*g_T`, but exclude internal transfers. `MTT=a/E`, `MRN=E/s`,
`MRT=a/s` and `sum(MRT)=MRT_system`. Positive graph connectivity determines
visitation: an entry of order 1e-20 remains visited; a structurally unvisited
region retains NaN MTT, zero MRN/MRT and `visited=False`. Invalid empty,
overlapping, incomplete, boolean, fractional and out-of-range partitions fail.

Independent T18 evidence includes the two-state jump chain with departure
rates 4 and 5 and transition probabilities p=3/4, q=4/5: expected visits are
`(1,p)/(1-p*q)` or `(q,1)/(1-p*q)` for the two entry directions, and mean
holding times are 1/4 and 1/5. This proves recirculation MRN>1 without interpreting
MRN as a probability or Fabs. Three-state regional recurrences verify multistate
regions, aggregation and internal-transfer exclusion. Separate augmented ODE
integration accumulates amounts and boundary flows; solver refinement and a
45-time-unit horizon agree within the independent numerical error budget.
These fixtures have modest matrix condition numbers (below 11); production
regional helpers are not used to construct their acceptance expectations.

Sampled MRT shares one AUC/AUMC integration and one selected tail. Finite
windows retain their actual origin/horizon. Trapezoids of c and t*c are only
available with `tail=False`; LULD uses the approved fraction/adaptive fit.
Infinite-horizon requests reject nonpositive final samples, inadmissible
declining fits and fewer than three valid tail points. An explicit
`input_mrt` correction requires `assume_lti=True`, t=0, tail=True, compatible
units and positive corrected centroid. Uncorrected output is MRT_y; corrected
output is MRT_y,system. Neither is silently renamed amount MRT_system.

Q-07 input-centroid evidence performed in M1: an atom at zero has mean 0;
analytic integrals of q=1/T on [0,T] give unit area and first moment T/2;
integrals of q=ka*exp(-ka*t) on [0,infinity) give unit area and first moment
1/ka. Independent quadrature covers multiple T and ka. Rectangular infusion
responses with k=log(2)/8 and T=2,4 are independently integrated by piecewise
quadrature and an augmented ODE that stops forcing exactly at T. Refined solver
settings, dose balance and truncation at T+40/k validate the centroids before
using them as expectations. Sampled step refinement 0.1 to 0.05 reduces the
error, bounded by 2e-4. First-order convolution includes ka below, equal to
and above k (the coincident-rate limit is t*exp(-t)); refinement 0.04 to 0.02
gives error below 1e-4. No Rbar/R(t) infusion values were certified: the
remaining Q-07 accumulation numerical gate belongs to separately authorized M2.

M0.F coverage: T05–T08, T15, T18 and applicable T16 diagnostics. Category A
well-conditioned matrix cases use rtol 1e-10 and atol 1e-12 times the output
scale. Category B ODE/quad budgets are separate (regional comparison 2e-8,
with solver tolerances tightened from 1e-8 to 1e-10). Category C uses analytic
segment antiderivatives and explicit grid refinement, including truncated
windows and the legacy t*c rule. Category D checks independent exponential
tail integrals and extrapolation burdens; category E independently centers
the log-linear regression. No all-purpose tolerance broadening or PDF decimal
matching was used. The new suite also asserts exact export signatures,
invalid domains, one shared moment calculation, tail selection, unit errors,
legacy fallback/tuple behavior and saved lymph input/observable conventions.

#### Compatibility and declarative migration

CL_moments, Vss_moments and VCLz_moments signatures, numerical paths, tuple
order, origin filtering and historical tail fallback remain unchanged.
Vss_moments tuple position 4 retains the observable centroid minus infusion
correction; its legacy `MRTsys` label is clarified without relabeling the value
as true amount MRT. M0C explicit-C behavior and existing observable/terminal
contracts pass their unchanged regressions.

Existing `mrt_matrix` delegates its central Cp, selected-channel impulse H1/H0
to MRT_observable_matrix while retaining its old AUC guard, positive-result
validation, metric name and infinite structural horizon. Dynamic MRT/CL/Vss
delegate to `_legacy_dynamic_moments`, which preserves the actual finite
window and exact former trapezoids of c and t*c, dose validation, errors,
grouping, outputs and units. Non-dynamic `mrt_moments` remains explicitly
unsupported. Binding spies supplement independent numerical oracles.

Only additive artifact metadata records estimand, method, actual horizon,
correction, observable/input identity and compatibility path. No dataset
column, existing metadata value, DSL kind, syntax, parser, validator, lowering,
schema or general-C DSL binding changed.

#### Validation commands, counts and logs

All commands ran from this checkout. Conda's default sandbox failed its
environment-directory write probe; this was classified as an environment/
Windows permission issue. Managed escalation ran the same canonical commands
successfully; no project repair or permission weakening was used. Import
origin resolves `core` to this checkout, so no editable reinstall was required.
Logs below are relative to `notes/agent-runs/2026-10-04/`.

```powershell
# V1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_mrt.py
# V2
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
# V3
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
# V4
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
# V5
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

| Run | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| V1 final | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_092652.log` |
| V2 | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._092545.log` |
| V3 final | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_092900.log` |
| V4 | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_092741.log` |
| V5 | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_092749.log` |
| V1 initial | 115 | 115 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_092357.log` |
| V1 added edge cases, before repair | 122 | 51 | 1 | 0 | 0 | 1 | `pytest_sandbox_tests_test_metrics_mrt.py_092614.log` |
| V3 initial | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_092424.log` |

The intermediate failing V1 run stopped after its first failure (70 cases not
run, not reported as skips; one ComplexWarning). A new invalid-complex-input
test exposed conversion discarding an imaginary component before validation.
This was a new M1 production validation defect, repaired by checking raw K/B
before legacy unit stripping, without changing shared legacy conversion.
The final 122-case run and adapter rerun pass after that repair. Final unique
required selections total **746 passed, 0 failed, 0 skipped, 0 deselected**.
`git diff --check` and notes lifecycle finish with exit 0; lifecycle reports
`PASS: notes lifecycle policy satisfied`. Git/lifecycle checks have console
evidence and no separate log file. No optional-runtime skip is claimed as a pass.

#### Protected sources, residual risks and final Git state

Tracked SHA-256 before and after implementation:

- `doc/CybSimPKMetrics.pdf`:
  `3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626`.
- `doc/MainRevisitingVd.pdf`:
  `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435`.

All 42 tracked `experiments/VdStudy/` file hashes were checked unchanged.
The principal notebook SHA-256 remains
`c3cd00e4fb0bda7498dd76d097bdbdb25fcb9cfc651874bb6684859d872536d4`.
Protected-path `git diff --exit-code` also returned 0 for VdStudy, both PDFs,
the three scientific/editorial Markdown sources and the unchanged observable/
terminal test files. Simulation/metric input direction, central free-drug C,
Bcore_lymph_input/B_override, state order, initial bolus/dose events, doses,
matrices, datasets, figures and accepted results are preserved. No VdStudy
notebook was executed. Evidence for the lymph fixture is static source reading
and Python matrix tests, not a new study simulation or external-runtime run.

Residual limits: complete fixed-direction convolution, correct conserved-amount
coordinates and physical input/observable interpretation remain caller/model
assumptions; samples alone cannot prove them. Tail estimates remain sensitive
to fit selection and extrapolation burden, despite explicit diagnostics and
rejection of invalid tails. Extreme ill-conditioning/underflow is not certified
by well-conditioned fixtures. Only the requested focused selections ran, not
the entire repository suite. R/PKNCA, OpenModelica/FMU, LLM providers, book
builds and VdStudy execution were excluded. D1–D7 are untouched. Remaining
Q-07 accumulation validation is deferred to M2, not declared resolved by M1.

Documentation lifecycle: this canonical roadmap owns the closeout; run logs
are operational evidence. MRT distinctions, regional examples and validated
input-centroid teaching material are BOOK_CANDIDATE only. Book Phase 9 remains
gated by M4/Metrics code readiness and separate author approval under
`doc/docsource_extension_external_layer.md`; no book source was edited.

`git fetch origin` established the actual initial state: branch `main`, HEAD
and origin/main both `9db9cd1c10dc184107f6910423886ba1e6fe14da`, commit
`Complete Metrics M0C explicit observable support`, clean working tree.
No intervening remote changes required reconciliation. Final branch and both
refs remain the same. The nine listed files are left unstaged for author
review (eight modified tracked files and the new untracked MRT test file);
the index has no changes. No staging, commit, push, reset, clean, stash, merge,
rebase, promotion or user-work overwrite occurred. The saved roadmap was
reread after closeout. Execution stops here.

### M1 bounded author-review cleanup — 2026-10-04

**PASS / CLEANUP VALIDATED / FINAL AUTHOR APPROVAL PENDING.** This is
maintenance of the reviewed M1 implementation, not a new scientific phase.
The author reported no blocking scientific/architectural defect and accepted
the formulations, independent oracles, sampled MRT and compatibility paths
subject to these two minor cleanups. Only `core/metrics/ltimetrics.py` and
this roadmap were edited in this cleanup; the existing nine-file M1 working
tree is preserved unstaged. M2 remains **NOT STARTED**.

Retained module-level `collections.abc.Sequence` and removed the redundant
later `typing.Sequence` import before `detect_flipflop_matrix`. Added a
two-line comment explaining that `_region_residence_balance` intentionally
retains unused `eps` in its approved signature while strict positivity
preserves arbitrarily small reachable flows. No region/depot validation,
formula, unit, API, independent oracle or scientific assumption changed.
The reviewed production method remains the continuous LTI resolvent/linear
solve; independent probabilistic/holding-time/ODE/rational/Q-07 evidence is
unchanged. No MLMA infrastructure was added.

The adapter is byte-for-byte unchanged from the reviewed M1 working tree:
`mrt_matrix` still delegates to MRT_observable_matrix (MRT_y,system, central
Cp, structural impulse/infinite horizon); dynamic `mrt_moments` still
delegates to _legacy_dynamic_moments (MRT_y, endpoint trapezoids, actual
finite window, no tail/input correction). Non-dynamic `mrt_moments` remains
unsupported. Generic historical supported-metrics wording is untouched.

Inspected the saved instruction layers, Metrics flow/executor prompts,
ltimetrics import/helper/depot context, the saved M1 closeout/handoff and
fresh validation logs. The five exact V1–V5 commands recorded in the M1
closeout above were rerun sequentially through tools/agent/run_tests.py in
om_env with managed escalation. Logs below are relative to
`notes/agent-runs/2026-10-04/`.

| Run | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| V1 cleanup | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_105252.log` |
| V2 cleanup | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._105316.log` |
| V3 cleanup | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_105325.log` |
| V4 cleanup | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_105348.log` |
| V5 cleanup | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_105357.log` |

Total: **746 passed / 0 failed / 0 skipped / 0 deselected**, exactly unchanged
from pre-cleanup validation. No new tests or changed acceptance tolerances.
`git diff --check`, `git status --short` and
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
complete with exit 0 (console evidence; no separate logs). Lifecycle reports
`PASS: notes lifecycle policy satisfied`. The saved roadmap was reread.

Successful `git fetch origin` found no upstream advancement: branch `main`,
HEAD and origin/main remain `9db9cd1c10dc184107f6910423886ba1e6fe14da`
(`Complete Metrics M0C explicit observable support`). Initial/final short
status retains the same eight modified tracked files and one untracked
`tests/test_metrics_mrt.py` listed in the M1 closeout; the index is unchanged.
A before/after SHA-256 inventory of 54 paths confirms that only the two
cleanup targets changed, preserving the other seven M1 files, both scientific
PDFs, all 42 tracked VdStudy files and the book roadmap. No book file or
repository, including `simulation_books`, was edited. No staging, commit,
push, merge, rebase, reset, clean, stash, discard or promotion occurred.

The new [SF-PK-01 editorial requirement](#sf-pk-01) is recorded below and
carried into the M2 prompt and ongoing handoff. It authorizes no book work.
Existing M1 residual assumptions/limits remain unchanged; no new scientific
risk was introduced. No external runtime, VdStudy notebook or book build ran.
Stop here pending final author approval; M2 requires separate authorization.

<a id="sf-pk-01"></a>

### AUTHOR EDITORIAL REQUIREMENT — PyxCybSim Scientific Foundations appendices

**Current fulfillment (2026-10-05): SF-PK-01 — IMPLEMENTED / COMPLETE / AUTHOR
APPROVED.** Book Phase 9 and its bounded P9-R1 revision fulfill this requirement
through Appendix A, **Scientific Foundations of PK Metrics**, in
[simulation_books commit cad0f20f7825455d9ce9c659abf77ec6ca3a34f7](https://github.com/mpradovelasco/simulation_books/commit/cad0f20f7825455d9ce9c659abf77ec6ca3a34f7).
Accepted PDF: 452 pages, 6,835,977 bytes; SHA-256
`3a437498b5362575e6653a8594ad25f4019d873cb34951fa54d5b69ef6157238`.
The [book roadmap](docsource_extension_external_layer.md) records the initial
failed review, resolved P9-R1 blockers, successful independent focal re-review,
author acceptance and publication. The following origin and later M1–M4
carry-forward statements are preserved as historical evidence, superseded by
this fulfillment record; no Metrics scientific decision is reopened.

**SF-PK-01 — NOT YET IMPLEMENTED / future book work.** Recorded at the
author's explicit request on 2026-10-04 during bounded M1 review cleanup.
This is a durable editorial requirement, not authorization to edit the book
or start another scientific phase.

The PyxCybSim book shall end with a dedicated block of **Scientific Foundations
appendices**. The initial required appendix/chapter in that block is
**Scientific Foundations of PK Metrics**. It must be pedagogically
self-contained, providing a comprehensive, clear scientific explanation of
the PK metrics actually implemented by PyxCybSim, beyond API documentation.

Required content and authority:

1. Use corrected canonical `doc/CybSimPKMetrics.pdf` as the primary scientific
   source for PK-metric theory, and current PyxCybSim code/tests as authority
   for the exact implemented software surface and semantics. Respect
   `doc/CybSimPKMetrics_M0_corrections.md` and approved M0 dispositions; do not
   reintroduce superseded M0 errors or present deferred metrics as implemented.
2. Explain definitions, assumptions, dimensional interpretation, observable
   dependence, input dependence, matrix/exact and sampled/NCA formulations,
   applicability and limitations of the implemented metrics. Clearly
   distinguish `MRT_system`, `MRT_y`, `MRT_y,system`, `MRT_u`, `MTTi`, `MRNi`
   and `MRTi`.
3. Derive MTTi/MRNi/MRTi and `MRT_partition_matrix` in detail from the
   continuous-time LTI formulation used in production, stating the positive,
   conserved-amount, transient/finite-residence and partition assumptions:

   ```text
   d = B @ uhat
   s = 1^T d
   G = -K^-1
   g = G d

   J_i = d_S + K_ST g_T
   E_i = 1^T J_i
   a_i = 1^T g_S

   MTTi = a_i / E_i
   MRNi = E_i / s
   MRTi = a_i / s = MTTi * MRNi
   sum_i MRTi = MRT_system
   ```

   Explain the external impulse at zero predose as an entry, the roles of
   region S and complement T, and the distinct time/amount/count dimensions.
   The product identity applies to visited regions; structurally unvisited
   regions retain MTT=NaN, MRN=0, MRT=0, rather than evaluating NaN*0 or
   replacing undefined MTT by zero. An arbitrarily small positive reachable
   flow remains reachable.
4. Derive the relationship with the probabilistic embedded jump chain. For
   singleton states use the repository's column-origin convention
   `k_{i->j}=K[j,i]`, exit/holding rate `lambda_i=-K[i,i]` and mean holding
   time `1/lambda_i`. Derive transient jump probabilities
   `Q[j,i]=K[j,i]/lambda_i` for j!=i (Q[i,i]=0), including the missing column
   probability as exit from the declared subsystem. Explain
   `N=(I-Q)^-1` as the expected-visit fundamental matrix, its orientation,
   and the initial entry distribution `d/s`. Relate expected visits to MRNi,
   mean holding time per visit to MTTi, and expected total residence
   contribution to MRTi under the stated singleton assumptions.
5. Explain recirculation and why MRNi can exceed one. Distinguish expected
   visit counts from first-hit probabilities and Fabs. Treat multistate
   regions carefully: internal transitions are not new regional entries,
   regional MRN is not generally the sum of state MRNs, and regional transit
   time per visit must follow the true boundary-entry balance.
6. Explain the methodological relationship among production's exact
   continuous-time resolvent/linear solve, the embedded-chain/fundamental-
   matrix scientific interpretation, and independent validation by closed
   rational examples, quadrature and/or ODE integration. Production does not
   numerically integrate trajectories to obtain MTTi/MRNi/MRTi: `-K^-1`
   represents their temporal integrations exactly. Preserve the independent
   triangulation through geometric visit counts, exponential holding times,
   continuous-time ODE integration, multistate rational examples and Q-07
   quadrature/refined ODE checks. These interpretations and validation
   methods do not imply an MLMA infrastructure port.

**Mandatory carry-forward:** retain SF-PK-01 in each subsequently authorized
M2/M3/M4 closeout and next-phase prompt, and explicitly carry it into the
eventual Metrics-to-Book transition and the appropriate authorized PyxCybSim
book planning/writing phase. A successor handoff must link this record and
preserve its NOT YET IMPLEMENTED status until the book work is actually
performed and accepted. Recording or forwarding it grants no book execution
authorization. `doc/docsource_extension_external_layer.md` remains the book
roadmap authority with its existing readiness/author gates unchanged.
Neither that file, `simulation_books`, nor book sources are edited by this
M1 cleanup.

### M1 author approval and publication closeout — 2026-10-04

**M1 — MRT, including MTTi / MRNi / MRTi / MRT_partition_matrix:
PASS / COMPLETE / AUTHOR APPROVED.** The author explicitly accepted the
reviewed implementation and minor cleanup and authorized its publication.
The earlier review-pending/unstaged closeouts above are historical evidence;
this approval supersedes their pending status. M2 is **READY FOR SEPARATE
AUTHOR AUTHORIZATION / NOT STARTED**. No M2 algorithm or book work is authorized.

Classification: validation/publication and canonical documentation maintenance.
Inspected the complete saved nine-file M1 diff, including the new MRT tests,
exports, adapter and roadmap, against the approved scope. No unrelated changes
were present. Only this roadmap needed a closeout edit; production/tests stay
as reviewed. Exactly the four API-M exports and all seven MRT distinctions
remain intact. Regional production uses `solve(-K,d)` and true boundary entry
balance, not trajectory integration; MRN counts expected visits (possibly >1),
excludes internal regional transfers, preserves positive reachability without
an epsilon cutoff and retains NaN/0/0 for unvisited regions. The approved
product identity for visited regions and partition sum are unchanged; no MLMA
infrastructure was added. Both minor review cleanups remain present.

Independent embedded-chain/geometric counts, holding times, rational regional
examples, ODE integration and quadrature remain acceptance oracles independent
of production. Q-07 M1 evidence certifies input-centroid obligations only;
M2 accumulation obligations remain open. M0C explicit C, central compatibility,
B/j/u/_u_direction, effective-dose scaling, terminal/forced CLz and selected-
route flip-flop scientific meanings are preserved. Sampled corrected MRT is
MRT_y,system only under the approved LTI/full-horizon/origin assumptions,
not automatically MRT_system; legacy CL/Vss/VCLz signatures, tuples and
fallbacks are unchanged. The reviewed matrix and dynamic declarative
delegations, finite/infinite horizons, central binding and explicitly
unsupported non-dynamic MRT path are unchanged; no DSL/schema work occurred.

Reran the exact V1–V5 canonical commands recorded above in om_env. Logs below
are relative to `notes/agent-runs/2026-10-04/`.

| Run | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| V1 publication | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_110458.log` |
| V2 publication | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._110526.log` |
| V3 publication | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_110539.log` |
| V4 publication | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_110603.log` |
| V5 publication | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_110618.log` |

Total remains **746/746 passed; 0 failures, skips or deselections**. Protected
PDF SHA-256 values match those recorded above; all 42 tracked VdStudy hashes
are unchanged. SF-PK-01, including Scientific Foundations of PK Metrics and
its M2/M3/M4 and eventual Metrics-to-Book carry-forward, remains NOT YET IMPLEMENTED.
No book source/repository or book roadmap was edited. Existing scientific
assumptions and residual limits remain as recorded; no broader runtime
validation is claimed. `git diff --check`, `git status --short` and the
canonical notes-lifecycle command completed with exit 0 (console evidence;
lifecycle PASS). Staged-set/check/stat inspection remains required before commit.

Fetched baseline: `main`, HEAD=origin/main=
`9db9cd1c10dc184107f6910423886ba1e6fe14da`,
`Complete Metrics M0C explicit observable support`. A sandbox FETCH_HEAD
permission failure was resolved by managed escalation without changing work.
Publication is authorized on `codex/metrics-m1-closeout` with commit message
`Complete Metrics M1 MRT and regional residence metrics`, containing only
the nine files listed in the M1 closeout. Main promotion must be fast-forward
only after another fetch confirms the same origin/main baseline. The commit
containing this approval is the M1 publication reference; final local/remote
SHA equality and clean status are verified after push in the execution report.
No merge commit, squash, rebase, force push or history rewrite is authorized.
Stop after publication; automatic continuation is forbidden.

### Historical ready-to-use M2-only prompt — executed under separate author authorization

The following is a future execution prompt, not authorization from M1. M1 is
author approved; the author must separately request M2. It deliberately does
not execute or approve M3/M4.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Execute M2 — Accumulation Rbar / R(t), and M2 only, from
doc/pyxcybsim_next_product_stage_roadmap.md using
.github/prompts/action-execute-roadmap-phases.prompt.md.
This prompt may be used only with explicit author acceptance of M1 and
separate M2 execution authorization. Verify that authorization; otherwise
stop. Do not infer M1 acceptance from its PASS validation status.
M0 and M0C are PASS / COMPLETE / AUTHOR APPROVED. Preserve all M1 contracts
and M0C explicit-C behavior. D1–D7 remain AUTHOR APPROVED DEFERRAL.
Do not execute M3 or M4, and do not automatically continue after M2.

M1 publication reference: codex/metrics-m1-closeout, commit message
"Complete Metrics M1 MRT and regional residence metrics", based on
9db9cd1c10dc184107f6910423886ba1e6fe14da. The author-approved publication
requires main and origin/main to equal that closeout commit with a clean
working tree. Fetch origin and report actual branch, HEAD, origin/main
and git status --short. Locate the author's accepted M1 version and reconcile
all intervening changes affecting Metrics/tests/scientific sources/contracts.
The author must establish which reviewed M1 state is the M2 baseline if it
is not yet published. Stop on unresolved provenance mismatch or unrelated
local work. Never reset, clean, stash, discard, overwrite, merge or rebase it.
Check imports resolve to this checkout; use tools/agent/install_editable.py
in om_env only when required by the worktree/import-origin rule.

Read AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (sampled/NCA context only),
doc/guia_operativa_agentes_pyxcybsim.md,
doc/guia_prompt_files_copilot_codex.md and the saved canonical roadmap.
Read M0.B–G, Q-01/Q-02/Q-05/Q-06/Q-07, API-R, tolerance/oracle contracts,
M0C and M1 closeouts and M2 in full. Do not redesign approved signatures.
Read and preserve SF-PK-01, "AUTHOR EDITORIAL REQUIREMENT — PyxCybSim
Scientific Foundations appendices", in this roadmap. It remains NOT YET
IMPLEMENTED / future book work; no book editing is authorized by M2.
Canonical record: doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01.
Read both tracked scientific PDFs and the corrections/current-situation/book
roadmap sources as read-only context. Verify before and after work:
doc/CybSimPKMetrics.pdf SHA-256
3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626
doc/MainRevisitingVd.pdf SHA-256
409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435
Stop on unexplained hash mismatch. Do not edit the PDFs,
doc/CybSimPKMetrics_M0_corrections.md, doc/SituacionMetrics_actualizado.md or
doc/docsource_extension_external_layer.md.

Only these files are editable in M2:
core/metrics/ltimetrics.py
core/metrics/moments.py
core/metrics/__init__.py
core/api.py
core/scenarios/experiment_specs/metrics.py (only necessary compatibility)
tests/test_metrics_accumulation.py (new, sandbox-marked)
tests/test_metrics_mrt.py
tests/test_moments_extended.py
tests/test_moments_adaptive_tail.py
tests/test_moments_iv_bolus.py
tests/test_experiment_spec_metrics.py
tests/test_experiment_spec_nonlinear_hybrid.py
doc/pyxcybsim_next_product_stage_roadmap.md
Stop and report before editing elsewhere. Prefer the smallest coherent set.
Read but do not modify tests/test_ltimetrics_observable.py,
tests/test_ltimetrics_terminal_mode.py and experiments/VdStudy/, especially
Vdis_LTIStraubeLymphFull.ipynb. Preserve simulation=metric input direction,
central free-drug C, Bcore_lymph_input/B_override, state ordering, initial
bolus/dose events, doses, matrices, datasets, figures and accepted results.
Do not execute VdStudy notebooks.

Implement exactly these new public functions in their existing owned modules
and export exactly these four additions through core.metrics and core.api:

Rbar_matrix(K, B, V1=None, *, tau, C=None, central_idx=None,
            input_kind="bolus", t_inf=0.0, ka=None,
            u=None, j=1, eps=1e-12)
R_matrix(K, B, V1=None, *, tau, phase, C=None, central_idx=None,
         input_kind="bolus", t_inf=0.0, ka=None, side="right",
         u=None, j=1, eps=1e-12)
Rbar_moments(t, c, tau, *, mode="single_dose", t_ss=None, c_ss=None,
             method="luld", tail=True, tail_method="fraction",
             tail_fraction=0.75, tail_fraction_grid=None, min_tail_points=3,
             max_auc_extrap_fraction=None, max_aumc_extrap_fraction=None,
             assume_lti=False, steady_state=False, return_info=False)
R_from_profiles(t, c, t_ss, c_ss, tau, phase, *, method="luld",
                side="right", steady_state=False, return_info=False)

Keep internal in moments.py:
_moment_interval(t, c, a, b, *, moment_order=0, method="luld")
_profile_at_phase(t, c, phase, *, method="luld")
Keep internal in ltimetrics.py:
_single_dose_response(K, d, C, t, *, input_kind, t_inf, ka)
_periodic_response(K, d, C, tau, phase, *, input_kind, t_inf, ka, side)
_first_dose_auc(K, d, C, tau, *, input_kind, t_inf, ka)
Reuse accepted M1 internals without changing legacy numerical behavior.
No mrt.py, acc.py, accumulation.py or other new production module.

Rbar is AUC_single(0,infinity)/AUC_single(0,tau) for repeated identical
administration. R(phase) is y_ss(phase)/y_single(phase), using the same input,
observable, origin and phase side. It is not a ratio of separately timed
maxima or arbitrary cycle extrema. Establish the geometric-series solution
with exp(K*tau) and the correct I-exp(K*tau) sign; use stable solves/
exponentials or equivalent augmented algebra. Never substitute a finite
arbitrary number of doses for exact steady state. MRT/terminal-half-life
approximations are not default or new public APIs.

Support precisely one fixed spatial direction and normalized temporal input:
bolus delta(0), t_inf=0, ka=None;
infusion 1/T on [0,T], 0<T<=tau, ka=None;
first_order ka*exp(-ka*t), ka>0, t_inf=0, retaining infinite support.
Reject incompatible extra shape parameters. Treat the first-order auxiliary
filter as internal input algebra, not extra PK subsystem amount. Handle
coincident rates continuously, including ka equal to a disposition rate.
No T>tau rectangles, rectangle-into-depot option, arbitrary trajectories or
independent multichannel time shapes. Known F cancels as amplitude; R does
not identify F. Preserve API-C central/C selection and existing u/j semantics.
Low-level matrix tau/phase/t_inf/ka are finite numbers in K's time coordinate;
reject quantity-valued temporal parameters rather than stripping units.

Require tau>0, phase in [0,tau], valid side and positive denominators.
For bolus endpoints use 0/right=0-plus and tau/left=tau-minus; reject the
opposite endpoint/side combinations. Never wrap tau to zero. Either side
agrees inside the continuous open cycle. Profile endpoints follow API-R's
same conventions and caller-supplied post-dose/start, pre-dose/end alignment;
reject unresolved jumps and insufficient coverage. No baseline subtraction
or inferred steady state. Do not convert an undefined ratio into zero or a
plausible finite value, or reject a positive scaled signal by an arbitrary
absolute signal cutoff.

Rbar_moments single_dose requires assume_lti=True, t starting at zero,
coverage through tau, method=luld, tail=True and no second profile. Its
numerator uses the complete provided single-dose profile plus admissible
tail; its denominator integrates exactly [0,tau] without a tail. The explicit
assumption includes repeatable dose, direction and temporal shape. Reject
missing coverage/tail, not silently a finite-AUC substitute.
observed_cycles requires t_ss/c_ss, steady_state=True and tail=False. Both
aligned profiles cover [0,tau] and use the same method on that precise
interval. It is a descriptive ratio with matched-administration assertions,
not an inferred infinite exposure; no LTI assertion is required.
R_from_profiles similarly requires steady_state=True and matched full-cycle
coverage, evaluates the same phase and never predicts a second profile.

Use enclosing-segment interpolation at off-grid tau/phase: exponential on
positive falling LULD segments, linear otherwise; linear for trapezoid.
Integrate clipped segments with the same rule. Preserve legacy trapezoidal
AUMC's t*c endpoint rule. No nearest-grid rounding, omitted partial segment,
left extrapolation, fabricated missing data or post-coverage values.
Use shared profile/tail infrastructure. New infinite estimators require a
positive final sample and an admissible declining fit with >=3 valid points;
preserve legacy silent-tail behavior only in legacy APIs. Sampled paired
profiles require compatible time/output units and reject partial/mismatched
units. Convert to common coordinates; numeric tau/phase use those coordinates.
Return dimensionless floats, or (value, info) for requested profile diagnostics.
Info records estimand/mode, phase/side, numerator/denominator, method, actual
coverage, units, tail selection/burden and unverified caller assumptions.

No new declarative kinds or general-C DSL binding; no schema/parser/validator/
lowering/spec-source edits. Preserve all M1 adapter delegation and metadata,
existing names, dose validation, grouping, dataset columns and units. Any
necessary adapter change must only maintain approved compatibility; no new
independent scientific formula there.

Independently close the M2 part of Q-07 before accepting infusion accumulation
expectations. M1 validates input means 0,T/2,1/ka, not Rbar or R(t) decimals.
Use analytic scalar limits, independent single-dose piecewise quadrature,
periodic-cycle integration and an independently integrated linear ODE with
explicit infusion stopping times, dose balance, refinement and truncation
bounds. Include T->0, T=tau and coincident ka/disposition rates. The revised
PDF's printed decimals are not oracles. Do not widen into D1–D7.

Use M0.F T09–T13/T16 and categories A–E: analytic scalar/diagonal and
well-conditioned multistate cases first (rtol about 1e-10, atol about 1e-12
times output scale). Keep quadrature/solver/truncation/grid/tail error budgets
separate and justify refinements. Include bounded causal dose-sum oracles,
phase variation and peak/trough/extrema counterexamples, noncentral d and C,
input/observable scale invariance, units, off-grid boundaries, three input
shapes/limits, side/jump/zero-denominator failures, predicted versus observed
profile modes, missing assumptions/coverage, valid/invalid tails and unchanged
M1/legacy behavior. Do not validate a helper against itself or widen tolerances
to match source decimals. Add sandbox tests/test_metrics_accumulation.py.

Run from this checkout using canonical wrappers in om_env:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_accumulation.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_mrt.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
Record every relevant command, collected/passed/failed/skipped/deselected
counts, exit and log. Recheck protected-source hashes and unchanged VdStudy.
Classify failures before changing code. On Windows permissions/environment
failures use managed escalation with the same canonical command as needed.

Exclusions: M3/M4 algorithms, Frel/Fabs, D1–D7, MLMA/components/tracking/
multilayer execution, new model/spec/dataset/generated/PDF/book artifacts,
regimen/loading-dose prescription, optimization and approximation APIs.
No R/PKNCA, OpenModelica/FMU, LLM, book build or VdStudy notebook execution.
Do not stage, commit, push, merge, rebase or promote. Leave M2 for author review.

After successful M2 validation update only this roadmap with the complete
M2 closeout: inspected/changed files, implemented and preserved contracts,
Q-07 numerical evidence, independent oracles/tolerances, exact commands/counts/
exits/logs, protected-source checks, residual risks and final Git state.
Write a complete ready-to-use M3-only prompt bounded by approved API-F and
M0.G; writing that prompt does not authorize or execute M3. Carry SF-PK-01
with an explicit link to its canonical roadmap record into the M2 closeout
and M3 prompt, requiring the same in M3/M4 handoffs and the Metrics-to-Book
transition. Preserve the book roadmap's independent authority and gates.
Reread the saved
roadmap and STOP. M3 requires separate explicit author authorization.
```

### M2 implementation closeout — 2026-10-04

**PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.** Executed M2
only under explicit author authorization with `stop_after_each_phase`.
M0, M0C and M1 remain PASS / COMPLETE / AUTHOR APPROVED. M3/M4 are not
started; implementation validation is not author acceptance or publication.
D1–D7 remain AUTHOR APPROVED DEFERRAL, including public MRT/terminal
accumulation approximations (Q-02/Q-06), extrema search, and new DSL kinds.

#### Ownership, provenance and inspected files

Classification: implementation and validation. Affected layer: structural and
sampled `core.metrics`, plus its two public facades, isolated sandbox tests
and this canonical roadmap. Source of truth: approved M0.B–G/API-R/M0.F and
the M2 authorization. No generated or derived artifact requires a source edit.

`git fetch origin` exited 0. Actual initial state was branch `main`, HEAD and
origin/main both `1793005789e494446ec7fa51825cd93acdc9c432`, commit
`Complete Metrics M1 MRT and regional residence metrics`; `git status --short`
was empty. This matches the authorization provenance, with no intervening
changes to reconcile. Import-origin check (exit 0):

```powershell
conda run --no-capture-output -n om_env python -c "import sys, core.metrics.ltimetrics as l, core.metrics.moments as m; print(sys.executable); print(l.__file__); print(m.__file__)"
```

The interpreter is `C:/DesarrolloyDatos/Areas/Working/Python/om_env/python.exe`;
both modules resolve to this checkout. No editable reinstall, permission
workaround or environment repair was needed.

Inspected instruction/control sources: `AGENTS.md`,
`.github/copilot-instructions.md`, the `action-plan-roadmap`,
`action-execute-roadmap-phases`, `flow-metrics-lti` (dominant) and `flow-pknca`
(sampled context only) prompt files; `doc/guia_operativa_agentes_pyxcybsim.md`,
`doc/guia_prompt_files_copilot_codex.md`, `doc/documentation_lifecycle.md`,
and this roadmap, especially M0.B–G, API-R/API-F, M0C/M1 closeouts and SF-PK-01.
Inspected scientific/editorial sources: both protected PDFs,
`doc/CybSimPKMetrics_M0_corrections.md` (including final verification/remapped
locators), `doc/SituacionMetrics_actualizado.md` and the Book Phase 9 gate in
`doc/docsource_extension_external_layer.md`. Read-only `pdftotext` extraction
covered corrected F1 accumulation/context pp.32–43, input/infusion pp.47–52
and sampled context pp.67–70; F2 pp.8–9 preserves input/observable identities.
Printed infusion decimals were not used as expected values.

Inspected code: `core/metrics/ltimetrics.py`, `moments.py`, `__init__.py`,
`core/api.py`, and `core/scenarios/experiment_specs/metrics.py` delegation
context; all eight existing test files in the required commands below plus
the new accumulation tests; `pyproject.toml` markers and
`tools/agent/run_tests.py`. Static regression context: tracked VdStudy inventory,
its readme and saved source cells of `Vdis_LTIStraubeLymphFull.ipynb`, including
Bcore_lymph_input/B_override and local matrix/profile comparisons. No notebook
was executed. Optional `Metrics_Pattern.ipynb` was not found; the approved
source/API contract supplies the implementation authority.

Changed files, exactly six:

- `core/metrics/ltimetrics.py`: exact accumulation and internal input algebra.
- `core/metrics/moments.py`: sampled accumulation, interval/phase helpers.
- `core/metrics/__init__.py` and `core/api.py`: exactly four API-R additions.
- `tests/test_metrics_accumulation.py`: new sandbox scientific/contract tests.
- `doc/pyxcybsim_next_product_stage_roadmap.md`: status, evidence and M3 handoff.

The adapter and all existing tests remain unchanged. No scientific formula
was added to the declarative layer; no schema/parser/validator/lowering,
general-C binding or `.experimentspec` syntax was introduced.

#### Implemented contracts and independent evidence

The exact signatures of `Rbar_matrix`, `R_matrix`, `Rbar_moments` and
`R_from_profiles` match API-R and are tested through both public facades.
All required underscore helpers remain internal; no production metric module
was added. M1 helpers, M0C selection, B/j/u/_u_direction/L2 normalization,
effective impulse amplitude and legacy numerical paths are unchanged.

`Rbar` is complete single-administration AUC divided by first-interval AUC.
`R(phase)` uses the same observable, input, normalization, origin and phase
side in both responses. It never finds peaks or substitutes MRT/tau.
The three normalized shapes are bolus, finite infusion with 0<T<=tau and
first-order input with infinite support. Invalid combinations fail. Matrix
timing accepts only finite numeric scalars in K's coordinate and rejects
Quantity-valued tau/phase/t_inf/ka. Known F cancels as amplitude; it is not
estimated. Undefined/nonfinite denominators raise, without an absolute eps
cutoff on positive output. Tested scale range: 1e-20 through 1e20.

**Q-01:** production uses exact propagators and the stable periodic solve
with `I-exp(K*tau)`. It evaluates that matrix as
`-K * integral_0^tau exp(K*s) ds` using an augmented exponential, avoiding
small-period subtraction. Bolus uses the postdose geometric state; finite
infusion solves the predose cycle balance and explicitly stops forcing at T.
First-order uses a stable auxiliary filter with zero observable coefficient;
the filter is input machinery, never extra PK amount. Its exact periodic
series retains administrations' unabsorbed input beyond tau. Coincident rates
need no division by rate differences. Scalar tests include tau=1e-9 and
large-period limits, diagonal mixtures, noncentral/compound observations and
well-conditioned two-state systems (condition number below 4).

**Q-05:** an independent analytic counterexample has
`h(t)=1.2*exp(-t)-exp(-3*t)`, realized with
`K=[[-3,1],[0,-1]], d=(0.2,2.4), C=(1,0), tau=1`.
Differentiation gives distinct single-dose/periodic peak times. Tests compare
fixed phase, ratio of maxima, ratio of minima, predose trough and extrema of
R(t), establishing their general nonequivalence. Searches are not production
APIs. Bolus 0/right and tau/left are distinct endpoint observations, never
wrapped; invalid opposite sides and zero initial observed signals fail.

**Q-07 accumulation obligation is numerically closed for the approved M2
scope.** For k=log(2)/8, tau=12 and T=0.2,2,4,12, independent scalar
piecewise responses, quadrature and periodic-cycle integrals validate
`AUC_inf=1/k` and
`Rbar=1/[1-((1-exp(-k*T))/(k*T))*exp(-k*(tau-T))]`.
The independently integrated scalar ODE accumulates response area, administered
dose and eliminated amount. It stops/restarts exactly at T, checks unit dose
and mass balance, and refines rtol 1e-8 to 1e-11. Single-dose horizon
T+40/k has remaining area <=exp(-40)/k (<1e-15 for the fixture).
The independent 40-cycle oracle has omitted area bounded by
`tau*exp(-k*((N-1)*tau-T))/(1-exp(-k*tau)) < 1e-14`.
Its purpose is validation only; production never uses a finite dose train.
Quadrature uncertainty is <1e-10 and the separate refined ODE ratio budget is
2e-8. T->0 is checked at T=1e-3,1e-5,1e-7; T=tau gives constant periodic
output. First-order ka=0.2,1,3 for disposition k=1 includes infinite-support
cycle-area checks and bounded 150-dose response sums. At ka=k, the oracle is
`k*t*exp(-k*t)` and its geometric derivative sum; ka=1+/-1e-9 is continuous.
An independent ODE integrates the actual exponential forcing, with refinement.
No PDF decimal was an acceptance oracle and no editorial source was changed.

**Sampled evidence:** single_dose explicitly requires assume_lti, origin zero,
tau coverage, LULD and the accepted strict shared tail selection. It rejects
missing/invalid tails, nonpositive final samples and insufficient tail points.
observed_cycles requires supplied aligned profiles, steady_state and no tail;
it integrates both over precisely [0,tau] without predicting infinite exposure.
R_from_profiles evaluates the supplied signals at exactly one common phase;
it neither predicts steady state nor subtracts baselines. Caller alignment,
repeatability and no unresolved interior jumps remain explicit assumptions;
duplicate-time jumps are rejected, and jumps absent from samples cannot be
diagnosed automatically.

Off-grid integration/evaluation uses enclosing exponential falling-positive
LULD segments and linear segments otherwise; trapezoid always uses linear
interpolation and retains the t*c endpoint AUMC convention. Independent
antiderivatives establish clipped interval behavior. Paired profiles are all
numeric or all unitful, with compatible time/output conversions; partial or
mismatched units fail. Values are dimensionless floats; diagnostics identify
estimand, provenance mode, phase/side when applicable, numerator/denominator,
method, actual coverage, source units, assumptions and tail selection/burden.

M0.F T09–T13/T16 tolerance evidence: A algebra rtol=1e-10/atol=1e-12 for
dimensionless ratios; B separate quadrature, ODE and truncation bounds above;
C analytic segment checks and smooth-profile step refinement .04 -> .02
with error <2e-4; D exact exponential tail integral and extrapolated fraction;
E independently centered suffix log regression. Fraction and adaptive tails
both pass. Multimodal sampling error is separate from terminal contamination
(slow-mode relative contamination <=exp(-30) at tail start). Accepted tolerances
were not widened. Q-02/Q-06's h=exp(-t)+exp(-2t) counterexample independently
distinguishes small-period coefficient 3/4 from observable MRT=5/6; approximation
APIs remain deferred, as do all other D1–D7 capabilities.

#### Validation commands, counts, exits and logs

All commands ran from this checkout in om_env against saved files. Logs are
under `notes/agent-runs/2026-10-04/`. Existing test sources were not edited.

```powershell
# A: accumulation
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_accumulation.py
# B: M1
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_mrt.py
# C: legacy profiles
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
# D: adapter/dynamic metadata and delegation
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
# E: M0C
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
# F: includes historically unmarked terminal cases
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
```

| Run | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| A initial | 141 | 39 | 1 | 0 | 0 | 1 | `pytest_sandbox_tests_test_metrics_accumulation.py_115057.log` |
| A corrected fixture | 141 | 141 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_accumulation.py_115137.log` |
| A final added scale/coverage cases | 149 | 149 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_accumulation.py_115226.log` |
| B | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_115246.log` |
| C | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._115254.log` |
| D | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_115316.log` |
| E | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_115332.log` |
| F | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_115339.log` |

Final unique required selections: **895 passed, 0 failed, 0 skipped,
0 deselected**. Collection counts were inspected. Initial A stopped on the
first failure, leaving 101 cases unrun (not skipped/deselected). Classification:
scientific/modeling error in the new test fixture, not a production regression.
The first Q-05 realization had transfer exceeding its origin state's loss;
the unchanged M1 conserved-amount guard correctly rejected it. Corrected K/d
retain the intended analytic h(t); no guard, oracle value or tolerance was
relaxed. The corrected and final expanded runs pass. No other failures occurred.
After these runs only a section heading/comment and roadmap documentation were
edited; executable production/tests remained as validated.

#### Protected sources, residual risks and final Git state

Before/after SHA-256 checks match the authorization:

- `doc/CybSimPKMetrics.pdf`:
  `3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626`.
- `doc/MainRevisitingVd.pdf`:
  `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435`.

All 42 tracked VdStudy working files match their baseline Git blob hashes.
The principal notebook SHA-256 is unchanged:
`c3cd00e4fb0bda7498dd76d097bdbdb25fcb9cfc651874bb6684859d872536d4`.
Protected-path `git diff --exit-code HEAD -- ...` exited 0 for VdStudy,
both PDFs, the three scientific/editorial Markdown sources and the read-only
observable/terminal tests. Simulation=metric direction, central free-drug C,
Bcore_lymph_input/B_override, state order, bolus/events, doses, matrices,
datasets, figures and accepted results are preserved. Static source evidence
does not claim a new VdStudy execution.

Residual limits: tests certify the stated well-conditioned fixtures, not all
extreme ill-conditioning, stiffness or floating-point underflow/overflow.
Physical conserved-amount coordinates and matched input/observable meanings
remain caller/model assumptions. Samples do not establish LTI, steady state,
repeatability, hidden discontinuities or the correctness of a terminal model;
tail selection and burden are diagnostics. Focused suites ran, not the full
repository. No R/PKNCA, Modelica, FMU, LLM, VdStudy notebook or book runtime
was invoked; there is no external-runtime evidence or disguised runtime skip.
No M3/M4, Frel/Fabs, dosage/loading/optimization, MLMA or deferred work was done.

`git diff --check`, `git status --short` and the canonical notes-lifecycle
check exited 0 (console evidence; lifecycle PASS, no separate log). Final
branch is `main`; HEAD and origin/main remain
`1793005789e494446ec7fa51825cd93acdc9c432`. The index is unchanged. Five
modified tracked files and one new untracked test are left unstaged:

```text
 M core/api.py
 M core/metrics/__init__.py
 M core/metrics/ltimetrics.py
 M core/metrics/moments.py
 M doc/pyxcybsim_next_product_stage_roadmap.md
?? tests/test_metrics_accumulation.py
```

No stage, commit, push, merge, rebase, promotion, reset, clean, stash or
user-work overwrite occurred. The roadmap is the durable execution record;
logs remain operational evidence. The saved roadmap is reread at closeout.

**Mandatory editorial carry-forward:**
[SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of PK Metrics](#sf-pk-01)
remains **NOT YET IMPLEMENTED / future book work**. Carry its canonical record
through M3/M4 closeouts and prompts and the Metrics-to-Book transition. The
validated MRT/accumulation derivations and independent-oracle methodology are
BOOK_CANDIDATE, not book edits. `doc/docsource_extension_external_layer.md`
retains its independent Book Phase 9/code-readiness/author gates; neither it,
`simulation_books` nor any book source was edited. Stop after M2.

### M2 author approval and publication closeout — 2026-10-04

**M2 — Accumulation Rbar / R(t): PASS / COMPLETE / AUTHOR APPROVED.**
The author accepted the completed implementation after independent scientific
and code review and explicitly authorized publication. No M2-R1 is required.
The earlier review-pending/unstaged closeout remains historical evidence;
this approval supersedes that pending state. M3 is **READY FOR SEPARATE AUTHOR
AUTHORIZATION / NOT STARTED**; M4 remains NOT STARTED.

Classification: validation/publication and canonical roadmap maintenance.
Inspected the full saved six-file M2 diff, including the new untracked test,
against the approved contracts. Initial branch was main, HEAD=origin/main=
`1793005789e494446ec7fa51825cd93acdc9c432` after `git fetch origin` (exit 0),
commit `Complete Metrics M1 MRT and regional residence metrics`. The index
was empty; only the six authorized M2 paths were present. Imports resolve to
this checkout in om_env (canonical import-origin check exit 0); no reinstall
was needed. Only this roadmap was edited during approval/publication; reviewed
production and test content remains unchanged. Published file scope is exactly:

```text
core/api.py
core/metrics/__init__.py
core/metrics/ltimetrics.py
core/metrics/moments.py
doc/pyxcybsim_next_product_stage_roadmap.md
tests/test_metrics_accumulation.py
```

Exactly four API-R additions remain: Rbar_matrix, R_matrix, Rbar_moments and
R_from_profiles. No additional public accumulation family was introduced.
M0C explicit-C and M1 MRT/regional/adapter contracts are preserved. Q-01 uses
Phi=exp(K*tau), I-Phi, stable augmented exponentials and linear solves.
Finite dose trains remain independent test oracles only. Bolus, infusion
0<T<=tau and infinite-support first_order input remain exact; the first-order
auxiliary filter has zero observable coefficient and is input algebra, not
PK-system amount. Coincident absorption/disposition rates are continuous,
without production rate-difference division.

Q-05's fixed-phase ratio, distinct single/steady-state peak times, ratios of
maxima/minima, predose trough and extrema of R(t) remain separate objects.
There is no peak/extrema API. Bolus 0/right=0+ and tau/left=tau- are preserved;
opposite endpoint sides fail and tau never wraps to zero.

**Q-07 accumulation obligation — NUMERICALLY CLOSED FOR THE APPROVED M2
SCOPE.** Independent analytic scalar solutions, piecewise quadrature,
periodic-cycle integration, solve_ivp ODEs with explicit infusion stopping,
dose/mass balance, refinement and truncation bounds remain the evidence.
T->0, T=tau, first-order infinite support and ka/disposition-rate resonance
are covered. This does not certify surrounding source material or widen Q-07
to other phases. PDF printed decimals are not acceptance oracles.
Q-02/Q-06's non-universal MRT/tau counterexample remains intact; public MRT
and terminal-half-life accumulation approximations, and all D1–D7, remain
AUTHOR APPROVED DEFERRAL.

Sampled single_dose remains the strict LTI prediction path (assume_lti=True,
origin zero, coverage through tau, LULD, tail=True, valid strict terminal tail).
observed_cycles remains the supplied-cycle descriptive path (t_ss/c_ss,
steady_state=True, tail=False, matched coverage). R_from_profiles is a common
phase descriptive ratio, without baseline subtraction, inferred steady state
or peak search. Off-grid interpolation and clipped-segment integration retain
the approved LULD/trapezoid rules and legacy AUMC compatibility.

Accepted failure provenance is preserved in the implementation closeout:
the initial Q-05 test realization violated the conserved-amount domain;
the unchanged M1 guard correctly rejected it. The fixture was corrected while
preserving its intended analytic response. No production guard was weakened,
no oracle changed to match production, and no tolerance widened. This is
accepted review history, not an unresolved production defect.

Reran exactly commands A–F recorded in the M2 implementation closeout, with
unchanged selectors and canonical wrappers. Collection counts were inspected.
Logs below are relative to `notes/agent-runs/2026-10-04/`.

| Selection | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| Accumulation | 149 | 149 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_accumulation.py_132736.log` |
| MRT | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_132743.log` |
| Moments legacy | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._132801.log` |
| Adapter | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_132808.log` |
| Observables | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_132817.log` |
| Terminal modes | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_132824.log` |

Total **895/895 passed; 0 failed, 0 skipped, 0 deselected; all exits 0**.
`git diff --check`, `git status --short` and
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
also exit 0 (console evidence; lifecycle PASS). Both protected PDF SHA-256
values match the canonical values above; all 42 tracked VdStudy paths match
their baseline blobs and the protected-path diff is empty. No scientific
source, notebook, dataset, figure, book source or external-runtime behavior
was changed. No VdStudy, R/PKNCA, OpenModelica/FMU, LLM or book execution ran.
Previously recorded scientific assumptions and numerical limits remain.

[SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of PK Metrics](#sf-pk-01)
remains **NOT YET IMPLEMENTED / future book work** and must survive M3/M4 and
the Metrics-to-Book transition. Book roadmap authority and author gates remain
independent; no book editing is authorized by this publication.

Publication identity: the commit containing this dated approval record on
`codex/metrics-m2-closeout`, message **Complete Metrics M2 accumulation metrics**,
parent `1793005789e494446ec7fa51825cd93acdc9c432`. The saved M3 prompt resolves
that actual commit from `origin/codex/metrics-m2-closeout^{commit}` after fetch;
it no longer treats M2 as unstaged. This Git reference identifies the commit
without embedding a self-referential SHA in its own content. The execution
report records the full SHA after creation and verifies remote publication.
Stage only the six paths, inspect cached check/names/stat, push this branch,
then fetch immediately before main promotion. Promotion is fast-forward only
if origin/main still equals the M1 baseline; otherwise stop. Final verification
requires local main, origin/main and local/remote publication branch to equal
the closeout commit and status to be empty. No merge commit, squash, rebase,
force push or history rewrite is authorized. Stop after publication; M3 has
not been executed and requires separate explicit authorization.

### Historical ready-to-use M3-only prompt — executed under separate author authorization

The author separately authorized this complete M3-only prompt on 2026-10-04.
Its execution contract is preserved below; the implementation closeout follows.
No subsequent phase is authorized by recording or completing it.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Execute M3 — Bioavailability and approved auxiliaries, and M3 only, from
doc/pyxcybsim_next_product_stage_roadmap.md using
.github/prompts/action-execute-roadmap-phases.prompt.md.
Require separate explicit M3 authorization; otherwise stop.
M0/M0C/M1/M2 are PASS / COMPLETE / AUTHOR APPROVED. Preserve all accepted
M0C explicit-C, M1 MRT/regional/adapter and M2 API-R contracts. Do not execute
M4. D1–D7 remain AUTHOR APPROVED DEFERRAL; no auxiliary expansion is authorized.

Read AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (secondary sampled/NCA context only),
doc/guia_operativa_agentes_pyxcybsim.md,
doc/guia_prompt_files_copilot_codex.md and this saved roadmap.
Read M0.B–G, especially Q-03/Q-04/Q-07, exact API-F, T14/T16 and categories
A–E, plus M0C/M1/M2 closeouts and M3. Do not redesign approved signatures.

Fetch origin and record actual branch, HEAD, origin/main, git status --short.
The published M2 closeout is the commit on origin/codex/metrics-m2-closeout
with message "Complete Metrics M2 accumulation metrics", containing the
2026-10-04 M2 author approval/publication record. After fetch, resolve and
record its full SHA with git rev-parse origin/codex/metrics-m2-closeout^{commit}.
Verify its parent is 1793005789e494446ec7fa51825cd93acdc9c432 and main contains
that accepted six-file M2 commit. This is published provenance, not an unstaged
implementation or permission to reset. Inspect all intervening changes affecting
Metrics/tests/scientific sources/contracts/roadmap. Stop on unresolved mismatch
or unrelated local work. Never reset, clean, stash, discard, overwrite, merge
or rebase user work. Verify imports resolve to this checkout and use the
canonical editable-install helper in om_env only if the import-origin rule
requires it. No staging, commit, push or promotion is authorized by M3.

Read the protected scientific/editorial sources, verify hashes before/after,
and stop on an unexplained mismatch:
doc/CybSimPKMetrics.pdf SHA-256
3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626
doc/MainRevisitingVd.pdf SHA-256
409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435
doc/CybSimPKMetrics_M0_corrections.md
doc/SituacionMetrics_actualizado.md
doc/docsource_extension_external_layer.md
Use corrected PDF locators from the correction ledger; no printed example
decimal is an oracle. M2 closes the stated accumulation numerical obligation
of Q-07; it does not validate all surrounding source material or edit the ledger.

Editable files, smallest coherent set:
core/metrics/moments.py
core/metrics/__init__.py
core/api.py
tests/test_metrics_bioavailability.py (new sandbox file)
doc/pyxcybsim_next_product_stage_roadmap.md
Stop and report before editing outside this set.
Read-only regression context: core/metrics/ltimetrics.py,
core/scenarios/experiment_specs/metrics.py, tests/test_metrics_accumulation.py,
tests/test_metrics_mrt.py, tests/test_moments_extended.py,
tests/test_moments_adaptive_tail.py, tests/test_moments_iv_bolus.py,
tests/test_experiment_spec_metrics.py,
tests/test_experiment_spec_nonlinear_hybrid.py,
tests/test_ltimetrics_observable.py, tests/test_ltimetrics_terminal_mode.py,
experiments/VdStudy/ and especially Vdis_LTIStraubeLymphFull.ipynb.
Preserve simulation=metric input direction, central free-drug C,
Bcore_lymph_input/B_override, state ordering, initial bolus/dose events,
doses, matrices, datasets, figures and accepted results. No notebook execution.

Implement exactly API-F in moments.py and export exactly these two additions
through core.metrics and core.api:

Frel_from_auc(auc_test, dose_test, auc_reference, dose_reference, *,
              same_disposition=False, return_info=False)
Fabs_from_auc(auc_test, dose_test, auc_reference, dose_reference, *,
              reference_fraction, same_disposition=False, return_info=False)

Frel=(AUC_test/D_test)/(AUC_reference/D_reference).
Fabs=reference_fraction*Frel, with independently known reference_fraction in
(0,1]. An IV label does not establish that fraction for an arbitrary boundary.
Require same_disposition=True: common clearance, same observable and comparable
complete exposure are caller assertions, not facts identifiable from scalars.
AUC inputs must be complete single-dose or appropriately matched per-dose
stationary-cycle exposure. Partial-window relative exposure is not claimed F.
Do not silently infer exposure completeness or rerun profile/tail fitting.
Matrix AUCs may be supplied only with their actual administered impulse scale;
never pair a normalized AUC with an unrelated dose. Preserve known-F scaling
in existing CL/Vss and mandatory external CLz for VCLz.

Allow zero test AUC; reference AUC and both doses must be finite and strictly
positive. Reject negative/nonfinite/incompatible inputs and partial unit use.
Either all four inputs are coherent numeric scalars or all are compatible
quantities; convert coordinates before division. Return dimensionless floats,
or (value, info) for return_info=True. Info states normalized exposures,
units, reference fraction as applicable and unverified scientific assumptions.
Frel can exceed one. Fabs outside [0,1] raises ValueError including the
computed value; never clamp or manufacture a plausible result. Do not derive
CL from the same unknown-F exposure and feed it back as independent information.
No matrix Fabs from integrated stock/gain, no regional/first-pass F, no known-CL
inference API, no public auxiliary or new profile/tail/terminal estimator.
All production science remains in the owned metrics module.

Create sandbox tests/test_metrics_bioavailability.py using M0.F T14/T16.
Use independently parameterized common-clearance scalar exposures/profiles,
unit/dose transformations, zero and Frel>1 cases, invalid fractions and
out-of-range Fabs, missing assertions, incompatible/partial units and
nonfinite/negative inputs. Establish F/CL confounding with two independent
parameter pairs yielding the same exposure; do not claim it is identifiable.
Test matrix impulse/dose normalization and prior API/export compatibility.
Separate algebra/unit tolerances from any profile quadrature or tail errors;
do not test production helpers against themselves or widen to PDF decimals.

No new declarative kind/syntax/general-C binding, parser/validator/lowering/
schema/source edit, adapter formula, model/spec/dataset/generated/PDF/book
edit. No M4 algorithms, D1–D7, MLMA/regional tracking/Modelica mechanisms,
multilayer execution, loading-dose/dosage prescription or optimization.
No R/PKNCA, OpenModelica/FMU, LLM provider, VdStudy notebook or book build.

Run canonical wrappers from this checkout in om_env:
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_bioavailability.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_accumulation.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_mrt.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
git diff --check
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
Record every test's collected/passed/failed/skipped/deselected counts, exit
and log. Inspect collection; unexplained skips/deselections block acceptance.
Classify failures before editing. Recheck protected hashes and unchanged
VdStudy files. Preserve M0C/M1/M2 and all legacy contracts. Leave changes
unstaged for author review; do not stage, commit, push, merge, rebase or promote.

On successful M3 validation update only this roadmap with inspected/changed
files, API-F contracts, independent identifiability/unit/dose/oracle evidence,
commands/counts/exits/logs, protected-source checks, limitations and final Git
state. Write a complete ready-to-use M4-only prompt bounded by approved M0.G
and the existing M4 integration/regression scope; do not execute it.

Carry SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of
PK Metrics, NOT YET IMPLEMENTED / future book work, into the M3 closeout and
M4 prompt with its canonical link:
doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01
Require it to survive M4 and the eventual Metrics-to-Book transition. Preserve
the exact pedagogical/regional derivation requirements in that record and the
independent book roadmap's code-readiness/author gates. No simulation_books
or book-source edit is authorized. Re-read the saved roadmap and STOP.
M4 requires separate explicit author authorization; no automatic continuation.
```

### M3 implementation closeout — 2026-10-04

**PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.** Executed only
M3 under the author's separate explicit authorization with
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`. This is technical completion,
not author acceptance or publication. M0/M0C/M1/M2 remain PASS / COMPLETE /
AUTHOR APPROVED. M4 is NOT STARTED; D1–D7 remain AUTHOR APPROVED DEFERRAL.

#### Ownership, live provenance and inspected files

Classification: implementation and validation. Affected layer: scalar
exposure-based Metrics in `core/metrics/moments.py`, public export facades,
the new focal test and this control record. Source of truth: GitHub live,
approved M0.B–G/API-F/T14/T16 and the saved M3-only execution contract.
No source bundle was used. No generated scientific artifact was edited.

GitHub live `main` and `codex/metrics-m2-closeout`, fetched `origin/main`,
`origin/codex/metrics-m2-closeout^{commit}` and local HEAD all resolved to
`982d0f4cb97083ec0e934c425d9de1f3c84b943b`, message
`Complete Metrics M2 accumulation metrics`. Its verified parent is
`1793005789e494446ec7fa51825cd93acdc9c432`; the commit contains the six accepted
M2 files. Branch: `main`. Initial `git status --short` was empty. There were
no intervening commits or unrelated local changes. GitHub's live roadmap blob
`55bef5f030a015043a8b0ddc1d05b08fb019313e` matched local `git hash-object`
before editing. `git fetch origin` completed through managed escalation.
No checkout, reset, stash, merge, rebase or promotion was needed or performed.

Inspected instructions: `AGENTS.md`, `.github/copilot-instructions.md`, the
operational and prompt guides, `doc/documentation_lifecycle.md`, and prompts
`action-plan-roadmap`, `action-execute-roadmap-phases`, `module-extend-python`,
`flow-metrics-lti` (dominant), `flow-pknca` (secondary sampled context only).
Read this roadmap's M0.B–G, Q-03/Q-04/Q-07, API-F, T14/T16, tolerance
categories A–E, accepted M0C/M1/M2 closeouts, M3/M4 and SF-PK-01.

Scientific/editorial inspection: `doc/CybSimPKMetrics_M0_corrections.md`
including section 9's corrected locators; `doc/SituacionMetrics_actualizado.md`;
the independent Book Phase 9 gate in `doc/docsource_extension_external_layer.md`;
F1 `doc/CybSimPKMetrics.pdf` pp.43–47 (228)–(245), and F2
`doc/MainRevisitingVd.pdf` pp.8/35–36, input/observable and CL/CLz boundaries.
The PDF pages were rendered from their verified saved sources and inspected;
no printed numerical example supplied an oracle.

Production/regression inspection: the three changed Python modules below;
`core/metrics/ltimetrics.py`, `core/ownSetting/units.py`,
`core/scenarios/experiment_specs/metrics.py`; all ten test files in the
validation table; `tests/conftest.py`, `pyproject.toml`, canonical wrappers
`env_check.py`, `run_tests.py`, `run_monitored.py`, `audit_book_pdf.py`;
VdStudy's tracked inventory/readmes and saved source cells of
`Vdis_LTIStraubeLymphFull.ipynb`. For the future M4 selection only, inspected
sandbox/integration markers and fixtures in `test_canonical_units_followups.py`,
`test_state_units_regression.py`, `test_input_compiler_and_state_jumps.py`.
The workflow reference notebooks `Metrics_Pattern.ipynb` and
`PKNCA_dataset.ipynb` were absent; no replacement was invented or executed.

Exactly five source files changed, all unstaged:

- `core/metrics/moments.py`: API-F and two private scalar/pair validation helpers.
- `core/metrics/__init__.py`: the two API-F imports and `__all__` additions.
- `core/api.py`: the same two public additions.
- `tests/test_metrics_bioavailability.py`: new marked sandbox focal evidence.
- `doc/pyxcybsim_next_product_stage_roadmap.md`: status, closeout and M4 handoff.

#### Scientific contracts and independent evidence

The exact approved signatures are implemented and checked by introspection.
`Frel=(AUC_test/Dose_test)/(AUC_reference/Dose_reference)` may exceed one.
`Fabs=reference_fraction*Frel` requires independently known reference_fraction
in (0,1], and values outside [0,1] raise ValueError with the computed value,
including the next representable float above one. No clamping or tolerance
repair is performed. Zero test AUC returns zero; reference AUC and both doses
must be finite and strictly positive. Real scalar, finite/domain and all-or-none
quantity checks reject invalid inputs. Both AUCs and both doses are converted
to the test coordinates before normalization. Mass- and substance-based
examples pass separately; incompatible mass/mole doses are rejected without
assuming molecular weight. A dimensionless reference quantity (including
percent) is converted explicitly. No unit-default inference was introduced.

`same_disposition=True` is mandatory and is strictly an explicit caller
assertion. Common clearance, the same observable, complete single-dose or
appropriately matched per-dose stationary-cycle exposure, coherent numeric
coordinates and actual administered impulse/dose scale are not identifiable
from these scalars. Returned info records normalized exposures and their common
unit, original input units, dimensionless result units, asserted assumptions
with `assumptions_verified=False`, and reference fraction/Frel for Fabs.
There is no profile/tail fitting, completeness diagnosis, IV-route inference,
clearance inference or independently certified scientific matching.

Independent T14/T16 evidence in the new test:

- Parameterized F, dose and common CL generate scalar exposures independently;
  recovered results include zero, unity and Frel>1. Separate dose/exposure
  rescaling spans 1e-20 to 1e20. AUC time/volume and dose unit transformations
  retain the dimensionless comparison. All 14 partial-quantity combinations
  fail; incompatible dimensions and nonfinite/negative/non-scalar inputs fail.
- The independent pairs (F,CL)=(0.3,2) and (0.6,4), at dose 80, give the same
  AUC. Dose/AUC is apparent clearance; feeding it back gives the circular value
  one rather than either true fraction. A false caller assertion cannot be
  discovered from equal scalar evidence; diagnostics never claim otherwise.
- Separately derived first-order absorption and bolus reference profiles use
  CL=2, V=5, ka=1.3, F_test=0.6, F_ref=0.8 and different doses. Independent
  quadrature over [0,infinity) agrees with F*Dose/CL and recovers F_test;
  quadrature error is <1e-9, separate from the 1e-10 ratio budget. A truncated
  [0,1] counterexample shows why partial-window comparison is not claimed F.
  Independently integrated stationary bolus cycles reproduce per-dose exposure.
- Existing sampled MRT diagnostics supply established AUCs for exact
  monoexponentials with fraction/adaptive tails. Independent centered log
  regression and c_last/lambda tail integrals check the expected exposures.
  Smooth absorption sampling refines step .02 to .01, with a separate <2e-5
  relative-area/absolute-fraction budget and analytic omitted area <1e-14.
  No production helper is used to calculate an expected scientific result.
- Matrix impulse tests independently establish AUC=s/(V*k) for selected and
  combined channels. The combined direction retains L2 normalization,
  d=2*(3/5)+3*(4/5)=18/5. Multiplying AUC and the actual impulse amount by the
  same dose multiplier preserves Frel=1. A mismatched normalized AUC/dose
  deliberately demonstrates a caller-scale error, not structural F inference.

Algebra/unit comparisons use category A rtol=1e-10, atol=1e-12 for dimensionless
values; profile quadrature, discretization and tail/slope budgets remain
separate (B–E). Existing tolerances were not widened. M2's approved Q-07
accumulation obligation remains closed; this work does not certify all
surrounding PDF material or update the correction ledger.

Preserved: M0C explicit-C and B/j/u conventions, M1 MRT/regional/adapter
contracts, M2 API-R, known-F CL/Vss scaling and externally mandatory CLz for
VCLz. No formula moved into the declarative adapter; no new DSL kind or
general-C binding was added. No structural/matrix Fabs, regional/first-pass F,
known-CL inference API, public auxiliary, D1–D7 capability or M4 algorithm.

#### Validation commands, accounting and operational evidence

All commands ran from this checkout. Environment command:
`conda run --no-capture-output -n om_env python tools/agent/env_check.py`.
Its first attempt failed with Conda `NotWritableError` on the sandbox's
environment-directory probe (exit 1; console evidence). The unchanged managed
escalation retry exited 0, REQUIRED_FAILURES=0, using
`C:/DesarrolloyDatos/Areas/Working/Python/om_env/python.exe`; core resolves to
this checkout. No editable install or environment change was needed.

Every row below uses the exact prefix
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py`.
Append the listed arguments. Logs are under `notes/agent-runs/2026-10-04/`.
The saved verbose logs enumerate every test case and were inspected for
collection and outcome, not just process success.

| Arguments | Collected | Passed | Failed | Skipped | Deselected | Exit | Log basename |
|---|---:|---:|---:|---:|---:|---:|---|
| `--scope sandbox --paths tests/test_metrics_bioavailability.py` | 113 | 113 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_bioavailability.py_171220.log` |
| `--scope sandbox --paths tests/test_metrics_accumulation.py` | 149 | 149 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_accumulation.py_171240.log` |
| `--scope sandbox --paths tests/test_metrics_mrt.py` | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_171310.log` |
| `--scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py` | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._171321.log` |
| `--scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py` | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_171346.log` |
| `--scope sandbox --paths tests/test_ltimetrics_observable.py` | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_171409.log` |
| `--scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py` | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_171418.log` |

Total: **1008 collected / 1008 passed / 0 failed / 0 skipped / 0 deselected**.
Per-file split of grouped rows: extended moments 24, adaptive tail 15, IV bolus
13; experiment-spec metrics 103, nonlinear/hybrid 142. Each count is both
collected and passed. Terminal tests used the required marker override so
unmarked legacy cases were not silently omitted. No scientific test failed.

Read-only PDF inspection used this command prefix:
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py`.
Successful commands appended:

```text
--label m3_f1_render --hard-timeout 180 -- C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py doc/CybSimPKMetrics.pdf notes/agent-runs/2026-10-04/m3-f1 --pages '43,44,45,46,47'
--label m3_f2_render --hard-timeout 180 -- C:/Users/usuario/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe tools/agent/audit_book_pdf.py doc/MainRevisitingVd.pdf notes/agent-runs/2026-10-04/m3-f2 --pages '8,35,36'
```

Both exited 0, logs `m3_f1_render_170736.log` and `m3_f2_render_170758.log`.
Two tooling-only attempts preceded them: bundled `python -m pymupdf gettext`
was unavailable (exit 1, `m3_f1_read_170647.log`); unquoted comma-separated
PowerShell page arguments split incorrectly (exit 2,
`m3_f1_render_170717.log`). The existing renderer and corrected quoting
resolved these environment/shell issues; no project code or PDF was patched.
Raw logs, renders and hash manifests remain operational evidence under notes.
No long-running command crossed the five-minute assessment threshold.

#### Protected sources, limits and final state

Before/after SHA-256 manifests `m3-protected-before.json` and
`m3-protected-after.json` cover five protected documents plus all 42 tracked
VdStudy files: **47 matches, zero mismatches**. Protected document hashes:

| Path | SHA-256 |
|---|---|
| `doc/CybSimPKMetrics.pdf` | `3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626` |
| `doc/MainRevisitingVd.pdf` | `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435` |
| `doc/CybSimPKMetrics_M0_corrections.md` | `c95d57cef761eb09f2974ecff98299c78c7924eff604ac589375540a9e0a8f25` |
| `doc/SituacionMetrics_actualizado.md` | `ffe0afa1919c8f8163b2f1e608645ec7652c9ee6415bd5abe7460476be7ef7be` |
| `doc/docsource_extension_external_layer.md` | `9892c6757920b33d9c4e8f8edb92b4a275ec199e3e8d6eec632d97ff891b555b` |

Principal notebook SHA-256 remains
`c3cd00e4fb0bda7498dd76d097bdbdb25fcb9cfc651874bb6684859d872536d4`.
`git diff --exit-code HEAD --` all protected paths, read-only production
modules and existing regression files exited 0. Simulation=metric Lymph input,
central free-drug C, Bcore_lymph_input/B_override, state order, bolus/events,
doses, matrices, datasets, figures and accepted results remain unchanged.
This is static VdStudy protection, not a new notebook/runtime result.

`git diff --check`, `git diff --cached --exit-code`, `git status --short` and
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
exit 0 (console evidence; lifecycle PASS). Branch `main`, HEAD and origin/main
remain `982d0f4cb97083ec0e934c425d9de1f3c84b943b`; the index is unchanged.
Final source status:

```text
 M core/api.py
 M core/metrics/__init__.py
 M core/metrics/moments.py
 M doc/pyxcybsim_next_product_stage_roadmap.md
?? tests/test_metrics_bioavailability.py
```

No staging, commit, push, merge, rebase, fast-forward promotion or publication
was performed. Focused suites ran, not the full repository. R/PKNCA,
OpenModelica/FMU, LLM providers, VdStudy notebooks and book builds were not
invoked; no external-runtime evidence is claimed. Floating-point range guards
reject nonrepresentable normalization/results instead of manufacturing finite
fractions. Tests do not establish every extreme numerical coordinate. The
caller remains responsible for independently justified disposition, boundary,
reference fraction, complete exposures and their actual dose scales.

**Mandatory editorial carry-forward:**
[SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of PK Metrics](#sf-pk-01)
remains **NOT YET IMPLEMENTED / future book work**. Canonical link:
`doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01`.
Its full pedagogical and continuous-time/embedded-chain regional derivation
requirements remain unchanged. This material is BOOK_CANDIDATE, not book work.
Preserve the record through M4 and the eventual Metrics-to-Book transition,
with the independent book roadmap's code-readiness and author gates intact.
No `simulation_books`, book source or separate book-roadmap edit occurred.

The complete future M4-only prompt below is saved, not executed. The saved
roadmap is reread at closeout. **STOP after M3.** Author acceptance/publication
is a subsequent decision; M4 needs separate explicit author authorization.

### M3 author approval and publication closeout — 2026-10-04

**M3 — Bioavailability and approved auxiliaries: PASS / COMPLETE / AUTHOR
APPROVED.** The author explicitly accepted the independent review conclusions:
`M3 SCIENTIFIC / TECHNICAL REVIEW PASS` and `M3-R1 NOT REQUIRED`, with no
blocking scientific, technical, regression or scope defect. This approval
supersedes the historical implementation closeout's review-pending/unstaged
state without rewriting that evidence. M0/M0C/M1/M2 remain PASS / COMPLETE /
AUTHOR APPROVED. **M4 — READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED.**

Classification: validation/publication and roadmap maintenance. The affected
scientific layer remains Metrics; only this roadmap was edited during this
publication pass. Reviewed production and test bytes were preserved, with a
before-publication SHA-256 snapshot retained as operational evidence in
`notes/agent-runs/2026-10-04/m3-publication-reviewed-code.json`.
Inspected the repository instructions, canonical operational guide, saved M3
validation/protection contract, accepted diff and M4 handoff. After fetching
GitHub live, initial branch main, local main, origin/main and HEAD all resolved
to `982d0f4cb97083ec0e934c425d9de1f3c84b943b`,
`Complete Metrics M2 accumulation metrics`. The index was empty and only the
five reviewed M3 paths were present; there was no intervening divergence.

The exact authorized publication set is:

```text
core/metrics/moments.py
core/metrics/__init__.py
core/api.py
tests/test_metrics_bioavailability.py
doc/pyxcybsim_next_product_stage_roadmap.md
```

The exact API-F signatures and definitions remain unchanged. Mandatory
`same_disposition=True` is a caller assertion, not inferred common clearance,
observable identity or completeness. The reference fraction is independently
known; an IV label alone establishes no fraction at an arbitrary boundary.
Frel>1 is allowed; out-of-range Fabs is rejected with its value, never clamped.
F/CL non-identifiability and the ban on circular clearance inference remain.
There is no structural/matrix Fabs, regional/first-pass F, new auxiliary,
D1–D7 reopening or M4 functionality. Existing CL/Vss/CLz, explicit-C,
MRT/regional, accumulation and adapter contracts remain accepted baselines.

Publication revalidation reran the exact seven commands in the preceding M3
validation table, from the saved checkout in om_env through
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py`.
The same selectors were used, including terminal-mode
`--scope sandbox --marker "not (r or modelica or llm or slow)"`.
Collected cases and verbose outcomes were inspected. Fresh logs, relative to
`notes/agent-runs/2026-10-04/`:

| Selection | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| Bioavailability | 113 | 113 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_bioavailability.py_182701.log` |
| Accumulation | 149 | 149 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_accumulation.py_182718.log` |
| MRT | 122 | 122 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_metrics_mrt.py_182727.log` |
| Legacy moments/tails/IV bolus | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._182741.log` |
| Declarative/NL/hybrid | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_182812.log` |
| Observables | 317 | 317 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_182824.log` |
| Terminal modes | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_182833.log` |

**1008 collected / 1008 passed / 0 failed / 0 skipped / 0 deselected; all
exits 0.** No reviewed implementation or test repair was needed. No R/PKNCA,
OpenModelica/FMU, LLM provider, VdStudy notebook or book build was run.

The preceding protected-source SHA-256 contract was reverified: all five
scientific/editorial documents, including both PDFs, and all 42 tracked
VdStudy files match, for **47 unchanged protected files**. Accepted study
inputs, free-drug observable, Lymph direction, state order, doses/events,
matrices, datasets, figures and results are untouched. Evidence remains
static protection, not notebook execution. `git diff --check`,
`git status --short` and canonical `check_notes_lifecycle.py` passed (exit 0;
console evidence, no separate lifecycle log). The final saved roadmap and
staged diff must also pass these checks before committing.

Publication identity: the single commit carrying this dated approval record
on `codex/metrics-m3-closeout`, with parent
`982d0f4cb97083ec0e934c425d9de1f3c84b943b` and message
`Complete Metrics M3 bioavailability metrics`. Resolve its full SHA from Git
history/the final publication report rather than embedding a self-referential
commit hash. The author authorizes pushing this branch and fast-forward-only
promotion to main only while freshly fetched origin/main remains the M2
baseline. A moved remote main blocks promotion; no merge commit, squash,
rebase, cherry-pick, force push or history rewrite is permitted. Final
publication verification requires all four local/remote main/closeout refs
to equal that commit, exactly these five paths relative to M2, GitHub live
confirmation and an empty working-tree status. No later phase is authorized.

**SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of
PK Metrics — NOT YET IMPLEMENTED / future book work** remains unchanged at
[its canonical record](#sf-pk-01),
`doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01`.
Carry its exact pedagogical/regional derivation requirements through M4 and
the eventual Metrics-to-Book transition. The independent book roadmap's
code-readiness/author gates remain binding; no simulation_books or book-source
edit occurred. **STOP after M3 publication; M4 requires separate explicit
author authorization.**

### Ready-to-use M4-only prompt — REQUIRES SEPARATE AUTHOR AUTHORIZATION

This saved prompt grants no execution or publication rights by itself. M3 is
PASS / COMPLETE / AUTHOR APPROVED; see its dated publication closeout above.
The author separately authorized M4 on 2026-10-04. The unchanged contract below
was executed for the dated M4 closeout; that authorization grants no publication
rights or automatic continuation. The heading records its original entry gate.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase

Execute M4 — Integration / regression / code-readiness closure, and M4 only,
from doc/pyxcybsim_next_product_stage_roadmap.md using
.github/prompts/action-execute-roadmap-phases.prompt.md.
Require separately recorded author acceptance of M3 and explicit M4 execution
authorization; otherwise STOP. Do not infer acceptance from technical PASS.
Preserve accepted M0/M0C/M1/M2 and the subsequently accepted M3 baseline.
M0.G D1–D7 remain AUTHOR APPROVED DEFERRAL. No new scientific algorithms,
public signatures, auxiliary APIs or declarative capabilities are authorized.

Read AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-plan-roadmap.prompt.md (planning context only),
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/module-extend-python.prompt.md,
.github/prompts/flow-metrics-lti.prompt.md (dominant),
.github/prompts/flow-pknca.prompt.md (secondary sampled context only),
doc/guia_operativa_agentes_pyxcybsim.md,
doc/guia_prompt_files_copilot_codex.md, doc/documentation_lifecycle.md,
and this current saved roadmap. Read M0.B–G/API-C/M/R/F, all T01–T18 rows,
Q-01–Q-07, categories A–E, M0C/M1/M2/M3 closeouts, M4 and SF-PK-01.

Use GitHub live; fetch origin and record actual branch, HEAD, origin/main,
git status --short and the independently accepted M3 revision/state. The
published pre-M3 M2 baseline is 982d0f4cb97083ec0e934c425d9de1f3c84b943b,
parent 1793005789e494446ec7fa51825cd93acdc9c432. Resolve the published M3
closeout from origin/codex/metrics-m3-closeout^{commit}; verify its message
"Complete Metrics M3 bioavailability metrics", its M2 parent above, its
five-file scope and main containment. Read the dated M3 approval/publication
record above; never invent a SHA or treat historical unstaged state as current.
Inspect intervening scientific/API/test/roadmap changes and the actual M3
acceptance record. Stop on unresolved provenance or unrelated dirty work.
Never reset, clean, stash, discard, overwrite, merge or rebase user changes.
Verify om_env interpreter/import origin; use tools/agent/install_editable.py
--no-deps only if required by the canonical worktree/import-origin rule.
No staging, commit, push, promotion or publication without separate explicit
authorization; leave any M4 source changes unstaged for review.

Read and verify the protected scientific/editorial sources before and after:
doc/CybSimPKMetrics.pdf SHA-256
3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626
doc/MainRevisitingVd.pdf SHA-256
409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435
doc/CybSimPKMetrics_M0_corrections.md
doc/SituacionMetrics_actualizado.md
doc/docsource_extension_external_layer.md
Use ledger section 9's corrected PDF locators. M1/M2 close the recorded Q-07
numerical obligations; do not adopt PDF example decimals as oracles or claim
validation of unreviewed surrounding material. Stop on unexplained hash drift.

Editable source set, only if a demonstrated integration correction requires it:
core/metrics/__init__.py, core/api.py,
core/scenarios/experiment_specs/metrics.py,
core/metrics/ltimetrics.py and core/metrics/moments.py (bounded integration
corrections within approved contracts only),
tests/test_ltimetrics_observable.py, tests/test_ltimetrics_terminal_mode.py,
tests/test_metrics_mrt.py, tests/test_metrics_accumulation.py,
tests/test_metrics_bioavailability.py, tests/test_moments_extended.py,
tests/test_moments_adaptive_tail.py, tests/test_moments_iv_bolus.py,
tests/test_experiment_spec_metrics.py,
tests/test_experiment_spec_nonlinear_hybrid.py,
doc/pyxcybsim_next_product_stage_roadmap.md.
Stop and report before changing any other source. New example/documentation
locations require an explicit bounded scope decision. Use this roadmap for
API usage examples and existing isolated tests for executable evidence.

Read-only regression context: core/ownSetting/units.py, the scenario/input/
execution/dataset layers, model and experiment declarations, generated models,
tests/test_canonical_units_followups.py,
tests/test_state_units_regression.py,
tests/test_input_compiler_and_state_jumps.py,
experiments/VdStudy/ and especially Vdis_LTIStraubeLymphFull.ipynb and results.
Hash all tracked VdStudy files before/after. Preserve simulation=metric input
direction, central free-drug C, Bcore_lymph_input/B_override, state ordering,
initial bolus/dose events, doses, matrices, datasets, figures and accepted
results. Static/source-hash evidence plus isolated fixtures is the gate;
no accepted notebook execution or output overwrite is authorized.

Audit exact approved exports, signatures and return shapes; keep all existing
import locations and internal/public boundaries. Verify structural science
remains in ltimetrics.py and sampled/scalar-exposure science in moments.py.
Audit declarative M0.E delegation and metadata with no formula fork, kind
rename, changed unit/time/method/horizon, automatic baseline correction or
new non-dynamic MRT branch. No parser, validator, lowering, schema, source
declaration or general-C DSL extension. No new production module.

Close the T01–T18 traceability table with current source/test references and
independent oracle evidence or the existing explicit author-approved deferral.
Preserve input impulse scaling, explicit-C/legacy compatibility, distinct
system/observable/input/regional MRT meanings, conserved regional balances,
unvisited MTT=NaN/MRN=MRT=0, exact accumulation phase/side/input contracts,
and API-F common-disposition assertions, complete matched exposures,
independently known reference_fraction, F/CL non-identifiability, compatible
units, Frel>1 and error rather than clamping for out-of-range Fabs.
An IV label alone does not establish F=1 at an arbitrary boundary. Preserve
known-F CL/Vss and mandatory external CLz. No structural/regional/first-pass
F, circular CL inference, public auxiliary, terminal/MRT approximation,
extrema-search API, MLMA machinery, prescription or optimization.

Record small reproducible examples covering approved APIs and their units,
methods, horizons, diagnostics and assumptions. Their expected results must
come from independent algebra, integration or approved existing fixtures,
not a second call to the same implementation. Preserve categories A–E and
separate algebra, quadrature, discretization, truncation and tail-fit budgets.
Never widen tolerances or refit protected study data to obtain PASS.

Run canonical wrappers from this checkout in om_env, inspect collection and
record every selection's collected/passed/failed/skipped/deselected counts,
exact command, exit and log. Do not reuse historical counts as current evidence:
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py tests/test_metrics_mrt.py tests/test_metrics_accumulation.py tests/test_metrics_bioavailability.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox-integration --paths tests/test_canonical_units_followups.py tests/test_state_units_regression.py tests/test_input_compiler_and_state_jumps.py
git diff --check
git diff --cached --exit-code
git status --short
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py

The three selected integration files were statically verified as carrying
both sandbox and integration markers; recheck the live files before execution.
The adapter files are sandbox, not integration-only. Unexplained deselections,
skips or failures block the relevant acceptance gate. Classify environment,
permission, stale-test, missing-source and production/scientific failures
before editing. Use managed escalation for Windows permission failures.
No R/PKNCA, OpenModelica/FMU, LLM provider, VdStudy notebook or book build is
required or authorized by this prompt. Optional comparisons need separately
approved matching estimands and the appropriate canonical preflight; do not
turn an unavailable runtime or skipped case into evidence of scientific PASS.

On successful closure update only this roadmap with inspected/changed files,
exact source provenance, T01–T18 disposition, API usage examples and saved-file
evidence, commands/counts/exits/logs, protected-source checks, unchanged VdStudy,
limitations, deferred work and final Git state. Mark the evidence package ready
for the author's Metrics code-readiness decision, never author-approved or
book-ready on the author's behalf. Record the next gated transition, not an
automatically executable book/LLM phase or invented API campaign.

Carry SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of
PK Metrics, NOT YET IMPLEMENTED / future book work, into the M4 closeout and
eventual Metrics-to-Book handoff with canonical link:
doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01
Preserve the exact self-contained pedagogical requirements, continuous-time
regional balance and embedded jump-chain derivations, recirculation versus
first-hit/Fabs distinction, multistate-region boundaries and independent
validation requirements recorded there. No simulation_books or book-source
editing is authorized. The independent book roadmap retains its gates:
author Metrics code-readiness confirmation, then separate Book Phase 9
authorization; LLM/DB/optimization and later book phases are not M4 work.
Re-read this saved roadmap and STOP after M4. No automatic continuation.
```

### M4 evidence closeout — 2026-10-04 — AUTHOR REVIEW PENDING

**M4 — PASS / IMPLEMENTED AND VALIDATED / AUTHOR REVIEW PENDING.** The author's
separate M4 authorization was supplied in this task and explicitly bounded
execution to the saved M4-only prompt above. Mode:
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`. This is integration/regression
validation and documentation closure in the metrics, facade and declarative
adapter layers. No demonstrated integration defect required a production or
test change. The sole changed tracked source is this roadmap; all changes are
unstaged. Technical PASS does not grant author acceptance or book readiness.

#### Live provenance and inspected sources

GitHub live `repos/mpradovelasco/PyxCybSim/branches/main` and the live raw roadmap
were read before execution. After `git fetch origin`, local branch `main`, HEAD,
origin/main and `origin/codex/metrics-m3-closeout^{commit}` all resolved to
`44b772d170b417c1263f0d48ea8ace8b493fc80e`, message
`Complete Metrics M3 bioavailability metrics`. Its parent is accepted M2
`982d0f4cb97083ec0e934c425d9de1f3c84b943b`, whose parent is accepted M1
`1793005789e494446ec7fa51825cd93acdc9c432`. Main containment passed; there were
no intervening commits or unrelated dirty files. M3's five-file scope was
exactly `core/api.py`, `core/metrics/__init__.py`, `core/metrics/moments.py`,
`tests/test_metrics_bioavailability.py` and this roadmap. The live and saved
roadmap text matched after line-ending normalization; its pre-edit Git blob was
`53ff5ba8adab6eb61db29bb8ba459018b2916153`. The dated M3 approval/publication
record and M0/M0C/M1/M2 acceptance remain binding, unchanged historical records.

Inspected instructions: `AGENTS.md`, `.github/copilot-instructions.md`, the
operational and prompt-file guides, `doc/documentation_lifecycle.md`, and
`.github/prompts/{action-plan-roadmap,action-execute-roadmap-phases,module-extend-python,flow-metrics-lti,flow-pknca}.prompt.md`.
The planning prompt was context only; metrics is dominant and PKNCA is sampled
context only. Read this roadmap's M0.B–G, API-C/M/R/F, T01–T18, Q-01–Q-07,
budgets A–E, prior closeouts, M4 and SF-PK-01.

Scientific/editorial sources inspected read-only: both protected PDFs using
ledger section 9's corrected locators; `doc/CybSimPKMetrics_M0_corrections.md`,
`doc/SituacionMetrics_actualizado.md`, `doc/docsource_extension_external_layer.md`.
Fresh PDF text extraction and selected formula-page rendering are local audit
evidence, not modified scientific sources. PDF example decimals are not oracles.
Q-01–Q-06 dispositions remain as accepted; the M1 input-centroid and M2
accumulation tests freshly satisfy the recorded Q-07 numerical obligations.
The ledger's historical HOLD is not rewritten and surrounding unreviewed PDF
material is not certified by this closure.

Code inspected: `core/metrics/{ltimetrics,moments,__init__}.py`, `core/api.py`,
`core/scenarios/experiment_specs/{metrics,datasets}.py`,
`core/scenarios/input_compiler.py`, `core/scenarios/engines/simulation_manager.py`,
`core/ownSetting/units.py`, `models/models_py/straubeLTI_lymph.py`; all 13 test
files named in the five commands below; the environment, test and monitored
wrappers and PDF audit helper under `tools/agent/`. Read the VdStudy README and
results README, and saved source cells of
`experiments/VdStudy/Vdis_LTIStraubeLymphFull.ipynb`; hash all tracked study
files. Generated models, declarations, datasets and study outputs are context
and remain untouched. No notebook kernel or stored result was used as a fresh
execution oracle. Optional workflow reference notebooks `Metrics_Pattern.ipynb`
and `PKNCA_dataset.ipynb` are not tracked in this checkout; no acceptance gate
depends on an invented substitute for them.

#### Public API, ownership and integration audit

The eight API-C signatures retain their approved explicit-C/legacy selection,
argument order, defaults and return shapes. The ten approved additions are
`MRT_system_matrix`, `MRT_observable_matrix`, `MRT_partition_matrix`,
`MRT_moments`, `Rbar_matrix`, `R_matrix`, `Rbar_moments`, `R_from_profiles`,
`Frel_from_auc`, `Fabs_from_auc`. Signature/export tests verify facade identity
and internal-helper exclusion; the facade diff from the accepted pre-addition
baseline `2bcbda09a57eb9a5091584acf235e06cfb5d7b24` contains exactly these ten
additions and no removed imports. Structural science stays in `ltimetrics.py`;
sampled/scalar-exposure science stays in `moments.py`. No new production module.

Matrix MRT and R return numeric scalars in their documented coordinates (R is
dimensionless); the partition returns ordered `regions`, `mtt`, `mrn`, `mrt`,
`entry_amount`, `amount_area`, `visited`, `mrt_system`. Sampled APIs retain scalar
or quantity behavior and optional `(value, info)`; F returns a dimensionless
float or `(float, info)`. Existing impulse/pair and legacy sampled tuple shapes
remain intact. Known-F `CL_moments`/`Vss_moments` and mandatory external `CLz`
in `VCLz_moments` are preserved. No new auxiliary, structural-F or terminal API.

M0.E delegation is preserved: central `mrt_matrix` calls
`MRT_observable_matrix`, retaining the legacy small-AUC guard. Dynamic MRT/CL/Vss
use `_legacy_dynamic_moments`: actual finite window, endpoint trapezoids for
`t*c`, original dose validation and declared dimensions, including amount
observations. Method, horizon, input/observable provenance and additive metadata
remain explicit. Non-dynamic `mrt_moments` is still unsupported. Independent
expected values plus binding spies validate delegation without a formula fork.
No baseline subtraction, automatic input correction, parser/schema/lowering
change, new DSL kind or general-C declarative binding was introduced.

#### T01–T18 closure at the accepted M3 source

In this table LM = `core/metrics/ltimetrics.py`, MM = `core/metrics/moments.py`,
AD = `core/scenarios/experiment_specs/metrics.py`; O/M/R/F are respectively
`tests/test_ltimetrics_observable.py`, `tests/test_metrics_mrt.py`,
`tests/test_metrics_accumulation.py`, `tests/test_metrics_bioavailability.py`.
PASS applies to the approved domain and budgets, not universal identifiability.

| Row / disposition | Current implementation | Fresh test and independent evidence |
|---|---|---|
| T01 PASS | LM `_u_direction`, `_resolve_scalar_observable` | O input-direction, C/legacy, shape and scaling cases: hand-derived `d=B*uhat`, L2 direction, 1-based j; no normalization of effective impulse d or C. |
| T02 PASS | LM `AUC_AUMC_impulse_matrix` | O `test_all_apis_against_analytic_observations`: integrate independent two-exponential response for H0/H1; actual channel impulse amplitude retained. |
| T03 PASS | LM `Vss_general_matrix`, `Vss_channel_matrix`, `CL_general_matrix` | O analytic observations/scales and M scalar/diagonal cases: independent total amount and exposure; no replacement by observable MRT. |
| T04 PASS | LM terminal Vz/CLz and clearance pair | O analytic eigenvector, forced balance and selected-route/permutation/resonance cases plus all terminal-mode tests: depot exclusion and forced elimination balance, not `ka*Vz`; R1 route semantics retained. |
| T05 PASS | LM `MRT_system_matrix`, `_residence_system` | M scalar/diagonal and two-state exponential oracles, input scale and invalid physical domains: amount integral per effective dose, no synthesis or traps. |
| T06 PASS | LM `MRT_observable_matrix` | M same independent exponent integrals and proportional-loss case; diagonal counterexample 5/6 versus amount MRT 3/4 distinguishes estimands. |
| T07 PASS | MM `MRT_moments`, `_profile_moment_pair` | M actual-origin/horizon, trapezoid, one-tail, units and Q07 convolution tests: analytic integrals and refined ODE; correction requires complete origin-zero LTI profile and valid infinite tail. |
| T08 PASS (internal) | LM `_input_mean` | M `test_q07_temporal_input_centroids_from_independent_integrals`: direct density integrals give 0, T/2 and 1/ka; temporal shape never inferred from spatial u or route. |
| T09 PASS (internal) | MM `_moment_interval`, `_profile_at_phase` | R `test_off_grid_interval_and_phase_analytic_segments`: analytic clipped linear/log-linear segments; finite trapezoid t*c uses its endpoint rule; missing coverage/jumps rejected. |
| T10 PASS | LM `Rbar_matrix`, `_first_dose_auc` | R scalar geometric and Q07 infusion quadrature/stopped-ODE/periodic-area cases: independent full/first-window integrals, mass checks and bounded truncation; normalized shape, not a production finite dose train. |
| T11 PASS | LM `R_matrix`, `_single_dose_response`, `_periodic_response` | R bounded causal sums, first-order coincidence and Q05 extrema distinction: `I-exp(K*tau)`, exact common phase; bolus 0/right and tau/left, no phase wrapping. |
| T12 PASS | MM `Rbar_moments` | R single-dose off-grid/tail-burden and observed-cycle tests: analytic areas; prediction requires LTI and infinite tail, observed ratio requires both matched profiles/steady state and tail=False. |
| T13 PASS | MM `R_from_profiles` | R observed-cycle, off-grid, paired-unit and endpoint cases: analytic same-phase values, no extrema ratio, baseline subtraction or hidden extrapolation. |
| T14 PASS | MM `Frel_from_auc`, `Fabs_from_auc` | F common-clearance, absorption quadrature, stationary-cycle, units and confounding cases: independently parameterized F,D,CL; explicit common disposition, complete matched exposures and independently known Fref. Frel>1 allowed; Fabs outside [0,1] raises with value, never clamps. |
| T15 PASS | AD matrix/dynamic/moment delegates; MM `_legacy_dynamic_moments` | `test_experiment_spec_metrics.py::test_m1_matrix_mrt_delegates_with_independent_exponential_oracle` and metadata/unsupported-branch cases; `test_experiment_spec_nonlinear_hybrid.py::test_dynamic_explicit_dose_moment_metrics_execute_from_built_dataset`: hand-summed finite trapezoids plus binding spies. |
| T16 PASS (existing diagnostic scope) | MM shared tail pair, existing tail selectors and VCLz | M independent centered log regression and shared-fit test, R extrapolation burden, F sampled exposures; 52 legacy moment/tail/IV cases retain known-F and external-CLz behavior. Fit diagnostics are not proof of assumptions. |
| T17 AUTHOR APPROVED DEFERRAL | No new implementation; M0.G D1–D7 | Static source/export audit and focused public-boundary tests: approved scope exclusion, not fabricated scientific coverage. Local research helpers stay local; no existing capability removed. |
| T18 PASS | LM `MRT_partition_matrix`, `_region_residence_balance` | M jump-chain visits/holding times, independently integrated positive boundary flows/amounts, multistate regions and unvisited cases. External impulse plus true boundary entries count; internal transitions do not. Whole-region MRN=1, recirculation may give MRN>1, unvisited MTT=NaN/MRN=MRT=0, tiny reachable flows remain positive. |

The regional oracle uses rates 4 and 5, transition probabilities 3/4 and 4/5:
geometric visit counts `(1,3/4)/(1-3/5)` and holding times `(1/4,1/5)`.
Independent ODE integration at two tolerances and a bounded 45-time-unit horizon
checks amounts/boundary flows. Multistate-region rational fixtures exclude
internal visits. These are independent mathematical checks; the saved Lymph
fixture is additional regression evidence only. MRN is neither first-hit
probability nor Fabs. An IV label likewise cannot establish F=1 at an arbitrary
boundary; F/CL non-identifiability and circular-clearance rejection remain.

Budgets A–E remain unchanged and distinct: A well-conditioned algebra uses
rtol=1e-10/atol=1e-12 in restored output scale; B quadrature and refined ODE
have independent numerical/truncation controls (Q07 ODE 1e-8 to 1e-11, ratios
within 2e-8, omitted infusion tail below 1e-15 and dose-sum remainder below
1e-14 in selected fixtures); C sampled grid error is checked by refinement
separately from exact segment algebra (R .04 to .02, below 2e-4; F .02 to .01,
below 2e-5); D analytic tail integrals/truncation and E independent log regression
are separate evidence. No tolerance was widened or protected data refitted.
Coincident first-order rates are covered directly and near coincidence; no
assumed terminal/MRT accumulation approximation substitutes for the response.

#### Small reproducible usage examples (saved-test-backed)

These snippets use the approved public APIs. They are concise renderings of
fixtures in the freshly executed O/M/R/F files, not claims that a new notebook
was executed. Numeric time here is hours, amount mg, concentration mg/L; numeric
C has units 1/L by the caller's coherent coordinate choice. Low-level matrix
APIs do not infer quantity time units. Expected values below come from explicit
algebra/integrals, never a second call to the implementation under test.

```python
import numpy as np
from core.metrics import ltimetrics as lm, moments as mm

K = np.array([[-2., 1.], [1., -2.]])  # h^-1; conserved amount states
B = np.eye(2)
C = [.1, .2]                         # y=.1*A1+.2*A2
lm.AUC_AUMC_impulse_matrix(K, B, C=C) # (2/15, 13/90): mg*h/L, mg*h^2/L
lm.Vss_general_matrix(K, B, C=C)     # 7.5 L
lm.Vss_channel_matrix(K, B, C=C)     # 7.5 L
lm.CL_general_matrix(K, B, C=C)      # 7.5 L/h
lm.Vz_no_flipflop_matrix(K, C=C)     # 20/3 L
lm.CLz_general_matrix(K, C=C)        # 20/3 L/h
lm.clearances_general_matrix(K, B, C=C)  # (7.5, 20/3) L/h
Kext = np.array([[-2., 1., 0., .25], [1., -2., .5, 0.],
                 [0., 0., -.5, 0.], [0., 0., 0., -.25]])
lm.Vz_flipflop_matrix(Kext, C=[.1, .2, 0., 0.])  # 22/3 L
```

O `test_all_apis_against_analytic_observations` supplies the oracle:
`A1=(exp(-t)+exp(-3t))/2`, `A2=(exp(-t)-exp(-3t))/2`, total amount area 1;
the terminal vector is (1,1). The forced core vector is proportional to
(2-.25,1), with both depot projections zero. Infinite impulse moments and
terminal/forced volume are distinct estimands. Explicit C is exclusive with
V1/Vc or central_idx; using legacy `V1=10` observes A1/10 instead of this C.

```python
Kd, Bd = np.diag([-1., -2.]), np.ones(2)
lm.MRT_system_matrix(Kd, Bd)                # 3/4 h
lm.MRT_observable_matrix(Kd, Bd, C=[1., 1.]) # 5/6 h
regional = lm.MRT_partition_matrix([[-4., 4.], [3., -5.]], B, [[1], [2]])
# regional['mtt'] = [.25, .2] h/visit
# regional['mrn'] = [2.5, 1.875]; regional['mrt'] = [.625, .375] h
# regional['mrt_system'] = 1 h; regions are exhaustive, ordered and 1-based.
t = np.linspace(0., 12., 41)
mrt, mi = mm.MRT_moments(t, 3*np.exp(-.4*t), return_info=True)  # 2.5 h
mm.MRT_moments([2., 4.], [1., 3.], method='trapezoid', tail=False) # 3.5 h
```

M scalar/diagonal, jump-chain, actual-origin and trapezoid tests back these
examples. `mi` reports LULD, one fraction-selected exponential tail, [0,infinity)
horizon, tail fit/burden and the uncorrected observable estimand. The finite
example retains actual [2,4] time and endpoint integration of t*c; it does not
shift the origin. For a known normalized rectangular infusion, the tested
response is `-expm1(-k*min(t,T))/(k*T)*exp(-k*max(t-T,0))`. Only under the complete
causal fixed-direction LTI assumptions may `MRT_moments(..., input_mrt=T/2,
assume_lti=True)` subtract the known input mean, yielding 1/k within its sampled
budget. That corrected observable MRT is not generally system amount MRT.

```python
lm.Rbar_matrix([[-.7]], [1.], tau=2., C=[1.]) # 1/(1-exp(-1.4))
lm.R_matrix([[-.7]], [1.], tau=2., phase=0., side='right', C=[1.])
# Same scalar factor at any valid common phase; tau/left is the predose end.
t = np.linspace(0., 8., 81)
rb, ri = mm.Rbar_moments(t, np.exp(-.4*t), 1.37,
                         assume_lti=True, return_info=True)
# rb=1/(1-exp(-.4*1.37)); ri numerator=2.5, AUC tail fraction=exp(-3.2).
t = np.array([0., 1., 2., 4.]); c, css = 1+t, 3+2*t
ro, oi = mm.Rbar_moments(t, c, 1.7, mode='observed_cycles', t_ss=t,
                         c_ss=css, tail=False, steady_state=True, return_info=True)
rp, pi = mm.R_from_profiles(t, c, t, css, 1.7, .37,
                            steady_state=True, return_info=True)
# ro=(3*1.7+1.7**2)/(1.7+1.7**2/2); rp=(3+2*.37)/(1+.37).
```

R scalar geometric, off-grid single-dose and observed-cycle tests provide the
independent expected integrals/values. The last two are descriptive synthetic
profile fixtures: caller assertions of matched administration/observable,
aligned cycles and steady state are required, not inferred by the APIs. `oi`
reports finite [0,1.7], both coverages and no LTI assumption; `pi` reports phase
.37/right. Single-dose prediction instead reports the full/first-window ratio
and infinite-tail burden. All ratios are dimensionless; neither mode subtracts
baseline. R also executes normalized infusion (0<T<=tau), first-order infinite
support, coincidence, input-unit scaling and phase-dependent multistate cases;
the scalar bolus example has the phase-independent factor shown here.

```python
from core.ownSetting.units import ureg
at, dt = 18*ureg.mg*ureg.hour/ureg.L, 60*ureg.mg
ar, dr = 20*ureg.mg*ureg.hour/ureg.L, 100*ureg.mg
fr = mm.Frel_from_auc(at, dt, ar, dr, same_disposition=True) # 1.5
fa, fi = mm.Fabs_from_auc(at, dt, ar, dr, reference_fraction=.4,
                         same_disposition=True, return_info=True) # .6
```

F independent rescaling/unit tests supply this fixture. Independently chosen
common CL=2 L/h, Ft=.6, Fr=.4 and doses 60/100 mg give AUC=F*D/CL=18/20 mg*h/L.
The exposure must be complete single-dose or appropriately matched per-dose
stationary-cycle exposure, same observable/disposition/boundary. The scalar
API performs no integration and cannot verify that horizon. `fi` records source
and normalized units, exposure ratio, reference fraction, assumptions and
`assumptions_verified=False`. All four inputs may instead be coherent numerics;
partial quantity/numeric mixtures are rejected. Reference .4 is independent,
not inferred from these AUCs, clearance estimates or an IV label.

#### Fresh validation and protected-source evidence

Interpreter/import check passed in the existing checkout: om_env Python
`C:/DesarrolloyDatos/Areas/Working/Python/om_env/python.exe`, Python 3.12.13,
`core` resolved to this repository's `core/__init__.py`. No editable reinstall
was needed. Exact import-origin command (exit 0, console evidence):

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_observable.py tests/test_metrics_mrt.py tests/test_metrics_accumulation.py tests/test_metrics_bioavailability.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --marker "not (r or modelica or llm or slow)" --paths tests/test_ltimetrics_terminal_mode.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox-integration --paths tests/test_canonical_units_followups.py tests/test_state_units_regression.py tests/test_input_compiler_and_state_jumps.py
```

Environment check exit 0, no required failures (console evidence). The three
integration files carry both sandbox and integration markers; adapter files
carry sandbox. The terminal marker override collects its unmarked cases as
required. Fresh collection and every verbose outcome were inspected and counted;
these are new executions, not inherited M3 counts. Logs below are relative to
`notes/agent-runs/2026-10-04/`:

| Selection in command order | Collected | Passed | Failed | Skipped | Deselected | Exit | Log |
|---|---:|---:|---:|---:|---:|---:|---|
| Observable + MRT + accumulation + bioavailability | 701 | 701 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_observable.py_tests_test_metrics_mrt.py_tests_test_metrics_accumulation.p_232616.log` |
| Terminal modes | 10 | 10 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_ltimetrics_terminal_mode.py_232651.log` |
| Legacy moments / adaptive tails / IV bolus | 52 | 52 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_moments_extended.py_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus._232724.log` |
| Declarative metrics / nonlinear-hybrid | 245 | 245 | 0 | 0 | 0 | 0 | `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_232751.log` |
| Units / state units / input compiler and jumps | 17 | 17 | 0 | 0 | 0 | 0 | `pytest_sandbox-integration_tests_test_canonical_units_followups.py_tests_test_state_units_regression.py_tests__232825.log` |

**1025 collected / 1025 passed / 0 failed / 0 skipped / 0 deselected; all exits
0.** Outcome accounting is saved in `m4-test-accounting.json` beside the logs.
No rerun or broader suite is needed for the roadmap-only closeout. The selected
integration tests preserve canonical units, state ordering, ZOH and state-jump
semantics, dose/event treatment and export/dataset meaning; this is bounded
regression evidence, not certification of every runtime or every model.

`m4-protected-before.json` and `m4-protected-after.json` contain all **47** paths
and SHA-256 values. All match before/after and their accepted M3 Git blobs
(repository clean filters applied for Git-content comparison). The five
protected document hashes are:

| Source under doc/ | SHA-256, unchanged |
|---|---|
| CybSimPKMetrics.pdf | `3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626` |
| MainRevisitingVd.pdf | `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435` |
| CybSimPKMetrics_M0_corrections.md | `c95d57cef761eb09f2974ecff98299c78c7924eff604ac589375540a9e0a8f25` |
| SituacionMetrics_actualizado.md | `ffe0afa1919c8f8163b2f1e608645ec7652c9ee6415bd5abe7460476be7ef7be` |
| docsource_extension_external_layer.md | `9892c6757920b33d9c4e8f8edb92b4a275ec199e3e8d6eec632d97ff891b555b` |

All **42 tracked VdStudy files** remain byte-identical to their starting state.
Saved study source retains simulation=metric Lymph input direction through
`Bcore_lymph_input`/`B_override`, central free D_c observation, original Bcore,
state order, initial bolus and dose-event metadata without a second dose,
doses, matrices, datasets, figures and accepted results. Evidence is **static
source/hash plus isolated real-Python fixture execution**, not VdStudy notebook
execution or updated article results. R/PKNCA, OpenModelica/FMU, LLM providers,
book build and accepted notebooks were neither required nor executed; no
external-runtime PASS or fake-first run is claimed.

Read-only PDF evidence logs: `m4_f1_read_232926.log` and
`m4_f2_read_232953.log` (text extraction, exit 0),
`m4_f1_visual_quoted_233113.log` (selected formula-page render, exit 0, images
under `m4-f1-visual/`). The latter uses canonical `run_monitored.py` around
`audit_book_pdf.py`, with `--pages '42,46,85'`; the bundled document Python was
used only for PDF tooling. Scientific tests used om_env throughout.

Operational failures were classified before proceeding: sandbox denial on
fetch/Conda/import and the Git notebook clean filter was resolved through
managed escalation without permission weakening or code changes. An unquoted
PowerShell comma-list caused the first PDF-render wrapper to exit 2
(`m4_f1_visual_233053.log`); quoting it produced the successful log above.
Local audit-command quoting/parsing and outcome-regex mistakes were corrected
without changing test evidence or scientific sources. No production regression,
scientific failure, unexplained skip or source drift remains unresolved.

Final saved-file gates: `git diff --check`, `git diff --cached --exit-code`,
`git status --short`, and
`conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`
completed with exit 0 (console evidence; final accounting in
`notes/agent-runs/2026-10-04/m4-final-verification.json`). Final status is exactly
` M doc/pyxcybsim_next_product_stage_roadmap.md`, with an empty staged diff.
HEAD remains accepted M3; a final GitHub live main recheck also returned
`44b772d170b417c1263f0d48ea8ace8b493fc80e`. The saved roadmap was reread;
its M4 execution-contract block and SF-PK-01 body match the accepted baseline
text. No staging, commit, push, merge, rebase, promotion or publication occurred.
Local ignored audit logs/JSON/renderings are derived evidence, not new source
declarations. The saved execution contract and SF-PK-01 body are preserved.

#### Deferred work, review gate and STOP

D1–D7 remain **AUTHOR APPROVED DEFERRAL**: auxiliary/state/terminal APIs;
public sampled system/input estimators; structural/regional/first-pass or
known-CL-derived F; approximations/extrema; broader temporal/multichannel shapes;
new DSL/general-C binding; quantity-C/low-level time inference. M4 does not
reopen them or authorize MLMA, dosage prescription/optimization or LLM work.

**SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of PK
Metrics — NOT YET IMPLEMENTED / future book work** is carried forward at
[the unchanged canonical requirement](#sf-pk-01),
`doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01`. Its self-contained
pedagogical requirements, continuous-time regional balance and embedded
jump-chain derivations, recirculation versus first-hit/Fabs distinction,
multistate-region boundaries and independent validation requirements all survive
M4 and must survive the eventual Metrics-to-Book handoff. No simulation_books or
book-source edit occurred.

The evidence package is ready for the author's Metrics code-readiness decision.
The next gate is explicit author review/acceptance, with separate authorization
for any publication. Book Phase 9 then still requires its own explicit execution
authorization under the independent book roadmap. No book transition, book
prompt execution or later campaign begins here. **STOP after M4.**

### M4 author approval and publication closeout — 2026-10-04

**M4 — PASS / COMPLETE / AUTHOR APPROVED.**
**METRICS CODE-READINESS — AUTHOR APPROVED.**

The author explicitly accepted M4 and the completed Metrics evidence package
after reviewing the preceding closeout. All phases M0, M0C, M1, M2, M3 and M4
are now **PASS / COMPLETE / AUTHOR APPROVED**. The preceding review-pending
record, its unstaged state and its publication prohibition describe the earlier
execution handoff; they remain intact as historical evidence. This separate
author instruction authorizes only approval finalization and bounded publication.

Classification: documentation maintenance and publication; affected artifact
and sole editable/staged path: `doc/pyxcybsim_next_product_stage_roadmap.md`.
No production code, tests, declarations, generated models, scientific assumptions
or tolerance changed. The exact reviewed roadmap SHA-256 before this approval
update was `22903f616b0c5ba9cc6139070c174a8c0d4920c433586690db40a56c4d1d7c32`.
The full M0–M4 evidence is preserved, including T01–T18 and D1–D7 dispositions,
API signatures/return shapes/imports, facade ownership, canonical declarative
delegation, units, observations, input and regional semantics, accumulation
phase/side contracts, F identifiability/assertions and known-F/external-CLz paths.

Accepted saved-file validation remains **1025 collected / 1025 passed / 0 failed /
0 skipped / 0 deselected / all exits 0**: observable/MRT/accumulation/F 701,
terminal modes 10, legacy moments/tails/IV 52, declarative/nonlinear-hybrid 245,
units/input/state-jumps 17. Exact commands and logs remain in the preceding M4
record. Publication rechecks those saved logs and counts; it does not represent
them as a second test execution. No scientific source changed, so focused
documentation, Git and protected-file checks are the meaningful fresh validation.

Before editing, `git fetch origin` and GitHub live confirmed HEAD, local main
and origin/main at accepted M3
`44b772d170b417c1263f0d48ea8ace8b493fc80e`, with only the reviewed roadmap change
and an empty index. The authorized `codex/metrics-m4-closeout` branch was created
from that baseline with the change present. All 47 protected SHA-256 values,
including both PDFs, the other three documents and 42 tracked VdStudy files,
match the verified M4 state. The unchanged SF-PK-01 body and saved M4 contract
are checked against the baseline; the entire preceding M4 evidence closeout is
checked against the reviewed file. No VdStudy notebook, R/PKNCA, OpenModelica/FMU,
LLM provider or book build is run. No simulation_books or book source is edited.

Publication gates: canonical `check_notes_lifecycle.py` in om_env,
`git diff --check`, `git diff --cached --name-only` and
`git diff --cached --check`; staged paths must be exactly the roadmap above.
Publication identity is the single commit carrying this approval record on
`codex/metrics-m4-closeout`, parent accepted M3, message
`Complete Metrics M4 code-readiness closure`. Resolve its full resulting SHA
from Git history and the final publication report rather than embedding a
self-referential commit hash. No other file is authorized for this commit.

The author authorizes pushing the closeout branch, fetching again, and
fast-forward-only promotion to local/remote main only while freshly fetched
origin/main remains exactly the accepted M3 SHA. A moved main blocks promotion.
No merge commit, squash, cherry-pick, rebase, force push or history rewrite is
authorized. Final verification requires all four local/remote main/closeout refs
to equal the new commit, GitHub live confirmation, the exact one-file published
scope and an empty `git status --short`. Local publication check output remains
under `notes/agent-runs/2026-10-04/`; the final report records the actual SHA and
publication outcome. These gates do not alter the accepted scientific evidence.

**SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of PK
Metrics — NOT YET IMPLEMENTED / future book work** remains exactly preserved at
[its canonical record](#sf-pk-01),
`doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01`, including the complete
pedagogical, regional-balance, jump-chain, multistate-boundary and independent
validation requirements. It must survive the subsequent Metrics-to-Book
transition; this publication implements no part of that future book work.

The next transition is **separate explicit author authorization for Book Phase 9
under the independent book roadmap**. The Metrics code-readiness prerequisite
is satisfied; book execution/editing is not authorized by this closeout.
D1–D7 remain AUTHOR APPROVED DEFERRAL. No M5, LLM, database, optimization or
other campaign is started. **STOP after M4 publication.**

### Roadmap execution handoff

```text
recommended executor:
.github/prompts/action-execute-roadmap-phases.prompt.md

default:
ROADMAP_EXECUTION_MODE = stop_after_each_phase

current phase closeout:
M4 — PASS / COMPLETE / AUTHOR APPROVED
METRICS CODE-READINESS — AUTHOR APPROVED

durable editorial carry-forward (not execution authorization):
SF-PK-01 — Scientific Foundations appendices / Scientific Foundations of PK Metrics
NOT YET IMPLEMENTED / future book work; retained through M4, carry into Metrics-to-Book
canonical link: doc/pyxcybsim_next_product_stage_roadmap.md#sf-pk-01

next gate:
separate explicit author authorization for Book Phase 9 under its own roadmap
Metrics code-readiness prerequisite is satisfied; book execution is not authorized

future transition, not execution authorization:
Book Phase 9 remains NOT STARTED; its independent roadmap and author gates
remain authoritative. No Metrics-to-Book editing is authorized by M4 closure.

automatic continuation:
NOT authorized; STOP after M4 publication
```

Current execution state: M0 PASS / COMPLETE / AUTHOR APPROVED.
M0C PASS / COMPLETE / AUTHOR APPROVED.
M1 PASS / COMPLETE / AUTHOR APPROVED.
M2 PASS / COMPLETE / AUTHOR APPROVED.
M3 PASS / COMPLETE / AUTHOR APPROVED.
M4 PASS / COMPLETE / AUTHOR APPROVED.
METRICS CODE-READINESS — AUTHOR APPROVED.
M4 publication is separately authorized under the bounded gates above.
No Book Phase 9 execution or Metrics-to-Book editing is authorized. At each later authorized phase
closeout, record evidence and a bounded handoff; stop under the default mode. The old
PM1 automatic mode grants no continuation rights. M0 approval, Metrics code
readiness and the independent book gates cannot be bypassed by an executor mode.

### SF-PK-01 fulfillment and book publication closeout — 2026-10-05

The author subsequently authorized, reviewed and accepted Book Phase 9 +
P9-R1 + SF-PK-01. This supersedes the historical future-book and unauthorized
Book Phase 9 states above. The [canonical SF-PK-01 record](#sf-pk-01) binds
fulfillment to the published physical book commit and accepted PDF identity.
Book Phase 9 and P9-R1 are **PASS / COMPLETE / AUTHOR APPROVED**;
SF-PK-01 is **IMPLEMENTED / COMPLETE / AUTHOR APPROVED**. Independent focal
re-review passed; **P9-R2 NOT REQUIRED**.

M0, M0C, M1, M2, M3 and M4 remain **PASS / COMPLETE / AUTHOR APPROVED**;
**METRICS CODE-READINESS — AUTHOR APPROVED**, with accepted software authority
`354560ec4c3a25c8880db324c6267d2063b1b5a8`. This publication changes only the
two roadmaps; production code, tests, models/specifications and scientific
contracts remain unchanged. Historical validation is retained, not rerun or
represented as fresh publication evidence.

The next book gate is **Phase 10 — LLM-Assisted Workflows v1 Completion —
PLANNED / NOT STARTED / AUTHOR CODE-READINESS CONFIRMATION REQUIRED**.
Phase 9 fulfillment does not satisfy the separate LLM/tooling gate.
`ROADMAP_EXECUTION_MODE = stop_after_each_phase`; no Phase 10 authorization
or execution, no LLM implementation. **STOP after closeout/publication.**
