# PB01.C · Reconciliación contra las referencias actuales

**RECONCILIACIÓN ESTÁTICA COMPLETA · VALIDACIÓN DOCUMENTAL PASS · DECISIÓN DEL AUTOR Y VERIFICACIONES EMPÍRICAS PENDIENTES.** Se adjudicaron **109 de 109** registros de A/B. Hay **7 registros de defecto actual confirmado**, correspondientes a **6 incidentes** en la fuente fijada, con dos requisitos observables independientes para R208. Se conservaron las dos retiradas, los cierres, el historial y todos los IDs. Se añadieron **0** observaciones fuera del inventario. La autoridad de ejecución cubrió nivel 1. La propuesta de nivel 2 queda para una decisión conjunta del autor. [Registro](findings-reconciliation.tsv) · [Plan de verificación](reconciliation-verification-plan.md)

## Admisión y comparadores

El candidato limpio `codex/post-book-01@b94663a607bedb9531d4eaba2635323f76cbc67c` se validó antes de editar. El autor aceptó expresamente ese checkpoint y autorizó C en `stop_after_each_phase` con límite 1. El acta de recuperación aceptada `f70e674dda3cc37782848ce028fa4d35d5b8823e` y el suplemento RC5 `fea4bb33e1ab176caa9fe47e05c2fc7b35155f22` permanecen en la ascendencia, con sus archivos y verificadores preservados. [Informe A](PB01-A-recovery.md) · [Informe B](PB01-B-classification.md) · [Suplemento RC5](RC5-supplement.md)

| Comparador | Referencia y alcance |
| --- | --- |
| Fuente de desarrollo | PyxCybSim/main `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673`, local y remoto. Se evalúan blobs, casos y autoridades de esta revisión. |
| Fuente publicada | Tag anotado `6d2eccfd4623336b403bff5791c30c12b35fdcb2`, destino `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`, local y remoto. |
| Libro y tutoriales | `simulation_books/main@1ca06821c06279d54e9c2f0ae6a8f438dffe11b3`, físico y remoto. Ediciones ES/EN aprobadas, ejemplos adaptados y cuadernos distribuidos conservan sus propios blobs. |
| Biblioteca Modelica | `CybSim/workingMPV@9b579ecaf7c901230f01ef1292d2bc37c36c9628`, físico y remoto. Revisiones de mitigación BioData y variante histórica del compilador permanecen fijadas en su registro. |
| D1 y D1R | Asset 822851669, SHA-256 `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34`. D1R es una copia histórica corroborada por cuatro archivos y sus recibos. |
| D2 | Asset 822853639, SHA-256 `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98`. Paridad histórica de 18.007 ficheros y dos extras Inno. Estado instalado y ejecución por función tienen evidencia propia. |
| SOURCE, RC13 y RC5 | SOURCE exacto, candidatos históricos y manifiesto de preservación fijados por sus huellas. Se repitió sólo el cotejo documental de admisión, incluidos metadatos de 230 y SHA-256 de 29 recibos RC5. |
| Desarrollo y runtimes | `om_env.yml` es la receta actual. Los intérpretes, paquetes, herramientas y proveedores de cada ejecución corresponden a su recibo. Se distingue entorno nativo, Qt offscreen o escritorio, OpenModelica, FMI/FMPy, R/PKNCA, sustitutos y sesión autenticada. |

El delta neto de **69 commits** de release a main es cero en `core`, `gui`, `tests`, `tools/agent`, `experiments`, `models`, `packaging`, `pyproject.toml`, `om_env.yml` e `INSTALL-TOOLCHAINS.md`. El resto comprende cierres documentales, retirada de Aider, reorganización y traslado de `om_ml.yml`, entre otros archivos de operación de la raíz. La igualdad de blobs permitió reutilizar oráculos con condiciones coincidentes. Dependencias efectivas, QPA, ABI, entorno de invitado y retirada de archivos siguen las evidencias del medio y del caso. [Autoridades y localizadores](reconciliation-authorities.tsv)

