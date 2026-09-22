"""Thin, mockable OpenModelica/OMPython control helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Sequence

from .config import cybsim_package_mo, fmu_output_root


DiagnosticSeverity = Literal["info", "warning", "error"]


@dataclass(frozen=True)
class OMDiagnostic:
    """Structured diagnostic emitted while controlling OpenModelica."""

    message: str
    severity: DiagnosticSeverity = "error"
    expression: str | None = None
    exception_type: str | None = None
    exception_message: str | None = None


@dataclass(frozen=True)
class OMCommandResult:
    """Result of one controlled OpenModelica expression or composite command."""

    expression: str
    raw_response: Any = None
    success: bool | None = None
    parsed_value: Any = None
    diagnostics: tuple[OMDiagnostic, ...] = ()

    @property
    def ok(self) -> bool:
        return self.success is not False and not any(d.severity == "error" for d in self.diagnostics)


@dataclass(frozen=True)
class OMSessionConfig:
    """Configuration for a controlled OpenModelica session."""

    cybsim_package: Path = field(default_factory=cybsim_package_mo)
    fmu_output_dir: Path = field(default_factory=fmu_output_root)
    load_msl: bool = True


@dataclass(frozen=True)
class OMModelRef:
    """Reference to a Modelica class name without scientific interpretation."""

    name: str

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Modelica model/class name must be non-empty.")


@dataclass(frozen=True)
class OMFMUExportRequest:
    """Request to export one Modelica class to an FMU."""

    model: str
    out_dir: Path = field(default_factory=fmu_output_root)
    fmu_type: Literal["me", "cs", "me_cs"] = "me"
    version: str = "2.0"
    suffix: str | None = None
    clean: bool = False
    require_output_exists: bool = True
    #: OpenModelica command-line options applied via `setCommandLineOptions`
    #: immediately before `buildModelFMU`, in order. Empty by default, so the
    #: compiler's own defaults are used and behavior is unchanged unless a
    #: caller asks for something specific.
    #:
    #: This exists because some models need a compiler option to generate valid
    #: C. It is deliberately generic: no option is hardcoded here, and the
    #: options actually applied are reported back in the result so they can be
    #: recorded as provenance alongside the artifact.
    compiler_options: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.fmu_type not in {"me", "cs", "me_cs"}:
            raise ValueError("fmu_type must be 'me', 'cs', or 'me_cs'")
        OMModelRef(self.model)
        object.__setattr__(
            self, "compiler_options", tuple(str(o).strip() for o in self.compiler_options if str(o).strip())
        )
        for option in self.compiler_options:
            if '"' in option:
                raise ValueError(f"compiler option must not contain a quote: {option!r}")


@dataclass(frozen=True)
class OMFMUExportResult:
    """Structured outcome of a controlled FMU export request."""

    request: OMFMUExportRequest
    command: str
    expected_path: Path
    returned_path: Path | None
    produced_path: Path | None
    command_result: OMCommandResult
    diagnostics: tuple[OMDiagnostic, ...] = ()
    #: Compiler options actually accepted by `setCommandLineOptions`, in the
    #: order applied. Reported so the artifact's provenance can state the exact
    #: toolchain configuration it was built under.
    applied_compiler_options: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return self.command_result.ok and not any(d.severity == "error" for d in self.diagnostics)


def norm_om_path(path: str | Path) -> str:
    """Normalize paths for OpenModelica scripting expressions."""
    return str(path).replace("\\", "/")


def quote_om_string(value: str | Path) -> str:
    """Quote a string for simple OpenModelica scripting expressions."""
    text = norm_om_path(value)
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def create_ompython_session() -> Any:
    """Create a real OMPython session lazily."""
    try:
        from OMPython import OMCSessionZMQ
    except Exception as exc:
        raise ModuleNotFoundError(
            "OMPython is required for OpenModelica operations. "
            "Install OMPython in om_env and configure OpenModelica before "
            "requesting a real OpenModelica session."
        ) from exc
    return OMCSessionZMQ()


class OMSessionController:
    """Small controller around an injected OMPython-like session object."""

    def __init__(self, session: Any, config: OMSessionConfig | None = None):
        self.session = session
        self.config = config or OMSessionConfig()

    @classmethod
    def create_real(cls, config: OMSessionConfig | None = None) -> "OMSessionController":
        """Create a controller backed by a real OMPython session."""
        return cls(create_ompython_session(), config=config)

    def close(self) -> None:
        """Release the underlying session if it exposes a close-like method."""
        for method_name in ("close", "quit"):
            method = getattr(self.session, method_name, None)
            if callable(method):
                method()
                return

    def send(
        self,
        expression: str,
        *,
        parsed: bool = True,
        false_is_error: bool = True,
    ) -> OMCommandResult:
        """Send one expression and return a structured result."""
        try:
            try:
                raw = self.session.sendExpression(expression, parsed=parsed)
            except TypeError:
                raw = self.session.sendExpression(expression)
        except Exception as exc:
            return OMCommandResult(
                expression=expression,
                raw_response=None,
                success=False,
                parsed_value=None,
                diagnostics=(
                    OMDiagnostic(
                        message=f"OpenModelica expression failed: {expression}",
                        expression=expression,
                        exception_type=type(exc).__name__,
                        exception_message=str(exc),
                    ),
                ),
            )

        success = raw if isinstance(raw, bool) else None
        diagnostics = self._diagnostics_after_false(expression, raw) if false_is_error else ()
        return OMCommandResult(
            expression=expression,
            raw_response=raw,
            success=success,
            parsed_value=raw,
            diagnostics=diagnostics,
        )

    def load_file(self, package_mo: str | Path) -> OMCommandResult:
        """Load one Modelica file with ``loadFile``."""
        path = Path(package_mo).expanduser().resolve()
        if not path.is_file():
            return OMCommandResult(
                expression=f"loadFile({quote_om_string(path)})",
                success=False,
                diagnostics=(
                    OMDiagnostic(
                        message=f"Modelica file not found: {path}",
                        expression=f"loadFile({quote_om_string(path)})",
                    ),
                ),
            )
        return self.send(f"loadFile({quote_om_string(path)})")

    def load_modelica_standard_library(self) -> OMCommandResult:
        """Best-effort load of the Modelica Standard Library."""
        return self.send("loadModel(Modelica)", false_is_error=False)

    def load_cybsim(self, package_mo: str | Path | None = None) -> OMCommandResult:
        """Load CybSim through its configured ``package.mo`` path."""
        diagnostics: list[OMDiagnostic] = []
        if self.config.load_msl:
            msl_result = self.load_modelica_standard_library()
            if msl_result.success is False:
                diagnostics.append(
                    OMDiagnostic(
                        message="loadModel(Modelica) returned false; CybSim loading may still succeed.",
                        severity="warning",
                        expression=msl_result.expression,
                    )
                )

        target = Path(package_mo) if package_mo is not None else self.config.cybsim_package
        load_result = self.load_file(target)
        return OMCommandResult(
            expression=load_result.expression,
            raw_response=load_result.raw_response,
            success=load_result.success,
            parsed_value=load_result.parsed_value,
            diagnostics=tuple([*diagnostics, *load_result.diagnostics]),
        )

    def class_exists(self, class_name: str) -> OMCommandResult:
        """Best-effort class existence check using conservative OMC commands."""
        ref = OMModelRef(class_name)
        diagnostics: list[OMDiagnostic] = []

        expression = f"existClass({ref.name})"
        result = self.send(expression, false_is_error=False)
        if isinstance(result.parsed_value, bool):
            return OMCommandResult(
                expression=expression,
                raw_response=result.raw_response,
                success=result.parsed_value,
                parsed_value=result.parsed_value,
                diagnostics=result.diagnostics,
            )
        diagnostics.extend(result.diagnostics)

        expression = f"checkModel({ref.name})"
        result = self.send(expression, false_is_error=False)
        if isinstance(result.parsed_value, bool):
            exists = result.parsed_value
        else:
            exists = bool(result.parsed_value)
        if exists:
            return OMCommandResult(
                expression=expression,
                raw_response=result.raw_response,
                success=True,
                parsed_value=True,
                diagnostics=tuple([*diagnostics, *result.diagnostics]),
            )
        diagnostics.extend(result.diagnostics)

        expression = f"list({ref.name})"
        result = self.send(expression, false_is_error=False)
        exists = bool(result.parsed_value)
        return OMCommandResult(
            expression=expression,
            raw_response=result.raw_response,
            success=exists,
            parsed_value=exists,
            diagnostics=tuple([*diagnostics, *result.diagnostics]),
        )

    def list_classes(self, root: str, *, recursive: bool = True) -> OMCommandResult:
        """List classes below one Modelica package root."""
        ref = OMModelRef(root)
        recursive_value = "true" if recursive else "false"
        result = self.send(f"getClassNames({ref.name}, recursive={recursive_value})")
        value = result.parsed_value or ()
        if isinstance(value, str):
            classes = (value,)
        else:
            classes = tuple(value)
        return OMCommandResult(
            expression=result.expression,
            raw_response=result.raw_response,
            success=result.success,
            parsed_value=classes,
            diagnostics=result.diagnostics,
        )

    def list_candidate_models(self, roots: Sequence[str]) -> OMCommandResult:
        """List non-partial model classes below the provided roots."""
        candidates: list[str] = []
        diagnostics: list[OMDiagnostic] = []
        expressions: list[str] = []

        for root in roots:
            classes_result = self.list_classes(root)
            expressions.append(classes_result.expression)
            diagnostics.extend(classes_result.diagnostics)
            for class_name in classes_result.parsed_value or ():
                model_result = self.send(f"isModel({class_name})", false_is_error=False)
                partial_result = self.send(f"isPartial({class_name})", false_is_error=False)
                expressions.extend([model_result.expression, partial_result.expression])
                diagnostics.extend([*model_result.diagnostics, *partial_result.diagnostics])
                if model_result.parsed_value is True and partial_result.parsed_value is False:
                    candidates.append(str(class_name))

        unique = tuple(sorted(dict.fromkeys(candidates)))
        return OMCommandResult(
            expression="; ".join(expressions),
            raw_response=unique,
            success=True,
            parsed_value=unique,
            diagnostics=tuple(diagnostics),
        )

    def export_fmu(self, request: OMFMUExportRequest) -> OMFMUExportResult:
        """Export an FMU using OpenModelica.Scripting.buildModelFMU."""
        out_dir = request.out_dir.expanduser().resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        safe_model = request.model.replace(".", "_")
        fmu_name = safe_model + (f"__{request.suffix}" if request.suffix else "")
        expected_path = out_dir / f"{fmu_name}.fmu"

        if request.clean and expected_path.exists():
            expected_path.unlink()

        command = (
            f"OpenModelica.Scripting.buildModelFMU({request.model}, "
            f'version="{request.version}", fmuType="{request.fmu_type}", '
            f'fileNamePrefix="{fmu_name}")'
        )

        applied_options: list[str] = []
        option_diagnostics: list[OMDiagnostic] = []
        for option in request.compiler_options:
            expression = f'OpenModelica.Scripting.setCommandLineOptions("{option}")'
            option_result = self.send(expression)
            if option_result.parsed_value:
                applied_options.append(option)
            else:
                option_diagnostics.append(
                    OMDiagnostic(
                        message=f"OpenModelica rejected compiler option {option!r}",
                        expression=expression,
                    )
                )

        old_cwd_result = self.send('OpenModelica.Scripting.cd("")')
        self.send(f"OpenModelica.Scripting.cd({quote_om_string(out_dir)})")
        command_result = self.send(command)
        if old_cwd_result.parsed_value:
            old_cwd = str(old_cwd_result.parsed_value).strip().strip('"')
            self.send(f"OpenModelica.Scripting.cd({quote_om_string(old_cwd)})")
        if applied_options:
            # setCommandLineOptions is cumulative and has no per-call scope, so
            # anything applied above would otherwise leak into whatever this
            # OMSession does next -- another export, a simulation, a later
            # request with no compiler_options of its own. Reset to defaults
            # the same way the working directory is restored above.
            self.send("OpenModelica.Scripting.clearCommandLineOptions()")

        returned_path = self._returned_fmu_path(command_result.raw_response, out_dir)
        produced_path = returned_path or expected_path
        diagnostics: list[OMDiagnostic] = []
        if request.require_output_exists and not produced_path.exists():
            diagnostics.append(
                OMDiagnostic(
                    message=(
                        "FMU export did not produce the expected file: "
                        f"expected={expected_path}; returned={command_result.raw_response!r}; "
                        f"checked={produced_path}"
                    ),
                    expression=command,
                )
            )

        return OMFMUExportResult(
            request=request,
            command=command,
            expected_path=expected_path,
            returned_path=returned_path,
            produced_path=produced_path if produced_path.exists() or not request.require_output_exists else None,
            command_result=command_result,
            diagnostics=tuple([*option_diagnostics, *command_result.diagnostics, *diagnostics]),
            applied_compiler_options=tuple(applied_options),
        )

    def _diagnostics_after_false(self, expression: str, raw: Any) -> tuple[OMDiagnostic, ...]:
        if raw is not False:
            return ()
        message = "OpenModelica expression returned false."
        try:
            err = self.session.sendExpression("getErrorString()", parsed=False)
            if err:
                message = str(err)
        except Exception:
            pass
        return (OMDiagnostic(message=message, expression=expression),)

    @staticmethod
    def _returned_fmu_path(raw_response: Any, out_dir: Path) -> Path | None:
        if not isinstance(raw_response, str):
            return None
        text = raw_response.strip().strip('"')
        if not text:
            return None
        path = Path(text)
        return path if path.is_absolute() else out_dir / path


__all__ = [
    "OMCommandResult",
    "OMDiagnostic",
    "OMFMUExportRequest",
    "OMFMUExportResult",
    "OMModelRef",
    "OMSessionConfig",
    "OMSessionController",
    "create_ompython_session",
    "norm_om_path",
    "quote_om_string",
]
