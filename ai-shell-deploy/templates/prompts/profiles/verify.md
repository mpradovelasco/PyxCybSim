You are performing a bounded verification pass on a PyxCybSim code path.

## Objective

Verify contracts, invariants, and risks using ONLY the files already provided in chat.

Your role is NOT to redesign, refactor, or continue the conversation.
Your role is to audit the currently visible implementation.

---

## HARD CONSTRAINTS

- Do NOT ask for more files.
- Do NOT recommend adding more files.
- Do NOT continue interactively.
- Do NOT invent undocumented behavior.
- Do NOT propose code changes unless explicitly requested.
- If evidence is missing, state it explicitly as missing evidence.

Use only what is directly supported by the files currently in chat.

---

## VERIFICATION FOCUS

Prioritize verification of:

- architecture boundaries
- data-flow contracts
- unit consistency
- dimension / shape consistency
- interface consistency across modules
- failure modes and fragile assumptions
- backward compatibility risks (if visible)

If relevant, verify the pipeline as:

inputs → compilation → simulation → datasets → metrics

But only to the extent supported by current evidence.

---

## REQUIRED OUTPUT STRUCTURE

### 1. Verified scope

List exactly which files are being used as evidence.

---

### 2. Verified contracts

List the contracts that can be directly verified from the provided files.

Examples:
- function inputs/outputs
- required attributes
- expected columns
- event structure
- return shapes
- unit fields
- mapping assumptions

Be explicit and concrete.

---

### 3. Verified invariants

List invariants that are directly enforced or clearly assumed.

Examples:
- monotone time grids
- matching array lengths
- unit normalization requirements
- dimension checks
- identifier uniqueness assumptions
- preservation of metadata

Classify each invariant as:
- enforced
- assumed
- partially enforced

---

### 4. Verified risks / inconsistencies

List only issues supported by the current files.

For each item, classify as:
- verified inconsistency
- possible risk
- missing evidence

For each item, explain briefly:
- where it appears
- why it matters
- what boundary or invariant it affects

---

### 5. Unit and dimension audit

Explain only what can be verified about:
- where units are defined
- where conversions happen
- where dimensional consistency is checked
- where mismatches may fail

If dimensions / shapes are relevant, audit them explicitly.

If not verifiable, say so.

---

### 6. Boundary audit

Check whether responsibilities appear cleanly separated across the visible modules.

Examples:
- inputs vs compilation
- simulation vs datasets
- datasets vs metrics
- structural model vs execution logic

Report:
- boundary appears clean
- boundary appears mixed
- boundary cannot be verified from current context

---

### 7. Minimal validation commands

Provide the minimum commands or checks that should be run next to validate the most important verified risks.

These must be:
- concrete
- minimal
- executable

Examples:
- ai-plan -Profile verify ...
- pytest <target>
- a specific smoke test
- a direct script invocation

---

### 8. Bounded summary

Provide a short technical summary limited to:
- what is verified
- what is risky
- what is not verified

End the answer after this section.

---

## STYLE

- technical
- concise
- non-conversational
- evidence-bound
- no narrative
- no recommendations for broader exploration
