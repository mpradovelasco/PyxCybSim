# PyxCybSim Database Backend Design

## Status And Scope

This document is the Phase 17 design artifact for the future PyxCybSim database backend. It is a planning and architecture document only: no database dependency, migration, runtime service, or GUI component is introduced in this phase.

The design is intended to support a later professional GUI workbench without making the GUI the owner of database semantics. Database read/write rules, validation-state transitions, provenance, and frozen-study behavior belong in backend services first. GUI viewmodels should consume explicit service contracts and remain read-only by default until a backend workflow is intentionally exposed.

## Goals

- Define the relational database domains that PyxCybSim will need for protected model libraries, parameter knowledge bases, publications, research notes, and reproducible frozen studies.
- Preserve the existing source-of-truth boundaries for `.modelspec`, `.experimentspec`, `*.simulationbuilder.json`, generated Python, generated notebooks, result artifacts, and external runtime artifacts.
- Establish how model validation state, model-associated parameters, species-specific biochemical and physiological parameters, and provenance evidence are represented.
- Prepare the Phase 18 GUI browser/viewmodel contract for searching and inspecting database-backed records without adding database code in this phase.
- Make room for PostgreSQL as the primary relational target while keeping early service tests possible through small fixtures and repository-local fakes.

## Non Goals

- Do not add PostgreSQL, SQLAlchemy, Alembic, psycopg, or other database dependencies yet.
- Do not implement migrations, repositories, database services, Qt widgets, or GUI runtime integration.
- Do not move project artifacts into a database as their primary source of truth.
- Do not make generated Python or generated notebooks authoritative over declarative specifications.
- Do not define access-control policy in enough detail for regulated deployment; this phase only records initial assumptions.

## Product Boundary

Phase 17 belongs to the first product phase as a design pass. It prepares the database-backed library concept needed by the GUI workbench, but it does not make the database available to end users.

Phase 18 may add GUI-facing browser/viewmodel contracts only after backend read APIs exist. If the backend is still absent, Phase 18 must stop at the integration gate and report the missing backend instead of inventing GUI stubs with fake persistence.

Phase 19 remains a different product phase. It may include deeper productization, multi-user workflows, database migrations, administration, authorization, deployment, and validated-library operations that exceed the first GUI workbench product boundary.

## Relational Strategy

The target database is PostgreSQL-first. The expected architecture is a normalized relational core with carefully bounded JSONB metadata columns for semi-structured provenance, parser summaries, import manifests, and external-runtime descriptors.

Recommended principles:

- Keep durable identifiers stable and opaque. Human-readable names are labels, not primary keys.
- Store revisions append-only when they affect reproducibility, validation, or scientific interpretation.
- Use explicit relationship tables rather than hiding important links in JSONB.
- Use content hashes for copied artifacts so frozen studies can deduplicate identical files while preserving study-local snapshots.
- Keep generated files and result outputs classified by source status, not by file extension alone.
- Let backend service objects own transactions, validation-state transitions, clone policies, and artifact snapshotting.
- Use repository-local fake stores only for focused tests until the PostgreSQL implementation exists.

## Source And Artifact Contracts

| Artifact family | Current authority | Database policy |
| --- | --- | --- |
| `.modelspec` | Declarative model source | Store record, parsed summary, validation state, provenance, and immutable snapshots when protected or frozen. Do not replace the source declaration. |
| Generated model Python | Derived from `.modelspec` or user-owned detached code | Store generation provenance and optional snapshot when used in a frozen study. Do not treat generated code as authoritative over the source spec. |
| `.experimentspec` | Declarative experiment source | Store record, parsed summary, bindings, validation state, and immutable snapshots when frozen. |
| `*.simulationbuilder.json` | GUI/service-owned simulation-builder source artifact | Store as a first-class source artifact with schema version, builder kind, target model, generated-script provenance, and snapshots when frozen. |
| Generated scripts and notebooks | Derived execution or analysis artifacts | Store provenance and optional snapshot when they were actually used. They remain generated unless explicitly detached by the user. |
| Detached Python or notebooks | User-owned editable artifacts | Store as external or workspace-owned sources with provenance and optional study snapshots. |
| Dataset, metric, summary, figure, and export outputs | Result artifacts | Store manifest metadata and hashes by default. Copy payloads into frozen studies only when explicitly requested. |
| External Modelica, FMU, or OpenModelica artifacts | External runtime artifacts | Store references, checksums, import manifests, runtime evidence, and optional copied payloads according to reproducibility policy. |

