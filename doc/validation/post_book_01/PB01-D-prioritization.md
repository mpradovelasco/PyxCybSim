# PB01.D · Impacto, priorización y consolidación estratégica

**PRIORITIZATION COMPLETE / STRATEGIC CONSOLIDATION DELIVERED / DOCUMENTARY VALIDATION PASS / AUTHOR REVIEW PENDING.** El autor aprobó A, B y C, incluidos C1, C2 y sus brechas específicas. Version 1 del libro permanece **COMPLETE / AUTHOR APPROVED / PUBLISHED**. POST-BOOK-01 sigue **IN PROGRESS**. PB01.E queda **NOT STARTED**. Cambios del software de producción **NONE**. [Coordinador](../../pyxcybsim_next_product_stage_roadmap.md)

## Admisión y fuente de verdad

PB01.D se autorizó como única fase en `stop_after_each_phase`, con `MAX_PHASES_PER_RUN=1`. El worktree existente `codex/post-book-01` estaba limpio. La cadena aceptada y los comparadores se verificaron por Git local, referencias de seguimiento y consultas remotas de sólo lectura cuando correspondía.

| Autoridad | Identidad verificada |
| --- | --- |
| A | `f70e674dda3cc37782848ce028fa4d35d5b8823e` |
| A aceptado y suplemento RC5 | `fea4bb33e1ab176caa9fe47e05c2fc7b35155f22` |
| B | `b94663a607bedb9531d4eaba2635323f76cbc67c` |
| C1 | `600bbd576d91eafb96d99a88d814a07323edd0c7` |
| C2 y punto de partida aceptado | `161ecadd877645e5c9dcb01863d5c63617c95554` |
| PyxCybSim/main | `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673` |
| Objeto anotado v1.3.0 → commit | `6d2eccfd4623336b403bff5791c30c12b35fdcb2` → `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` |
| simulation_books/main | `1ca06821c06279d54e9c2f0ae6a8f438dffe11b3` |
| CybSim/workingMPV | `9b579ecaf7c901230f01ef1292d2bc37c36c9628` |
| RC5 | `E:/Backups/PyxCybSim-preservacion-RC5-20261202`, manifiesto SHA-256 `4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4` |
| Archivo empírico C2 | SHA-256 `d67d4ef86fa8d91dee60efd9f20338f4a7fbae58abc1f7003ab3e78de38c94e5` |

Las identidades esperadas coincidieron. Las consultas remotas privadas se obtuvieron en modo no interactivo con sus permisos existentes. Se readmitió C2 mediante su validador antes de editar. El entorno de verificación documental fue `om_env`, Python 3.12.16, con `core` y `gui` resueltos al editable del checkout principal y metadatos de distribución 1.3.0. El registro de C2 es la fuente de las disposiciones vigentes. Los recibos de A/B y RC5 conservan su propio alcance histórico. [Recuperación A](PB01-A-recovery.md) · [Clasificación B](PB01-B-classification.md) · [Reconciliación C1](PB01-C-reconciliation.md) · [Evidencia C2](PB01-C2-dynamic-reconciliation.md) · [Suplemento RC5](RC5-supplement.md) · [Brechas](recovery-gaps.md)

La afectación editable es documental y de tooling de verificación. La evaluación lee las fronteras de entradas, motores, StudyPlan, datasets, Metrics, runtime externo, Workbench y entrega. Se leyeron los prompts de planificación, ejecución y traspaso y se aplicaron los flujos de simulación, estudio, datasets, métricas e integración a las fronteras de cada candidato. Las declaraciones siguen siendo autoridad de su generación, y los adaptadores conservan su frontera respecto de medidas científicas y exportes. El libro, CybSim, env, pruebas, código, notebooks y medios publicados siguen protegidos.

## Inventario y criterio aplicado

El análisis distingue consecuencia científica, funcional y operacional, detectabilidad del problema, alternativa en el fixture, evidencia, incertidumbre, dependencia, alcance relativo y riesgo. Las tres dimensiones de impacto son independientes. Una consecuencia de alto impacto puede conducir a una investigación si falta especificar el contrato. La prevalencia de uso es `UNKNOWN`. La urgencia permite seleccionar focos, y las dependencias gobiernan qué puede ejecutarse primero. [Método y vocabulario](prioritization-methodology.md) · [Evaluación individual de 109 IDs](findings-prioritization.tsv)

| Disposición vigente C2 | Registros |
| --- | ---: |
| Defecto actual confirmado | 7 |
| Fallo de prueba actual confirmado | 7 |
| Fallo histórico no reproducido | 3 |
| Resuelto con evidencia verificada | 18 |
| Parcialmente resuelto | 4 |
| Limitación retenida | 23 |
| Brecha de calificación | 14 |
| Calificación acotada obtenida | 3 |
| Diferimiento vigente | 10 |
| Mejora pendiente | 7 |
| Compromiso pendiente | 1 |
| Control reconciliado | 6 |
| Propuesta sin autorización | 2 |
| Superado o retirado | 2 |
| Indeterminado | 2 |
| Total | 109 |