## Criterios y recuentos

C conserva A y B como dimensiones históricas. Cada fila lleva fuente, contrato, alcance, evidencia y pregunta, comparación actual, delta relevante, disposición, alcance del cierre y lo que se necesitaría para resolver la incertidumbre. Una reproducción histórica es aplicable a C cuando se preservan el artefacto exacto o la cadena de código y las condiciones pertinentes. Una lectura estática prueba un defecto si los datos, rama y resultado contradicen el invariante sin una hipótesis ambiental adicional. Las pruebas existentes se inspeccionaron como fuente. Se preserva el alcance de sus recibos de ejecución anteriores.

| Disposición C | Uso |
| --- | --- |
| DEFECTO_ACTUAL_CONFIRMADO | Infracción que aplica a la referencia y condiciones fijadas. |
| DEFECTO_HISTORICO_REPRODUCCION_ACTUAL_PENDIENTE | Infracción histórica acreditada cuya persistencia actual requiere otra prueba. Disponible en el vocabulario. |
| RESUELTO_EVIDENCIA_VERIFICADA | Corrección o decisión verificada para su ámbito. |
| PARCIALMENTE_RESUELTO | El cierre identificado cubre una parte de las rutas, artefactos o condiciones. |
| LIMITACION_RETENIDA | Comportamiento acotado acorde con el contrato o decisión. |
| BRECHA_DE_CALIFICACION | Falta evidencia del comportamiento en configuración o medio definidos. |
| COMPROMISO_PENDIENTE | Obligación vigente documentada con dependencia o puerta propia. |
| MEJORA_PENDIENTE | Oportunidad aplicable, con autoridad de implementación por decidir. |
| SUPERADO_O_RETIRADO | Disposición autoritativa identifica el alcance reemplazado o retirado. |
| DUPLICADO_VINCULADO | Equivalencia demostrada, con ID canónico y trazabilidad conservada. Disponible en el vocabulario. |
| INDETERMINADO | Atribución o contrato aún insuficiente para decidir el resultado actual. |
| CONTROL_RECONCILIADO | Control empírico o analítico de referencia con condiciones cotejadas. |
| DIFERIMIENTO_VIGENTE | Aplazamiento o exclusión de alcance aún aplicable. La decisión de diferir tiene su propia autoridad. |
| PROPUESTA_SIN_AUTORIZACION | Previsión de diseño sin activación encontrada. |

Los cuatro ámbitos de comparación distinguen fuente con fixture, artefacto, configuración histórica y contrato, con combinaciones indicadas en el registro. D implica base documental, inclusive decisiones autoritativas. Histórica aplicable a identidad implica que el recibo pertenece al medio/configuración exacto que sostiene el dictamen. Estática más histórica sin equivalencia ambiental identifica los diez nodos Qt. La matriz por ID cuenta una disposición y una preparación para D por fila. Las relaciones y propuestas pueden tener varios enlaces por ID. [Matriz](reconciliation-matrix.tsv)

### Disposición por registro

| Categoría | Registros |
| --- | ---: |
| LIMITACION_RETENIDA | 21 |
| BRECHA_DE_CALIFICACION | 18 |
| RESUELTO_EVIDENCIA_VERIFICADA | 18 |
| INDETERMINADO | 13 |
| DIFERIMIENTO_VIGENTE | 10 |
| DEFECTO_ACTUAL_CONFIRMADO | 7 |
| MEJORA_PENDIENTE | 7 |
| CONTROL_RECONCILIADO | 6 |
| PARCIALMENTE_RESUELTO | 4 |
| PROPUESTA_SIN_AUTORIZACION | 2 |
| SUPERADO_O_RETIRADO | 2 |
| COMPROMISO_PENDIENTE | 1 |
| Total | 109 |

### Fundamento probatorio

| Categoría | Registros |
| --- | ---: |
| ESTATICA_E_HISTORICA_APLICABLE | 34 |
| ESTATICA_Y_DOCUMENTAL | 26 |
| DOCUMENTAL | 24 |
| HISTORICA_APLICABLE_A_IDENTIDAD | 15 |
| ESTATICA_HISTORICA_SIN_EQUIVALENCIA_AMBIENTAL | 10 |
| Total | 109 |

