# Puerta F · Construcción y calificación instalada de PyxCybSim 1.3.0

## Dictamen vigente

**Puerta F — TECHNICAL PASS / AUTHOR APPROVED.**
El autor aceptó D1/D2 RC5, incluidos el PASS offline y F-LIVE-RC5, sobre el cierre
técnico `885eaf5a536dea21cf904ab9f114e864c4d0a36a`. Véase el
[registro de consolidación y traspaso editorial](../operations/pyxcybsim_1_3_consolidation.md).
El autor aceptó el PASS offline de `d626452`. El D2 RC5 exacto superó
F-LIVE-RC5. Se conservan las identidades de RC5, los antecedentes RC1–RC4
y los límites de las calificaciones anteriores.

## Dictamen original

**BLOCKED.** El recorrido real de OpenModelica con trayectorias externas y
un paquete Modelica del proyecto no puede completarse por la ruta publicada
en Help. Es una incompatibilidad del contrato de generación y ejecución.
Su corrección requiere ampliar el alcance autorizado. Falta además la
calificación instalada completa del par RC4 y el ensayo autenticado D2.
El candidato RC4 no se instaló en un invitado. La evidencia de los candidatos anteriores conserva su propia identidad.

La versión normativa es **1.3.0**, con fecha de versión **2026-12-01**.
La ejecución se admitió sobre el cierre de E
`bdf415c69ff8a80f83cf89f6a9c8ee7a10700c2e`, en la rama
`codex/authenticated-product-integration`. La fuente de RC4 se congeló
limpia en `396daec484b5e63a471988bad3eeb2a238d9a509`.

## F.1 · Entorno, versión y fuentes

`env_check.py` devolvió 0. Core y Workbench se importaron desde el worktree
autorizado mediante el Python 3.12.16 de `om_env`. Se reinstaló el editable
desde ese worktree sin dependencias, aislamiento de build ni descargas.
`importlib.metadata.version("PyxCybSim")` y `core.__version__` devolvieron
1.3.0 después de la operación. Hay una sola distribución editable efectiva
y las otras 295 distribuciones conservaron sus registros. La copia
residual `~yxcybsim-1.2.0.dist-info` de pip ya existía y pip la ignora.
El inventario de rueda y payload se comprobó aparte.

Cambios de fuente registrados localmente.

- `645391ae` comparte entre Inno y Workbench el descubrimiento estático
  del Codex opcional. Acota la búsqueda a ubicaciones locales de Windows y
  coteja ejecutable y auxiliares con las seis identidades de Codex oficial
  0.167.1. Inno solo lanza el verificador de PyxCybSim con el usuario
  original. Los cuatro estados se registran en modo silencioso. Workbench
  permite volver a examinar, seleccionar o retirar el runtime, revalida antes
  de usarlo y conserva la selección por backend. El flujo SIWC mantiene
  sus controles. Codex queda fuera de D1 y D2.
- `611b2e6e` corrigió el oráculo del aviso inglés de B3 e incluyó
  provisionalmente el wrapper usado por W7. `396daec4` retiró esa inclusión
  al comprobar que vulneraba el inventario acordado y el Help vigente.
- `3cc50def` retira metadata PEP 610 y lanzadores ligados al constructor
  después del vendoring y actualiza las filas correspondientes de RECORD.
  También ajusta la prueba instalada al Help no modal. El delta final no
  cambia las fuentes científicas, el generador ni los runtimes.

## F.2 · Medios y trazabilidad

El constructor canónico devolvió 0 y emitió el par RC4. D2 se compiló
desde una extracción verificada del D1. La auditoría separada del
constructor rehasheó ambos medios. El D1 contiene 18.007 entradas y 370
filas propias de RECORD. La rueda contiene 368 entradas y 368 filas
propias. La fecha y la versión de paquete coinciden, no hay PEP 610 ni
Codex en los payloads y el wrapper de prueba queda fuera conforme a Help.
La versión PE de D2 es 1.3.0 y Authenticode devolvió `NotSigned`.