Se conservan 255 relaciones y cero duplicados definitivos. CV01–CV15 aportan once completos, tres parciales y uno bloqueado. El suplemento S01 para F0007 se completó de forma independiente. Las 15 modificaciones de disposición pertenecen a C1→C2. PB01.D preserva todas las disposiciones vigentes y añade sólo juicios de planificación. [Registro final](findings-reconciliation-final.tsv) · [Resultados empíricos](empirical-verification-results.tsv) · [Disposición C1→C2](reconciliation-disposition-delta.tsv)

| Familia primaria | Hallazgos | Candidatos | Foco |
| --- | ---: | ---: | --- |
| 1 · Corrección científica y numérica | 12 | 5 | Dosis, evento NL, contrato/corrección de cola y precisión |
| 2 · Función y regresión | 19 | 6 | StudyPlan, tutorial, ModelSpec, tema, viewport y Monitor |
| 3 · Calificación y operación | 49 | 9 | Medio, entornos externos, accesibilidad, Source y arnés |
| 4 · Consolidación arquitectónica | 11 | 2 | Contratos de datos y discontinuidad |
| 5 · Evolución estratégica | 18 | 3 | Dueños de asistencia, DB Workbench y entradas externas |
| Total | 109 | 25 | Tres observaciones incidentales en un registro separado |

La urgencia individual asigna 3 crítica científica, 7 alta, 27 media, 24 baja, 21 diferida/decisión y 27 referencia histórica. Entre los 25 candidatos hay cuatro correcciones acotadas con base suficiente para planificar e I04 condicionado al contrato, cuatro diseños de contrato, dos investigaciones, tres investigaciones con calificación, cinco calificaciones condicionadas, un mantenimiento de pruebas, una mejora, un control de validación, un compromiso con puerta y dos remisiones a autoridades existentes. Los siete defectos de fuente representan seis incidentes. F0003 y F0004 comparten I01 con F0002, conservando tres obligaciones observables. I03 e I04 se relacionan con el mismo F0006 y separan la decisión científica de la corrección. [Candidatos y aceptación futura](candidate-interventions.tsv) · [Matriz de contabilidad](prioritization-matrix.tsv)

## Prioridades científicas

### I01 · Entradas, duración y causalidad

R197 confirma que la tasa de 600 mg/h se calcula con la unidad declarada mientras el nudo final usa la duración sin convertir al reloj del modelo. Los ensayos de una misma dosis 60 mg dieron 60 mg en 0,1 h, 3600 mg en 6 min, 216000 mg en 360 s y 2,5 mg en 1/240 d. La equivalencia de hora, minuto, segundo y día tiene cuatro transformaciones que deben verificar por separado duración, tasa, inicio, fin y masa. El soporte incorrecto puede pasar sin diagnóstico aun cuando la amplitud sea correcta.

R208 confirma un mecanismo posterior. El compilador de perfusión define sus nudos, y el agrupador LIN/SPLIT evalúa el primer valor retenido antes del primer nudo de la contribución de evento. El caso lineal previsto a 24 h entregó 3900 frente a 300 mg. A 1 h, el central fue 336,7587734 frente a 210,7488821 mg. El híbrido previsto a 120 h entregó 19965 frente a 165 mg en el canal aislado. A 0,333410512 h su depósito fue 368,419105 nmol frente a cero. La función de retención puede tener otra intención para las señales de fondo. La intervención más acotada pertenece al compilador y al consumidor de agrupación de eventos, con pruebas en los motores consumidores. Coordinar ambos frentes preserva contratos de soporte y unidades, con correcciones causales separables. Conservar controles de perfusión ordinaria, salto exacto, rutas directas, fondo/síntesis, canal B, agrupación NL y equivalencias de entrada. Verificar inicio aunque el área coincida. [CV05/CV06 y recibos](empirical-verification-results.tsv) · [Relaciones CR0009 y CR0015–17](reconciliation-relationships.tsv)

### I02 · R170, tiempo físico antes del siguiente reporte

