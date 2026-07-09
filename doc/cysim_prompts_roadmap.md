# CybSim Prompt and Operational-Layer Roadmap

**Proposed repository path:** `doc/cysim_prompts_roadmap.md`  
**Current artifact filename:** `cysim_prompts_roadmap.md`  
**Status:** planning document; no implementation is requested by this roadmap itself.  
**Intended timing:** execute after a first useful draft of the CybSim book exists under non-versioned `cybsim_book/`.

> Naming note: the filename keeps the requested spelling `cysim_prompts_roadmap.md`. The project and content use the canonical spelling **CybSim**.

---

## 1. Purpose

This roadmap defines a controlled follow-up plan for maturing the new CybSim prompt line.

The immediate prompt-system split has already introduced two prompt files:

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`

Those prompts correctly separate **CybSim Modelica source work** from the existing **PyxCybSim external Modelica/FMU read/execution/binding flow**. However, the first version remains deliberately conservative: the creation prompt asks the agent to inspect `UseCases.Papers.PBPK.frmRyu2022` at use time instead of embedding a sufficiently distilled, source-derived model-frame pattern.

The goal of this roadmap is to plan a later refinement where the prompt files become more knowledgeable, more stable, and better supported by an operational validation layer.

---

## 2. Diagnosis

### 2.1 What is already correct

The current split is architecturally sound:

1. `flow-sim-modelica.prompt.md` remains a PyxCybSim-side external runtime flow.
2. `cybsim-*` prompts activate CybSim `.mo` source review, creation, editing, or refactoring.
3. CybSim `.mo`, `package.mo`, and `package.order` are treated as Modelica/OpenModelica sources, not as Python, `.modelspec`, or `.experimentspec`.
4. The prompts correctly avoid claiming real OpenModelica validation unless real commands are executed and reported.

### 2.2 What is not yet mature

The initial `cybsim-model-frmgen-create.prompt.md` still depends too much on repeated per-task source inspection of `frmRyu2022`.

That is safe, but inefficient and not ideal as the prompt line matures. The intended future state is:

- the prompt contains a distilled, source-derived summary of the `frmRyu2022` frame pattern;
- the prompt still instructs the agent to verify against current source when needed;
- source remains authoritative if the distilled prompt knowledge becomes stale;
- future CybSim book material under `cybsim_book/` can provide higher-level explanations, terminology, and modeling rationale;
- operational wrappers exist for reproducible CybSim source validation.

---

## 3. Desired end state

After this roadmap is executed, the CybSim prompt line should support three levels:

### 3.1 Prompt-level knowledge

The main CybSim frame-generation prompts should include distilled, compact, maintainable knowledge about:

- the `frmRyu2022` package/frame structure;
- the role of `livingStructures`;
- the role of `fullMod`, `lumpedMod`, `singlePK`, and app models;
- protected desk classes;
- package-order expectations;
- inheritance and interface patterns;
- common declarations versus paper-specific declarations;
- validation limits and OpenModelica assumptions.

The prompts should not merely say “inspect `frmRyu2022`”; they should provide the stable pattern extracted from `frmRyu2022`, while still requiring source verification when editing or when stale-source risk exists.

### 3.2 Documentation-level knowledge

The non-versioned `cybsim_book/` tree should be used as a knowledge source only after it contains a sufficiently coherent first version.

The expected role of `cybsim_book/` is:

- explain CybSim architecture and modeling concepts;
- provide terminology and rationale;
- help distill prompt knowledge;
- support future prompt specialization.

However, `cybsim_book/` should not override source code. If the book and `.mo` sources disagree, the source must be treated as the implementation authority and the discrepancy must be reported.

### 3.3 Operational validation layer

A dedicated CybSim operational layer should exist under `tools/agent/` before substantial CybSim `.mo` refactoring begins.

This layer should support:

- CybSim source-bundle refresh/staleness checks;
- OpenModelica runtime availability checks;
- package and `package.order` validation;
- focused class validation by fully qualified Modelica class path;
- package/subtree validation;
- reproducible logs under `notes/agent-runs/YYYY-MM-DD/`;
- explicit distinction between static review, fake-first evidence, and real OpenModelica evidence.

---

## 4. Source authority hierarchy

For future CybSim prompt refinement, use this authority order:

1. **User task instructions** for the current requested change.
2. **Live CybSim `.mo`, `package.mo`, and `package.order` sources**, when available.
3. **Fresh CybSim source bundles** generated from the live source tree.
4. **CybSim book material under `cybsim_book/`**, for explanation and distilled architectural knowledge.
5. **Existing prompt files and operational guides**.
6. **Historical documentation or stale generated artifacts**, only as background and never as source authority.

Rules:

- Do not infer hidden Modelica classes, connectors, package entries, FMU variables, or OpenModelica behavior.
- Do not use generated artifacts as source truth if corresponding `.mo` sources are available.
- If a source bundle and live source disagree, treat the bundle as potentially stale unless the task explicitly uses the bundle as a frozen snapshot.
- If `cybsim_book/` disagrees with live source, report the inconsistency and preserve source semantics.

---

## 5. Roadmap

## Phase C0 — Preserve the current split and record this roadmap

### Objective

Keep the current prompt-system split as a safe baseline and add this roadmap as the deferred plan for maturation.

### Scope

- Add `doc/cysim_prompts_roadmap.md`.
- Do not modify the current `cybsim-*` prompts in this phase.
- Do not modify CybSim `.mo` source files.
- Do not implement operational wrappers yet.

### Editable files

- `doc/cysim_prompts_roadmap.md`

### Read-only context

- `.github/copilot-instructions.md`
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`
- `.github/prompts/cybsim-model-frmgen-review.prompt.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`

