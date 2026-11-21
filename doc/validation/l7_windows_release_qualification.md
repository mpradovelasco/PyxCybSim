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

## L7-R1 · Calificación correctiva de RC4

**L7-R1 — PARTIAL / QUALIFICATION BLOCKED.** RC4 queda como referencia
técnica. La distribución, el cierre técnico de code-readiness y la revisión
manual del autor siguen pendientes.

### Reconciliación y efecto sobre el candidato

GitHub `main` devolvió `9186bb64c832d91c04bb79b18e7b70dc66c80660`
con `git ls-remote origin refs/heads/main`, salida 0. El worktree
`codex/l7-installed-product` empezó limpio en
`5f6b13590f8ed36b51447abdad0ee2ef2872c628`.
`release-candidate.json` identifica el build RC4 como
`d7b78e6cf1980a2235e6d37d7c65837faf4bf4d6`.
`Get-FileHash -Algorithm SHA256` confirmó las huellas exactas D1 y D2
en la sección de artefactos. El lock `wheels/runtime-wheels.json` conserva SHA-256
`7146059217abce45404678199dbcdc39b4969722bf134f4f953a5864b65e9647`.
La comprobación independiente incluyó las
81 copias de DLL Microsoft y los manifiestos, con salida 0 en
`l7-r1-native-redistribution_192156.log`.

| Cambio entre el build y el cierre inicial | Efecto |
|---|---|
| `4e5f6e9`: limpieza del alias temporal de compilación y de los harnesses | Orquestación y calificación posteriores al build. Los scripts modificados quedan fuera del wheel y el payload. |
| `d0124cf`: selector de ventana de prueba y fixture de MathJax | Automatización de Sandbox y tests del repo. El test comprueba por separado la instrucción prohibida `\input` y el error de TeX con `\notallowed`. Sin cambios en renderer, recursos o instalador. |
| `5f6b135`: roadmap y ledger | Documentación operativa excluida del wheel, D1 y D2. |
| R1: fixture modal, herramienta de migración histórica y documentos de validación | Cambios de evidencia. No cambian los bytes del producto, el lock, el catálogo, Help, los avisos incluidos ni el instalador. El prototipo Win32 está separado de producción. |
| Integración futura del lanzador, actualización de componentes o avisos que deban acompañar los binarios | Cambia el payload o su base de redistribución. Requiere un candidato con identidad nueva, calificación específica y D2 extraído del ZIP D1 verificado. |

`PyxCybSim-1.2.0-l7-rc4-portable-win64.zip` conserva SHA-256
`ee54a24d651838b58c565e4c484a0666a7ad0282b3b80de12625a3cb1b66df26`.
`PyxCybSim-1.2.0-l7-rc4-installer-win64.exe` conserva SHA-256
`eb5480405074d6aebcfe6a54aadc9ca2ddcd9d5852c97c628dc573bca7e5294f`.
El comparador de payload leyó el ZIP D1 congelado y el directorio nuevo
extraído para construir D2. La repetición estática R1 obtuvo salida 0 en
`l7_r1_rc4_d2_input_equivalence_193938.log`. En el invitado Windows Sandbox
coincidieron
19.778 archivos del payload y se admitieron `unins000.exe` y
`unins000.dat`, ambos propiedad del instalador. Estas comprobaciones
establecen identidad y equivalencia del payload. El historial de builds
en la sección inicial registra las diferencias entre compilaciones.

### Regresión y nueva evidencia

Los tres primeros intentos amplios se conservan en el acta. El original
`pytest_sandbox_all_testpaths_180207.log` terminó por plazo, salida 124.
En `184402` la suite llegó a 602 aprobadas y encontró una expectativa
obsoleta sobre la instrucción TeX. Se corrigió el fixture en `d0124cf`
y su prueba focal pasó. El primer intento R1 `191951` sí cargó el
runtime de MathJax. Se interrumpió en el diálogo modal de configuración
del almacenamiento tras más de cinco minutos sin completar un caso.
El wrapper registró salida 1 por terminación dirigida del proceso de
prueba, sin cambios en QSettings. El segundo intento confirmó que ambos
casos avanzan con gran lentitud después de otras pruebas GUI. El volcado
a 90 segundos muestra el diálogo modal activo y es diagnóstico, sin
cancelar la prueba. El fixture ahora programa el callback
desde la llamada modal de la instancia que abrió y la cierra si falla
una comprobación. Las aserciones de foco, geometría, Escape, tema,
residencia y preservación del estado se mantienen.

Entorno local Windows `om_env`, Python 3.12.16. `env_check.py` salió 0 y
confirmó el origen editable en el worktree. Recibo `l7_r1_environment_200909.log`.
Para las regresiones se acotaron a 1 los hilos de OpenBLAS, OMP, MKL y NumExpr para esa invocación.
La suite completa usa el marcador canónico `sandbox and not slow`.
Los comandos se ejecutaron con `conda run --no-capture-output -n om_env`.
Recibos bajo `notes/agent-runs/2026-11-14/`. Los logs de pytest incluyen
la selección exacta y el guard de QSettings.

La comprobación de enlaces a tutoriales lee dos capítulos externos
que PyxCybSim ignora en Git y que el checkout primario expone mediante
una junction. El test focal de enlaces salió 0 tras copiar al worktree
aislado dos entradas verificadas del checkout externo limpio
`cad0f20f7825455d9ce9c659abf77ec6ca3a34f7`. La copia se preparó antes
de llegar a este test en el intento completo. El origen se leyó sin
editarlo. El manifiesto de entradas está en
`l7-r1-sandbox-link-check-inputs.json` y el resultado focal en
`pytest_sandbox_tests_test_experimentspec_tutorial_examples.py_195444.log`.
La excepción nativa que se observó en un hilo sin marco Python en
el intento `180207` no se reprodujo con la importación de Core
aislada, salida 0 en `pytest_sandbox_tests_test_llm_assistance.py_195254.log`.

| Evidencia | Comando y resultado |
|---|---|
| Regresión amplia tras corrección modal | `python tools/agent/run_tests.py --scope sandbox --maxfail 0 --timeout 7200 --capture` con `PYTEST_ADDOPTS=-ra --durations=30 -o faulthandler_timeout=90`. Recibo `pytest_sandbox_all_testpaths_200601.log`. Salida de pytest y del wrapper 0. 6.721 aprobadas, 0 fallos, 19 omitidas, 36 deseleccionadas y 28 avisos. Pytest 1.242,71 s, ejecución monitorizada 1.361,407 s, cuatro revisiones de watchdog, QSettings intacto. |
| Iteración R1 intermedia | El intento `193601` superó ambos diálogos modales después de los volcados diagnósticos. Las expectativas previas de UX se reprodujeron. Salida 1, 8 fallos UX, 6.713 aprobadas, 19 omitidas y 36 deseleccionadas. Los ocho casos se reprodujeron y corrigieron en los fixtures. |
| Diagnóstico separado fuera de GUI | Mismo wrapper, `--timeout 3600 --capture` y `PYTEST_ADDOPTS=--ignore=tests/gui -ra --durations=20 -o faulthandler_timeout=90`. Salida 0, 5.229 aprobadas, 15 omitidas, 27 deseleccionadas. `pytest_sandbox_all_testpaths_195638.log`. |
| Diálogo Win/Qt, acoplado y flotante | Mismo wrapper, `--paths tests/gui/test_workbench_llm_secondary_views.py --timeout 180`, selector `storage_configuration_native_layout_keyboard_and_residency`. Salida 0, 2 aprobadas, 71 deseleccionadas. Recibo `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_193613.log`. |
| Aislamiento de los dos diálogos | Mismo wrapper y selector en `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_200549.log`. Salida 0, 2 aprobadas. Ejecutan las mismas aserciones en procesos Qt separados, con plazo de 120 s y recibo JUnit de la variante exacta. |
| UX1, UX2, Sources y jerarquía de acciones | Los 8 casos fallaron antes de alinear fixtures y pasaron después, `...200238.log` (1) y `...200441.log` (0). Las cuatro rutas completas dieron 139 aprobadas, una omitida por plugin Windows nativo, salida 0. El nombre completo del log termina en `test_workbenc_200503.log`. El caso de dock omitido pasó con `PYXCYBSIM_S3_QT_PLATFORM=windows`, salida 0 en `pytest_sandbox_tests_gui_test_workbench_llm_ux1.py_201149.log`. |
| Estado, prompts, packaging, instalador, Help y auditor de licencias | Wrapper sandbox con las 15 rutas explícitas del comando en `pytest_sandbox_tests_test_llm_profiles.py_tests_test_llm_history.py_tests_llm_history_codec.py_tests_test_193019.log`. Salida 0, 355 aprobadas y un aviso del plugin Dash. |
| Proyección autoral | `python tools/agent/manage_prompt_projection.py --check`, salida 0 en `l7_r1_prompt_projection_200254.log`. Conserva `l5-1`, revisión de fuentes `31af5560b987f74aba4cde91bc50bfbb36088577`, proyección `9233b45276903f6af8a4b3028a5772e1f741d27c1f1e1adf62fb8a9e99bc8139`. |
| Renderer actual, corpus y transporte | Wrapper sandbox con `tests/gui/test_assistant_matrix_rendering.py`, `test_assistant_scientific_rendering.py`, `test_assistant_scientific_transcript.py` y `test_assistant_progressive_rendering.py` en el mismo directorio. Salida 0, 141 aprobadas y un aviso de Dash. `pytest_sandbox_tests_gui_test_assistant_matrix_rendering.py_tests_gui_test_assistant_scientific_rendering.py_t_194209.log`. |
| Contención Windows | [Modelo de amenaza, resultados y disposición](l7_r1_renderer_containment.md). Viabilidad en copia; la ruta instalada sigue bloqueada. |
| Dependencias, fuentes y servicing | [Auditoría de los archivos exactos](l7_r1_native_redistribution.md). Inventario confirmado, 70 distribuciones, 906 archivos binarios y 275 textos de licencia/aviso. Puerta de distribución bloqueada. |

