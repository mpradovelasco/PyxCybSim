# GUI test settings isolation

Workbench stores its normal layout and session through
`main_window._layout_settings()`. On Windows its explicit
`QSettings(organization, application)` constructor uses NativeFormat under
`HKCU\\Software\\PyxCybSim\\PyxCybSim Workbench`. Changing the default Qt format,
APPDATA or TEMP does not redirect that constructor.

`tests/gui/conftest.py` installs a test-only provider before GUI module
collection. Each test receives an explicit INI file below its pytest temporary
directory. The provider disables settings fallbacks, validates the resolved
filename and uses real QSettings reads, writes and sync. Persistence tests may
open multiple instances or restart windows against the same private file.

A session-private INI provider remains installed after fixture cleanup and
through process exit. Undoing a fixture must never restore the native provider.
No eager Qt import is required by the isolation helper. A GUI subprocess does
not inherit Python monkeypatches: install `install_private_layout(private_ini)`
from `tools.agent._qt_settings` before creating a Workbench window, or explicitly
provide an equivalent private INI provider. Import-only subprocess probes do not
create windows or write settings.

The GUI session compares read-only native snapshots. The canonical
`tools/agent/run_tests.py` wrapper also records both registry views before its
pytest child and after that process has exited, including QObject destruction
and Python atexit. Snapshots include subkeys, value types/data and last-write
stamps. A changed or unreadable snapshot fails qualification; no automatic
restoration, key deletion or fallback to shared storage is permitted.
The paired `.qsettings-before.json` and `.qsettings-after.json` files sit beside
the wrapper log. Concurrent real Workbench changes also fail this guard and
must be classified before retrying.

Focused regression is in
`tests/gui/test_workbench_settings_isolation.py`; it covers Windows constructor
semantics without native writes, real INI persistence, close/restart, fixture
cleanup and a child process writing from atexit. Existing assistant/layout
restart tests continue to verify their original persistence contracts.
The run-tests wrapper regressions verify guard failure without writing HKCU.

Earlier GUI runs using only setDefaultFormat/setPath may have written
`main_window/*` layout, geometry, splitter, assistant and presentation values
and `session/*` mode, root, selected/active artifacts and document layout values
at the native application key. A current-state snapshot is evidence of present
state, not proof of original values. Preserve it and propose any user-approved
cleanup separately; never invent or restore unknown historical values.