### Validation

Static validation only:

```powershell
git diff --check
rg -n "CybSim Prompt and Operational-Layer Roadmap|cysim_prompts_roadmap|cybsim_book|frmRyu2022" doc .github
```

### Acceptance criteria

- Roadmap exists.
- Current prompt-system split remains unchanged.
- No runtime, Python, Modelica, notebook, FMU, `.modelspec`, or `.experimentspec` files are modified.

---

## Phase C1 — Audit available CybSim knowledge after the book draft exists

### Objective

Use the first coherent draft of `cybsim_book/` plus current CybSim sources to identify what knowledge should be distilled into CybSim prompt files.

### Preconditions

- `cybsim_book/` exists under the PyxCybSim project root.
- It contains enough material to explain CybSim architecture, frame models, PBPK/PBPK-like composition, and the `frmRyu2022` use case.
- Current CybSim source bundles or live source are available.

### Scope

Read and compare:

- `cybsim_book/`
- `artifacts/cybsim_sources_bundles/INDEX.md`, if present;
- source bundle containing `UseCases/Papers/PBPK/frmRyu2022`;
- live `CybSim/UseCases/Papers/PBPK/frmRyu2022*`, if available;
- `ModelBuilding/Templates/emptyPBPKframe.mo`, if available;
- related package files and `package.order`.

### Deliverable

Create a knowledge extraction report, for example:

```text
doc/cybsim_prompt_knowledge_frmgen.md
```

This report should summarize:

- `frmRyu2022` package organization;
- frame-level declarations;
- model variants;
- app models;
- desk/protected helper classes;
- inheritance and interface patterns;
- `package.order` requirements;
- mandatory versus optional elements;
- Ryu2022-specific elements that must not be generalized;
- source/book discrepancies.

### Editable files

- `doc/cybsim_prompt_knowledge_frmgen.md`

### Read-only context

- `cybsim_book/**`
- CybSim source bundles
- Live CybSim source tree
- current `cybsim-*` prompts

### Validation

Static validation:

```powershell
git diff --check
rg -n "frmRyu2022|livingStructures|fullMod|lumpedMod|singlePK|package.order|emptyPBPKframe" doc/cybsim_prompt_knowledge_frmgen.md
```

If a source-bundle tool exists:

```powershell
conda run --no-capture-output -n om_env python scripts/build_cybsim_sources_bundles.py --check
```

Use the actual supported CLI flags; do not invent flags. If the tool lacks `--check`, report that and use its documented or inspectable behavior.

### Acceptance criteria

- The extracted pattern is concrete enough to update prompt files.
- It distinguishes stable frame structure from Ryu2022-specific scientific content.
- It identifies stale, missing, or contradictory sources.

---

## Phase C2 — Refine `cybsim-model-frmgen-create.prompt.md`