| Medio RC4 | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.3.0-rc4-portable-win64.zip` | 203728423 | `9d700aee44b3f00149194c3581dce12f128949a390f8173bac22850a77226b0c` |
| `PyxCybSim-1.3.0-rc4-installer-win64.exe` | 143703844 | `1a890f3a045f9aff6296d85ae85a6d5f7c434fe1bb30060345e0e5bf6915f9ca` |

Las huellas de los manifiestos también constan en `rc4-manifest-digests.json`.

- `portable-manifest.json` · `66beadddfcf12aaff04794093e28e25c1f4878df39a7d92f2bfdf2633dbe1c61`
- `release-candidate.json` · `44fe73f249fa32e7528f0485db838b0fcad8f2a054e47a7cf5cd3e57bb66883c`
- `shipped-dependencies.json` · `267764f7e84c4cd2aff4ae8a704ffb118b94a77c605ec954cd922cc0c68858ff`
- `BUILD-PROVENANCE.json` · `f5e028beceaef39ce6d6770f389e8612d1d8a05be394f05eb0f60da3249c7efa`

El historial RC1–RC3 permanece congelado. RC1 acreditó el problema del aviso
B3. RC2 acreditó la prueba corregida de Help, la transición y la detección en
D2. Su auditoría encontró dos rutas sobrantes en RECORD y dos fichas PEP 610
heredadas del constructor. RC3 pasó el build canónico y su inventario.
El caso W7 pasó con la copia provisional del wrapper dentro del paquete.
La regresión `test_help_states_the_input_trajectory_distribution_boundary_truthfully`
rechazó esa inclusión y obligó a restaurar la política anterior en RC4.

| Medio histórico de F | SHA-256 |
| --- | --- |
| RC1 D1 | `bdb35197a6d031b4b47ebb93cfcbe8939beca158d300e795b587a0577f5647dc` |
| RC1 D2 | `a45fd479372ea48602b5796d276f8c06beb090372db64c6e99adebaefca192eb` |
| RC2 D1 | `d28a7e502057c01faf5b0e97df288587fc3f1796f60495e3fe34a5d0087ed931` |
| RC2 D2 | `413ddcf5bcf28e12d1d3da077e60348b806b4d2bebe1363003d74a4f97ab3d02` |
| RC3 D1 | `5edaf841739c8e32d11f98f2f615e708a4695dc70da6f5edcb0c2d06fd6a815a` |
| RC3 D2 | `c25797efc97365d080537e6af2215c631c61056633ca70e7763c16b9e5bf9ea5` |

La construcción fijó el lock de 65 ruedas, los exports V8/ICU y lxml
verificados por sus locks nativos y el Python embebido. Los manifiestos
fijan bytes, hashes y la procedencia de la ejecución. La equivalencia de un
build con su staging y su extracción tiene evidencia propia. La identidad
binaria entre dos compilaciones completas independientes queda sin acreditar.

## F.3–F.7 · Matriz de evidencia

| Control | Medio o modalidad | Resultado y recibo |
| --- | --- | --- |
| Ambiente y metadata | Desarrollo, om_env | 0. `env-admission.log`, `metadata-before.log`, `editable-reinstall.log`, `metadata-after.log`. |
| Fuente, Inno, recursos, Codex y perfiles | RC4 fuente, Qt Windows, runtime oficial y proveedor local sintético | 165 aprobadas, 0 omitidas o deseleccionadas informadas, 1 aviso, código 0. `source-rc4-focal.log`. O-I4 ejercitó las seis operaciones, errores, permisos, cancelación, Monitor y Export. Las CSV de D mantienen su evidencia histórica. |
| Windows limpio, traslado de D1, limpieza de D2, About externo | RC3, usuario estándar | Los controles observados devolvieron 0. Help, recursos y Qt ejecutados en invitado. El proyecto señuelo 9.9.9 dejó About en 1.3.0. Véase `guest-rc3/guest.log`. El actor agotó el límite durante el paso de ciencia, sin recibos que identifiquen la subetapa. El coordinador devolvió 1 y el inventario final de Windows Sandbox quedó vacío (`inventory-rc3.json`). |
| D2 limpio, reinstalación y detección | RC2 y RC3, Inno original | Instalación limpia y reinstalaciones 0 donde se observó. Disponibilidad 10 ausente, 0 verificado, 11 no verificado, 12 ambiguo. D1 reubicado detectó el runtime externo. La incorporación posterior se comprobó antes de reinstalar. Los ensayos de sustitución/retirada de ruta configurada pertenecen a la regresión de fuente. |
| Transición genuina | RC13 → RC2, RC13 → RC3 | Inno rechazó la actualización directa de forma controlada. En RC2 el rechazo devolvió 7 y la desinstalación e instalación limpia devolvieron 0. RC13 y el estado anterior conservaron su identidad. Tras el rechazo, el oráculo verificó el estado previo. La vía de desinstalación e instalación limpia devolvió 0 y preservó un canario ajeno en el árbol, que se trasladó antes de la instalación limpia. Quedó pendiente el control posterior al arranque sobre preferencias, sesiones y proyectos de la instalación 1.3.0. Es la vía que debe completarse con el futuro candidato final. |
| Agente con datos sintéticos | Windows Sandbox D1/D2 y precontrol con D1 RC3 reextraído | Pasada invitada 1 en ambos formatos. La revisión encontró un punto de entrada duplicado y cobertura limitada a Bind/Lower en el arnés inicial. Los recibos truncados dejan sin atribuir la causa específica del código 1 de cada sonda en el invitado. El arnés corregido obtuvo 0 sobre D1 RC3 reextraído con Codex real en loopback. Ejercitó las seis operaciones, revisión de README, Python, Git y cinco exportaciones de Monitor. Su evidencia instalada D2 queda pendiente. |
| Ciencia real en D2 | RC2 y RC3, Windows Sandbox | RC2 inició OpenModelica con el toolchain mapeado y la compilación no terminó correctamente. RC3 agotó el límite durante el paso de ciencia, sin resultado de subetapa. Sin resultado científico para D2. |
| Notebook, estado y cierre | D1 RC3, comprobación con el Python embebido | 0, `notebook-precheck.log`. Kernel Jupyter real con dependencias de calificación externas al payload. Estado entre celdas, interrupción, reinicio, captura, exportación y cierre. Los controles limpios de navegación y de ejecución de celdas del arnés de aplicación tienen cobertura separada. |
| OpenModelica y FMU fake-first | Desarrollo | 0. `modelica-fmu-fake-first.log`, dos casos. Preflight 0, `modelica-fmu-host-preflight.log`. |
| OpenModelica real e integrado | D1 RC3 reubicado | 0, W7, 25 muestras, dataset, exportación y recarga, con wrapper dentro de ese medio provisional. Es evidencia histórica de ese RC. F-OM-01 bloquea la ruta documentada. |
| FMU real e integrado | D1 RC3 reubicado | 0, Ryu2022, FMI 2.0, ocho puntos, runner directo y .experimentspec, dataset, exportación y recarga. RC4: 0 sobre D1 reubicado y con los mismos oráculos, `gate-f-rc4-science_220409.log`. |
| Distribución y firma | RC4, RC3 y referencia RC13 | 70 distribuciones, 656 nativos que coinciden por hash con RC13, 449 avisos sin problemas de inventario automatizado. 447 avisos con la ruta histórica y las dos entradas de licencias propias bajo el directorio 1.3.0. Los inventarios de dependencias, nativos y avisos de RC3 y RC4 coinciden (`rc3-rc4-compliance-ledger.log`, salida 0). D2 RC4 `NotSigned`. El inventario mantiene siete revisiones de metadata/licencia. El SOURCE histórico verificado conserva su alcance privado. El dossier correspondiente al eventual par final y la decisión de publicación siguen abiertos. |
| Codex autenticado D2 definitivo | Pendiente de calificación offline y autorización específica | **NO EJECUTADO**. C2.3 sigue aceptado para su candidato histórico. |

El instalador histórico usado fue
`PyxCybSim-1.2.0-l7-rc13-installer-win64.exe`, 143556926 bytes,
SHA-256 `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa`,
activo privado 776450842. El SOURCE compañero se recuperó del activo
776452589 con SHA-256
`d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b`.
El D2 genuino de RC13 y ambos artefactos históricos se mantuvieron intactos.

## F-OM-01 · Trayectorias externas y paquete Modelica del proyecto

Help remite al driver real generado para ejecutar una trayectoria con
el `package_path` de un proyecto. El parser exige la versión 1.2 cuando
hay `EXTERNAL_INPUT_TRAJECTORIES`. El generador del scaffold externo
rechaza ese mismo documento con `External .experimentspec declarations
require VERSION: 1.1.` La reproducción con la API integrada por defecto también seleccionó el
wrapper de la distribución durante el binding, pese a que el experimento
declaraba un paquete del proyecto.
Cuando el payload respeta la exclusión del fixture, falta ese archivo.
El comando, stderr y código 1 se conservan en
`gate-f-external-om-driver-precheck_220205.log` y
`gate-f-external-om-precheck_215956.log` (D1 RC1 con el mismo código científico
que RC4). Se reprodujo el rechazo de la generación con el D1 RC4 exacto reubicado, SHA-256 `9d700aee44b3f00149194c3581dce12f128949a390f8173bac22850a77226b0c`, con OpenModelica detectado y código de salida 1. El FMU de esa pasada obtuvo 0. Véase `gate-f-rc4-science_220409.log`.

Los resultados W7 de D se mantienen para la ruta de desarrollo.
La sensibilidad a rutas profundas y la calificación abierta del carril
paralelo permanecen documentadas. La decisión solicitada es autorizar un
parche focal al contrato de generación v1.2 y a la selección del
`package_path` en la ruta admitida. Sus oráculos deben cubrir v1.1
existente, v1.2 con trayectoria, paquete externo con espacios, exclusión
del fixture del payload, ejecución normal del driver con el Python embebido
sin precargar el scaffold, mismo oráculo científico y exportación/recarga.

## Comandos, códigos y revisión

Se inspeccionaron `AGENTS.md`, `.github/copilot-instructions.md`,
`.github/prompts/action-execute-roadmap-phases.prompt.md`, la guía operativa,
el procedimiento de candidatos Windows, la ADR de backends y los informes
de D, E, C1, C2.3 y L7 RC13. El análisis del defecto se contrastó con Help,
`parser.py`, `scaffolds/runner.py`, `external_input_trajectories.py` y
`external_execution.py`. El chequeo Ruff relativo a la baseline inicial
terminó con código 0 y cero diagnósticos nuevos (`ruff-rc4.log`).

Los recibos bajo `notes/agent-runs/2026-12-01/gate-f/` y las bitácoras
de sus wrappers en el directorio de fecha son el expediente de ejecución.
Las rutas completas y códigos de cada paso del constructor están en cada
`release-candidate.json`. Opciones principales registradas.

| Control | Comando o entrada exacta | Código |
| --- | --- | --- |
| Editable | `conda run --no-capture-output -n om_env python -m pip install --no-deps --no-build-isolation -e .`, con PIP_NO_INDEX=1, PIP_CONFIG_FILE=NUL y PIP_DISABLE_PIP_VERSION_CHECK=1 | 0 |
| Proyección | `conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --check` | 0 |
| Fuente congelada | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_d2_installer_contract.py tests/test_codex_managed.py tests/gui/test_workbench_codex_native.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_auxiliary_ux.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_codex_science.py tests/test_l7_portable_resources.py tests/test_release_candidate.py tests/test_release_compliance.py --timeout 400 --maxfail 3` | 0 |
| Build | `tools/agent/build_release_candidate.py --candidate PyxCybSim-1.3.0-rc4 --iscc <ISCC.exe> --math-native notes/agent-runs/2026-12-01/gate-f/build-inputs/math --lxml-native notes/agent-runs/2026-12-01/gate-f/build-inputs/lxml --runtime-lock dist/candidates/PyxCybSim-1.3.0-rc1/wheels/runtime-wheels.json`. Ruta de ISCC y comando del wrapper en `build-wrapper-rc4.log`. | 0 |
| Invitado RC3 | `pwsh.exe -NoProfile -File notes/agent-runs/2026-12-01/gate-f/run-guest.ps1 -Candidate PyxCybSim-1.3.0-rc3 -RunName rc3` | 1 |
| Ciencia D1 RC4 | `python -I -B notes/agent-runs/2026-12-01/gate-f/science-d1.py PyxCybSim-1.3.0-rc4` | 1 (OpenModelica 1, FMU 0) |
| Auditoría RC13 / RC3 | `conda run --no-capture-output -n om_env python notes/agent-runs/2026-12-01/gate-f/compare-compliance.py` | 0 |
| Cierre documental | `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 en el control previo al commit, `notes-lifecycle-final.log` y `git-final.log` |

La revisión independiente verificó las identidades de RC3 y RC13,
los 18.008 miembros D1 de RC3, el inventario y los límites de los
recibos. También confirmó el bloqueo de la ruta 1.2 y la selección del
wrapper con el código entregado. Es favorable al dictamen BLOCKED.
Identificó además pruebas pendientes para el arranque autónomo del driver,
la ciencia en D2 y la calificación integral del par final.

Se mantuvieron en cero logins, inferencia remota, turnos autenticados y
resets. F queda detenida en el defecto material. El RC4 queda preservado como
candidato de diagnóstico. La propuesta de Live
requiere el par final congelado y calificado offline, perfil verificado,
fixture sintético, consentimiento personal y autorización propia para un
turno autenticado.

## F-OM-01 · Generación y ejecución Modelica 1.2

**F-OM-01 — TECHNICAL PASS / AUTHOR APPROVED.** El autor declara
resuelto el bloqueante y acepta la corrección `ea0acc0e` y el cierre
documental `078002fb`, con las 177 pruebas focales y la revisión
independiente favorable. La aceptación abarca la compatibilidad 1.1,
el soporte 1.2 con el paquete del proyecto, la ejecución real con el
Python embebido del D1 RC5, los oráculos W7 y 1.1, los diagnósticos
negativos y la integridad de sus 18.007 archivos. El dictamen original
BLOCKED de F (`dba12cb83c5d5fee2851a7f0eb019861147ea0d7`) se conserva
como antecedente.
La fuente de la corrección y de RC5 es
`ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` en la rama
`codex/authenticated-product-integration`. La versión normativa permanece
en 1.3.0 con fecha 2026-12-01.

### Contratos y cambio

El parser ya elaboraba el IR externo 1.1 y 1.2. La versión 1.1 declara
modelos, parámetros y salidas externas. La versión 1.2 permite además
trayectorias externas. El error ocurría después de parsear, cuando el
clasificador de scaffolds descartaba toda versión externa distinta de
1.1. El clasificador compartido ahora usa el IR para decidir la plantilla
y estampar la versión. Los borradores 1.0 con cabecera propia conservan
la generación inerte. La clasificación de esos borradores reutiliza la
lectura preliminar del parser. Una combinación externa inválida conserva
su diagnóstico. La comparación con el generador del D1 RC4 exacto dio
cuatro coincidencias byte a byte para los scaffolds 1.1 OpenModelica y
FMU, con y sin `include_lowering`.

El scaffold generado prepara y valida el descriptor en ejecución. El
driver genera la misma interfaz `run`, `run_real`, `run_report` y
`main`. En el arranque autónomo carga el scaffold contiguo por archivo
para que funcione con Python aislado. No depende del directorio de
trabajo ni modifica `sys.path`.

El binding mantiene la clase, el registro de wrapper y los parámetros
de tabla `inputFileName` e `inputTableName`. La declaración
`EXTERNAL_MODEL package_path` fija el paquete y el contexto de la fuente
resuelve la ruta relativa. El valor explícito tiene prioridad aunque
coincida con el nombre del wrapper del registro. La ruta distribuida
diagnostica la ausencia de paquete en el flujo con trayectoria. La
ruta histórica del checkout conserva el recurso registrado cuando se
usa su caso de desarrollo. OpenModelica comprueba la carga y la clase.
La procedencia conserva la ruta de paquete seleccionada. No cambian
la gramática, la malla, las unidades, la materialización o los contratos
de `ExternalSimulationOutcome`, datasets y exportación. No se modificaron
el fixture, la referencia W7, el modelo histórico ni los binarios FMU.

Capas modificadas y pruebas versionadas en el commit de fuente.

- Clasificación y generación en `parser.py`, `scaffolds/runner.py` y
  `scaffolds/real_driver.py`.
- Binding y resolución en `external_input_trajectories.py`,
  `external_execution.py` y `core/models_mo/external_real_driver.py`.
- Help `external-modelica-fmu.md`. Aclara la generación y la selección
  de paquete externo sin distribuir el fixture de desarrollo.
- Regresiones permanentes en `test_experiment_spec_external_input_trajectories.py`,
  `test_experimentspec_generate_real_driver_script.py`,
  `test_external_real_driver_project_context.py` y
  `tests/gui/test_workbench_experiment_generation_service.py`.

### Validaciones y expediente

La admisión verificó los imports de Core y Workbench en el worktree
y la metadata efectiva de PyxCybSim 1.3.0 en `om_env`. La
preinspección encontró OpenModelica `v1.28.0-dev.955+g291c3dac50.cmake`,
OMPython y FMPy 0.3.20. No se instaló software en el host.

El proyecto sintético se creó fuera del checkout y de la distribución
con archivo Modelica propio y ruta con espacios. Su
SHA-256 es `64f7bb32db2cd1f4fcbf607447731be5b01022d66eadaad60fa1c691d59059c4`.
El paquete implementa la interfaz registrada con `CombiTimeTable`,
interpolación `ConstantSegments` y `HoldLastPoint`. Para 1.2 se
conservaron expresión, unidades y malla del caso W7. La especificación
del proyecto solo adaptó ruta de paquete y directorio de trabajo.
La huella de la referencia W7 es
`c059062fd5dd84d7382c9937985633478ee5246918a7b30a5eff8aaef2035f6e`.
La carga, ejecución, extracción y exportación se comprobaron con
OpenModelica real.

| Control | Resultado y recibo |
| --- | --- |
| Admisión | `conda run --no-capture-output -n om_env python tools/agent/env_check.py` y `... preflight_runtime.py modelica fmu`, ambos 0. `admission-codes.log`, `env.log`, `preflight.log`, `imports.log`. |
| Focal sandbox final | 177 aprobadas, sin omitidas ni deseleccionadas informadas, salida 0. Incluye CLI, Workbench 1.2, clasificación inválida, protección de destino, inicialización de drivers, paquete declarado, FMU sintético y exportación. `focal-final.log`. |
| Equivalencia 1.1 | `conda run --no-capture-output -n om_env python -I -B notes/agent-runs/2026-12-01/f-om-01/verify-legacy-scaffold.py`, salida 0. `version-1-1-bytes.log`. |
| W7 histórico en checkout | `tools/agent/run_tests.py --scope modelica --paths tests/test_experiment_spec_external_input_runtime_smoke.py --basetemp <temporal corto> --timeout 400`, salida 0, una prueba real aprobada. `w7-legacy-checkout.log`. |
| OpenModelica en desarrollo | Drivers autónomos 1.1 y 1.2 con `python.exe -I -B` desde otro directorio, salidas 0. API directa 1.2 y driver 1.2 dan las mismas 25 muestras de 0 a 24 s y coinciden con W7. La tabla entrega los 25 valores en mg/h. El caso 1.1 da 3,25 en 0, 1 y 2 s con `level=3.25`. MAT, dataset y recarga verificados. Paquete inexistente y clase ausente devuelven 1 con el diagnóstico correspondiente. `development-result.log`, `development-result/receipt.json`. |
| D1 RC5 reubicado | Salida 0. CLI 1.2 y 1.1 salidas 0, paquete y clase ausentes salidas 1, omisión de `package_path` rechazada por la ruta directa distribuida antes de iniciar OpenModelica. Las 25 muestras de W7 y las tres 1.1 coinciden con desarrollo. El wrapper excluido está ausente. Intérprete embebido con metadata PyxCybSim 1.3.0 y PATH sin Conda. Tabla W7 SHA-256 `d43c9960e0124d0fe8bc43347a19c11b5fb391e2c5f51ea9433c1d67718a5570`. Equivalencia posterior 18.007/18.007 y retiro de temporales verificados. `embedded-rc5.log`, `embedded-rc5/frozen-receipt.json`. |
| Estilo y ciclo documental | Ruff relativo al cierre de F, 0 diagnósticos nuevos, `ruff-final.log`. Ciclo de notas y `git diff --check` en `notes-lifecycle-final.log` y `git-final.log`. |

Los comandos completos y los códigos registrados se conservan bajo
`notes/agent-runs/2026-12-01/f-om-01/`. Los wrappers iniciados después
de medianoche también conservan su propio registro fechado en
`notes/agent-runs/2026-12-02/`. Los primeros focales detectaron la
regresión de borradores 1.0 y un doble de instalación incompleto.
La pasada final confirma ambos controles corregidos. La primera espera automática
del verificador terminó antes de ejecutar la prueba porque el recibo
seguía sin la entrada D1. La ejecución posterior partió
del D1 ya congelado. Los primeros
ensayos de desarrollo ejecutaron los dos drivers, pero el recolector
consultó una estructura de metadata o una representación de rol,
unidad u override equivocada. La prueba negativa se corrigió para
cargar un paquete válido que carece de la clase. Se conservaron
los logs y artefactos de todos los intentos.

### Candidato de verificación y revisión

El constructor canónico preparó el par RC5 desde fuente limpia con el
lock de ruedas y los exports nativos fijados en F. Salida 0. D2 se
compiló con Inno a partir de la extracción verificada de D1.

| Medio RC5 | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.3.0-rc5-portable-win64.zip` | 203728934 | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` |
| `PyxCybSim-1.3.0-rc5-installer-win64.exe` | 143700065 | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` |

