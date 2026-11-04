# D1–D4 independent-review handoff

**INDEPENDENT REVIEW PENDING.** Local implementation only. Published UX2-R/UX2-R-F
acceptance is preserved; no approval/publication of this feature is claimed.
Base `6ac1f2d887aedfff35d8ccfdd15fa77d99c61e4b`, branch
`codex/assistant-document-context-d1-d4`.

| Increment | Commit / changed source groups |
|---|---|
| F2 | `d57f852f4dc7c16c9a4e03063988265a45e78b6d`, `-x e426fa9603cd68ec399b6edab329d233b87855c2`; om_env.yml, check_dash_environment.py, F2 report/roadmap |
| Design | `73a1d7a68a19ba6bbdf4cc8d8821aae8efc11f06`, `-x cdb0e2cd38a4077ff0451586d923e102fb51ff8b`; design and additive roadmap |
| D1 | `865b89066c90ee08b5a6195c4ac0dd8fc628fba6`; core contracts/context/client/assistance/continuity, new document_context; Workbench service/viewmodel/continuity controls, document chooser; document tests and measurement/lint tools |
| D2 | `e528d4e7afd8276fbda22a3fc307e3794abee497`; assistant_transcript, existing chat regressions, new long-reader tests, help/report/roadmap |
| D3 | `5d180fb38971b8ac5cbe9baf24d0541076cefd44`; continuity/compaction_consent/assistance/recovery, Workbench recovery/continuity/session controls, reduced-fidelity and GUI tests, help/report/roadmap |
| D4 | This closeout commit; combined workflow tests, restored-original-pin omission ledger, independent RAG diagnostics, recovery priority/layout guards, command-receipt tool and reports |

Full paths/commands/exits: [receipts](assistant_document_context_d1_d4_commands.md).
Architecture/limits/failures/captures: [campaign report](assistant_document_context_d1_d4.md).
Original [design](../design/assistant_document_context_and_recovery.md).
Reviewed candidate 14df421 seal (predates pin correction): `d4-source-closeout.json`, SHA-256
`6c110ae00e1f3cda9bdfbaaa4340c5330fcfa90ddb726b31a6fdf429d5f51324`.
For the focal pin-correction candidate, use the new seal and validation receipts
in the campaign report's final blocker-correction section. Independent verification
of that correction is pending; earlier seals are not silently reinterpreted.

Review priorities:

1. Intersect acquisition, selected characters, composed input, actual canonical /
   native wire bytes, output/reasoning reservation and every authorized fallback.
   Unknown capacity/declaration/qualification must stay distinct. Probe Unicode,
   escaping, hard ceilings and refusal before dispatch.
2. Validate full streaming hashes, exact character ranges, cancellation, links,
   drift and secrets across boundaries. Full read is not full analysis. Mandatory
   sources may not silently disappear; partial RAG and per-stage authorization
   retain separate scope and their existing limits.
3. Inspect ConsentOwner loss epoch/proposal/typed authorization/begin/check/finish.
   Try replay/double acceptance, revoke, profile/fallback/pin/attachment/draft
   changes and History-reopened owners. Loss and transmission decisions must remain
   separate, operation-specific and RAM-only; strict automatic grants refuse loss.
4. Check pins against exact affected original hashes/ranges, target feasibility,
   generation/edit retention and untrusted-data status. Check incomplete/format/
   invented-quantity rejection, reduced lineage and explicit quantity restoration.
   Lexical checks cannot prove parameter association, negation or semantic fidelity.
5. Verify pending-question continuation, bounded calls/retries, metadata-only
   dispatch receipts, alive/inactive owner delivery and disposed-owner orphan
   discard. No ordinary-question permission may be borrowed from compaction.
6. Stress bounded reader windows, row/cache limits, delayed render cancellation,
   complete copying, keyboard/selection and native DPR 1/1.5 layouts. The recorded
   mixed offscreen storage-stress crash was not a passing run. The original fresh
   two-case receipt also used offscreen. A successful Windows-native reproduction
   was separately reported by the independent reviewer in the author's correction
   task; the original crash has no proven root cause or definitive resolution.

Documents hard maxima: 8 MiB/file, 16 MiB collection, 512k selected characters,
640k composed characters, 4 MiB wire, 16 selections; lower typed bounds supported.
Eight sessions / 32 MiB residence unchanged. Pins 16 / 4k characters. Stage plan
at most 64 exact ranges, individually authorized; no autonomous synthesis. Reader
4k-character windows, 24 rows/cache entries, one worker; existing math bounds stay.

Limits: retrieval is partial; semantic omissions cannot be fully inventoried;
quantity recognition is the published lexical contract, not a scientific parser.
Pins protect exact text, not truth. Cross-window selection is unavailable; full
Copy remains. History restores originals without transient summaries, attachments
or grants. No new persistence, provider qualification, Internet/tools or LaTeX
capabilities. Operative om_env unchanged; F2 not published/author accepted.

Author real-provider smoke after independent disposition:

- Extend a PK/PD conversation with units/parameters, hypotheses, corrections and
  contradictory unverified claims; compare successive strict summaries to originals.
- Attach one/several large UTF-8 documents; check exact full/excerpt scope, truthful
  refusal/unknown capacity, partial retrieval and individual staged review. Verify
  mandatory exhaustion preserves the question without compaction retry loops.
- Exercise strict infeasibility, decline loss, then deliberately accept with pins.
  Verify actual omissions/attribution; ordinary remote Send needs separate consent.
- Revoke/change route or attachment while blocked; switch, close and reopen
  History. Check summary/grant/Audit isolation and original preservation.
- Expand/scroll/copy long Markdown/code/math in both themes/layouts at native DPI.
  Record actual model/route/fallback, level, capacity provenance, finish reason
  and Audit admission diagnostic; omit credentials.

STOP after local commit. Publication/acceptance require a separate instruction.
**C3 / RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.**
