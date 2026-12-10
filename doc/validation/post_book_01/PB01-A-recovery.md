# PB01.A — Recuperación de hallazgos y evidencias

El autor autorizó esta fase el 10 de diciembre de 2026 tras publicar las dos ediciones de PyxCybSim Book Version 1. **POST-BOOK-01 está en curso. PB01.A queda documentada para revisión del autor, con cobertura parcial de recibos operativos históricos.** La investigación trabaja sobre fuentes fijadas, conserva el último dictamen de cada campaña y deja el estado de implementación actual pendiente de reconciliación. [Cierre editorial de Version 1](https://github.com/mpradovelasco/simulation_books/blob/1ca06821c06279d54e9c2f0ae6a8f438dffe11b3/pyxcybsim/editorial/phase12/README.md) · [Brechas de recuperación](recovery-gaps.md)

## Identidades de partida

| Autoridad | Identidad cotejada |
| --- | --- |
| PyxCybSim `main` local y remoto | `ff2e6ba57e118aa88569413b5c2e9f0a0cc85673` |
| PyxCybSim 1.3.0, referencia científica y de producto | `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`, árbol `600606c6818640edab8666c7b32a86cb5e506ba2`, fecha normativa 2026-12-01 |
| Objeto anotado `v1.3.0` | `6d2eccfd4623336b403bff5791c30c12b35fdcb2`, con destino exacto a la referencia científica |
| `simulation_books/main` físico y remoto | `1ca06821c06279d54e9c2f0ae6a8f438dffe11b3` |
| CybSim `workingMPV`, físico y remoto | `9b579ecaf7c901230f01ef1292d2bc37c36c9628` |
| Candidato documental | `codex/post-book-01`, worktree aislado a partir del `main` cotejado |

`git fetch` actualizó las referencias de PyxCybSim. Para el libro y CybSim se usaron `git fetch --dry-run --no-write-fetch-head --no-tags` y `git ls-remote`. El cotejo inicial vio ambos árboles físicos limpios. La comprobación de PyxCybSim incluyó las ramas remotas `agents-promptfile-task-execution-moments` en `bfd48ba8d007091e32007c032787c72f18e99904`, `codex/l7-installed-product` en `450725eabded9506ef96955c6386563901ec89ff` y el worktree histórico `notes/P11/capture-22829f0` en `22829f07df99ccfe8f2094874f306d8d59498332`. La configuración de Git observada activa `core.autocrlf` y `core.longpaths`. Los cotejos de contenido del libro comparan el blob Git exacto y admiten la conversión CRLF de la copia física. [Asiento de arranque](../../pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation)

Entre la release y el arranque hay 69 commits, entre ellos los cierres de F y G2, limpieza de disco, reorganización RDR, retiro de Aider, documentación y sucesivos cierres bilingües. El delta de árboles carece de cambios en `core`, `models`, `tests`, `gui`, `packaging`, `experiments`, `pyproject.toml` y `tools/agent`. La rama candidata parte de la autoridad documental publicada. Las reproducciones conservan la revisión original, el intérprete y el medio de sus recibos. [Comparación v1.3.0–arranque](https://github.com/mpradovelasco/PyxCybSim/compare/ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe...ff2e6ba57e118aa88569413b5c2e9f0a0cc85673)

Los PDF físicos aceptados coinciden por longitud, SHA-256 y blob Git con el manifiesto de Version 1. EN tiene 421 páginas, 7.390.552 B y SHA-256 `9faab6021f319b9e980a8b6c084beaa29bebed114304c36cf9bc8f3db5cd96a6`. ES tiene 443 páginas, 7.530.454 B y SHA-256 `c98243a0a446a19cea16bbd37071caa04e64b2b413015ddd1cba742b45c7cdd6`. La referencia científica de los dos libros sigue siendo 1.3.0. [Manifiesto de release del libro](https://github.com/mpradovelasco/simulation_books/blob/1ca06821c06279d54e9c2f0ae6a8f438dffe11b3/pyxcybsim/editorial/phase12/manifiesto-release.json)

## Alcance e inventarios

Auditoría de documentación y verificación de software. La unidad de recuperación es una observación reproducida, una limitación, una prueba fallida, una decisión o un compromiso histórico con fuente identificada. Se cotejaron el registro R01–R321, las resoluciones, la reconciliación bilingüe, el inventario de 419 bloques, las matrices 34–42, el examen v45 y las continuaciones con evidencia técnica. Se cribaron los restantes cortes publicados v2–v33 y se contrastaron resultados seleccionados con ZIP, fixtures y trazas. Los dictámenes D/E/F/G1/G1-R/G1-R2/G2, RC13 y B1 fijan las identidades de producto. Los roadmaps y cierres previos se leyeron con atención a la cronología de sus decisiones. [178 fuentes](source-register.tsv) · [80 registros de evidencia](evidence-register.tsv)

| Disposición histórica para recuento | Registros |
| --- | ---: |
| defecto histórico | 7 |
| fallo de prueba | 10 |
| limitación | 22 |
| brecha | 20 |
| compromiso diferido | 13 |
| mejora | 9 |
| observación | 8 |
| entorno | 2 |
| propuesta | 2 |
| resuelto | 14 |
| retirado | 2 |
| Total | 109 |

Los siete registros de defecto histórico representan seis incidentes abiertos en el expediente del libro. R208 tiene dos reproducciones distinguibles y R40/R202 identifica un único incidente del tutorial. Se recuperaron 64 registros de limitaciones, brechas, mejoras y compromisos diferidos. Los diez fallos Qt se cuentan por node ID. La columna `recuento` conserva un grupo operativo por fila para reproducir estas cifras y las columnas de clasificación y disposición retienen el lenguaje histórico. Los 14 cierres incluyen correcciones y campañas verificadas documentalmente, sin mezclarlas con los fallos pendientes. [Inventario maestro](findings-recovery.tsv)

La cobertura comprende las 16 áreas pedidas. El **corpus identificado** lo fijan las fuentes versionadas de ambos repositorios, las cinco identidades de mantenimiento, los manifiestos y los recibos selectivos registrados. **10 — COMPLETE FOR IDENTIFIED SOURCE CORPUS** identifica la recuperación de esos documentos y observaciones. **6 — PARTIAL — SPECIFIC SOURCES PENDING** identifica ámbitos con recibos finos o controles específicos ausentes. Los recuentos se agrupan por área primaria y cada fila del inventario conserva sus relaciones con las otras áreas. [Matriz de cobertura](coverage-matrix.tsv) · [Brechas y consecuencias](recovery-gaps.md)

## Hallazgos del libro

| Hallazgo recuperado | Resultado histórico |
| --- | --- |
| R170 · PB01-F0001 | El tramo tras el salto en el día 5 empezó a 5,01 días usando el estado del evento. Depósito observado 49,102317650854914 mg frente a 48,95033615 mg analíticos. Incluir el tiempo exacto en la malla recuperó el valor esperado. |
| R197 · PB01-F0002 | El pulso de 60 mg en 6 min integró 3600 mg con modelo en h. El caso equivalente de 0,1 h integró 60 mg. La prueba de conservación dio 1. |
| R208 · PB01-F0003–F0004 | En lineal, la perfusión prevista a 24 h elevó el resultado central a 336,75877340 frente a 210,74888207 mg a 1 h. En híbrido, la restante prevista a 120 h dio 368,41910524429346 nmol en depósito a 0,3334105116925214 h. Se recuperaron áreas, canales directos y control no lineal. |
| R236 · PB01-F0005 | `expert` con `GridNode` válido falla al compilar `StudyPlan` con el `TypeError` de `runtime_checkable`. `SweepPlan` directo conserva seis casos y el control que espera el fallo termina con 0. |
| R249 · PB01-F0006 | La muestra final nula produce AUC observada 4,72635471818652 y 5,030405031312609 con cola desde 14 h. El último trapecio se cuenta en el intervalo que también cubre la cola. Las interfaces MRT/Rbar de dosis única rechazan ese final. |
| R40/R202 · PB01-F0007 | El tutorial distribuido pasa `subject_id` al modelo estricto y falla en la celda de índice 19. La adaptación ejecuta 22 celdas y acredita 18 resultados agrupados. |
| Qt v14 · PB01-F0031–F0040 | 173 aprobadas, diez fallidas y tres avisos en Qt offscreen con Fusion y escala 1. Las tres medidas de adjuntos son de altura. Las trazas preservan las diez aserciones y no aíslan una causa común. |
| Excel portátil · PB01-F0023–F0024 | El intérprete D1R carecía de openpyxl, el CSV pasó y `om_env` escribió y releyó XLSX. Workbench dejó JSON como salida efectiva con advertencia. El inventario D1 RC5 contiene stubs y no el módulo ejecutable. El cotejo de D2 es de identidad y paridad de árboles, con prueba XLSX específica pendiente. |

Se recuperaron también R171, R173, R219–R225, R262, R268, R275, R278, R289, R299, R303, R05 y R306. En particular, el inventario conserva positividad dependiente de tolerancia, equilibrio basal frente a comparación de dosis, origen de dosis, expansión de II/ADDL, mezcla de escalas, claves de intervalo, resultado externo sintético, inicialización, disponibilidad de runtime, permiso efectivo y transmisión. La lectura añadió los oráculos R320/R321, R192, R206, R55 y R61, el contraste Qt de permisos v13, los recorridos R incrustado/v9 y las fronteras de exportación de v11. [Evidencia detallada de ciencia, Qt y Excel](phase11-details.md) · [Inventario maestro](findings-recovery.tsv)

## Calificación de producto y cronología

| Expediente | Fuente o disposición verificada |
| --- | --- |
| D | Ejecuciones en `1c795300278f0a3d17ba6d43d33e163d08d13ada`. D-FIX-01 `6d56db95414571b9cd446523add21b45596afac2` corrigió la pérdida de Monitor 5→0 y acreditó retención 5→5. Aprobación `32386c23f97b7ef6996eebe0d67fa16cbf1dcd0b`. |
| E | `2a168b0fb32507cf9fb0b5577f0e19f314e4a8fc` fijó identidad y metadatos. Cierre `bdf415c69ff8a80f83cf89f6a9c8ee7a10700c2e`. |
| F, F-OM-01 y F-LIVE-RC5 | RC4 `396daec484b5e63a471988bad3eeb2a238d9a509`, RC5 `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. F-OM-01 se aceptó desde `078002fbaf6c101228f40ce801ce7f516f33ab3c`. Offline `d6264528f5e4859e6230f100cb934ff852d23ae9`, Live `885eaf5a536dea21cf904ab9f114e864c4d0a36a`, aceptación `59b5812f78818c62eb8aa1d0a8e5b8db5b2de75a`. |
| G1, G1-R y G1-R2 | Bloqueo inicial `3d11e72501637aac65e6eabfdcf401feaad1efd9`, resolución focal `e98aca37dc3212dc463ab44e081252faf61013da` y dictamen listo `351191e0b68d185827d64d25df22a191f42a0e58`. |
| G2 | `4407f6b82cc75ca43532a8bfaaa5b90b9a0466fb`, publicación estable `466509862`. Las notas inglesas se cotejaron en el asiento posterior. |
| RC13 y B1 | RC13 parte de `93844432e9078e17aaa2bb70a98f3624b77301e0`, y la release histórica `453885660` conserva adjuntos exactos. B1 fue aceptada en `b39179c87acc8d0cc31eb432052de933961b570c`. |

| Medio publicado | GitHub ID | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| D1 portátil Windows x64 | 822851669 | 203728934 | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` |
| D2 instalador Windows x64 | 822853639 | 143700065 | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` |
| SOURCE público | 822855496 | 1751358896 | `318365a78364e688a132c594d0d43acc3ea9039d8efa2dce786dbaa0b83134e7` |
| `SHA256SUMS.txt` | 822870705 | 296 | `d52e9126c5d57132dcb25b762ba3ee50da1950ff4c5f35d4a6820ae62bae9e5d` |

F acreditó ejecución externa secuencial real en D1/D2 con fixtures FMI 2.0 y W7, además de los controles fake-first separados. Dejó documentadas sensibilidad a profundidad de OpenModelica, calificación paralela pendiente, compatibilidad del FMU y observabilidad de diagnósticos. B1 acreditó control de identidad y recuperación en NTFS fijo local dentro de las condiciones de propiedad y archivo regular. La ventana entre renombres, la durabilidad ante pérdida de alimentación y la reversión sin atribución mantienen sus límites históricos. F-LIVE-RC5 certificó un turno autenticado Codex-managed en el D2 exacto y dejó sin observación directa el modelo efectivo y con Undo deshabilitado. Los fixtures SIWC, ensayos autenticados históricos y comprobaciones de proveedores LLM se atribuyen a sus artefactos. El instalador sin firma es una decisión expresa del autor. La migración admitida desde RC13 es limpia con preservación verificada, y el expediente de empaquetado acredita identidad de los medios con la procedencia original. [Puerta F](https://github.com/mpradovelasco/PyxCybSim/blob/ff2e6ba57e118aa88569413b5c2e9f0a0cc85673/doc/validation/pyxcybsim_1_3_gate_f.md) · [Acta de publicación y medios](https://github.com/mpradovelasco/PyxCybSim/blob/ff2e6ba57e118aa88569413b5c2e9f0a0cc85673/doc/validation/pyxcybsim_1_3_public_release.md)

La consolidación inicial conservó un worktree de integración por su evidencia residual. La limpieza posterior lo desregistró, borró la rama integrada y documentó un bloqueo Windows sobre la carpeta vacía. El directorio existe y Git ya no lo registra. El archivo RC5 tuvo verificación histórica de 230 archivos y 4.028.201.692 B con manifiesto `4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4`. Su ubicación adyacente y los recibos finos de varios gates permanecen sin localizar. [Consolidación](../../operations/pyxcybsim_1_3_consolidation.md) · [Limpieza post-1.3](../../operations/pyxcybsim_post_1_3_disk_cleanup.md) · [Brechas](recovery-gaps.md)

## Autoridades anteriores y relaciones

El expediente incorpora los límites de `.modelspec`, la brecha histórica de rutas de sus tests, IOV por ocasión, expresiones seguras y dependencias de `.experimentspec`, cierres M0–M4 con D1–D7 diferidos, diagnóstico de OpenModelica, timeout y población externa, PKNCA/Nonmem, roadmap del Workbench, propuestas post-V1 de base de datos, límites de asistencia y Track K de CybSim. Conserva la retirada de RDX3, el cierre UX original y los tres asuntos documentales de G1 resueltos en G1-R2/G2. [Registro de fuentes](source-register.tsv) · [Inventario](findings-recovery.tsv)

Los commits `d510234306b01b0c932ee7a2af1a64d3b31b53ae` (dt LTI), `55274ecb26fd014d613247626991a2a9f339ac55` (malla lineal/split) y `309f41b99ac6d4cd17bf9a1785ddfd37bed4838b` (referencia Direct OM) están en la historia de la release. En CybSim se cotejaron `3e67bbb3e67e18481764071c54ce62681668c39b` (arrays de registros) y `9b579ecaf7c901230f01ef1292d2bc37c36c9628` (MW y volumen específico). Los casos R170, aviso de inicialización y selector externo mantienen sus propias evidencias. [PB01-F0091–F0095 en el inventario](findings-recovery.tsv)

| Relación provisional | Alcance del cruce |
| --- | --- |
| R170 ↔ malla decimal y dt LTI | Antecedentes cerrados. Coincidencia de nudos y propagación posterior al evento conservan oráculos separados. |
| R197 ↔ R208 | Pueden compartir infraestructura de entradas. El fallo de área por duración mixta, el onset y el fondo de canal conservan observaciones distintas. |
| R208 lineal ↔ híbrido | Mismo ID original, dos reproducciones y horarios distintos. La sonda no lineal es un control de otro recorrido. |
| R303 ↔ D-FIX-01 | Retener el resultado válido es el contrato restaurado. La visibilidad de procedencia y el límite de vista son observaciones aparte. |
| Paralelismo D/F ↔ deuda vNext | Posible duplicado de necesidad de calificación. Se preservan el diseño y los dos fallos de runtime por separado. |
| R249 ↔ M0–M4 | Área, ajuste terminal y estimadores de MRT/acumulación retienen sus definiciones específicas y los diferimientos del autor. |

## Integridad y traspaso

El ZIP publicado mide 1.087.105 B y su SHA-256 es `b417608db5b130672fd6087f704d291146f36b5c5e6f763d66971514dd11dc4f`. Los 50 nombres, tamaños y SHA-256 coinciden con el manifiesto y cada CRC coincide con el original del contenedor. Los 24 miembros de `libro/` coinciden byte a byte con los blobs del libro publicado y con las copias físicas tras normalizar CRLF cuando corresponde. El verificador documental coteja además enlaces fijados, IDs obligatorios, las diez identidades Qt, filas exigidas, asociaciones, recuentos, copias de PDF, muestra selectiva de D1R y alcance del diff. Las ejecuciones científicas, de escritorio, de notebooks, de empaquetado y de proveedor citadas son históricas. [Manifiesto publicado](../book_phase11_software_evidence.json) · [Verificador](../../../tools/agent/check_post_book_01_recovery.py)

| Validación de PB01.A | Resultado | Recibo en `notes/agent-runs/2026-12-10/` del candidato |
| --- | --- | --- |
| `check_post_book_01_recovery.py` bajo `run_monitored.py` y `om_env` | 0. Integridad, 46 localizadores de miembros, 24 documentos, dos PDF, registro y alcance. Controles de D1R, identidad por medio y SOURCE retenido. | `pb01a-recovery-validation_182958.log` |
| `check_notes_lifecycle.py` bajo `run_monitored.py` y `om_env` | 0. `PASS: notes lifecycle policy satisfied`. | `pb01a-notes-lifecycle_182932.log` |
| `git diff --check` | 0 en el diff de trabajo. | Salida vacía de Git. |

El primer verificador integral devolvió 1 al exigir un enlace Git para el archivo local RC5 (`pb01a-recovery-validation_182917.log`). La corrección reconoce su tipo de autoridad y deja explícita su ausencia en el registro. Los controles de ambas ejecuciones usaron archivos guardados y la biblioteca estándar, sin instalar el checkout ni cambiar el binding de `om_env`.

**PB01.B — pendiente de autorización.** El punto de entrada es el [inventario maestro](findings-recovery.tsv), con el [registro de evidencias](evidence-register.tsv) y las [brechas](recovery-gaps.md). La clasificación deberá mantener la condición observada, el alcance científico y la modalidad, y decidir qué preguntas de causalidad o de contrato quedan abiertas. R170/R197/R208/R236/R249, Qt y Excel tienen controles o expedientes distintos.

**PB01.C — pendiente de autorización.** Fijar primero fuente, pruebas y artefactos objetivo. Comparar por ID las autoridades de cada ruta, comprobar disposiciones contradictorias, deduplicar tras la evidencia y conservar por separado las correcciones ya validadas. Las brechas señalan qué recibo original o control focal se necesitaría para resolver cada ambigüedad.

**PB01.D y PB01.E — pendientes de autorización.** Tras clasificación y reconciliación, valorar impacto científico, reproducibilidad, operación y dependencias. El plan de mantenimiento y sus criterios de regresión corresponden a PB01.E. El [coordinador](../../pyxcybsim_next_product_stage_roadmap.md#post-book-01--software-roadmap-consolidation-and-technical-debt-reconciliation) registra el límite de esta entrega y las dependencias entre fases.
