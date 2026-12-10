# PB01.B · Clasificación científica, técnica y operativa

Se clasificaron **109 de 109** hallazgos de PB01.A y se formularon **109** preguntas de reconciliación. El suplemento RC5 añadió **0** hallazgos y modificó **0** disposiciones históricas. El estado de implementación de los 109 registros conserva `CURRENT IMPLEMENTATION STATUS — NOT YET RECONCILED`. El autor aprobó PB01.A y autorizó exclusivamente PB01.B. La revisión de clasificación por el autor queda pendiente. [Registro maestro](findings-classification.tsv) · [Inventario aceptado](findings-recovery.tsv) · [Coordinador](../../pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation)

## Identidades y autoridad

| Referencia cotejada al ingreso | Identidad |
| --- | --- |
| Candidato limpio `codex/post-book-01`, con PyxCybSim/main como padre directo | `f70e674dda3cc37782848ce028fa4d35d5b8823e` |
| PyxCybSim/main local, remoto y seguimiento | `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673` |
| PyxCybSim `v1.3.0`, tag anotado y commit dereferenciado, locales y remotos | `6d2eccfd4623336b403bff5791c30c12b35fdcb2` → `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` |
| `simulation_books/main` físico y remoto, Version 1 aprobada y publicada | `1ca06821c06279d54e9c2f0ae6a8f438dffe11b3` |
| `CybSim/workingMPV` físico y remoto | `9b579ecaf7c901230f01ef1292d2bc37c36c9628` |
| Checkpoint local de aceptación y complemento RC5 | `fea4bb33e1ab176caa9fe47e05c2fc7b35155f22` |

Se clasificó con la decisión del autor, los contratos y definiciones, las fuentes y pruebas versionadas, los oráculos independientes y las actas de campaña, en ese orden. Las categorías de naturaleza se asignaron por el hecho de cada caso. El selector de R55 tiene prueba de fallo y control para la revisión de CybSim ensayada. R171 y R224 requieren delimitar un contrato de precisión o tratamiento de tiempos. Manifestación y causalidad ocupan campos distintos. Los resultados, unidades, modalidades, medios y revisiones siguen vinculados a las evidencias de A y a los localizadores del suplemento. [Esquema](classification-schema.md) · [Fuentes](source-register.tsv) · [Evidencias](evidence-register.tsv)

## Recuento

La naturaleza primaria, área y capa de manifestación cuentan cada ID una vez en cada dimensión. Las clasificaciones secundarias y los contextos se solapan. Las **108 asignaciones secundarias** incluyen, por ejemplo, 26 de limitación documentada, 19 de contrato científico y 16 de brecha de calificación. La matriz contiene sus frecuencias, los seis ejes de evidencia y las disposiciones provisionales. Las cifras se refieren al expediente histórico y abarcan observaciones y decisiones. [Matriz de clasificación](classification-matrix.tsv)

### Naturaleza primaria

| Categoría | Registros |
| --- | ---: |
| BRECHA_CALIFICACION | 18 |
| RESUELTO | 14 |
| DIFERIDO | 13 |
| FALLO_PRUEBA | 10 |
| LIMITACION_DOCUMENTADA | 9 |
| OBSERVACION | 8 |
| MEJORA | 6 |
| ENTORNO_RUNTIME | 4 |
| INTEGRIDAD_PERMISOS | 4 |
| RESTRICCION_ACEPTADA | 3 |
| CONTRATO_CIENTIFICO | 2 |
| CUSTODIA | 2 |
| DEFECTO_EVENTOS | 2 |
| DEFECTO_TUTORIAL | 2 |
| FUERA_DE_SOPORTE | 2 |
| PROPUESTA | 2 |
| RETIRADO | 2 |
| BRECHA_REGRESION | 1 |
| DEFECTO_API | 1 |
| DEFECTO_CIENTIFICO | 1 |
| DEFECTO_DIMENSIONAL | 1 |
| DEFECTO_NUMERICO | 1 |
| EMPAQUETADO | 1 |
| Total | 109 |