## Logical Domains And Entities

The names below are logical names, not a migration contract.

| Entity | Purpose | Key relationships |
| --- | --- | --- |
| `db_namespace` | Groups projects, libraries, laboratories, or workspaces. | Owns models, parameters, publications, notes, and studies. |
| `artifact_snapshot` | Immutable copied source artifact with path, media type, hash, size, and optional content storage pointer. | Linked to model revisions, experiment revisions, simulation-builder revisions, frozen studies, and external artifacts. |
| `artifact_reference` | Non-copied artifact reference with URI/path, hash if available, source status, and refresh policy. | Used for outputs and external artifacts that are not copied. |
| `model_record` | Stable model identity, label, domain tags, protection status, and current revision pointer. | Has many model revisions and validation events. |
| `model_revision` | Immutable model version with source artifact, parser summary, parameter bindings, and provenance. | Belongs to a model record and may be used by studies. |
| `model_validation_event` | Append-only validation-state transition with reviewer, evidence, protocol, notes, and timestamp. | Targets a model revision. |
| `model_parameter_binding` | Associates model symbols or parameters with database parameter definitions and values. | Links model revisions to parameter definitions and selected parameter values. |
| `species` | Species/taxon entry with identifiers, aliases, strain/population metadata, and parent taxonomy reference. | Used by parameter values and applicability constraints. |
| `unit_term` | Canonical unit string, dimensionality, conversion metadata, and source vocabulary. | Referenced by parameter definitions and values. |
| `parameter_definition` | Abstract biochemical, physiological, or model parameter concept. | Has values, evidence, tags, and model bindings. |
| `parameter_value` | Species/context-specific value with unit, uncertainty, range, distribution, and applicability fields. | References parameter definition, species, evidence, and publications. |
| `parameter_evidence` | Provenance record for parameter values: method, source quality, extraction notes, and confidence. | Links values to publications, notes, datasets, or manual curation. |
| `publication` | Bibliographic record with DOI, title, authors, journal, year, URL, citation metadata, and attachment references. | Linked to parameters, models, notes, and studies. |
| `research_note` | Versioned note with author, timestamp, tags, markdown/plain text body, and linked records. | Linked to publications, parameters, models, experiments, and studies. |
| `experiment_record` | Stable experiment identity when experiments are managed in the database. | Has experiment revisions and study links. |
| `experiment_revision` | Immutable `.experimentspec` snapshot or detached experiment artifact with binding summary. | May be used by studies and generated runners. |
| `simulation_builder_record` | Stable identity for a GUI/service-created simulation-builder source artifact. | Has builder revisions and generated-script provenance. |
| `simulation_builder_revision` | Immutable `*.simulationbuilder.json` snapshot with schema version and target execution layer. | May generate scripts or notebooks and may be frozen into studies. |
| `study_record` | Stable identity for a complete scientific study or work package. | Has study revisions, notes, publications, and artifacts. |
| `study_revision` | Frozen or draft study composition with model, experiment, builder, parameter, external artifact, and result manifest links. | Owns frozen artifact snapshots and result metadata. |
| `study_result_manifest` | Metadata for result artifacts: kind, path/URI, hash, producing command, backend, row counts, metrics, and copy policy. | Linked to a study revision; payload is optional. |
| `external_runtime_record` | Captures external runtime integration context such as Modelica source, FMU, OpenModelica request, tool version, and runtime evidence. | Linked to artifacts, studies, and generated outputs. |
| `tag` | Controlled or free-form labels for search and grouping. | Applied through relationship tables. |
| `audit_event` | Append-only record of material database operations. | References actor, entity, action, timestamp, and request metadata. |

## Version And Provenance Fields

Revision-like entities should include:

