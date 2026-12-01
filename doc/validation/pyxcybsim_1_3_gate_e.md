# Puerta E · Versión normativa y metadatos de PyxCybSim 1.3.0

**PUERTA E — TECHNICAL PASS / AUTHOR APPROVED · 2026-12-01.**

El autor acepta el PASS técnico de
`2a168b0fb32507cf9fb0b5577f0e19f314e4a8fc`, las pruebas focales, la rueda
temporal, la validación de metadatos y la revisión independiente. Quedan
fijados PyxCybSim 1.3.0 y su fecha de versión 2026-12-01 en
`pyproject.toml`, la coherencia de Core, CLI y About, el `AppVersion`
explícito y el AppId por usuario vigente.

## Identidad y decisiones

Admisión el 1 de diciembre de 2026 desde el cierre autorizado de D,
`32386c23f97b7ef6996eebe0d67fa16cbf1dcd0b`, en la rama
`codex/authenticated-product-integration` del worktree
`notes/worktrees/a1-supervised-linear`. El estado inicial de Git estaba
limpio. `om_env` usó Python 3.12.16 e importó Core y Workbench desde ese
worktree. La sonda inicial observó Core 1.0.0 y metadata de distribución
1.2.0. Esa distribución editable preexistente permanece en el entorno de
ingeniería.

La metadata editable 1.2.0 es una limitación conocida del entorno de
desarrollo. La rueda aislada acreditó la identidad 1.3.0. F debe registrar
los orígenes de importación y la metadata de `om_env` en la admisión,
aislar las entradas del build y verificar que la rueda del candidato y
ambos payloads sólo contienen la metadata de PyxCybSim 1.3.0.

`pyproject.toml` fija `project.version = "1.3.0"` y
`tool.my-project.version-date = "2026-12-01"`. La fecha identifica la versión
de forma independiente de las fechas de construcción y publicación.

## Cambios y oráculos

| Superficie | Fuente y resultado |
| --- | --- |
| Versión de Core y CLI | `core/_product.py` resuelve la identidad del producto que contiene el módulo. `core/__init__.py` y `gui/pyxcybsim_workbench/app.py` comparten su versión. En fuentes, el TOML se localiza respecto al módulo. Un proyecto externo con nombre `PyxCybSim` y versión `9.9.9` deja el CLI en `pyxcybsim-workbench 1.3.0`, código 0, sin cargar Qt. |
| About y Environment Info | `workbench_info_service.py` usa la identidad del producto. About muestra `Version 1.3.0 · 2026-12-01`. El servicio distingue la metadata del producto de la raíz que Environment Info permite inspeccionar. Las pruebas cubren proyectos externos sin TOML y con un TOML que declara 9.9.9 y 2099-12-31. |
| Rueda y staging | `setup.py` proyecta nombre, versión, descripción y fecha a `core/_product.json` durante la construcción. `packaging/build_portable.py` incluye el proyector en su staging. La rueda contiene la proyección y un solo `dist-info` de la misma versión. |
| Inno D2 | `packaging/pyxcybsim_workbench.iss` exige `/DAppVersion`. El coordinador de candidatos ya pasa la versión del TOML. Se mantienen el AppId por usuario `{8F3A1C42-7B6E-4D59-9E21-5A0C8D4F2B17}`, `PrivilegesRequired=lowest` y las directivas de versión de aplicación y de PE. El ejemplo directo del README incluye versión y avisos del payload. |
| Notas de versión | [Notas de PyxCybSim 1.3.0](../operations/release_notes_1_3_0.md) con capacidades acreditadas, requisitos opcionales y límites de Source, OpenModelica y D2-L Live histórico. |

Las aserciones permanentes se modificaron en
`tests/gui/test_workbench_info_service.py`,
`tests/gui/test_workbench_auxiliary_ux.py`,
`tests/gui/test_workbench_import_smoke.py` y
`tests/test_d2_installer_contract.py`.

El inventario también cotejó `pyproject.toml`, el CLI, el diálogo About
y sus recursos, las pruebas de distribución, `README.md`, el procedimiento
Windows y `tools/agent/build_release_candidate.py`. El `User-Agent`
`PyxCybSim/1.2.0` de la ruta oficial SIWC es un literal del transporte que
se conserva dentro de su contrato existente. Las referencias a 1.2.0 en
artefactos y recibos históricos conservan su identidad.

## Validación reproducible

Los nombres cortos de recibos en esta tabla se refieren a
`notes/agent-runs/2026-12-01/gate-e/`. Las dos ejecuciones Qt guardaron
sus propios recibos canónicos, enlazados por `LOG=` en esos recibos.

