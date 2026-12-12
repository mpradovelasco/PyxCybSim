# PyxCybSim · Roadmap de mantenimiento correctivo

El coordinador POST-BOOK-01 registra la autorización aplicable. Este documento gobierna el alcance técnico y la aceptación de PBM-01–PBM-09. El punto de partida es la planificación de PB01.E sobre la priorización aceptada en `d1468d7226ec2df202f38cb78b85d8a5ac5b7754`. La evidencia de C2 es la referencia previa a la corrección. [Coordinador](pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation) · [Cierre PB01.E](validation/post_book_01/PB01-E-development-roadmap.md) · [Evidencia C2](validation/post_book_01/PB01-C2-dynamic-reconciliation.md)

## Admisión y secuencia

| Fase | Intervención | Alcance de la puerta de entrada |
| --- | --- | --- |
| [PBM-01](#pbm-01--duración-física-del-bolo-aproximado) | I01 · R197 | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** |
| [PBM-02](#pbm-02--soporte-causal-de-la-perfusión-agrupada) | I01 · R208 lineal e híbrido | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** |
| [PBM-03](#pbm-03--propagación-nl-desde-el-instante-del-salto) | I02 · R170 | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** |
| [PBM-04](#pbm-04--contrato-de-cola-de-momentos-legacy) | I03 · R249, definición científica | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS. DG03 APPROVED, STRATEGY B.** |
| [PBM-05](#pbm-05--corrección-de-momentos-legacy) | I04 · R249, corrección | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS. PBM-05-R1 · NOT REQUIRED.** |
| [PBM-06](#pbm-06--compilación-de-studyplan-expert) | I05 · R236 | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS. PBM-06-R1 · NOT REQUIRED.** |
| [PBM-07](#pbm-07--tutorial-distribuido-de-barridos) | I06 · R40/R202 | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS. PBM-07-R1 · NOT REQUIRED.** Tutorial del medio calificado en PBM-09. |
| [PBM-08](#pbm-08--regresiones-del-cli-modelspec) | I07 · CLI ModelSpec | **PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS. PBM-08-R1 · NOT REQUIRED.** |
| [PBM-09](#pbm-09--integración-y-preparación-de-entrega) | Cierre del Bloque A · I01–I07 e I21 | **PASS / COMPLETE / PUBLISHED.** Entrega estable v1.3.1. [Acta](validation/pyxcybsim_1_3_1_public_release.md) |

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

El autor aceptó el **PASS** de la revisión científica y técnica independiente sobre la base publicada `d55afac2d6dabd1621b275852595c71fec01ce0a`. **PBM-03-R1 · NOT REQUIRED. I02 · COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.**

## PBM-04 · Contrato de cola de momentos legacy

**I03 · F0006/R249, F0041 y F0101. Contrato científico y de API aprobado en DG03.** El dueño del estimador es `core/metrics/moments.py`. La **Estrategia B** aplica la misma política de admisibilidad a `moment` para todo orden soportado, `auc`, `aumc`, `CL_moments` y `Vss_moments` en fraccional y adaptativo, `MRT_moments` con extrapolación y `Rbar_moments` en `single_dose` con extrapolación. La ampliación de M1/M2 se circunscribe a la admisibilidad de la cola exponencial integrada. `VCLz_moments` conserva su contrato semi-NCA independiente de pendientes e interceptos con `CLz` suministrado. [CDEC-01](validation/post_book_01/contract-decisions.md#cdec-01--r249-y-los-dominios-de-integración) · [DG03](validation/post_book_01/planning-decisions.md#pb01-dg03--r249-política-terminal-y-migración)

### Estimando y frontera

Sea $S(t)$ el interpolante LULD de las observaciones que entran a la integración y $b$ el fin de esa ventana. El perfil físico subyacente requiere un modelo o evidencia independiente. El ajuste log-lineal $\log c=\alpha-\lambda_z t$ aporta una tasa de decaimiento a partir de una ventana de ajuste. La extrapolación comienza en $b$ y su amplitud $A_b=S(b)=c_b$ es la observación final positiva. Así se conserva la continuidad y el anclaje legacy válido incluso si $e^{\alpha-\lambda_z b}$ difiere de $c_b$. El selector de puntos para el ajuste sólo decide qué datos estiman $\lambda_z$. El extremo observado y el origen de la cola se fijan en la misma frontera, con dominios disjuntos $[t_0,b]$ y $(b,\infty)$.

Para cada orden entero soportado $m\ge0$, el momento finito es el primer sumando y el infinito admisible es la suma. $t_0$ es la primera observación efectivamente integrada, incluido el efecto del filtro explícito `iv_bolus` donde corresponda. Si $t_0>0$, el estimando infinito cubre $[t_0,\infty)$ y el inicio se declara truncado. Se integra desde esa muestra, sin reconstruir el intervalo precedente ni desplazar el origen del peso $t^m$. El estimando de un inicio truncado sólo acredita exposición en su propio horizonte. La interpretación como exposición postadministración completa o residencia sistémica requiere sus propias hipótesis. La sustitución $s=t-b$ da la integral cerrada de cola y su unidad es concentración multiplicada por tiempo elevado a $m+1$.

$$
M_m=\int_{t_0}^{b}t^m S(t)\,dt+T_m(b),\qquad
T_m(b)=\int_b^\infty t^m A_b e^{-\lambda_z(t-b)}\,dt
= A_b\sum_{j=0}^m {m\choose j}\,b^{m-j}\frac{j!}{\lambda_z^{j+1}}.
$$

Para $m=1$ la cola vale $A_b(b/\lambda_z+1/\lambda_z^2)$, conforme a E-02. El AUMC LULD integra $tS(t)$ sobre el interpolante de concentración. La cuadratura declarativa por trapecios aplica su regla histórica a $t_i c_i$. [M0, E-02](CybSimPKMetrics_M0_corrections.md#e-02--exponential-aumc-tail) · [M0, N-01](CybSimPKMetrics_M0_corrections.md#n-01--finite-interval-aumc-quadrature-is-a-method-choice)

### Admisibilidad y políticas

La inferencia exponencial supone que el sufijo representa una fase terminal continua del mismo observable y régimen. La validez física de ese supuesto requiere conocimiento del perfil y del régimen además de la pendiente ajustada.

- **Rechazo explícito.** `tail=True`, incluido por omisión, requiere un sufijo contiguo de observaciones positivas finitas que incluya la última muestra integrada. Se rechaza cada ventana candidata que contenga una observación no positiva en cualquier posición. Conservar todas las observaciones de la ventana de integración aunque el ajuste adaptativo seleccione otro sufijo admisible que termine en $b$. Los ceros fuera de la ventana de ajuste, incluido el predosis, conservan su papel en LULD según cada API. Si la extrapolación resulta inadmisible, lanzar `ValueError`. La ventana finita se obtiene mediante `tail=False`.
- **Criterios del ajuste.** Conservar las comprobaciones vigentes de datos finitos y tiempos estrictamente crecientes, así como las reglas científicamente admisibles de selección. Un candidato requiere el mínimo de puntos de su ruta (nunca menos de tres), variación temporal suficiente, declive ajustado con $\lambda_z$ positiva y finita y momentos requeridos finitos. Se conservan la preferencia adaptativa pospico y el recurso diagnosticado a otros candidatos admisibles. Los límites de fracción extrapolada pedidos explícitamente conservan su efecto. Los indicadores de calidad sólo condicionan la aceptación cuando el estimador tiene un criterio explícito.
- **Ventana completa con continuación ajustada, alternativa diferida.** La comparación mantiene $S(t)$ hasta $b$ y empieza allí con $A_b$ predicha por el ajuste. En CV08 el límite derecho sería $e^{-3}$ con observación cero en 15 h. El modelo compuesto es disjunto y discontinuo. Su uso requeriría evidencia independiente para el régimen posterior y la amplitud en la frontera, además de las hipótesis de dosis, vía y observable para interpretar CL y Vss.
- **Prefijo declarado con continuación, alternativa diferida.** Definir el prefijo requiere una decisión explícita de ventana, conservar la procedencia de las muestras y justificar el régimen terminal con evidencia ajena al valor aislado. En CV08 excluir `[14,15]` del observado recupera el exponencial sintético por construcción.

El cero se conserva como observación y su valor numérico por sí solo deja indeterminados BLOQ, censura, imputación, extinción física y exclusión de la muestra. Requieren diseño científico y autorización propios las APIs de prefijo, la amplitud predicha, la certificación de cola físicamente nula, las políticas de BLOQ/censura/imputación, la reconstrucción previa a $t_0$, la armonización general del ajuste terminal o la sensibilidad y las métricas declarativas de horizonte infinito.

### Referencias analíticas para CV08

En horas, $t=0,\ldots,15$ y $c=e^{-t/5}$ hasta 14, con cero suministrado en 15. La fracción 0,75 ajusta las muestras 12–14 y da $\lambda_z=0,2\ \mathrm{h}^{-1}$. Para este fixture, $S(t)=e^{-t/5}$ hasta 14 y $S(t)=e^{-14/5}(15-t)$ en `[14,15]`. Con $E_m(x)=\int_x^\infty t^m e^{-t/5}\,dt$, la integración por partes da $E_0(x)=5e^{-x/5}$ y $E_m(x)=5[x^m e^{-x/5}+m E_{m-1}(x)]$. Sea $L_m=e^{-14/5}[15t^{m+1}/(m+1)-t^{m+2}/(m+2)]_{14}^{15}$. El observado completo es $O_m=E_m(0)-E_m(14)+L_m$. El legado sumaba $O_m+E_m(14)$, contando ambas contribuciones en `[14,15]`. Continuar desde 15 elimina $E_m(14)-E_m(15)$. Elegir el prefijo hasta 14 elimina $L_m$ y da $E_m(0)=m!5^{m+1}$. Estas referencias se obtienen sin llamar al estimador.

| Orden | Observado $O_m$ | Observado $L_m$ en 14–15 h | Ajuste en 14–15 h | Legado solapado | Completa + cola desde 15 h | Prefijo + cola desde 14 h |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 · AUC | 4,7263547182 | 0,0304050313 | 0,0551149713 | 5,0304050313 | 4,9752900600 | 5,0000000000 |
| 1 · AUMC | 19,6588494994 | 0,4358054488 | 0,7982491126 | 25,4358054488 | 24,6375563362 | 25,0000000000 |
| 2 | 138,8848130681 | 6,2482339347 | 11,5659005850 | 256,2482339347 | 244,6823333498 | 250,0000000000 |
| 3 | 1244,8412955633 | 89,6066677814 | 167,6457892847 | 3839,6066677814 | 3671,9608784967 | 3750,0000000000 |

Con dosis 100, $F=1$, `t_inf=0` e `iv_bolus=False`, $CL=100/M_0$, el centroide es $M_1/M_0$ y $Vss=100M_1/M_0^2$. Con dosis en mg y concentración en mg/L, las unidades de CL y Vss son L/h y L. La fila finita expresa las razones legacy de esa ventana.

| Política o control | CL | Centroide, h | Vss |
| --- | ---: | ---: | ---: |
| Rechazo de infinito, política aprobada | `ValueError` | — | `ValueError` |
| Ventana finita solicitada | 21,1579549066 | 4,1594105122 | 88,0046200561 |
| Legado solapado | 19,8791149773 | 5,0564130106 | 100,5170156102 |
| Completa + cola desde 15 h | 20,0993306508 | 4,9519839123 | 99,5315620304 |
| Prefijo + cola desde 14 h | 20,0000000000 | 5,0000000000 | 100,0000000000 |

En el control totalmente positivo, el observado es $E_m(0)-E_m(15)$ y la cola admisible es $E_m(15)$ con la muestra $e^{-3}$ como amplitud. El total coincide con $E_m(0)$ y con los números del prefijo por construcción de la exponencial. CV08 conserva esa distinción y registra ambas ramas legacy y los controles estrictos. [Recibo PB01-E2-0158](validation/post_book_01/empirical-evidence-register.tsv) · [CV08.json y sonda en el archivo C2](validation/post_book_01/PB01-C2-evidence.zip)

### Rutas comprobadas en la base publicada

| Entrada | Propagación comprobada |
| --- | --- |
| `moment`, `auc`, `aumc` | `moment` suma `_luld_segments` y `_exp_tail` con fracción fija. `auc` y `aumc` delegan los órdenes 0 y 1. |
| `CL_moments`, `Vss_moments` | Por fracción llaman a `moment` y calculan el diagnóstico por separado. En adaptativa consumen AUC/AUMC de `_select_terminal_tail_adaptive` vía `_evaluate_terminal_tail_candidate`. Ambas variantes afectadas usan actualmente toda la ventana más la cola desde el último positivo. `Vss_moments` debe usar la misma frontera, ajuste y amplitud para AUC y AUMC. |
| `MRT_moments`, `Rbar_moments` | `_profile_moment_pair` ya rechaza el cero final en infinito. La ampliación DG03 impide admitir un candidato que filtre una observación no positiva de su ventana de ajuste. `Rbar_moments` comparte la cola integrada en `single_dose`. |
| `.experimentspec` | `_moment_metric_value` delega CL/Vss con `tail=False` y `_compute_moment_metric` rechaza `tail=true`. El consumidor dinámico de dosis explícita usa `_legacy_dynamic_moments` para CL/MRT/Vss con trapecios finitos. `kind = auc` y `kind = aumc` de dataset calculan trapecios propios. El alcance declarativo comprobado se limita a estas rutas finitas y al ajuste de pendientes de VCLz. |
| `VCLz_moments` y métricas derivadas | `VCLz_moments` usa pendientes de perfiles emparejados y `CLz` provisto, con control CV08 `(10, 2, False)` en ambos perfiles. El declarativo no dinámico toma `clz_matrix`, con `Vss_ref` matricial o muestreado finito. El dinámico recibe escalares declarados. Un consumidor externo que derive `CLz` o `Vss_ref` de una ruta afectada, o `Frel`/`Fabs` de exposiciones afectadas, hereda el resultado por sus entradas. La identidad física de `CLz` con CL requiere su propia justificación. |

Se cotejaron `cl_mom` y `vss_mom` del ejemplo archivado, `vclz_ev` con dependencias matriciales, `auc_cp` del tutorial V1.0 y el consumidor dinámico de dosis explícita de las pruebas. [CL y Vss archivados](../experiments/archive/experiment_specs_legacy/tests/two_comp_depot_v0_3_moment_metrics.experimentspec) · [VCLz archivado](../experiments/archive/experiment_specs_legacy/tests/two_comp_depot_v0_3_vclz_moments.experimentspec) · [AUC de dataset](../experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec) · [Estimador](../core/metrics/moments.py) · [Despacho](../core/scenarios/experiment_specs/metrics.py) · [Pruebas declarativas](../tests/test_experiment_spec_metrics.py) · [Pruebas dinámicas](../tests/test_experiment_spec_nonlinear_hybrid.py)

### Compatibilidad, diagnóstico y sensibilidad

**Compatibilidad.** Se conservan firmas, valores por defecto, imports, unidades, formas y orden de retorno, comportamiento numérico admisible y ventanas finitas. Quedan vigentes el factor $F$ en CL/Vss, `iv_bolus`, `t_inf/2` y el significado observable del `MRTsys` legacy. M1/M2 conservan sus otros contratos, incluidos los supuestos de entrada y origen, las unidades, los estimandos, los ciclos observados y la comparación a fase fija. También se conservan las métricas estructurales, exactas y matriciales, M3 y los diferimientos M4. El autor acepta el cambio de semántica para llamadas con `tail=True` que recibían silenciosamente un resultado finito y para las ventanas terminales inadmisibles que M1/M2 podían aceptar al filtrar puntos. [M0.D](pyxcybsim_next_product_stage_roadmap.md#m0d--exact-proposed-api-and-return-contracts) · [Cierre M0–M4](pyxcybsim_next_product_stage_roadmap.md#m4-author-approval-and-publication-closeout--2026-10-04)

**Estimación y diagnóstico comunes.** Compartir primitivas internas de admisibilidad, ajuste y cola donde proceda. Los valores, las fracciones extrapoladas y el diagnóstico de cada ajuste provienen de la misma decisión y el mismo cálculo. Si se calculan AUC y AUMC conjuntamente, usar el mismo perfil observado, ventana de ajuste, tasa, extremo observado, origen y amplitud de cola. `ValueError` identifica el criterio incumplido. Conservar las claves vigentes de `return_info` y sus significados. Añadir, donde proceda, el inicio efectivo y su condición de truncado, los límites observados, los extremos de ajuste, el origen de extrapolación y la amplitud con su procedencia. `tail_start_time` sigue indicando el inicio del ajuste.

**Sensibilidad legacy.** Conservar su interpretación y retorno público. La base inadmisible lanza `ValueError`. Sólo las perturbaciones admisibles contribuyen a la sensibilidad. Si carece de una estimación significativa, devolver la base admisible con sensibilidad `NaN`. La eliminación deliberada de observaciones es propia de las perturbaciones de sensibilidad.

**Compatibilidad numérica.** Evitar nuevos umbrales absolutos que dependan de la unidad. Contrastar perfiles físicos representativos en coordenadas compatibles y delimitar aparte las limitaciones preexistentes, como las comparaciones de acondicionamiento temporal y las tolerancias `eps` de cada ruta. Cualquier cambio de política sobre esas limitaciones requiere su propia justificación. Mantener el comportamiento de los límites explícitos de fracción extrapolada.

**Resultados históricos.** Revisar selectivamente estudios con `tail=True` (incluido por omisión) en las rutas afectadas o con dependencias demostradas. Conservar datos, versión, método, ventana observada, puntos de ajuste, origen y amplitud de la cola, dosis y unidades. Priorizar solapamientos, retornos finitos tras un ajuste fallido y candidatos que omitieron puntos no positivos de su propia ventana. Recalcular desde entradas originales sólo bajo el estimando aprobado y comparar con la salida histórica identificada. Ante rechazo, registrar la inadmisibilidad de infinito y, si se solicita el cálculo finito, conservar su horizonte explícito. Cualquier corrección de un informe publicado se decide por estudio.

### Cierre PBM-04 · 2026-12-11

**PBM-04 · PASS / COMPLETE / AUTHOR APPROVED. DG03 · APPROVED, INCLUDING STRATEGY B. PBM-04-R1 · NOT REQUIRED.** El autor acepta la revisión científica y técnica independiente y autoriza la publicación documental sobre `d55afac2d6dabd1621b275852595c71fec01ce0a`. Los únicos archivos de publicación son este roadmap y el coordinador. Se reutilizan las 52 comparaciones analíticas de CV08 aprobadas y la evidencia C2 (`logs/pb01c2-v08-moments_002958.log` dentro del ZIP, exit 0). R249 sigue abierto como defecto de implementación. PBM-05 queda **READY FOR SEPARATE AUTHOR AUTHORIZATION / NOT STARTED**. [Aviso de 1.3.0](operations/known_issues_1_3_0.md#r249--overlapping-domains-in-legacy-sampled-moments)

La validación de publicación es documental. `git diff --check` y `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` devolvieron 0 con salida de consola. El cotejo Git confirmó el alcance de dos documentos y la identidad de las referencias y fuentes protegidas. La validación ejecutable del estimador corresponde a PBM-05.

El autor aceptó la revisión independiente del contrato publicado en `92464a9bf676b68ae80ac4619ab568ebc3bb4ea3` y autorizó exclusivamente PBM-05. **PBM-04-R1 · NOT REQUIRED.**

## PBM-05 · Corrección de momentos legacy

**I04 · F0006/R249 y F0101. Estrategia B aprobada en DG03.** La corrección pendiente se concentra en `core/metrics/moments.py` y cubre todas las rutas de momento muestreado con cola integrada enumeradas en PBM-04. La edición alcanza el estimador, las regresiones necesarias en los archivos existentes y el cierre en este roadmap. El adaptador declarativo, las declaraciones, los artefactos publicados y las referencias aceptadas son controles de solo lectura. El inicio de la implementación requiere autorización expresa independiente.

**Aceptación técnica de PBM-05.**

1. Reproducir el solapamiento previo de CV08 y exigir `ValueError` con el cero final en todas las APIs de la Estrategia B, incluidos órdenes 0–3 y ambos selectores donde se admitan. Cotejar los controles finitos y positivos, CL y Vss con CV08 (`rtol=2e-11`, `atol=1e-13`, referencias sin redondear). Cubrir un extremo negativo, un sufijo insuficiente, falta de declive y datos no finitos. Las solicitudes fraccional y adaptativa sin candidato admisible deben fallar aunque se soliciten diagnósticos o sensibilidad.
2. Con último valor positivo, cubrir un cero interior de un candidato fraccional y de uno adaptativo, incluido M1/M2. Comprobar el rechazo de ese candidato y, con selección adaptativa, la elección de un sufijo posterior contiguo admisible cuando exista. Verificar por oráculo que la integral observada conserva el tramo con el cero. Probar también una observación interior no positiva situada antes del ajuste elegido y un cero predosis válido. Conservar la selección y sus diagnósticos de recurso para candidatos admisibles.
3. Cotejar perfil observado, ventana de ajuste, $\lambda_z$, $b$, origen, amplitud, contribuciones disjuntas y fracciones extrapoladas en los valores y diagnósticos, con una sola selección para AUC y AUMC. En `t=0,…,5`, `c=(24,16,12,8,4,3)`, la fracción 0,5 (o malla adaptativa `(0.5,)`) ajusta `3,4,5`, da $\lambda_z=\log(8/3)/(2\,\mathrm{h})$ y usa amplitud medida 3, distinta de la ordenada del ajuste. Verificar el significado de `tail_start_time`, los límites explícitos y la equivalencia física de perfiles representativos en unidades compatibles de tiempo y concentración.
4. Probar sensibilidad con base admisible y perturbaciones válidas e inválidas, comprobar la exclusión de las inválidas del cálculo y exigir `NaN` cuando la sensibilidad sea indefinida. Verificar el `ValueError` de una base inadmisible con sensibilidad activada. Conservar la aridad y el orden de los retornos.
5. Probar el horizonte finito explícito y un inicio $t_0>0$ con cola. Cotejar por oráculo la integral desde la primera muestra usada con los pesos en el reloj original y verificar inicio y truncamiento en el diagnóstico, también después del filtro explícito `iv_bolus` donde corresponda. Conservar la corrección de infusión, el escalado por $F$ y el significado del centroide. En tests cuyo ajuste era insuficiente, escoger explícitamente el horizonte que corresponde a la aserción científica y cubrir por separado el rechazo de infinito.
6. Conservar los demás contratos M1/M2, incluidos MRT de 5 h para el control positivo y 4,1594105122 h para el cero en horizonte finito, Rbar positivo con `tau=2 h` ($1/(1-e^{-2/5})$), ciclos observados con razón 2 y comparación a fase fija. Verificar el delegado CL/Vss finito y su rechazo de `tail=true`, los trapecios del dataset y de dosis dinámica, `VCLz_moments` con `CLz` suministrado y los controles estructurales y matriciales. Registrar los nodos ejecutados, sus resultados y la compatibilidad según DG03. [CV08](validation/post_book_01/PB01-C2-evidence.zip)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py tests/test_moments_iv_bolus.py tests/test_moments_extended.py tests/test_metrics_mrt.py tests/test_metrics_accumulation.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py tests/test_experiment_spec_nonlinear_hybrid.py '--' -k 'moments or moment_metric or dataset_profile_metric or m1 or m2 or matrix_lti_metric_adapter'
git diff --check
```

### Cierre PBM-05 · 2026-12-11

**PASS / COMPLETE / AUTHOR APPROVED. PBM-05-R1 · NOT REQUIRED AT THIS CHECKPOINT.** El autor aceptó el diff de seis archivos y los 452 pases focales, y autorizó su publicación por avance rápido desde `92464a9bf676b68ae80ac4619ab568ebc3bb4ea3`. La implementación y las regresiones aceptadas se identifican por `cea89db782f191d2ca66a5e1b3f81919447ac081`. Este cierre acompaña su publicación documental en `main`. **I03 · COMPLETE / AUTHOR APPROVED / PUBLISHED. I04 · IMPLEMENTED / VALIDATED / AUTHOR APPROVED / PENDING INDEPENDENT REVIEW OF PUBLISHED SOURCE.** Un hallazgo material en esa revisión requiere autorización separada para una corrección focal.

La implementación se concentra en [momentos muestreados](../core/metrics/moments.py) y las regresiones de [colas](../tests/test_moments_adaptive_tail.py), [bolo IV](../tests/test_moments_iv_bolus.py), [MRT](../tests/test_metrics_mrt.py) y [delegación finita](../tests/test_experiment_spec_metrics.py). También se inspeccionaron las rutas de acumulación, volumen extendido y biodisponibilidad, el adaptador y sus declaraciones, los contratos M0–M4 y la evidencia aceptada CDEC-01/DG03/CV08.

Las siete APIs comparten la evaluación de sufijos terminales contiguos. El perfil observado se integra desde la primera muestra usada hasta el último tiempo suministrado. El mismo ajuste aporta la tasa y los diagnósticos de AUC/AUMC, y la extrapolación se ancla a la concentración medida en ese último tiempo. Se conservan firmas, formas de retorno, unidades, el filtro explícito de bolo IV, los horizontes finitos, las correcciones de entrada y los contratos estructurales. La comprobación estática confirmó la identidad de las firmas y del ajuste semi-NCA independiente de `VCLz_moments` con la base. La sensibilidad legacy perturba el sufijo efectivamente ajustado y devuelve `NaN` cuando las perturbaciones admisibles son insuficientes para medir dispersión.

`tail=True` produce `ValueError` ante un ajuste inadmisible. Esto incluye el antiguo retorno finito implícito por falta de puntos y las ventanas M1/M2 que antes omitían ceros interiores al ajustar. Las pruebas que estiman infinito usan ahora muestras o fracciones que permiten el ajuste. Los controles que ya especificaban horizonte finito conservan ese estimando. El inicio real, el truncamiento inicial y la procedencia del anclaje constan en los diagnósticos. La equivalencia de unidades se verificó en los perfiles representativos de aceptación. Se conservan las limitaciones preexistentes de acondicionamiento temporal en fraccional legacy y los pisos numéricos de la búsqueda adaptativa legacy y de la aceptación legacy con límites explícitos.

**Reproducción y aceptación nativa.** El intérprete de `om_env` (Python 3.12.16) resolvió `core` y `core.metrics.moments` al checkout candidato. El chequeo de imports y `conda run --no-capture-output -n om_env python tools/agent/env_check.py` devolvieron 0. Los logs siguientes son relativos a `notes/agent-runs/2026-12-11/`.

- **Base publicada.** `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_adaptive_tail.py --maxfail 0 '--' -k cv08` devolvió 1, con diez fallos esperados, once pases y quince deselecciones. AUC 5,0304050313, AUMC 25,4358054488, CL 19,8791149773 y Vss 100,5170156102 confirmaron el solapamiento. Las rutas M1/M2 ya rechazaban el cero final. Log `pytest_sandbox_tests_test_moments_adaptive_tail.py_195151.log`.
- **Métricas.** El primer comando focal de arriba devolvió 0 con **380 pases**, cero omisiones. Se ejecutaron los rechazos CV08 y por cero interior, los controles de conservación de ventana, ajuste único, sensibilidad, coordenadas físicas y `VCLz_moments`. CV08 conserva los oráculos independientes de órdenes 0–3, CL/Vss y los controles M1/M2. Log `pytest_sandbox_tests_test_moments_adaptive_tail.py_tests_test_moments_iv_bolus.py_tests_test_moments_extended._200157.log`.
- **Declarativo.** El segundo comando focal devolvió 0 con **70 pases** y 183 deselecciones por el filtro. Se ejecutaron el rechazo de `tail=true` y la integración finita con cero final en CL/Vss, los trapecios de dataset y de dosis dinámica y los controles matriciales y VCLz. Log `pytest_sandbox_tests_test_experiment_spec_metrics.py_tests_test_experiment_spec_nonlinear_hybrid.py_200225.log`.
- **Consumidor M3.** `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_metrics_bioavailability.py '--' -k established_sampled_exposures` devolvió 0 con **2 pases** y 111 deselecciones. Esta selección comprueba las exposiciones muestreadas suministradas a biodisponibilidad. Log `pytest_sandbox_tests_test_metrics_bioavailability.py_200403.log`.

La captura de configuración Qt requirió escalación gestionada tras `WinError 5` en la ejecución restringida. El guard verificó igualdad de configuración. Pytest avisó sobre el plugin Dash y los permisos de caché. Ruff figuró como opcional no disponible. `git diff --check` y el chequeo canónico del ciclo de vida de notas devolvieron 0.

**Identidad de publicación.** Los recibos originales se conservan. Como carecían de huellas de código y pruebas, se repitieron sólo las tres selecciones focales. Ejecutaron los mismos 452 nodos con exit 0 en los tres comandos y configuración Qt verificada. Las huellas de los cinco archivos ejecutables coinciden antes y después de la repetición y con los blobs del commit de implementación. Los logs de esta comprobación, en el mismo directorio, terminan en `_201427.log` para métricas (380 pases), `_201433.log` para declarativo (70) y `_201438.log` para M3 (2).

**Aplicabilidad histórica.** El cotejo estático de `VdStudy` identifica los cuadernos Straube que suministran `CLz=cl_m` a `VCLz_moments`. La aplicabilidad de R249 a esos resultados depende del ajuste de CL que los alimentó. El cuaderno Bjornsson registra errores del estimador en su fila de resultado. La evidencia de los cuadernos es estática. R/PKNCA y Modelica/FMU están fuera de la validación focal. El aviso distingue la corrección en desarrollo del medio 1.3.0 afectado y conserva la información de compatibilidad para las futuras notas de versión. [CV08](validation/post_book_01/PB01-C2-evidence.zip) · [Aviso de 1.3.0](operations/known_issues_1_3_0.md#r249--overlapping-domains-in-legacy-sampled-moments)

El autor aceptó el **PASS** de la revisión independiente de PBM-05 sobre la base publicada `0e134fca146ef7431892c231e0f8fddf677e716c`. **PBM-05-R1 · NOT REQUIRED. I01–I04 · COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.**

## PBM-06 · Compilación de StudyPlan expert

**I05 · F0005/R236 y F0059.** El constructor público `core.scenarios.study_api.expert` admite un nodo de barrido. `compile_level` comprueba `isinstance(payload, SweepNode)` con un `Protocol` no disponible para esa comprobación en runtime. Dueño `core/scenarios/study_compile.py`. Examinar `core/scenarios/sweeps.py` y `study_api.py` para elegir el menor cambio coherente si la definición del protocolo o frontera pública lo exige. Admitir un nodo válido y conservar el rechazo de entradas inválidas en el punto contractual. La decisión de validación depende de ese contrato y de cómo se expande `SweepPlan`. Edición de compilación y prueba positiva en `tests/test_sweeps_runners_validation.py`, con alcance adicional a la declaración del protocolo sólo si resulta imprescindible. `core/scenarios/runners.py` y el paradigma estricto de overrides se preservan.

**Aceptación.** El mismo nodo produce, por expert, seis casos en orden con `x` en [1,2], `y` en [3,4,5], identidad, overrides y metadatos de CV07. Cotejar el producto cartesiano especificado, la expansión directa y el grid ordinario con las mismas entradas y la identidad por caso y ruta. La reproducción de `TypeError` sirve de punto de partida y el resultado que se acepta es compilación positiva. Mantener los controles de claves desconocidas. El tutorial I06 puede avanzar por su ruta vigente. [CV07, recibo PB01-E2-0157](validation/post_book_01/empirical-evidence-register.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_sweeps_runners_validation.py tests/test_sweeps.py
```

### Cierre PBM-06 · 2026-12-11

**PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS. PBM-06-R1 · NOT REQUIRED.** El autor aceptó el candidato `ade19ccb33c5ce8d9dbdd24b77500902b88ad495` de `codex/pbm-06` y sus 15 pases focales, y autorizó su publicación por avance rápido desde `0e134fca146ef7431892c231e0f8fddf677e716c`. La implementación se ejecutó en `stop_after_each_phase` con `MAX_PHASES_PER_RUN = 1`. El autor aceptó la revisión científica y técnica independiente sobre la base publicada `5beb785237ddb16953601d952b81bd0b374f1ff9`. **I01–I05 · COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.**

En escenarios/ejecución, `compile_level` exige que el payload expert tenga un `name` de tipo `str` y un `iter_items` invocable. Si alguno de esos atributos falta o es incompatible, se produce `TypeError` durante la compilación. El nodo válido se reutiliza por identidad en el `SweepPlan`, que sigue expandiéndolo con el contexto y RNG existentes. Se conservan la API pública, el protocolo estructural, las reglas de overrides, los metadatos, el rechazo de claves de parámetros desconocidas y los contratos científicos de la base. [Compilador](../core/scenarios/study_compile.py) · [Regresiones](../tests/test_sweeps_runners_validation.py)

El oráculo CV07 fija los pares `(1,3)`, `(1,4)`, `(1,5)`, `(2,3)`, `(2,4)`, `(2,5)`, con sus overrides, valores, etiquetas y caminos `g` por posición. Expert, `SweepPlan` directo y grid ordinario coinciden en los seis casos completos, incluidos seis `case_id` distintos y coincidentes entre rutas dentro del proceso. Los números de ID usan el hash de Python del proceso. También se ejecutaron el nodo estructural personalizado anidado, cuatro formas de payload inválido y los controles de overrides desconocidos, incluido el rechazo desde `run_study` con expert. [Recibo CV07 PB01-E2-0157](validation/post_book_01/empirical-evidence-register.tsv)

- En la base publicada, `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_sweeps_runners_validation.py '--' -k cv07` devolvió 1. Se seleccionó CV07 y se deseleccionaron 11 nodos. Pasaron los controles directo y grid dentro de CV07 antes del `TypeError` esperado de `isinstance` al compilar expert. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_sweeps_runners_validation.py_204612.log`.
- En el candidato, el comando focal de arriba devolvió 0. Se recopilaron y ejecutaron **15 nodos, todos aprobados**, con cero skips y cero deselecciones. `env_check.py` y el chequeo de imports devolvieron 0. `om_env` (Python 3.12.16) resolvió `core` y el compilador desde el checkout candidato. Log `notes/agent-runs/2026-12-11/pytest_sandbox_tests_test_sweeps_runners_validation.py_tests_test_sweeps.py_204714.log`.
- Los blobs de compilador `5efc29510127023df73361fa08daca86b9243c12` y pruebas `c054a7c355699bd9a9fd4294623c7c3692d03807` coinciden antes y después de la prueba focal. La captura de configuración Qt requirió escalación gestionada tras `WinError 5`. El guard confirmó igualdad de configuración. Pytest avisó sobre Dash, la caché y los retornos de tres tests preexistentes. Ruff figuró como opcional no disponible.
- `git diff --check` y `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` devolvieron 0.

La publicación reutiliza los 15 pases por identidad de los blobs del compilador y de ambos archivos de pruebas con el candidato validado. La evidencia es focal y nativa para compilación y barridos, con un manager simulado para el control del runner. Los notebooks, la suite global, R/PKNCA, Modelica/FMU y la calificación del medio quedan fuera de esta aceptación. R236 está corregido en el código fuente de desarrollo y los artefactos publicados de v1.3.0 siguen afectados. [Aviso de v1.3.0](operations/known_issues_1_3_0.md#study-construction-and-tutorial)

## PBM-07 · Tutorial distribuido de barridos

**I06 · F0007/R40/R202, F0059.** Fuente editable `experiments/tutorial/Sweep_Runners.ipynb`. El ejemplo distribuido pasa `subject_id` como override y el modelo lo rechaza. Cambiar sólo las celdas que transportan identidad de sujeto, terapia y contexto de administración, usando metadata de caso y dejando en overrides los parámetros declarados por el modelo. Leer `SequenceNode`, la validación del runner y la adaptación `simulation_books:pyxcybsim/examples/Sweep_Runners.ipynb` como control. Preservar los runners, los originales documentados en S01 y los archivos del libro. [Tutorial](../experiments/tutorial/Sweep_Runners.ipynb) · [Notebook workflow](../.github/prompts/notebook-edit.prompt.md)

**Aceptación.** 18 resultados agrupados, seis por terapia high/low/mid, con identidad y metadatos correctamente asociados. Inspeccionar las celdas, cwd, imports y rutas de exporte, y ejecutar una copia con kernel verificado y salidas aisladas dentro del repositorio. Mantener estructura y flujo del notebook. Usar el procedimiento vigente para outputs si se guardan en la fuente. En una entrega posterior, hacer el mismo control con el cuaderno procedente del medio identificado por I21 y conservar fuente/instancia como ámbitos distintos. [S01, recibo PB01-E2-0163](validation/post_book_01/empirical-evidence-register.tsv)

El autor autorizó además un refinamiento de la celda 6. El muestreador conjunto entrega `CL` en overrides y `DiseaseGrade` en metadatos mediante el retorno `(overrides_delta, meta_delta)` de `MonteCarloNode`. El control compara los diez pares en su orden original con la misma semilla y comprueba su destino en cada caso.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/Sweep_Runners.ipynb --cells --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py notes/agent-runs/PBM-07/Sweep_Runners.ipynb --clear-first --no-inplace --kernel om_env
```

Aquí `notes/agent-runs/PBM-07/Sweep_Runners.ipynb` es la copia de entrada aislada preparada a partir de la fuente.

### Cierre PBM-07 · 2026-12-11

**PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED. PBM-07-R1 · NOT REQUIRED AT THIS CHECKPOINT.** El autor autorizó únicamente PBM-07 en `stop_after_each_phase` con `MAX_PHASES_PER_RUN = 1`. Aprobó el refinamiento de `DiseaseGrade` y la publicación por avance rápido desde `5beb785237ddb16953601d952b81bd0b374f1ff9`. La implementación y el cierre de validación están en `9e8878ae0aa73bde9446e4fd18ff785f13cb6e5e`. **I06 · IMPLEMENTED / VALIDATED / AUTHOR APPROVED / PENDING INDEPENDENT REVIEW OF PUBLISHED SOURCE.**

El cambio ejecutable está en las celdas de construcción y consumo de casos del [tutorial distribuido](../experiments/tutorial/Sweep_Runners.ipynb). El ejemplo de terapia a partir de registros conserva las mismas pautas constante y exponencial. Las seis secuencias de sujeto conservan valor y etiqueta del camino y entregan `subject_id` en metadata. La terapia y la administración viajan por esa misma vía, y `k` es el único override de los casos ejecutados con el modelo de juguete. Se conservaron las 34 celdas, sus IDs y orden, los valores científicos, las condiciones iniciales, la malla, los métodos ZOH y la configuración del runner. Se cotejaron `SequenceNode`, la validación del runner, la adaptación del libro en `1ca06821c06279d54e9c2f0ae6a8f438dffe11b3` y el recibo S01 `PB01-E2-0163`. [Recibo S01](validation/post_book_01/empirical-evidence-register.tsv)

- **Admisión e inspección.** `env_check.py` y el comando de `inspect_notebook.py` indicado arriba devolvieron 0. `conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/tutorial/Sweep_Runners.ipynb` devolvió 0 con cero hallazgos. El kernelspec `om_env` apunta a `C:\DesarrolloyDatos\Areas\Working\Python\om_env\python.exe` (3.12.16). El propio kernel confirmó el cwd de trabajo aislado bajo `notes/agent-runs/` y los imports de `core`, `sweeps` y `runners` desde este checkout.
- **Reproducción.** La copia de base coincide por SHA-256 con la fuente distribuida de S01. El mismo wrapper, con `Sweep_Runners_baseline.ipynb` y `--output notes/agent-runs/PBM-07/Sweep_Runners_baseline_executed.ipynb`, reprodujo `UnknownOverrideKeysError` por `subject_id` en la celda 20 (índice cero 19). Exit Windows `-1`, registrado por el wrapper como `4294967295`. Log `notes/agent-runs/2026-12-11/nbconvert_notes_agent-runs_PBM-07_Sweep_Runners_baseline.ipynb_210818.log`.
- **Aceptación.** El comando de ejecución indicado arriba se lanzó con `--timeout 150 --command-timeout 240 --output notes/agent-runs/PBM-07/Sweep_Runners_executed.ipynb`. Exit 0, 22 celdas de código ejecutadas en orden y cero errores de celda. La copia de entrada coincide byte a byte con la fuente y la copia ejecutada conserva todas sus celdas y fuentes. Log `notes/agent-runs/2026-12-11/nbconvert_notes_agent-runs_PBM-07_Sweep_Runners.ipynb_210942.log`.
- **Oráculo y procedencia.** La copia suplementaria `Sweep_Runners_evidence.ipynb` añadió una celda de verificación y se ejecutó con el mismo wrapper y límites, con `--output notes/agent-runs/PBM-07/Sweep_Runners_evidence_executed.ipynb`. Exit 0. Verificó 18 éxitos, seis por terapia `high`, `low` y `mid`, con la matriz completa de cohorte, sujeto y terapia. Cotejó caso, trabajo y fila por orden e identidad, incluidos `k=1.0/0.6`, firma, tasas `2/0.5/1` y corte en `t=2.5`. El máximo error absoluto frente a la solución analítica de `dA/dt = -kA + u(t)` fue `1.78e-15` en las 918 muestras. Conteos y seis medias terminales coinciden con S01. También se verificaron los controles constante y bolo y la igualdad de las trayectorias obtenidas con las dos formas de describir la pauta constante/exponencial. Log `notes/agent-runs/2026-12-11/nbconvert_notes_agent-runs_PBM-07_Sweep_Runners_evidence.ipynb_211118.log`.
- **Artefactos y límites.** El tutorial produce tablas y gráficas dentro del cuaderno. El extracto de auditoría `notes/agent-runs/PBM-07/PBM-07_evidence.json` registra los resultados por caso y los hashes de las copias y fuentes. Ambas ejecuciones terminaron en 0. Los logs registran un aviso de escritura del historial IPython y un error de limpieza del rastreador de `loky`. La evidencia procede de la fuente de desarrollo en Python/Jupyter. La suite global, los runtimes externos y la calificación del medio quedan fuera de esta validación.

#### Refinamiento pedagógico de `DiseaseGrade`

**AUTHOR APPROVED / VALIDATED.** La celda 6 presenta los dos valores de cada extracción conjunta. `CL` conserva la transformación exponencial y `DiseaseGrade` conserva el valor de la segunda componente. Se preservaron distribución, covarianza, `rho=0.55`, semilla `7` y orden. La auditoría ejecutó la celda anterior con idéntica semilla y comparó por igualdad exacta los diez pares ordenados y sus caminos. Cada caso refinado contiene `CL` como único override y `DiseaseGrade` en metadatos. Cambió sólo la celda 6 respecto de la primera copia validada.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py notes/agent-runs/PBM-07/refinement/Sweep_Runners.ipynb --clear-first --no-inplace --kernel om_env --timeout 150 --command-timeout 240 --output notes/agent-runs/PBM-07/refinement/Sweep_Runners_executed.ipynb
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py notes/agent-runs/PBM-07/refinement/Sweep_Runners_evidence.ipynb --clear-first --no-inplace --kernel om_env --timeout 150 --command-timeout 240 --output notes/agent-runs/PBM-07/refinement/Sweep_Runners_evidence_executed.ipynb
```

Los dos comandos devolvieron 0. La copia limpia conservó 34 celdas y ejecutó las 22 de código en orden con cero errores. La auditoría verificó los 18 casos agrupados y su asociación con sujeto, cohorte, terapia, `k` y pauta. Pasaron las 918 comparaciones analíticas con `rtol=atol=1e-12` y error absoluto máximo `1.78e-15`. Los conteos de seis casos por terapia y las seis medias terminales volvieron a coincidir con S01. Los logs `notes/agent-runs/2026-12-11/nbconvert_notes_agent-runs_PBM-07_refinement_Sweep_Runners.ipynb_212826.log` y `notes/agent-runs/2026-12-11/nbconvert_notes_agent-runs_PBM-07_refinement_Sweep_Runners_evidence.ipynb_212826.log` conservan las observaciones operativas de IPython y `loky`.

La fuente y la copia de entrada aislada comparten SHA-256 `6b3ce62ac39956a47de5755b596d04cfc6ab38213bec3e2dabf84d5efcde02cd`. La copia ejecutada conserva los IDs, el orden y las fuentes de sus celdas. El recibo local `notes/agent-runs/PBM-07/refinement/PBM-07_evidence.json` tiene SHA-256 `10ba9f754ca481cb8a179ccae841584b833a84d1739dec6e4f18c18aec4bd8b1` y conserva los pares, resultados por caso y hashes de la evidencia. La inspección, el escaneo de portabilidad y `git diff --check` devolvieron 0. El [prompt de PBM-08](#pbm-08--prompt-para-autorización-separada) queda preparado para una autorización posterior.

El autor aceptó la revisión científica y técnica independiente de la base publicada `0eb1df6acaf1c0b42ecaa274d3cc73c9208cc881` como **PASS**. **PBM-07-R1 · NOT REQUIRED. I01–I06 · COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.**

La publicación reutiliza esa evidencia por identidad del cuaderno. `git cat-file --filters` reprodujo el SHA-256 validado con los finales de línea del checkout de Windows. Los cuadernos ejecutados, recibos y logs se conservan como evidencia operativa local bajo `notes/agent-runs/`. `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` devolvió 0. La corrección corresponde a la fuente de desarrollo y la calificación de un medio instalado queda pendiente de la selección de entrega. Los artefactos publicados de v1.3.0 siguen afectados. [Aviso R40/R202](operations/known_issues_1_3_0.md#study-construction-and-tutorial)

## PBM-08 · Regresiones del CLI ModelSpec

**I07 · F0060 y control F0061.** Edición en `tests/test_modelspec_generate_cli.py`. Los dos dry runs seleccionados en CV13 dependían de la ruta retirada `core/models_py/model_specs`. Usar los archivos persistidos `models/models_py/two_comp_depot.modelspec` y `models/models_py/simple_tmdd_hybrid.modelspec` con `scripts/modelspec_generate.py`. Conservar los contratos de generación, diagnóstico, rechazo de sobreescritura y escritura temporal. CLI, declaraciones y modelos generados de producción son contexto protegido.

**Aceptación.** Verificar que ambos dry runs se seleccionan y pasan sin escribir outputs, y que continúan vigentes el resto de aserciones del fichero y la consolidación. La expresión `--marker 'not slow'` se acota al fichero CLI, pues sus casos carecen de marca sandbox. Es mantenimiento de pruebas de un contrato vigente. [CV13](validation/post_book_01/empirical-verification-results.tsv)

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --marker 'not slow' --paths tests/test_modelspec_generate_cli.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_consolidation_contract.py
```

### Cierre PBM-08 · 2026-12-12

**PASS / COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS.** El autor aceptó los 14 pases focales, aprobó la implementación y autorizó su publicación por avance rápido desde `0eb1df6acaf1c0b42ecaa274d3cc73c9208cc881`. El cambio y el cierre de validación quedaron en `56ab85569bd1604a594676197fcebf2160bdbb5b` de `codex/pbm-08`. La implementación se ejecutó en `stop_after_each_phase` con `MAX_PHASES_PER_RUN = 1`. `om_env` resolvió `core` y `core.models_py.specs.generation` desde el checkout validado.

La regresión del [CLI](../tests/test_modelspec_generate_cli.py) usa `two_comp_depot.modelspec` y `simple_tmdd_hybrid.modelspec` de `models/models_py/`. Cada dry run recibe como destino un subdirectorio temporal que aún no existe. Las aserciones verifican el éxito, el tipo y el nombre del modelo, la ausencia del módulo esperado y que el temporal quede vacío. Se conservaron las aserciones de escritura temporal, rechazo de sobreescritura y diagnósticos. El CLI, el parser, el validador, el generador, las declaraciones y los módulos generados de producción conservan la base publicada.

- **CLI.** El primer comando focal devolvió 0. Recogió y ejecutó 10 casos, todos aprobados, incluidos `test_modelspec_generate_linear_dry_run_does_not_write` y `test_modelspec_generate_nonlinear_dry_run_does_not_write`. Los dos temporales de dry run contenían cero archivos y directorios. Log `notes/agent-runs/2026-12-12/pytest_sandbox_tests_test_modelspec_generate_cli.py_112015.log`.
- **Consolidación.** El segundo comando focal devolvió 0. Recogió y ejecutó cuatro casos, todos aprobados. Log `notes/agent-runs/2026-12-12/pytest_sandbox_tests_test_model_spec_consolidation_contract.py_112050.log`.
- **Entorno y alcance.** El intento restringido del CLI se detuvo antes de pytest con `WinError 5` al capturar la configuración nativa de Qt. La escalación gestionada permitió ejecutar los dos comandos y el guard confirmó que esa configuración permaneció intacta. Pytest registró avisos del plugin Dash y de permisos de caché. Los dos comandos focales concluyeron sin skips ni deselecciones. La evidencia cubre el checkout de desarrollo. La integración, los runtimes externos y la calificación del medio requieren sus propias puertas.

La evidencia se reutilizó por identidad del diff validado y de los blobs de pruebas `8a0dd95d3f6e16d92752816f2734329650c87dc6` (CLI) y `8c853e065811e9efe7f5bfc8d0761410f867b7a0` (consolidación). Ambas pruebas de dry run figuran como ejecutadas y aprobadas en el log. La inspección posterior de sus temporales volvió a confirmar cero entradas. `git diff --check` y `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` devolvieron 0. Este cierre acompaña la publicación de PBM-08 en `main`.

Al autorizar PBM-09, el autor aceptó el PASS de la revisión independiente de
PBM-08 sobre la base publicada `02f801428784eab738bcc9295c84dc3e09ccbbbc`.
**PBM-08-R1 · NOT REQUIRED. I01–I07 · COMPLETE / AUTHOR APPROVED / PUBLISHED /
INDEPENDENT REVIEW PASS.**

## PBM-09 · Integración y preparación de entrega

**PASS / COMPLETE / PUBLISHED.** El autor autorizó PBM-09.a–PBM-09.e como etapas
internas de una sola fase y la publicación estable condicionada a las puertas
vigentes. PyxCybSim `1.3.1` cerró el Bloque A sobre la fuente calificada
`c38d5bc725879068e73e218f5bad952be1a312ee`. I21 gobierna la calificación y
custodia del medio. [Acta](validation/pyxcybsim_1_3_1_public_release.md)

### PBM-09.a · Aceptación correctiva integrada

Fijar la base publicada y la revisión que integra PBM-01–PBM-08. Aplicar los comandos focales de esas fases con los wrappers canónicos y añadir controles cruzados según el delta efectivo y los requisitos de release. Registrar el entorno, los imports, la selección efectiva, los logs, los fallos, skips, deselecciones y límites de la evidencia. Una regresión material vuelve a su alcance correctivo antes de la entrega.

- **R197 y R208.** Comparar cantidad, tasa y soporte en la coordenada del modelo. En ambas rutas R208 contrastar canal y trayectoria lineal e híbrida con los oráculos aceptados y verificar fondo y síntesis por separado.
- **R170 y R249/DG03.** Comprobar propagación desde el salto físico con mallas alineada y desalineada. Para la cola integrada, comprobar dominios disjuntos, admisibilidad, M1/M2, finitud, dependientes y preservación de los estimandos de ventana finita.
- **R236, tutorial y ModelSpec.** Verificar orden, identidad, overrides y metadatos de los casos expert, incluida la protección del runner. Ejecutar el tutorial corregido desde una copia aislada con sus controles aceptados. Ejecutar ambos comandos focales de PBM-08, con selección efectiva de los dry runs lineal e híbrido y ausencia de escrituras.

### PBM-09.b · Versión y construcción del candidato

Usar `[project].version` y `tool.my-project.version-date` de `pyproject.toml` para `1.3.1` y la fecha normativa aprobada. Registrar por separado el instante de publicación. Verificar coherencia de paquete, aplicación, instalador, manifiestos y distribución. Construir un candidato nuevo desde la fuente confirmada con los procedimientos Windows existentes. El conjunto conserva D1 ZIP portable, D2 instalador, SOURCE con materiales de cumplimiento y `SHA256SUMS`. Reutilizar dependencias y materiales calificados cuando coincidan su identidad y aplicabilidad. D1 y D2 deben corresponder al nuevo candidato `1.3.1`. Mantener las políticas de licencias, redistribución, firma y runtimes opcionales vigentes, con las decisiones que requieran cambio reservadas al autor. [Guía de candidatos Windows](operations/release_candidate_windows.md#construir-el-candidato)

### PBM-09.c · Calificación del producto

Aplicar la [Puerta F](validation/pyxcybsim_1_3_gate_f.md) y las comprobaciones Windows pertinentes al candidato y al delta. Identificar fuentes, payloads, manifiestos, versiones, intérprete y origen de ejecución instalado. Calificar los D1/D2 nuevos con extracción o instalación, arranque y el escenario de migración o actualización aplicable. Ejecutar pruebas de humo instaladas representativas de los mecanismos científicos y funcionales corregidos. Ejecutar `Sweep_Runners.ipynb` procedente del medio real seleccionado y verificar 18 resultados agrupados exitosos, seis por terapia, e identidad y metadatos de los casos.

Registrar por separado evidencia de fuente de desarrollo, fake-first, runtime real y producto instalado. Reutilizar evidencia anterior por identidad y aplicabilidad demostradas. Conservar las limitaciones vigentes y acotar cada afirmación al medio, plataforma y configuración probados. La migración de OpenModelica, la remediación de runtimes opcionales y las demás intervenciones del Bloque B quedan fuera de esta entrega. [I21 y alcance de calificación](validation/post_book_01/PB01-E-development-roadmap.md#consolidación-y-calificación-condicional)

### PBM-09.d · Publicación estable

Tras superar la integración, la construcción y la calificación, preparar el tag anotado `v1.3.1` sobre el commit exacto calificado. Preparar notas y activos con sus tamaños y SHA-256. Verificar el borrador y sus descargas antes de habilitar la release estable en GitHub. Después, verificar tag, fuente, disponibilidad pública, nombres, tamaños y digests de los activos descargados. Conservar las referencias, objetos de tag y activos históricos de `v1.3.0`. [Procedimiento de publicación y verificación](validation/pyxcybsim_1_3_public_release.md#validación-y-evidencia)

Una vez verificada la publicación, enlazar `v1.3.1` desde el [aviso de 1.3.0](operations/known_issues_1_3_0.md), el README y la documentación de release vigente. Conservar para cada problema su aplicabilidad histórica a `v1.3.0` y la guía de reevaluación selectiva de estudios. Documentar el cambio de compatibilidad semántica DG03 en las notas y el aviso. Las llamadas inadmisibles con `tail=True` lanzan `ValueError`, incluidas las que usan ese valor por defecto y antes podían devolver silenciosamente un resultado finito. `tail=False` conserva el estimando de ventana finita. Las actualizaciones documentales posteriores a la publicación se registran en la base de desarrollo sin mover el tag calificado.

### PBM-09.e · Consolidación y traspaso al Bloque B

Tras verificar la release estable, registrar el Bloque A como completo y cerrar PBM-01–PBM-09 e I01–I07 según las evidencias y revisiones aceptadas. Registrar la revisión de I07 y su resultado antes de declararlo cerrado con revisión independiente. Identificar la release estable y la base de desarrollo publicada. Conservar candidato, manifiestos, recibos de calificación y material de recuperación con la custodia vigente. Dejar `main` y el entorno de desarrollo primario coherentes, verificando versión efectiva del paquete, intérprete y origen de importación.

Preparar un traspaso accionable al Bloque B, Robustez y Consolidación. Mantener I08–I21 e I25 donde correspondan, sus dependencias y puertas en el [programa consolidado POST-BOOK-01](validation/post_book_01/PB01-E-development-roadmap.md#consolidación-y-calificación-condicional). Recomendar I25 como primera intervención para acreditar el guard y el `conftest` canónico antes de toda instrumentación de I08/I09/I16. En el carril OM, la migración a la versión estable adecuada más reciente y su aceptación preceden a la remediación específica. EST-POP, OPT-DYN y las demás líneas estratégicas conservan sus autoridades y autorizaciones de diseño e implementación. El traspaso termina en planificación. La ejecución del Bloque B, el libro y la sincronización editorial requieren autorizaciones propias. [Dependencias aceptadas](validation/post_book_01/intervention-dependencies.tsv) · [Evolución estratégica](validation/post_book_01/PB01-E-development-roadmap.md#evolución-estratégica)

### Cierre PBM-09 · 2026-12-12

**Bloque A completo.** Los wrappers focales de `tools/agent/run_tests.py`
devolvieron 0 en las 11 selecciones, con 785 pases acumulados y ningún fallo ni
skip. El constructor Windows y el de SOURCE devolvieron 0 para el candidato
calificado. La calificación offline de usuario estándar cerró los 34 controles
de D1/D2, incluida la transición por desinstalación e instalación limpia desde
el D2 genuino de 1.3.0. El tutorial del D1 produjo 18 resultados agrupados.
GitHub publicó v1.3.1 el 2026-12-12 a las 15:07:34 UTC. Los cuatro activos se
descargaron y cotejaron en el borrador y después en la release pública.
El tag anotado `cb8ac974b0ff886585f9bb55e3804a329f29fc65` identifica la fuente
calificada. El cierre documental queda en `main` y el acta registra
el entorno, el aviso, los manifiestos y la custodia.
[Acta y comandos](validation/pyxcybsim_1_3_1_public_release.md) · [Release estable](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.1)

## Roadmap execution handoff

La primera intervención recomendada del Bloque B es **I25**, previa a la
instrumentación de I08/I09/I16. Verifica que el fixture canónico aísla las
preferencias de Workbench por proceso y que el wrapper detecta cualquier cambio
en las preferencias compartidas. Requiere autorización propia.
[Programa POST-BOOK-01](validation/post_book_01/PB01-E-development-roadmap.md#consolidación-y-calificación-condicional) · [Dependencias](validation/post_book_01/intervention-dependencies.tsv)

### I25 · Prompt para autorización separada

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente I25 (PB01-I25), control previo de aislamiento de GUI,
desde el main publicado tras PBM-09. El coordinador es
doc/pyxcybsim_next_product_stage_roadmap.md. La autoridad de alcance es
doc/validation/post_book_01/PB01-E-development-roadmap.md, «Consolidación y
calificación condicional», junto con PB01-I25 en candidate-interventions.tsv
y PB01-IDEP13–15 en intervention-dependencies.tsv del mismo expediente.

Leer AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y, al reanudar,
.github/prompts/session-handoff-continue.prompt.md. Comprobar checkout,
intérprete e imports con el wrapper canónico en om_env.

Inspeccionar, como referencias de solo lectura, tests/gui/conftest.py,
tools/agent/_qt_settings.py, tools/agent/run_tests.py,
tests/gui/test_workbench_settings_isolation.py y los controles CV01 y CV15
de doc/validation/post_book_01/PB01-C2-dynamic-reconciliation.md.
Acreditar antes de arrancar una copia instrumental que carga el conftest
canónico, guarda QSettings en un INI privado por proceso y verifica el
estado compartido antes y después de que termine el proceso. Usar fixtures
sintéticos y conservar las aserciones originales.

Validar con
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_settings_isolation.py
Registrar el origen de importación, selección, códigos, logs, pares
before/after y QT_SETTINGS_GUARD. Exigir salida 0, controles pertinentes
ejecutados y QT_SETTINGS_GUARD=UNCHANGED.

Editar únicamente el cierre en este roadmap y el estado de I25 en el
coordinador. Si falta un prerrequisito efectivo, bloquear la instrumentación
y documentar el fallo para autorización aparte. Detenerse tras I25.
I08/I09/I16, cambios de arnés o producción, OpenModelica, libro y evolución
estratégica requieren sus autorizaciones respectivas.
```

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

### PBM-04 · Prompt ejecutado

Autorizado únicamente para el diseño científico, con parada en DG03.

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

### PBM-05 · Prompt para autorización separada

Prompt ejecutado bajo la autorización exclusiva de PBM-05.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-05 de doc/pyxcybsim_corrective_maintenance_roadmap.md
tras autorización expresa de implementación. Aplicar el contrato aprobado
de PBM-04 y DG03 con Estrategia B, incluida la ampliación acotada a M1/M2.
Aplicar AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
.github/prompts/flow-metrics-lti.prompt.md. Verificar checkout, base aprobada
y procedencia de imports de core y core.metrics.moments en om_env.

Aplicar los criterios y comandos focales de PBM-05. Usar la misma política
de admisibilidad, sufijo contiguo, frontera y anclaje en cada API de cola
integrada. Mantener el inicio real, usar un solo ajuste para los momentos
y sus diagnósticos y tratar la sensibilidad conforme al contrato. Editar
core/metrics/moments.py, las regresiones necesarias de los tests identificados
en PBM-05 y el cierre en este roadmap. Consultar en solo lectura el adaptador
de métricas declarativas, sus declaraciones, CDEC-01, DG03, CV08 y los
contratos M0–M4. Preservar las rutas finitas, estructurales, matriciales y de
acumulación observada, las firmas y los diagnósticos aprobados, y el ajuste
semi-NCA de VCLz_moments. Mantener las capacidades diferidas, publicación y
aviso de problemas conocidos bajo sus autorizaciones propias.
Registrar alcance, oráculos, nodos ejecutados, resultados y logs. Detenerse
para revisión del autor.
```

### PBM-06 · Prompt para autorización separada

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-06 de doc/pyxcybsim_corrective_maintenance_roadmap.md
cuando el autor autorice expresamente esa fase. Aplicar AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
.github/prompts/flow-study.prompt.md. Verificar checkout, base aprobada e
imports desde el entorno canónico.

Aplicar el alcance, el oráculo CV07 y la validación focal de PBM-06. Editar
core/scenarios/study_compile.py, tests/test_sweeps_runners_validation.py y el
cierre en este roadmap. Consultar study_api.py, sweeps.py y runners.py, con
la excepción acotada para el protocolo prevista en PBM-06. Preservar el
orden, la identidad y los metadatos de casos y el rechazo de overrides
inválidos. Registrar la evidencia y detenerse para revisión del autor.
```

### PBM-07 · Prompt para autorización separada

Registro histórico del prompt de implementación. La decisión posterior del autor sobre `DiseaseGrade` y la publicación consta en el [cierre PBM-07](#cierre-pbm-07--2026-12-11).

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-07 de doc/pyxcybsim_corrective_maintenance_roadmap.md
cuando el autor autorice expresamente esa fase. Aplicar AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
.github/prompts/notebook-edit.prompt.md. Verificar checkout, base e imports
desde om_env.

Editar las celdas pertinentes de experiments/tutorial/Sweep_Runners.ipynb y
el cierre de PBM-07 en este roadmap. Consultar SequenceNode en
core/scenarios/sweeps.py, core/scenarios/runners.py, S01 (PB01-E2-0163) y la
adaptación del libro indicada en PBM-07 como referencias de solo lectura.
Conservar la estructura del cuaderno y llevar la identidad de sujeto, la
terapia y el contexto de administración en metadatos. Usar en overrides
sólo parámetros declarados por el modelo.

Aplicar los comandos canónicos de inspección y ejecución de la sección
PBM-07 sobre la fuente y la copia aislada indicadas. Verificar kernel, rutas,
18 resultados agrupados, seis por terapia high/low/mid, y la asociación de
identidades y metadatos. Registrar comandos, resultados y logs. Detenerse
para revisión del autor. La calificación del medio, la publicación y las
fases posteriores requieren autorización propia.
```

### PBM-08 · Prompt para autorización separada

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-08 de doc/pyxcybsim_corrective_maintenance_roadmap.md
cuando el autor autorice expresamente esa fase. Aplicar AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Verificar checkout,
base aprobada e imports desde om_env.

Editar tests/test_modelspec_generate_cli.py y el cierre en este roadmap.
Consultar CV13 y F0060/F0061, scripts/modelspec_generate.py, las dos fuentes
.modelspec y el control de consolidación indicados en PBM-08 como referencias
de solo lectura. Actualizar los dos dry runs obsoletos a las rutas vigentes.
Preservar las aserciones y los contratos de generación, diagnóstico, rechazo
de sobreescritura y escritura temporal. Mantener el CLI, las declaraciones y
los módulos generados de producción fuera del cambio.

Ejecutar los dos comandos focales especificados en PBM-08. Confirmar que
ambos dry runs se seleccionan, pasan y no generan archivos. Registrar
selección, resultados y logs. Detenerse para revisión del autor. La
publicación, la calificación del medio y PBM-09 requieren autorización propia.
```

### PBM-09 · Prompt para autorización separada

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecutar únicamente PBM-09 de doc/pyxcybsim_corrective_maintenance_roadmap.md
cuando el autor autorice expresamente su ejecución, incluida la publicación
estable condicionada de PyxCybSim 1.3.1. PBM-09.a–PBM-09.e son pasos de
esa única fase. Aplicar AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Leer el coordinador
POST-BOOK-01, la guía Windows de candidatos, Puerta F, el acta de publicación
de 1.3.0 y el programa consolidado PB01.E enlazados en la fase. Verificar
base publicada, alcance, entorno, imports y custodia antes de intervenir.

a. Validar juntos PBM-01–PBM-08 con los comandos canónicos focales de sus
   secciones, los oráculos de R197, ambas rutas R208, R170 y R249/DG03, y
   los controles de R236, tutorial y ModelSpec. Ampliar según el delta.
   Registrar selección, resultados, logs, limitaciones, skips y fallos.
   Devolver una regresión material a su alcance correctivo.
b. Aplicar versión 1.3.1 y fecha real aprobada mediante pyproject.toml
   y sus derivados canónicos. Construir un candidato nuevo con el flujo
   Windows vigente. Verificar identidad y consistencia del paquete, aplicación,
   D1, D2, SOURCE, cumplimiento y SHA256SUMS. Justificar por identidad toda
   reutilización y aplicar las políticas vigentes de redistribución y firma.
c. Calificar los medios D1 y D2 del candidato. Verificar correspondencia
   fuente–payload, manifiestos, intérprete, origen, instalación o extracción,
   arranque y actualización aplicable. Ejecutar el tutorial del medio real
   con 18 resultados agrupados exitosos y los smokes correctivos instalados.
   Separar evidencia de desarrollo, fake-first, runtime real y producto.
d. Con las puertas satisfechas, crear el tag anotado v1.3.1 sobre la fuente
   calificada y verificar borrador, notas, activos y sumas antes de publicar.
   Verificar tag, publicación estable y descargas públicas resultantes.
   Preservar el tag y la release v1.3.0. Tras verificar 1.3.1, actualizar
   doc/operations/known_issues_1_3_0.md, README y documentación de release.
   Mantener aplicabilidad histórica y reevaluación selectiva. Documentar
   el ValueError de las llamadas inadmisibles con tail=True, incluido el
   valor por defecto, según DG03.
e. Cerrar Bloque A con los estados sustentados de PBM-01–PBM-09 e I01–I07,
   release, base publicada, custodia, versión e imports del entorno primario.
   Preparar el traspaso de Bloque B bajo PB01.E, con primera intervención,
   dependencias, puertas y referencias. Preservar I08–I21 e I25 según alcance,
   la migración estable previa a remediación OM y las autoridades estratégicas.

El alcance editable comprende la versión y sus derivados por sus generadores,
los materiales de release, el aviso, el README y los cierres de ambos roadmaps
según estas etapas. Conservar contratos científicos, registros históricos,
medios publicados y tags previos. Usar los logs y recibos existentes. Detenerse
si falta una puerta de release o decisión del autor. Excluir cambios de código
correctivo fuera de su fase dueña, promesas nuevas de soporte, migración OM,
remediación opcional, ejecución de Bloque B y trabajo editorial. Detenerse
después de verificar la release y registrar el cierre y el traspaso.
```
