"""Focused tests for the licence-audit tool.

These tests exercise the pure parsing and set-resolution logic against
fixtures. They never read the live environment, so the result does not change
when the Conda environment does.
"""

from __future__ import annotations

import pytest

from tools.agent import license_audit as tool


pytestmark = pytest.mark.sandbox


# --------------------------------------------------------------------------
# Name normalization
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("PySide6", "pyside6"),
        ("rpy2-rinterface", "rpy2-rinterface"),
        ("rpy2_rinterface", "rpy2-rinterface"),
        ("rpy2.rinterface", "rpy2-rinterface"),
        ("typing_extensions", "typing-extensions"),
        ("  OMPython  ", "ompython"),
    ],
)
def test_canonical_name_normalizes_separators_and_case(raw: str, expected: str) -> None:
    assert tool.canonical_name(raw) == expected


# --------------------------------------------------------------------------
# Dependency-set declaration parsing
# --------------------------------------------------------------------------


def test_dependency_sets_include_base_and_every_optional_extra() -> None:
    data = {
        "project": {
            "dependencies": ["numpy", "pandas"],
            "optional-dependencies": {
                "gui": ["PySide6>=6.6"],
                "r": ["rpy2"],
                "fmi": ["fmpy>=0.3", "pyfmi"],
            },
        }
    }

    sets = tool.dependency_sets_from_pyproject(data)

    assert sets["base"] == ("numpy", "pandas")
    assert sets["gui"] == ("PySide6>=6.6",)
    assert sets["r"] == ("rpy2",)
    assert sets["fmi"] == ("fmpy>=0.3", "pyfmi")


def test_dependency_sets_without_extras_still_yields_base() -> None:
    sets = tool.dependency_sets_from_pyproject({"project": {"dependencies": ["numpy"]}})

    assert sets == {"base": ("numpy",)}


def test_dependency_sets_rejects_pyproject_without_project_table() -> None:
    with pytest.raises(tool.AgentToolError):
        tool.dependency_sets_from_pyproject({"build-system": {}})


# --------------------------------------------------------------------------
# Transitive closure resolution
# --------------------------------------------------------------------------


REQUIRES_FIXTURE: dict[str, tuple[str, ...]] = {
    "app": ("lib-a", "lib-b>=2.0"),
    "lib-a": ("shared",),
    "lib-b": ("shared", "windows-only; sys_platform == 'win32'"),
    "shared": (),
    "windows-only": (),
    "extras-host": (
        "always-there",
        "only-with-plot; extra == 'plot'",
        "only-with-db; extra == 'db'",
    ),
    "always-there": (),
    "only-with-plot": (),
    "only-with-db": (),
    "cycle-a": ("cycle-b",),
    "cycle-b": ("cycle-a",),
}

WIN_ENV = {"sys_platform": "win32", "python_version": "3.12", "os_name": "nt"}
LINUX_ENV = {"sys_platform": "linux", "python_version": "3.12", "os_name": "posix"}


def test_closure_walks_transitive_requirements_and_deduplicates() -> None:
    members = tool.resolve_closure(["app"], REQUIRES_FIXTURE, environment=LINUX_ENV)

    assert members == ("app", "lib-a", "lib-b", "shared")


def test_closure_result_is_sorted_and_deterministic() -> None:
    first = tool.resolve_closure(["app"], REQUIRES_FIXTURE, environment=LINUX_ENV)
    second = tool.resolve_closure(["app"], REQUIRES_FIXTURE, environment=LINUX_ENV)

    assert first == second
    assert list(first) == sorted(first)


def test_closure_evaluates_platform_markers() -> None:
    on_windows = tool.resolve_closure(["lib-b"], REQUIRES_FIXTURE, environment=WIN_ENV)
    on_linux = tool.resolve_closure(["lib-b"], REQUIRES_FIXTURE, environment=LINUX_ENV)

    assert "windows-only" in on_windows
    assert "windows-only" not in on_linux


def test_closure_follows_extra_markers_only_when_the_extra_is_requested() -> None:
    plain = tool.resolve_closure(["extras-host"], REQUIRES_FIXTURE, environment=LINUX_ENV)
    with_plot = tool.resolve_closure(
        ["extras-host[plot]"], REQUIRES_FIXTURE, environment=LINUX_ENV
    )
    with_both = tool.resolve_closure(
        ["extras-host[plot,db]"], REQUIRES_FIXTURE, environment=LINUX_ENV
    )

    assert plain == ("always-there", "extras-host")
    assert "only-with-plot" in with_plot
    assert "only-with-db" not in with_plot
    assert {"only-with-plot", "only-with-db"} <= set(with_both)