### Área de software

| Categoría | Registros |
| --- | ---: |
| Workbench y notebooks | 21 |
| Modelica y FMU | 11 |
| Datasets y exportación | 9 |
| Distribución y calificación | 9 |
| Experimentos declarativos | 8 |
| Asistencia LLM | 7 |
| Métricas PK y NCA | 7 |
| Operaciones y tooling | 7 |
| Agente Codex | 5 |
| Motores y eventos | 5 |
| R y PKNCA | 5 |
| Dosis y compilación | 4 |
| Barridos y Monte Carlo | 3 |
| Fundamentos matemáticos y modelos | 3 |
| Study API y población | 3 |
| Modelos declarativos | 2 |
| Total | 109 |

### Capa de manifestación

| Categoría | Registros |
| --- | ---: |
| ADAPTADORES_EXTERNOS | 14 |
| WORKBENCH_PRESENTACION | 14 |
| ASISTENCIA_AGENTE | 12 |
| METRICAS_NCA | 9 |
| DISTRIBUCION | 8 |
| EXPORTACION | 8 |
| WORKBENCH_SERVICIOS | 7 |
| MOTORES | 6 |
| OPERACIONES | 6 |
| ESTUDIOS_POBLACION | 5 |
| TUTORIALES | 4 |
| CODEGEN | 3 |
| DECLARACION_MODELO | 3 |
| COMPILACION_AGRUPACION | 2 |
| DECLARACION_EXPERIMENTO | 2 |
| DOCUMENTACION | 2 |
| FUNDAMENTOS | 1 |
| LOWERING | 1 |
| PRUEBAS | 1 |
| VALIDACION | 1 |
| Total | 109 |

### Elegibilidad provisional

| Categoría | Registros |
| --- | ---: |
| REFERENCIA | 22 |
| LIMITACION | 18 |
| CALIFICACION | 17 |
| RECONCILIAR | 15 |
| DOCUMENTACION | 11 |
| DIFERIMIENTO | 9 |
| CORRECCION | 7 |
| INVESTIGACION | 4 |
| OPERACIONES | 2 |
| PROPUESTA | 2 |
| DISTRIBUCION | 1 |
| REGRESION | 1 |
| Total | 109 |


## Evidencia y causalidad

