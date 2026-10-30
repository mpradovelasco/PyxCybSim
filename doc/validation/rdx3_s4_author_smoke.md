# RDX3 S4 — Protocolo de smoke del autor

Fecha: 2026-10-30. **AUTHOR SMOKE PENDING. Ejecutar después de la revisión
independiente de S4.** Este protocolo no registra aceptación ni publicación.
Véase el [informe técnico](rdx3_s4_integrated_qualification.md).

## Inicio reproducible

Desde PowerShell, en el checkout principal y con el mismo `om_env`, ejecutar:

```powershell
Set-Location -LiteralPath 'C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim'
& 'C:\Users\usuario\anaconda3\Scripts\conda.exe' run --no-capture-output -n om_env python tools/agent/run_monitored.py --label s4_author_smoke --review-after 300 --expected-max-duration 1800 --hard-timeout 1920 -- python tools/agent/rdx3_source_smoke.py --session-root notes/agent-runs/2026-10-30/s4-author-smoke-v1 --launch --seconds 1800
```

El comando abre **la ventana principal real de Workbench**, con el proyecto
sintético `notes/agent-runs/2026-10-30/s4-author-smoke-v1/project`. Inyecta
únicamente el servicio/proveedor falso mediante las interfaces existentes;
Sources, Preview, consentimiento, cliente, caché, workflows y GUI son los reales.
No usa credenciales ni realiza HTTP, embeddings, kernels o simulaciones.
La ruta visual `https://fixture.invalid` representa una ruta remota falsa para
probar el consentimiento; no es un destino de red operativo.

La configuración, caché, historial y `private-layout.ini` quedan bajo ese
directorio de sesión. El arnés toma snapshots nativos de QSettings antes y
después y exige `QT_SETTINGS_GUARD=UNCHANGED`. Cerrar la ventana termina el
comando; a los 30 minutos se solicita su cierre. No abrir proyectos privados
ni cambiar el perfil del arnés. Para una repetición totalmente nueva usar
otro nombre de sesión, por ejemplo `s4-author-smoke-v2`; no borrar evidencias.
El relanzamiento conserva ediciones de archivos existentes y repone únicamente
archivos sintéticos ausentes: hacer los casos de ausencia sin relanzar.

## Recorrido (aproximadamente 15 minutos)

Registrar cada fila como PASS / FAIL / NOT RUN; no convertir NOT RUN en PASS.
Los nombres entre comillas corresponden a controles comprobados en la aplicación.