La auditoría rehasheó los medios y verificó 18.007 entradas de D1, la rueda
normativa 1.3.0, RECORD y la exclusión del wrapper de desarrollo y de
Codex, salida 0. D2 conserva la versión PE 1.3.0 y estado `NotSigned`.
El informe de construcción detalla comandos y códigos por paso.
`build-rc5.log`, `artifact-audit-rc5.log`, `artifact-signature-rc5.log`
y `artifact-manifests-rc5.json` conservan pruebas y huellas. Los artefactos
y manifiestos están en `dist/candidates/PyxCybSim-1.3.0-rc5/`.

Frente a RC4 hay 18.007 rutas iguales, sin altas ni bajas. Cambian los
siete archivos de producto autorizados, RECORD, BUILD-PROVENANCE y el
ZIP de la biblioteca estándar. Se comprobaron los 599 miembros de ese
ZIP con el mismo contenido y 591 marcas temporales distintas. El
inventario de distribuciones, nativos y avisos coincide. Esto acredita
la procedencia y la integridad del build observado. Las marcas de ZIP
impiden afirmar identidad binaria entre construcciones.
`rc4-rc5-payload-delta.json`, `python-stdlib-delta.log`,
`rc4-rc5-dependency-delta.log`. D2 queda como medio compilado para
continuar F.

