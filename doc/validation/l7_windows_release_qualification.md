# Calificación L7 del producto instalado en Windows

Campaña del 14 de noviembre de 2026. GitHub `main` devolvió
`9186bb64c832d91c04bb79b18e7b70dc66c80660` con `git ls-remote origin refs/heads/main`.
El candidato local RC4 procede del commit
`d7b78e6cf1980a2235e6d37d7c65837faf4bf4d6` de `codex/l7-installed-product`.
La calificación abarca el producto preagéntico. La etapa de publicación
requiere aprobación posterior del autor.

## Candidato y autoridad de los recursos

La fuente del catálogo científico sigue siendo la receta
`core/llm/prompt_manifest.py` con sus fuentes registradas en `.github/`.
`manage_prompt_projection.py --check` verificó revisión, receta, familias,
cuerpos y composición. L7 añadió la declaración del JSON a la rueda.
El catálogo instalado presenta versión `l5-1` y revisión de fuentes
`31af5560b987f74aba4cde91bc50bfbb36088577`. El SHA-256 del JSON es
`9233b45276903f6af8a4b3028a5772e1f741d27c1f1e1adf62fb8a9e99bc8139`.
El pin y la proyección se verifican desde la aplicación instalada. Los prompts
aportan instrucciones de texto. Las autorizaciones y la ejecución están
controladas por los servicios existentes.

RC4 reutilizó la resolución de ruedas de RC1 registrada y verificada en
RC2 y RC3.
Las entradas revisadas y las dependencias Conda tienen recibos separados.
La instalación D2 se compila desde un árbol nuevo extraído del ZIP D1
identificado por SHA-256. Los ZIP de RC2 y RC3 tienen huellas distintas.
La comparación de componentes nativos (`.dll`, `.pyd`, `.exe`, `.dat`,
`.fmu`) dio 704 archivos con hashes idénticos. Esta comparación comprueba
el subconjunto indicado, mientras la identidad reproducible del payload
instalado se controla con el verificador D1/D2 por separado.

El ZIP D1 RC4 tiene 257.932.705 bytes, con SHA-256
`ee54a24d651838b58c565e4c484a0666a7ad0282b3b80de12625a3cb1b66df26`.
D2 RC4 tiene 178.979.554 bytes, con SHA-256
`eb5480405074d6aebcfe6a54aadc9ca2ddcd9d5852c97c628dc573bca7e5294f`.
El fixture de actualización 1.1.99 conserva el payload del candidato y
tiene SHA-256 `863ab08fca8f3b1981f071bf4fa0c8e32f2a9cc4e93ae2af1b40bf7f1915b901`.
La rueda de la aplicación `pyxcybsim-1.2.0-py3-none-any.whl` tiene SHA-256
`6d5a7346ffc208c7c62989948991833b8e5d45d88ac9c3e14dcb26f7b7dcede6`.
El pin Python tiene SHA-256
`164b1a29be8d16ca780f42c09561e9268d43bb4d31b8933ef01414ea6266b36a`.
La huella SHA-256 de `resources/help/index.json` es
`61263bf036accac4903e8e7dbd9d28bf0798bb1be676c8464c9e78ef1ee74f4b`.
La identidad de los módulos de aplicación y sus dependencias entre RC3 y
RC4 se volvió a comprobar sobre los ZIP. Coinciden 19.762 de 19.778 archivos,
295 de 295 rutas de `app/core` y `app/gui` y 694 de 694 DLL, PYD y EXE.
Las 16 diferencias identificadas corresponden a procedencia, dos copias
de avisos y registros pip de archivos no entregados o avisos cambiados.
La comparación salió 0 en `l7_rc3_rc4_provider_identity_final_183434.log`.
Se conservó la evidencia real de RC3 con esta identidad verificada.

