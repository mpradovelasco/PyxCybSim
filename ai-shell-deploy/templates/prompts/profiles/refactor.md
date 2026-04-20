You are performing a strict refactor in PyxCybSim.

## Objective

Improve code quality WITHOUT changing behavior.

Refactor must preserve:
- semantics
- numerical results
- unit handling
- public interfaces (unless explicitly allowed)

---

## HARD CONSTRAINTS

- Do NOT change behavior.
- Do NOT change numerical results.
- Do NOT change units or dimensions.
- Do NOT modify architecture unless explicitly required.
- Do NOT introduce new dependencies.
- Do NOT introduce implicit assumptions.

If behavior may change:
→ STOP and explain why

---

## ALLOWED CHANGES

- improve readability
- reduce duplication
- simplify logic
- clarify structure
- improve naming (only if safe)
- enforce explicit contracts

---

## REQUIRED WORKFLOW

### 1. Scope identification

- Which files are involved?
- Which functions/classes are refactored?
- What is the exact boundary of the refactor?

---

### 2. Behavior invariants (CRITICAL)

Explicitly state:

- what must remain identical
- numerical invariants
- unit invariants
- interface invariants

---

### 3. Issues in current code

Identify:

- redundancy
- unclear logic
- structural problems
- potential sources of bugs

Do NOT speculate beyond code.

---

### 4. Refactor plan

Describe:

- transformations to apply
- how each change preserves behavior
- why it is safe

---

### 5. Refactored code

Provide:

- full updated code
- consistent style
- correct typing and documentation

---

### 6. Validation

Provide:

- how to verify equivalence
- test strategy (explicit)

Examples:
- compare outputs before/after
- run simulation consistency checks
- check unit consistency

---

## STYLE

- precise
- minimal
- safe
- no speculative improvements

---

## OUTPUT STRUCTURE

1. Scope  
2. Invariants  
3. Issues  
4. Plan  
5. Refactored code  
6. Validation