Para el salto de 30 mg a 120 h, el estado del depósito se suministró a la integración siguiente como si ya correspondiera a 120,24 h. Observado 49,102317650855 mg, referencia de decaimiento 48,950336152733 mg, diferencia +0,151981498122 mg. El control de evento en malla da error aproximado 7,96e-9 mg. La malla de paso 0,18 h acorta el tramo omitido a 0,06 h y reduce el error. La propiedad que debe defenderse en NL es salto en el instante físico, estado post-salto y propagación hasta el reporte. Cotejar vector y fronteras por analítica y DOP853. I02 puede avanzar de manera independiente de I01 con oráculos temporales compatibles. F0091 y F0092 conservan los cierres de normalización LTI y propagación lineal/split en malla decimal. [CV04 y competencias de simulación](PB01-C2-dynamic-reconciliation.md#oráculos-nativos-y-externos)

### I03 e I04 · R249, dominios y compatibilidad válida

La serie suministrada tiene la exponencial `exp(-t/5)` a 0–14 h y cero a 15 h. El oráculo del perfil observado usa recta en su último intervalo, mientras la cola legacy desde 14 h sigue el ajuste exponencial. Legado suma AUC 5,0304050313 y AUMC 25,4358054488, comparados con 5 y 25 del exponencial subyacente. El solape se demuestra en el intervalo 14–15 h para cualquier orden entero permitido por el operador en ese fixture. El expediente aporta antiderivadas y contrastes numéricos de orden 0–3. Para el perfil suministrado, ventana completa más cola a partir de 15 h sustrae 0,0551149713 de AUC y 0,7982491126 de AUMC. Prefijo con frontera 14 h resta las contribuciones observadas 0,0304050313 y 0,4358054488. Cada alternativa de dominio resuelve el doble conteo y tiene su propia interpretación del dato cero y de continuidad.

Con dosis 100, CL legado 19,87911498 y Vss 100,51701561 pasan a 20,09933065 y 99,53156203 con la ventana completa y cola desplazada, o a 20 y 100 con el prefijo. La prioridad alta se aplica a la preparación del contrato y a la eventual corrección de `moment`, `auc`, `aumc`, `CL_moments` y `Vss_moments` en la rama acotada, incluidas variantes fraction/adaptive comprobadas y sus dependientes declarativos donde usan la cola. VCLz consume CLz suministrado y el control no hereda directamente el solape. CDEC-01 permite cambiar el número matemáticamente incorrecto conservando estimando, firmas, formas de retorno, unidades y rutas válidas. Las métricas estructurales, ventanas finitas y el rechazo estricto M1/M2 quedan protegidos. La puerta de autor seleccionará política de muestra final, estimando, diagnóstico y eventual migración/comunicación. Se permite preparar comparadores para resultados conservados históricamente. La información disponible no identifica una política BLOQ, de censura o de imputación. [CDEC-01 y efectos cuantificados](contract-decisions.md#cdec-01--r249-y-los-dominios-de-integración) · [Puerta DG03](planning-decisions.md#pb01-dg03--r249-política-terminal-y-migración)

### I18 y I17 · Precisión de cola, compatibilidad y extrema

R171 es limitación retenida. La cara no negativa del modelo es entrante o tangente. La referencia de depósito a 60 d es +7,52255e-7 mg, frente a −5,12278e-5 mg con `atol=1e-12 mol`. A menor masa inicial, 0,9 mg, se observaron 777 muestras negativas y el error a 60 d se redujo a −3,9933e-13 mg con tolerancia estricta. La equivalencia h/d y mol/nmol, los balances y la integración independiente delimitan los resultados. El error pequeño frente al depósito inicial puede ser material para una conclusión sobre la cola. CDEC-02 requiere caracterizar escala por estado, tolerancia y dominio; el control de error local del solver no equivale a garantía de signo o cota global. Recomiendo documentación focal de aplicabilidad y considerar diagnóstico/balance antes de prometer otra garantía. El criterio de escala y un eventual método preservador de positividad requieren objetivos científicos propios.

R224/R225 justifican prioridad alta para definir contrato, conservando F0016 indeterminado y F0017 mejora pendiente. La equivalencia 120 h y 5 d y el factor 24 de tasas funcionan al convertir coherentemente ambas tablas. Mezclar 5 d y 48 h sin coordenada común hace comparables números de tiempo que no lo son físicamente. Convertir mol en nM necesita una relación física como volumen. Normalizar dosis y normalizar observable son operaciones con bases diferentes. En el fixture, 1441 h retiene el dato de 1440 h, 39,0375361580 nM, sin etiquetar ese tiempo de procedencia. El máximo muestreado nativo a 273,063209 h queda fuera de 0–48 h, cuyo máximo reportado es 45,571210 nM a 48 h. Las tablas ensayadas no emiten anotación de máximo conservada. El control analítico distingue máximo de muestras, de interpolante lineal, de ZOH, continuo y restringido a horizonte. Así se preservan dos decisiones componibles por formato, una de comparabilidad y otra de consulta/retención/anotación. Si una futura anotación mantiene la referencia nativa fuera de ventana, debe comunicar su procedencia y horizonte. La pauta administrada frente al historial registral de R219 y la procedencia manual quedan explícitas en el mismo dueño de datos, con criterios independientes. [CDEC-02 y CDEC-03](contract-decisions.md) · [Puertas DG04/DG05](planning-decisions.md)

## Prioridades funcionales y de regresión

- **I05 · F0005 R236, alta.** El GridNode válido 2×3 falla con `TypeError` al compilar `StudyPlan.expert` en la comprobación de `SweepNode`. `SweepPlan` directo y `StudyPlan.grid` producen los seis casos con los mismos overrides, metadatos y orden. El protocolo, validación de payload y compilador de estudio son la frontera de propiedad. Una regresión positiva debe cotejar identidad, parámetros y orden de todos los casos, además del rechazo de claves de modelo desconocidas. La elección de `runtime_checkable` requiere valorar la interacción con otros nodos y callers. [CV07](empirical-verification-results.tsv)
- **I06 · F0007 R40/R202, alta.** La copia del cuaderno distribuido falla por el override `subject_id`. La adaptación del libro con metadatos da 18 resultados, seis por cada terapia. El cuaderno de la fuente distribuida y el manifestado en D1 tienen SHA-256 `1a6b83fb3787704379a9e564baf2785c4c92646be8b9d6e885178c51e6f00053`. El recibo de paridad histórica vincula el payload D2. Conviene corregir el ejemplo y probar la fuente que viaja con el medio, con runner estricto y libro publicado preservados. [S01](empirical-verification-results.tsv) · [Identidades de medios](reconciliation-authorities.tsv)
- **I07 · F0060, media.** Dos pruebas persistidas fallan al buscar la ruta retirada de ModelSpec antes de lanzar el CLI. Dry-run lineal e híbrido y consolidación operaron en sus rutas vigentes, sin generar salidas. La regresión pertenece a las pruebas, con declaración fuente y límites del contrato de generación preservados. [CV13](empirical-verification-results.tsv)
- **I10 · F0025/F0026, media.** D-FIX-01 sigue cerrado en F0096. Monitor retiene y exporta el último resultado válido. Provenance relaciona el artefacto con su corrida, y Execution conserva el diagnóstico del intento fallido. El fixture 501 muestra 500 filas y máximo 499, mientras CSV conserva 501 y máximo 9999. Se propone mejorar la señal visible de identidad, antigüedad y truncamiento de preview con export completo. F0099 y la retirada del residual de productores siguen vigentes. [CV03](empirical-verification-results.tsv)

### I08/I09 · Workbench y Qt

Los diez node IDs íntegros están en `original` del registro individual. Se conservan por identidad y por modalidad. Qt/PySide 6.11.3, Fusion, 96 DPI lógicos, DPR 1, fuente emparejada y escritorio local visible frente a la pantalla virtual offscreen caracterizan el ensayo. Los siete fallos coinciden en original offscreen, copia offscreen y copia visible. El contraste descarta una explicación universal basada en QPA, con causa aún sin atribución definitiva por nodo.

| ID | Variante histórica y propiedad independiente | Resultado actual |
| --- | --- | --- |
| F0031 | Perfil oscuro acoplado, apertura/rol Text | 37 frente a >160 |
| F0032 | Perfil oscuro flotante, apertura/rol Text | 37 frente a >160 |
| F0033 | Activación acoplada, secuencia dark/light/dark | Primera transición agota 4 s, lightness 37 |
| F0034 | Activación flotante, secuencia dark/light/dark | Primera transición agota 4 s, lightness 37 |
| F0035 | Estado Review/memoria, invariancia de viewport | 458×273 → 444×222 |
| F0036 | Sesión oscura acoplada, con borrador, teclado y foco | 37 frente a >160 |
| F0037 | Sesión oscura flotante, con borrador, teclado y foco | 37 frente a >160 |
| F0038 | Adjuntos Explain acoplado, 480×700 solicitado | 212 px, umbral 195 px, histórico 183 px |
| F0039 | Adjuntos Review flotante, 480×700 solicitado | 212 px, umbral 195 px, histórico 183 px |
| F0040 | Adjuntos Review acoplado, 480×700 solicitado | 212 px, umbral 195 px, histórico 183 px |

Agrupar los seis nodos de tema para investigar propagación de paleta, rol efectivo y contraste con los mismos controles. Mantener el oráculo geométrico de F0035 y sus acciones funcionales en I09. Sólo se promoverá una intervención de producto con contrato vigente y causa comprobada. Las tres alturas históricas son no reproducciones acotadas con revisión Qt histórica sin resolver. El montaje de un futuro ensayo instrumental debe acreditar aislamiento antes de arrancar. [Evaluación individual y node IDs](findings-prioritization.tsv) · [Comparación Qt C2](PB01-C2-dynamic-reconciliation.md#verificación-qt-y-accesibilidad)

## Calificación y robustez operativa

| Candidato | Alcance que se conserva | Próxima decisión o evidencia |
| --- | --- | --- |
| I11 · D2/Excel | DEV con openpyxl escribió/releyó. Portable exacto excluía módulo ejecutable y D1R tuvo fallo de import en su flujo. Workbench conserva evidencia de JSON efectivo y aviso. CV02 encontró 1.2.0 y quedó bloqueado para D2 1.3.0 asset 822853639. | Decidir política de Excel opcional y señal de formato efectivo. Para calificar instalación, verificar payload/intérprete, XLSX real y valores/filas. |
| I12 · R/PKNCA | Preflight y Rscript acreditan R 4.6.2 y PKNCA 0.12.1 en su fixture. Tasas 25/30 mg/h para 100/120 mg con 4 h explícitas producen AUClast 13,4101064/16,0921277 mg h/L por oráculo independiente. Rechazo upstream de tasa sola. rpy2 3.5.11 con R embebido agotó tiempo o abortó. | Investigar arranque y diagnóstico bajo combinación reconocida, preservar intervalos/avisos y comparar estimandos, método y horizonte coherentes. |
| I13 · OM y ruta | W7 con OM 1.28.0-dev.955+g291c3dac50.cmake/OMPython 4.0.1 obtuvo `y(0)=10`, MAT y 25 filas en tabla de ruta de 121 caracteres. Tabla de 281 caracteres en raíz profunda falló al extraer `y`, sin MAT. | Desambiguar ownership de directorio, runtime y recuperación; comparar modelo, variable y artefacto byte a byte. Los avisos de inicialización tienen otro fixture. Umbral general desconocido. |
| I14 · Direct OM | Dos workers reales en raíz corta y secuencial conservaron orden y artefactos por caso. El rechazo de `timeout_seconds` precede al despacho y la cancelación pendiente tiene otra garantía que una sesión activa. | Acotar semántica y prueba de un proceso activo propio, con diagnóstico, terminación y limpieza. El control de ruta corta puede habilitar este ensayo sin arreglar profundidad. |
| I15 · FMI y población | FMPy 0.3.20 real, FMI 2.0 Model Exchange y FMU Ryu2022 exacto. Caso válido con ocho muestras, diferencia 0 respecto a control directo, caso inválido atribuido y agregado con denominador 1/2. | Sólo calificar otros FMU/ABI/medios si se necesitan. PyFMI mantiene evidencia de payload y requiere ejecución propia. Revisar extracción del fallo por separado. |
| I16 · Lector externo | Teclado, foco y QAccessible acreditados. Narrator presente sin interacción externa verificable. | Seleccionar versión AT, medio, escritorio visible y oráculo de navegación/locución con fixture sintético. Reutilizar controles locales de accesibilidad y guard de aislamiento. |
| I20/I21 · Source y distribución | B1 protege identidad y propiedad en su alcance NTFS local. D1/D2 conservan paridad de payload, SOURCE byte-identidad en dos builds y D2 per-user sin Authenticode aceptado. | Definir cuándo merecen prueba otros filesystems, recuperación, migración, dependencias, repetibilidad o firma. Los recibos B1 ausentes y la custodia selectiva RC5 limitan extensión de garantías. |

I13 y I16 tienen urgencia alta operacional condicionada al objetivo de soporte correspondiente. Los controles fake-first verifican contratos y aislamiento propios. Preflight e importación verifican sólo disponibilidad o configuración. Esta fase aporta análisis documental de las ejecuciones C2, cuyos recibos conservan errores, bloqueos y resultados originales. [Resultados y fronteras](empirical-verification-results.tsv) · [Medios y compatibilidad](reconciliation-authorities.tsv)

## Observaciones incidentales y autoridad de los contratos

- **PB01-INC01 / I25.** La primera copia Qt omitió el conftest canónico y modificó once valores compartidos. Se restauraron y verificaron ambas vistas, con marcas de escritura conservadas. Treinta repeticiones aisladas no cambiaron preferencias. El requisito futuro se cumple acreditando guard y fixture antes del arranque instrumental. La clasificación es operacional de pruebas.
- **PB01-INC02 / I15.** El caso negativo FMPy dejó extracción en su raíz aislada. El éxito del otro caso y la atribución no acreditan interferencia. Conviene acordar retención diagnóstica, limpieza y caducidad en la raíz poseída si se amplía el uso de lotes. La observación por sí sola no acredita incumplimiento.
- **PB01-INC03 / I19.** Direct OM expone a través de `om_runtime._extract_outputs` la consulta `val` del runtime para el tiempo pedido. En el fixture la observación es de límite izquierdo. MAT contiene ambos lados; el valor por la derecha difiere a 1 s. La documentación y la llamada inspeccionadas no fijan una convención de lado universal de Direct OM. NL documenta post-jump en su motor. Los constructores de datasets externos recorren las muestras y Phase 22A admite tiempos repetidos. El DSL de métricas aplica su regla de rechazo donde está documentada. La especificación futura debe distinguir resultado puntual, resultados con tiempos repetidos, malla y estimando PK en el consumidor, con decisión por productor/consumidor.

[Registro incidental y recibos](incidental-observations.tsv) · [Diseño de series externas](../../archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_timeseries_analysis_design.md) · [Extracción OM](../../../core/models_mo/om_runtime.py)

## Evolución y propiedad estratégica

- **Metrics.** M0, M0C y M1–M4 conservan cierre y evidencia aprobados. D1 auxiliares observables/estructurales, D2 momentos de entrada/sistema, D3 variantes de F, D4 aproximaciones y extremos, D5 entradas generales, D6 ampliación DSL y D7 nuevas coordenadas/unidades siguen aplazados. La inferencia general de F desde exposición de Eq. 240, MLMA y Fabs tisular conservan exclusiones. I03/I04 delimitan una obligación puntual distinta. [M0.G y M4](../../pyxcybsim_next_product_stage_roadmap.md)
- **Declarativo y modelos externos.** IOV por ocasión conserva su alcance, carry-over y nueva semántica de ruido/censura siguen diferidos. F-OM-01, respaldo BioData y correcciones de MW/volumen específico mantienen sus cierres. F0105 sigue indeterminado en su comparación Ryu con flags y metadatos granulares, con seguimiento si es necesario para una afirmación. I24 lleva posibles extensiones table-first a su dueño y protege wrappers/paquetes explícitos. NONMEM real mantiene diferimiento y licencia/ejecución propios. [Capa externa y deuda](../../archive/consolidated_design_sources/2026-06-28/pyxcybsim_external_layer_future_technical_debt.md)
- **Workbench y base de datos.** Phases 16–17 terminaron registro de extensiones y diseño. F0077/I23 conserva la puerta de Phase 18, con API de lectura real, acceso, identidad y clonación. La falta de backend afecta ese carril. Estimación de población, optimización, diseño de experimentos, reporting, estudios congelados y publicación siguen sujetos a decisión Phase 19+ de producto. [Workbench meta-roadmap](../../pyxcybsim_gui_workbench_meta_roadmap.md) · [Diseño DB](../../pyxcybsim_database_backend_design.md)
- **Asistencia, fuentes y entornos.** I22 conserva la autoridad LLM V1, cuyo cierre de planificación dejó L0 listo para autorización separada y L0–L7 sin iniciar. Las modalidades de Gate F, UX, SIWC y pruebas de proveedores mantienen sus recibos, permisos y coste propios. C3/RDX3 residual sigue retirado. Track K de CybSim conserva sus prerrequisitos editoriales y de fuentes propios. El entorno experimental om_ml y otras herramientas de desarrollo no ganan compromiso de producto. [LLM V1](../../pyxcybsim_llm_v1_roadmap.md) · [Asistencia agentic](../../design/assistant_agentic_roadmap_p0.md) · [Track K](../../cysim_prompts_roadmap.md)

## Dependencias y secuencia relativa

El registro contiene 38 relaciones, 22 con puerta dentro de su alcance y 16 informativas. El grafo de las primeras es acíclico. Una puerta de calificación por medio puede bloquear la afirmación de soporte aunque esté disponible la regresión de fuente. Las antiguas garantías de Source condicionan operaciones de escritura del asistente, sin exigir una ampliación de Source antes de toda prueba de proveedor.

| Antecedente → trabajo | Tipo y alcance |
| --- | --- |
| I03 y DG03 → I04 | Diseño y decisión científica de dominio/migración antes de corregir. |
| DG04 → garantía de I18, DG05 → cambio de I17, DG11 → convención nueva de I19 | Decisiones de contrato. El análisis y la documentación pueden avanzar sin esperar a una implementación. |
| I25 → instrumentación I08/I09/I16 | Guard previo verificable con fixture actual, limitado a pruebas instrumentales. |
| I21 → aceptación por medio I06/I11/I15/I16 | Identidad, instalación y promesa exactas para el medio seleccionado. |
| Backend verificable y DG09 → GUI de I23 | Puerta de arquitectura de una autoridad existente. |
| I01 ↔ I02, I05 ↔ I06, I15 ↔ I19 | Regresión compartida por tiempo, Case y duplicados, respectivamente. Correcciones e investigaciones conservan aceptación independiente. |
| I08 ↔ I09, I10 ↔ I17, I13 ↔ I24 | Coordinación de entorno o contrato, sin precedencia obligatoria. |
| I13 → I14 | Preferencia de confirmar ejecución básica y usar recursos compartidos con raíz válida. |
| I02 e I18 / I08 e I16 / I03 e I12 | Pueden avanzar de forma independiente, con propósitos y oráculos distintos. |

[Modelo completo de dependencias](intervention-dependencies.tsv) · [Decisiones de autor](planning-decisions.md)

Una estrategia exclusivamente centrada en defectos científicos reduce antes el riesgo de resultados silenciosamente incorrectos. Deja abiertas las vías de control de una futura entrega y la señal de pruebas rotas, y podría postergar un contrato crítico de cola mientras espera un diseño. Una estrategia con corrección focal, regeneración de señal de pruebas y calificación necesaria protege la futura entrega, a cambio de dividir recursos entre runtimes y escritorio si se intenta calificar todo el catálogo.

Recomiendo la segunda con límites por objetivo. Abrir la futura preparación en torno a I01 y al contrato I03. I02 puede avanzar de forma independiente con su oráculo de evento. I04 espera I03 y DG03. I05/I06 e I07 son candidatos pequeños compatibles con esa secuencia. I08/I09 pueden investigar con I25 cuando intervenga instrumentación. I10 e I17 se coordinan por procedencia sin acoplar cambios. En calificación, decidir primero qué promesa de producto se hará y ejecutar únicamente las selecciones necesarias. La evidencia favorece elevar la preparación R249 y la aclaración de escalas I17 sin supeditar el mantenimiento a calificación universal. En relación con la orientación preliminar del autor, el mantenimiento de pruebas obsoletas merece posición temprana para recuperar señal de regresión y hay que elevar calificaciones de accesibilidad o ruta OM sólo para compromisos explícitos de soporte. I22–I24 preservan sus autoridades y sus puertas de evolución.



## Implicaciones para PyxCybSim 1.3.0

El tag publicado `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` y la comparación `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673` coinciden en los árboles relevantes de código, pruebas, declaraciones y tutoriales. C2 establece efectos por ruta y fixture. Vincular una recomendación a un estudio previo requiere verificar su revisión, opción usada, reloj, entrada, grupo o estimando y oráculo. Las recomendaciones siguientes están sujetas a aprobación DG10. La comunicación pública, el cambio editorial y la preparación de una entrega correctiva tienen puertas propias.

| Alcance de eventual aviso | Consecuencia comprobada | Medida interina condicionada y audiencia |
| --- | --- | --- |
| R197, bolo aproximado con duración física expresada fuera del reloj del modelo | Dosis administrada alterada aunque la tasa sea correcta | Recomiendo aviso de alta atención para usuarios de escenarios PK/PD. Revisar nudos, área y duración de ejecuciones afectadas. En fixture con reloj h, 0,1 h para 6 min entregó la cantidad correcta. Aplicar una equivalencia canónica sólo tras comprobar soporte, inicio, fin y masa en el propio caso. |
| R208, perfusión retrasada y agrupada LIN/SPLIT antes del primer nudo | Entrada precoz y sobreexposición en dos rutas | Recomiendo mismo aviso con los dos criterios de uso. Verificar soporte por canal y área y contrastar la trayectoria previa al onset. Los canales directos explícitos fueron control válido para ambos fixtures, con identidades y fondo conservados. Una alternativa de uso debe validarse en el estudio concreto. |
| R170, salto fuera de malla en ruta NL | Estado post-salto insuficientemente propagado al siguiente reporte | Recomiendo aclaración para modeladores NL. Comparar evento, malla y trayectoria independiente. Alinear el evento con una malla equivalente conservó error acotado en el caso aceptado; alterar malla puede cambiar observaciones/estimandos y se comprueba por estudio. |
| R249, momentos legacy a infinito con frontera de cola anterior a fin observado | AUC/AUMC solapadas y sesgo en métricas dependientes dentro del caso | Recomiendo advertir a analistas sampled y revisar resultados si se cumple la condición. Contrastar dominios antes de interpretar una cola. La ventana finita es control sólo si corresponde al estimando pretendido, y el rechazo estricto M1/M2 identifica perfiles inadmisibles en sus rutas. Política del cero y migración requieren aprobación DG03. |
| R236 y R40/R202, estudio expert y tutorial distribuido de barridos | Rechazo explícito antes de casos o del paso tutorial | Puede aclararse en documentación del software para usuarios de StudyPlan o del tutorial. SweepPlan/StudyPlan.grid comparados conservan los seis casos del fixture; la adaptación editorial acredita separar parámetros y metadatos con 18 resultados. La nota indicaría qué rutas se comprobaron. |
| Excel, R/PKNCA, OM, FMI y lector externo | Alcance de soporte condicionado por medio/ruta/backend; CV02 bloqueado | Si se comunica, delimitar formato efectivo y dependencias, medio y entorno, resultados parciales y runtime. Evitar inferir fallo de D2, éxito de PyFMI o lectura de pantalla a partir de otro carril. Audiencia de instalación y validación del Workbench. |

La recomendación de revisar resultados previos es selectiva y prioriza R197/R208 por errores silenciosos en dosis y causalidad. Para R249, una diferencia justificada entre versiones deberá explicarse con los dominios e identidades de análisis. El expediente permite proponer un correctivo futuro después de definir y validar intervenciones, sin fijar versión ni fecha. [Decisión DG10](planning-decisions.md#pb01-dg10--comunicación-interina-para-pyxcybsim-130) · [Medios 1.3.0](reconciliation-authorities.tsv)

## Evidencia para diseñar regresiones

La columna de modalidad por candidato recomienda qué convertir en aceptación permanente y dónde. Para I01, conservar oráculos dimensionales por nudo y canal y comparaciones ruta directa/agrupada; para I02, analítica y DOP853 independiente con vector y frontera de integración; para I03/I04, antiderivadas por dominio, comparaciones de las métricas derivadas CL/Vss y controles strict/finite/matrix. Para I05 e I07, regresión funcional positiva de API/compilador y fuente-a-execución CLI. Para I06, ejecutar copia del tutorial distribuido y corroborar identidad/agrupación. Preservar la evidencia de 501 filas y atribución de intento para Monitor.

I08/I09 reutilizan medición por nodo, geometría real, capturas y par visible/offscreen, con los recibos de QSettings como requisito operativo. I11/I21 necesitan artefacto exacto, rutas/lectura/filas y manifests. I12–I16 necesitan distinguir runtime real, fake-first y preflight, conservar identidad de caso, extremo temporal, diagnóstico y provenance. I18 reutiliza escalas y balances; I17/I19 los oráculos continuos/muestreados, retención, fuentes y lados de evento. I20/I22 requieren, según alcance, recuperación atribuible, actor, modo y evidencia del consentimiento. La selección de permanencia de sondas sigue al dueño de la validación. Las sondas temporales ya preservadas son referencias de pre-corrección. [Recibos por verificación](empirical-evidence-register.tsv) · [Archivo empírico](PB01-C2-evidence.zip) · [Modalidad por candidato](candidate-interventions.tsv)

## Entrada a PB01.E

PB01.D está suficientemente completo para revisión y diseño de roadmap en PB01.E. Faltan ratificación de la selección y secuencia de núcleo correctivo y de los frentes de investigación/calificación (DG01–02) y autorización explícita de E. Los detalles de R249, precisión de cola, comparabilidad, lado de eventos y contrato Qt pueden entrar como puertas de diseño o evidencia. Las brechas del D2 exacto, lector activo, R embebido, cancelación y otro backend limitan el alcance de una futura calificación. Las autoridades, exclusiones y mejoras sin compromiso pueden seguir diferidas. La falta de esos recursos no impide planificar mantenimiento autorizado de forma coherente. Si se propone implementar I04, el contrato terminal aprobado es esencial. [Decisiones por madurez](planning-decisions.md) · [Prompt propuesto PB01.E](../../pyxcybsim_next_product_stage_roadmap.md#pb01e--proposed-phase-prompt-for-later-authorization)

## Validación documental

La admisión ejecutó el comando siguiente con salida 0, en el worktree de campaña. Recibo en `notes/agent-runs/2026-12-11/pb01d-admission_101850.log`. Se reintentó con autorización administrada tras denegación del archivo de log. El script aplica el contrato de verificación admitido y preserva los validadores con sus límites por checkpoint.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label pb01d-admission --review-after 300 --hard-timeout 240 -- python -B tools/agent/check_post_book_01_dynamic_reconciliation.py --book-root 'C:/DesarrolloyDatos/Areas/PublicacionesYCharlas/Libros/Simulation' --cybsim-root 'C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/CybSim/lib/CybSim' --evidence-root 'C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim' --rc5-root 'E:/Backups/PyxCybSim-preservacion-RC5-20261202'
```

El [verificador PB01.D](../../../tools/agent/check_post_book_01_prioritization.py) comprueba IDs, disposiciones, enlaces, autoridades, elegibilidad, recuentos, dependencias sin ciclos, evidencia heredada y alcance Git. La validación de cierre usa `run_monitored.py --review-after 300 --hard-timeout <límite de pared> -- <comando>`, el chequeo canónico de ciclo de notas y `git diff --check` sobre el diff de trabajo, el índice y el commit. Los recibos locales de cierre llevan prefijo `pb01d-` bajo `notes/agent-runs/`. El acta de entrega identifica el commit y los comandos y recibos ejecutados. La admisión y el cierre fueron documentales. No hubo campañas de ejecución científica, recolección de GUI, cualificación de producto o de runtimes en D.

Los archivos versionados nuevos son este informe, metodología, decisiones, cinco TSV del expediente y el verificador documental. El coordinador se actualiza sólo en POST-BOOK-01. El ledger y el traspaso son locales. Los checkpoints aceptados, archivo empírico y bytes de producción se preservan. Estado **STOP FOR AUTHOR REVIEW**.
