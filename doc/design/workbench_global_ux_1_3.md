# Diseño UX global de Workbench para 1.3.0

**PASS de diseño · AUTHOR APPROVED · 30-11-2026.**
La aprobación se refiere al diseño y su planificación en el cierre `1c91197`.
La versión efectiva es 1.2.0. El
[backlog UX](../pyxcybsim_workbench_ux_stabilization_backlog.md#ux-global-de-workbench-para-130)
contiene la puerta de implementación por lotes y el prompt siguiente.
El [mapa de cierre 1.3.0](assistant_agentic_roadmap_p0.md#cierre-de-pyxcybsim-130)
sigue gobernando release, cobertura y autorizaciones.

## Auditoría de la implementación vigente

Se inspeccionaron la composición de ventanas y acciones, la configuración
de apariencia, los widgets de proyecto, diálogos declarativos, Monitor,
Assistant, agente y uso, y el editor Source con sus servicios de documento,
sesión y kernel. Las capturas parten de Qt `windows`, rama
`codex/authenticated-product-integration` y fuente `3c0ae22`. El escenario
abre una copia local sintética de declaraciones, un notebook con salidas
guardadas y un resultado de Monitor construido como fixture. La vista
Codex usa un binding con apertura de sesión deliberadamente bloqueada.
Se comprobaron fuentes visibles, estados de uso y herramientas de apertura
de vistas con el producto sin modificaciones.

| Superficie | Recorrido y evidencia actual | Hallazgo y alcance |
| --- | --- | --- |
| Ventana, menús File/Edit/View y docks | Abrir Workbench, seleccionar proyecto, observar menús, zonas apiladas y Assistant flotante. Capturas `shell`, `file-menu` y `view-menu`. | Monitor y barras declarativas recortan rótulos cuando la zona disponible es estrecha. Estado Standard y selector Standard ocupan espacios adyacentes. El layout necesita una variante estrecha con acciones prioritarias completas. |
| Proyecto, inspector y Source | Expandir árbol, abrir modelo y experimento existentes y pasar al notebook. Capturas `project`, `source-model-experiment` y `notebook`. Abrir modelo y experimento tardó 33–42 ms en muestras locales de dos aperturas. | El camino y el tipo se repiten, el campo absoluto compite con Guardar. El tiempo mide apertura programática y bombeo de eventos, sin tiempo humano ni promedio de rendimiento. |
| Model, Experiment, Builder y diálogos de creación | Abrir fuentes y dos diálogos de creación sintéticos. No se ejecutaron validación, lowering ni generación. Se inventariaron las acciones de Builder y External. | Las barras tienen varias acciones primarias aparentes. Model y Experiment deben mostrar el siguiente paso y preservar la diferencia entre abrir, validar, generar y ejecutar. |
| Notebook | Abrir en vista dividida y en vista de enfoque con el control existente. Arrastrar los tres tiradores y comprobar la huella guardada. Capturas `notebook`, `notebook-resized` y `notebook-focus`. | La vista dividida deja una franja para la celda. El editor de fuente medido fue 292–293 px lógicos frente a un tope configurado de 704. Existe vista de enfoque. Las tres alturas cambian con ratón. El código acota mínimos y no ofrece alternativa por teclado ni reset en esos tiradores. |
| Monitor, métricas, datasets, plots y exportación | Población con DTO sintético, apertura de Datasets y Provenance, inspección del botón de exportación y tabs. | La navegación conserva seis vistas, con pestañas internas. En ancho estrecho conviene agrupar vistas secundarias y priorizar selección, procedencia y exportación visible. El fixture no califica un resultado científico ni formatos de exportación. |
| Assistant y Codex Agent | Abrir Assistant, activar Agent y abrir conexión con catálogo fixture. Inspeccionar sesión, envío, aprobación, interrupción, resultado, revisión, Undo y retención en código. | El estado actual aparece en texto dentro del dock. El inicio y el terminal pueden confundirse con el texto de conversación. Modelo y esfuerzo disponen de diálogo, separados del modelo de sesión y reroute. Conservar etiquetas, consentimiento y límites de Undo. |
| Uso, plan y resets | Uso de dos ventanas, 28 % y 61 %, detalle y estado anterior. Capturas `usage`, `usage-previous` y `connection`. | La cifra compacta actual no dice «restante». El detalle lineal pierde jerarquía. La proyección conserva frescura, identidades de límites y campos opcionales. Los DTO de presentación de resets conservan título/caducidad, con identidad de crédito fuera de la vista actual. |
| Tools, Settings, Help y About | Menú Tools, dock flotante, apariencia y diálogos Help/About. Muestra de nombres accesibles para Run, Interrupt y Usage mediante `QAccessible`. | Tools presenta superficies declarativas y hay acciones por modo o artefacto. Agrupar las secundarias según contexto con descripción del bloqueo. Help y Settings deben dejar clara la ruta de recuperación y devolver el foco al invocador. About conserva la cuestión de procedencia de versión en la puerta 1.3.0. |

Las capturas cubren Qt nativa en temas claro y oscuro, paneles divididos y
el dock flotante de Assistant, y diálogos con datos sintéticos. La evidencia
de teclado y de accesibilidad se limita a los controles comprobados. La
lectura con tecnología de asistencia, MDI con varios documentos,
seguimiento de foco entre ventanas, resultados de ciencia real, guardado
persistente de un diseño nuevo y aceptación visual pertenecen a sus
pruebas posteriores.

## Propuesta y prioridades

| Prioridad | Fricción, impacto y frecuencia | Diseño, coste y riesgo |
| --- | --- | --- |
| 1 · Estado del agente | Ambigüedad de actividad/terminal, alta, en cada turno | Estado compacto por eventos, coste bajo a medio. Riesgo alto de confundir terminal, propiedad o aprobación si se deriva del texto. |
| 2 · Uso y sesión | Ventana, cuota y frescura difíciles de escanear, alta, frecuente | Anillo y texto con detalle desplegable, menú de sesión y etiquetas consistentes. Coste medio. Riesgo de privacidad y de mezclar cuentas, ventanas o procedencias de modelo. |
| 3 · Notebook | Celda y salida estrechas, ajuste poco descubrible, alta, diaria | Enfoque, ancho flexible, altura automática con tiradores existentes, teclado y salida contraíble. Coste medio a alto. Riesgo de alterar guardado, foco, outputs o contexto de kernel. |
| 4 · Flujos de proyecto, declaraciones y Monitor | Barras recortadas, etapas ambiguas, alta, diaria | Barra contextual, detalle de ruta y diagnóstico, vistas secundarias agrupadas. Coste medio. Riesgo de desdibujar efectos de validación, ejecución o exportación. |
| 5 · Consistencia de ventanas auxiliares | Patrón variable de Tools, Settings, Help y diálogos, media, frecuente | Reusar componentes Qt, acciones y foco. Coste bajo a medio. Riesgo de accesibilidad, restauración y divulgación insuficiente de efectos. |

Una fila primaria compacta por superficie tiene controles frecuentes con
icono y texto. Las acciones secundarias van en su menú contextual.
Replicar etiquetas, tamaños de objetivo, separaciones y estados de foco.
Agrupar detalles en paneles divulgables con títulos específicos.
La selección, texto y forma deben conservar el significado sin depender
solo del color. Mantener controles deshabilitados con razón contextual
cuando la política del documento, del modo o del turno lo exige.

### Indicador del agente y ciclo de interacción

Mostrar el estado en una posición estable junto al encabezado dentro del
panel Codex, también cuando el dock sea flotante o el área de actividad
esté contraída. Presentar icono y texto breve. Si se añade una indicación
fuera del panel en un lote posterior, mostrar solo una actividad
inequívocamente perteneciente al proyecto, sin replicar texto o cuota.
Usar señal estática si la preferencia efectiva de movimiento es
desconocida. El lote debe verificar su fuente y el oráculo en Windows.

| Estado de presentación | Señal y tooltip | Transición y conducta |
| --- | --- | --- |
| Preparado o desconectado | Círculo abierto o con barra, «Preparado» o «Desconectado» | Estado de sesión sin turno activo. Una operación de conexión en curso pertenece al ciclo de cuenta. |
| Preparando turno | Anillo estático, «Preparando turno» | Envío explícito admitido localmente, a la espera de la identidad del turno. No confundir con respuesta del proveedor. |
| Ejecutando | Anillo animado o estático en movimiento reducido, «Ejecutando» | Turno asociado al hilo y conversación propietaria. Texto parcial y continuaciones conservan el estado. |
| Esperando aprobación | Rombo, «Esperando aprobación» | Decisión pendiente de una aprobación nativa con alcance y foco propios. Conservar opciones ofrecidas y negativa por defecto cuando exista. Volver a la actividad o al terminal según el evento. |
| Interrupción solicitada | Cuadro con pausa visual no animada, «Esperando confirmación de parada» | Enviar una vez por el camino vigente. Mantener ejecución pendiente hasta el terminal o el fallo de transporte pertinente. |
| Completado, fallido o interrumpido | Marca, exclamación o parada sólida, más texto correspondiente | Solo terminal correlacionado o fallo explícito local de preparación/transporte con mensaje distinto. Detener animación. Mantener salida, revisión, conflictos y controles autorizados. |

Proyectar estado del controlador vigente en `assistant_workspace_agent.py`
y del resultado del turno. La intención local de cancelar no acredita
interrupción. Los eventos tardíos de otro hilo o conversación no cambian
el estado mostrado. La finalización del turno no acredita éxito de cada
herramienta ni habilita otro envío mientras exista revisión pendiente.
Mostrar modelo y esfuerzo solicitados en sesión y, cuando se informen,
modelo de sesión y reroute con etiquetas separadas. Sin nuevos defaults
ni cambios de ruta SIWC/Codex-managed. Conservar continuidad explícita,
Review only, diff exacto y Undo condicionado a atribución y conflicto.
Anunciar cambios semánticos una vez y evitar mover el foco. En modal,
Tab recorre solo controles autorizados, Escape preserva la elección
negativa disponible y el foco vuelve al origen después de cerrar.

### Uso por ventana y confirmaciones

El anillo compacto va acompañado de «28 % restante · Principal» o un
resumen de ventanas cuando no hay una primaria inequívoca. Fijar una vía
de teclado y nombre accesible, con «Datos anteriores» o «No disponible»
también como texto. La vista de detalle presenta cuenta verificable
enmascarada, plan cuando exista, ventana con duración, porcentaje restante,
hora local de restablecimiento, créditos, resets, lectura más reciente
y frescura. Solo llamar «Semanal» a una ventana cuya duración lo acredite.
Conservar ventanas y buckets independientes y usar la proyección de
`account/rateLimits/read` más `account/rateLimits/updated`. Validar apertura,
consulta, anonimización, ausencia y delta parcial con fixtures.

El consumo de un reset queda en una puerta funcional separada. El
prototipo presenta una confirmación con crédito concreto, dato disponible,
efecto conocido, negativa por defecto y salida sin mutación. La ruta
oficial `account/rateLimitResetCredit/consume` exige idempotencia por
intento lógico. Un resultado incierto requiere consulta y reconciliación,
con una decisión posterior explícita si corresponde. No usar un crédito
tácito ni registrar identificadores personales o de crédito en capturas.

### Notebook

- Reutilizar el modo de enfoque de Experiment como entrada visible y
  reversible. Devolver al usuario a su layout; mantener el documento y
  contexto de sesión al alternar tabs, MDI o vista de enfoque.
- Ancho adaptado al viewport y tope configurable ya existente cuando el
  usuario lo elija. Ajuste inicial al contenido con mínimos y límites
  en líneas visibles, ajuste de fuente y salida por separado, y ajuste
  global con reglas explícitas para no pisar overrides. Proponer «Altura
  automática» por área y para toda la celda. Añadir ajuste por teclado
  con nombre y valor accesibles. No guardar alturas en el notebook.
- Preferencias por documento y celda solo si una identidad estable del
  artefacto las hace seguras. Conservar IDs existentes. Para celdas sin
  identidad fiable, mantener el ajuste en la sesión sin escribir un ID
  como efecto de presentación.
- Usar una barra de notebook con Run All y Detener según política, y
  acciones de celda agrupadas, con icono y tooltip para acciones cableadas.
  «Run Below» ejecuta posteriores en la implementación actual, por lo
  que el rótulo de menú «Run Cell and Below» requiere corrección editorial,
  manteniendo su alcance. «Capture Outputs» debe expresar que abarca
  todas las celdas. Verificar el destino de atajos con más de un documento,
  modo Standard/Advanced, kernel ocupado y artefacto generado.
- Mostrar tipo, foco, edición/comando, ejecución, salida guardada o error
  de forma textual y visual. Mantener un scroll vertical principal y
  limitar el scroll interior a texto/código, tablas y resultados cuando
  resulte imprescindible. Permitir contraer salidas largas sin tocar
  sus bytes. Conservar Markdown, código, texto, tablas, plots, formatos,
  traceback y el detalle bajo demanda. Verificar con fixtures y, en la
  implementación, con los oráculos de guardado y kernel existentes.

## Lotes y matriz de aceptación

| Lote propuesto | Frontera editable en una implementación autorizada | Validación focal y oráculo |
| --- | --- | --- |
| 1 · Estado visual Codex | Vista de `assistant_workspace_agent.py`, recurso Qt si hace falta y prueba GUI. Reusar controlador y evitar nuevo servicio de estados. | Qt Windows y fixture de señales. Idle, desconectado, preparación, actividad con texto parcial, aprobación, cancelación pendiente, tres terminales, fallo local, dos conversaciones y evento tardío. Sin nueva inferencia, segundo interrupt ni habilitación prematura de Run cuando hay review. Teclado, reducción de movimiento y temas. |
| 2 · Uso, conexión y revisión | Widgets `codex_usage.py`, `codex_connection_dialogs.py` y etiqueta/menú agente en partes aprobadas. Proyección solo si dato nativo acreditado y falta en la UI. | `tests/test_codex_usage.py`, UI conexión y pruebas nativas de historial/Review. Porcentajes y ventanas exactos, errores y datos anteriores, cuenta propia, Undo condicionado, foco y ocultación de datos cuando cambia el contexto. La mutación de reset requiere fase aparte. |
| 3 · Notebook | Presentación de `source_editor.py`, etiquetas de `actions.py`, preferencia visual si se aprueba y pruebas GUI. Servicios de kernel/documento/sesión son contratos de solo lectura. | `test_workbench_import_smoke.py`, `test_source_editor_lifecycle.py`, servicios notebook y pruebas Qt de dos documentos. Preservar bytes al redimensionar/navegar/contraer, IDs, orden, outputs, trust y protección. Guardado explícito y kernel asociado cuando realmente se ejecuta. |
| 4 · Layout y flujos frecuentes | Presentación de ventana principal, proyecto, Model, Experiment, Source y Monitor, acciones existentes y pruebas de layout. | Qt a distintos anchos/temas/DPR, tabs y MDI, árbol/foco, errores de validación, exportación sintética y procedencia. `test_workbench_import_smoke.py`, `test_workbench_monitor_workspace.py` y contratos de Source. Ningún gesto de layout dispara ciencia. |
| 5 · Superficies auxiliares | Vistas y menú de Tools/Settings/Help y confirmaciones editables según el hallazgo. | Acciones modales y flotantes, foco, orientación, reducida resolución, temas y ruta de salida. Help y documentación siguen el contenido normativo. |

La aceptación de cada lote exige sus oráculos automatizados y revisión
independiente. La aceptación visual del autor es una puerta posterior
con evidencia del lote exacto. El diseño no concede implementación ni
autoriza cambios de producto, alcance científico, protocolos, transportes
o contabilidad. Se preservan Scientific Worker, Monitor, historial, Undo,
consentimiento, herramientas generales y científicas y rutas de cuenta
separadas.

## Evidencia local y límites de la validación

La carpeta local `notes/agent-runs/2026-11-30/p1-ux-global/` contiene
`capture.py`, los manifiestos `baseline-*.json` con el inventario de
capturas, las huellas en `visual-sha256.json` y
`comparativas.html`, que yuxtapone la base
nativa con cuatro prototipos. El HTML tiene tema, estado, accesibilidad
visual de movimiento reducido, revisión pendiente y confirmación de reset
sintética. No forma parte de Workbench.

| Configuración | DPR efectivo y resolución de la ventana | Comando y recibo |
| --- | --- | --- |
| Claro, factor Qt 0,8 | DPR 1,0 · 1280×800 lógico y físico | `capture.py light 1280 800`, 0 en `p1_ux_visual_light_dpr100_110424.log` |
| Oscuro, factor Qt 1,0 | DPR 1,25 · 1100×720 lógico, 1375×900 físico | `capture.py dark 1100 720`, 0 en `p1_ux_visual_dark_dpr125_110432.log` |
| Claro, factor Qt 1,2 | DPR 1,5 · 1100×703 lógico, 1650×1055 físico | `capture.py light 1100 720`, 0 en `p1_ux_visual_light_dpr150_110440.log` |
| Configuraciones de esfuerzo inicial | DPR 1,25, 1,5625 y 1,875. DPI lógico base 96 en la sonda. | `p1_ux_qt_light100_110226.log`, `p1_ux_qt_dark125_110258.log` y `p1_ux_qt_light150_110306.log`, 0. |
| Teclado y salidas guardadas | Bajo Qt, flecha abajo recorrió Código y Error. Espacio abrió Uso y ejecutó solo el callback sintético. Notebook con salida gráfica guardada. DPR 1,25. | `capture.py light 1280 800 supplement`, 0 en `p1_ux_keyboard_and_output_110904.log`. |
| Entorno | `om_env` y orígenes en el worktree. | `tools/agent/env_check.py`, 0 en `p1_ux_global_env_105934.log`. |
| Prototipo local | Nueve estados, movimiento reducido, espera de interrupción, texto parcial conservado, revisión pendiente, negativa de reset con foco, recursos locales y dos tamaños de ventana. | `validate_prototype.py`, 0 en `p1_ux_prototype_final_111230.log`. Se conserva el intento previo de Edge con salida 1 al iniciar el proceso headless. |
| Ciclo documental e integridad | 142 capturas nativas y dos del prototipo en el índice local. `git diff --check` y ciclo documental devolvieron 0. | `tools/agent/check_notes_lifecycle.py`, 0 en `p1_ux_global_lifecycle_111311.log`. |

Los comandos de captura y prototipo se ejecutaron mediante
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py`
con etiqueta, límite y argumentos completos en los logs. Los PNG son
evidencia local. El prototipo se comprobó en navegador local con perfil
desechable y resolución externa bloqueada. Los DPI corresponden al
resultado efectivo de Qt en este host, sin certificación de monitores
adicionales. Los datos de prueba no ejecutaron kernels, autenticación,
inferencia ni consumo de resets reales.

La revisión independiente fue favorable al PASS de diseño. Cotejó
las capturas y los contratos de estado, cuenta y notebook, el prototipo
y la frontera y oráculos de los lotes. Dejó la validación del lector de
pantalla y la implementación Qt para las puertas correspondientes.