def test_closure_terminates_on_dependency_cycles() -> None:
    assert tool.resolve_closure(["cycle-a"], REQUIRES_FIXTURE, environment=LINUX_ENV) == (
        "cycle-a",
        "cycle-b",
    )


def test_closure_includes_unknown_roots_so_missing_components_are_reported() -> None:
    members = tool.resolve_closure(["not-installed"], REQUIRES_FIXTURE, environment=LINUX_ENV)

    assert members == ("not-installed",)


def test_closure_normalizes_root_names_before_lookup() -> None:
    members = tool.resolve_closure(["Lib_A"], REQUIRES_FIXTURE, environment=LINUX_ENV)

    assert members == ("lib-a", "shared")


# --------------------------------------------------------------------------
# Licence classification
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("MIT", "PERMISSIVE"),
        ("BSD-3-Clause", "PERMISSIVE"),
        ("Standard 2-clause BSD", "PERMISSIVE"),
        ("Apache-2.0", "PERMISSIVE"),
        ("MIT-0", "PERMISSIVE"),
        ("Unlicense", "PUBLIC_DOMAIN"),
        ("MPL-2.0", "FILE_COPYLEFT"),
        ("MPL-2.0 AND MIT", "FILE_COPYLEFT"),
        ("LGPL", "WEAK_COPYLEFT"),
        ("LGPL-3.0-only", "WEAK_COPYLEFT"),
        ("GPL-2.0-or-later", "STRONG_COPYLEFT"),
        ("GPLv2+", "STRONG_COPYLEFT"),
        ("AGPL-3.0", "NETWORK_COPYLEFT"),
        ("", "UNRESOLVED"),
        ("   ", "UNRESOLVED"),
        ("Proprietary Evaluation Terms", "OTHER_REVIEW"),
    ],
)
def test_classify_license_maps_identifiers_to_verdicts(text: str, expected: str) -> None:
    assert tool.classify_license(text) == expected


def test_lesser_gpl_is_not_misread_as_strong_copyleft() -> None:
    """`lgpl` contains `gpl`; specificity ordering must prevent a false STRONG."""

    assert tool.classify_license("LGPL-3.0-only") == "WEAK_COPYLEFT"
    assert tool.classify_license("GNU Lesser General Public License v3") == "WEAK_COPYLEFT"
    assert tool.classify_license("AGPL-3.0-or-later") == "NETWORK_COPYLEFT"


# --- Regression: licence *bodies* in the License field -------------------
#
# Several installed distributions put the whole licence text in `License`.
# Unanchored substring matching misclassifies those: "exemplary" in the BSD
# text contains "mpl", and "permitted" contains "mit". These cases were found
# by running the tool against the live environment.

BSD_BODY = """BSD 3-Clause License

Copyright (c) 2022, Jupyter
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:
THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY ARE DISCLAIMED. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
EXEMPLARY, OR CONSEQUENTIAL DAMAGES.
"""

APACHE_BODY = """Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION
"""

OSMC_BODY = """This project is part of OpenModelica.

 THIS PROGRAM IS PROVIDED UNDER THE TERMS OF THE BSD NEW LICENSE OR THE
 GPL VERSION 3 LICENSE OR THE OSMC PUBLIC LICENSE (OSMC-PL) VERSION 1.2.
"""


def test_full_bsd_body_is_permissive_not_file_copyleft() -> None:
    """`EXEMPLARY` contains `mpl`; a word-boundary match must not fire on it."""

    assert tool.classify_license(BSD_BODY) == "PERMISSIVE"


def test_full_apache_body_is_permissive() -> None:
    assert tool.classify_license(APACHE_BODY) == "PERMISSIVE"


def test_permitted_does_not_match_the_mit_token() -> None:
    assert tool.classify_license("Redistribution is permitted under stated conditions") != (
        "PERMISSIVE"
    )


def test_exemplary_does_not_match_the_mpl_token() -> None:
    assert tool.classify_license("exemplary or consequential damages") != "FILE_COPYLEFT"