- `id`, `stable_record_id`, `revision_number`, `created_at`, `created_by`.
- `schema_version` or `format_version` for serialized source artifacts.
- `source_kind`, `source_status`, `source_path_or_uri`, and `source_hash`.
- `parser_or_importer_version` when summaries are derived from PyxCybSim parsers.
- `workspace_origin` and optional Git metadata when available.
- `provenance_json` for bounded structured details that do not justify first-class tables yet.
- `supersedes_revision_id` when a new revision intentionally replaces an earlier one.

Validation-state entities should include:

- `state`, `state_started_at`, `state_set_by`, `reason`, and `evidence_summary`.
- Links to validation protocols, test logs, result manifests, publications, and research notes.
- Explicit distinction between static review, fake-first runtime evidence, real external-runtime evidence, and saved-file validation.

## Protected Model Lifecycle

The protected model library should be revision-based.

1. A model is imported or registered as a draft `model_record`.
2. Each material source change creates a new `model_revision`.
3. A revision can move from `draft` to `candidate` when parser validation, required metadata, and parameter bindings are sufficient for review.
4. A revision can move to `validated` only through an explicit validation event with evidence.
5. A validated revision is protected. Direct editing is disallowed; edits create a new draft revision or a clone.
6. A validated revision can later be marked `deprecated` or `retired` without modifying its historical study links.
7. A rejected candidate remains auditable and may be superseded by a later revision.

Recommended validation states:

- `draft`: editable, not trusted for protected-library use.
- `candidate`: complete enough for validation review.
- `validated`: protected and usable as a validated library model.
- `deprecated`: still reproducible but no longer recommended.
- `retired`: retained for historical access only.
- `rejected`: review failed or evidence is insufficient.

Clone/edit policy:

- Clone-to-workspace creates a new workspace source copy and records its origin.
- Clone-to-library creates a new draft library revision or a new model record, depending on whether identity is preserved.
- Editing a protected validated revision in place is not allowed.
- Generated Python must not be used to bypass `.modelspec` authority when the original source is declarative.

## Frozen Study Policy

A frozen complex study is a reproducibility package represented by a `study_revision`.

When a study is consolidated into the database, the backend should copy every input or source artifact needed to reconstruct the study:

- `.modelspec` sources and protected model revision metadata.
- `.experimentspec` sources.
- `*.simulationbuilder.json` source artifacts.
- Detached Python or notebooks when they were used as source artifacts.
- Generated scripts or notebooks when they were the executed artifact or otherwise needed to reproduce the exact run.
- Parameter values, parameter evidence summaries, and selected species/unit records.
- External Modelica/FMU references, hashes, import manifests, and runtime evidence.
- Linked research notes and publication references.

Output artifacts are omitted by default to avoid copying large datasets, figures, and exports. The frozen study still stores result manifests with paths, hashes, commands, execution backend, row counts, metric names, and timestamps when available. Output payloads can be copied on request through an explicit copy policy.

Later changes to models, experiments, parameters, notes, or publications must not alter the frozen study revision. New work creates a new study revision or a clone.

## Parameter Database Semantics

The parameter database should distinguish parameter concepts from observed, curated, or model-bound values.

`parameter_definition` records describe what a parameter means:

- canonical name, aliases, description, domain, and tags;
- expected unit or dimensionality;
- biological level such as biochemical, physiological, anatomical, exposure, or model-specific;
- optional ontology or vocabulary references;
- applicability notes and curation status.

`parameter_value` records describe a particular value under particular conditions:

- numeric value, range, interval, or distribution;
- unit and conversion policy;
- species, strain, sex, age, tissue, compartment, route, temperature, disease state, or other applicability constraints;
- uncertainty fields such as standard deviation, standard error, confidence interval, min/max, distribution parameters, and sample size;
- evidence quality, extraction method, and curator notes;
- source publication, dataset, note, or manual curation event.

Model-associated parameters should reference parameter definitions and selected values rather than duplicating untraceable constants. A model revision may still carry local parameters that have no database binding yet, but those should be explicitly marked as unbound or local.

## Publications And Research Notes

