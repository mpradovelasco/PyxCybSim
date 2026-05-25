Date: 2026-05-25
Area: debug + metrics
Topic: debug-moments-ev-worktree-editable

Objective:
Fix Cell G (Cell 7) of experiments/VdStudy/Vdis_BjornssonFull.ipynb — all EV routes
(sl, q1w, q4w) were failing 100% in the internal NCA moments block with
`TypeError: unexpected keyword argument 'Vss_ref'` due to a stale editable install.

State:
- Done:
  - Diagnosed root cause: editable install `om_env` pointed to the MAIN repo
    (`…/PyxCybSim/core/metrics/moments.py`), which lacked `Vss_ref`, `vss_anchor_mode`,
    and `fallback_to_vss` (old API). `jupyter nbconvert` kernel resolves `import core`
    via the editable `.pth` file, so the worktree's new moments.py was never loaded.
  - Rewrote Cell G with compact single-string format, correct `VCLz_moments` signature,
    depot kwargs (sl, q1w only), `Vss_ref=<subject_Vss_true>`,
    `vss_anchor_mode='classify'`, `fallback_to_vss=False`, and `_ev_fail` diagnostic print.
  - Ran `pip install -e . --no-deps` from the worktree root to redirect the editable
    install to the worktree's `core/` tree.
  - Verified via `inspect.getfile(VCLz_moments)` that the kernel now imports from the
    worktree (`…/agents-promptfile-task-execution-moments/core/metrics/moments.py`) and
    that `Vss_ref`, `vss_anchor_mode`, `fallback_to_vss` are present.
  - Cleaned up all temporary diagnostic scripts.
- Validated:
  - Canonical run: `run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb
    --clear-first --inplace` → EXIT CODE 0
  - Log: `notes/agent-runs/2026-05-25/nbconvert_experiments_VdStudy_Vdis_BjornssonFull.ipynb_153328.log`
  - IV: 200/200 `status_CL_mom=ok`, 200/200 `status_Vss_mom=ok`
  - SL: 172/200 `status_Vz_mom=ok` (NOT 100% failed)
  - Q1W: 0/200 ok — `status_Vz_mom` 100% failed
  - Q4W: 0/200 ok — `status_Vz_mom` 100% failed
- Pending:
  - Q1W and Q4W 100% failure due to scientific limitation of `vss_anchor_mode='classify'`
    with `fallback_to_vss=False`. Requires user decision on how to handle flip-flop subjects.

Issues:
- Remaining errors:
  - Q1W 200/200, Q4W 200/200, SL 28/200 fail with:
    `Incompatible flip-flop correction: eta_vss_below_compatible_range.`
  - Root cause: these subjects are detected as flip-flop, and their `eta_vss < 0.95`
    (below the `eta_incompatible_tol` compatible threshold). `fallback_to_vss=False`
    prevents recovery, so `ValueError` is raised and `moments_status='failed'`.
  - This is a SCIENTIFIC limitation, NOT a code bug.
- Fragile components:
  - Editable install in `om_env` — if `pip install -e .` is run from the MAIN repo again,
    the worktree kernel will silently revert to the old API. Must verify editable install
    origin before notebook runs in this worktree.
  - `jupyter nbconvert` kernel starts from `experiments/VdStudy/`, not the workspace root.
    `import core` resolution depends entirely on the registered editable `.pth` file.
- Missing information:
  - User decision on Q1W/Q4W 100% failures: accept as scientific limitation, or switch to
    `fallback_to_vss=True` / `vss_anchor_mode='off'` / add `depot_t_abs` for Q4W.

Decisions:
- Do NOT add sys.path hacks, importlib.reload, or sys.modules invalidation to the notebook.
- Do NOT copy moments.py between worktrees.
- Cell G uses `vss_anchor_mode='classify'` and `fallback_to_vss=False` for all EV routes;
  only sl and q1w receive depot kwargs (`depot_t_abs`, `depot_t_lag`).
- CLz must NOT be passed explicitly — CL is estimated from EV AUC.
- Environment fix (pip install -e .) is the canonical resolution for worktree stale-install
  issues; it is NOT a code change.

Files:
- `experiments/VdStudy/Vdis_BjornssonFull.ipynb` — Cell G rewritten (internal NCA moments)
- `core/metrics/moments.py` — NOT modified; new API (`Vss_ref`, etc.) already present
  from commit 43c6b3e
- `core/metrics/__init__.py` — NOT modified; exports `CL_moments`, `VCLz_moments`,
  `Vss_moments`, `moment`, `auc`, `aumc`

Validation:
- Verify editable install points to worktree (run from worktree root):
  `& "C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe" -m pip show pyxcybsim`
  → expect: `Editable project location: …/agents-promptfile-task-execution-moments`
- Verify worktree moments.py is loaded:
  `& "C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe" -c "import inspect; from core.metrics import VCLz_moments; print(inspect.getfile(VCLz_moments))"`
- Full canonical notebook run:
  `& "C:\DESARROLLOYDATOS\Areas\Working\Python\om_env\python.exe" tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace`
- If conda run is available:
  `conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace`

Constraints:
- `conda run` is unavailable in the active agent shell; use direct interpreter path.
- Jupyter nbconvert kernel resolves `import core` via the editable `.pth` file — NOT the
  VS Code kernel or sys.path.
- Any `pip install -e .` from the MAIN repo root will break the worktree import silently.
- `fallback_to_vss=False` is an intentional constraint — do not change without user
  explicit instruction.
- Cell G is in compact single-string format; preserve this format if editing.

Next step:
- Decide on Q1W/Q4W flip-flop handling: run a single diagnostic cell (temp, delete after)
  that prints `eta_vss` values for Q1W and Q4W subjects to understand the distribution,
  then choose between `fallback_to_vss=True`, `vss_anchor_mode='off'`, or accepting the
  scientific limitation.

Notes:
- `VCLz_moments` installed signature (confirmed from worktree, 2026-05-25):
  positional: t_iv, c_iv, t_ev, c_ev, dose_ev
  keyword: tail, tail_fraction, bioavailability, min_terminal_points, r2_min,
    require_monotonic_terminal, eps, flipflop_rtol, CLz, return_info,
    sensitivity_analysis, sensitivity_k, depot_effective_dose, depot_shape, depot_eta,
    depot_t_abs, depot_t_lag, Vss_ref, vss_anchor_mode, eta_bolus_rtol,
    eta_incompatible_tol, enforce_vz_ge_vss, fallback_to_vss
- `vss_anchor_mode='classify'` failure path: `eta_vss < 1 - eta_incompatible_tol (0.95)`
  → `classification='incompatible'` → raises `ValueError: Incompatible flip-flop
  correction: eta_vss_below_compatible_range.`
- For non-flipflop subjects (lambda_ev ≈ lambda_iv within rtol=0.05): Vss_ref and
  vss_anchor_mode have NO effect; Vz = CL_used / lambda_ev directly.
- `df_case` columns include: `ID, route, Vss_true, Vz_true, CL_true, CLz_true, F_val,
  dose_mg, flipflop_diag, ...`