| Paso y acción | Resultado esperado |
|---|---|
| 1. Abrir Assistant con `Ctrl+Alt+A`. Elegir **Details / settings → Sources…**, pulsar **Discover project sources**. | Aparecen candidatos, límites y advertencia de descubrimiento incompleto. Ningún archivo está marcado/consultado; no hay operación de proveedor. Si el panel es estrecho, ampliarlo o usar el filtro. |
| 2. Filtrar `core/original.py`, marcar con Espacio. Leer el detalle antes de pulsar **Consult checked saved sources**. | Antes de Consult: REFERENCED, NOT CONSULTED, sin hash de contenido. Después: CONSULTED, hash raw, identidad de extracción, extensión y texto; TRANSMITTED sin evidencia. No se ejecuta el `raise` del archivo. |
| 3. Borrar el filtro. En relaciones de original, resaltar INTERNAL `core.related` y pulsar **Select highlighted internal candidate (no read)**. | Se marca `core/related.py`, pero sigue NOT CONSULTED. Se adquiere solo al pulsar Consult. Desmarcarlo para excluirlo; consultar no implica enviarlo. UNKNOWN `unknown_s4_dependency` permanece informativo, sin adquirir otro archivo ni bloquear original. |
| 4. Desmarcar related. Volver con **← Conversation** o `Alt+Left`, introducir una pregunta breve y pulsar **Send**. Elegir **Inspect exact payload** en la confirmación. | Se abre **Review / Audit → Exact preview**. El contexto contiene `selected_source`, exactamente original y sus hashes/extensiones. No contiene `RELATED_BODY_S4`. La preparación y esta inspección aún no envían. |
| 5. Pulsar **Do not send**. Repetir Send/inspección y luego **Send this request**, exclusivamente en este arnés falso. | Al declinar: pregunta conservada, Preview caducado, ningún nuevo archivo `fake-inputs/payload-*.json`. Al confirmar: respuesta `S4 FAKE`, un archivo nuevo con argumentos reales del adaptador, sin red. Sources muestra evidencia de operación; Audit distingue resultado, ruta, Preview y `delivery_not_attested`. |
| 6. Comparar `arguments.user` del JSON falso con `serialized_messages.user` de Exact preview (decodificando el JSON), y los fragmentos/omisiones. Inspeccionar **Last result details / Execution records**. | Mismo texto realmente utilizado. `user_sha256` es el hash de esos argumentos; no es un recibo de entrega. Al repetir exactamente una preparación con caché, puede aparecer `cache_reuse_no_new_dispatch`: no debe inventarse una nueva transmisión. Una pregunta de seguimiento cambia el diálogo y puede impedir un cache hit. |
| 7. Cancelar cualquier preparación pendiente. En Sources desmarcar original y consultar, de uno en uno, `models/source.modelspec`, `experiments/run.experimentspec`, `models/derived.py`, `experiments/saved.ipynb` y `core/broken.py`. Inspeccionar su siguiente Preview. | Declaraciones etiquetadas declarative; derived etiquetado generated con upstream no consultado/frescura desconocida; nunca sustituye a la declaración. Notebook: celdas guardadas y sus IDs; `OMITTED_OUTPUT_S4` queda omitido. Python inválido sigue legible con limitación de sintaxis. No se ejecuta nada. Desmarcar cada fuente anterior para acotar el contexto. |
| 8. Solo original marcado/consultado: preparar Preview y dejar pendiente la confirmación. Desde un editor de texto guardar un cambio pequeño en `project/core/original.py`. Intentar confirmar el Preview anterior. | El control de vigencia rechaza la preparación anterior; no aumenta el número de entradas falsas. No se promete vigilancia instantánea del disco: la comprobación ocurre al preparar/usar. Cancelar, volver a Sources, Consult y preparar de nuevo: aparecen la revisión/hash nuevos. |
| 9. Consultar `core/unavailable.py`, preparar y renombrarlo a `unavailable.py.hold` con el editor/gestor de archivos. Intentar usar el Preview anterior. Cancelar, volver a Sources y pulsar **Recheck captured bytes**. | Rechazo sin envío ni sustituto; estado UNAVAILABLE. Restaurar el nombre, Consult y preparar: recuperación funcional. Alternativamente inspeccionar la relación UNKNOWN del paso 3; UNKNOWN por sí sola no certifica dependencia ni autoriza lectura. |
| 10. Dejar original en Sources y en Conversation seleccionar Task **Explain**; elegir ese mismo original como fuente del workflow mediante **Choose source / destination…**. Preparar/Send. Repetir como Question adjuntando original con **Attach…**. | Ambas duplicaciones Sources/target y Sources/attachment se rechazan con `source_context_overlap_or_unverifiable_choose_one`, sin nuevo archivo falso. Quitar un canal explícitamente y reintentar. Para Explain/Review válido usar `core/target.py` como target y original en Sources: resultado y sección **Provenance / diagnostics** de Audit contienen evidencia Sources. |
| 11. Usar Tab/Shift+Tab, Espacio en candidatos y botones; salir de Sources con Alt+Left. Durante una preparación pulsar Cancel. Enfocar Assistant, pulsar Escape y reabrir con Ctrl+Alt+A. | Controles accesibles, sin envío por navegar; petición cancelada, UI utilizable al reabrir, sin resultado tardío presentado como completado. Valorar legibilidad y foco a la escala de pantalla del autor. |
| 12. Cerrar la ventana principal. | Comando termina exit 0; snapshots `qsettings-before.json`/`qsettings-after.json` iguales y log `QT_SETTINGS_GUARD=UNCHANGED`. |

El envío falso de Explain/Review acredita integración, no calidad de análisis
científico. La matriz automatizada comprueba cache hit y cancelaciones/reintentos
deterministas; este recorrido humano no debe forzar esas condiciones mediante
cambios de política o proveedores reales. No modificar QSettings ni credenciales.

## Registro y decisión

Guardar una copia cumplimentada bajo el directorio de sesión con: SHA revisado
(`git rev-parse HEAD`), fecha, escala/resolución, comando, log, pasos PASS/FAIL/
NOT RUN y nombres de entradas falsas relevantes. Para una incidencia registrar
el paso, selección exacta, cambio de archivo, acción, resultado esperado/observado,
diagnóstico literal y una captura si ayuda. Conservar los archivos sintéticos
modificados para reproducirla. No adjuntar datos privados.

La decisión del autor debe indicar explícitamente **AUTHOR SMOKE PASS** o
**AUTHOR SMOKE FAIL**, sus límites y el SHA probado. Ni el ejecutor técnico ni
el proveedor falso pueden conceder esa aceptación. C3 permanece **OPEN /
UNIMPLEMENTED / NOT WAIVED**; publicación y promoción a main requieren autoridad
separada.
