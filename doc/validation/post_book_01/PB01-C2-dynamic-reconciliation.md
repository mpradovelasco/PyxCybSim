# PB01.C2 · Conciliación dinámica y evidencia empírica

**EMPIRICAL VERIFICATION ACCOUNTED FOR / DOCUMENTARY VALIDATION PASS.** PB01.C queda **RECONCILIATION COMPLETE / AUTHOR REVIEW PENDING**. PB01.A, PB01.B y PB01.C1 quedan **AUTHOR APPROVED**. PB01.D y PB01.E quedan **NOT STARTED**. Cambios del software de producción **NONE**.

## Admisión y autoridad

El autor aceptó el checkpoint estático `600bbd576d91eafb96d99a88d814a07323edd0c7` en `codex/post-book-01` y autorizó las quince propuestas, el suplemento R40/R202 y CDEC-01–03. Se ejecutó únicamente PB01.C2, segunda etapa interna de PB01.C, con `stop_after_each_phase` y `MAX_PHASES_PER_RUN=1`. El candidato estaba limpio. El verificador de C1 pasó antes de cualquier edición y conserva los recibos de A, B y C1. [Coordinador](../../pyxcybsim_next_product_stage_roadmap.md) · [Informe estático](PB01-C-reconciliation.md)

| Identidad verificada | Referencia |
| --- | --- |
| PB01.A | `f70e674dda3cc37782848ce028fa4d35d5b8823e` |
| A aceptado y suplemento RC5 | `fea4bb33e1ab176caa9fe47e05c2fc7b35155f22` |
| PB01.B | `b94663a607bedb9531d4eaba2635323f76cbc67c` |
| PB01.C1 aceptado | `600bbd576d91eafb96d99a88d814a07323edd0c7` |
| PyxCybSim/main físico y publicado | `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673` |
| `v1.3.0` anotado y commit publicado | `6d2eccfd4623336b403bff5791c30c12b35fdcb2` → `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` |
| simulation_books/main físico y publicado | `1ca06821c06279d54e9c2f0ae6a8f438dffe11b3` |
| CybSim/workingMPV físico y publicado | `9b579ecaf7c901230f01ef1292d2bc37c36c9628` |
| Preservación RC5 | `E:/Backups/PyxCybSim-preservacion-RC5-20261202`, con verificación del expediente aceptado |

Se leyeron los archivos de operación `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md`, los flujos aplicables y los registros de autoridad y de verificación de C1. Las entradas y puntos de uso de cada capa se identifican en las anclas de C1, las sondas y los node IDs exactos. El entorno de fuente fue `om_env`, Python 3.12.16 con importación de `core` y Workbench desde el checkout main fijado. Se compararon el ejecutable, la ruta editable, la metadata de distribución y las versiones antes y después. Los cuadernos se ejecutaron desde copias, las ventanas Qt usaron proveedor falso y las salidas quedaron en `notes/agent-runs/PB01-C-level2` o raíces temporales específicas. [Autoridades de C1](reconciliation-authorities.tsv) · [Registro de evidencias](empirical-evidence-register.tsv)

## Resultados

La ejecución distingue registro completo, parcial y bloqueo de precondición. La observación distingue reproducción, satisfacción del control, variación por entorno e investigación inconclusa. Contrato, disposición y calificación se asignan por separado. Un exit 0 de una sonda puede registrar un defecto o rechazo esperado. Un exit 1 de un nodo ejecutado acredita la aserción que falló y su contexto. Un módulo importable o una preflight positiva acredita disponibilidad de esa comprobación.

