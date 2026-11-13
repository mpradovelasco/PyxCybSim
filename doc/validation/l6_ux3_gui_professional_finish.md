# L6 UX3-GUI Professional Finish

13 de noviembre de 2026. Candidato local de `mpradovelasco/PyxCybSim`.
La rama `codex/l6-ux3-gui-professional` parte de
`06126e5b3b3f393113f93e508735b8f7ba73785b`, verificado mediante
`git ls-remote --symref origin HEAD refs/heads/main`. La implementación
está en `bd8e50a8fbdc0d204493527643160aad709fa6ca`. El código y las
pruebas finales están en `2bf8d507c225c957c83755cc2df74d0082c00c4a`.
La decisión de publicar este candidato sigue reservada al autor.

## Implementación y contratos

La campaña combina implementación, validación, revisión y documentación.
Se consultaron `AGENTS.md`, `.github/copilot-instructions.md`, la
[guía operativa](../guia_operativa_agentes_pyxcybsim.md), los prompts
aplicables, el [roadmap](../pyxcybsim_llm_v1_roadmap.md), la campaña
original y los informes y recibos de UX3-WEB. La
[calificación publicada](l6_ux3_web_live_qualification.md#general-web-recovery-2026-11-13)
conserva el GET real de Mwmbl y la descarga editorial JOSS ya verificada.

- **Core y persistencia.** `core/llm/research*` separa descubrimiento,
  descarga exacta, inspección y extracción. Los bytes validados se retienen
  en la sesión con URL, recibo de descarga, SHA-256 y número físico de
  páginas. Cada conversación retiene hasta dos PDF. El parser trabaja
  en un proceso acotado y extrae solo el
  intervalo inclusivo solicitado. El resultado de la revisión queda
  vinculado al documento, el intervalo y la revisión de sus límites.
  `state.py` guarda los límites en USER. PROJECT sigue gobernando el
  permiso de salida que corresponda. Cambiar límites o rango invalida
  evidencia preparada incompatible, incluso al volver a un valor anterior.
- **Workbench y consentimiento.** El servicio de Workbench activa la
  descarga diferida de PDF. La tarjeta de descubrimiento abre una
  confirmación con la URL exacta. **Downloaded PDFs…** permite volver a
  abrir las capturas de la sesión. El visor muestra páginas físicas,
  navegación y zoom. **Extract selected pages** prepara una revisión local
  con longitud, texto abreviado, páginas sin texto y páginas omitidas.
  **Add selected text to Conversation** añade únicamente las páginas
  marcadas, con procedencia y cita física. Preview usa las mismas
  identidades y el envío remoto requiere su propio consentimiento.
- **Settings y ayuda.** `llm_assist.py` y `assistant_settings.py`
  agrupan la configuración con navegación **Jump to section…**.
  **Privacy and permissions** muestra **Remote model confirmation**.
  **Research and documents** lleva a proveedores de búsqueda y límites PDF.
  Los controles de modelo, Reasoning Effort, flujos, formato estructurado,
  contexto, History y Scientific Memory conservan sus propietarios y
  muestran los valores efectivos disponibles. Se ajustaron los mensajes
  de permiso, fuentes y recuperación asociados a estos flujos.
- **Compatibilidad.** IPython mantiene su flujo previo. Las pruebas
  cubren el presupuesto de contexto independiente y la vigencia de
  autorización. Los cambios se limitan a Assistant. Los contratos de
  unidades, tiempos, solvers, ZOH, exportación, métricas, Modelica/FMU y
  ejecución externa se preservan.

| Límite USER de Workbench | Valor inicial | Intervalo permitido |
| --- | ---: | ---: |
| Descarga | 2 MiB | 64 KiB–8 MiB |
| Páginas por extracción | 24 | 1–96 |
| Caracteres extraídos | 48.000 | 1.000–256.000 |
| Tiempo de extracción | 4 s | 1–8 s |
| Caracteres PDF admisibles por pregunta | 12.000 | 1.000–24.000 |

El transporte PDF usa HTTPS validado, una sola solicitud, cero
redirecciones automáticas y un plazo de 12 s. El documento admite hasta
256 páginas físicas. Una página puede aportar hasta 4.000 caracteres.
El worker aplica límites de CPU y memoria de 3 s y 128 MiB en Windows.
La admisión de evidencia aplica además el presupuesto normal de contexto.
Una descarga excedida se rechaza. La extracción parcial informa la causa
y las páginas omitidas. Un fallo del parser o del plazo pide elegir un
intervalo menor o revisar los límites. El lector conserva la URL y el
recibo de descarga. El hash está en el tooltip de identidad y en la
procedencia de la evidencia.

### Visor y dependencia

PySide6 6.11.3 del intérprete disponible contenía el binding QtPdf pero
carecía de Qt6Pdf en tiempo de ejecución. Se eligió el extra optativo
`pdf-viewer` con `pypdf==6.21.4` y `pypdfium2==5.15.2`. Se verificó la
rueda oficial Windows amd64 de pypdfium2, SHA-256
`74d1bace34fb01c660d0b64344d5a4b7d276942b7c6623c88ab59ea21c5acfbd`.
El runtime comprobado informa PDFium
`159.0.8149.0@sourcebuild-toolchained`, sin V8 ni XFA.
El wrapper publica Apache-2.0/BSD-3-Clause. La rueda contiene
`LICENSES` y `BUILD_LICENSES` con los avisos del binario y sus
dependencias. Se conserva la versión fijada hasta revalidar el binario,
la instalación y los límites al actualizar.
[Proyecto y rueda](https://pypi.org/project/pypdfium2/5.15.2/)
· [Documentación de distribución](https://pypdfium2.readthedocs.io/en/stable/readme.html).

El render recibe los bytes en memoria y devuelve un raster RGB
validado. Cada tarea tiene un máximo de 1.440 píxeles por lado y un
plazo de cinco segundos. El lector no inicializa formularios ni
acciones y no sigue enlaces. Los topes del proceso y el audit hook
de Python acotan recursos y el I/O de Python. La biblioteca nativa
conserva los permisos del proceso hijo. La instalación editable del
extra en Windows pasó. El instalador distribuible y su prueba L7
quedan fuera de esta campaña.

### Hallazgos registrados

- **Corregidos.** Contraste de la barra horizontal del transcript en Dark,
  aviso cuando una fórmula se muestra en notación original, descubribilidad
  de Settings y texto de ayuda sobre compactación y temas.
- **Verificados.** Conversation conserva su selector. Los controles de
  Reasoning Effort reutilizan la misma explicación de capacidad efectiva.
  Los cierres nativos X y Escape ocultan el Assistant flotante y conservan
  la conversación. El salto de sección y el foco tienen pruebas Qt.
- **P3 abiertos.** La altura mínima del Assistant flotante con paneles
  auxiliares y el umbral conservador de compactación siguen heredados.
  Las fórmulas con `\tag` pueden verse en la forma original. Se probó
  ese aviso con el fallback literal. El runtime positivo de MathJax y
  la lectura asistida con un lector de pantalla externo quedan pendientes.
- **Alcance científico de extracción.** Se copia el texto incrustado
  con su orden de extracción. La semántica de tablas, ecuaciones y
  columnas requiere inspección visual. Las páginas escaneadas sin texto
  se marcan de forma explícita. No se aplica OCR.

## Revisión independiente

Se completaron tres ciclos focales. El primero corrigió la licencia de
metadatos que se propagaba a la descarga, el rechazo tardío de un PDF
devuelto por una ruta HTML, el recuento de páginas sin texto y la
visibilidad de las omisiones. El segundo corrigió la reapertura de
capturas tras perder la fila seleccionada, la separación del texto de
confirmación de descarga y la vigencia de evidencia tras cambiar
límites y restablecerlos. El tercero movió los controles de
consentimiento por encima del transcript tras observar que, al 125 %,
la ventana restaurada podía dejar los botones fuera del área visible.
La primera revisión independiente del código de producción dio
**PASS** después de reinspeccionar los dos primeros ciclos. El revisor
excluyó su propio lanzador, la operación manual, L7 y el runtime positivo
de MathJax. Un segundo agente, GPT-6 Astra con razonamiento `ultra`,
revisó el candidato guardado y las evidencias, dio **PASS** sin P1/P2
y detectó una cabecera de pruebas con salida concurrente. Se repitió
la suite de Workbench con un log independiente. Astra también aprobó
la corrección de colocación y la preservación de conexiones, permisos
y estado de consentimiento.
Ruff ordenó un import existente en el archivo de Settings. El cambio
fue exclusivamente de formato.

## Validación guardada

Se usó Windows amd64 y Python 3.12.16 en
`notes/ux3-gui-venv/Scripts/python.exe`, entorno desechable que hereda
el runtime científico de `om_env`. Core importa
`core/__init__.py` y Workbench importa
`gui/pyxcybsim_workbench/__init__.py` de este worktree. Los wrappers
de pruebas registraron QSettings intacto. Se instalaron dependencias
del visor y se seleccionó HTTPX 0.28.1 para el SDK de fixture en ese
entorno desechable. `om_env` y el directorio USER real se preservaron.

Los logs están en `notes/agent-runs/2026-11-13/` del worktree. La
ejecución de Workbench de las 09:43:15 conserva el resultado final
pero mezcla su cabecera con salida de IPython. La repetición
`095446` tiene su propia cabecera. Los siguientes comandos se ejecutaron
desde el worktree, con `$pyx` apuntando a ese intérprete.

| Wrapper y alcance | Salida | Log |
| --- | --- | --- |
| `env_check.py` | 0, dependencias requeridas e import correctos | `ux3_gui_env_check_095156.log` |
| `install_editable.py --extras pdf-viewer` | 0, editable y extra verificados | `install_editable_094424.log` |
| `run_tests.py --scope sandbox`, PDF/USER/research/adapters | 0, 269 aprobadas | `pytest_sandbox_tests_test_llm_research_pdf.py_tests_test_llm_research_settings.py_tests_test_llm_research.py_t_094018.log` |
| `run_tests.py --scope sandbox --paths`, 12 módulos de Workbench sobre el código final | 0, 353 aprobadas | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_research_configured.py_te_100600.log` |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_generation_consent.py` | 0, 88 aprobadas tras el ajuste de consentimiento | `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_tests_gui_test_workbench_llm_generation_consent_100204.log` |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_secondary_views.py -- -k pending_consent_navigation` con `QT_SCALE_FACTOR=1.25` | 0, 1 aprobada, 72 deseleccionadas | `pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_100847.log` |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux2.py -- -k escape` | 0, 1 aprobada, 62 deseleccionadas | `pytest_sandbox_tests_gui_test_workbench_llm_ux2.py_100447.log` |
| `run_tests.py --scope sandbox tests/test_llm_ipython.py tests/test_llm_ipython_kernel.py` | 0, 124 aprobadas, 1 deseleccionada | `pytest_sandbox_all_testpaths_094742.log` |
| `run_tests.py --scope sandbox tests/gui/test_assistant_progressive_rendering.py -- -k literal_math` | 0, 1 aprobada, 10 deseleccionadas | `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_093740.log` |
| `run_monitored.py` con el lanzador `--check` | 0, dos rasters distintos y página 2 en Preview y cita local, antes y después del ajuste de consentimiento | `ux3_gui_final_offscreen_094627.log`, `ux3_gui_final_review_offscreen_100205.log` |
| `run_monitored.py` con el estado de la sesión nativa, `--reopen --check` | 0, estado recargado y `max_pages = 1` confirmado en USER desechable | `ux3_gui_saved_pdf_limits_095155.log` |
| `run_monitored.py` con corpus científico y prueba de columnas | 0 ambos | `ux3_gui_pdf_scientific_corpus_094546.log`, `ux3_gui_pdf_two_columns_094622.log` |
| `run_monitored.py` con Ruff sobre los Python cambiados y `git diff --check` | 0 ambos | `ux3_gui_final_ruff_094626.log` |

Comandos de selección de pruebas reproducibles en PowerShell.

```powershell
$pyx = (Resolve-Path .\notes\ux3-gui-venv\Scripts\python.exe).Path
& $pyx tools/agent/run_tests.py --scope sandbox tests/test_llm_research_pdf.py tests/test_llm_research_settings.py tests/test_llm_research.py tests/test_llm_research_adapters.py tests/test_llm_research_configured.py
& $pyx tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_llm_research_configured.py tests/gui/test_workbench_llm_research_settings.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_llm_workflows.py tests/gui/test_workbench_llm_secondary_views.py tests/gui/test_workbench_llm_budgeting.py tests/gui/test_workbench_llm_sessions.py tests/gui/test_workbench_llm_details_focus.py tests/gui/test_workbench_llm_memory_ux.py tests/gui/test_workbench_llm_profile_editor.py tests/gui/test_workbench_context_continuity.py
& $pyx tools/agent/run_tests.py --scope sandbox tests/test_llm_ipython.py tests/test_llm_ipython_kernel.py
& $pyx tools/agent/run_monitored.py --label ux3_gui_pdf_scientific_corpus --review-after 30 --hard-timeout 85 -- $pyx -I -B notes/agent-runs/2026-11-13/ux3_gui_pdf_corpus_probe.py
```

El corpus offline usó `doc/MainRevisitingVd.pdf` (38 páginas, 22
procesadas, 48.000 caracteres, 16 omitidas), `doc/CybSimPKMetrics.pdf`
(123 páginas, 24 procesadas, 38.993 caracteres, 99 omitidas) y la
captura editorial JOSS calificada (6 páginas, 21.433 caracteres,
abreviación por página, 3.648 caracteres en la página física 2).
Se renderizaron páginas con ecuaciones, Unicode y tablas. La prueba
sintética de dos columnas reprodujo el orden del flujo incrustado.
Una primera ejecución del corpus falló al registrar Unicode en el
comando de Windows antes de ejecutarlo. El script guardado permitió
repetir la misma prueba con salida 0. El PDF sintético de dos páginas
de la prueba de humo tiene SHA-256
`a04dd2f65f556ce3739494c13611697ca66ed1b49ecbb475c5f403b49024c418`.

La campaña B hizo cero consultas reales de búsqueda, cero descargas
públicas nuevas y cero solicitudes reales a OpenAI. Los fixtures
usan respuestas deterministas y bloquean sockets, credenciales y
apertura del navegador. Las pruebas se acotaron a Assistant.
Quedaron fuera la suite completa, simulaciones, runtimes científicos
externos y el instalador de distribución.

La verificación remota conserva `main` en el SHA base de este
worktree. La Fase A se publicó por avance rápido directo autorizado
por el autor. GitHub aplicó la excepción administrativa existente
al requisito de PR. Se conservó la edición local del autor en
`doc/validation/l6_ux3_web_general_research.md` en el worktree de WEB.
La comprobación antes y después dio SHA-256
`db7940619876dcd9ede65a309bccc635c080316c2257a2c4e6e615ab4bdf7bf3`.

## Recorrido nativo Windows

La sesión `ux3_gui_professional_native_125_093433.log` cerró con código
0. Registró PySide6 6.11.3, plataforma `windows` y DPR 1,25. Las
capturas de Computer Use en la sesión muestran Conversation, descarga
aprobada del fixture, apertura con dos páginas físicas y cero evidencia,
navegación de página 1 a 2, extracción de ambas páginas, limpieza del
texto al cambiar a rango, extracción 2–2, adición explícita y cita de
página 2 con el modelo local simulado. También muestran
**Remote model confirmation**, el salto a Research, el diálogo de
límites y su guardado, los temas Light y Dark, el Assistant acoplado y
flotante, y el cierre flotante con Escape y X. Esa sesión precedió la
última relectura del flujo de reapertura y algunas etiquetas finales.
En `ux3_gui_final_native_125_094501.log` (salida 0), también al 125 %, se
ejercitó la búsqueda Mwmbl simulada, la descarga de un resultado,
la reapertura desde **Downloaded PDFs…** sin otra descarga, el
render de la primera página, Research Settings, los valores
efectivos de modelos y privacidad, el cambio de límite a una
página, la advertencia de omisión de la página 2 y ambos cierres
del visor. Con `fixture-remote` se inspeccionó Exact Preview,
con cero elementos de contexto porque el PDF se había abierto
sin añadir texto. **Do not send** conservó la pregunta. No se
generó una respuesta en esa sesión. La comprobación en ventana
restaurada reveló la posición de la confirmación, que motivó el
tercer ciclo. El smoke guardado verifica el raster, ambas
modalidades de extracción, Preview y la cita.
La prueba Qt del tercer ciclo verifica la colocación de los botones
de consentimiento sobre el área de Review y que navegar conserva
la solicitud preparada sin autorizarla. La repetición en Windows
con `2bf8d507c225c957c83755cc2df74d0082c00c4a`, DPR 1,25, ventana
restaurada y fuentes expandidas mostró los tres botones por encima
del transcript. Se rechazó sin maximizar y el borrador quedó
disponible. Se comprobó el detalle de presupuesto y Reasoning,
la ayuda F1, la rueda de Settings y el cambio de conversación
mediante flecha y Enter. El registro
`ux3_gui_consent_final_native_125_100919.log` cerró con código 0 y
una descarga de fixture, sin generación. Las capturas están en el
historial de Computer Use de la campaña.

## Smoke del autor

Worktree en
`C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\notes\worktrees\ux3-gui-professional`.
Ejecutar desde PowerShell. Cada lanzamiento crea un estado aislado
bajo `notes`. El log muestra su ruta absoluta. Para verificar
persistencia tras cerrar, usar el mismo `$pdfSmoke` y añadir
`--reopen` al comando de lanzamiento.

```powershell
Set-Location 'C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim\notes\worktrees\ux3-gui-professional'
$pyx = (Resolve-Path .\notes\ux3-gui-venv\Scripts\python.exe).Path
$pdfSmoke = Join-Path (Resolve-Path notes).Path ('ux3-gui-author-' + [guid]::NewGuid().ToString('N'))
& $pyx -I -B tools/agent/ux3_gui_professional_smoke.py --state-dir $pdfSmoke
```

1. Abre Assistant y comprueba que estás en Conversation. Escribe
   `Search Mwmbl for OpenModelica Scripting API`.
2. Revisa destino, consulta y permiso. Autoriza el fixture y abre
   **View sources**. Comprueba que los resultados son enlaces descubiertos.
3. Selecciona el manual y pulsa **Download public PDF**. Aprueba la URL
   `https://docs.example.org/openmodelica/manual.pdf` si el permiso
   vigente requiere confirmación. La descarga usa `tests/fixtures/research_manual.pdf`.
4. Comprueba que el PDF indica dos páginas físicas y el borrador aún no
   tiene texto adjunto. Pulsa **Open downloaded PDF**.
5. Navega a la página 2 y vuelve a la 1. Prueba zoom y desplazamiento.
6. Extrae **Entire document**. Revisa ambas páginas y cambia a
   **Page range**. Comprueba que la revisión anterior se limpia.
7. Prueba un inicio posterior al final. Corrige a 2–2, extrae y
   revisa que aparece solo la página 2. Pulsa **Add selected text to
   Conversation**.
8. Escribe `How do I inspect the version?` y abre **Details / settings
   → Review / Audit → Prepare / Review**. Comprueba en **Exact Preview**
   que incluye la página 2. Envía con el perfil fixture local y
   comprueba que la respuesta cita esa página.
9. Abre **Profiles…**, selecciona `fixture-remote`, pulsa **Use profile**
   y cierra el diálogo. Prepara una pregunta
   breve e inspecciona la confirmación remota independiente. Recházala.
10. En Settings, salta a **Privacy and permissions** y a
    **Research and documents**. Guarda `1` en **Pages per extraction**.
    Abre **Details / settings → Internet research…** y reabre el
    lector desde **Downloaded PDFs…**. Elige el documento
    completo y comprueba la omisión explícita de la segunda página.
11. Repite una navegación en Dark, prueba Tab y la rueda en Settings,
    desacopla el Assistant, y ciérralo con Escape y con X. Usa el
    botón de Assistant de Workbench para abrirlo de nuevo.
12. Cierra Workbench y vuelve a abrir la misma carpeta desechable con
    `--reopen`. Verifica que el límite USER sigue en una página.
