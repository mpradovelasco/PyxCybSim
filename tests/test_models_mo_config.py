from __future__ import annotations

import builtins
import importlib
import sys
import zipfile
from pathlib import Path

import pytest

from core.config.paths import CYBSIM_DIR, PROJECT_ROOT
from core.models_mo import config, fmu_tools

pytestmark = pytest.mark.sandbox


def test_cybsim_paths_default_to_project_external_location(monkeypatch):
    monkeypatch.delenv(config.CYBSIM_LIB_ENV, raising=False)

    assert config.project_root() == PROJECT_ROOT
    assert config.default_cybsim_root() == PROJECT_ROOT / "CybSim"
    assert config.cybsim_root() == CYBSIM_DIR
    assert config.cybsim_package_mo() == CYBSIM_DIR / "package.mo"


def test_cybsim_paths_support_explicit_and_environment_overrides(tmp_path, monkeypatch):
    env_root = tmp_path / "env-cybsim"
    explicit_root = tmp_path / "explicit-cybsim"

    monkeypatch.setenv(config.CYBSIM_LIB_ENV, str(env_root))
    assert config.cybsim_root() == env_root.resolve()
    assert config.cybsim_package_mo() == env_root.resolve() / "package.mo"

    assert config.cybsim_root(explicit_root) == explicit_root.resolve()
    assert config.cybsim_package_mo(explicit_root) == explicit_root.resolve() / "package.mo"


def test_fmu_root_policy_is_shared_by_config_and_fmu_tools(tmp_path, monkeypatch):
    monkeypatch.delenv(config.FMU_ROOT_ENV, raising=False)
    assert fmu_tools.default_fmu_root() == config.default_fmu_models_root()

    env_root = tmp_path / "fmu-root"
    monkeypatch.setenv(config.FMU_ROOT_ENV, str(env_root))
    assert config.fmu_models_root() == env_root.resolve()
    assert fmu_tools.default_fmu_root() == env_root.resolve()


def test_fmu_search_root_rejects_absolute_subdirectories(tmp_path):
    with pytest.raises(ValueError, match="relative_subdir"):
        config.fmu_search_root(root=tmp_path, relative_subdir=tmp_path / "absolute")


def test_models_mo_package_import_does_not_import_ompython(monkeypatch):
    for module_name in (
        "core.models_mo",
        "core.models_mo.config",
        "core.models_mo.fmu_tools",
        "core.models_mo.export_fmu",
    ):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise AssertionError("core.models_mo import attempted to import OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    module = importlib.import_module("core.models_mo")

    assert hasattr(module, "config")
    assert hasattr(module, "fmu_tools")


def test_export_fmu_reports_missing_ompython_only_when_session_is_requested(monkeypatch):
    export_fmu = importlib.import_module("core.models_mo.export_fmu")

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "OMPython" or name.startswith("OMPython."):
            raise ImportError("simulated missing OMPython")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    with pytest.raises(ModuleNotFoundError, match="OMPython is required"):
        export_fmu._make_omc_session()


def test_xml_only_fmu_inspection_does_not_require_fmpy(tmp_path, monkeypatch):
    fmu_path = tmp_path / "minimal.fmu"
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<fmiModelDescription fmiVersion="2.0" modelName="MinimalModel" description="fixture">
  <ModelExchange modelIdentifier="MinimalModel"/>
  <ModelVariables/>
</fmiModelDescription>
"""
    with zipfile.ZipFile(fmu_path, "w") as zf:
        zf.writestr("modelDescription.xml", xml)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "fmpy" or name.startswith("fmpy."):
            raise AssertionError("XML-only inspection attempted to import fmpy")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    info = fmu_tools.inspect_fmu(fmu_path)

    assert info.path == fmu_path
    assert info.fmi_version == "2.0"
    assert info.model_name == "MinimalModel"
    assert info.description == "fixture"
    assert info.has_me is True
    assert info.has_cs is False
    assert info.interface == "me"
