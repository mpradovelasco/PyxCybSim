# Workbench 1.3.0 · B1 · Integridad de Source

Fecha de trabajo 30-11-2026. Rama `codex/authenticated-product-integration`.
Baseline `bddf4ad8f073c8df2561287293f7c78c9b2f0dc8`.
Versión efectiva 1.2.0 y objetivo 1.3.0. Ejecución de una sola fase.
**B1 · AUTHOR APPROVED · 30-11-2026.**

## Decisión y alcance

**Puerta A · AUTHOR APPROVED.** El autor aprobó el diagnóstico, la evidencia y
la clasificación de Source como bloqueante. Los recibos originales bajo
`notes/agent-runs/2026-11-30/gate-a-defect-triage/` se conservan. La revisión
independiente de B1 cotejó los once casos del oráculo original y el alcance de
las fuentes comparadas. Véanse el [roadmap de cierre](../design/assistant_agentic_roadmap_p0.md#secuencia-mínima-de-puertas)
y los cierres de [UX integrada](workbench_ux_1_3_integrated.md) y
[lote 4](workbench_ux_1_3_lot4_layout_workflows.md).

El autor aceptó el PASS técnico, la revisión independiente favorable y
la validación del commit `b39179c87acc8d0cc31eb432052de933961b570c`.
Queda formalmente cerrado el bloqueante de integridad de Source de la
Puerta A para archivos ordinarios en NTFS fijo local de Windows. La
aceptación comprende control de contenido e identidad, protección frente
a escrituras concurrentes, publicación exclusiva y recuperación,
conservación de bytes ajenos y borradores, resolución explícita de
conflictos, Review y Undo, protección de generados e instalados y
tratamiento de UTF-8 inválido. Se mantienen los límites de recuperación y
durabilidad descritos en este informe.

B1 modifica el guardado de texto en Source y la sincronización de vistas
tras Apply, Review y Undo. Conserva el guardado propio de notebooks y los
contratos de unidades, tiempo, observables, parser, IR, lowering, generación,
ejecución, Modelica/FMU, datasets, exportación y métricas. El transporte y las
aprobaciones de Codex conservan su autoridad. OAuth, inferencia remota y
resets reales a cero.

## Publicación y atribución

- `source_persistence.py` captura bytes e identidades de archivo y
  directorios con los *handles* Windows existentes. Comprueba el volumen
  NTFS de la revisión abierta. Save exige la misma revisión conocida o una
  revisión examinada y confirmada en el diálogo. Vuelve a verificarla
  después de cerrar el diálogo. Revalida el rol de la fuente y el límite
  de instalación antes de abrir el destino para publicar.
- `a1_windows_files.py` concentra la escritura, verificación y renombre
  exclusivos compartidos con Apply y Undo. Con el original abierto sin
  compartir escritura ni borrado, Source prepara el archivo completo en el
  mismo directorio, verifica los bytes tras `fsync` y exige el mismo
  propietario. Copia la DACL y su protección. Mueve el original por su
  *handle* a un respaldo y publica sin reemplazar un nombre ocupado. La
  restauración también es exclusiva. Así se preserva al escritor que ocupa
  la ruta durante la breve ventana en que puede estar vacante.
- `source_editor.py` conserva el borrador al fallar, muestra el diff
  Disk/Draft y ofrece Cancel por defecto. Un resultado confirmado actualiza
  el editor con la identidad del archivo preparado y notifica a Review.
  La pertenencia de una ruta a Review ya no concede permiso de escritura.
  `assistant_workspace_agent.py` y `assistant_authoring.py` exigen
  identidad y bytes en la recarga, incluso si un sustituto tiene los mismos
  bytes. Undo conserva sus controles de revisión y de guardado de usuario.
- Source conserva BOM UTF-8 y finales de línea homogéneos del archivo.
  Qt aporta el texto crudo para conservar U+00A0 y U+2028. El texto sin
  UTF-8 válido, con finales de línea mixtos o con U+2029 se muestra como
  vista de solo lectura y remite a un editor que preserve los bytes.

De Codex 0.167.1 se toma el criterio de cotejar el contenido vigente y de
representar únicamente efectos confirmados. De OpenCode V2 1.19.6 se toma
la revisión completa esperada. La búsqueda contextual de Codex, los
mutexes cooperativos de OpenCode 2.4.3 y un segundo hash no cubren la
publicación frente al escritor externo. Un reemplazo temporal como
`QSaveFile` aborda el contenido parcial pero puede reemplazar una revisión
nueva. Se reutilizan las primitivas propias de PyxCybSim, sin código de
terceros ni dependencias nuevas.

## Matriz de los oráculos

| Caso | Puerta A en `bddf4ad` | B1 |
| --- | --- | --- |
| Save de revisión conocida | Escribe y actualiza el editor. | Publica el borrador completo, actualiza identidad y bytes y marca limpio. |
| Cambio, reemplazo o desaparición previos fuera de Review | Hash distinto o ausencia bloquean Save. | Conflicto por bytes o identidad. La ausencia no crea el archivo. |
| Escritura, borrado o reemplazo tras el control | Guarda sobre los bytes ajenos o recrea la ruta y muestra `Saved`. | El *handle* excluye las aperturas incompatibles. El renombre no reemplaza un destino ocupado. |
| Reemplazo con los mismos bytes | La revisión de contenido coincide. | El cambio de identidad genera conflicto, incluso durante recarga de Review. |
| Nuevo cambio después de confirmar | La versión anterior no tiene confirmación vinculada a revisión. | El segundo intento conserva disco y borrador y pide volver a revisar. |
| Turno activo, Save legítimo | Guarda y registra un conflicto de Undo. | Guarda con revisión conocida o tras confirmación expresa. Undo conserva el guardado del usuario. |
| Tercer escritor en Review activo o pendiente | Sobrescritura, seguida de conflicto en Undo. | Preview de conflicto y Cancel conservan ambos textos. Solo un Save confirmado notifica a Review. |
| Error de escritura, renombre o colisión | Escritura directa y posible archivo truncado. | Temporal verificado, restauración exclusiva o conservación de ambos artefactos, con estado de fallo. |
| UTF-8 inválido | Una edición ajena sustituye bytes por U+FFFD. | Vista de solo lectura. El archivo queda byte por byte intacto. |
| Generados, instalados y volumen no admitido | La decisión de Source dependía del plan inicial. | Se conserva el bloqueo de apertura y se vuelve a comprobar al guardar. |

## Recuperación y límites

Un Save interrumpido puede dejar archivos adyacentes
`.source-<nombre>-<huella>-<id>.pending` y `.source-<nombre>-<huella>-<id>.backup`.
El id común distingue intentos. Source muestra los nombres ante recuperación
pendiente y al abrir o intentar guardar una ruta ausente con residuos
identificables. No realiza escrituras ni limpiezas al detectar residuos.

| Estado observado | Operación de recuperación |
| --- | --- |
| Original presente y solo `.pending` | El temporal puede estar incompleto. Mantener el original y examinar el temporal en una copia separada. |
| Destino ausente con `.backup` y `.pending` | El respaldo es la revisión original y el temporal se verificó antes del primer renombre. Conservar ambos. Si procede restaurar bajo el nombre original, usar una operación que falle si alguien ya ocupó el nombre. |
| Destino ocupado con ambos residuos | Conservar el destino. Comparar copias separadas del respaldo y del temporal. Una restauración con reemplazo destruiría la revisión ocupante. |
| Destino publicado y queda `.backup` | Conservar el respaldo hasta verificar los bytes del destino y la autoridad para retirarlo. |

La garantía se limita a archivos ordinarios, sin enlaces ni flujos
alternativos, en NTFS fijo local de Windows, con permisos y propietario que
permiten el procedimiento. Source rechaza rutas fuera de la garantía. Se
comprobó el final abrupto del proceso en cuatro puntos con `os._exit`.
Un borrador que aún no se escribió completo puede perder parte de su
contenido en ese supuesto. La prueba acredita la conservación de las
revisiones ya guardadas y del borrador una vez preparado. No se califica
pérdida de alimentación, la atomicidad de los dos renombres como unidad,
otros sistemas de archivos, SACL o metadatos especiales, ni escritores
fuera de las operaciones ordinarias del flujo de datos principal.

## Réplica de validación y revisión

Los recibos de B1 se escriben en
`notes/agent-runs/2026-11-30/b1-source-integrity/`. Los wrappers guardan el
comando, el log hijo, el código de salida y el estado de QSettings. Se
inspeccionaron las instrucciones de AGENTS y Copilot, el ejecutor de fases,
el procedimiento operativo, los informes UX y de Puerta A, los servicios y
adaptadores descritos, las primitivas Win32 y los tests focales de Source,
Review, Apply y Undo. Todas las órdenes Python se lanzaron con
`conda run --no-capture-output -n om_env python`.

| Comprobación | Salida y recibo |
| --- | --- |
| `tools/agent/env_check.py` y procedencia aislada de imports | 0 ambos, `env.log` e `imports.log`. Python 3.12.16 y PySide6 6.11.3. |
| Focal Source, A1, Review y ciclo de vida | 0, 87 pruebas, `focal-final.log`. Incluye los cuatro cortes mediante proceso real. |
| Regresión adicional Source, Workbench y notebooks | 0, 130 pruebas y 11 omitidas, `integration.log`. Qt usa fixtures locales. El bloque Codex nativo requiere un binario explícito. |
| Qt Windows, claro, DPR efectivo 1,0 | 0, 30 pruebas, `final-native-light-1.log`. |
| Qt Windows, oscuro, DPR efectivo 1,5 | 0, 30 pruebas, `final-native-dark-1.5.log`. |
| Aplicación Codex oficial 0.167.1, proveedor sintético en loopback | 0, el caso `a1-loopback` pasó y 10 quedaron deseleccionados. `codex-native-loopback.log` contiene binario, SHA-256, comando y log hijo. |
| `tools/agent/check_changed_ruff.py --base bddf4ad` sobre los diez archivos Python modificados | 0, cero diagnósticos nuevos, `ruff-final.log`. El proceso de lint tomó el módulo Ruff ya disponible en la instalación base de Conda. |
| `tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 ambos, `documentation.log`. |

Comandos focales y de integración tras el prefijo Conda:

```text
tools/agent/run_tests.py --scope sandbox --paths tests/test_source_persistence.py tests/test_a1_source_authoring.py tests/gui/test_workbench_layout_ux.py tests/gui/test_source_editor_lifecycle.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_a1_source_authoring.py --timeout 210 --maxfail 4
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_source_status.py tests/gui/test_workbench_source_qualification.py tests/gui/test_workbench_source_integration.py tests/gui/test_workbench_detach_mode_policy.py tests/gui/test_workbench_codex_native.py --timeout 250 --maxfail 3
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_layout_ux.py tests/gui/test_workbench_workspace_agent.py --timeout 150 --maxfail 3
tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py --timeout 175
```

Los cinco carriles finales de pytest registraron QSettings intacto. En el
último se fijaron `PYTEST_ADDOPTS=-k a1-loopback`, `QT_QPA_PLATFORM=windows`
y `PYXCYBSIM_A1_CODEX_EXE` a la ruta del binario existente. La huella
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`
coincide con la referencia offline. El ensayo usa un app-server real
y peticiones solamente al proveedor sintético local.
`focal-first.log` conserva la salida 1 al comprobar el retorno de foco
offscreen. Se corrigió la reactivación de la ventana y se validaron foco
y Escape en ambas variantes nativas. `ruff-wrapper-initial.log` conserva
el primer fallo por falta de Ruff en el intérprete Conda. Una vez localizado
el Ruff disponible, `ruff-baseline-initial.log` registró diagnósticos de
imports y fixtures que se resolvieron antes del control final.

**Revisión independiente favorable.** Revisó la exclusión de escrituras,
el renombre y rollback exclusivos, la recuperación, el protocolo de
codificación, los límites del volumen y los oráculos. Detectó que una
recarga tras Review podía aceptar un objeto distinto de bytes iguales.
El adaptador exige ahora la identidad observada en Review o Apply y hay
regresión para ese intercalado. También se revisó la consulta Win32 del
sistema de archivos sobre el *handle* protegido. La revisión fue estática
y cotejó los recibos de ejecución.

El cierre del 30-11-2026 es documental. Los resultados ejecutados,
omitidos y deseleccionados se conservan como evidencia del commit
técnico aceptado. Para el cierre se cotejaron el HEAD inicial y el
worktree limpio, `om_env`, la procedencia de imports,
`tools/agent/check_notes_lifecycle.py` y `git diff --check`. Los
recibos nuevos están bajo `notes/agent-runs/2026-11-30/b1-author-acceptance/`.

La regresión científica integrada y los sistemas externos corresponden a
sus puertas posteriores. El siguiente alcance propuesto es la precisión
editorial de Help. B2 requiere autorización expresa. La política global
de idioma, About y los instaladores conservan sus decisiones propias.
