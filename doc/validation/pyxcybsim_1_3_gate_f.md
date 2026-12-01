# Puerta F · Construcción y calificación instalada de PyxCybSim 1.3.0

## Dictamen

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
