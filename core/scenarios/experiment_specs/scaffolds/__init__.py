"""Generated scaffolds derived from `.experimentspec` sources.

`runner` writes a Python runner (internal, didactic, or external scaffold),
`real_driver` writes a user-owned real-runtime driver for an external spec, and
`notebook` writes an editable tutorial notebook from a runner. Each is the
single implementation behind both the developer CLIs in `scripts/` and the
Workbench. Generation never executes, lowers, or exports an experiment.

The submodules are imported explicitly (for example
``from core.scenarios.experiment_specs.scaffolds.runner import ...``); this
package re-exports nothing so importing one generator does not load the others.
"""
