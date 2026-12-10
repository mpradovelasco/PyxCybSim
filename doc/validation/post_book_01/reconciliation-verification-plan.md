# PB01.C · Propuesta consolidada de verificación y decisiones

**Propuesta para una sola decisión del autor.** Las comprobaciones de esta página requieren autorización posterior. La fase C entregada comprende nivel 1 estático y documental. Las 15 propuestas y 37 IDs vinculados conservan oráculos independientes. Las filas contienen pregunta, insuficiencia actual, fixture, referencia, medio, criterio, oráculo/tolerancia, comando, aislamiento, recibo, recursos y efecto sobre la reconciliación. [Plan tabulado](reconciliation-verification-plan.tsv) · [Registro de reconciliación](findings-reconciliation.tsv)

## Decisiones de contrato

| ID | Hallazgo | Pregunta y consecuencia |
| --- | --- | --- |
| CDEC-01 | F0006 R249 | ¿Se debe conservar el resultado numérico legacy por compatibilidad y acotar esta diferencia en su contrato, o se autoriza preparar una futura intervención que cambie el dominio de la cola en las interfaces legacy identificadas? La decisión debe especificar qué estimadores entran en ese alcance. El rechazo estricto M1/M2, la evidencia disjunta y la identidad de métricas estructurales quedan verificados. Es esencial antes de priorizar un cambio en el contrato de compatibilidad. Un nuevo cálculo en V08 puede contrastar ramas, con la política de muestras terminales aún bajo autoridad del autor. |
| CDEC-02 | F0008 R171 | ¿La positividad de la cola es un requisito del ejemplo para tolerancias publicadas, o se declara el rango de escalas bajo el cual se evalúa el error? La decisión es deseable antes de modificar el ejemplo. V04 separa la falta de propagación R170 de la escala de la cola R171. |
| CDEC-03 | F0016 R224 | ¿Las interfaces afectadas deben homogeneizar la escala observación/dosis, declarar un aviso, rechazar la combinación cuando no se puede comparar o conservar la regla vigente documentada? ¿Cómo se declara la retención del valor extremo fuera del horizonte? V09 cotejaría el contrato elegido con identidades y unidades preservadas. Es deseable antes de proponer un cambio a la política de exportación. |

La comparación Qt V01 hace falta para atribuir un defecto de producto a los nodos caracterizados fuera de pantalla. Una valoración posterior de la brecha de calificación puede reconocer la incertidumbre sin reclamar ese resultado. Los usos de Excel de D2, proveeduría externa, contención, migración y garantías de plataforma se valoran con los alcances explícitos de cada medio. El gate de R249 condiciona la definición de una corrección legacy, cuya identificación estática ya consta.

## Propuestas

| Propuesta | Comprobación | Hallazgos | Condición |
| --- | --- | ---: | --- |
| PB01-CV01 | Qt pareado, diez node IDs | 11 | ESENCIAL_PARA_ATRIBUCION, DESEABLE_PARA_D |
| PB01-CV02 | Excel de medio exacto D2 | 2 | DESEABLE |
| PB01-CV03 | Monitor y preview/export | 2 | DESEABLE |
| PB01-CV04 | Propagación no lineal y tolerancia de cola | 2 | DIFERIBLE |
| PB01-CV05 | Duración y cantidad de bolo aproximado | 1 | DIFERIBLE |
| PB01-CV06 | R208 lineal e híbrido, dos oráculos | 2 | DIFERIBLE |
| PB01-CV07 | StudyPlan con expert | 1 | DIFERIBLE |
| PB01-CV08 | Ventanas de momentos mientras se conserva compatibilidad | 1 | DESEABLE_TRAS_DECISION |
| PB01-CV09 | Tablas con escala temporal y anotaciones | 2 | DESEABLE_TRAS_DECISION |
| PB01-CV10 | PKNCA opcional y perfusiones con tasa | 4 | DIFERIBLE |
| PB01-CV11 | OpenModelica secuencial, profundidad e inicialización | 3 | DIFERIBLE |
| PB01-CV12 | Direct OM paralelo y cancelación | 3 | DIFERIBLE |
| PB01-CV13 | Regresión persistida de ModelSpec CLI | 1 | DIFERIBLE |
| PB01-CV14 | Población externa con backend real | 1 | DIFERIBLE |
| PB01-CV15 | Lector de pantalla externo | 1 | DIFERIBLE |