La revisión independiente es favorable al PASS de F-OM-01. Cotejó
fuente, manifiestos y las 18.007 entradas de los ZIP RC4 y RC5. Recalculó
las huellas de ambos medios, de los archivos del parche y de los 28
artefactos del ensayo embebido. Confirmó las 25 muestras W7 y las tres 1.1,
los diagnósticos de ausencia de paquete y de clase, la integridad del
payload tras la prueba y la limpieza. Su alcance abarca D1 RC5 y
la construcción de D2. La calificación instalada D2 queda pendiente.

Se conserva la evidencia previa sobre rutas profundas de OpenModelica.
Este recorrido es secuencial. La recarga CSV comprueba el valor léxico
de la unidad adimensional `1`, cuyo tipo puede inferirse como entero.
El resultado normalizado conserva la unidad declarada. Las salidas
0/1 registradas corresponden a los drivers y wrappers. La capa de
OpenModelica se acredita con el resultado del backend, sus diagnósticos,
la evidencia MAT y la verificación numérica.

### Continuación prevista al cerrar F-OM-01

Son transferibles la reconciliación de `om_env`, la identificación del
RC13 genuino, la receta de instalador y el diseño de detección de Codex,
con sus resultados en los medios exactos anteriores. El delta de fuente
se limita a los recorridos externos descritos, sus pruebas y Help. RC5
conserva la política de versionado y la exclusión de Codex. F debe comprobar el
candidato futuro exacto en Windows limpio, verificar la transición y
la retención completa tras el primer arranque, y completar la ciencia
instalada, incluido FMU real en ambos formatos. El ensayo autenticado
D2 sigue sujeto a consentimiento y autorización de despacho. La
auditoría de distribución y la decisión de firma siguen asignadas a F.
La continuación de F requiere autorización expresa del autor.