| Prueba | Hallazgos | Resultado y frontera |
| --- | --- | --- |
| CV01 | F0031–F0040, F0053 | Los diez nodos completaron original offscreen, copia offscreen y copia en escritorio local visible. Siete fallaron en las tres modalidades y tres pasaron. El nodo individual y el grupo visual acreditan sólo sus superficies. |
| CV02 | F0023, F0024 | Bloqueada. La instalación registrada y presente era 1.2.0. El D2 solicitado es 1.3.0 asset 822853639, SHA-256 `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98`. Los invitados de calificación fueron efímeros y los recibos previos no constituyen una instancia instalada disponible. Se conservan control XLSX en DEV con openpyxl 3.1.5, observación portátil y degradación JSON documentada. |
| CV03 | F0025, F0026 | D-FIX-01 pasó los dos nodos y conservó origen en Monitor y diagnóstico separado en Execution. Con 501 filas sintéticas, la vista mostró 500, máximo 499, y el CSV las 501, máximo 9999. El botón exportó el resultado válido tras el rechazo sintético. |
| CV04 | F0001, F0008 | R170 reproduce el comienzo tardío de la integración. R171 reproduce depósito negativo cerca de cero con tolerancia original. El significado de cada medición se acredita con referencias distintas. |
| CV05 | F0002 | El bolo de 60 mg, 6 min, compila 600 mg/h durante 6 h y administra 3600 mg. El control de 0,1 h administra 60 mg. 360 s produce 216000 mg y 1/240 d produce 2,5 mg. Error de duración, soporte e integral con amplitud correcta. |
| CV06 | F0003, F0004 | Lineal a 24 h e híbrido a 120 h reproducen activación anterior a su primer nudo y exceso de masa. Se conservan controles directos de trayectoria, entrada y fondo. |
| CV07 | F0005 | `SweepPlan` y `StudyPlan.grid` devuelven los mismos seis casos en orden con los mismos overrides y metadatos. `StudyPlan.expert` falla con el `TypeError` de `runtime_checkable` antes de materializar casos. |
| CV08 | F0006 | AUC y AUMC heredados conservan el solapamiento 14–15 h. Se reproduce en orden 0–3 y CL/Vss fraccional/adaptativo. MRT y Rbar estrictos mantienen rechazo con el cero terminal, con controles finitos y positivos correctos. |
| CV09 | F0016, F0017 | Se verifica mezcla numérica de días con horas y equivalencia cuando se convierten las dos tablas. Consulta a 1441 h devuelve 39,0375361580 nM de 1440 h. Comparabilidad y semántica de extremos quedan especificadas por evidencia y la política se deja abierta. |
| CV10 | F0018, F0030, F0075, F0109 | Preflight 0. Dos perfiles intravenosos por Rscript reproducen el rechazo de tasas solas en `PKNCAdose`. La duración explícita pasa. Python/rpy2/PKNCA embebido conserva la brecha actual por tiempo o aborto de R durante inicio. |
| CV11 | F0020, F0044, F0073 | OpenModelica fijado, W7 real corto 25/25 y MAT legible. W7 profundo falla con la lectura de `y`, sin MAT. El control fake-first pasó y se conserva separado. |
| CV12 | F0045, F0071, F0072 | Secuencial y dos workers reales completan dos casos en raíz corta con el mismo resultado. El smoke en raíz profunda falló. El contrato rechaza `timeout_seconds` antes de ejecutar. Cancelación real activa conserva brecha. |
| CV13 | F0060 | Los dos tests de CLI antiguos fallan por la ruta retirada. El test persistido de consolidación y los dos dry runs soportados pasaron. Ningún dry run escribió el directorio de salida. |
| CV14 | F0074 | FMPy 0.3.20 real con el FMU fijado califica dos casos y fallo parcial. El smoke fake-first conserva su propia procedencia. |
| CV15 | F0081 | QAccessible y el recorrido sintético de adjuntos en escritorio se comprobaron con CV01. Narrator 10.0.26100.10075 estaba presente sin sesión de lector activa ni salida de anuncios verificable. Se conserva brecha externa. |
| S01 | F0007 | Suplemento R40/R202. El cuaderno distribuido copiado devuelve `UnknownOverrideKeysError` por `subject_id`. La adaptación del libro copiada logra 18 resultados agrupados, seis por cada terapia. |