V01–V03 ofrecen comprobaciones acotadas de los resultados aún abiertos de Qt, Excel D2 y señalización del Monitor. V04–V07 son oráculos de precisión o regresión que pueden reutilizarse cuando se autorice el trabajo correspondiente. V08 y V09 sirven para contrastar interfaces si se necesita evidencia tras la decisión de contrato. V10–V15 amplían calificación sólo en una condición identificada. La columna `necesidad` permite distinguir qué ausencia impide adjudicar un efecto específico, qué prueba mejoraría una conclusión ya disponible y qué comprobación puede diferirse a la campaña que necesite esa calificación.

## Condiciones de ejecución propuesta

- Los comandos con `→` son pasos sucesivos. Correr el siguiente sólo si el paso anterior acredita el entorno solicitado. Los marcadores de intérprete, paths o variantes se sustituyen por identidades congeladas en la autorización. Las nuevas sondas de ejemplo bajo `notes/agent-runs/PB01-C-level2/` son rutas propuestas para fixtures temporales y aún no están creadas. Los tests citados de PyxCybSim son versionados.
- Usar el checkout fijado y verificar import origin respecto de su fuente sin reinstalar el editable principal. Se puede usar el checkout principal a la identidad PYX si conserva el binding autorizado. Cada sonda puede escribir sólo su workspace temporal y los recibos. Para D2 se exige una instancia exacta disponible, conservando el instalador y su árbol de referencia. Se suspenden los checks dependientes si faltan su medio, paquete, backend o escritorio. Ese resultado es ausencia de calificación.
- `run_monitored.py` requiere `--` antes del comando hijo, revisión `--review-after 300` y límite total de pared por `--hard-timeout`. La revisión no termina el proceso. Los códigos 124/125 distinguen tiempo global e inactividad si se activa esa opción. `run_tests.py` usa `--timeout` para el subproceso y su preflight canónico según alcance. `--paths` sólo admite rutas de ficheros, y los node IDs exactos de Qt se pasarán en el remanente que sigue a `--`. La fixture de Qt actual fija offscreen internamente. Se preservarán las aserciones y se preparará una copia instrumental temporal para el par visible con el selector de plataforma explícito, sin editar tests versionados. Los diez node IDs y sus aserciones están en el [detalle histórico](phase11-details.md#lote-qt-v14--pb01-f0031pb01-f0040).
- Un recibo registra comando, revisión, medio, unidades, backend, escenario, oráculo, salidas, códigos y límites. Las sondas preservan producción, declaraciones, pruebas versionadas, cuadernos aceptados, medios y el `om_env` primario. Las condiciones externas de R y OM se comprueban con preflight sólo tras autorización. Los controles de asistencia y lector de pantalla son con datos sintéticos y proveedor falso.

El catálogo de RC5 y las brechas de custodia siguen como referencias de las pruebas, sin repetir una campaña general de recuperación. Para F0105 la primera evidencia necesaria es documental, la tabla histórica por clave y sus dos referencias certificadas. Un build completo repetido D1/D2 (F0055) sólo se justificaría para reclamar determinismo binario total y con un mandato de distribución propio. Los cruces autenticados y el modelo efectivo (F0049–F0053, F0084 y F0107) requieren evidencia o una autoridad de calificación independiente. El lote propuesto excluye autenticación, tráfico real LLM, costes externos, instalación y ampliación de permisos.

## Handoff para autorización posterior

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

PB01.C, propuesta condicionada de nivel 2. Usar el coordinador
doc/pyxcybsim_next_product_stage_roadmap.md, sección POST-BOOK-01, y
doc/validation/post_book_01/reconciliation-verification-plan.tsv.

Registrar la decisión explícita de CDEC-01 y los IDs PB01-CV aprobados.
Registrar también las decisiones de contrato adicionales que correspondan
a las comprobaciones seleccionadas. Ejecutar sólo esos IDs, con las
autoridades y condiciones de cada fila, desde el candidato C aceptado y
los entornos aislados especificados. Detener un caso si falta una
precondición del medio o cambia el comportamiento que se pretende medir.
Conservar los registros A/B, la conciliación estática C y los archivos
originales. Guardar evidencia separada con revisión, comandos, códigos,
entorno, tiempos, oráculos y conclusión por ID. No modificar API, tests
versionados, proveedores, instalaciones ni fuentes de producto. No
ejecutar PB01.D o PB01.E. Volver a evaluar el gate de C y detenerse para
revisión del autor.
```