### Migración histórica y conservación

Los tags publicados `v0.1_alpha` y `v1.1.0` tienen fuentes disponibles
y carecen de binarios adjuntos en GitHub. Los recibos de instaladores
históricos en [el cierre anterior](../pre_metrics_distribution_book_closeout.md)
preceden al StateStore LLM y los artefactos allí registrados no se
encontraron en su ubicación local. El primer StateStore publicado
localizado es L1, commit `710bcd580cb93794e0705d5001d97353383e60ff`,
y escribe esquema 2. La inspección de la historia no encontró un
productor publicado del esquema 1. El fixture 1.1.99 de RC4
corresponde a un upgrade del instalador con esquema actual.

`tools/agent/qualify_historical_llm_state.py` fija los hashes de tres
módulos de L1, construye datos sintéticos con su implementación real,
usa el intérprete embebido RC4 para migrar USER 2→3 y vuelve a abrir
la restauración con L1. Conservó el archivo PROJECT byte por byte,
selección de perfil y persona, permisos restrictivos y la referencia
simbólica de credenciales. History quedó desactivado por defecto.
Una sustitución atómica fallida preservó el original y su copia.
Se verificaron el reintento, la restauración y la ausencia del valor
secreto sintético en las exportaciones. Recibos
`l7_r1_pinned_history_seed_193248.log`,
`l7_r1_pinned_history_migration_193251.log`,
`l7_r1_pinned_history_rollback_193253.log`, todos 0.
`l7_r1_pinned_history_rejection_193256.log` salió 1 como se esperaba al
usar el checkout actual como fuente histórica. El conjunto prueba la
migración de estado real y la recuperación. Se ejecutó la API de
StateStore del producto de forma expresa. El setup conserva los
archivos y Workbench pide confirmación al activar History antes
de migrar USER. La actualización in situ de
un instalador anterior a la marca de propiedad queda fuera de la
ruta segura del instalador RC4. Su prueba de rechazo está en el
harness original.

Una calificación focal repitió la migración con el intérprete de D2
RC4 instalado en Windows Sandbox 26100, fuera del entorno de
desarrollo, sin rutas por defecto. La instalación, migración y
desinstalación salieron 0. El registro de Inno confirma la retirada
de la instalación. Los hashes del USER migrado, la copia histórica,
PROJECT y el archivo sintético del proyecto permanecieron iguales
después de desinstalar. Los resultados y las huellas del invitado están
en `l7-r1-rc4-installed-migration/log/gate.log` y sus JSON
`installed-migration.json` y `uninstalled-historical-state.json`.
El comando fue
`notes/agent-runs/2026-11-14/l7-acceptance-harness/installed_history_migration.ps1 -Candidate dist/candidates/PyxCybSim-1.2.0-l7-rc4 -Fixture notes/agent-runs/2026-11-14/l7-r1-state-pinned -Output notes/agent-runs/2026-11-14/l7-r1-rc4-installed-migration`.

### Reutilización y ledger exacto de la sección 11

Las identidades D1 y D2 de esta sección aplican a las filas de producto.
Los resultados de persistencia histórica comparten el intérprete exacto
de RC4 y la procedencia L1 indicada arriba. Los casos del invitado
integrado se documentan en
`l7-rc4-exact-windows-sandbox/exit-codes.json`. El harness original
registró 31 salidas 0 y dos fallos en la selección de ventana.
`l7-rc4-native-launch-final/receipt.txt` registra las dos rutas
nativas recuperadas, ambas con salida 0, en el mismo D2.

| Puerta exacta | Estado y reutilización para RC4 |
|---|---|
| core contract tests PASS | **PASS.** Evidencia focal reutilizada y regresión R1 arriba. Las rutas de contrato y el código distribuido son los mismos. |
| fake-provider deterministic tests PASS | Conserva el PASS RC4 del flujo fake instalado D1/D2 con guard de red y de ejecución científica. |
| scientific/declarative boundaries PASS | Conserva la evidencia focal y de payload RC4, incluidas FMU real y detección de OpenModelica/R ausentes en el invitado. R1 no cambia esquemas científicos ni ejecución. |
| privacy/data-egress contract PASS | Conserva el rechazo de transmisión, cancelación, privacidad de estado y exportaciones. La frontera de egress por compromiso nativo del renderer sigue bloqueada en su puerta específica. |
| provenance/RAG contract PASS | Conserva la evidencia RC4 para Sources, C3, RAG y PDF. `RDX3-RESULT-PROVENANCE-01` sigue abierto, sin implementar y sin dispensa. |
| selected provider capability qualification PASS | Conserva LOCAL generación/embeddings de Ollama 0.40.7 y CLOUD generación/embeddings de OpenAI SDK 2.44.0 opcional, más HYBRID. El recibo `l7_rc3_rc4_provider_identity_final_183434.log` salió 0 y confirma código, runtime nativo, HTTPX y proyección equivalentes. Mismos contratos en R1. Se hicieron cero llamadas pagadas nuevas. |
| exact shipped dependency inventory PASS | Conserva el inventario exacto RC4. Auditoría estática R1 con identidades adicionales y revisión de atestaciones. |
| licensing/distribution audit PASS | **BLOQUEADA / LEGAL REVIEW REQUIRED** en fuentes LGPL y DLL Microsoft. También falta el cierre técnico de los avisos de seguridad de los binarios exactos. |
| third-party notices/manifests PASS | **PARCIAL**. Inventario reproducido. Falta cerrar la cobertura de Qt/PySide/Shiboken incluyendo Mesa, y la procedencia y avisos nativos detallados en R1-C. |
| D1 portable acceptance PASS | Conserva la aceptación funcional RC4 en Windows Sandbox, incluidas Light/Dark y 100/125 %, ausencia de Conda, recursos, rutas opcionales y controles de integridad. La contención nativa exige candidato nuevo y nueva validación. |
| D2 installer/payload-equivalence acceptance PASS | Conserva la equivalencia exacta RC4 y la evidencia de instalación, upgrade compatible, arranque nativo, rechazo legacy y desinstalación. Misma huella y configuración Inno. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | PASS funcional RC4 del Help empaquetado. Aceptación manual del autor pendiente. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | Artefactos congelados y evidencia local. Aceptación de distribución pendiente de las puertas bloqueadas y del autor. |
| installed LLM workflow acceptance PASS | Conserva Python e IPython nativos y Workbench RC4, cambio de directorio, sin runtime de desarrollo. Mantiene el alcance separado del SDK cloud opcional. |
| user-state lifecycle acceptance PASS | Conserva upgrade compatible, rechazo legacy y uninstall RC4. R1 añade la migración de datos del esquema publicado 2→3 y recuperación comprobada. La disponibilidad de un instalador anterior se documenta arriba. |
| documentation/toolchain guidance PASS | Conserva README, Help y guía de toolchains de RC4. Documentación R1 añade los límites de redistribución, el [smoke manual](l7_r1_manual_smoke.md) y el procedimiento histórico. |

### Repetición del candidato y pruebas antes de distribuir

El [procedimiento de Windows](../operations/release_candidate_windows.md)
describe la actualización de fuentes de prompt mediante `--report`,
revisión del diff, `--update` con la confirmación indicada para cambios
materiales y `--check`. El commit debe incluir fuente y proyección.
Para el siguiente candidato se conserva la orquestación
`build_release_candidate.py` con un nombre explícito sin usar,
`--iscc` y el lock de ruedas correspondiente. El orquestador verifica
D1 y extrae su ZIP para D2. Cada gate de seguridad, licencias, host
limpio y aceptación manual debe indicar la identidad final. Se reutiliza
la calificación de proveedores solo tras cotejar código, SDK, runtime
y contrato de perfil.

### Puertas R1 y decisión

- **R1-A Regresión completa.** **PASS.** Suite canónica completa sobre las pruebas del commit `867625b03ff2a3cf0aade17981fe2adda6ee539e`, con salida 0. Las omisiones preexistentes corresponden a 15 casos PDF de entorno, dos checkouts CybSim, un proveedor real y un caso de plugin nativo. PDF y rutas reales conservan la prueba del producto y sus recibos. El caso de dock pasó con el plugin nativo. Las 36 deselecciones proceden del marcador canónico.
- **R1-B Contención nativa. BLOQUEADA.** Estabilizar el lanzador y las
  ACL de recursos desde D1 y D2, comprobar fallos cerrados y correr
  la batería nativa y de red controlada. RC4 aún usa el token heredado.
- **R1-C Redistribución y servicing. BLOQUEADA.** Completar fuentes y
  licencias que correspondan, resolver `LEGAL REVIEW REQUIRED` con el
  alcance de los binarios Microsoft y el mecanismo LGPL, y calificar
  la versión corregida de los componentes afectados y los backports.
- **R1-D Migración histórica.** PASS para el esquema L1→RC4 y
  recuperación. Incluye D2 RC4 instalado en Windows Sandbox y conservación
  después de desinstalar. El repositorio carece de un instalador publicado más antiguo
  disponible y compatible para probar una actualización en sitio.