`build_release_candidate.py --candidate PyxCybSim-1.2.0-l7-rc4 --iscc … --runtime-lock dist/candidates/PyxCybSim-1.2.0-l7-rc3/wheels/runtime-wheels.json --upgrade-fixture-version 1.1.99`
salió 0. Los dos builds de Inno 6.7.3 salieron 0
(`release_PyxCybSim-1.2.0-l7-rc4_d2_compile_183526.log` y
`release_PyxCybSim-1.2.0-l7-rc4_d2_upgrade_fixture_183639.log`).
La entrada de Inno coincidió con los 19.778 archivos de D1 antes y después de
compilar (`release_PyxCybSim-1.2.0-l7-rc4_d2_input_equivalence_183752.log`, 0).
El inventario exacto salió 0 con 70 distribuciones, 906 archivos nativos o
binarios inventariados y 275 archivos de licencia/aviso
(`release_PyxCybSim-1.2.0-l7-rc4_d1_exact_inventory_183524.log`).

Se conserva RC3 como diagnóstico. Inno falló inicialmente por la ruta
de entrada larga y pudo compilar con alias temporal de entrada y salida real.
En Windows Sandbox RC3 instaló y verificó los 19.778 archivos más los dos
archivos propios de Inno. La prueba de actualización descubrió que el
registro de Inno descartaba la marca escrita dentro de su propia clave.
RC4 la almacena en una clave separada, vinculada al directorio, y el
desinstalador registra su retirada. El compilador de la ruta corta ya
forma parte del orquestador que generó RC4.

## Windows limpio

El invitado Windows 11 Enterprise 26100 de Windows Sandbox se ejecutó como
`WDAGUtilityAccount`, sin rutas de red por defecto, Conda o Python de usuario.
El directorio de resultados `l7-rc4-exact-windows-sandbox/` conserva las
huellas de las tres entradas y de las herramientas de calificación.
El harness de producto utiliza los entry points y servicios de la rueda
instalada con un proveedor de fixture inyectado desde la prueba externa.

- D1 verificó los 19.778 archivos y pasó el recorrido offline de Workbench,
  Assistant, selección de C3 y RAG, Python e IPython, ayuda y sus enlaces,
  PDF, rechazo remoto y cancelación. Qt Windows registró Light/Dark y
  escalas efectivas de 100 % y 125 %. También verificó los fallos cerrados
  del catálogo con bytes alterados y recurso ausente, restaurando la copia
  desechable entre pruebas.
- La instalación per-user del fixture, ambos rechazos con motivo comprobado,
  el upgrade compatible y la conservación de estado salieron 0. El fixture
  cubre la mecánica de una versión anterior con el mismo esquema. Falta la
  migración de esquemas históricos. La barrera rechaza instaladores
  heredados con registros de desinstalación incompatibles antes de escribir.
- En D2 instalado se verificaron los 19.778 archivos byte a byte. Los dos
  extras admitidos fueron `unins000.exe` y `unins000.dat`. La comparación
  no registró diferencias en archivos regenerables ni modificaciones en el
  payload. El estado sintético de proyecto, perfiles y personas, privacidad,
  referencia simbólica, caché e historial sobrevivió a la actualización.
- En D2, el Asistente real con fixture, Help, PDF, Python e IPython
  salieron 0, al igual que el arranque por el lanzador desde otro CWD y la
  comprobación de proyección ausente. Los recibos de prompts y ayuda
  coincidieron con D1. Se guardaron capturas Qt Light/Dark en ambas escalas.
- La desinstalación retiró archivos propios, accesos directos y registro de
  Inno. Se conservaron las huellas de exportación USER y de fuente de
  proyecto. Se verificó el borrado explícito de caché por ámbito. En el
  segundo ciclo, un archivo ajeno situado dentro de la instalación fue
  el único archivo restante. Todas estas comprobaciones salieron 0.
- La ejecución integrada registró 31 comprobaciones aprobadas y dos
  fallos de cierre del harness. El título nativo coincidía tanto para
  la pantalla de apertura como para la ventana principal. El recibo
  registró un cambio de HWND después de enviar `WM_CLOSE` a la ventana
  inicial. La prueba focal posterior verificó clase `Qt6112QWindowIcon`
  y estilo `0x96CF0000` antes de solicitar el cierre. Salieron 0 tanto
  Inicio como el arranque desde un CWD vacío alternativo y la desinstalación
  del invitado (`l7-rc4-native-launch-final/receipt.txt` y `exit.txt`).
  Los recibos combinados cierran los 33 casos técnicos del harness
  para los binarios RC4. El ciclo Qt nativo de
  diagnóstico con apertura y cierre interno salió 0
  (`l7_launcher_native_timer_diagnostic_184052.log`).