| Comando y modalidad | Salida | Recibo y resultado |
| --- | --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0 | `admission.log`. Cero fallos requeridos. Ruff opcional ausente en ese entorno. |
| `conda run --no-capture-output -n om_env python -I -c "import core, gui.pyxcybsim_workbench; from importlib.metadata import version; print(core.__file__); print(gui.pyxcybsim_workbench.__file__); print('core={} distribution={}'.format(core.__version__, version('PyxCybSim')))"` | 0 | `imports-after.log`. Ambos imports siguen en el worktree. Core 1.3.0 y registro editable 1.2.0. El recibo `imports-before.log` conserva la observación inicial. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_info_service.py tests/gui/test_workbench_auxiliary_ux.py tests/gui/test_workbench_import_smoke.py tests/test_d2_installer_contract.py tests/test_l7_portable_resources.py tests/test_release_candidate.py tests/test_release_compliance.py --timeout 180 --maxfail 4` con `QT_QPA_PLATFORM=offscreen` | 0 | `focal.log`. 116 aprobadas, 0 omitidas, 0 deseleccionadas. QSettings estable. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_auxiliary_ux.py --timeout 120` con `QT_QPA_PLATFORM=windows`, `PYXCYBSIM_A1_NATIVE_GUI=1` y `PYTEST_ADDOPTS=-k test_help_and_information_keep_project_context` | 0 | `qt-native.log`. About, Help y Environment Info desde proyecto externo, `AUXILIARY_QT=windows`, DPR 1,0. 1 aprobada, 0 omitidas, 7 deseleccionadas. QSettings estable. |
| `& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" /Qp packaging/pyxcybsim_workbench.iss` | 2 esperado y 0 del control | `inno-missing-version.log`. Rechazo explícito por ausencia de `AppVersion` en la línea 19, antes de compilar. |
| `conda run --no-capture-output -n om_env python -B notes/agent-runs/2026-12-01/gate-e/verify-wheel.py` | 0 final | `wheel.log`. Staging limpio del builder existente, rueda sin dependencias ni índice de red, auditoría de metadata y prueba desde el archivo expandido sin instalación. |
| `conda run --no-capture-output -n base python tools/agent/check_changed_ruff.py --base 32386c23f97b7ef6996eebe0d67fa16cbf1dcd0b core/__init__.py core/_product.py gui/pyxcybsim_workbench/app.py gui/pyxcybsim_workbench/services/workbench_info_service.py packaging/build_portable.py setup.py tests/gui/test_workbench_auxiliary_ux.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_info_service.py tests/test_d2_installer_contract.py` | 0 | `ruff.log`. Cero diagnósticos nuevos. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 | `notes-lifecycle.log` y `git-closeout.log`. |

La rueda auditada fue `pyxcybsim-1.3.0-py3-none-any.whl`, 8.211.385 bytes,
SHA-256 `5c16138a617ecc9ae268322e7ff5b72f2b4f6289df88782650fc5b5278014120`.
El ZIP contenía un solo directorio `pyxcybsim-1.3.0.dist-info`, un solo
`Name: PyxCybSim` y un solo `Version: 1.3.0` en `METADATA`, y el
entry point `pyxcybsim-workbench` esperado. Se cotejaron huellas y tamaños
de `RECORD` para los 368 archivos, con la excepción normativa de la fila
del propio `RECORD`, y 33 recursos contra las fuentes guardadas. Core,
CLI y About se ejecutaron desde el árbol expandido con un TOML de prueba
tanto en el directorio externo activo como junto al árbol importado. Ambos
TOML declaran 9.9.9 y fecha 2099-12-31. El paquete expandido siguió
mostrando 1.3.0 y 2026-12-01. Se eliminó el directorio temporal al finalizar.

`wheel-first-probe.log` y `wheel-second-probe.log` conservan dos salidas
1 de la sonda. La primera consultó `name` en lugar de `software_name`. La
segunda usó la etiqueta de About para comparar la salida del CLI. Se
corrigieron ambas aserciones del oráculo local. El log final registra el
código 0 y los valores observados.
`wheel-before-readme-clarification.log` conserva la auditoría satisfactoria
previa a precisar el nombre de los avisos de Inno. La comprobación final
verifica asimismo que la aclaración está incluida en `METADATA`.

`qt-platform-first.log` conserva la primera selección de un caso, con
código 0 y Qt offscreen. La revisión detectó que el fixture requería
`PYXCYBSIM_A1_NATIVE_GUI=1`. La repetición acreditó el backend Windows.

## Revisión y límites

La revisión independiente fue favorable al PASS técnico. Cotejó la
autoridad de versión, el AppId, los recibos focales y nativos, la
auditoría de la rueda y la protección frente a TOML externos. Se
incorporaron su observación sobre el selector de Qt nativo, la aclaración
del archivo de avisos de Inno en el README y la distinción del literal
de transporte SIWC.

La comprobación de metadatos PE, registro y desinstalación generados, la
identidad de los manifiestos definitivos y el Help de los candidatos
instalados se verifican en F. La transición desde un D2 genuino de 1.2.0
y las comprobaciones en rutas reales de OpenModelica y FMU también
pertenecen a F. La evidencia científica histórica conserva el alcance de D.