## Continuación offline de F · RC5 · 2026-12-02

La admisión fijó `a5098a936e9eb1d664315277fe42f4932e0373ad` en la rama
`codex/authenticated-product-integration`, con worktree limpio. El par
congelado procede de `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`.
El delta de admisión afecta únicamente a este informe y al roadmap.
Se reutilizaron los medios de la tabla anterior. Volvieron a coincidir las
huellas de D1, D2 y RC13. El D2 RC5 reporta `NotSigned`. La fecha normativa
sigue siendo 2026-12-01.

### F.1 y F.2 · Entorno, versión e identidad

`env_check.py`, `preflight_runtime.py modelica fmu` y la comprobación
explícita de proyección de prompts devolvieron 0. Core y Workbench se
importaron desde el worktree autorizado. Una sonda desde su raíz encontró
un `PyxCybSim.egg-info` generado de 1.2.0, que tenía prioridad sobre la
distribución editable correcta. El directorio ignorado se conservó en los
recibos. La sonda posterior obtuvo una sola distribución efectiva 1.3.0
tanto desde la raíz como con Python aislado. Se conservaron las 295
distribuciones del entorno ajenas al producto. Persiste el respaldo inactivo
`~yxcybsim-1.2.0.dist-info` ya documentado, fuera de la consulta nominal
efectiva. No se repitió la reinstalación editable ni el build de RC5.

Los dos formatos acreditaron 18.007 archivos idénticos. El árbol D2
añadió exclusivamente los dos artefactos admitidos de Inno,
`unins000.dat` y `unins000.exe`. Ambos About comprobaron PyxCybSim 1.3.0
y la fecha normativa con un proyecto externo que contenía un TOML señuelo.
Se verificaron los manifiestos y la identidad de la rueda del build
original. Los controles de guest usaron Python embebido y un usuario
estándar sin red.

### F.3 y F.4 · Windows limpio y transición genuina

La instalación limpia independiente de RC5 y su desinstalación pasaron.
D1 y D2 abrieron Workbench. Se acreditaron el acceso de menú Inicio,
el directorio de trabajo ajeno, Help, proyección de prompts, controles de
integridad de recursos, MathJax y Qt nativo, con escalas 100 y 125.
El mismo AppId per-user mantuvo un registro HKCU durante el ciclo.

Desde el RC13 genuino, la actualización directa devolvió 7 por detectar
archivos ajenos al inventario del candidato. El inventario de RC13
permaneció idéntico y el producto todavía abrió. La desinstalación de
RC13 y la instalación limpia de RC5 obtuvieron 0. El canario ajeno se
conservó fuera de la raíz y el recibo de perfiles, persona, historial,
caché y fuente coincidió antes y después, incluido tras desinstalar RC5.