[Resultados y estados por verificación](empirical-verification-results.tsv) · [Recibos, comandos, códigos, tiempos y artefactos](empirical-evidence-register.tsv) · [Decisiones científicas](contract-decisions.md)

### Verificación Qt y accesibilidad

Qt y PySide 6.11.3, Fusion, escala 1, DPI lógico 96 y DPR 1. Segoe UI 9 pt, 10 pt en adjuntos por el fixture. Windows usó consola local activa, escritorio `Default`, 2560×1440, sin RDP. QPA offscreen presentó una pantalla virtual 800×800. La fixture de la fuente fijada usa `PYXCYBSIM_S3_QT_PLATFORM`, con offscreen como valor por defecto. El diff de la copia preserva parámetros y aserciones, incluido el umbral 195, y añade capturas de la ventana sintética y medición antes del fallo. Los resultados originales y la copia offscreen concordaron por nodo. No se añadieron esperas.

| Hallazgos | Observación en los modos comparados |
| --- | --- |
| F0031/F0032 | Perfil oscuro con `lightness=37` frente a `>160` tanto acoplado como flotante. |
| F0033/F0034 | La primera transición se queda en `lightness=37` tras los 4 s originales. |
| F0035 | Viewport 458×273 al inicio y 444×222 después del recorrido de memoria. |
| F0036/F0037 | Lightness 37 en sesión oscura en ambos estados de acoplamiento. |
| F0038/F0039/F0040 | 212 px de viewport frente a umbral 195, 183 en los tres recibos históricos. Dock efectivo 480×721 acoplado y 480×703 flotante. QAccessible comprobó nombres, foco y recorrido de detalles previsto. |

La primera tanda de copias se recogió fuera de `tests/gui`, por lo que omitió su conftest canónico. Pytest y el guard de HKCU tuvieron estados diferentes en algunos nodos y dos copias de sesión colisionaron con el nombre local de la captura. Se preservan esos recibos. Se corrigieron ambos defectos de instrumentación y la repetición verificó guard sin cambios en los treinta procesos. Se revirtieron los once valores de ventana y sesión de Workbench afectados por la primera tanda, comprobados en ambas vistas de HKCU, con coincidencia previa y lectura posterior de cada valor. Las marcas de última escritura reflejan el incidente y la restauración. Se guardó un recibo por nombre y resultado sin incluir valores privados de QSettings. Este incidente se registra fuera de los 109 hallazgos.

Las alturas actuales desacreditan una atribución universal a offscreen. Para seis fallos de tema, ambos modos incumplen el comportamiento oscuro esperado. El séptimo es una diferencia de layout y requiere un análisis independiente. La revisión de Qt exacta del histórico sigue sin fijarse. Las capturas son de ventanas sintéticas y no representan anuncios de un lector externo. [Sondas, diffs, métricas y capturas](PB01-C2-evidence.zip)

### Oráculos nativos y externos