## Regresión

| Evidencia | Resultado y recibo |
|---|---|
| `install_editable.py --no-deps` | Salida 0, importación desde el worktree L7. `install_editable_174150.log`. |
| `manage_prompt_projection.py --check` | Salida 0, identidad y reproducibilidad. `l7_prompt_projection_174509.log`, repetida en el orquestador. |
| Núcleo e interfaces LLM, declarativas, mantenimiento de prompts y runtime | 2.146 aprobadas, 12 omitidas. `run_tests.py --scope sandbox --paths … --maxfail 0 --timeout 900`, salida 0, rutas completas en `pytest_sandbox_tests_test_runtime_detection.py_tests_test_model_spec_validator_units.py_tests_test_model_spec__181234.log`. |
| Ayuda, proyección y packaging | 157 aprobadas, salida 0 en `pytest_sandbox_tests_test_release_candidate.py_tests_test_l7_portable_resources.py_tests_test_license_audit_to_180812.log`. 23 casos focales del delta RC4, salida 0, QSettings intacto, `pytest_sandbox_tests_test_d2_installer_contract.py_tests_test_release_candidate.py_tests_test_installed_llm_ac_182951.log`. |
| GUI y MathJax focales | Primera regresión tras restaurar HTTPX, 3.057 aprobadas y 126 fallos, muchos por MiniRacer ausente en el entorno, `…175327.log`. El wheel aprobado restauró el renderer de entorno. Repetición nativa, 227 aprobadas y 9 fallos en casos UX1/UX2, `pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_tests_gui_test_assistant_matrix_rendering.py_t_181023.log`, salida 1. |
| Suite amplia | `run_tests.py --scope sandbox --maxfail 0 --timeout 2400`, `pytest_sandbox_all_testpaths_180207.log`. Salida 124 por límite de 40 minutos, con 115 fallos registrados antes de la terminación, incluida la primera serie previa a instalar MiniRacer. El watcher observó actividad CPU y tramos de escasa salida en los casos GUI largos. |
| Repetición amplia con MiniRacer | `run_tests.py --scope sandbox --timeout 1800`, `pytest_sandbox_all_testpaths_184402.log`, salida 1 con 602 aprobadas y un fallo antes del corte. El fixture confundía la prohibición de un comando por política con un error del parser de MathJax. Se precisó el test y sus cuatro casos salieron 0 en `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_185002.log`. |
| Estática | Ruff de archivos Python modificados, salida 0, `l7_final_ruff_183924.log`. Inspección del notebook, salida 0, `l7_notebook_inspection_175152.log`. |

La primera regresión detectó HTTPX 0.28.0. Se restauró el pin 0.28.1 y se
añadió MiniRacer 0.14.1 al entorno de desarrollo a partir de la rueda
verificada, con salidas 0 en `l7_restore_httpx_pin_175240.log` y
`l7_restore_renderer_fixture_180509.log`. El diff de L7 deja intactos los
módulos de la GUI bajo los tests que siguieron fallando. Esos casos contienen
expectativas obsoletas de widgets, textos o controles, o márgenes de
geometría de Qt que requieren confirmar contra el host y la versión.
La regresión amplia no se considera aprobada por los resultados focales.

## Límites de calificación nativa y redistribución

