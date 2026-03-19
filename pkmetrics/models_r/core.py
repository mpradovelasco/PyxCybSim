
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any
import warnings


class RIntegrationError(Exception):
    pass


class RPy2UnavailableError(RIntegrationError):
    pass


class RPackageNotInstalledError(RIntegrationError):
    pass


class RPackageInstallationError(RIntegrationError):
    pass


class RFunctionExecutionError(RIntegrationError):
    pass


@dataclass(slots=True)
class RSession:
    ro: Any = field(init=False, repr=False)
    pandas2ri: Any = field(init=False, repr=False)
    importr: Any = field(init=False, repr=False)
    rpackages: Any = field(init=False, repr=False)
    StrVector: Any = field(init=False, repr=False)
    base: Any = field(init=False, repr=False)
    utils: Any = field(init=False, repr=False)

    def __post_init__(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                import rpy2.robjects as ro
                from rpy2.robjects import pandas2ri
                from rpy2.robjects.packages import importr
                import rpy2.robjects.packages as rpackages
                from rpy2.robjects.vectors import StrVector
                from rpy2.robjects.conversion import localconverter
            except Exception as exc:
                raise RPy2UnavailableError("rpy2 is required to use models_r.") from exc
        self.ro = ro
        self.pandas2ri = pandas2ri
        self.importr = importr
        self.rpackages = rpackages
        self.StrVector = StrVector
        self._localconverter = localconverter
        self.base = importr("base")
        self.utils = importr("utils")

    def lib_paths(self) -> list[str]:
        return [str(x) for x in self.ro.r(".libPaths()")]

    def py2rpy(self, obj: Any) -> Any:
        with self._localconverter(self.ro.default_converter + self.pandas2ri.converter):
            return self.ro.conversion.py2rpy(obj)

    def rpy2py(self, obj: Any) -> Any:
        with self._localconverter(self.ro.default_converter + self.pandas2ri.converter):
            return self.ro.conversion.rpy2py(obj)

    def formula(self, text: str) -> Any:
        return self.ro.Formula(text)

    @contextmanager
    def temporary_options(self, **options: Any):
        if not options:
            yield None
            return
        old = {}
        for key, value in options.items():
            try:
                old[key] = self.base.getOption(key)
            except Exception:
                old[key] = None
            self.base.options(**{key: value})
        try:
            yield None
        finally:
            restore = {k: v for k, v in old.items() if v is not None}
            if restore:
                self.base.options(**restore)


@dataclass(slots=True)
class RPackage:
    session: RSession
    name: str
    auto_install: bool = False
    repos: str = "https://cloud.r-project.org"
    _namespace: Any = field(default=None, init=False, repr=False)

    def is_installed(self) -> bool:
        return bool(self.session.rpackages.isinstalled(self.name))

    def ensure_installed(self) -> None:
        if self.is_installed():
            return
        if not self.auto_install:
            raise RPackageNotInstalledError(
                f"R package '{self.name}' is not installed. R library paths: {self.session.lib_paths()}"
            )
        try:
            self.session.utils.install_packages(self.session.StrVector([self.name]), repos=self.repos)
        except Exception as exc:
            raise RPackageInstallationError(f"Failed installing R package '{self.name}'.") from exc
        if not self.is_installed():
            raise RPackageInstallationError(f"R package '{self.name}' still unavailable after installation.")

    @property
    def namespace(self) -> Any:
        if self._namespace is None:
            self.ensure_installed()
            try:
                self._namespace = self.session.importr(self.name)
            except Exception as exc:
                raise RPackageNotInstalledError(
                    f"Could not import R package '{self.name}'. R library paths: {self.session.lib_paths()}"
                ) from exc
        return self._namespace

    def call(self, func_name: str, *args: Any, **kwargs: Any) -> Any:
        try:
            func = getattr(self.namespace, func_name)
        except Exception as exc:
            raise RFunctionExecutionError(f"R package '{self.name}' has no function '{func_name}'.") from exc
        try:
            return func(*args, **kwargs)
        except Exception as exc:
            raise RFunctionExecutionError(f"Error executing '{self.name}::{func_name}'.") from exc
