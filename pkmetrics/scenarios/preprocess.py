"""
pkmetrics.scenarios.preprocess
==============================

Case-level preprocessors to enrich `Case.meta` before execution.

Currently includes a *dose-event inheritance convention* for hierarchical plans
(cohort -> subject -> therapy -> ...), producing `case.meta["dose_events"]`.

Design goals
------------
- Keep sweep planning (sweeps.py) pure: only overrides/meta.
- Allow dose-events to be provided at different hierarchy levels.
- Allow subject/therapy to apply scaling and simple transformations.
- Remain joblib-friendly: avoid storing non-picklable callables in `Case.meta`
  that would be shipped to workers.

Conventions (meta keys)
-----------------------
The preprocessor looks for these keys in `case.meta` (all optional):

- dose_events_cohort   : list[DoseEvent|UFunctionEvent]
- dose_events_subject  : list[...]
- dose_events_therapy  : list[...]
- dose_events_policy_therapy : "extend"|"replace"  (default: "extend")
- dose_scale_subject   : float (default: 1.0)
- dose_scale_therapy   : float (default: 1.0)
- dose_scale_by_tag_subject : dict[tag->float]
- dose_scale_by_tag_therapy : dict[tag->float]
-
- dose_input_options_cohort  : dict|InputOptions
- dose_input_options_subject : dict|InputOptions
- dose_input_options_therapy : dict|InputOptions
-
Output
------
- case.meta["dose_events"] is created/overwritten with the combined list.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from .sweeps import Case
from .dose_events import (
    DoseEvent,
    DoseLikeEvent,
    EventSelector,
    UFunctionEvent,
    normalize_event,
    scale_events,
)
from .input_options import InputOptions, input_options_from_meta, merge_input_options

_PREPROC_KEY = "_pkmetrics_preprocessed"
_DOSE_FLAG = "dose_inheritance"


def preprocess_cases_inherit_dose_events(
    cases: Sequence[Case],
    *,
    # meta keys (override for alternative conventions)
    key_cohort: str = "dose_events_cohort",
    key_subject: str = "dose_events_subject",
    key_therapy: str = "dose_events_therapy",
    key_policy_therapy: str = "dose_events_policy_therapy",
    key_scale_subject: str = "dose_scale_subject",
    key_scale_therapy: str = "dose_scale_therapy",
    key_scale_by_tag_subject: str = "dose_scale_by_tag_subject",
    key_scale_by_tag_therapy: str = "dose_scale_by_tag_therapy",
    key_input_options_cohort: str = "dose_input_options_cohort",
    key_input_options_subject: str = "dose_input_options_subject",
    key_input_options_therapy: str = "dose_input_options_therapy",
    out_key_input_options: str = "dose_input_options",
    out_key: str = "dose_events",
) -> List[Case]:
    """
    Apply the dose-event inheritance convention and return new `Case` objects.

    Notes
    -----
    - `Case` is frozen, so we return a new list with updated meta dicts.
    - On first application, `out_key` is (re)computed and written.
    - On subsequent applications, if the meta stamp is present, the case is returned unchanged (therefore `out_key` is not overwritten again unless the stamp is removed).
    """
    out: List[Case] = []
    for c in cases:
        m = dict(c.meta or {})
        
        flags = dict(m.get(_PREPROC_KEY, {}) or {})
        if flags.get(_DOSE_FLAG, False):
            out.append(c)
            continue

        cohort_events = list(m.get(key_cohort, []) or [])
        subject_events = list(m.get(key_subject, []) or [])
        therapy_events = list(m.get(key_therapy, []) or [])

        policy = str(m.get(key_policy_therapy, "extend") or "extend").lower().strip()
        if policy not in ("extend", "replace"):
            raise ValueError(f"Unsupported {key_policy_therapy}={policy!r}; expected 'extend'|'replace'.")

        # policy applies only to therapy contribution
        if policy == "replace" and therapy_events:
            base = []  # drop inherited if therapy provides events
        else:
            base = [*cohort_events, *subject_events]

        base = [*base, *therapy_events] if policy == "extend" else (therapy_events if therapy_events else base)

        scale_subject = float(m.get(key_scale_subject, 1.0) or 1.0)
        scale_therapy = float(m.get(key_scale_therapy, 1.0) or 1.0)

        scale_by_tag_subject = dict(m.get(key_scale_by_tag_subject, {}) or {})
        scale_by_tag_therapy = dict(m.get(key_scale_by_tag_therapy, {}) or {})

        # Merge tag scales (therapy overrides subject on conflicts)

        # InputOptions inheritance (cohort < subject < therapy)
        opt_cohort = input_options_from_meta(m.get(key_input_options_cohort, None))
        opt_subject = input_options_from_meta(m.get(key_input_options_subject, None))
        opt_therapy = input_options_from_meta(m.get(key_input_options_therapy, None))
        input_opts = merge_input_options(opt_cohort, opt_subject, opt_therapy)
        m[out_key_input_options] = input_opts  # picklable; shared per case

        scale_by_tag: Dict[str, float] = {str(k): float(v) for k, v in scale_by_tag_subject.items()}
        scale_by_tag.update({str(k): float(v) for k, v in scale_by_tag_therapy.items()})

        events_final: List[DoseLikeEvent] = []
        # Apply scaling only to classic DoseEvent (bolus/infusion). UFunctionEvent is left as-is.
        dose_only = [e for e in base if isinstance(e, DoseEvent)]
        # Validate non-DoseEvent entries (e.g., UFunctionEvent) but keep them unchanged.
        other = [normalize_event(e) for e in base if not isinstance(e, DoseEvent)]

        overall = scale_subject * scale_therapy
        dose_only = scale_events(dose_only, factor=overall)

        # Per-tag scaling (applied after overall; multiplicative)
        for tg, fac in scale_by_tag.items():
            if fac == 1.0:
                continue
            dose_only = scale_events(dose_only, factor=fac, selector=EventSelector(tag=tg))

        events_final = [*dose_only, *other]
        events_final.sort(key=lambda e: float(getattr(e, "time", 0.0)))
        m[out_key] = events_final
        # mark preprocessed (idempotence)
        flags[_DOSE_FLAG] = True
        m[_PREPROC_KEY] = flags

        out.append(Case(overrides=dict(c.overrides), meta=m))
    return out