### Preparación para PB01.D

| Categoría | Registros |
| --- | ---: |
| SIN_GATE | 56 |
| DIFERIBLE | 34 |
| DESEABLE | 18 |
| ESENCIAL_CONTRATO | 1 |
| Total | 109 |

### A, B y C cuentan hechos distintos

- **A:** siete registros históricos F0001–F0007 representan seis incidentes del libro. R208 ocupa F0003 y F0004 y R40/R202 un solo registro.
- **B:** ocho naturalezas primarias históricas de defecto, F0001 R170, F0002 R197, F0003 R208 lineal, F0004 R208 híbrido, F0005 R236, F0006 R249, F0007 R40/R202 y **F0029 R55**. R55 reprodujo un selector de variable desactualizado sobre salidas reales de OM válidas y el control con `central.c[lvchems.MD]` recuperó las 101 muestras. La clasificación de defecto del ejemplo tiene ese alcance.
- **Elegibilidad B:** las siete posibles correcciones son F0001–F0007. F0029 tuvo elegibilidad de documentación/diagnóstico. En C el ejemplo activo y el control del selector permiten cerrar F0029. Los siete defectos confirmados en C preservan seis incidentes y siete requisitos observables. En F0060 persiste además una ruta defectuosa de pruebas, dentro de una reconciliación parcial de cobertura. [Registros y contratos A/B](findings-reconciliation.tsv)

## Reconciliación científica

### R170 · Segmentación no lineal

`SimulationManagerNL._run_job` normaliza la unidad temporal y delega a `_simulate_with_state_jumps`. `_prepare_segmented_state_jumps` convierte el calendario y las cantidades al sistema de coordenadas del segmento. El tramo anterior añade el extremo de 120 h si queda fuera de la malla. El manager suma el salto al estado en ese extremo y actualiza `cur_t` a 120 h. Construye el tramo siguiente por máscara de reportes y añade, si procede, el extremo derecho. Con paso de 0,03 d, el primer nodo disponible después de 120 h es 120,24 h. No se inserta 120 h como primer tiempo de ese tramo. `simulate_odeint_nl` asocia el estado inicial con el primer nodo recibido. La tolerancia temporal de 1e-12 y el mapa de índices sólo determinan ventanas/asignación. No propagan los 0,24 h omitidos.