def test_multi_option_body_classifies_on_its_leading_identifier() -> None:
    """OMPython offers BSD/GPLv3/OSMC-PL; the heading is what the report shows."""

    verdict = tool.classify_license(OSMC_BODY)

    assert verdict in {"PERMISSIVE", "STRONG_COPYLEFT", "OTHER_REVIEW"}
    assert verdict != "UNRESOLVED"


def test_version_suffixed_acronyms_still_match() -> None:
    """Leading-boundary matching must still catch `GPLv2+` and `LGPLv3`."""

    assert tool.classify_license("GPLv2+") == "STRONG_COPYLEFT"
    assert tool.classify_license("LGPLv3") == "WEAK_COPYLEFT"
    assert tool.classify_license("AGPLv3") == "NETWORK_COPYLEFT"


# --- Regression: compound expressions ------------------------------------


def test_compound_and_expression_resolves_to_its_most_restrictive_term() -> None:
    """numpy declares `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0`.

    Taking whichever pattern matched first reported this as PUBLIC_DOMAIN,
    which understates the obligations. The worst term must win.
    """

    verdict = tool.classify_license("BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0")

    assert verdict == "PERMISSIVE"


def test_compound_expression_with_copyleft_term_is_reported_as_copyleft() -> None:
    assert tool.classify_license("MPL-2.0 AND (Apache-2.0 OR MIT)") == "FILE_COPYLEFT"
    assert tool.classify_license("MIT AND GPL-3.0-only") == "STRONG_COPYLEFT"


def test_public_domain_ranks_below_permissive_in_restrictiveness() -> None:
    assert tool.VERDICT_ORDER.index("PUBLIC_DOMAIN") < tool.VERDICT_ORDER.index("PERMISSIVE")


# --- Regression: unidentifying body must not outrank a classifier ---------

BSD_BODY_WITHOUT_THE_WORD_BSD = """Copyright (c) 2001-2002 Enthought, Inc.
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met.
"""


def test_unidentifying_license_body_falls_through_to_the_classifier() -> None:
    """SciPy-style: the body never names the licence, the classifier does."""

    verdict, source, _ = tool.select_license_evidence(
        license_field=BSD_BODY_WITHOUT_THE_WORD_BSD,
        classifiers=("License :: OSI Approved :: BSD License",),
    )

    assert (verdict, source) == ("PERMISSIVE", "classifier")


def test_unidentifying_body_falls_through_to_conda_meta_when_no_classifier() -> None:
    verdict, source, _ = tool.select_license_evidence(
        license_field=BSD_BODY_WITHOUT_THE_WORD_BSD,
        conda_license="BSD-3-Clause",
    )

    assert (verdict, source) == ("PERMISSIVE", "conda-meta")


def test_inconclusive_body_is_still_reported_when_nothing_better_exists() -> None:
    verdict, source, _ = tool.select_license_evidence(
        license_field=BSD_BODY_WITHOUT_THE_WORD_BSD,
    )

    assert (verdict, source) == ("OTHER_REVIEW", "license-field")


def test_a_conclusive_field_still_outranks_a_classifier() -> None:
    verdict, source, _ = tool.select_license_evidence(
        license_field="LGPL",
        classifiers=("License :: OSI Approved :: MIT License",),
    )

    assert (verdict, source) == ("WEAK_COPYLEFT", "license-field")


# --------------------------------------------------------------------------
# Evidence precedence
# --------------------------------------------------------------------------


def test_license_expression_wins_over_every_weaker_source() -> None:
    verdict, source, _ = tool.select_license_evidence(
        license_expression="GPL-2.0-or-later",
        license_field="MIT",
        classifiers=("License :: OSI Approved :: MIT License",),
        conda_license="BSD-3-Clause",
    )

    assert (verdict, source) == ("STRONG_COPYLEFT", "license-expression")


def test_license_field_is_used_when_no_expression_is_declared() -> None:
    verdict, source, _ = tool.select_license_evidence(
        license_field="LGPL",
        conda_license="MIT",
    )

    assert (verdict, source) == ("WEAK_COPYLEFT", "license-field")


def test_classifiers_are_used_when_field_and_expression_are_empty() -> None:
    verdict, source, _ = tool.select_license_evidence(
        classifiers=("License :: OSI Approved :: Apache Software License",),
    )

    assert (verdict, source) == ("PERMISSIVE", "classifier")