### Objective

Replace the current “reanalyze `frmRyu2022` every time” emphasis with a distilled, source-derived pattern section.

### Scope

Modify only the create prompt and, if necessary, the prompt-selection guide.

The prompt should still require source verification when:

- editing live `.mo` files;
- generating a new concrete model;
- source-bundle freshness is uncertain;
- the task depends on a detail not covered by the distilled pattern;
- the book and source disagree.

### Required prompt changes

Add a section such as:

```text
Distilled frmRyu2022 frame pattern
```

It should include, compactly:

- package/frame structure;
- class categories;
- inheritance/interface relationships;
- expected package-order updates;
- model-variant pattern;
- app-model pattern;
- protected desk/helper pattern;
- mandatory inputs for a new model;
- explicit non-generalizable Ryu2022-specific elements.

Change the current source-analysis wording from:

```text
Before designing or editing a new model, inspect the actual frmRyu2022 source...
```

to something closer to:

```text
Use the distilled frmRyu2022 frame pattern below as the default structural template. Before editing live CybSim source or relying on a detail not captured here, verify against the current source or a fresh source bundle. Source wins over this prompt if they disagree.
```

### Editable files

- `.github/prompts/cybsim-model-frmgen-create.prompt.md`
- optionally `doc/guia_prompt_files_copilot_codex.md`

### Read-only context

- `doc/cybsim_prompt_knowledge_frmgen.md`
- `cybsim_book/**`
- CybSim source bundles or live source
- `.github/prompts/cybsim-model-frmgen-review.prompt.md`

### Validation

Static checks:

```powershell
git diff --check
rg -n "Distilled frmRyu2022 frame pattern|Source wins|livingStructures|fullMod|lumpedMod|singlePK" .github/prompts/cybsim-model-frmgen-create.prompt.md
```

Optional focused prompt-related tests if available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_prompt_assembly.py
```

### Acceptance criteria

- The create prompt contains usable distilled structural knowledge.
- It does not copy excessive source code.
- It does not invent scientific constants or equations.
- It keeps source authority explicit.
- It remains a CybSim Modelica source prompt, not a PyxCybSim external runtime prompt.

---

## Phase C3 — Refine `cybsim-model-frmgen-review.prompt.md`

### Objective

Improve the review prompt so it can use the distilled frame knowledge to evaluate existing CybSim frame-based models more directly.

### Scope

Modify only the review prompt and, if needed, the guide.

### Required prompt changes

Add a compact checklist derived from `doc/cybsim_prompt_knowledge_frmgen.md`:

- expected frame/package elements;
- expected model variant classes;
- expected app/desk/helper classes where applicable;
- expected package-order and package nesting rules;
- expected separation between model-specific content and frame-provided content;
- expected validation evidence.

The review prompt should remain more general than the create prompt, because it may review frame-like packages not identical to `frmRyu2022`.

### Editable files

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`
- optionally `doc/guia_prompt_files_copilot_codex.md`

### Validation

```powershell
git diff --check
rg -n "frmRyu2022|frame pattern|package.order|source wins|OpenModelica" .github/prompts/cybsim-model-frmgen-review.prompt.md
```

Optional focused prompt-related tests if available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_prompt_assembly.py
```

### Acceptance criteria

- The review prompt can assess frame-pattern conformity without forcing full rediscovery each time.
- It still supports source-level review of other frame-like CybSim models.
- It does not overfit all future CybSim models to Ryu2022.

---

## Phase C4 — Design and implement minimal CybSim operational preflight

### Objective

Create the first dedicated operational wrapper for CybSim source work.

### Candidate file

```text
tools/agent/cybsim_env_check.py
```

### Scope

The tool should check:

- repository root resolution;
- `CybSim/` root or `CYBSIM_LIB`;
- existence of `package.mo`;
- availability of OpenModelica executable or OMPython if needed;
- ability to report versions where available;
- output/log location under `notes/agent-runs/YYYY-MM-DD/`.

It should not validate a model class yet.

### Editable files

- `tools/agent/cybsim_env_check.py`
- focused tests, for example `tests/test_cybsim_env_check.py`
- documentation guide updates if needed

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_env_check.py
```