El depósito de 49,102317650854914 mg reportado a 5,01 d excede los 48,95033615 mg de la referencia por +0,15198150 mg. Añadir la fecha física de 120 h recuperó el valor esperado con `atol=1e-18 mol`, manteniendo el convenio post-salto. `d510234` y `test_state_jumps_uniform_dt_invariance.py` cubren el paso con Quantity de LTI. `55274ec` y `test_decimal_time_grid.py` verifican reconocimiento y propagación en rutas lineal/split, incluido un nodo de odeint lineal. La ruta NL es la que confirma el defecto de F0001. El vector completo no quedó en el recibo. F0008 conserva aparte la positividad de cola dependiente de escala y tolerancia. [Detalle y decaimiento analítico](phase11-details.md#r170--salto-no-lineal-fuera-de-malla--pb01-f0001)

### R197 · Unidades de duración del bolo

`compile_from_events` convierte el tiempo de inicio y resuelve `bolus_dt` por evento/opción. La conversión de tasa usa la unidad declarada, lo que produce 600 mg/h para 60 mg en 6 min. El final del pulso se añade con la duración escalar cruda `t+dt` en la coordenada horaria del modelo. Los nudos son [0,6] h y el área 3600 mg. El control de 0,1 h produce [0,0.1] h y 60 mg. La perfusión ordinaria normaliza `tinf` antes de sumar y el salto exacto no usa este pulso. La vía short_infusion debe preservar duración física, tasa, soporte e integral igual a la cantidad nominal. Las pruebas de equivalencia de eventos etiquetados se cotejaron como controles de otras ramas. Se confirma F0002 en la fuente seleccionada. [Datos de la sonda](phase11-details.md#r197--bolo-aproximado-de-60-mg--pb01-f0002)

### R208 · Inicio y agrupamiento

El compilador de perfusión obtiene correctamente tasa y nudos de inicio/fin. `run_cases` construye la agrupación automática. Su builder conserva `ci_base`, `ci_events` y la matriz de canales, y forma la unión de nudos que empieza con reportes/fondo. En el camino lineal/split, `_build_runner_group_spec_from_artifact` remuestrea la columna de eventos antes del primer nudo con `u_pwconst_left_hold`. Cuando la búsqueda obtiene índice negativo, esa función toma el primer valor. La columna de perfusión queda activa en tiempos de fondo anteriores al inicio. El builder concatena la contribución con los otros canales y la entrega al motor correspondiente mediante `B_override`. Se establece así el mecanismo común **en este consumidor de eventos**, conservando el significado de left-hold de otras series. El agrupamiento NL usa `merge_inputs`, con cero antes del primer nudo de una contribución marcada como evento. La sonda NL de una o dos entradas solapadas en [5,7) con fondo [0,1] corrobora sólo su propio caso.

| Registro | Oráculo causal y de conservación |
| --- | --- |
| F0003 lineal | Salto inicial de 300 mg, fondo cero. Perfusión a **24 h** hasta 26 h, 150 mg/h. El combinado dio 3900 frente a 300 mg y 4290 frente a 330 mg con escalado. A 1 h, 336,75877340 frente a 210,74888207 mg centrales. El directo 0,24,26 y el bolo solo separan el efecto anterior al inicio y el área. |
| F0004 híbrido | Con síntesis activa y sin la primera perfusión, la restante inicia a **120 h** y acaba 121 h. Depósito previo cero en directo, frente a 368,41910524429346 nmol en 0,3334105116925214 h en automático. El caso fallido acredita el comienzo espurio. Su área total requiere medición separada. |

El conjunto mínimo de observables conserva nudos/tasa/unidades antes de agrupar, contribución por canal antes y después del inicio tras remuestreo, columna de `B` y fondo, integral del canal y trayectoria central o de depósito frente a control. Los dos fixtures se mantienen separados. R197 falla antes, al construir la duración del pulso. [Sondas y valores](phase11-details.md#r208--inicio-de-perfusión-y-controles--pb01-f0003pb01-f0004) · [Relaciones](reconciliation-relationships.tsv)

### R236 · StudyPlan y R40/R202 · Tutorial

En Python con aserciones habilitadas, `expert(node)` deja un payload de tipo `SweepNode`. `compile_level` comprueba `isinstance(payload, SweepNode)` aunque el protocolo carece de `runtime_checkable`. La cuadrícula 2×3 es válida para el protocolo estructural y el control `SweepPlan` directo genera seis casos. La sonda que espera `TypeError` verifica el fallo histórico. Las pruebas de `grid`, `sequence` y validación de overrides no acreditan el caso positivo de expert. F0005 sigue confirmado.

En F0007 la celda 19 distribuida usa `SequenceNode(... key="subject_id")`, que entrega la clave como override. El modelo no la declara y el runner estricto conserva su rechazo. `Sweep_Runners.ipynb` en el checkout y el miembro D1 de su manifiesto tienen SHA-256 `1a6b83fb3787704379a9e564baf2785c4c92646be8b9d6e885178c51e6f00053`. La paridad de archivos publicada acredita presencia del mismo cuaderno en D2. La adaptación del libro separa metadatos y parámetros, ejecutó 22 celdas y cotejó 18 casos. La disposición de defecto corresponde al tutorial. [Sondas R236 y R40/R202](phase11-details.md)

### R249 · Dominio observado y cola extrapolada

M0.D y los cierres M1/M2 preservan los caminos legacy de momentos, CL/Vss y sus firmas. En paralelo, los estimadores de perfil nuevos requieren una muestra final positiva y una cola declinante ajustable para horizonte infinito. El ledger Q-04 conserva la distinción de MRT de observable, corregido por entrada y estructural. E-02 fija el término de AUMC de cola `c_last·(t_last/λz + 1/λz²)`, en unidades de concentración por tiempo al cuadrado. [Autoridad M0.D, M1, M2 y M4](../../pyxcybsim_next_product_stage_roadmap.md) · [Ledger científico](../../CybSimPKMetrics_M0_corrections.md)

| Interfaz en la fuente fijada | Ventana, ajuste, origen y fin | Muestra final cero y cobertura |
| --- | --- | --- |
| `moment/auc/aumc`, tail=True | LULD de todas las muestras observadas. Ajuste log-lineal por mínimos cuadrados en positivos finitos del sufijo de fracción, con cola desde último positivo a infinito. | Puede sumar un intervalo observado por segunda vez en el dominio. Con menos de tres puntos, o pendiente inválida, la ruta legacy omite cola. La sonda de A la evidencia para AUC y la estructura aplica al momento de orden 1. |
| `CL_moments/Vss_moments`, fraction | Conserva preparación legacy opcional de origen IV, LULD sobre perfil preparado y cola desde el último positivo. CL usa AUC. Vss usa AUC/AUMC y conserva ajuste legacy de centroide. | Conserva posibilidad de solape y propagación al estimando. `test_metrics_mrt.py` protege fallback, firma, tupla y filtro de origen legacy. |
| `CL_moments/Vss_moments`, adaptive | Sufijos positivos, ajuste log-lineal, selección por calidad con controles de candidatos y límites opcionales de extrapolación. Añade cola desde final del sufijo al momento observado completo. | El último positivo puede preceder al último tiempo integrado. Diagnósticos o rechazo de candidato no garantizan dominios disjuntos en todo perfil. `test_moments_adaptive_tail.py` verifica selección, diagnósticos y aceptaciones del contrato. |
| `MRT_moments` y `Rbar_moments(single_dose)`, tail=True | La preparación estricta comparte una selección y un ajuste para AUC/AUMC. Perfil válido observado hasta la última muestra, cola desde ella hasta infinito. Rbar compara con [0,τ], con cobertura y supuesto LTI. | Rechazo explícito si final ≤0 o el ajuste terminal no es válido. Con final positivo, el origen de cola coincide con el fin observado. `test_metrics_mrt.py` y `test_metrics_accumulation.py` protegen el rechazo y comparaciones con oráculo. |
| `MRT_moments(tail=False)`, `Rbar_moments(observed_cycles)`, `R_from_profiles` | MRT integra la ventana declarada. Ciclos observados comparan [0,τ] con cobertura y estado estacionario declarados. R de perfiles compara una fase común. | Sin cola. Perfil estricto excluye valores negativos y mantiene su contrato de ventana/fase. Un cero final no causa el solape analizado. `tail=False` en legacy también prescinde de cola. |
| `VCLz_moments`, métricas estructurales y F de exposiciones | VCLz ajusta pendientes de sufijos y usa CLz explícito, sin sumar una cola a un AUC observado. Las estructurales operan sobre el modelo; F pareada consume AUC de entrada. | El final no positivo puede excluirse de un ajuste histórico de pendientes. Tal exclusión no produce aquí el solape aditivo de R249. Una AUC suministrada puede heredar su propio sesgo. |

Para el fixture de 16 muestras `exp(−t/5)`, t=0…15 h y c15=0, la fracción 0,75 selecciona 12–14 h. El ajuste da λz=0,2 h⁻¹ y el área de cola empieza a 14 h. La integral observada 4,72635471818652 incluye el trapecio 14–15. El total 5,030405031312609 contiene dos contribuciones en ese dominio. El exceso sobre el oráculo exponencial 5 es `exp(−2,8)/2`. Se confirma el defecto matemático legacy para el caso. El rechazo de MRT/Rbar estrictos es correcto en su contrato. La decisión **CDEC-01** pregunta qué alcance quiere dar el autor a una futura intervención preservando identidad de API y comparabilidad de estudios. Se conserva la política de datos de cada interfaz hasta que se decida. [Oráculo histórico](phase11-details.md#r249--momentos-de-un-perfil-con-cero-final--pb01-f0006) · [Decisiones](reconciliation-verification-plan.md)

## Workbench y distribución

### Diez nodos Qt

La fixture original de `test_workbench_llm_execution.py` fija QPA offscreen y QSettings temporal. El expediente registró Fusion, escala 1 y Python 3.12.16 con Qt/PySide exactos sin imprimir. La fuente del diálogo de perfil agrupa cambios de paleta tras el polish. La sesión y adjuntos dependen del layout, tamaño efectivo de dock y widgets visibles. El mínimo aproximado de 180 píxeles lógicos para el transcript en el código de tabs y el umbral 195 de la prueba a altura de 700 son condiciones diferentes. Esas comprobaciones delimitan las hipótesis, con atribución actual indeterminada.

| ID | Variante exacta y resultado que se conserva |
| --- | --- |
| F0031 | Perfil False-dark, `foreground.lightness() > 160`, `assert False`. |
| F0032 | Perfil True-dark, mismo predicado, `assert False`. |
| F0033 | Activación False, alterna tema y `until` agota espera del rango 160/100. |
| F0034 | Activación True, mismo predicado y espera agotada, modal flotante. |
| F0035 | Memoria, viewport inicial 458×273 y final 444×222 tras restaurar estado de etiquetas. |
| F0036 | Sesión False-dark, foco y acoplamiento, `color.lightness() > 160`, `assert False`. |
| F0037 | Sesión True-dark, mismo color tras recorrido de sesión flotante, `assert False`. |
| F0038 | Adjuntos Explain-False-480-700, altura **183 < 195**. |
| F0039 | Adjuntos Review-True-480-700, altura **183 < 195**. |
| F0040 | Adjuntos Review-False-480-700, altura **183 < 195**. |

La propuesta V01 prepara un par offscreen/visible de los mismos diez nodos, con QPA, entorno, paleta, tiempos y medidas de cada variante. D podría analizar esa brecha como calificación. La atribución de cada fallo a la implementación permanece condicionada al contraste. Se conservan las comprobaciones funcionales previas a cada aserción visual o geométrica. [Nodos y recibos v14](phase11-details.md#lote-qt-v14--pb01-f0031pb01-f0040) · [V01](reconciliation-verification-plan.md)

### Monitor, Excel y dependencias

- **D-FIX-01.** El guard de `populate_monitor_with_execution_result` retiene el resultado materializado ante fallo. La prueba persistente y el acta D sustentan el 5→5, los cinco CSV y la sustitución tras nuevo éxito. El recibo primario sigue fuera del catálogo. La pestaña Provenance lista backend y claves. Execution presenta el resultado del intento vigente. F0025 conserva como mejora vincular visiblemente el resultado retenido y el intento fallido. F0026 mantiene vista previa de 500 filas y exportación completa desde el resultado bruto. El control de 501 filas distingue pico 1 en preview y 99 en completo. La selección de contexto tiene presupuesto y oráculo propios. [Gate D](../pyxcybsim_1_3_gate_d.md)
- **Excel.** El manifiesto de D1 conserva stubs y cero rutas ejecutables de `openpyxl`. `excel` es un extra en `pyproject.toml`, ausente de `PRODUCT_EXTRAS`. El fallo D1R y el control positivo de lectura/escritura XLSX en `om_env` mantienen identidades independientes. La fuente actual de Workbench y la transcripción v41 respaldan `ok=False`, aviso, nombre de JSON en `written_paths`, preferencia XLSX en `table_formats.dataset` y 501 filas efectivas. La garantía D1 sin el extra es una limitación compatible con la declaración revisada. El diagnóstico de formato es una mejora. D2 mantiene una brecha de calificación XLSX del entorno instalado exacto. Su paridad de archivos acredita propiedades de payload. [Excel v15/v41](phase11-details.md#exportación-excel-y-monitor--pb01-f0023pb01-f0026)
- **Medios.** D2 `NotSigned`, migración limpia desde RC13 con datos persistidos del oráculo, identidad SOURCE, avisos y reemplazo/relink mantienen sus decisiones aceptadas. El segundo build idéntico acreditó SOURCE. Una segunda construcción completa independiente D1/D2 sigue fuera de esa evidencia. Para B1, identidad, propiedad, publicación y recuperación verificadas se acotan a NTFS fijo local y a cortes de proceso del acta, con las exclusiones publicadas de durabilidad y estado de borrador. [Gate F](../pyxcybsim_1_3_gate_f.md) · [Acta B1](../workbench_source_integrity_b1.md) · [G1-R](../pyxcybsim_1_3_gate_g1r.md)

## Runtimes, asistencia y compromisos

- **OpenModelica.** Se mantiene el caso de sensibilidad a profundidad de ruta Windows, con secuencial positivo acotado y distintos pasos observados de compilación y extracción. En modo por procesos hay código, prueba real marcada y fallos de archivo y recursos documentados, con calificación paralela pendiente. Aislamiento, orden, temporales, timeout/cancelación y asociación del resultado son oráculos separados. F-OM-01 cerró el clasificador V1.2 y preservó 1.1 en sus fixtures. El paquete propietario explícito de W7 tiene 25 registros, con su comparación 1.1 de tres. La mitigación de arrays BioData y placeholders MW/vspecific pertenecen a cambios externos distintos, con las 187 claves Ryu aún sin cotejo granular. [Gate F y F-OM-01](../pyxcybsim_1_3_gate_f.md) · [Mantenimiento Direct OM](../../bicmpk_direct_om_maintenance_2026-09-26.md)
- **FMU y R.** El manifiesto contabiliza 53 rutas del paquete PyFMI y 104 de Assimulo, además del FMPy que Gate F usó con FMI 2.0. El constructor trae PyFMI desde insumos Conda de construcción, con PyFMI como alternativa en la guía. Se precisa así F0056/F0108 en C, manteniendo sus registros previos. Vendorizar un backend no equivale a ejecutar el FMU de Gate F con ese backend. Para PKNCA, tabla, preparación fake-first y ejecución real tienen sus propios oráculos. F0109 mantiene el fallo de tasas solas en R 4.6.2/rpy2 3.5.11/PKNCA 0.12.1 y el control con duración explícita de 4 h. [Guía de runtimes](../../../INSTALL-TOOLCHAINS.md) · [Fuentes fijadas](reconciliation-authorities.tsv)
- **Asistencia y agentes.** Contexto seleccionado, preview, consentimiento, permiso efectivo y destino se atribuyen por modalidad y actor. Los recibos sintéticos, pilotos SIWC autenticados y el turno Codex-managed D2 apuntan a artefactos/configuraciones separados. El modelo confirmado en hilo, Review, Undo deshabilitado y cero pendientes están documentados para ese turno. Falta observación directa del modelo efectivo y contraste de otras configuraciones. Las propuestas de calificación de nivel 2 se limitan a comprobaciones sin autenticación ni tráfico de proveedores. [Gate F](../pyxcybsim_1_3_gate_f.md) · [Recibos redactados](rc5-evidence-supplement.tsv)
- **Autoridades continuadas.** M4 ratifica los diferimientos D1–D7. La Fase 18 de Workbench conserva su dependencia de APIs backend de lectura, tras registro de extensiones de Fase 16 y diseño de Fase 17. Fase 19+ sigue como propuesta. Track K conserva el gate propio del libro/tutoriales de CybSim. UX original, P9/M4, G2 y cierre editorial Version 1 tienen decisiones de autoridad posteriores a los planes heredados. RDX3 residual y la inferencia general de F/MLMA excluida permanecen retirados. [Coordinador](../../pyxcybsim_next_product_stage_roadmap.md) · [Workbench](../../pyxcybsim_gui_workbench_meta_roadmap.md)

## Cierres y relaciones

Los cuatro cierres parciales son F0009 (adaptación editorial de la comparación híbrida, frente al ejemplo distribuido), F0060 (referencia canónica en la prueba de consolidación y ruta retirada en la del CLI), F0084 (pilotos posteriores aprobados, causas iniciales sin resolver) y F0086 (worktree desregistrado, raíz física aún presente). Los dieciocho cierres verificados incluyen los catorce cierres históricos de B, el selector F0029, el problema de entorno R v3 F0030, Qt v13 permisos F0043 y la custodia localizada F0087. Las dos retiradas conservan su propio recuento. Los otros límites o controles se reconcilian bajo el ámbito indicado por fila. [Registro](findings-reconciliation.tsv)

Hay **255 relaciones** trazadas y **0 duplicados definitivos**. R208 es un incidente con causa compartida ya establecida y dos requisitos independientes. La relación de calificación compartida F0045/F0072 conserva recursos y diagnóstico del compilador, junto con colisiones, orden y artefactos por caso. R197/R208 comparten un invariante de administración e inicio, con mecanismos distintos. Retención/estado del Monitor y formato efectivo/XLSX de D2 requieren oráculos distintos. F0077 puede condicionar F0078 y los cierres de F0106/B1/D-FIX-01 tienen límites verificables. La evidencia permite contar seis incidentes confirmados. Para el resto el recuento válido es el de registros o compromisos individualizados en su autoridad, con nexos explícitos. [Relaciones y criterios](reconciliation-relationships.tsv)

## Preparación para PB01.D

La evidencia estática proporciona base para comparar los defectos confirmados, los límites y los compromisos de alcance establecido. **CDEC-01 es esencial para cerrar el alcance de una corrección legacy de R249 antes de darle una prioridad de implementación.** Los fallos Qt requieren su comparación pareada para atribuir un defecto de producto, aunque se pueden valorar como una necesidad de calificación. D2 XLSX, precedencia y tiempos de exportación, y presentación de Monitor pueden valorarse con sus reservas, sin extender el resultado a un medio o contrato no cubierto. Otras combinaciones de runtimes, proveedores y durabilidad aceptada pueden deferirse a una cualificación futura condicionada a esos objetivos.

El plan consolidado vincula **15 propuestas** con **37 IDs**, con requisitos independientes incluso si una campaña comparte trabajo. Incluye ensayos de calificación para condiciones abiertas y oráculos de regresión diferibles para defectos ya confirmados. Las decisiones CDEC-02 y CDEC-03 se refieren a garantías de tolerancia/positividad en R171 y comparabilidad de escala/muestreo fuera de rango en R224. Son deseables cuando se plantee cambiar esos contratos. El cierre es **Estado B**. PB01.C queda como fase actual para la revisión y decisión conjuntas. PB01.D y PB01.E permanecen pendientes de su propia autorización. [Plan y gate](reconciliation-verification-plan.md) · [Coordinador](../../pyxcybsim_next_product_stage_roadmap.md)

## Comprobaciones

El verificador aceptado de B dio 0 en `pb01c-admission_194945.log`. Verificó los 109 registros, los PDF y ZIP históricos y las identidades de medios y del suplemento. El verificador de C dio 0 en `pb01c-reconciliation_202036.log`, con preservación de A/B y RC5, ámbito del diff, autoridades, cruces de IDs y cuentas cotejados. El ciclo de notas dio 0 en `pb01c-notes-lifecycle_202036.log`. Los recibos del wrapper están bajo `notes/agent-runs/2026-12-10/` en el candidato. Los comandos exactos de cierre están también en `notes/session-compress/pb01-c-reconciliation.md`. La fase se limitó a lectura de código, pruebas y evidencia ya guardada, razonamiento analítico y validación documental, con producción, cuadernos, entornos y artefactos de publicación preservados. [Verificador](../../../tools/agent/check_post_book_01_reconciliation.py)