- **R1-E Producto instalado y aceptación manual.** Se conserva el
  PASS funcional atado a RC4. La corrección de R1-B y los cambios de
  payload de R1-C requieren un nuevo D1/D2 y una nueva calificación.
  Revisión manual del autor pendiente.
- **Revisión independiente, GPT‑6 Astra, esfuerzo máximo.** Identificó
  que la herramienta de migración podía etiquetar otro checkout como
  histórico. Se añadieron hashes y se repitieron los casos. Confirmó
  la validez de los resultados dentro del alcance observado y la
  clasificación bloqueada para RC4. El dictamen no califica un
  lanzador contenido que aún no forma parte del producto.

Permanece pendiente **LLM CODE-READINESS — AUTHOR APPROVED**. La rama
y los artefactos son locales. El alcance de R1 excluye A1, el programa
agéntico y Book Phase 10.

## L7-R2 — Contención nativa e inventario exacto

**L7-R2 — PARTIAL / QUALIFICATION BLOCKED.** RC6 sustituye el arranque
heredado del proceso MathJax/V8 por AppContainer sin capacidades y Job
atómico. Actualiza CPython, Qt/PySide6/Shiboken y pypdf. El
[informe de contención y calificación Windows](l7_r2_native_qualification.md)
fija la identidad de los artefactos, la revisión exacta de build, la
evidencia de Windows y la regresión. La
[auditoría de redistribución](l7_r2_native_redistribution.md) detalla
componentes, huellas, fuentes, reemplazo y mantenimiento.

RC4 permanece como referencia congelada. Se repitieron la comprobación de
fuentes de prompt, el build desde D1 verificado, las pruebas sobre el
intérprete embebido, la comparación de payload y las puertas del invitado
afectadas por los cambios. La evidencia de la rama R1 sobre la transición
del esquema histórico sigue identificada por separado. La proyección, el
contenido de la Ayuda y las capas científicas conservan su autoridad y
semántica. `RDX3-RESULT-PROVENANCE-01` permanece abierto, sin implementar
y sin dispensa.

Quedan pendientes la resolución de los avisos técnicos y la procedencia
de componentes indicados en la auditoría, la correspondencia de fuentes
y las decisiones **LEGAL REVIEW REQUIRED** sobre entrega LGPL y DLL
Microsoft. La [revisión manual del autor](l7_r1_manual_smoke.md) y la
aceptación de la distribución permanecen pendientes.

**LLM CODE-READINESS — AUTHOR APPROVAL PENDING**. Los commits y artefactos
son locales. El programa agéntico y Book Phase 10 permanecen pendientes.

### Ledger exacto de la sección 11 para RC6