If the tool is runnable in the current environment:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_env_check.py
```

### Acceptance criteria

- Missing OpenModelica is reported as unavailable runtime, not as project-code failure.
- Missing `CybSim/package.mo` is reported clearly.
- The wrapper is Windows-compatible and does not require Bash/Node/POSIX tools.
- Logs/provenance are reproducible.

---

## Phase C5 — Implement focused CybSim class validation

### Objective

Create a wrapper to validate one fully qualified CybSim Modelica class.

### Candidate file

```text
tools/agent/cybsim_validate_class.py
```

### Expected behavior

Given a class path such as:

```text
CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod
```

the tool should, when OpenModelica is available:

1. load CybSim `package.mo`;
2. optionally load Modelica Standard Library;
3. check that the class exists;
4. run `checkModel`;
5. run `instantiateModel` or equivalent flattened-model check;
6. report command, runtime availability, exit code, diagnostics, and log path.

### Scope limits

- Do not simulate by default.
- Do not export FMUs by default.
- Do not modify source.
- Do not treat warnings as fatal unless configured.
- Do not hide OpenModelica errors.

### Editable files

- `tools/agent/cybsim_validate_class.py`
- focused tests, probably with fake/mocked OMPython controller first
- documentation guide update

### Validation

Fake-first tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_validate_class.py
```

Real-runtime validation only when available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod
```

### Acceptance criteria

- Fake-first tests cover command construction and diagnostics.
- Real-runtime evidence is clearly separated from fake-first evidence.
- The tool can be referenced safely by `cybsim-*` prompts.

---

## Phase C6 — Implement package/subtree validation

### Objective

Support validation of a selected CybSim package subtree without running the entire CybSim library.

### Candidate file

```text
tools/agent/cybsim_validate_package.py
```

### Expected behavior

Given a package path such as:

```text
CybSim.UseCases.Papers.PBPK.frmRyu2022
```

the tool should:

- load CybSim;
- discover candidate models/classes under the package;
- validate selected classes or all instantiable classes under configurable limits;
- report skips, warnings, errors, and runtime availability;
- avoid expensive full-library simulation.

### Editable files

- `tools/agent/cybsim_validate_package.py`
- focused tests
- documentation guide update

### Validation

Fake-first tests first. Real-runtime validation only when OpenModelica is available.

### Acceptance criteria

- The tool supports bounded validation.
- It can validate one package subtree without requiring a full CybSim sweep.
- It records reproducible logs.

---

## Phase C7 — Add source-bundle freshness and prompt-context checks

### Objective

Ensure agents do not rely on stale CybSim source bundles when editing or reviewing source.

### Candidate capabilities

- check whether bundles exist;
- compare source timestamps or manifest data with live source;
- report stale/missing bundles;
- optionally refresh bundles using `scripts/build_cybsim_sources_bundles.py`;
- produce clear evidence that a prompt used live source, a fresh bundle, or a stale snapshot.

### Candidate file

```text
tools/agent/cybsim_sources_context_check.py
```

or integrate into existing bundle script if that is cleaner.

### Editable files

- `tools/agent/cybsim_sources_context_check.py` or `scripts/build_cybsim_sources_bundles.py`
- focused tests
- guide updates

### Validation

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_cybsim_sources_context_check.py
```

### Acceptance criteria

- The tool helps agents decide whether to trust bundle context.
- It does not modify CybSim source.
- It reports stale context explicitly.

---

## Phase C8 — Connect operational wrappers to CybSim prompt files

### Objective

Update `cybsim-*` prompts so they refer to the new CybSim operational wrappers instead of generic validation recommendations.

### Scope

Update:

- `.github/prompts/cybsim-model-frmgen-review.prompt.md`
- `.github/prompts/cybsim-model-frmgen-create.prompt.md`
- `doc/guia_prompt_files_copilot_codex.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`

### Required prompt changes

The prompts should specify:

- static review mode;
- source-context check mode;
- focused class validation mode;
- package/subtree validation mode;
- real-runtime evidence reporting;
- stop conditions when runtime is unavailable.

### Validation

```powershell
git diff --check
rg -n "cybsim_env_check|cybsim_validate_class|cybsim_validate_package|cybsim_sources_context_check" .github doc tools tests
```