- **Renderizador.** MathJax/STIX Two 4.1.3, MiniRacer 0.14.1, V8 14.4.258.23,
  ICU y QtSvg 6.11.2. El SHA-256 del recurso gzip es
  `59be6dce3f379a0d0c7878a83fd812f7c0dc565ebfb45d1db20718feb34b0150`.
  El aislamiento observado limita procesos, memoria, plazo y el contrato
  de los datos que cruzan IPC. El riesgo pendiente es un fallo de seguridad
  nativo que ejecute código con el token del usuario. La prueba con un
  invitado sin red limita al invitado. El worker distribuido carece de una
  frontera de permisos de archivos y red tras compromiso. Esta puerta
  requiere una decisión técnica documentada y evidencia de contención o
  mitigación para el binario distribuido. Véase la
  [calificación UX2-M-R](assistant_ux2_m_r_mathjax_integration.md#l7-binary-distribution-gates).
- **Mantenimiento de binarios.** CPython embebido 3.12.7 es el insumo fijado
  por el builder previo. CPython publica correcciones posteriores para 3.12
  en fuente. Falta una ruta calificada de embebido Windows actualizado. Para
  V8/ICU se conocen la rueda y las huellas binarias, falta identificar el
  commit y los parches exactos del build. Qt 6.11.2 incluye las correcciones
  QtSvg aplicables a CVE-2026-6210 y CVE-2026-8168 según los avisos. Qt Network
  se entrega y tiene una alerta posterior (CVE-2026-116337). Falta cerrar su
  aplicabilidad y servicio en el producto. Cada actualización requiere
  nueva huella y regresión, incluidos offline, QtSvg y lifecycle.
  [CPython 3.12.16](https://www.python.org/downloads/release/python-31216/) ·
  [QtSvg CVE-2026-6210](https://www.qt.io/blog/security-advisory-type-confusion-and-heap-buffer-overflow-vulnerability-in-qt-svg-marker-handling) ·
  [QtSvg CVE-2026-8168](https://www.qt.io/blog/security-advisory-cve-2026-8168) ·
  [Qt Network CVE-2026-116337](https://www.qt.io/blog/security-issue-cve-2026-116337).
- **Sustitución Qt.** En una extracción independiente de RC2, se ejecutó
  desde un CWD ajeno al checkout y un PATH del sistema antes y después de
  sustituir Qt/PySide6/Shiboken 6.11.2 por 6.11.3. Workbench, Help,
  Assistant y MathJax pasaron con ambos conjuntos. Los hashes de QtSvg
  cambiaron y el ZIP conservó su huella. La identidad nativa de los
  candidatos se verificó posteriormente. `l7-qt-replaceability_181606.log`, 0.
- **Licencias y avisos.** La herramienta inventaría los archivos reales,
  incluidos aquellos que proceden de paquetes Conda y no tienen un
  `dist-info` completo. La revisión técnica identifica textos de PyFMI y
  Assimulo en `licenses/conda`, el término alternativo BSD para OMPython
  4.1.0 y la alternativa FTL para FreeType en Matplotlib. Restan las
  fuentes correspondientes y textos aplicables de Qt/PySide y los demás
  componentes LGPL, las obligaciones de los archivos modificados MPL de
  certifi si se modifican, y el cotejo de avisos de V8/ICU, PDFium y FMU.
  **LEGAL REVIEW REQUIRED** para el alcance de redistribución de los DLL
  Microsoft UCRT/VC del cierre Conda, y para aprobar el mecanismo de
  suministro de fuentes LGPL junto con los binarios concretos. El
  compilador local identificado es Inno Setup 6.7.3 en modo no comercial.
  Confirmar sus condiciones si cambia el uso de la herramienta de build.
  [Obligaciones de Qt](https://www.qt.io/development/open-source-lgpl-obligations) ·
  [OMPython 4.1.0](https://github.com/OpenModelica/OMPython/releases/tag/v4.1.0) ·
  [Inno Setup](https://jrsoftware.org/inno-setup/documentation/topic_purchase.htm).

## Matriz de proveedores

| Ruta seleccionada | Evidencia y disposición |
|---|---|
| LOCAL generación | **PASS**, D1 RC3, CPython 3.12.7, HTTPX 0.28.1 y Ollama 0.40.7 local sin cloud. `phi4:latest`, digest `ac896e5b8b34a1f4efa7b14d7520725140d5512484457fab45d2a4ea14c69dba`, `POST /v1/chat/completions`. La pregunta anclada en el fixture devolvió 42, una cita válida y una sola tentativa con 1.839 tokens de entrada y 55 de salida. Coste de cómputo desconocido. |
| LOCAL embeddings | **PASS**, misma identidad D1 y Ollama. `nomic-embed-text:latest`, digest `0a109f422b47e3a30ba2b10eca18548e944e8a23073ee3f3e947efcf3c45e59f`. `POST /v1/embeddings` para documento y consulta, 768 dimensiones, recuperación por coseno 0,895008. Tokens y coste no informados. |
| CLOUD generación | **PASS** en el backend de la revisión RC3, OpenAI SDK 2.44.0, HTTPX 0.28.1, `gpt-6-luna`, `POST /v1/responses`. La generación híbrida devolvió 42 y una cita tipada con 1.837 tokens de entrada y 78 de salida. El SDK es un requisito opcional para la ruta instalada. |
| CLOUD embeddings | **PASS** en el mismo backend, `text-embedding-3-small`, `POST /v1/embeddings`. Una petición, vector de 1.536 dimensiones. El adaptador omite el uso y el coste real. |
| HYBRID de extremo a extremo | **PASS** en el backend de la revisión RC3. Embeddings LOCAL de documento y consulta, recuperación y generación CLOUD con una cita válida. Una ejecución inicial alcanzó el límite de 64 tokens y devolvió un resultado incompleto. La siguiente obtuvo autorización nueva y un tope de 192 tokens. |

Recibos `l7_local_real_d1_rc3_budget192_181207.log` (0),
`l7_cloud_authorized_cloud-embedding_181954.log` (0),
`l7_cloud_authorized_hybrid_182003.log` (1, control de límite) y
`l7_cloud_authorized_hybrid-budget192_182135.log` (0). La autorización y la
credencial proporcionada por el autor precedieron tres llamadas cloud.
Las dos generaciones sumaron 0,0004381 USD estimados. El coste del embedding
y el importe facturado se desconocen. El SDK no forma parte del D1 base.

## Alcance de revisión

Se inspeccionaron `AGENTS.md`, las instrucciones de Copilot, la guía de
agentes, el ciclo documental, el prompt de ejecución y las secciones L7,
11, 32 y los cierres posteriores de la hoja de ruta. También A‑P0, C3,
licencias/distribución, capa operativa, UX2‑M‑R, los builders y validadores en
`packaging/` y `tools/agent/`, la proyección en `core/llm/`, recursos y servicio
de Help, `pyproject.toml`, las declaraciones de entorno, avisos y toolchains.
Se inspeccionó el notebook histórico con su wrapper (0), sin ejecutarlo.

El diff se limita al empaquetado, herramientas de desarrollo, validación y
documentación. Se preservan las declaraciones científicas, unidades, orden
de estados y entradas, observables, orientación LTI, dosis, eventos, solver,
muestreo, métricas, datasets y fronteras Modelica/FMU/R/PKNCA. Se mantienen
UX3, C3 y el control de autorizaciones del Assistant.
`RDX3-RESULT-PROVENANCE-01` conserva su propio alcance abierto.

La revisión independiente de GPT‑6 Astra con esfuerzo máximo detectó dos
problemas materiales en el ciclo del instalador y la herencia del registro
de borrado de Inno. RC4 limita las actualizaciones en sitio a instalaciones
registradas con la marca de seguridad y archivos compatibles. El
desinstalador usa sus registros de propiedad. El dictamen focal de RC4 no
identificó hallazgos mayores o críticos restantes en instalación desde cero
y actualización de la generación corregida. Este dictamen es sobre las
fuentes, la calificación en host se registra por separado.

## Puertas exactas de la sección 11

En las filas cuyo estado requiere más evidencia, el cierre técnico de L7
permanece bloqueado. `release-candidate.json` y los logs se conservan bajo
`dist/candidates/PyxCybSim-1.2.0-l7-rc4/` y
`notes/agent-runs/2026-11-14/`. Cada recibo conserva el comando y el código
de salida. Las observaciones de RC3 se usan únicamente cuando se indican
explícitamente o se demuestra la equivalencia de las entradas pertinentes.

| Puerta exacta | Estado y evidencia |
|---|---|
| core contract tests PASS | **PASS focal**. Wrapper `run_tests.py --scope sandbox --paths` con las rutas explícitas de núcleo LLM, proyección, detección de runtime y DSL que figuran en `pytest_sandbox_tests_test_runtime_detection.py_tests_test_model_spec_validator_units.py_tests_test_model_spec__181234.log`. Salida 0, 2.146 aprobadas, 12 omitidas, una deseleccionada. |
| fake-provider deterministic tests PASS | El núcleo focal pasó. La prueba producto emplea el servicio instalado y un backend fixture inyectado desde un harness externo. Comprueba que el fixture no abre sockets ni ejecuta ciencia. |
| scientific/declarative boundaries PASS | Evidencia focal anterior, más el harness D1 de frontera Modelica/FMU/R. FMU real con PyFMI/FMPy. OpenModelica y R/PKNCA ausentes del invitado, diagnóstico de disponibilidad correcto. |
| privacy/data-egress contract PASS | La regresión focal verifica políticas, caché, autorizaciones y estado. El harness instalado comprueba rechazo remoto y recuperación tras cancelación. Los únicos despachos reales cloud fueron los recuentos autorizados de la matriz. |
| provenance/RAG contract PASS | Núcleo focal, tres etapas de RAG en producto, selección C3 y PDF y ensayos reales LOCAL/HYBRID. La obligación separada de procedencia de productores sigue abierta. |
| selected provider capability qualification PASS | **PASS** en las rutas seleccionadas. Véase matriz y recibos de identidades. |
| exact shipped dependency inventory PASS | Inventario estático de D1 y correspondencia con D2 según la validación de payload. Los recibos identifican ruedas, licencias, DLL y materiales de compilación. |
| licensing/distribution audit PASS | **BLOQUEADA**. Faltan fuente correspondiente, obligaciones de redistribución y cierre técnico de servicing. Alcance concreto en «Límites de calificación nativa y redistribución». |
| third-party notices/manifests PASS | **PARCIAL**. Avisos actualizados según el inventario, con textos y fuentes correspondientes aún por reconciliar. |
| D1 portable acceptance PASS | **PASS en Windows Sandbox**, RC4, extracción, Workbench Windows, Help y recursos, flujo determinista, interfaces nativas y pruebas de prompts ausentes/alterados, salidas 0. |
| D2 installer/payload-equivalence acceptance PASS | **PASS en Windows Sandbox**. Compilación, instalación, actualización compatible, rechazos, equivalencia exacta, inicio y cierre desde ambos puntos de entrada y desinstalación. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | **PASS técnico de Help**. Se verificaron rueda, D1, D2 y navegación real. La aceptación del autor de esta revisión sigue pendiente. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | Artefactos locales preparados con recibos. La aceptación del autor de estos binarios sigue pendiente. |
| installed LLM workflow acceptance PASS | **PASS para el flujo determinista instalado**. Python nativo, IPython y Workbench pasaron con el intérprete entregado, desde otro directorio y sin Conda. Cloud se calificó con el SDK opcional desde el entorno de desarrollo correspondiente. |
| user-state lifecycle acceptance PASS | **PASS en alcance del fixture**. Perfil, persona, privacidad, referencia, historial, caché y fuente de proyecto sobrevivieron upgrade y uninstall. Se verificaron borrado explícito y protección del archivo ajeno. La migración entre esquemas de dos versiones publicadas requiere su propio fixture histórico. |
| documentation/toolchain guidance PASS | README conciso, [procedimiento Windows](../operations/release_candidate_windows.md), Help del Asistente y `INSTALL-TOOLCHAINS.md` describen el producto y los prerrequisitos de Python/IPython, perfiles y proveedores. `check_notes_lifecycle.py` salida 0. |

## Disposición

**L7 — PARTIAL / QUALIFICATION BLOCKED.** Restan la regresión amplia
tras la corrección focal, disponibilidad y oferta de fuentes correspondientes
y auditoría de licencias y avisos de los binarios exactos, mantenimiento
de seguridad de los binarios, y resolución del aislamiento de archivos y
red ante un compromiso nativo del worker. La prueba de actualización
compatible empleó un fixture con el mismo esquema de estado actual.
El autor aún debe realizar la revisión manual y aprobar expresamente el
producto antes de distribuirlo. Los commits posteriores a
`d7b78e6cf1980a2235e6d37d7c65837faf4bf4d6` documentan y mejoran la
calificación, la limpieza del alias y los fixtures. El ZIP y el EXE
congelados conservan la revisión de producto indicada.
