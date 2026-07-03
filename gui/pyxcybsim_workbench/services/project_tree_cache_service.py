"""Low-CPU project artifact snapshot cache for the Workbench tree."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from time import perf_counter

from .artifact_registry import (
    ArtifactKind,
    ArtifactRecord,
    ArtifactRegistry,
    classify_artifact,
    is_standard_workflow_record,
    iter_project_artifact_paths,
)
from .source_status import (
    SourceStatus,
    SourceStatusInfo,
    has_detached_suffix,
)

CLASSIFICATION_VERSION = "project-tree-cache-v1"


@dataclass(frozen=True)
class ArtifactSnapshotEntry:
    """Cached metadata and classification for one project artifact."""

    path: Path
    relative_path: Path
    mtime_ns: int
    size: int
    is_dir: bool
    kind: ArtifactKind
    source_status: SourceStatusInfo
    classification_version: str = CLASSIFICATION_VERSION
    last_seen_refresh_id: int = 0
    detailed_classification: bool = True
    deferred_classification: bool = False

    @property
    def key(self) -> str:
        """Return the normalized project-relative cache key."""

        return self.relative_path.as_posix()

    @property
    def identity(self) -> tuple[int, int, bool]:
        """Return cheap file identity data for cache reuse."""

        return (self.mtime_ns, self.size, self.is_dir)

    def to_record(self) -> ArtifactRecord:
        """Convert this cache entry back to the registry record contract."""

        return ArtifactRecord(
            path=self.path,
            relative_path=self.relative_path,
            kind=self.kind,
            source_status=self.source_status,
        )


@dataclass(frozen=True)
class ArtifactRefreshSummary:
    """Result and diagnostics for one cache-backed project refresh."""

    records: tuple[ArtifactRecord, ...]
    entries: tuple[ArtifactSnapshotEntry, ...]
    scan_scope: str
    refresh_scope: str
    dirty_paths: tuple[Path, ...]
    full_rescan: bool
    changed_count: int
    reused_count: int
    added_count: int
    removed_count: int
    deferred_count: int
    scanned_count: int
    stat_count: int
    timings: dict[str, float]


class ArtifactSnapshotCache:
    """Service-level artifact cache keyed by normalized project-relative path."""

    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).resolve()
        self._entries: dict[str, ArtifactSnapshotEntry] = {}
        self._refresh_id = 0
        self._show_all: bool | None = None
        self._scan_scope: str | None = None

    def clear(self) -> None:
        """Drop all cached entries."""

        self._entries.clear()
        self._show_all = None
        self._scan_scope = None

    def refresh(
        self,
        *,
        show_all: bool = False,
        scan_scope: str = "standard",
        dirty_paths: Iterable[str | Path] = (),
        full_rescan: bool = False,
        defer_expensive: bool = True,
    ) -> ArtifactRefreshSummary:
        """Refresh cached project artifacts and reuse unchanged entries."""

        total_started = perf_counter()
        normalized_scope = scan_scope.strip().lower()
        dirty_path_tuple = _normalize_dirty_paths(
            dirty_paths,
            project_root=self.project_root,
        )
        scope_changed = self._show_all != show_all or self._scan_scope != normalized_scope
        use_dirty_paths = bool(dirty_path_tuple) and self._entries and not full_rescan and not scope_changed
        refresh_scope = "dirty_paths" if use_dirty_paths else ("full_rescan" if full_rescan else "snapshot_scan")
        scan_roots = dirty_path_tuple if use_dirty_paths else None
        affected_prefixes = _dirty_prefixes(dirty_path_tuple, project_root=self.project_root) if use_dirty_paths else ()

        self._refresh_id += 1
        refresh_id = self._refresh_id
        timings: dict[str, float] = {}
        stat_count = 0
        changed_count = 0
        reused_count = 0
        added_count = 0

        phase_started = perf_counter()
        candidate_paths = tuple(
            iter_project_artifact_paths(
                self.project_root,
                show_all=show_all,
                scan_scope=normalized_scope,
                scan_roots=scan_roots,
            )
        )
        timings["filesystem_scan"] = perf_counter() - phase_started

        phase_started = perf_counter()
        seen_keys: set[str] = set()
        for path in candidate_paths:
            identity = _file_identity(path)
            stat_count += 1
            if identity is None:
                continue
            relative_path = _safe_relative_to(path, self.project_root)
            key = relative_path.as_posix()
            existing = self._entries.get(key)
            can_reuse = (
                existing is not None
                and not full_rescan
                and existing.identity == identity
                and existing.classification_version == CLASSIFICATION_VERSION
                and (defer_expensive or existing.detailed_classification)
            )
            if can_reuse:
                entry = replace(existing, last_seen_refresh_id=refresh_id)
                self._entries[key] = entry
                seen_keys.add(key)
                reused_count += 1
                continue

            record, detailed, deferred = _classify_for_cache(
                path,
                project_root=self.project_root,
                defer_expensive=defer_expensive and not full_rescan,
            )
            if not _record_in_scope(record, show_all=show_all, scan_scope=normalized_scope):
                continue
            entry = ArtifactSnapshotEntry(
                path=record.path,
                relative_path=record.relative_path,
                mtime_ns=identity[0],
                size=identity[1],
                is_dir=identity[2],
                kind=record.kind,
                source_status=record.source_status,
                last_seen_refresh_id=refresh_id,
                detailed_classification=detailed,
                deferred_classification=deferred,
            )
            self._entries[key] = entry
            seen_keys.add(key)
            if existing is None:
                added_count += 1
            else:
                changed_count += 1
        timings["classification_update"] = perf_counter() - phase_started

        phase_started = perf_counter()
        removed_count = self._remove_stale_entries(
            seen_keys=seen_keys,
            affected_prefixes=affected_prefixes,
            remove_all=not use_dirty_paths,
        )
        timings["cache_prune"] = perf_counter() - phase_started

        self._show_all = show_all
        self._scan_scope = normalized_scope
        entries = tuple(sorted(self._entries.values(), key=lambda entry: entry.key.lower()))
        records = tuple(entry.to_record() for entry in entries)
        timings["total"] = perf_counter() - total_started
        return ArtifactRefreshSummary(
            records=records,
            entries=entries,
            scan_scope=normalized_scope,
            refresh_scope=refresh_scope,
            dirty_paths=dirty_path_tuple,
            full_rescan=full_rescan,
            changed_count=changed_count,
            reused_count=reused_count,
            added_count=added_count,
            removed_count=removed_count,
            deferred_count=sum(1 for entry in entries if entry.deferred_classification),
            scanned_count=len(candidate_paths),
            stat_count=stat_count,
            timings=timings,
        )

    def _remove_stale_entries(
        self,
        *,
        seen_keys: set[str],
        affected_prefixes: tuple[str, ...],
        remove_all: bool,
    ) -> int:
        removed = 0
        for key in tuple(self._entries):
            should_consider = remove_all or any(_key_matches_prefix(key, prefix) for prefix in affected_prefixes)
            if should_consider and key not in seen_keys:
                del self._entries[key]
                removed += 1
        return removed


def _classify_for_cache(
    path: Path,
    *,
    project_root: Path,
    defer_expensive: bool,
) -> tuple[ArtifactRecord, bool, bool]:
    if not defer_expensive or path.suffix.lower() not in {".py", ".ipynb"}:
        record = ArtifactRegistry(project_root).classify(path)
        return record, True, False

    resolved = Path(path).resolve()
    relative = _safe_relative_to(resolved, project_root)
    kind = _cheap_artifact_kind(resolved, project_root=project_root)
    status = _cheap_source_status(resolved, kind=kind)
    deferred = status.reason == "deferred detailed classification"
    return (
        ArtifactRecord(
            path=resolved,
            relative_path=relative,
            kind=kind,
            source_status=status,
        ),
        not deferred,
        deferred,
    )


def _cheap_artifact_kind(path: Path, *, project_root: Path) -> ArtifactKind:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if name.endswith(".simulationbuilder.json"):
        return ArtifactKind.SIMULATION_BUILDER
    if suffix == ".modelspec":
        return ArtifactKind.MODEL_SPEC
    if suffix == ".experimentspec":
        return ArtifactKind.EXPERIMENT_SPEC
    if suffix == ".fmu":
        return ArtifactKind.EXTERNAL_FMU
    if suffix == ".mo" or name == "package.mo":
        return ArtifactKind.EXTERNAL_MODELICA
    if has_detached_suffix(path) and suffix == ".py":
        return ArtifactKind.DETACHED_PYTHON
    if has_detached_suffix(path) and suffix == ".ipynb":
        return ArtifactKind.DETACHED_NOTEBOOK
    if suffix == ".ipynb":
        return ArtifactKind.NOTEBOOK
    if suffix == ".py":
        try:
            relative = path.resolve().relative_to(project_root)
        except ValueError:
            relative = Path(path.name)
        if len(relative.parts) > 1 and relative.parts[0].lower() == "gui":
            return ArtifactKind.GUI_SOURCE_MODULE
        return ArtifactKind.PYTHON
    return classify_artifact(path, project_root=project_root)


def _cheap_source_status(path: Path, *, kind: ArtifactKind) -> SourceStatusInfo:
    if kind in {ArtifactKind.DETACHED_PYTHON, ArtifactKind.DETACHED_NOTEBOOK}:
        return SourceStatusInfo(SourceStatus.DETACHED, reason="detached suffix")
    if kind in {
        ArtifactKind.MODEL_SPEC,
        ArtifactKind.EXPERIMENT_SPEC,
        ArtifactKind.SIMULATION_BUILDER,
    }:
        return SourceStatusInfo(SourceStatus.SOURCE, reason="declarative source")
    if kind in {
        ArtifactKind.DATASET_OUTPUT,
        ArtifactKind.METRIC_OUTPUT,
        ArtifactKind.SUMMARY_OUTPUT,
        ArtifactKind.EXPORT_OUTPUT,
        ArtifactKind.SPREADSHEET,
        ArtifactKind.DATA_FILE,
        ArtifactKind.DOCUMENT,
        ArtifactKind.IMAGE,
    }:
        return SourceStatusInfo(SourceStatus.OUTPUT, reason="result or export artifact")
    if kind in {ArtifactKind.R_SOURCE, ArtifactKind.TEXT_FILE}:
        return SourceStatusInfo(SourceStatus.SOURCE, reason="standard editable source file")
    if kind in {ArtifactKind.EXTERNAL_FMU, ArtifactKind.EXTERNAL_MODELICA}:
        return SourceStatusInfo(SourceStatus.EXTERNAL_ARTIFACT, reason="external runtime artifact")
    if path.suffix.lower() in {".py", ".ipynb"}:
        return SourceStatusInfo(SourceStatus.UNKNOWN, reason="deferred detailed classification")
    return SourceStatusInfo(SourceStatus.UNKNOWN, reason="cheap classification")


def _record_in_scope(record: ArtifactRecord, *, show_all: bool, scan_scope: str) -> bool:
    return show_all or scan_scope != "standard" or is_standard_workflow_record(record)


def _file_identity(path: Path) -> tuple[int, int, bool] | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size, path.is_dir())


def _normalize_dirty_paths(
    values: Iterable[str | Path],
    *,
    project_root: Path,
) -> tuple[Path, ...]:
    paths: list[Path] = []
    for value in values:
        path = Path(value)
        if not path.is_absolute():
            path = project_root / path
        try:
            path = path.resolve()
        except OSError:
            path = path.absolute()
        try:
            path.relative_to(project_root)
        except ValueError:
            continue
        if path not in paths:
            paths.append(path)
    return tuple(paths)


def _dirty_prefixes(dirty_paths: tuple[Path, ...], *, project_root: Path) -> tuple[str, ...]:
    prefixes: list[str] = []
    for path in dirty_paths:
        relative = _safe_relative_to(path, project_root)
        key = relative.as_posix()
        if not key:
            continue
        prefixes.append(key)
    return tuple(prefixes)


def _key_matches_prefix(key: str, prefix: str) -> bool:
    return key == prefix or key.startswith(f"{prefix}/")


def _safe_relative_to(path: Path, root: Path) -> Path:
    try:
        return path.resolve().relative_to(root)
    except (OSError, ValueError):
        try:
            return path.relative_to(root)
        except ValueError:
            return Path(path.name)