Prompt-related focused test if available:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_prompt_assembly.py
```

### Acceptance criteria

- Prompt files and guides reference actual wrappers.
- Prompt files no longer suggest improvised OpenModelica validation commands when wrappers exist.
- The separation from PyxCybSim external runtime remains explicit.

---

## Phase C9 — Pilot on a read-only review task

### Objective

Validate the matured prompt and operational layer without editing CybSim source.

### Candidate pilot

Review:

```text
CybSim.UseCases.Papers.PBPK.frmRyu2022
```

or a related package selected by the user.

### Expected result

The agent should produce:

- source classification;
- frame structure summary;
- package/order findings;
- Modelica consistency findings;
- scientific/modeling findings;
- validation evidence;
- no source edits.

### Acceptance criteria

- The prompt guides the agent toward the correct layer.
- The operational tools produce reproducible evidence or clear runtime skips.
- The report distinguishes prompt knowledge, source evidence, and real-runtime evidence.

---

## Phase C10 — Pilot on a controlled creation/refactor task

### Objective

Use the matured prompt system and operational layer for a small, bounded CybSim source task.

### Candidate tasks

Choose one:

1. create a minimal frame-based skeleton package with no invented scientific constants;
2. refactor documentation/annotations only in an existing CybSim model;
3. add a clearly specified small model variant using user-provided equations and parameters.

### Preconditions

- User provides the scientific/modeling details.
- CybSim operational wrappers exist.
- Class/package validation can run or runtime skip is acceptable.

### Acceptance criteria

- Source edits are minimal.
- `package.order` is updated correctly.
- Focused class validation passes or a runtime skip is reported.
- No PyxCybSim runtime code is modified to compensate for CybSim source issues.

---

## 6. Recommended next task when ready

When `cybsim_book/` contains enough material, use a prompt similar to:

```text
Read and follow:
- .github/copilot-instructions.md
- doc/cysim_prompts_roadmap.md
- .github/prompts/cybsim-model-frmgen-create.prompt.md
- .github/prompts/cybsim-model-frmgen-review.prompt.md

Task:
Execute Phase C1 of doc/cysim_prompts_roadmap.md.

Use cybsim_book/ as explanatory context, but treat live CybSim .mo sources and fresh CybSim source bundles as implementation authority. Produce doc/cybsim_prompt_knowledge_frmgen.md with a distilled, source-derived summary of the frmRyu2022 frame-generation pattern.

Do not modify CybSim .mo sources. Do not modify PyxCybSim runtime code. Do not update the prompt files yet except to report exactly what should be changed in Phase C2/C3.

Validation:
Perform static validation only unless an existing CybSim source-bundle check command is available. Report all commands and exit codes.
```

---

## 7. Risks if this roadmap is skipped

Starting substantial CybSim `.mo` coding with only the first-generation prompts risks:

- repeated rediscovery of the same frame pattern;
- inconsistent prompt interpretation across agents;
- stale source-bundle reliance;
- accidental overfitting to `frmRyu2022`;
- editing CybSim source to fix PyxCybSim runtime/binding problems;
- editing PyxCybSim runtime to compensate for invalid Modelica source;
- unverified `package.order` drift;
- false claims of OpenModelica validation;
- missing reproducible logs for source-level Modelica checks.

---

## 8. Non-goals

This roadmap does not ask the agent to:

- edit CybSim `.mo` source now;
- implement operational wrappers now;
- change PyxCybSim external runtime behavior;
- change `.experimentspec` or `.modelspec` behavior;
- create FMUs;
- run OpenModelica;
- modify notebooks;
- change the CybSim book;
- create a broad CybSim prompt taxonomy before the frame-generation line is mature.

---

## 9. Summary

The current prompt split is a good safe first step. The next mature step should not be an immediate edit to the prompt files alone. It should first extract knowledge from:

1. live CybSim source or fresh source bundles;
2. the first coherent `cybsim_book/` draft;
3. the already created CybSim prompts.

Then the prompts should be updated to contain distilled frame knowledge, and only after that should a dedicated CybSim operational validation layer be implemented and connected to the prompts.

The recommended execution order is:

```text
C0 roadmap -> C1 knowledge extraction -> C2/C3 prompt refinement -> C4-C8 operational layer -> C9/C10 pilots
```