- R170 usó 90 mg iniciales y un salto de 30 mg en 120 h. La segunda integración comenzó a 120,24 h en la malla original. A 120,24 h se obtuvo 49,102317650855 mg frente a 48,950336152733 mg por decaimiento exacto. Error +0,151981498122 mg, +0,310481 %. Con el evento en la malla el error a esa hora fue +7,96e-9 mg. Con el paso de reporte de 0,18 h, la primera notificación pos-salto es 120,06 h y el error cae a +0,03803956019 mg en ese punto. El recibo incluye los cinco estados en nmol, las fronteras de cada llamada y la referencia DOP853. R171 mantuvo una investigación independiente de tolerancia, signo y balance.
- R208 lineal entregó 150 mg/h antes de 24 h con área de 3900 mg frente a 300 mg. A 1 h el estado central agrupado fue 336,7587734 mg frente a 210,7488821 mg en el control directo. En el híbrido, aislando el canal añadido, el total fue 19965 frente a 165 mg y a 0,333410512 h el depósito fue 368,419105 nmol frente a 0. El primer reporte posterior a 120 h del control directo dio 30,762228 nmol. El agrupador de las dos rutas LIN/SPLIT evalúa el primer valor retenido antes del primer nudo al combinar canales. La tasa de síntesis y la identidad de la columna de depósito se controlaron por separado. El control NL de fondo conserva el soporte del segundo canal y coincide con el oráculo escalar en t=6 con error −2,16e-8.
- R249 confirma una diferencia de dominios aun con error aritmético de orden 1e-14 en AUC y AUMC. El informe de decisión cuantifica la diferencia al cambiar cada frontera y qué interpretación adicional necesitaría cada alternativa. R224 conserva la ventana y la procedencia del dato original como cuestiones distintas de la comparabilidad entre escalas.
- R/PKNCA, R 4.6.2, rpy2 3.5.11, PKNCA 0.12.1. Dosis 100 y 120 mg a 25 y 30 mg/h, ambos sujetos cohorte A e intervalos 0–Inf. Con `DUR=4 h` y método lineal ascendente/logarítmico descendente, AUClast 13,4101064033 y 16,0921276840 mg h/L, coincidente con el oráculo a 1e-10. AUCinf.obs 13,7707801636 y 16,5249361963 mg h/L. El caso de tasas solas dio `length = 2` en `PKNCAdose` directo. El smoke embebido agotó 240 s, dos sondas embebidas agotaron 180 s y el arranque con R_HOME fijado abortó con retorno Windows 3221225512 tras errores `CHARSXP`. La causa precisa de la inicialización de R embebido queda abierta.
- W7 usó OpenModelica `v1.28.0-dev.955+g291c3dac50.cmake`, OMPython 4.0.1, paquete `CombiTimeTableSmoke`, clase `TableSignal` y variable `y`. En el corto, tabla 121 caracteres y MAT 115, `y(0)=10`, 25 muestras y error máximo 0 frente a la referencia W7. En el largo, raíz de 212 caracteres y tabla de 281, se escribió la tabla y un XML de inicialización, y se detuvo la recuperación de `y` sin MAT. Es evidencia de dependencia de ruta del fixture. El aviso de inicialización de otro modelo requiere su propio contraste. Se conserva el error de extracción en rutas profundas de los smokes canónicos, incluidos `val(y, 0)` y sufijo de resultado desconocido en CV12.
- Direct OM corto usó `table_low` y `table_high` a 0, 1 y 2 s. Ambos modos devolvieron `[0,0,1]` y `[0,0,2]`, que coinciden con el límite izquierdo en el nudo discontinuo. El MAT leído de forma independiente conserva tiempos de evento. La lectura por la derecha difiere en 1 y 2 unidades a 1 s. Se verificaron PID por caso, salida de los workers propios, ficheros únicos y orden. El controlador intenta cancelar futuros pendientes bajo `fail_fast`. La cancelación de una sesión OMC activa permanece sin cualificar.
- FMPy usó FMI 2.0 Model Exchange, FMU Ryu2022 SHA-256 `44e71e5728609e74be1f9df502d6ea4feab44e375496abddaafa2c11dd3a5a78`. Dos sujetos con semilla 123, un override String nominal y un override inexistente en el segundo caso. El válido preservó ocho muestras con eventos duplicados, tiempo s, masa arterial de alfentanilo kg. Coincidió con RC5 y control FMPy directo con error absoluto 0. El único caso válido aportó al agregado de 720 s, 1,2769508782476762e-9 kg, con denominador 1 de 2. La comprobación no se extiende a PyFMI. El caso negativo dejó una subcarpeta de extracción bajo su raíz aislada, mientras el caso positivo sólo conservó la copia del FMU. Se registra esta observación incidental fuera de los 109 hallazgos. El caso negativo verifica atribución de error.
- El suplemento ejecutó `Sweep_Runners.ipynb` distribuido y su adaptación del libro con kernel local de `om_env`, salidas temporales y fuentes intactas. La copia distribuida terminó en 1 al pasar `subject_id` como parámetro ajeno al modelo. La adaptada terminó en 0, con `subject_id` en metadatos y recuentos high/low/mid de 6/6/6. Malla, contexto y trazas se conservan por sus recibos.