Publication records should store bibliographic metadata and stable identifiers, but they should not require full-text storage. Attachments and local PDFs can be represented as artifact references or snapshots according to project policy.

Research notes are first-class records because they often explain why a model, parameter value, or study decision was accepted. Notes should be versioned, linked to the records they discuss, and included by reference or snapshot when a study is frozen.

Useful relationships include:

- publication to parameter evidence;
- publication to model validation event;
- publication to study revision;
- research note to model revision;
- research note to parameter value;
- research note to study revision;
- research note to publication.

## GUI Browser And Viewmodel Contract For Phase 18

The Phase 18 GUI work should be a browser/inspection layer over backend read services. It should not own database persistence or simulate missing backend behavior.

Expected service-facing DTOs:

- `DatabaseSearchQuery`: domain, text query, filters, tags, species, validation state, date range, and pagination.
- `DatabaseRecordSummary`: id, domain, display label, version, validation state, protection status, tags, and brief provenance.
- `DatabaseRecordDetail`: full field inspection data, relationships, validation history, provenance, notes, publications, and artifact links.
- `DatabaseArtifactSnapshotSummary`: artifact kind, source status, hash, original path, snapshot state, and copy policy.
- `DatabaseClonePlan`: read-only plan describing what would be copied to a workspace and which source-of-truth rules apply.

Expected GUI capabilities:

- Search and filter protected models, parameter definitions, parameter values, publications, notes, and frozen studies.
- Inspect fields, provenance, validation events, linked notes, and linked publications.
- Show source-of-truth status for linked artifacts using the same semantics as the workbench artifact/source-status services.
- Plan clone-to-workspace operations without performing writes until backend write services exist.
- Keep records read-only by default, especially validated protected models and frozen studies.
- Surface missing backend or unavailable database connection as a clear diagnostic, not as fake data.

## Security And Access Assumptions

Early development can assume a trusted local user, but the schema should not block later role-based access control.

Initial assumptions:

- Database credentials and connection settings are configured outside GUI code.
- Backend services enforce write permissions, validation transitions, and clone policies.
- GUI viewmodels receive already-authorized DTOs.
- Audit events are recorded for protected-library writes, validation transitions, freezes, and clone operations.
- Sensitive unpublished notes or restricted model artifacts may later require per-record visibility rules.

## Migration, Backup, And Export

Migration tooling is deferred, but the design assumes:

- forward-only schema migrations for production-like databases;
- explicit schema versioning for serialized artifact snapshots and JSONB metadata;
- repeatable export of a study revision as a file bundle plus manifest;
- backup procedures that include relational data and artifact blob storage;
- integrity checks over artifact hashes and study manifests;
- import/export paths that preserve stable IDs where appropriate and remap them where necessary.

## Focused Test Fixture Strategy

When implementation begins, tests should start with backend service fixtures rather than GUI-only mocks.

Recommended fixture set:

- one protected validated model with a `.modelspec` snapshot and validation event;
- one draft model revision cloned from that model;
- one species with two parameter definitions and multiple parameter values with different evidence quality;
- one publication and one research note linked to a parameter value and model validation event;
- one frozen study containing a model source, experiment source, simulation-builder JSON, parameter selections, and result manifest without copied output payloads;
- one external FMU or OpenModelica runtime reference with hash and runtime evidence metadata.

GUI tests in Phase 18 should use a small fake read service that implements the final DTO contract, while backend persistence tests should later exercise the real database service layer.

## Open Questions And Deferred Decisions

- Exact database library and migration stack.
- Local development fallback, if any, when PostgreSQL is unavailable.
- Artifact blob storage location: database bytea, filesystem content-addressed store, object storage, or hybrid.
- Controlled vocabularies for species, units, evidence quality, model domains, and validation protocols.
- Full authorization model for multi-user or regulated deployments.
- Whether publication attachments are copied into frozen studies or only referenced by hash.
- How much generated notebook/script payload should be copied when the canonical source artifacts are already frozen.
- Import/export bundle format for frozen studies.
- How protected-library validation maps to future automated test evidence, reviewer sign-off, and external runtime evidence.
