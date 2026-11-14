"""Reviewed L2 projection recipe. Authoring authority remains .github.

Hashes cover UTF-8 source after CRLF -> LF normalization. Each selected section
is retained in full, in source order. Omitted sections are developer operations
(editing, validation execution, tool setup and reporting), not runtime policy.
Changing a source hash/section selection requires review and regeneration.
"""
from __future__ import annotations

VERSION = "l5-1"
# Reviewed baseline of the authoring sources. Per-source hashes identify the
# exact normalized text used by the projection.
SOURCE_REVISION = "31af5560b987f74aba4cde91bc50bfbb36088577"
# label: (authoring path, normalized source SHA256, complete section headings)
SOURCES = {
    "notebook_content": (".github/prompts/notebook-edit.prompt.md", "bd9b934017a3532c0aaa5f0e50da1c0a8ab3fbd92ebdeb419b46331e751e9ef1", (
        "Notebook content policy", "Layer discipline")),
    "notebook_edit": (".github/prompts/notebook-edit.prompt.md", "bd9b934017a3532c0aaa5f0e50da1c0a8ab3fbd92ebdeb419b46331e751e9ef1", (
        "Editing policy",)),
    "project_contract": (".github/copilot-instructions.md", "320e4ccc89ba4922aa72d0fd21452879badb4da2528216ab96fda86b790ff7e1", (
        "Project style", "Python guidelines", "Scientific/modeling guidelines",
        "PyxCybSim architectural layer policy", "Declarative specification policy",
        "Project-specific safeguards", "LTI-template conventions")),
    "module_create_python": (".github/prompts/module-create-python.prompt.md", "66f274281ac440102219c15dba8543e33532e97251d73fcabaa59b93be026bf5", (
        "Scope", "PyxCybSim architectural invariants", "Python implementation rules", "Test policy", "Output format")),
    "module_extend_python": (".github/prompts/module-extend-python.prompt.md", "4fcfdc61074b6a87246c9baf56572db25154e5ba73e2d0a13b9e76137bfb3f27", (
        "Extension constraints", "Output format")),
    "module_review_python": (".github/prompts/module-review-python.prompt.md", "efc252b09118596bc14995ef6cfb0889fee2c0dd3d029e9c58bfaa06babc8d8e", (
        "Required process", "PyxCybSim review checklist", "Output format")),
    "create_model_linear": (".github/prompts/create-model-linear-spec.prompt.md", "895cd7c25ca9aa7fb3d7bb87ac8bec2a2842105bf37cfec2493537c56409f071", (
        "Purpose", "Target family", "Primary implementation layer", "Declarative LINEAR v0.1 requirements",
        "Units", "Parameters", "States and inputs", "Matrix entries", "Observables", "Out of scope for this prompt")),
    "create_model_hybrid": (".github/prompts/create-model-nonlinear-hybrid-spec.prompt.md", "a199194bd984be9e2943417e75cbf678d9f0232f9abef986c22ab67aed8555ad", (
        "Purpose", "Target family", "Primary implementation layer", "Declarative NONLINEAR v0.1 requirements",
        "Units", "Parameters", "States and inputs", "Auxiliary expressions", "Nonlinear RHS", "Observables",
        "State constraints", "Explicit hybrid decomposition", "Expression grammar", "Symbol resolution", "Out of scope for this prompt")),
    "create_experiment": (".github/prompts/create-experiment-spec.prompt.md", "324940ba75ba9afb6ae5d9ee7aa45cab7dcfc20d1baee1eb59e900e92bc61669", (
        "Purpose", "Target layer", "Scope boundaries", "Core syntax", "MODEL", "UNITS, TIME, INITIAL, INPUT_OPTIONS",
        "REGIMENS", "STUDY", "EXECUTION", "OUTPUTS and DATASETS", "METRICS", "POPULATION and COVARIATES",
        "DYNAMIC_INPUT and DYNAMIC_STATE_JUMPS")),
    "create_experiment_baseline": (".github/prompts/create-experiment-spec-baseline-from-module.prompt.md", "cd46f2ceb22d5ef0d9931fd31d1f51f6ca212724b9649341f6f60d0a245ab249", (
        "Purpose", "Required inputs", "Baseline scope")),
}

# Explicit family selection avoids mixing competing LINEAR/NONLINEAR recipes.
# An absent model family is an error, not a guess from source text or filenames.
FAMILIES = {
    "question": (),
    "notebook": ("notebook_content",),
    "python": ("module_review_python",),
    "modelspec_linear": ("create_model_linear",),
    "modelspec_nonlinear": ("create_model_hybrid",),
    "experimentspec": ("create_experiment", "flow_study"),
    "experimentspec_baseline": ("create_experiment", "create_experiment_baseline", "flow_study"),
}

# Flow bodies have no section headings around their useful rules. These exact
# delimiters retain the full scientific scope paragraph, omitting notebook
# mutation recipes, operational references and validation commands.
FLOW_SOURCES = {
    "flow_study": (".github/prompts/flow-study.prompt.md", "ced1d6e9876b00f14a32669ece0cb1bc0b013d91b17937e71ef05a4edd53e45c", "Scope:\n", "\nWhen extending incrementally:"),
    "flow_sweeps": (".github/prompts/flow-sweeps.prompt.md", "fdc566aa67757f095b44e50656f0df87e6704786cce84bc54c00f21c53003239", "Scope:\n", "\nWhen extending incrementally:"),
    "flow_datasets": (".github/prompts/flow-datasets.prompt.md", "1f4c30687345df4f757e421bfcbffc27ac1681771bb27d44b4a327f6eedda701", "Scope:\n", "\nWhen extending incrementally:"),
    "overlay_results": (".github/prompts/overlay-results.prompt.md", "e2fae7fa641cf8c3b2c61a3b6218af6a2a829f12ea449897292abd77c575785b", "Overlay rules:\n", "\nWhen applied:"),
    "flow_sim_lti": (".github/prompts/flow-sim-lti.prompt.md", "f781511b04916ecad480a2a748e5b08f6aeedf444795ba963fed076a1df580eb", "Scope:\n", "\nWhen extending an artifact incrementally:"),
}
FAMILIES.update(study=("flow_study",), sweeps=("flow_sweeps",),
                dataset=("flow_datasets", "overlay_results"), simulation_lti=("flow_sim_lti",))