Las puertas de binarios corresponden a la fuente, SHA-256 y comandos de
RC6 reunidos en [identidad y trazabilidad](l7_r2_native_qualification.md#identidad-y-trazabilidad).
Las pruebas de ruta instalada y de estado usan los recibos del
[invitado Windows](l7_r2_native_qualification.md#producto-y-contención-en-windows).

| Puerta exacta | Disposición para RC6 |
| --- | --- |
| core contract tests PASS | **PASS.** Evidencia focal de fuente, suite completa y contratos repetidos en ambos productos. |
| fake-provider deterministic tests PASS | **PASS.** Proveedor fake del arnés instalado con controles de red y de ejecución científica. Casos `d1-assistant` y `d2-assistant`, salida 0. |
| scientific/declarative boundaries PASS | **PASS** en el alcance ensayado. Las capas científicas permanecen iguales. Se repitió la prueba de compatibilidad PyFMI/FMPy, con FMU real, y se verificaron las fronteras externas del producto. |
| privacy/data-egress contract PASS | **PASS** para el contrato del Assistant. Rechazo de transmisión, cancelación, persistencia y límites de privacidad ensayados en el invitado. La contención nativa se comprueba en R2-S. |
| provenance/RAG contract PASS | **PASS.** Sources, C3, RAG y PDF repetidos con los binarios RC6, incluido el parser pypdf actualizado. Alcance de procedencia de productores conserva la limitación anterior. |
| selected provider capability qualification PASS | **PASS LOCAL** para generación y embeddings en D1 RC6. **PASS histórico aplicable al backend y SDK opcional** para CLOUD/HYBRID. La conexión cloud con el intérprete embebido RC6 queda sin calificar. Véase [proveedores](l7_r2_native_qualification.md#proveedores-y-reutilización). |
| exact shipped dependency inventory PASS | **PASS** de identidad. 70 distribuciones, 904 binarios y 285 avisos con el manifiesto SHA-256 indicado en la auditoría, verificado sobre el ZIP e instalador equivalentes. |
| licensing/distribution audit PASS | **BLOQUEADA.** Pendientes técnicos de correspondencia y derechos de redistribución reservados a revisión jurídica. |
| third-party notices/manifests PASS | **PARCIAL.** Manifiesto exacto y avisos ampliados. Quedan avisos Mesa/LLVM, atribución ICU y procedencias según la auditoría. |
| D1 portable acceptance PASS | **PASS funcional.** D1 exacto, cuenta estándar, Windows limpio, fuera del directorio del producto, recursos y Python embebido. |
| D2 installer/payload-equivalence acceptance PASS | **PASS funcional.** D2 exacto, 19.793 archivos idénticos, instalación sin red, upgrade y desinstalación. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | **PASS funcional** para Help instalado en los dos productos. Aceptación del autor pendiente. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | Artefactos locales y congelados. **BLOQUEADA para distribución** por las restantes puertas. |
| installed LLM workflow acceptance PASS | **PASS** para el flujo determinista con Workbench, Python e IPython, proyectos desechables y otro directorio. Los proveedores reales tienen su propia calificación. |
| user-state lifecycle acceptance PASS | **PASS** para los fixtures trazables. Incluye migración de datos 2→3, fallo atómico, preservación de proyecto, upgrade compatible, uninstall y borrado explícito acotado. |
| documentation/toolchain guidance PASS | **PASS.** Procedimiento canónico de prompt y release preservado. Se incorpora el arnés de seguridad, alcance de Windows y el [checklist manual](l7_r1_manual_smoke.md). |

| Puerta de seguimiento R2 | Disposición para RC6 |
| --- | --- |
| Regresión sandbox completa | **PASS.** 6.741 aprobadas, cero fallos, cuatro omitidas, 36 deseleccionadas, wrapper 0 y QSettings intacto. La [regresión](l7_r2_native_qualification.md#regresión-canónica) conserva el fallo inicial y su repetición con la misma fuente. |
| Contención nativa y mantenimiento de la semántica MathJax | **PASS** para la frontera comprobada. Prueba Win32 y WFP sobre D1/D2 exactos usando cuenta estándar. Captura de errores, recuperación, Light/Dark y 96/120 DPI con el corpus. |
| Correspondencia de fuentes y sustitución | Qt sustitución verificada. **BLOQUEADA** la correspondencia completa, avisos de Mesa/LLVM y sustitución comparativa de PyFMI/Assimulo. |
| Derechos de redistribución | **LEGAL REVIEW REQUIRED** para modalidad de entrega LGPL y copias de Microsoft UCRT/VC/OpenMP. |
| Mantenimiento de seguridad nativa | **BLOQUEADA.** Remediación pendiente de Expat y Qt Network. Falta correlacionar V8/ICU y PDFium con sus builds y avisos, además de la evaluación de alcance y actualización indicada para OpenSSL. |
| Migración histórica | **PASS.** USER 2→3 y PROJECT 2 con entrada L1 verificada y D2 arrancado tras instalación en invitado. El fixture de upgrade compatible queda identificado por otra huella. |
| Revisión independiente | **REALIZADA.** GPT-6 Astra, esfuerzo máximo, valida el alcance de contención y de los recibos exactos. Mantiene el bloqueo por redistribución y componentes nativos. |
| Aceptación manual del autor | **PENDIENTE** para los dos SHA-256 de RC6. |

## L7-R3 — Seguridad nativa y preparación de redistribución

**L7-R3 — PARTIAL / QUALIFICATION BLOCKED.** El método conservador
autorizado limita la nueva evidencia a revisión estática, avisos
oficiales, identidad de archivos y pruebas funcionales ordinarias.
Las pruebas OS de R2 conservan sus fechas, binarios y alcance.
Las verificaciones nuevas pendientes mantienen su condición obligatoria.

### Identidad y fuente

La rama comenzó limpia en
`7bbaa77b458fe3bc20c8bb17d409911283ef9914`, con `main` remoto
`9186bb64c832d91c04bb79b18e7b70dc66c80660` verificado. El único
commit entre la fuente de RC6 `2243128` y el cierre `7bbaa77`
modifica seis documentos. RC6 conserva sus bytes y los recibos de R2.
Los cambios R3 afectan construcción, dos módulos Expat de CPython,
FMI Library y 15 extensiones PyFMI, avisos, herramientas de auditoría
y documentación. Las capas científicas, contratos de Assistant,
prompts y Ayuda conservan su implementación.

RC7 quedó como preparación interrumpida. Su ZIP congelado se conserva,
con SHA-256 `24e52a3aaa6f71409c8b0f6dfa3c20cf1f1f01113b5c3294bcab6585255ce4d9`.
La revisión encontró tres afirmaciones incorrectas en los textos
entregados. Se corrigieron antes de RC8. El monitor de RC7 registra
`4294967295` por interrupción intencional, sin timeout. Carece de D2.

RC8 se construyó desde el árbol limpio
`b406ed87fc9d966a9b79a6abd2b1882f8c10b6ae`. Los registros
`release-candidate.json`, `portable-manifest.json` y
`shipped-dependencies.json` están en
`dist/candidates/PyxCybSim-1.2.0-l7-rc8/`.

| Artefacto | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc8-portable-win64.zip`, 254.278.810 bytes | `0cd6e012335ba164317d77e99a20b8d91f727f579670c5f1bf908b453bed782e` |
| `PyxCybSim-1.2.0-l7-rc8-installer-win64.exe`, 176.455.985 bytes | `c518bfdb589789c6b173aab9fc9b66ff997967aefd030d7ebf103f8f4d237c27` |
| Fixture compatible 1.1.99, exclusivamente para pruebas | `e3b3c292f7ea5c505dee2e1ac637da5a656a11f2caacf2b5c249498b7c3d1caf` |

El inventario exacto cuenta 19.749 archivos, 70 distribuciones, 857
archivos nativos y 288 avisos. Su SHA-256 es
`9fb9ca9dc9e07d7fcfbe702c910ce3f6531d0f70ced77f459cd160955e536b05`.
El [dossier de seguridad y fuentes](l7_r3_native_compliance.md)
documenta versiones, huellas, avisos, actualizaciones, conservación
de componentes y las preguntas jurídicas por resolver.

### Evidencia de construcción y pruebas focales

Los comandos se ejecutan en este worktree con `om_env`. Los logs
anteriores a medianoche están en `notes/agent-runs/2026-11-15/`.
Los siguientes recibos de producto están en `notes/agent-runs/2026-11-16/`.

| Comando o puerta | Resultado y recibo |
| --- | --- |
| `run_monitored.py --label l7_r3_rc8_build --review-after 300 --hard-timeout 5400 -- python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-l7-rc8 --iscc <ISCC.exe> --cache dist/l7-r3-build-cache --runtime-lock dist/l7-r2-runtime-lock/runtime-wheels.json --upgrade-fixture-version 1.1.99` | Salida 0. `l7_r3_rc8_build_235947.log`, 724,891 s. Todas las etapas requeridas salieron 0. El `/?` de Inno salió 1, con banner reconocido y estado PASS de preflight. El compilador tiene SHA-256 `0a8757031b33777e4c9cbffee40f11a5062b36d25cbe144c1db73b6102b80ad7`. |
| Proyección canónica `manage_prompt_projection.py --check` | Salida 0 en el build. `release_PyxCybSim-1.2.0-l7-rc8_prompt_projection_235947.log`. Proyección `l5-1`, fuente `31af5560b987f74aba4cde91bc50bfbb36088577`, JSON y pin `9233b45276903f6af8a4b3028a5772e1f741d27c1f1e1adf62fb8a9e99bc8139`, once familias. |
| `python packaging/installed_llm_acceptance.py --report <recibo>` con el intérprete D1 | Salida 0, `release_PyxCybSim-1.2.0-l7-rc8_d1_product_000745.log`, `d1-product.json`. Orígenes bajo `app/`, otro CWD, UI Windows, fake-provider, Help, prompts y renderizado ordinario. |
| Cotejo estático RC6→RC8 | Salida 0, `l7_r3_rc6_rc8_identity_final_001351.log`. 19.703 archivos iguales, 41 modificados, cinco añadidos y 49 retirados. Conserva el fallo anterior del clasificador de API sets en `001219`, corregido para usar el origen UCRT registrado. |
| Biblioteca estándar | Salida 0, `l7_r3_stdlib_identity_001527.log`. Los 599 miembros son idénticos, con contenedor ZIP diferente. |
| `l7-r3-native-exact-d1.py <RC8>` | Salida 0, `l7_r3_rc8_exact_d1_native_001010.log`, 191,578 s. Inventario completo, Expat 2.10.0, UCRT de System32 y FMU Ryu conocida, 2.431 variables, PyFMI/FMPy en ambos órdenes y carga del DLL FMI. |
| `l7_local_new_runtime.ps1 -Candidate PyxCybSim-1.2.0-l7-rc8` | Salida 0, `l7_r3_rc8_local_real_001408.log`. Ollama 0.40.7, Phi4 y Nomic existentes, generación, embeddings y recuperación con contenido ORION sintético. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 600 --capture tests/test_d4a_shipped_pip_contract.py tests/test_l7_portable_resources.py` | 23 aprobadas, salida 0, `pytest_sandbox_all_testpaths_235925.log`. Se conserva el fallo `235848`, una expectativa histórica que exigía borrar rpy2 añadido. Se alineó con la conservación que implementa Inno. |
| Entorno y origen | Salida 0, `l7_r3_environment_origin_001156.log`. CPython 3.12.16 de `om_env`, importación desde el worktree, cero fallos requeridos. Ruff opcional ausente. |

### Producto Windows y alcance conservador

El primer invitado limpio pasó **27/27** entradas, salida 0, en
305 s. Comando `run-l7-r3-functional.ps1 -Candidate
dist/candidates/PyxCybSim-1.2.0-l7-rc8 -Output <nuevo> -Mode functional`.
El monitor `l7_r3_rc8_functional_001518.log` y el directorio
`l7-r3-rc8-functional/` conservan cada comando, salida y recibo.
Ambos están bajo las notas del 16 de noviembre.

Incluye D1 y D2 de las huellas indicadas, cuenta de prueba Windows,
arranque limpio, otro directorio, Inicio, cierre WM_CLOSE, Assistant,
Help, prompts, Python/IPython, C3, RAG y PDF. El corpus ordinario
renderizó 22 expresiones en cada producto, con Light/Dark y escalas
100/125. Se verificaron el upgrade compatible del fixture, la
migración histórica ordinaria 2→3 y la conservación del estado y
proyecto externos después de desinstalar.

El verificador de payload encontró **19.749/19.749 archivos iguales**.
Los archivos del desinstalador `unins000.exe/dat` pertenecen a Inno
y se registran aparte. Los gates anteriores de red, procesos,
archivos, entradas manipuladas y fallos forzados están excluidos de
esta nueva ejecución por el método autorizado. El archivo
`qualification-omissions.json` los enumera con
`counted_as_pass=false`.

El segundo invitado terminó con **13/13** entradas, salida 0, en
118,891 s, con el mismo driver y `-Mode transition-sdk`. El monitor
`l7_r3_rc8_transition_sdk_002036.log` y
`l7-r3-rc8-transition-sdk/` registran instalación de RC6, datos
sintéticos, desinstalación normal de RC6 e instalación de RC8.
Los cuatro recibos de hashes de usuario/proyecto antes y después son
iguales. Se verificó la equivalencia de los 19.749 archivos
instalados antes de extender la copia con el SDK opcional.

Los SHA-256 de los dos `exit-codes.json` son
`1b6d4fb07c4add4ff1d9d3fae65b6342483d550cd30bf7b99264511ec0776cbe`
y `14e690cce3ba578aed220b8c32a2c646d357d96b8944411936ef31131ed2768b`.
La lista de omisiones tiene SHA-256
`8336e6ff7f8850eb93f9763237b7a08ac870aef7ee9983638ebf01fb7304070b`.
La [prueba del SDK](l7_r3_embedded_provider.md) conserva el alcance
offline de CLOUD/HYBRID y la solicitud real pendiente. Los dos
invitados se cerraron antes de la regresión de desarrollo.

### Regresión canónica con reuso del caso OS

Se ejecutó desde la revisión
`84653887a054da4c3e21d50b11929a74be2310be`, que añade documentación
a la fuente de build `b406ed8`. Se usó CPython 3.12.16 de `om_env`,
pytest 9.2.0, hilos BLAS/OMP/MKL/NumExpr/VECLIB/BLIS fijados a uno y
`PYTEST_ADDOPTS=-ra --durations=30 -o faulthandler_timeout=90`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --timeout 7200 --capture -- -k "not test_native_worker_memory_limit_and_input_egress"
```

Resultado **6.746 aprobadas, cero fallos, cuatro omitidas,
37 deseleccionadas, 28 warnings**. El proceso de pytest salió 0,
el wrapper salió 0 y `QT_SETTINGS_GUARD=UNCHANGED`. El resumen
de pytest registra 1.677,82 s y el monitor registra 1.810,172 s,
incluido el cierre del intérprete.
Log `notes/agent-runs/2026-11-16/pytest_sandbox_all_testpaths_002637.log`.
El directorio conserva las dos instantáneas QSettings y los recibos.

Las 36 deselecciones originales corresponden al marcador canónico.
La adicional es el caso OS cuyo reuso autoriza el método conservador.
Su resultado PASSED en R2 está en
`pytest_sandbox_all_testpaths_211017.log`, con el código del
test/helper, configuración y conftests iguales y mismo intérprete
y plugins declarados. La cobertura se presenta mediante ambas
ejecuciones. El driver anunció inicialmente una cautela sobre
repetición completa. La revisión final precisó la validez del
reuso y evita convertir aquella cautela en otro requisito.

Las cuatro omisiones son el smoke local que requiere URLs de
entorno, la reserva de ancho dependiente de docking nativo y dos
casos que requieren un checkout CybSim ausente. LOCAL real y
los recorridos nativos tienen los recibos de producto separados.
No se incorpora un checkout externo para alterar el alcance de
esas pruebas.

### Reutilización de RC6

| Alcance RC6 | Cambios y disposición R3 |
| --- | --- |
| AppContainer, SID/capacidades, Job previo al arranque, DACL y broker | **PASS por reuso trazado.** Fuentes idénticas y verificaciones del proceso antes de `ResumeThread`. Los módulos XML cambiaron después de la frontera impuesta. La revisión final confirmó que ese cambio preserva la aplicabilidad de las pruebas OS de R2. No se ejecutan nuevos experimentos. |
| V8/ICU, PDFium, Qt y MathJax/STIX | Objetos y política conservan sus hashes. Se reutilizan los corpus y las pruebas pertinentes de R2. Las brechas de procedencia y los riesgos de sus avisos permanecen explícitos en la [matriz](l7_r3_rendering_provenance.md). |
| Científico, C3, RAG y PDF | Código de producto conservado. Se repiten los recorridos funcionales en RC8 y el cierre FMI modificado con una FMU conocida. `RDX3-RESULT-PROVENANCE-01` sigue abierto, sin implementar y sin dispensa. |
| Prompts y Help | Recursos idénticos. Se verifica carga real en ambos productos y la proyección y catálogo desde el intérprete entregado. |
| Python/IPython y estado | Se repiten los recorridos ordinarios de producto, migración histórica y ciclo de instalación con estado desechable. |
| Proveedores | LOCAL repetido con D1 exacto. CLOUD/HYBRID históricos conservan su alcance de desarrollo. El SDK opcional tiene evidencia offline separada. La ruta real embebida continúa pendiente de autorización y ejecución. |
| Sustituibilidad Qt y PyFMI/Assimulo | R2 y el ensayo R3 anterior aportan reemplazos funcionales trazados. La correspondencia completa de fuentes, configuración y entrega queda sujeta a la revisión específica. |

### Puertas de seguridad y decisiones externas

Expat 2.10.0 y la extracción de rutas FMI tienen fuentes y builds
locales identificados. Se mantienen **OPEN / BLOCKING** Qt Network,
la exposición general QDom señalada y el cotejo del lector minizip.
V8/ICU, PDFium y STIX conservan los límites de procedencia y las
disposiciones por aviso del dossier. La ausencia de una prueba nueva
permanece **NOT VERIFIED / QUALIFICATION PENDING** cuando corresponde.

La fuente local y el archivo del proveedor se distinguen del
corresponding source completo para todos los binarios. **LEGAL REVIEW
REQUIRED** para modalidad de entrega LGPL, derecho habilitante de
redistribución Microsoft, las 20 imágenes de ruedas con diferencias
de firma y la copia renombrada de pandas. Se conserva la titularidad
de esas decisiones en el distribuidor y su asesoramiento cualificado.

Los recibos anteriores al ajuste conservador permanecen como evidencia
histórica. La nueva ejecución excluye los experimentos OS y los
disparadores de vulnerabilidades. La revisión independiente GPT‑6
Astra con esfuerzo máximo encontró y cerró tres defectos de los
documentos entregados. Mantiene las brechas técnicas y jurídicas.

### Dossier de fuentes y redistribución

`dist/l7-r3-redistribution-evidence/PyxCybSim-1.2.0-l7-rc8-source-compliance-v2.zip`
contiene 108 materiales indexados y tres índices del paquete,
1.102.439.719 bytes, SHA-256
`9987c81f5034e7418395ec86e1c31cb5248763c00effdcb6858556b5d4221e10`.
Asocia las dos identidades binarias con inventario completo,
correspondencias de componentes y fuentes, recetas, parches, avisos,
matrices de seguridad y redistribución y revisión independiente.

Se preparó con `tools/agent/build_release_compliance.py --candidate-dir
<RC8> --materials . --recipe <RC8-material-index.json> --out <dossier.zip>`.
El driver local `l7-r3-build-dossier.ps1` verificó las fuentes y
ejecutó la primera versión. `l7-r3-build-dossier-v2.ps1` añadió el
`LICENSE` BSD propio, igual al del payload, y precisó el reuso de
evidencia en el snapshot de la auditoría. Ejecutó dos construcciones
independientes de v2.
Ambos ZIP son idénticos por SHA-256. Recibo
`l7_r3_rc8_compliance_dossier_v2_005933.log`, salida 0.
El índice v2 tiene SHA-256
`042248bd2e70c92cd495cf58d264140c7c0a180e8752479e34303ad04f52d26b`.
La reproducibilidad comprobada se limita a este dossier y a los dos
módulos Expat ensayados previamente. La reproducibilidad byte a byte
del D1/D2 completo permanece sin establecer.

La primera versión permanece íntegra, 107 materiales y tres índices,
SHA-256 `16c4610d31bddeb19f18b9f5bb433e9c83f78a90b8425820cc149e48682118dd`.
La revisión señaló que faltaba acompañar el código propio con la
licencia BSD íntegra. La corrección solo afecta al paquete de evidencia.
RC8 conserva sus dos artefactos y huellas.

El dossier excluye ISO, instaladores Microsoft y paquetes binarios de
investigación. Contiene fuentes de versión exacta, los materiales
correspondientes disponibles y las carencias identificadas.
El snapshot documental incluido conserva su fecha y sus hash.
La calificación posterior se conserva en este ledger y en el acta
final independiente, sin modificar aquel ZIP.

### Ledger exacto de la sección 11 para RC8

Las filas de producto usan la fuente `b406ed8` y los dos SHA-256 de
RC8 indicados arriba. Los resultados de desarrollo añaden su propia
revisión, comando y logs. Las condiciones técnicas, jurídicas y de
aceptación del autor mantienen decisiones independientes.

| Puerta exacta | Disposición y evidencia |
| --- | --- |
| core contract tests PASS | **PASS** con backend conservado, regresión R3 de 6.746 aprobadas y caso OS R2 reutilizado con su correspondencia trazada. Cada ejecución conserva su revisión y recuentos. |
| fake-provider deterministic tests PASS | **PASS funcional.** D1/D2 RC8, entradas `d1-assistant` y `d2-assistant`, salida 0, incluidos consentimiento y controles ordinarios. |
| scientific/declarative boundaries PASS | **PASS** en el alcance de cambios. Fuentes declarativas y semántica científica sin modificaciones. FMU conocida real repetida con ambos motores, ambos órdenes y los binarios nuevos. |
| privacy/data-egress contract PASS | **PASS funcional** para Assistant, estado, consentimiento y rechazo de transmisión. La frontera OS conserva la evidencia R2 mediante reuso trazado y la revisión de su aplicabilidad. |
| provenance/RAG contract PASS | **PASS funcional** instalado para Sources, C3, RAG y PDF. Se conserva el residual `RDX3-RESULT-PROVENANCE-01`, abierto y sin dispensa. |
| selected provider capability qualification PASS | **PARCIAL.** LOCAL real pasa con D1. CLOUD/HYBRID con SDK real pasan offline sobre D2 desechable. Conexión real embebida, TLS, resultado y uso/coste quedan pendientes de autorización y ejecución. |
| exact shipped dependency inventory PASS | **PASS de identidad.** 70 distribuciones, 857 nativos, 288 avisos y 19.749 archivos. Cotejo completo e independiente de ZIP y manifiestos, con hashes arriba. |
| licensing/distribution audit PASS | **BLOQUEADA.** Corresponding source/configuración y derechos Microsoft/LGPL requieren las decisiones descritas en el dossier. |
| third-party notices/manifests PASS | **PARCIAL.** Textos añadidos y errores factuales corregidos y cotejados con el ZIP. Permanece incompleta la correspondencia de algunos builds y terceros. |
| D1 portable acceptance PASS | **PASS funcional** en Windows limpio para la huella D1 exacta y contención con reuso R2 trazado. Los avisos de los componentes nativos conservan sus puertas específicas. |
| D2 installer/payload-equivalence acceptance PASS | **PASS funcional.** Instalación, lanzamiento y 19.749/19.749 archivos idénticos, con el mismo mecanismo de contención que D1. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | **PASS funcional** en Help UI de ambos productos. Recursos aceptados conservados. Aceptación manual del autor pendiente. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | Candidatos exactos locales y congelados. **BLOQUEADA para distribución** por las puertas restantes y aceptación del autor pendiente. |
| installed LLM workflow acceptance PASS | **PASS funcional** para Workbench, Python e IPython, perfiles, personas, contexto y vista previa, con proyectos desechables. Las rutas reales tienen su propia puerta. |
| user-state lifecycle acceptance PASS | **PASS** para los fixtures trazados y sus operaciones normales. Migración histórica 2→3, upgrade compatible y transición RC6 desinstalar→RC8 instalar con bytes de usuario/proyecto iguales. Las pruebas de fallos forzados mantienen su evidencia anterior. |
| documentation/toolchain guidance PASS | Guía de prompt y D1/D2 conservada, prerequisitos de compilación nativa y procedimiento de dossier documentados, checklist RC8 preparado. Prueba focal de documentos 23/23, salida 0. Ciclo documental verificado en el cierre. |

| Puerta R3 adicional | Disposición |
| --- | --- |
| Avisos de seguridad nativa | **PARCIAL / BLOQUEADA.** Expat actualizado y comprobado. Qt Network y QDom conservan la disposición acordada, lector minizip pendiente de cotejo, otros avisos según matriz. |
| Fuente y build nativos | **PARCIAL.** Entradas/salidas locales de CPython y FMI fijadas, 16 salidas FMI/PyFMI verificadas. Persisten brechas de build V8/ICU, PDFium, Mesa y generador STIX. |
| Corresponding source LGPL | **PREPARACIÓN PARCIAL / LEGAL REVIEW REQUIRED.** Fuentes y recetas disponibles en dossier. Completar configuración/parches correspondientes y concretar la entrega bajo control del distribuidor. |
| Microsoft | **LEGAL REVIEW REQUIRED.** 46 UCRT retiradas, 35 copias conservadas por hash. 14 coinciden íntegramente con medios oficiales, 20 imágenes PE con diferencias de firma y una copia pandas sin correspondencia oficial suficiente. |
| Servicing | **PROCEDIMIENTO PREPARADO.** Revisión manual antes de publicar, avisos materiales y seguimiento semanal de correcciones abiertas. No hay monitorización automática activada. |
| Contención nativa | **PASS por reuso trazado.** La política, el broker y las comprobaciones anteriores al inicio del worker mantienen sus bytes. Se reutilizan las negativas R2 de archivos, procesos y red. El cambio de los parsers XML no invalida las restricciones impuestas. La revisión final precisa la cautela inicial del dossier v1. |
| Regresión amplia y caso OS reutilizado | **PASS en el método autorizado.** La nueva ejecución termina 0 con 6.746 aprobadas, cuatro omitidas y 37 deseleccionadas. El caso OS se reutiliza de R2 `pytest_sandbox_all_testpaths_211017.log`, PASSED, cuya ejecución terminó 0 con 6.741 aprobadas, cuatro omitidas y 36 deseleccionadas. Fuente del test/helper, configuración, conftests, intérprete declarado y plugins permanecen iguales. Se presenta cobertura mediante ambas ejecuciones. |
| Revisión independiente | GPT‑6 Astra, esfuerzo máximo. Revisión de patch y dossier, cierre de tres hallazgos documentales, cotejo exacto de RC8. Actas iniciales y estáticas preservadas, cierre final vinculado a sus recibos. |
| Aceptación manual y jurídica | **PENDIENTES.** El agente no las concede. No hubo publicación ni llamadas cloud nuevas. |

### Revisión final y cierre documental

La revisión final independiente GPT‑6 Astra con el esfuerzo disponible
más alto, `ultra`, leyó los recibos finales y el dossier v2.
Acta `notes/agent-runs/2026-11-16/l7-r3-rc8-final-review.md`,
SHA-256 `bd7fdd120f487d6a86af4dfe5452633ad1994f8c315a70e1d175efe0fe097e9e`.
Confirmó la identidad, las salidas, el reuso trazado y la corrección
de la licencia del dossier. **Sin nuevos hallazgos críticos o mayores
demostrados**. Conserva los bloqueos genuinos y las decisiones del
autor y del distribuidor. Las actas anteriores permanecen íntegras.

`check_notes_lifecycle.py` salió 0 en
`l7_r3_final_documentation_lifecycle_010307.log`. `git diff --check`
salió 0. La consulta final `git ls-remote --exit-code origin
refs/heads/main` salió 0 y confirmó
`9186bb64c832d91c04bb79b18e7b70dc66c80660`, recibo
`l7_r3_final_remote_main_010330.log`.

Desde el commit de build `b406ed8`, los cambios restantes afectan a
seis documentos externos al payload. Las fuentes ejecutables, los
avisos entregados, el README usado en metadatos y los recursos
empaquetados permanecen iguales a esa revisión. El historial local
conserva los commits anteriores y añade las correcciones revisables
`631be58`, `70ed0ac`, `e52bfd1`, `7509b56`, `b406ed8`,
`8465388` y el cierre documental de esta sección.

La decisión recomendada es conservar RC8 local y su dossier v2 como
material revisable. Resolver los avisos y procedencias pendientes con
componentes corregidos o evidencia primaria suficiente, completar las
condiciones de redistribución y realizar la ruta cloud/híbrida real
solo con su autorización específica. La aceptación manual y la
publicación requieren sus decisiones posteriores. A1/A2/A3/A4 y
Book Phase 10 permanecen sin iniciar.

La [prueba manual](l7_r1_manual_smoke.md) y la aceptación del autor
permanecen pendientes para los SHA-256 de RC8. El [procedimiento
canónico](../operations/release_candidate_windows.md) conserva
`--report → diff revisado → --update [--acknowledge SHA256] → --check
→ tests → commit`, seguido de D1 verificado y D2 de ese payload.

**LLM CODE-READINESS — AUTHOR APPROVAL PENDING**.

**AGENTIC A1/A2/A3/A4 — NOT STARTED**.

**BOOK PHASE 10 — NOT STARTED**.

## L7-R4 — Calificación técnica final RC9, 17-11-2026

Continúa desde `2f04fd165a360ca744f2a981c41fb11fdce28d92`, rama
`codex/l7-installed-product`. RC8 y todas las evidencias RC4/R1/RC6/R3
anteriores permanecen intactas. El candidato nuevo RC9 se construyó de la
fuente limpia `6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`.
Los commits posteriores de cierre sólo documentan la evidencia externa.
No cambian el payload ni se renombran archivos congelados.

| Artefacto final | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc9-portable-win64.zip` | `82d98a686d821bc5b3b4a90f0e93fdb04d236d81c5a45059836e2304e8343140` |
| `PyxCybSim-1.2.0-l7-rc9-installer-win64.exe` | `c28faa236287603e46d46f86940ed378e441c98f4ccf2ee71a20751106369a83` |
| `PyxCybSim-1.2.0-l7-rc9-source-compliance-v2.zip` | `f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f` |

D1/D2 se encuentran en `dist/candidates/PyxCybSim-1.2.0-l7-rc9/`;
SOURCE, en `dist/l7-r4-rc9-redistribution-evidence/`. **17.963 archivos**
de payload coinciden también después de instalar. Inventario: 70
distribuciones, 656 binarios nativos, 449 avisos/licencias, cero incidencias.
SOURCE contiene 2.174 materiales, rehasheados; dos generaciones idénticas.
No se afirma igualdad de dos builds independientes D1/D2.

### Evidencia y reutilización

El [registro final R4](l7_r4_release_qualification.md) contiene comandos
exactos, intérprete, entorno, salidas, logs, hashes y límites. Los alias de
la tabla siguiente se limitan siempre a la fuente y artefactos anteriores:

| Alias | Clase / resultado | Evidencia bajo `notes/agent-runs/2026-11-17/` |
| --- | --- | --- |
| REG | Suite sandbox canónica completa, clon autorizado `dist/r4env`: **6.953 passed, 4 skipped, 37 deselected, 28 warnings, salida 0** | `l7_r4_final_full_sandbox_094646.log`, `pytest_sandbox_all_testpaths_094647.log` |
| BUILD | Constructor canónico; D1 congelado, D2 sólo del ZIP verificado: **salida 0** | `l7_r4_rc9_build_102246.log`; manifiestos en el candidato |
| FUNC | Producto D1/D2 en Windows Sandbox limpio sin red/GPU: **27/27, salida 0** | `l7_r4_rc9_functional_author_provisioned_110808.log`, `l7-r4-rc9-functional-author-provisioned/` |
| TRANS | RC8 exacto→rechazo seguro de layout→uninstall→RC9, conservación y SDK: **14/14, salida 0** | `l7_r4_rc9_transition_sdk_r3_112837.log`, `l7-r4-rc9-transition-sdk/` |
| REAL | D1 cinco POST y D2 tres POST, modelos/rutas reales: **salida 0 ambos** | `l7_r4_rc9_d1_provider_real_104634.log`, `l7_r4_rc9_d2_guest_local_real_121523.log`; reports en el registro R4 |
| SOURCE | Builder compliance dos veces y rehash completo: **salida 0 los tres** | `l7_r4_rc9_source_v2_build_1_123535.log`, `_2_123631.log`, `l7_r4_rc9_source_v2_verify_r2_123919.log` |

La única negativa OS adicional deseleccionada en REG reutiliza R2 por orden
conservadora del autor; no se cuenta ejecutada R4. Las otras 36 deselecciones
son las del scope canónico. Los cuatro skips se identifican en el registro,
sin convertirlos en PASS. Se conservan el primer full del clon con 156
fallos ambientales HTTPX, su replay 156/156 y los intentos Sandbox 124/política
Restricted; la suite final REG y los conjuntos FUNC/TRANS los suceden sin
borrarlos. El autor autorizó RemoteSigned normal sólo en el invitado
desechable; no se usó Bypass ni se cambió la política del host/GPO.

La fuente de las primitivas AppContainer/Job Object no cambia; el recibo
`9280dda3…` justifica reusar las negativas R2 filesystem/proceso/red/WFP.
El nuevo motor Math V4 pasó los positivos ordinarios y el producto final.
Qt conserva 584 archivos/48 nativos idénticos a RC6 y su mecanismo de
reemplazo; el recibo v2 `e6637787…` vincula esa identidad, el ensayo previo
en dos copias distintas y los positivos RC9, sin inventar una ejecución nueva.
No se repitieron pruebas intrusivas ni llamadas pagadas ya suficientes.

### Ledger exacto de la sección 11 para R4

Los nombres normativos se conservan. Cada fila remite a la misma fuente,
artefactos, comandos/salidas y reports identificados arriba y en el registro
R4; el estado jurídico no se convierte en un PASS colectivo de Code-Readiness.

| Puerta exacta | Estado R4 y evidencia aplicable |
| --- | --- |
| core contract tests PASS | **PASS técnico** — REG, contratos LLM/cliente/perfiles/personas, sin nueva semántica científica. |
| fake-provider deterministic tests PASS | **PASS** — REG + FUNC D1/D2; pregunta, preview/send/result, errores, rutas, cero acciones externas inesperadas. |
| scientific/declarative boundaries PASS | **PASS** — REG + FMI ordinario real D1 y FUNC; 16 outputs PyFMI/FMI cotejados, ambos motores/órdenes. Sin cambiar modelos, unidades, solver, métricas o ejecución declarativa. |
| privacy/data-egress contract PASS | **PASS** — REG + FUNC + REAL; consentimiento/rechazo/cancelación, payload sintético y contención R2 reutilizada por identidad. Sin payloads privados de usuario ni credenciales en los recibos de calificación; SOURCE conserva paths históricos declarados. |
| provenance/RAG contract PASS | **PASS del alcance aceptado** — REG + FUNC/REAL, C3/PDF/RAG, fuentes y ruta real. `RDX3-RESULT-PROVENANCE-01` sigue OPEN / UNIMPLEMENTED / NOT WAIVED. |
| selected provider capability qualification PASS | **PASS** — LOCAL generación RC8 reutilizada por identidad; embeddings locales y CLOUD generación/embedding/HYBRID reales en D1/D2. Ocho POST remotos HTTP 200, estimación 0,00058531 USD dentro de 12/0,25 USD. Otros proveedores no se califican por inferencia. |
| exact shipped dependency inventory PASS | **PASS** — BUILD/SOURCE: 17.963 archivos, 70 distribuciones, 656 nativos, 449 avisos, cero incidencias; identidad por archivo/hash. |
| licensing/distribution audit PASS | **TECHNICAL LICENSING MATERIALS COMPLETE / LEGAL INTERPRETATION PENDING** — SOURCE, correspondencia, fuentes/parches/recetas y reemplazo/relink ejecutado. Las seis preguntas Microsoft/LGPL están delimitadas; no hay PASS jurídico ni autorización de redistribución. |
| third-party notices/manifests PASS | **PASS técnico** — SOURCE contrasta los notices efectivos dentro de D1 y su inventario; LGPL GNU, SuperLU_MT, fuentes/recetas y licencia propia incluidos. |
| D1 portable acceptance PASS | **PASS técnico** — BUILD + FUNC + REAL, intérprete y código entregados, Windows limpio/alterno CWD, sin checkout/Conda. |
| D2 installer/payload-equivalence acceptance PASS | **PASS técnico** — BUILD + FUNC + TRANS + REAL, 17.963 archivos iguales; sólo extras de Inno admitidos. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | **PASS técnico; aceptación manual final del autor pendiente** — contenido preagéntico aceptado conservado, índice/archivos y UI Help D1/D2 verificados FUNC. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | **PASS técnico; aceptación del autor/publicación pendientes** — BUILD + FUNC + TRANS + REAL, hashes exactos, instalación y ciclo de vida calificados. |
| installed LLM workflow acceptance PASS | **PASS técnico** — FUNC + REAL: Workbench/Python/IPython, perfiles/personas/prompts, contexto/previews, fake y SDK opcional separado de la base. |
| user-state lifecycle acceptance PASS | **PASS técnico** — FUNC migración histórica schema 2→3 desde `710bcd58…` + TRANS, estado/proyecto iguales, recuperación/backup y uninstall seguro; sin fixture productiva del autor. |
| documentation/toolchain guidance PASS | **PASS técnico** — README/instrucciones entregados en 6df0980, documentación externa y checklist RC9 actualizados; integridad de prompts, lifecycle, dieciséis entradas exactas, diecisiete enlaces nuevos y diff checks con salida 0. |

### Decisiones externas y cierre

La ingeniería de licencias y su interpretación jurídica son decisiones
separadas. Las [seis preguntas exactas](l7_r4_native_materials.md#entrega-de-fuentes-mantenimiento-y-preguntas-jurídicas)
deben resolverse antes de la redistribución. La condición normativa 12 del
§11 permanece pendiente en su parte jurídica; por ello no se concede
`LLM CODE-READINESS — TECHNICAL PASS` colectivo. El estado de ingeniería R4
puede completarse sin fingir esa aprobación externa.

Revisión final independiente GPT-6 Astra (`ultra`) favorable: cero críticos
y mayores nuevos demostrados. Acta `l7-r4-rc9-final-independent-review.md`,
SHA-256 `a8e35af437aca70c7e314c3b837ce6d2ed845f79abff492bef3e290c684d8774`.
Los checks documentales, de prompts y Git terminaron salida 0; comandos y
logs exactos están en el registro R4. No sustituye interpretación jurídica.
El [smoke manual RC9 del autor](l7_r1_manual_smoke.md) sigue **PENDIENTE**.
Sus asistencias a VM/Sandbox no se cuentan como aceptación manual del producto.
La VM de adquisición quedó Off y sin los dos NIC temporales según el autor;
recibo `l7-r4-qualification-target-cleanup.json`. Computer Use sigue libre.

No se autorizaron push, merge, tag, release ni publicación de D1/D2/SOURCE.

**L7-R4 — TECHNICAL QUALIFICATION COMPLETE / LEGAL REVIEW PENDING / AUTHOR
REVIEW PENDING**. La fase de ingeniería termina; las decisiones externas
anteriores siguen abiertas y no se inicia otra fase.

**LLM CODE-READINESS — AUTHOR APPROVAL PENDING**.

**AGENTIC A1/A2/A3/A4 — NOT STARTED**.

**BOOK PHASE 10 — NOT STARTED**.

## L7-LC — RC10, cumplimiento y presentación, 17-11-2026

Esta sección sucede al cierre R4; no modifica sus resultados históricos ni
borra los intentos FAIL/PARTIAL. Autoridad: dictamen recibido y preservado
íntegro en [LicYDist.md](../legal/LicYDist.md); implementación y límites en el
[registro jurídico-técnico](../legal/rc9_licensing_compliance_decision.md).
La [calificación LC](l7_lc_rc10_qualification.md) fija fuente, comandos,
intérpretes, salidas, hashes, logs, matriz de reuso y revisión independiente.

Fuente del producto: `94e45e41561369ee4836343aab05bb0ba0316c0f`.
Base local LC `25f31ee63469c1859e403a552910906098f17d36`; rama
`codex/l7-installed-product`; main publicado `9186bb64c832d91c04bb79b18e7b70dc66c80660`.
Los cambios posteriores al build son exclusivamente exportadores/tests de
SOURCE y documentación externa, registrados separadamente. Los nativos
RC9 se preservan por path y SHA, sin recompilar.

| Evidencia LC | Resultado / identidad |
| --- | --- |
| REG | 6.976 passed, 4 skipped, 37 deselected, 28 warnings; salida 0; fuente 94e; `l7_lc_final_full_sandbox_211841.log` |
| BUILD | D1 `bbfc5dcce0bd66e021ba5fef1166368ad5d500fe47c22e79245be839a492d4dd`; D2 `10e642683b89cb8e6f0ae0651879f81d9bdc1f409cf3c9081fa2f2830641ecea`; `l7_lc_rc10_build_211845.log`, salida 0 |
| DELTA | 17.963 archivos; siete cambios, cero altas/bajas; 656 nativos y 17.956 archivos idénticos RC9; 323 archivos RECORD propio verificados; `l7_lc_frozen_payload_verify_v2_222243.log`, salida 0 |
| FUNC | D1/D2 Windows Sandbox sin red/GPU, cuenta estándar, 27/27 salida 0; `l7_lc_rc10_functional_v6_223918.log`; 17.963/17.963 archivos instalados iguales |
| TRANS | RC9 exacto→upgrade directo RC10→uninstall, estado/proyecto idénticos, 10/10 salida 0; `l7_lc_rc10_upgrade_221833.log` |
| NOTICE | Aviso previo completo observado, 20.730 caracteres idénticos; comando de sonda **salida 1 por cierre no confirmado**; `l7_lc_rc10_notice_only_224451.log`. No se cuenta como comando PASS ni demuestra cancelación interactiva |
| REAL | RC9 reutilizado por identidad de providers, dependencias, perfiles y contratos; LOCAL/CLOUD/HYBRID reales embebidos ya calificados. Cero POST remotos nuevos LC |
| SOURCE | Compañero RC10 v4: `0ea6c8e4e2a530ae581645c870d2bc7a2cb0cc760688e2068078f92eba14a470`; 2198 materiales, 63 referencias/61 paths únicos; doble generación y rehash completo salida 0, logs `l7_lc_rc10_source_v4_build_1_225628.log`, `_build_2_231451.log`, `_final_verify_231602.log` |
| REVIEW | GPT-6 Astra ultra: cero críticos/mayores abiertos; acta base y addendum 01 verifican artefactos, condiciones y doble generación. Huellas de actas en calificación LC |

### Ledger exacto de la sección 11 para L7-LC

Cada fila usa exclusivamente las identidades y evidencia delimitadas arriba
y en la calificación LC. SOURCE y revisión final tienen sus recibos externos;
la aprobación del autor sigue siendo una decisión distinta.

| Puerta exacta | Estado LC y evidencia |
| --- | --- |
| core contract tests PASS | **PASS técnico** — REG; contratos LLM, perfiles/personas y límites compartidos conservados. |
| fake-provider deterministic tests PASS | **PASS** — REG + FUNC D1/D2; contexto/previews/send/result/errores y cancelación del Assistant, sin acciones externas inesperadas. |
| scientific/declarative boundaries PASS | **PASS** — REG + reuso por DELTA de ciencia/FMI R4; no cambian solver, semántica declarativa, unidades, eventos ni métricas. |
| privacy/data-egress contract PASS | **PASS** — REG + FUNC; políticas, consentimiento/rechazo y rutas RC9 preservadas, contención R2 reutilizada; no hay nuevas llamadas cloud ni pruebas intrusivas. |
| provenance/RAG contract PASS | **PASS del alcance aceptado** — REG + FUNC C3/RAG/PDF; RDX3 permanece OPEN / UNIMPLEMENTED / NOT WAIVED. |
| selected provider capability qualification PASS | **PASS por reuso trazado RC9** — REAL y DELTA; LOCAL generación/embeddings y CLOUD/HYBRID embebidos. No se infieren otros modelos/rutas. |
| exact shipped dependency inventory PASS | **PASS** — BUILD + DELTA: 70 distribuciones, 656 nativos, 449 avisos; cero incidencias, mismas dependencias y nativos RC9. |
| licensing/distribution audit PASS | **Opinión suministrada CONFORME con condiciones documentales** — registro separado, identidad nativa y entrega SOURCE correspondiente. El agente verifica implementación; no emite certificación jurídica ni permiso de publicación. |
| third-party notices/manifests PASS | **PASS documental del producto** — raíz, copia dist-info, visor y NOTICE coinciden; LGPL/Sección 6.a y términos Microsoft separados de BSD. SOURCE exige índice, materiales y hashes reales. |
| D1 portable acceptance PASS | **PASS técnico** — BUILD + FUNC; intérprete/código entregados, About offline, CWD alterno, sin checkout ni Conda. |
| D2 installer/payload-equivalence acceptance PASS | **PASS técnico del producto** — FUNC + TRANS, 17.963 archivos iguales; NOTICE demuestra presentación. Cancelación interactiva del instalador pendiente manual, no confundida con uninstall. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | **PASS técnico; aceptación del autor pendiente** — Help y PromptCatalog idénticos RC9, cargados en D1/D2. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | **PASS técnico; aceptación/publicación del autor pendientes** — hashes BUILD, FUNC y TRANS. |
| installed LLM workflow acceptance PASS | **PASS técnico** — FUNC Workbench/Python/IPython, C3/PDF/previews y REAL por identidad RC9; SDK opcional separado de la base. |
| user-state lifecycle acceptance PASS | **PASS técnico** — FUNC schema 2→3/backup, upgrade/uninstall; TRANS RC9→RC10 real y hashes del estado/proyecto. |
| documentation/toolchain guidance PASS | **PASS técnico/documental** — About/avisos, registro del dictamen, procedimiento canónico, ledger y checklist RC10; comandos/logs del cierre documental en calificación LC. |

El [checklist manual RC10](l7_r1_manual_smoke.md) incluye explícitamente la
cancelación normal del instalador. Sigue PENDIENTE del autor. No se atribuyen
al autor los ensayos del agente ni se presenta el uninstall como prueba de
esa cancelación. No se ha autorizado push, merge, PR, tag, release ni
distribución pública. Computer Use sigue libre para el otro agente.

**L7-LC / RC10 — TECHNICAL AND DOCUMENTARY PASS / AUTHOR REVIEW PENDING**.
Esta clasificación cierra la integración documental autorizada; no convierte
la sonda UI de salida 1 en PASS ni concede aprobación manual, aceptación L7
o Code-Readiness en nombre del autor. Se detiene L7-LC. Una fase posterior
y cualquier publicación requieren una autorización expresa nueva.

**LLM CODE-READINESS — AUTHOR APPROVAL PENDING**.

**AGENTIC A1/A2/A3/A4 — NOT STARTED**.

**BOOK PHASE 10 — NOT STARTED**.

`RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED`.

## RC13 · Cierre final de diagnóstico y política de fechas, 19-11-2026

| Artefacto RC13 | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc13-portable-win64.zip` | `111c8a762b70ede43c340c3dfc720a8e91d059b2e595ff25b1392b4ed132423d` |
| `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe` | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |
| `PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip` | `d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b` |

| Puerta normativa exacta | Estado y evidencia RC13 |
| --- | --- |
| core contract tests PASS | PASS técnico — REG final y focales; contratos compartidos preservados. |
| fake-provider deterministic tests PASS | PASS técnico — Fake D1 del builder, SDK HTTP simulado D1/D2 e instalación RC10 por identidad. |
| scientific/declarative boundaries PASS | PASS técnico — REG; fuentes científicas y nativos sin cambios; sin campaña científica nueva. |
| privacy/data-egress contract PASS | PASS técnico — REG, controles egress/frescura intactos; estado temporal, consentimiento negativo y cero conexiones en la sonda. |
| provenance/RAG contract PASS | PASS técnico — C3/RAG/PDF RC10 por identidad y REG; RDX3 conserva su residual, no se dispensa. |
| selected provider capability qualification PASS | PASS técnico — Rutas reales LOCAL/CLOUD/HYBRID R4 → RC10 → RC13 por identidad de SDK/modelo/endpoint/wire; sin llamadas reales nuevas. |
| exact shipped dependency inventory PASS | PASS técnico — VERIFY: 17963 archivos, 70 distribuciones, 656 nativos y 449 avisos; seis cambios previstos. |
| licensing/distribution audit PASS | PASS técnico — Dictamen definitivo suministrado, condiciones RC10 cumplidas y materiales nativos conservados; sin nueva certificación legal del agente. |
| third-party notices/manifests PASS | PASS técnico — LICENSE, avisos, About, fuentes/relink/reemplazo conservados; SOURCE correspondiente y reproducible. |
| D1 portable acceptance PASS | PASS técnico — INST D1, proceso embebido aislado y dos recuperaciones de asociación; igualdad antes del SDK opt-in. |
| D2 installer/payload-equivalence acceptance PASS | PASS técnico — INST D2 y 17963 archivos equivalentes antes del opt-in; instalador sólo del ZIP aceptado. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | PASS técnico — Ayuda de perfiles RC11 y demás Help RC10 sin cambio de bytes; ayuda de razonamiento actualizada y probada. Confirmación puntual RC13 del autor pendiente. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | PASS técnico — D1/D2 exactos y técnicamente calificados. RC10 smoke aceptado; confirmación puntual RC13 del autor pendiente. |
| installed LLM workflow acceptance PASS | PASS técnico — INST perfiles y SDK real/HTTP simulado; Workbench/Python/IPython y rutas reales previas por identidad. |
| user-state lifecycle acceptance PASS | PASS técnico — REG, creación inicial externa/sin proyecto, uninstall normal; migración/upgrade RC10 por reglas y esquemas idénticos. |
| documentation/toolchain guidance PASS | PASS técnico — Procedimiento, política de fechas aprobada, ledger, hashes y packet mantenidos. |

REG: 7000 passed, 4 skipped, 37 deselected, 28 warnings; salida 0; INST 16/16, SOURCE reproducible y 656 nativos idénticos. [Calificación](l7_rc13_release_qualification.md); [decisión](l7_rc13_code_readiness_decision.md). El smoke RC10 está aceptado; sólo queda el recorrido corregido RC13.

**L7 / RC13 — TECHNICAL AND DOCUMENTARY PASS / FINAL AUTHOR CONFIRMATION PENDING**.

LLM CODE-READINESS — AUTHOR APPROVAL PENDING. A1/A2/A3/A4 y Book Phase 10 NOT STARTED. RDX3 OPEN / UNIMPLEMENTED / NOT WAIVED. Sin publicación.

## RC13 · Aceptación final del autor, 21-11-2026

**L7 — PASS / COMPLETE / AUTHOR ACCEPTED**.
**LLM CODE-READINESS — PASS / AUTHOR APPROVED**.

El autor confirma smoke general RC10 y recorrido focal RC13 satisfactorios,
acepta las tres identidades RC13 registradas arriba y aprueba expresamente
Code-Readiness sujeto al ledger. Las dieciséis entradas de la tabla RC13
anterior están PASS; los pendientes de confirmación humana de Help y D1/D2
quedan satisfechos por esta declaración. Se conservan las tablas/recibos
históricos sin cambiar ejecuciones fallidas o parciales por PASS.
La [decisión formal](l7_rc13_code_readiness_decision.md) contiene el ledger
individual vigente y las fuentes de cada gate. RDX3 mantiene su obligación
separada de productor; no se implementa, dispensa ni reclasifica.

El autor reanuda exclusivamente publicación en el GitHub privado: avance rápido
normal, historial completo y D1/D2/SOURCE originales con sus hashes. El cierre
sólo cambia documentación posterior al producto 93844432 y calificación 9677e6b5.
El [registro remoto](l7_rc13_private_publication.md) distingue las identidades
publicadas de esa fuente binaria y registra la comprobación efectiva de assets.
Sin recompilar, repetir pruebas científicas ni realizar llamadas cloud.
A1/A2/A3/A4 y Book Phase 10 NOT STARTED; distribución pública no autorizada.
Publicación privada verificada: [v1.2.0-l7-rc13](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.2.0-l7-rc13),
release ID 453885660, publicada 2026-11-21T18:21:25Z como prerelease, draft=false.
Tag y promoción inicial: d6e78bf6e783350208d7c7b4be7c4e635b3ee69b. La API
confirma los tamaños y SHA-256 exactos de D1, D2 y SOURCE, más SHA256SUMS.txt;
repositorio privado. El registro de publicación conserva el aviso del servidor
sobre la excepción existente del propietario, sin cambiar reglas ni opciones
administrativas. El cierre posterior sólo añade este resultado documental.
**L7 — PASS / COMPLETE / AUTHOR ACCEPTED / PRIVATE GITHUB RELEASE PUBLISHED**.