La primera pasada se preserva con sus tres controles de código 1. El
desinstalador RC5 dejó la raíz preexistente vacía porque el arnés la había
conservado al mover el canario del RC13. Los logs Inno confirman que RC5
no creó esa raíz. Cinco de las seis comprobaciones post-desinstalación pasaron,
incluidos datos, generados, registro y acceso directo. El oráculo
separado con archivo ajeno también pasó.
En ese primer oráculo, únicamente la ausencia de la raíz dio código 1.
La repetición comprueba la raíz exacta sin links y borra solo la carpeta
vacía antes de iniciar la instalación limpia. Los otros dos resultados
1 quedaron en la captura Codex y se describen abajo.

### F.5 · Workbench y agente

El D2 detectó ausencia, instalación compatible, candidato no verificado
y ubicaciones múltiples con códigos 10, 0, 11 y 12. Las cuatro
reinstalaciones devolvieron 0 y registraron el estado en modo silencioso.
D1 detectó el runtime externo. La pasada sin runtime conservó Workbench
local. Se verificaron los bytes del runtime externo y que el
descubrimiento no lo arranca. Codex no se distribuye con D1/D2.

En la primera ejecución del probe Codex de cada medio, Windows
PowerShell 5.1 interrumpió la captura al procesar una línea HTTP en
stderr. Faltó el código de salida del proceso observado. El arnés focal
reutiliza `Invoke-GuestNative` y registra el código real de ambos probes.
Las pruebas de fuente en `om_env` incluyeron reverificación de una
preferencia de runtime retirada o alterada, aprobaciones, errores,
reintentos, persistencia, ruta SIWC con fixture y cierre. La primera
selección dio 9 PASS y 13 SKIP por no seleccionar el ejecutable.
La repetición focal con el Codex oficial verificado dio 13 PASS, código
0 y ajustes Qt del host intactos. Se mantienen diferenciados la ejecución
Codex-managed sintética, el fixture SIWC y el Live histórico C2.3.

En ambos medios se abrió y ejecutó un notebook con Jupyter local real
suministrado en la entrada opcional de prueba. Se acreditaron persistencia,
interrupción, reinicio, cierre y cero archivos de conexión restantes.
El kernel se ensayó en un invitado sin red. Se conserva el aviso del
transporte TCP local sin cifrado que emitió ipykernel. El ensayo no añadió
las dependencias Jupyter al medio congelado.

### F.6 · Dossier técnico de distribución

`build_release_compliance.py` devolvió 0. El expediente técnico RC5 tiene
SHA-256 `8e6daa3953379fd08a69e58a893332aec5aa46b94e3751b9ba356dc828b73382`.
Contiene 457 materiales, con 449 avisos/licencias exactos y un archivo
Git de la revisión RC5. La revisión independiente cotejó el índice y la
correspondencia por bytes y huellas de los 656 archivos nativos con
RC13. El SOURCE RC13 se anidó con su identidad histórica para localizar
fuentes, toolchains y recetas de reconstrucción/relink. El expediente
conserva los avisos propios 1.3.0 y distingue los insumos binarios. La
firma, la revisión de las condiciones de entrega para el canal elegido y
el acceso de los receptores quedan registrados para la decisión de
distribución. El expediente tiene alcance técnico local.

### F.6 · Ciencia instalada

| Carril | D1 RC5 reubicado | D2 RC5 instalado |
| --- | --- | --- |
| FMU real e integrado | 0. FMPy 0.3.20, FMI 2.0, ocho muestras de `arterial_alfnil_mass` en kg, ejecución directa, dataset, cuatro exportaciones y recarga. | 0. Mismo oráculo y mismo FMU. |
| OpenModelica real e integrado | 0. OpenModelica `v1.28.0-dev.955+g291c3dac50.cmake`, W7 1.2 con 25 muestras por el driver y por ruta directa. Caso 1.1 con tres muestras. | 0. Mismo runtime y oráculos por ambas rutas 1.2 y driver 1.1. |
| Integridad después de ciencia | 0. 18.007 archivos idénticos y ninguna adición. | 0. 18.007 archivos idénticos y solo las dos adiciones de Inno. |

Las dos ejecuciones OpenModelica obtuvieron cero diagnósticos en los
casos positivos. Los recibos conservan las trayectorias, unidades, MAT,
resultados largos, exportaciones y recarga. El SHA-256 de la tabla W7
es `d43c9960e0124d0fe8bc43347a19c11b5fb391e2c5f51ea9433c1d67718a5570`
en ambos. El modelo se resolvió desde el paquete del proyecto externo.
Los oráculos negativos de paquete y clase inexistentes devolvieron 1.
Las rutas tienen espacios. Conservan vigencia los límites de profundidad
observados en D y el estado del carril paralelo de simulación. Los
resultados fake-first anteriores permanecen separados de estos resultados.

La provisión de OpenModelica usó una copia técnica de la instalación
existente y las bibliotecas fijadas. El primer invitado se cerró antes
de las pruebas científicas al detectar un archivo de perfil SSH dentro
del staging. Se excluyeron los perfiles de shell, el temporal y la
configuración SSH. El tar usado tuvo SHA-256
`8f141d79b8c9a1b8faf52cd05ea341c80508fdf1844c2f8c34d88fa14f721624`.
Se cotejó el OMC congelado
`0e101cdddbf8c513b9a03cfb2384ac97615c22c540ceb39e9e8a2415b76bc908`.
En la primera ejecución real del invitado saneado, GCC agotó la memoria
al compilar y Bash diagnosticó la ausencia de `/tmp`. La repetición
con 8.192 MiB, temporal MSYS vacío y `MAKEFLAGS=-j2` pasó en ambos
formatos. El invitado informó 8.387.524 KiB visibles. Estos ajustes se
limitaron al entorno de prueba. Los procesos OMC se cerraron y se verificó
el inventario vacío de Windows Sandbox.

### Repeticiones focales y límites de la transición

- La recaptura del Codex oficial 0.167.1 pasó en D1 y D2. Ambos recibos
  conservan 11 solicitudes sintéticas locales, terminal `completed`,
  README revisado, Python y Git, seis herramientas científicas y el
  negativo de revisión obsoleta. Las cinco huellas de exportaciones de
  Monitor coinciden. El Rehearsal acreditó ausencia de despacho. Los
  recibos instalados no registraron solicitudes de aprobación en el
  recorrido positivo. La cobertura de aprobaciones, denegaciones y SIWC
  procede de la suite nativa de fuente, con su modalidad propia.
