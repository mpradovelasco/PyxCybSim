# PyxCybSim · Roadmap de mantenimiento correctivo

El coordinador POST-BOOK-01 registra la autorización aplicable. Este documento gobierna el alcance técnico y la aceptación de PBM-01–PBM-09. El punto de partida es la planificación de PB01.E sobre la priorización aceptada en `d1468d7226ec2df202f38cb78b85d8a5ac5b7754`. La evidencia de C2 es la referencia previa a la corrección. [Coordinador](pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation) · [Cierre PB01.E](validation/post_book_01/PB01-E-development-roadmap.md) · [Evidencia C2](validation/post_book_01/PB01-C2-dynamic-reconciliation.md)

## Admisión y secuencia

| Fase | Intervención | Alcance de la puerta de entrada |
| --- | --- | --- |
| [PBM-01](#pbm-01--duración-física-del-bolo-aproximado) | I01 · R197 | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** |
| [PBM-02](#pbm-02--soporte-causal-de-la-perfusión-agrupada) | I01 · R208 lineal e híbrido | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** |
| [PBM-03](#pbm-03--propagación-nl-desde-el-instante-del-salto) | I02 · R170 | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.** Revisión independiente pendiente. |
| [PBM-04](#pbm-04--contrato-de-cola-de-momentos-legacy) | I03 · R249, definición científica | **READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED.** |
| [PBM-05](#pbm-05--corrección-de-momentos-legacy) | I04 · R249, corrección | Bloqueada hasta cierre de PBM-04, aprobación explícita DG03 y autorización de implementación. |
| [PBM-06](#pbm-06--compilación-de-studyplan-expert) | I05 · R236 | Focal e independiente. |
| [PBM-07](#pbm-07--tutorial-distribuido-de-barridos) | I06 · R40/R202 | Focal e independiente de expert. Prueba del medio seleccionado en PBM-09 si se distribuye. |
| [PBM-08](#pbm-08--regresiones-del-cli-modelspec) | I07 · CLI ModelSpec | Mantenimiento temprano de la señal de regresión. |
| [PBM-09](#pbm-09--integración-y-preparación-de-entrega) | Integración del alcance seleccionado · I21 | Cierre técnico de los cambios que entran en la entrega. Con medios y promesas concretos si se autoriza su calificación. |

I01 tiene precedencia científica por la magnitud de los errores y la posibilidad de obtener un resultado sin diagnóstico. PBM-01 y PBM-02 separan las dos causas y conservan tres obligaciones observables. Los números identifican los contratos. El orden entre frentes independientes depende de la autorización y de su disponibilidad. La integración de una entrega de alcance parcial registra las correcciones incluidas y los problemas que aún le aplican. [Dependencias aceptadas de D](validation/post_book_01/intervention-dependencies.tsv)

Aplicar `AGENTS.md`, las [instrucciones operativas](guia_operativa_agentes_pyxcybsim.md) y el [ejecutor de fases](../.github/prompts/action-execute-roadmap-phases.prompt.md) en cada admisión. Verificar checkout, commit, imports de la fuente candidata y entorno antes de usar resultados de validación. Resolver cualquier desacople mediante la configuración de worktree aprobada y el wrapper de editable canónico cuando corresponda. La decisión sobre un cambio de binding pertenece a la futura autorización de entorno. Ante una precondición ausente, conservar el resultado bloqueado y volver a la revisión del alcance propio.

El ámbito editable de cada fase se especifica abajo y admite su cierre breve en este roadmap. Mantener de solo lectura los expedientes aceptados, archivos históricos, medio publicado, declaraciones y generados ajenos al cambio, libro y CybSim. Un cierre identifica diff, oráculo, selección efectiva de pruebas, comando, resultado, log y limitación pertinente. La aceptación focal usa las pruebas de la capa afectada. Las pruebas verifican casos positivos y rechazos vigentes. Verificar recopilación y selección de nodos. Tratar un skip o deselection como ausencia de ejecución. Los comandos del roadmap son futuros. La validación empírica por configuración y la promoción se activan sólo para el alcance aprobado.

## PBM-01 · Duración física del bolo aproximado

**I01 · F0002/R197**, con controles de F0010. Dueño en escenarios/entradas. `compile_from_events` usa `DoseEvent.time_unit` para convertir la tasa a partir de cantidad y duración. En la referencia previa a la corrección, los nudos de fin se construían sumando la duración resuelta al inicio en la coordenada del modelo. La corrección debe calcular el fin en esa misma coordenada, conservando el significado de la duración usada para la tasa y el canal de administración. [Compilador](../core/scenarios/input_compiler.py) · [Evento](../core/scenarios/dose_events.py) · [Opciones](../core/scenarios/input_options.py)

**Edición.** `core/scenarios/input_compiler.py` y regresión en `tests/test_canonical_units_followups.py`. Consultar `InputOptions.resolved_bolus_dt` y la precedencia evento → tag → valor por defecto. Preservar el comportamiento previamente válido de esos caminos y diagnosticar cualquier ambigüedad adicional antes de ampliar el cambio. Conservar exactitud de salto, perfusión regular, casos en coordenada coherente y llamada sin unidades. Agrupador, motores, fuentes declarativas, exportes y firmas públicas quedan fuera del parche.

**Oráculo y aceptación.** Con `short_infusion`, la dosis de 60 mg desde 0 h da 600 mg/h hasta 0,1 h y cero después. Las entradas equivalentes 0,1 h, 6 min, 360 s y 1/240 d deben tener la misma duración, tasa, inicio, fin y soporte. Integrar el tramo constante como tasa × ancho físico, con 60 mg como referencia independiente. Añadir un inicio distinto de cero codificado en la unidad del evento y comprobar sus fronteras en la coordenada del modelo. CV05 registra 60, 3600, 216000 y 2,5 mg antes de la corrección. Reutilizar su presupuesto de referencia para el fixture compilado, `1e-12 h` en soporte y `1e-8 mg` en masa, o justificar un presupuesto separado si se añade una comparación de motor. El cambio pasa cuando los cuatro casos cumplen y los controles focales conservan significado y amplitud. [CV05, recibo PB01-E2-0155](validation/post_book_01/empirical-evidence-register.tsv)

Verificar la precedencia con duraciones distintas en el evento, la opción por tag y la opción por defecto. Ejercitar las tres rutas y preservar su comportamiento válido. Incluir una coordenada de modelo distinta de horas, por ejemplo días, y verificar equivalencia física de tasa, soporte y masa. Antes de la regresión, confirmar que tanto el paquete `core` como el módulo afectado `core.scenarios.input_compiler` proceden del candidato con el intérprete de las pruebas. Resolver discrepancias mediante el procedimiento canónico de worktree y entorno.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_canonical_units_followups.py tests/test_u_units_regression.py tests/test_input_compiler_and_state_jumps.py
git diff --check
```

El cálculo directo de canales compilados y las regresiones nativas focales cubren la aceptación de fase.

### Cierre PBM-01 · 2026-12-11

**PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.** El autor aceptó el candidato `e9cad8874faab5cac2a7e01be3d0f8f1d55095c6` de `codex/pbm-01`, con 35 pruebas ejecutadas y aprobadas. La publicación por avance rápido a `main` quedó registrada en `18785b86b60d59a307b9c137fb967a693dfbed65`. El autor aceptó la revisión científica y técnica independiente de la fuente publicada como **PASS**. **PBM-01-R1 · NOT REQUIRED.**

La implementación partió de `a4a32491d5d9f3ae27ff4dfacecda03eab7d62a9`, verificado en `origin/main`. Se usó el checkout existente para conservar su vínculo con `om_env`. El intérprete `C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe` (3.12.16) resolvió `core/__init__.py` y `core/scenarios/input_compiler.py` desde ese checkout. La comprobación de imports y `conda run --no-capture-output -n om_env python tools/agent/env_check.py` devolvieron 0.

En escenarios/entradas, `compile_from_events` convierte la duración a la coordenada del modelo al construir el nudo final. El cálculo de tasa sigue usando la duración resuelta en `DoseEvent.time_unit`, tanto para el valor del evento como para las opciones por tag y por defecto. Los controles verifican la precedencia, el canal de administración, las formas de los arrays, la llamada sin unidades, la perfusión regular y los saltos exactos.

- **Reproducción.** `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_canonical_units_followups.py --maxfail 0` devolvió 1 en la fuente previa a la corrección (18 casos, 9 fallos de soporte previstos y 9 pases). A 600 mg/h, las cuatro entradas de CV05 terminaron a 0,1, 6, 360 y 1/240 h, con áreas de 60, 3600, 216000 y 2,5 mg. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_canonical_units_followups.py_145458.log`.
- **Aceptación.** El comando focal de tres archivos indicado arriba devolvió 0. Recogió y ejecutó 35 casos, todos aprobados. Los cuatro bolos equivalentes compilaron 600 mg/h desde 0 h hasta 0,1 h y tasa cero a partir del nudo final. En el modelo en días, los nudos de 0,5 d y 121/240 d corresponden a 12 h y 12,1 h, con 14 400 mg/d en el tramo activo. La comprobación de tasa por ancho confirmó la referencia independiente de 60 mg con tolerancias absolutas de `1e-12 h` y `1e-8 mg`. Las rutas de precedencia produjeron duraciones de 0,1, 0,2 y 0,3 h con tasas de 600, 300 y 200 mg/h. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_canonical_units_followups.py_tests_test_u_units_regression.py_tests_test_input_compi_145548.log`.
- **Entorno y alcance de evidencia.** El intento restringido de reproducción devolvió 2 (`WinError 5` en la captura previa de Qt). La escalación gestionada permitió ejecutar los tests y el guard confirmó igualdad de la configuración Qt. Pytest registró avisos del plugin Dash y de permisos de su caché. `env_check.py` marcó Ruff como opcional no disponible. La aceptación se limita a canales compilados y regresiones nativas focales. PBM-02/R208, los runtimes externos y la calificación del producto instalado requieren su propia autorización.

El cierre documental reutiliza la evidencia focal por identidad de los archivos validados, incluidos el [compilador](../core/scenarios/input_compiler.py) y la [regresión](../tests/test_canonical_units_followups.py). R197 sigue afectando a los artefactos ya publicados de v1.3.0. [Aviso de v1.3.0](operations/known_issues_1_3_0.md#r197--approximate-bolus-with-mixed-time-units)

## PBM-02 · Soporte causal de la perfusión agrupada

**I01 · F0003/R208 lineal y F0004/R208 híbrido**, con control F0010. Dueño en `_build_runner_group_spec_from_artifact` y la ruta automática de `run_cases`. Inspeccionar la contribución de evento desde su perfil compilado hasta su evaluación en la malla combinada. En la referencia previa a la corrección, la evaluación LIN/SPLIT retenía el primer valor de evento antes de su primer nudo. Respetar el dominio físico del canal de evento y la identidad de su columna en `B`. Mantener las reglas válidas de interpolación y retención de fondo y de trayectorias generales, y la mezcla vigente NL. [Agrupación](../core/scenarios/grouping.py) · [Runners](../core/scenarios/runners.py) · [Compilador](../core/scenarios/input_compiler.py)

**Edición.** `core/scenarios/grouping.py` y `tests/test_grouping_regression.py` con controles de canal y de trayectoria en ambas rutas. `run_cases`, los motores LIN/SPLIT y NL y el compilador son contexto y consumidores de aceptación. Mantener interfaces, salto exacto, unidad física, fondo y síntesis. Si el mecanismo observado ya difiere del dossier, repetir los controles del caso y acotar el parche antes de ampliarlo.

| Fixture CV06 | Oráculo de canal | Oráculo independiente de trayectoria |
| --- | --- | --- |
| Lineal, perfusión iniciada a 24 h | 150 mg/h de 24 a 26 h, 300 mg en total y cero contribución del evento fuera de ese soporte. Previo agrupado 3900 mg. | Propagación lineal por tramos y control directo equivalente. Central a 1 h de 210,7488821 mg con fondo, frente a 336,7587734 mg en el agrupado previo. |
| Híbrido/split, perfusión iniciada a 120 h | 165 mg/h equivalentes de 120 a 121 h, 165 mg en total en el canal de evento. Previo agrupado 19965 mg. Conservar conversión a mol/h y canal de depósito. | Depósito sin aporte del evento antes de 120 h. A 0,333410512 h el control es 0 nmol frente a 368,419105 nmol agrupados. Cotejar propagación posinicio con oráculo de depósito y ruta directa. |

Medir nudos y valores compilados y remuestreados, área por tramos, muestras antes, dentro y después del soporte, y asignación del canal. Comparar trayectorias antes y después del inicio y el fin con las tolerancias por estado del fixture o un presupuesto documentado. La prueba debe detectar un inicio prematuro incluso si el área total coincide. Preservar controles de perfusión a tiempo cero, fondo, síntesis y la combinación NL. Cerrar los dos resultados por separado con los controles de I01 y revisar en PBM-09 si comparten entrega. [CV06, recibo PB01-E2-0156](validation/post_book_01/empirical-evidence-register.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_grouping_regression.py tests/test_canonical_units_followups.py tests/test_u_units_regression.py
```

### Cierre PBM-02 · 2026-12-11

**PASS / COMPLETE / AUTHOR APPROVED.** El autor aceptó el candidato `4fecb51c16920c331dede548a4ccd364378eb928` de `codex/pbm-02` y autorizó su publicación por avance rápido a `main`. La implementación `2aa975c1f04d9a9c29e64eefd7bbca85c0e271b8` desciende de la base publicada `18785b86b60d59a307b9c137fb967a693dfbed65`. El intérprete de `om_env` (Python 3.12.16) resolvió `core` y `core.scenarios.grouping` desde el checkout de la rama. La comprobación de imports y `env_check.py` devolvieron 0.

El cambio se concentra en escenarios/entradas. Para la agrupación automática LIN/SPLIT, el remuestreo asigna cero al canal de evento fuera del intervalo compilado y mantiene la evaluación por tramos dentro de él. Si el primer nudo combinado ya contiene una dosis, una consulta anterior conserva el primer valor de fondo y toma cero para el evento. Se conservaron las columnas de `B`, las unidades, la malla combinada, ZOH, los saltos exactos, la retención de fondo y de trayectorias generales y la mezcla aditiva NL. Los únicos cambios ejecutables están en el [agrupador](../core/scenarios/grouping.py) y sus [regresiones](../tests/test_grouping_regression.py). Se cotejaron compilador, runners, motores LIN/SPLIT/NL, los modelos de los fixtures y el recibo CV06 `PB01-E2-0156`.

| Ruta | Canal y cantidad administrada | Trayectoria verificada |
| --- | --- | --- |
| Lineal | Columna añadida hacia el compartimento central. `[24, 26) h` a 150 mg/h, 300 mg integrados y tasa cero fuera del intervalo. | El central a 1 h dio 210,7488821 mg con el bolo de fondo. Los dos estados concuerdan con la propagación matricial por tramos y con la perfusión directa. |
| Híbrido/split | Columna añadida hacia el depósito. `[120, 121) h` a 1,10738255034 × 10⁻⁶ mol/h, 165 mg equivalentes y tasa cero fuera del intervalo. La síntesis conserva su propia columna y 5,5275 × 10⁻¹¹ mol/h. | El depósito dio 0 nmol antes del inicio, incluido el reporte a 0,333410512 h. Durante la perfusión y el lavado concuerda con la solución exacta de entrada constante y decaimiento de primer orden. Los cinco estados concuerdan con la ruta directa en el prefijo de la malla CV06 hasta 124 h. |

Se comprobaron los nudos compilados y combinados, muestras a ambos lados de los límites, tasa e integral rectangular. El presupuesto de cantidad fue `1e-8 mg`. Las comparaciones de trayectoria usaron `rtol=1e-10` con `atol=1e-10 mg` en lineal y `atol=1e-8 nmol` en split. Los casos con perfusión a tiempo cero verificaron también la retención de ambos extremos de una entrada de fondo variable.

- **Reproducción.** `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_grouping_regression.py --maxfail 0` devolvió 1 en la base con las nuevas regresiones. Se ejecutaron 13 casos, con seis fallos esperados y siete pases. Las rutas agrupadas dieron 3900 y 19965 mg, y las muestras previas al inicio dieron 336,7587734 mg en el central y 368,419105 nmol en el depósito. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_grouping_regression.py_164544.log`.
- **Aceptación.** El comando focal de tres archivos indicado arriba devolvió 0 sobre el commit de implementación. Ejecutó 46 casos, con 46 pases, cero skips y cero deselecciones. Los cuatro nodos R208 (canal y trayectoria en cada ruta), los dos nodos de extremos y el control aditivo NL se ejecutaron. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_grouping_regression.py_tests_test_canonical_units_followups.py_tests_test_u_units_re_164858.log`.
- **Control PBM-01.** Se conservaron el compilador y las regresiones de duración mixta, precedencia y llamada sin unidades. Además del comando focal, `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_input_compiler_and_state_jumps.py` devolvió 0 con dos pases. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_input_compiler_and_state_jumps.py_164722.log`. `git diff --check` devolvió 0.
- **Entorno y alcance.** El intento restringido encontró `WinError 5` en la captura previa de Qt. La escalación gestionada permitió ejecutar los tests y el guard confirmó igualdad de la configuración Qt. Pytest avisó sobre el plugin Dash y los permisos de su caché. Ruff figuró como opcional no disponible. Evidencia nativa focal sobre la agrupación automática de `run_cases`. La validación externa y la calificación del producto instalado quedan fuera del alcance.

Para la publicación se reutilizó la evidencia focal de 46 + 2 pruebas aprobadas, con ambos comandos en exit 0 y sin omisiones, tras verificar la identidad del código y las pruebas respecto a los archivos validados. Los artefactos publicados de v1.3.0 siguen afectados por R208. [Aviso de v1.3.0](operations/known_issues_1_3_0.md#r208--delayed-infusion-with-automatic-grouping)

El autor aceptó el **PASS** de la revisión científica y técnica independiente de PBM-02 sobre la base publicada `3d70dc5ee512f1c102f437a3883419ef62bea0d9`. **PBM-02-R1 · NOT REQUIRED. I01 · COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.**

## PBM-03 · Propagación NL desde el instante del salto

**I02 · F0001/R170.** Dueño `SimulationManagerNL._simulate_with_state_jumps`. El salto modifica el estado en el instante físico de 120 h. El reporte siguiente a 120,24 h requiere propagar desde ese instante. Inspeccionar la llamada a `simulate_odeint_nl` y conservar las convenciones del resultado en el salto, los lados del evento y el tiempo de reporte. Edición acotada a `core/scenarios/engines/simulation_manager_nl.py` y a la cobertura en `tests/test_state_jumps_uniform_dt_invariance.py`. Modelos, motor base y split, tolerancias/defaults y compilador quedan de solo lectura. F0091 y F0092 son controles de regresión para LTI/linear/split y sus mallas decimales. [Motor NL](../core/scenarios/engines/simulation_manager_nl.py) · [Integrador](../core/models_py/nolinmodels.py)

**Aceptación.** En CV04, con depósito inicial de 90 mg y salto de 30 mg, la referencia a 120,24 h es 48,950336152733 mg y la salida previa 49,102317650855 mg. Verificar fronteras de integración, vectores, tiempos, unidades, estado post-jump y reportes mediante decaimiento analítico y el control independiente DOP853 de cinco estados. Incluir evento exacto sobre malla y otra malla desalineada, por ejemplo 0,18 h con el primer reporte a 120,06 h. Exigir concordancia a la precisión justificada por el fixture y el integrador, con el orden del error del control en malla como referencia. El resultado debe ser válido con evento fuera de grilla. La caracterización R171/dominios de positividad y la selección del lado de resultados OM son independientes. [CV04, recibo PB01-E2-0154](validation/post_book_01/empirical-evidence-register.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_state_jumps_uniform_dt_invariance.py tests/test_input_compiler_and_state_jumps.py tests/test_canonical_units_followups.py
```

### Cierre PBM-03 · 2026-12-11

**PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED.** El autor aceptó el candidato `6fe319b18aedcdb2e95e83f1b4fab7d7243ba7e3` de `codex/pbm-03` y autorizó su publicación por avance rápido a `main`. La implementación `b06815fc7a72bd6ad5f676f8e8ac4026260a21c3` desciende de la base publicada `3d70dc5ee512f1c102f437a3883419ef62bea0d9`. La comprobación de imports y `env_check.py` devolvieron 0 durante la validación del candidato. `om_env` (Python 3.12.16) resolvió `core` y el motor NL desde ese checkout.

En escenarios/ejecución, el motor NL incluye ambos límites físicos en la malla interna de cada tramo. En CV04 integra en horas de 0 a 120 y de 120 a 1440. Al acabar el primer tramo suma el vector de salto al estado en moles y transmite ese estado a `odeint` como condición inicial del segundo tramo. La salida conserva el número de reportes, la forma de los arrays, las unidades y los tiempos solicitados. Un reporte en el evento contiene el estado post-jump. También se verificó un tramo entre dos saltos sin reportes y la convención post-jump en los límites inicial y final. Se conservaron las opciones de integración, el reloj de las entradas y la interfaz del manager. [Motor NL](../core/scenarios/engines/simulation_manager_nl.py) · [Regresión](../tests/test_state_jumps_uniform_dt_invariance.py)

| Malla CV04 | Primer reporte después de 120 h | Depósito observado (mg) | Referencia analítica (mg) | Error máximo de los cinco estados (nmol) |
| --- | ---: | ---: | ---: | ---: |
| 0,72 h | 120,24 h | 48,950336161086 | 48,950336152733 | 4,89 × 10⁻⁷ |
| 0,72 h con reporte en 120 h | 120,24 h | 48,950336161086 | 48,950336152733 | 4,89 × 10⁻⁷ |
| 0,18 h | 120,06 h | 49,064278098409 | 49,064278090464 | 5,49 × 10⁻⁷ |

El oráculo del depósito aplica decaimiento de primer orden a 90 mg iniciales y al aporte de 30 mg desde el día 5, con `ka = 0.31/d`. La comparación con el depósito usa `rtol=0` y `atol=1e-7 mg`. El control DOP853 reexpresa las cinco ecuaciones en nmol y días, con presupuestos absolutos por estado de `(3e-7, 1.2e-8, 1e-8, 7.5e-7, 7e-7) nmol` según el orden de error observado en la malla con reporte en el evento. Las tres ejecuciones del motor usaron las opciones CV04 `rtol=1e-9` y `atol=1e-18 mol`. Se verificaron los dos vectores de tiempos de integración y la suma del salto exclusivamente en `Depot`. [Referencia CV04, PB01-E2-0154](validation/post_book_01/empirical-evidence-register.tsv)

- **Reproducción.** `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_state_jumps_uniform_dt_invariance.py --maxfail 0` devolvió 1 en la fuente base con las nuevas regresiones. Pasaron 5 casos y fallaron 3. Antes de la corrección, el depósito dio 49,102317651250 mg a 120,24 h y 49,102317650823 mg a 120,06 h cuando el evento quedaba fuera de malla. El tramo entre dos eventos sin reportes falló con `IndexError`. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_state_jumps_uniform_dt_invariance.py_180938.log`.
- **Aceptación.** El comando focal indicado en esta fase devolvió 0 con 28 pases. Se ejecutaron los tres nodos CV04, el control de saltos consecutivos, los controles de paso LTI/split y las regresiones de compilación y unidades. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_state_jumps_uniform_dt_invariance.py_tests_test_input_compiler_and_state_jumps.py_te_181025.log`.
- **Controles F0092 e I01.** `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_decimal_time_grid.py tests/test_grouping_regression.py tests/test_u_units_regression.py` devolvió 0 con 183 pases. Se ejecutaron las mallas decimales lineales y split, y los controles PBM-02 de canal, trayectoria y fondo. La validación focal y los controles sumaron 211 pases, cero skips y cero deselecciones. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_decimal_time_grid.py_tests_test_grouping_regression.py_tests_test_u_units_regression_181052.log`.
- **Modalidad y límites.** Evidencia nativa focal. La captura de configuración Qt requirió escalación gestionada tras `WinError 5` en la ejecución restringida. El guard verificó igualdad de configuración y pytest registró avisos del plugin Dash y de permisos de caché. Ruff figuró como opcional no disponible. R171, resultados externos OpenModelica/FMU y calificación de la entrega requieren evidencia propia.
- **Cierre documental.** `git diff --check` y `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` devolvieron 0. El código y las pruebas del candidato coinciden con los archivos validados.

La publicación reutiliza los 28 pases focales y los 183 complementarios por identidad del código y las pruebas con los archivos validados. Los artefactos publicados de v1.3.0 siguen afectados por R170. R171 mantiene su evaluación separada de positividad y precisión dependiente de la escala. [Aviso de v1.3.0](operations/known_issues_1_3_0.md#r170--nonlinear-state-jump-between-report-times)

**PBM-03-R1 · NOT REQUIRED AT THIS CHECKPOINT.** La revisión científica y técnica independiente queda pendiente sobre la implementación publicada. Un hallazgo material requerirá autorización separada para una corrección focal. PBM-04 requiere autorización expresa de diseño. [Traspaso para PBM-04](#pbm-04--prompt-para-una-autorización-posterior)

## PBM-04 · Contrato de cola de momentos legacy

**I03 · F0006/R249, F0041 y F0101.** Fase de diseño de métricas, con lectura del estimador y los consumidores declarativos. El único entregable es la propuesta científica en este roadmap o un documento breve enlazado desde aquí. Código, test, declaraciones y métricas M0–M4 son contexto protegido. Conservar CDEC-01 y distinguir la integración del perfil suministrado, su exponencial subyacente y la predicción de cola. [Moments](../core/metrics/moments.py) · [Delegación declarativa](../core/scenarios/experiment_specs/metrics.py) · [CDEC-01](validation/post_book_01/contract-decisions.md#cdec-01--r249-y-los-dominios-de-integración)

Especificar admisibilidad de la muestra terminal, estimando, selección de ventana y fit, frontera observada y origen de extrapolación, continuidad, diagnósticos y error, compatibilidad válida y tratamiento de resultados históricos. Comparar rechazo explícito cuando sea inadmisible, ventana completa hasta 15 h y extrapolación desde allí, y prefijo declarado hasta 14 h con extrapolación desde 14 h. Cotejar por antiderivadas las áreas bajo el perfil medido y el ajuste, y sus dominios disjuntos para órdenes 0–3. Para dosis 100, contrastar también CL y Vss. El documento explicará qué interpretación del cero requiere cada opción. Cualquier política de BLOQ, censura, imputación o sustitución del cero requiere su propia justificación científica y aprobación.

**Aceptación y puerta.** Entregar un contrato revisable con rutas demostradas, decisiones y oráculos reproducibles, separado de un eventual cambio del estimador. Basta el cotejo estático de llamadas, derivación de C2 y `git diff --check` para un contrato sustentado por esas referencias. Si el diseño necesita evidencia adicional, acotarla por estimando y solicitarla como tal. Someter a revisión DG03. PBM-05 queda bloqueada hasta que el autor apruebe explícitamente la política y el alcance.

## PBM-05 · Corrección de momentos legacy

**I04 · F0006/R249 y F0101.** Implementar el contrato aprobado en PBM-04 más DG03. Dueño `core/metrics/moments.py`. Alcance demostrado `moment`, `auc`, `aumc`, `CL_moments` y `Vss_moments`. Confirmar qué variantes fraccional/adaptativa y qué delegaciones realmente heredan la frontera. Editar `core/scenarios/experiment_specs/metrics.py` sólo si su ruta afectada necesita una adaptación contractual probada. Cobertura focal en `tests/test_moments_adaptive_tail.py`, `tests/test_moments_iv_bolus.py` y `tests/test_experiment_spec_metrics.py` según los puntos afectados. Conservar formas, unidades, estimandos, comportamiento finito, matriz estructural/exacta, rutas válidas y rechazo infinito estricto de `MRT_moments` y `Rbar_moments`. `VCLz_moments` con CLz suministrado es un control. Evaluar por separado el consumidor que calcule su CLz con una ruta afectada.

**Aceptación.** Caso exp(−t/5) horario con cero a 15 h, control positivo y comparadores de ventana finita. Frente a AUC 5,0304050313 y AUMC 25,4358054488 previos, el criterio será el dominio aprobado y su oráculo antiderivado, o el diagnóstico explícito de inadmisibilidad. Los valores 5/25 del exponencial y 4,9752900600/24,6375563362 de la ventana completa más cola desde 15 h corresponden a problemas diferentes. Cotejar órdenes 0–3, CL/Vss, unidades, selectores de cola, delegado elegible y casos válidos. Conservar regresión M1/M2 y los contratos M0–M4, y comunicar comparabilidad y eventual reanálisis conforme a DG03. La obligación de preservar resultados no incluye la contribución doble. La aceptación usa un oráculo independiente. [CV08, recibo PB01-E2-0158](validation/post_book_01/empirical-evidence-register.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_metrics_mrt.py tests/test_metrics_accumulation.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py -- -k 'moments or m1 or m2'
```

## PBM-06 · Compilación de StudyPlan expert

**I05 · F0005/R236 y F0059.** El constructor público `core.scenarios.study_api.expert` admite un nodo de barrido. `compile_level` comprueba `isinstance(payload, SweepNode)` con un `Protocol` no disponible para esa comprobación en runtime. Dueño `core/scenarios/study_compile.py`. Examinar `core/scenarios/sweeps.py` y `study_api.py` para elegir el menor cambio coherente si la definición del protocolo o frontera pública lo exige. Admitir un nodo válido y conservar el rechazo de entradas inválidas en el punto contractual. La decisión de validación depende de ese contrato y de cómo se expande `SweepPlan`. Edición de compilación y prueba positiva en `tests/test_sweeps_runners_validation.py`, con alcance adicional a la declaración del protocolo sólo si resulta imprescindible. `core/scenarios/runners.py` y el paradigma estricto de overrides se preservan.

**Aceptación.** El mismo nodo produce, por expert, seis casos en orden con `x` en [1,2], `y` en [3,4,5], identidad, overrides y metadatos de CV07. Cotejar el producto cartesiano especificado, la expansión directa y el grid ordinario con las mismas entradas y la identidad por caso y ruta. La reproducción de `TypeError` sirve de punto de partida y el resultado que se acepta es compilación positiva. Mantener los controles de claves desconocidas. El tutorial I06 puede avanzar por su ruta vigente. [CV07, recibo PB01-E2-0157](validation/post_book_01/empirical-evidence-register.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_sweeps_runners_validation.py tests/test_sweeps.py
```

## PBM-07 · Tutorial distribuido de barridos

**I06 · F0007/R40/R202, F0059.** Fuente editable `experiments/tutorial/Sweep_Runners.ipynb`. El ejemplo distribuido pasa `subject_id` como override y el modelo lo rechaza. Cambiar sólo las celdas que transportan identidad de sujeto, terapia y contexto de administración, usando metadata de caso y dejando en overrides los parámetros declarados por el modelo. Leer `SequenceNode`, la validación del runner y la adaptación `simulation_books:pyxcybsim/examples/Sweep_Runners.ipynb` como control. Preservar los runners, los originales documentados en S01 y los archivos del libro. [Tutorial](../experiments/tutorial/Sweep_Runners.ipynb) · [Notebook workflow](../.github/prompts/notebook-edit.prompt.md)

**Aceptación.** 18 resultados agrupados, seis por terapia high/low/mid, con identidad y metadatos correctamente asociados. Inspeccionar las celdas, cwd, imports y rutas de exporte, y ejecutar una copia con kernel verificado y salidas aisladas dentro del repositorio. Mantener estructura y flujo del notebook. Usar el procedimiento vigente para outputs si se guardan en la fuente. En una entrega posterior, hacer el mismo control con el cuaderno procedente del medio identificado por I21 y conservar fuente/instancia como ámbitos distintos. [S01, recibo PB01-E2-0163](validation/post_book_01/empirical-evidence-register.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/Sweep_Runners.ipynb --cells --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py notes/agent-runs/PBM-07/Sweep_Runners.ipynb --clear-first --no-inplace --kernel om_env
```

Aquí `notes/agent-runs/PBM-07/Sweep_Runners.ipynb` es la futura copia de ejecución preparada a partir de la fuente y con sus dependencias relativas resueltas.

## PBM-08 · Regresiones del CLI ModelSpec

**I07 · F0060 y control F0061.** Edición en `tests/test_modelspec_generate_cli.py`. Los dos dry runs seleccionados en CV13 dependían de la ruta retirada `core/models_py/model_specs`. Usar los archivos persistidos `models/models_py/two_comp_depot.modelspec` y `models/models_py/simple_tmdd_hybrid.modelspec` con `scripts/modelspec_generate.py`. Conservar los contratos de generación, diagnóstico, rechazo de sobreescritura y escritura temporal. CLI, declaraciones y modelos generados de producción son contexto protegido.

**Aceptación.** Verificar que ambos dry runs se seleccionan y pasan sin escribir outputs, y que continúan vigentes el resto de aserciones del fichero y la consolidación. La expresión `--marker 'not slow'` se acota al fichero CLI, pues sus casos carecen de marca sandbox. Es mantenimiento de pruebas de un contrato vigente. [CV13](validation/post_book_01/empirical-verification-results.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --marker 'not slow' --paths tests/test_modelspec_generate_cli.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_consolidation_contract.py
```

## PBM-09 · Integración y preparación de entrega

**Dueños.** Cada capa responde de los cambios previamente cerrados que entran en la entrega y de sus pruebas de alcance. I21 conserva las puertas de producto. El ámbito de esta admisión cubre integración, nota de cambios y verificación de los artefactos que se autoricen. Una regresión material se devuelve a su fase dueña. Los cambios de código correctivos, apertura de publicación y versión/fecha se deciden separadamente.

1. Fijar selección y commit. Ejecutar por `run_tests.py` las pruebas de las fases incluidas y los controles cruzados que puedan fallar por su composición. Para I01, incluir tanto la reconciliación cantidad/soporte como trayectorias lineal/híbrida y el fondo; si se incluye I02, controlar el instante del salto y las mallas. Para I04, comprobar el oráculo aprobado además de M1/M2, finitud, estructura y dependientes afectados. Revisar selección, fallos y skips antes de la aceptación. Ampliar la regresión segura según el delta y el checklist de release.
2. En caso de distribución autorizada, fijar fuente, medio, manifiesto, intérprete y entorno de instalación. Verificar entrega, smoke científico focal y tutorial afectado del producto real. Aplicar las puertas de la guía de releases al delta demostrado, conservar custodia, decisión de firma/migración y evidencias reutilizadas por identidad. Las extensiones de soporte necesitan su calificación explícita. [Guía Windows](operations/release_candidate_windows.md) · [Puerta F](validation/pyxcybsim_1_3_gate_f.md) · [I21 y alcance de producto](validation/post_book_01/PB01-E-development-roadmap.md#consolidación-y-calificación-condicional)
3. Cerrar con el alcance probado, limitaciones vigentes y comparación de artefactos. Proponer actualización del aviso según las correcciones comprobadas. Presentar la decisión de publicación al autor. Una revisión editorial posterior cotejará los ejemplos relevantes del libro con la fuente que el autor seleccione.

## Roadmap execution handoff

El coordinador conserva el prompt usado en PBM-01. PBM-03 está publicado y pendiente de revisión independiente. El siguiente alcance disponible para autorización separada es el diseño PBM-04. Reabrir las correcciones aceptadas de I01 requeriría evidencia material nueva. [Coordinador](pyxcybsim_next_product_stage_roadmap.md#proposed-pbm-01-execution-prompt) · [Cierre PBM-03](#cierre-pbm-03--2026-12-11)

### PBM-02 · Prompt ejecutado

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-02 de doc/pyxcybsim_corrective_maintenance_roadmap.md
tras la revisión de PBM-01 y la autorización explícita de PBM-02. Aplicar
AGENTS.md, .github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-sim-lti.prompt.md y .github/prompts/flow-sim-hybrid.prompt.md.
Verificar rama limpia, fuente e imports del candidato con om_env.

La sección PBM-02 fija el contrato R208, los dos oráculos de CV06 y el comando
focal. Editar core/scenarios/grouping.py, tests/test_grouping_regression.py y el
cierre de PBM-02 en este roadmap. Consultar en solo lectura el compilador, los
runners, los motores LIN/SPLIT y NL, y el recibo PB01-E2-0156. Verificar soporte y
canal del evento, trayectorias lineal e híbrida, fondo, síntesis y controles NL.
Ejecutar la validación focal de la sección PBM-02 y git diff --check. Registrar
los resultados lineal e híbrido y el commit local. Detenerse para revisión del autor.
```

### PBM-03 · Prompt para una autorización posterior

Prompt ejecutado tras la autorización expresa registrada en el cierre de PBM-03.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-03 de doc/pyxcybsim_corrective_maintenance_roadmap.md
tras autorización explícita del autor. Aplicar AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
.github/prompts/flow-sim-nl.prompt.md. Verificar rama limpia, base autorizada
e imports de core y del motor NL en om_env.

La sección PBM-03 fija el contrato R170, los oráculos CV04 y el comando focal.
Editar core/scenarios/engines/simulation_manager_nl.py,
tests/test_state_jumps_uniform_dt_invariance.py y el cierre de PBM-03 en este
roadmap. Inspeccionar en solo lectura el integrador NL, los motores LIN/SPLIT,
el compilador, los modelos del fixture y el recibo PB01-E2-0154. Conservar
la convención post-jump y las coordenadas físicas. R171, los runtimes
externos y la calificación de la entrega quedan fuera de esta fase.

Ejecutar la validación focal de la sección PBM-03 y git diff --check. Registrar
los resultados y el commit local. Detenerse para revisión del autor.
```

### PBM-04 · Prompt para una autorización posterior

La admisión requiere autorización expresa del autor para el diseño científico.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente el diseño PBM-04 de
doc/pyxcybsim_corrective_maintenance_roadmap.md tras autorización expresa.
Aplicar AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md y
.github/prompts/action-execute-roadmap-phases.prompt.md.

Usar la sección PBM-04 como contrato de alcance y aceptación. Revisar en solo
lectura core/metrics/moments.py, core/scenarios/experiment_specs/metrics.py,
CDEC-01 y la evidencia C2 de R249. El entregable es la propuesta científica
en este roadmap o en un documento breve enlazado desde su sección PBM-04.
Conservar código, pruebas, declaraciones y métricas M0–M4. Aplicar los cotejos
estáticos y por antiderivadas definidos en PBM-04 y ejecutar git diff --check.
Registrar el cierre y detenerse ante la puerta DG03 para revisión del autor.
```