- **Observación y expectativa.** Se sostienen 103 observaciones específicas y seis quedan documentadas parcialmente. Las expectativas incluyen 29 contratos/invariantes establecidos en su caso, 70 alcances documentados y diez aserciones de prueba. Un código 0 puede acreditar un control técnico, un error esperado o la finalización de un proceso con fallo interno de otro paso.
- **Infracción.** Hay 19 infracciones establecidas en su contexto histórico, incluidas once de asuntos con cierre histórico. Para 28 registros sigue indeterminada, en 47 el caso concuerda con su control o límite y para 15 el eje no aplica. La calificación de los defectos científicos conserva el dominio de cada oráculo.
- **Causa.** 23 mecanismos quedaron delimitados históricamente, nueve casos tienen indicios localizados y 16 no tienen causa determinada. En 61 el eje no aplica. Los indicios de agrupamiento en los dos R208 refieren a distinto consumo de entradas. Una causa común es hipótesis. Qt y el modelo efectivo del agente siguen abiertos.
- **Disponibilidad y alcance.** Hay 47 registros con referencias accesibles para su afirmación acotada, 26 con evidencias parciales, 19 cuyo soporte incorpora selectivamente RC5 y 17 apoyados en la autoridad documental. La síntesis se distingue de los recorridos reales, y la ejecución instalada o portátil conserva el medio efectivo. Los estados de alcance describen 20 casos históricos, 53 controles delimitados y 36 decisiones o fronteras documentales. [Ejes y vocabulario](classification-schema.md#vocabulario) · [Evidencia suplementaria](rc5-evidence-supplement.tsv)

## Invariantes y principales reproducciones científicas

### R170 · F0001 · Propagación no lineal

El salto de 30 mg se aplica al quinto estado en el instante físico 5 d = 120 h. El tramo anterior cierra en 120 h. La malla de reporte tiene paso 0,03 d y su primer punto posterior es 5,01 d = 120,24 h. La ruta histórica inicia el tramo posterior en ese reporte con el estado del evento, por lo que omite la propagación entre ambos. Con `atol=1e-18 mol`, el depósito reportado fue 49,102317650854914 mg, frente a 48,95033615 mg del decaimiento independiente. El exceso fue +0,15198150 mg. Añadir 120 h a la malla recuperó el valor en el control. Las cuatro cantidades restantes conservan continuidad según la sonda. Sus vectores completos siguen sin enumerarse. La normalización LTI de dt con Quantity y el reconocimiento decimal LTI/split son mantenimientos históricos cerrados de otro alcance. [Detalle, ecuación y controles](phase11-details.md#r170--salto-no-lineal-fuera-de-malla--pb01-f0001)

### R197 · F0002 · Bolo aproximado

El invariante integra tasa de administración en su soporte y obtiene la dosis prevista. Para 60 mg, `bolus_dt=6 min` equivale a `0,1 h`. La tasa activa es 600 mg/h y el punto final correcto es 0,1 h. El caso fallido conservó esa tasa pero construyó nudos 0 y 6 en el reloj de horas, con integral 3600 mg. El control de 0,1 h conservó 60 mg. Duración normalizada, tasa y soporte son comprobaciones separadas. La relación con R208 queda como contexto compartido y prueba independiente. [Reproducciones y unidades](phase11-details.md#r197--bolo-aproximado-de-60-mg--pb01-f0002)

### R208 · F0003 y F0004 · Causalidad de la perfusión

| Registro | Fixture y contrato | Observación y alcance |
| --- | --- | --- |
| F0003 lineal | Salto inicial 300 mg y perfusión de **24 a 26 h**, fondo cero. El perfil debe coincidir con bolo solo antes de 24 h. | El agrupado activó el canal desde cero. A 1 h se midieron 336,75877340 frente a 210,74888207 mg centrales. El área de la perfusión dio 3900 frente a 300 mg y 4290 frente a 330 mg con factor 1,10. Nudos directos 0, 24, 26 y salto único recuperaron comienzo y área esperados. |
| F0004 híbrido | Variante Strang/Heun sin primera perfusión, con síntesis de fondo conservada y una perfusión de 165 mg de **120 a 121 h** al depósito. | Depósito de 368,41910524429346 nmol en 0,3334105116925214 h frente a cero. Canal directo dejó cero hasta 120 h. La sonda demuestra fallo de onset, con área total fallida aún sin cuantificar para este caso. |
| Control NL | Fixture de 0 a 10 con fondo `[0,1]`, entradas equivalentes de tasa 1 o dos de 0,5 en `[5,7)`. | Coincidieron firmas, trayectorias y control sin perfusión antes de 5, dentro de la tolerancia de la prueba. El resultado acredita ese caso de agrupamiento no lineal. |

El canal directo separa la serie aplicada y el registro de eventos exportado. Los recibos mantienen las tres rutas, el escalado, el fondo activo y el horizonte propios. [Controles y exportación](phase11-details.md#r208--inicio-de-perfusión-y-controles--pb01-f0003pb01-f0004)

### R236 · F0005 · Reutilización de nodos

Un `GridNode` 2×3 válido produce seis casos con `SweepPlan` directo y con el nivel `grid`. `StudyPlan` falló al compilar `expert(node)` por un `isinstance` sobre el protocolo `SweepNode` sin `runtime_checkable`. El caso `sequence` produjo dos y la sonda con excepción esperada reprodujo el fallo. La expectativa del camino afectado es preservar overrides/metadatos y generar los mismos seis casos a partir de ese nodo. [Sondas y fuentes](phase11-details.md#r236--reutilización-de-un-nodo-con-expert--pb01-f0005)

### R249 · F0006 · Ventanas y estimadores

En las 16 muestras horarias de `exp(−t/5)`, amplitud normalizada y cero artificial a 15 h, la integral observada aplica log-trapecio descendente hasta 14 h y trapecio final de 14 a 15 h. Da 4,72635471818652. La selección terminal abre en el índice 12, el ajuste usa los positivos 12–14 y obtiene λz = 0,2 h⁻¹. La cola extrapolada se integra desde 14 h y el total llega a 5,030405031312609. El dominio 14–15 h queda en ambos términos. El exceso sobre el oráculo 5 es `exp(−2,8)/2`.

En el modo de dosis única, las interfaces de perfil de MRT y Rbar rechazan el último cero. Se conservan por separado la selección del ajuste, su pendiente, el origen de extrapolación, la suma de integrales, la admisibilidad del perfil y las definiciones de AUC, AUMC, MRT y acumulación, además del límite entre métricas estructurales y estimadores muestrales. La evidencia demuestra el solapamiento de AUC para el fixture. Quedan como preguntas científicas la región de observación de cada estimador y el tratamiento del cero final. Los aplazamientos M4 sobre auxiliares y métricas estructurales mantienen sus definiciones y unidades. [Derivación, fuente y rechazo](phase11-details.md#r249--momentos-de-un-perfil-con-cero-final--pb01-f0006) · [Autoridad M0.G y M4](../../pyxcybsim_next_product_stage_roadmap.md)

### R40/R202 · F0007 · Tutorial distribuido

La celda 19 construye `subject_id` como override de un modelo estricto y falla con `UnknownOverrideKeysError`. El chequeo del runner atestigua el rechazo de claves ajenas al modelo. La adaptación publicada lleva identidad, terapia y administración en metadatos de caso, ejecutó 22 celdas y cotejó 18 casos agrupados. El defecto histórico corresponde al cuaderno distribuido. [Fuente y adaptación](phase11-details.md#r40r202--tutorial-de-barridos-distribuido--pb01-f0007)

Otras preguntas científicas acotadas son la garantía de positividad bajo tolerancia absoluta en la cola de R171 (F0008), la comparabilidad de escalas y retención de extremos en R224 (F0016) y las 187 diferencias Ryu sin listado de claves (F0105). R320 (F0042) caracteriza el efecto de muestreo sobre métricas y R321 (F0041) conserva contraejemplos de estabilidad y observabilidad para oráculos futuros. PKNCA requiere un seguimiento separado de identidad de intervalo, tratamiento de tasas/duración, versiones y advertencias (F0018, F0075, F0109). [Preguntas y oráculos](reconciliation-questions.tsv)

## Workbench, runtimes y producto

### Qt

Los diez nodos exactos y sus revisiones aparecen en el registro maestro y en el detalle histórico. Qt QPA offscreen con Fusion y escala 1 registró 173 éxitos y 10 fallos. El contrato de prueba cubre cuatro comprobaciones visuales de paleta (`assert False` sin luminosidad impresa, F0031/32/36/37), dos esperas de transición (`until` agotado, F0033/34), cambio geométrico de memoria de 458×273 a 444×222 (F0035) y tres alturas de **183 frente a 195** (F0038 Explain-False, F0039 Review-True, F0040 Review-False, a 480×700). El resultado de cada nodo queda establecido como aserción histórica fallida. El alcance del contrato de producto, Qt exacto, tiempos de interacción, estilo, layout y vigencia de expectativas requieren el contraste pareado de esos nodos en escritorio visible. Los éxitos instalados de v13 y los ensayos de escritorio de F son controles de recorridos distintos. [Nodos, aserciones y log](phase11-details.md#lote-qt-v14--pb01-f0031pb01-f0040)

### Monitor, exportación y medios

- **Monitor.** D-FIX-01 cerró la pérdida del último resultado válido, con 5→5, cinco CSV, diagnósticos del intento nuevo y sustitución con otro éxito. F0025 trata identificación del resultado retenido y presentación del fallo o antigüedad. F0026 trata el límite de vista previa y el export completo que conserva el pico 99 en la fila 501, frente a 1 en la vista de 500. Los oráculos de procedencia, retención, preview y exportación siguen identificados. El acta conserva el cierre y falta el recibo primario de retención. [R303 y D-FIX-01](phase11-details.md#exportación-excel-y-monitor--pb01-f0023pb01-f0026)
- **Excel.** El intérprete D1R escribió CSV y falló XLSX tras buscar el módulo ejecutable `openpyxl`. El inventario D1 contiene stubs y `om_env` escribió y releyó ambos formatos. El fallback Workbench devolvió `ok=False`, aviso, JSON de 501 registros en `written_paths` y preferencia XLSX en `table_formats.dataset`. La obligación de empaquetado y el diagnóstico son preguntas separadas. La igualdad de payload D1/D2 respalda identidad, con la cualificación XLSX de D2 aún específica y pendiente. [V15/V33/V41 y procedencia](phase11-details.md#exportación-excel-y-monitor--pb01-f0023pb01-f0026)
- **Runtimes.** La sensibilidad de profundidad de ruta de OpenModelica y la falta de memoria de su compilador en un intento paralelo se distinguen del driver, los positivos secuenciales y la identidad de resultados. La calificación real FMU tiene FMU/ABI/FMPy identificados. Resultados sintéticos y fake-first sostienen rutas de puente, control de fallos o población bajo su propio alcance. Falta calificación real de OM paralelo, población externa estocástica y combinaciones concretas por runtime. PKNCA 0.12.1 conserva su caso de tasas solas con fallo y duración explícita con PASS. [Suplemento RC5](RC5-supplement.md) · [Cruces en el registro](findings-classification.tsv)
- **Asistencia y agente.** Los controles atribuyen capacidad a perfil y artefacto, modo, proveedor, ruta de generación/embedding, entrega de contexto y consentimiento. La selección de Review, identidad de fuente, permiso efectivo y atribución para Undo son hechos separados. El modelo confirmado de hilo y un turno Codex-managed D2 están acreditados por recibo redactado. El modelo efectivo permanece sin observación directa. Undo deshabilitado, Interrupt sin ejercicio, configuraciones de otros proveedores y piloto SIWC quedan con su alcance propio. [Gate F](../pyxcybsim_1_3_gate_f.md) · [Recibos F-LIVE](rc5-evidence-supplement.tsv)
- **Restricciones aceptadas.** Firma `NotSigned` del D2 identificado, transición limpia RC13 per-user con datos persistidos del oráculo, SOURCE/avisos correspondientes y garantías Source de B1 en NTFS fijo local. Los puntos de corte de proceso y la conservación del destino de tercero tienen exclusiones de pérdida eléctrica, filesystems no calificados y borrador sin preparación completa. La decisión de publicación del instalador corresponde al autor. [B1](../workbench_source_integrity_b1.md) · [Gate F](../pyxcybsim_1_3_gate_f.md) · [Release](../pyxcybsim_1_3_public_release.md)

## Disposiciones, dependencias y custodia

Los 14 cierres y las dos retiradas quedan como referencias históricas, con recuento y disposición originales íntegros. Entre los 13 diferimientos, cinco registros recogen la ratificación D1–D7 del autor, cuatro corresponden a alcances diferidos aceptados (IOV, exclusiones DSL, DB post-V1 y Track K), y cuatro conservan previsiones de diseño que requieren reconciliar autoridad (binding automático, timeout real, ejecución NONMEM y endurecimiento del scaffold interno). F0078 y F0088 son propuestas sin autorización con dependencia y entorno propios. Las cifras de elegibilidad expresan posibles relaciones con un backlog. La oportunidad de presentación de R303 y las limitaciones autorizadas de F conservan las disposiciones cerradas como D-FIX-01, B1 y la retirada RDX3. [Registro y disposiciones](findings-classification.tsv) · [Matriz](classification-matrix.tsv)

Las relaciones conservan hipótesis y comparación por fixture. El alcance común de F0045/F0072 puede compartir una calificación de paralelismo, con oráculos diferenciados de recursos y colisión. F0077 puede ser una dependencia de F0078. El diseño de estudios congelados requiere autoridad propia. R197, ambos R208, R170 y su mantenimiento LTI/split tienen pruebas independientes. La retención del Monitor, la identificación de procedencia y el alcance de preview/exportación se reconcilian por criterios distintos. La estimación D2 XLSX usa su medio exacto. [Relaciones y criterios por hallazgo](reconciliation-questions.tsv)

La copia RC5 indicada por el autor coincide con el manifiesto histórico. Se cotejaron 230 miembros en tipo y tamaño y 29 contenidos por SHA-256. Se recuperaron recibos redactados de F-LIVE, las repeticiones offline, el resultado focal F-OM-01 y algunas trazas D/E. Persisten los tres originales de D indicados en el suplemento, los B1 primarios, D2 XLSX, pares visibles Qt, el manifiesto temporal v41, el vector completo R170 y granularidad histórica .modelspec/Ryu. La cobertura aceptada de A se conserva en 10 áreas completas para el corpus y 6 parciales. [Complemento y límites](RC5-supplement.md) · [Brechas restantes](rc5-gap-supplement.tsv) · [Matriz de A](coverage-matrix.tsv)

## Handoff

Una vez que el autor acepte B y autorice C, se fijarán referencias actuales de fuente, pruebas y medios antes de comparar. Las preguntas enlazan autoridad, revisión, medio, evidencia, brecha y oráculo propuesto. Los primeros cotejos serán documentales y estáticos por contrato y artefacto. Para cada asunto se registrará si sigue aplicando, fue corregido o superado, corresponde a una exclusión/limitación o requiere evidencia adicional. La deduplicación definitiva pertenece a C, con trazabilidad de todos los IDs y control de casos independientes. PB01.D y PB01.E conservan prioridad y planificación de implementación. [Preguntas de PB01.C](reconciliation-questions.tsv) · [Propuesta de encargo en el coordinador](../../pyxcybsim_next_product_stage_roadmap.md#pb01c--proposed-phase-prompt)

PB01.B usa validación documental y estática. Se conservan producción, declaraciones, pruebas, notebooks, artefactos publicados y fuentes de terceros. Los códigos de salida de ensayos históricos conservan su propio contexto. La fase no ejecutó una campaña nueva de ciencia, Qt, OpenModelica, FMU, R/PKNCA ni tráfico a proveedores. [Comprobaciones RC5](RC5-supplement.md#comprobaciones-del-checkpoint)

## Validación de PB01.B

El verificador complementario comprobó la identidad de los ficheros de A, la relación con sus fuentes y evidencias, los 109 IDs, las preguntas, los recuentos, la autoridad de los diferimientos, los oráculos obligatorios y el ámbito del diff. Repitió la identificación documental de medios y del corpus del libro y el cotejo selectivo de RC5. Resultado 0 en `pb01b-classification_192307.log`. El primer ensayo del verificador, `pb01b-classification_192230.log` (1), detectó que el lector del esquema omitía dígitos en códigos como RC5. Se corrigió el lector. El ciclo de vida de notas dio 0 en `pb01b-notes-lifecycle_192229.log`, con `git diff --cached --check` también en 0. Los recibos del wrapper están bajo `notes/agent-runs/2026-12-10/` en el worktree de campaña y guardan el comando y su salida. [Verificador complementario](../../../tools/agent/check_post_book_01_classification.py)