def test_conda_meta_is_the_last_resort_fallback() -> None:
    """Reproduces the audited PySide6 case: dist-info carries no licence at all."""

    verdict, source, text = tool.select_license_evidence(conda_license="LGPL-3.0-only")

    assert (verdict, source, text) == ("WEAK_COPYLEFT", "conda-meta", "LGPL-3.0-only")


def test_completely_absent_metadata_is_unresolved_not_guessed() -> None:
    verdict, source, text = tool.select_license_evidence()

    assert (verdict, source, text) == ("UNRESOLVED", "none", "")


# --------------------------------------------------------------------------
# Unresolved gating and allow-list
# --------------------------------------------------------------------------


def _record(name: str, verdict: str) -> tool.LicenseRecord:
    return tool.LicenseRecord(name=name, verdict=verdict)


def _set_report(name: str, records: tuple[tool.LicenseRecord, ...]) -> tool.SetReport:
    return tool.SetReport(
        name=name,
        roots=(),
        members=tuple(r.name for r in records),
        records=records,
    )


def test_unresolved_components_block_by_default() -> None:
    reports = (
        _set_report("gui", (_record("PySide6", "UNRESOLVED"),)),
        _set_report("base", (_record("numpy", "PERMISSIVE"),)),
    )

    assert tool.blocking_unresolved(reports) == ("pyside6",)


def test_allow_list_clears_a_named_unresolved_component() -> None:
    reports = (_set_report("gui", (_record("PySide6", "UNRESOLVED"),)),)

    assert tool.blocking_unresolved(reports, allowed=["PySide6"]) == ()


def test_allow_list_matches_on_canonical_name() -> None:
    reports = (_set_report("r", (_record("rpy2_rinterface", "UNRESOLVED"),)),)

    assert tool.blocking_unresolved(reports, allowed=["rpy2-rinterface"]) == ()


def test_allow_list_does_not_clear_a_different_component() -> None:
    reports = (
        _set_report(
            "mixed",
            (_record("PySide6", "UNRESOLVED"), _record("mystery", "UNRESOLVED")),
        ),
    )

    assert tool.blocking_unresolved(reports, allowed=["PySide6"]) == ("mystery",)


def test_copyleft_is_reported_but_does_not_block() -> None:
    """Copyleft is a decision for the author, not a tool failure."""

    reports = (_set_report("r", (_record("rpy2", "STRONG_COPYLEFT"),)),)

    assert tool.blocking_unresolved(reports) == ()


# --------------------------------------------------------------------------
# Set-level aggregation
# --------------------------------------------------------------------------


def test_worst_verdict_reports_the_least_permissive_component() -> None:
    report = _set_report(
        "bridges",
        (
            _record("fmpy", "PERMISSIVE"),
            _record("pyfmi", "WEAK_COPYLEFT"),
            _record("rpy2", "STRONG_COPYLEFT"),
        ),
    )

    assert report.worst_verdict == "STRONG_COPYLEFT"


def test_worst_verdict_of_an_all_permissive_set_is_permissive() -> None:
    report = _set_report("base", (_record("numpy", "PERMISSIVE"),))

    assert report.worst_verdict == "PERMISSIVE"


def test_unresolved_outranks_copyleft_in_worst_verdict() -> None:
    report = _set_report(
        "gui",
        (_record("PySide6", "UNRESOLVED"), _record("shiboken6", "WEAK_COPYLEFT")),
    )

    assert report.worst_verdict == "UNRESOLVED"


# --------------------------------------------------------------------------
# Report rendering
# --------------------------------------------------------------------------


def test_markdown_report_is_deterministic_and_lists_every_component() -> None:
    result = tool.AuditResult(
        sets=(
            _set_report(
                "bridges",
                (
                    tool.LicenseRecord(
                        name="rpy2",
                        version="3.6.4",
                        license_expression="GPL-2.0-or-later",
                        source="license-expression",
                        verdict="STRONG_COPYLEFT",
                    ),
                ),
            ),
        ),
        blocking=(),
    )

    first = tool.render_markdown(result)
    second = tool.render_markdown(result)

    assert first == second
    assert "rpy2" in first
    assert "GPL-2.0-or-later" in first
    assert "STRONG_COPYLEFT" in first
    assert "not legal advice" in first


def test_markdown_report_calls_out_unresolved_components() -> None:
    result = tool.AuditResult(sets=(), blocking=("pyside6",))

    rendered = tool.render_markdown(result)

    assert "Unresolved licences" in rendered
    assert "pyside6" in rendered
