
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import warnings

class RIntegrationError(Exception):
    """Base exception for R integration errors."""


class RPy2UnavailableError(RIntegrationError):
    """Raised when rpy2 is unavailable."""


class RPackageNotInstalledError(RIntegrationError):
    """Raised when an R package is not installed."""


class RPackageInstallationError(RIntegrationError):
    """Raised when an R package installation fails."""


class RFunctionExecutionError(RIntegrationError):
    """Raised when an R function call fails."""

@dataclass(slots=True)
class RSession:
    """
    Runtime wrapper around an R session accessed through rpy2.

    Parameters
    ----------
    prefer_env_library:
        If True, move the environment R library to the first position in
        `.libPaths()` after initialization.
    isolate_env_library:
        If True, keep only the environment R library in `.libPaths()`.
        This overrides `prefer_env_library`.
    """

    prefer_env_library: bool = True
    isolate_env_library: bool = False

    ro: Any = field(init=False, repr=False)
    pandas2ri: Any = field(init=False, repr=False)
    importr: Any = field(init=False, repr=False)
    rpackages: Any = field(init=False, repr=False)
    StrVector: Any = field(init=False, repr=False)
    base: Any = field(init=False, repr=False)
    utils: Any = field(init=False, repr=False)
    _localconverter: Any = field(init=False, repr=False)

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
                raise RPy2UnavailableError(
                    "rpy2 is required to use pkmetrics.models_r."
                ) from exc

        self.ro = ro
        self.pandas2ri = pandas2ri
        self.importr = importr
        self.rpackages = rpackages
        self.StrVector = StrVector
        self._localconverter = localconverter
        self.base = importr("base")
        self.utils = importr("utils")

        if self.isolate_env_library:
            self.prioritize_env_library(keep_existing=False)
        elif self.prefer_env_library:
            self.prioritize_env_library(keep_existing=True)

    def lib_paths(self) -> list[str]:
        """Return current R library paths."""
        return [str(x).replace("\\", "/") for x in self.ro.r(".libPaths()")]

    def env_library_path(self) -> str:
        """
        Return the library path associated with the active R home.
        """
        return str(self.ro.r('file.path(R.home(), "library")')[0]).replace("\\", "/")

    def set_libpaths(self, paths: list[str]) -> list[str]:
        """
        Set `.libPaths()` in the current R session.

        Parameters
        ----------
        paths:
            Ordered list of R library paths. Earlier paths have higher priority.

        Returns
        -------
        list[str]
            Effective library paths after the update.
        """
        norm_paths = [str(Path(p)).replace("\\", "/") for p in paths]
        quoted = ", ".join(f'"{p}"' for p in norm_paths)
        self.ro.r(f".libPaths(c({quoted}))")
        return self.lib_paths()

    def prioritize_env_library(self, keep_existing: bool = True) -> list[str]:
        """
        Move the environment R library to the first position in `.libPaths()`.

        Parameters
        ----------
        keep_existing:
            If True, preserve the other current library paths after the env path.
            If False, keep only the environment library.

        Returns
        -------
        list[str]
            Effective `.libPaths()` after the update.
        """
        env_lib = self.env_library_path()
        current = self.lib_paths()

        if keep_existing:
            new_paths = [env_lib] + [p for p in current if p != env_lib]
        else:
            new_paths = [env_lib]

        return self.set_libpaths(new_paths)

    def diagnostics(self) -> dict[str, Any]:
        """
        Return basic diagnostics of the active R session.
        """
        return {
            "r_home": str(self.ro.r("R.home()")[0]).replace("\\", "/"),
            "version": str(self.ro.r("R.version.string")[0]),
            "lib_paths": self.lib_paths(),
        }

    def py2rpy(self, obj: Any) -> Any:
        """Convert a Python object to an R object using pandas-aware conversion."""
        with self._localconverter(self.ro.default_converter + self.pandas2ri.converter):
            return self.ro.conversion.py2rpy(obj)

    def rpy2py(self, obj: Any) -> Any:
        """Convert an R object to a Python object using pandas-aware conversion."""
        with self._localconverter(self.ro.default_converter + self.pandas2ri.converter):
            return self.ro.conversion.rpy2py(obj)

    def formula(self, text: str) -> Any:
        """Build an R formula from text."""
        return self.ro.Formula(text)

    @contextmanager
    def temporary_options(self, **options: Any):
        """
        Temporarily set R options in the current session.
        """
        if not options:
            yield None
            return

        old: dict[str, Any] = {}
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
    """
    Handle an R package import/installation lifecycle.
    """

    session: RSession
    name: str
    auto_install: bool = False
    repos: str = "https://cloud.r-project.org"
    _namespace: Any = field(default=None, init=False, repr=False)

    def is_installed(self) -> bool:
        """Return True if the R package is installed."""
        return bool(self.session.rpackages.isinstalled(self.name))

    def ensure_installed(self) -> None:
        """
        Ensure the package is installed, optionally installing it.
        """
        if self.is_installed():
            return

        if not self.auto_install:
            raise RPackageNotInstalledError(
                f"R package '{self.name}' is not installed. "
                f"R library paths: {self.session.lib_paths()}"
            )

        try:
            self.session.utils.install_packages(
                self.session.StrVector([self.name]),
                repos=self.repos,
            )
        except Exception as exc:
            raise RPackageInstallationError(
                f"Failed installing R package '{self.name}'."
            ) from exc

        if not self.is_installed():
            raise RPackageInstallationError(
                f"R package '{self.name}' still unavailable after installation."
            )

    @property
    def namespace(self) -> Any:
        """
        Return the imported R package namespace.
        """
        if self._namespace is None:
            self.ensure_installed()
            try:
                self._namespace = self.session.importr(self.name)
            except Exception as exc:
                raise RPackageNotInstalledError(
                    f"Could not import R package '{self.name}'. "
                    f"R library paths: {self.session.lib_paths()}"
                ) from exc
        return self._namespace

    def call(self, func_name: str, *args: Any, **kwargs: Any) -> Any:
        """
        Call a function from the R package namespace.
        """
        try:
            func = getattr(self.namespace, func_name)
        except Exception as exc:
            raise RFunctionExecutionError(
                f"R package '{self.name}' has no function '{func_name}'."
            ) from exc

        try:
            return func(*args, **kwargs)
        except Exception as exc:
            raise RFunctionExecutionError(
                f"Error executing '{self.name}::{func_name}'."
            ) from exc