[Resultados numéricos, scripts, artefactos y recibos brutos](PB01-C2-evidence.zip)

## Contabilidad y disposición

Once verificaciones CV se ejecutaron completas, tres quedaron parciales y una quedó bloqueada. Los 37 IDs del plan y F0007 del suplemento tienen un cotejo antes/después, incluso si se conserva la disposición. Se ajustaron quince disposiciones bajo evidencia empírica. Los 109 registros conservan sus identificadores y las columnas completas de C1. Los 255 vínculos se mantienen. El mecanismo común LIN/SPLIT de R208 y el ensayo de reproducción Qt afinan el alcance de vínculos ya registrados, sin convertir por ello las variantes en duplicados.

| Disposición | C1 | C2 |
| --- | ---: | ---: |
| Brecha de calificación | 18 | 14 |
| Calificación acotada obtenida | 0 | 3 |
| Compromiso pendiente | 1 | 1 |
| Control reconciliado | 6 | 6 |
| Defecto actual confirmado | 7 | 7 |
| Diferimiento vigente | 10 | 10 |
| Fallo histórico no reproducido | 0 | 3 |
| Fallo de prueba actual confirmado | 0 | 7 |
| Indeterminado | 13 | 2 |
| Limitación retenida | 21 | 23 |
| Mejora pendiente | 7 | 7 |
| Parcialmente resuelto | 4 | 4 |
| Propuesta sin autorización | 2 | 2 |
| Resuelto con evidencia verificada | 18 | 18 |
| Superado o retirado | 2 | 2 |
| Total | 109 | 109 |

Se conserva el conjunto de siete defectos de fuente en seis incidentes. F0008 se delimita como limitación numérica del caso y F0109 como limitación upstream comprobada. F0031–F0037 registran fallos del fixture actual con alcance medido, y F0038–F0040 una no reproducción acotada. F0045/F0072 y F0074 obtienen calificación dentro del fixture y backend. La escritura de QSettings, después revertida, y la extracción que quedó en el caso negativo FMPy constan como observaciones incidentales fuera del inventario. [Registro integrado](findings-reconciliation-final.tsv) · [Trazas de disposición](reconciliation-disposition-delta.tsv)

## Preparación de PB01.D

CDEC-01 permite evaluar el impacto y dependencias del defecto sin decidir aún una interpretación de los ceros terminales. CDEC-02 y CDEC-03 delimitan qué garantías pueden ponerse en discusión. El diseño numérico, la política temporal y de anotaciones por formato, y el tratamiento del cero final deben revisarse antes de una eventual implementación. La prioridad general puede evaluarse con el corpus disponible.

El D2 exacto, la salida de un lector externo, el arranque de R incrustado, la cancelación real, otros modelos y la causa fina de Qt limitan afirmaciones de calificación y pueden excluirse del alcance de una propuesta sustentada hasta contar con esos recursos. El alcance demostrado de los oráculos permite cerrar C para revisión, sin exigir calificación universal. El coordinador conserva el prompt propuesto para D sujeto a autorización posterior. [Coordinador](../../pyxcybsim_next_product_stage_roadmap.md) · [Decisiones](contract-decisions.md)

## Preservación y validación

El archivo de evidencia reúne los comandos hijos exactos con directorio, intérprete de wrapper, código, duración y modo de terminación en cada log. El registro indexa cada miembro con huella verificable y ruta original. Se preservan los fallos de sonda, instrumental y entorno. El corpus histórico conserva las condiciones y sus propias rutas de origen. Se contrastaron documentos, operadores, fixtures, resultados y límites de calificación. Los archivos editables fueron este informe, las decisiones, los cuatro TSV derivados, el ZIP, el verificador documental y la sección autorizada del coordinador. [Registro de evidencia](empirical-evidence-register.tsv) · [Archivo de evidencia](PB01-C2-evidence.zip)