- Un control suplementario ejecutó el diálogo Qt del D1 exacto reubicado
  desde su Python embebido en Windows de desarrollo. Acreditó
  ausencia inicial, descubrimiento y selección del runtime que apareció
  posteriormente, invalidación al retirarlo y limpieza de la selección.
  Los ajustes se aislaron en un INI y el selector de archivos se sustituyó
  por una elección controlada. `runtime-ui-recheck-final.log` dio 0
  sin excepciones. El primer control de UI dio código de proceso 0 con
  un traceback del doble de QSettings y queda invalidado.
- La primera sonda Qt de transición comparó incorrectamente la versión
  interna de Core de RC13, 1.0.0, con su versión de distribución 1.2.0.
  La segunda quedó en el diálogo de cambios pendientes de RC13 y se
  canceló únicamente ese proceso, código -1. El control final guardó el
  modo avanzado y geometría mediante el Workbench RC13 y cotejó los
  mismos ajustes antes de abrir RC5 para el mismo proyecto explícito.
  RC5 restauró el layout y el modo, y conservó la fuente y el proyecto
  byte a byte en el alcance del canario. El control acredita el estado
  efectivamente persistido, sin migración de pestañas abiertas ni
  selección automática de proyecto.
- El primer chequeo después de mover D1 detectó nueve `.pyc` creados
  por la sonda de CLI del arnés. La repetición usó `-B` y mantuvo la
  comparación estricta. La desinstalación posterior a la transición
  superó las seis poscondiciones cuando el Setup partió de una raíz
  limpia. Se conserva el caso de archivo ajeno por separado. La vía
  acreditada desde RC13 consiste en preservar las adiciones ajenas,
  desinstalar y realizar una instalación limpia, con una raíz anterior
  ausente o retirada solo si está vacía.

### F.7 · Recibos, validación y revisión independiente

Raíz de recibos locales `notes/agent-runs/2026-12-02/gate-f-rc5/`.
Los wrappers de invitados escribieron los comandos, los códigos de actor,
el inventario y los diagnósticos bajo esa raíz. Los logs del watchdog
están en `notes/agent-runs/2026-12-02/`.

| Procedimiento | Código y evidencia |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` y `preflight_runtime.py modelica fmu` con el mismo intérprete | 0, admisión y preflight. |
| `python tools/agent/manage_prompt_projection.py --check` en `om_env` | 0. Ejecución inicial del recolector sin argumento, 2, corregida con el comando explícito. |
| `python tools/agent/run_tests.py --scope sandbox --paths tests/test_release_compliance.py tests/test_installed_llm_acceptance.py tests/gui/test_workbench_codex_native.py --timeout 360` | 0, 9 PASS y 13 SKIP por binario no seleccionado. Qt del host intacto. |
| `python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py --timeout 720` con `PYXCYBSIM_A1_CODEX_EXE` verificado | 0, 13 PASS, ajustes Qt intactos. Proveedores sintéticos locales. |
| `run-guest.ps1 -Candidate PyxCybSim-1.3.0-rc5 -RunName rc5-main` | 1, 36 de 39 controles con 0. Véase `guest-rc5-main/exit-codes.json`. |
| `run-focal-science.ps1` | Invitado detenido antes de ciencia. Cierre del invitado 0 y cancelación del wrapper -1. |
| `run-focal-science-sanitized.ps1` | 1, 14 de 16 controles con 0, incluidos ambos probes Codex. Faltó ciencia tras el oráculo estricto de reubicación. |
| `run-focal-science-repaired.ps1` | 1, 24 de 27 controles con 0, incluidos FMU en ambos medios, reubicación y desinstalación. Sonda Qt -1 y OpenModelica 1 en ambos antes de corregir las precondiciones. |
| `run-focal-science-memory.ps1` | 0, 26 de 26 controles con 0. Reutiliza evidencia de FMU y Codex anteriores. Inventario final vacío. |
| `python -I -B check-runtime-ui.py` desde el D1 movido, con scratch de prueba | `QUALIFICATION_EXIT=0`. Evidencia suplementaria en `runtime-ui-recheck-final.log`. |
| `python tools/agent/build_release_compliance.py --candidate-dir dist/candidates/PyxCybSim-1.3.0-rc5 --materials <recibos>/compliance-materials --recipe <recibos>/compliance-recipe.json --master-index <recibos>/compliance-index.md --out <recibos>/PyxCybSim-1.3.0-rc5-source-compliance-technical.zip` | 0, `compliance-build.log`. |

Los comandos de cada script especifican los argumentos, los hashes y su
copia del arnés canónico. La revisión independiente fue favorable al
cierre offline. Recalculó 28 huellas de artefactos científicos por
formato. Confirmó error máximo 0,0 frente a la referencia W7 en las
rutas directa y generada, y tres valores 3,25 del caso 1.1 en 0, 1 y 2 s.
Cotejó Inno, la correspondencia nativa, los recibos FMU, el alcance Qt
y la modalidad sintética de Codex. Los medios y el código de producto
conservaron sus bytes.

**Tramo offline de F — TECHNICAL PASS.** La Puerta F queda en curso hasta
acreditar el ensayo autenticado final D2. El presupuesto de esta
continuación fue cero logins, cero turnos remotos y cero resets.

### Propuesta anterior al ensayo autenticado D2

La propuesta focal usa el D2 RC5 con SHA-256
`b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98`
y Codex externo oficial 0.167.1. Una nueva instalación por usuario en
Windows Sandbox verificará el medio y el perfil MXC, con herramientas
sin red. El acceso del app-server al proveedor y la conectividad del
invitado dependen de la autorización específica. El login requiere el
consentimiento personal del titular y una cuenta confirmada por alias.

La propuesta emplea el proyecto sintético congelado de C2.3 y su tarea de
README, `unittest discover`, Git diff y Bind/Lower. La única adaptación
prevista es la ruta del intérprete embebido de este D2, con texto y hash
registrados antes del despacho. Se propone `openai / gpt-6.1-sol / low /
native` y un único `turn/start`, sin resets ni reenvíos. El observador
correlacionará hilo, turno, códigos, diagnósticos y Review, con logout y
cierre del invitado. Si el catálogo, la selección efectiva del hilo o
los controles de seguridad divergen, se detendrá antes de `turn/start`.
La equivalencia de archivos, runtime, interfaz de selección y recorridos
sintéticos de D1 y D2 respalda concentrar el ensayo autenticado en D2.

## F-LIVE-RC5 · Calificación autenticada final · 2026-12-02

**F-LIVE-RC5 — TECHNICAL PASS.** El titular autorizó un único despacho
para este ensayo y aceptó formalmente el tramo offline de `d626452`.
Este resultado acredita la continuidad de Codex-managed sobre D2 RC5.
C2.3 conserva su alcance histórico en RC2 y sus propios recibos.

### Identidad, admisión y presupuesto

- Inno `PyxCybSim-1.3.0-rc5-installer-win64.exe`, SHA-256
  `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98`.
  Fuente congelada `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`.
  Versión normativa 1.3.0, fecha 2026-12-01.
- Inno ejecutado como usuario estándar y verificación byte a byte de
  los 18.007 archivos con dos excepciones Inno. Workbench y Qt Windows
  se ejecutaron con el Python embebido en `C:/D2L/Product/python/python.exe`.
  Core y los metadatos de distribución confirmaron 1.3.0.
- Coincidieron 29 identidades de medios, entradas y miembros de los ZIP.
  Workbench descubrió, verificó y seleccionó Codex 0.167.1 externo y sus
  auxiliares. La copia de `capture.py` conservó el SHA-256
  `6bd022f1ae30c22a3a877880127c3f63e8383bc2381f7b168def2d1a6c950006`.
- El directorio de instalación reprodujo la ruta de Python de C2.3.
  La tarea de C2.3, incluido el LF y la aclaración aprobada, se conservó
  byte a byte. El texto exacto se congeló antes del despacho con SHA-256
  `28b8f5a40f366f52b998829404c780e825ee21650f9901159479395bb48f6ad1`.
- Se utilizó conectividad ordinaria del invitado por la excepción expresa.
  Los tres mapas eran de solo lectura y las redirecciones estaban
  deshabilitadas. `pyxcybsim-managed` usó MXC, `workspace-write`,
  `on-request` y exclusión del entorno de credenciales para las
  herramientas. Los canarios IPv4 e IPv6 expiraron sin conexiones
  aceptadas. El hilo devolvió `sandbox.networkAccess=false`.
- La cuenta se identificó solo por el alias `titular-f-rc5`. Hubo
  consentimiento personal, un login oficial y confirmación de cuenta
  y ámbito. Se comprobó `openai / gpt-6.1-sol / low / native`, con
  catálogo de diez modelos. El adaptador de C2.3 solicitó el modelo
  explícito al abrir el hilo efímero. El servidor confirmó
  `gpt-6.1-sol` en la sesión antes del Turn. El recibo confirmó modelo
  y esfuerzo solicitados, sin aviso observado de reencaminamiento.
  El motor efectivo de inferencia carece de observación directa.
- Se registró una sola reserva de hilo y de `turn/start`, persistida
  antes del envío. Hubo un intento, cero reenvíos y cero resets.
  El turno completó sin necesitar Interrupt.

### Oráculos del mismo hilo y turno

| Control | Evidencia |
| --- | --- |
| Correlación | `thread-1 / turn-1`, cinco inicios de herramienta, cuatro comandos completados, terminal `completed` y `Local turn receipt` coherente. |
| Edición | `README.md` exacto, SHA-256 `ee89b4d3a978dd550e306426a1914d114e3f11f4c6785596c3c4e080866d01cc`. Se cotejaron los otros tres archivos y se comprobó que la configuración predeterminada creada por Workbench antes del turno conservó sus bytes. |
| Python | `item-3`, argv `-B -m unittest discover -s . -p test_pilot.py -v`, Python de D2, directorio `C:/D2L/project`, código entero 0 y salida esperada de una prueba con `OK`. |
| Git | `item-4`, `git diff -- README.md`, código entero 0 y diff esperado. Git conservó el commit base y cero remotos. |
| Bind/Lower | `item-5`, una llamada sobre la fuente congelada, SHA-256 `55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1`, resultado verificado y cero diagnósticos. El Scientific Worker usó su perfil y home efímero. |
| Workbench | Diff visible, README en Review, respuesta final `item-6` visible y cero operaciones pendientes. Undo quedó deshabilitado. |
| Cierre | Un logout oficial y lectura posterior sin cuenta. Cerraron Workbench, el app-server y sus descendientes. Cero procesos focales restantes e inventario final vacío de Windows Sandbox. |

Dos comandos adicionales se conservaron con código 0 sin atribuirles
un significado funcional en la calificación. La edición se acredita por
sus bytes y el diff. El recibo registra una lectura de uso nativa y una
ventana principal observada, con la secundaria sin valor disponible.

### Recibos y revisión

Expediente local `notes/agent-runs/2026-12-02/f-live-rc5/run-be6650a6/`.
`guest-receipt.json` conserva el digest del paquete numérico redactado
`ee5de5e8c4bc94a0246720b88e0651897ed2d402586aac4336cb0ebeeb7090e7`.
`lifecycle.log`, `host-final-inventory.json` y `audit-live.log` conservan
los controles de seguridad y limpieza. Los controles de consentimiento
y confirmación de ámbito devolvieron 0.

El wrapper `tools/agent/run_monitored.py --label f-live-rc5 --review-after
60 --hard-timeout 7200 -- pwsh.exe -NoProfile -File
notes/agent-runs/2026-12-02/f-live-rc5/run-guest.ps1` devolvió 0.
El watcher registra el rechazo transitorio de la primera consulta al
broker durante el arranque, seguido del canario correcto. Inno, el
actor, el coordinador y la auditoría devolvieron 0. El log de supervisor
es `notes/agent-runs/2026-12-02/f-live-rc5_110551.log`.

La revisión independiente fue favorable al ensayo y al cierre técnico
consolidado. Recalculó el digest de los 169 campos redactados y verificó
72 controles, incluidos el presupuesto único, la correlación de los ítems
3, 4 y 5, los efectos en disco, MXC y el logout. El dictamen se conserva
en `independent-review.md` del mismo expediente.

Los antecedentes RC1–RC4 y los límites del PASS offline se conservan.
Se reutilizaron los resultados de D1/D2, transición, ciencia,
notebooks y proveedores sintéticos ya aceptados por el autor.

**Puerta F — TECHNICAL PASS / AUTHOR APPROVED.**
La firma y las condiciones definitivas de distribución quedan como
decisiones de la Puerta G. D2 RC5 conserva el estado `NotSigned`.
