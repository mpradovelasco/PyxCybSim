# PyxCybSim 1.3.0 · Limpieza de disco

**2 de diciembre de 2026 · PARTIAL.** La limpieza recuperó **209.591.410.688 bytes** en el volumen NTFS `C:\` (209,59 GB o 195,20 GiB). Git retiró el worktree histórico y se borró su rama local. La carpeta física vacía sigue bloqueada por Windows. El checkout principal ocupa 3,22 GB lógicos y `om_env` mantiene la instalación editable de PyxCybSim 1.3.0.

## Medición

GB decimales. Las filas de almacenamiento se solapan y cada reducción de carpeta se calcula sobre bytes lógicos. El inventario comparó el mismo volumen de 999.090.548.736 bytes mediante su GUID.

| Medición o ruta relativa al checkout principal | Antes, GB | Después, GB | Variación, GB | Variación, % |
| --- | ---: | ---: | ---: | ---: |
| Espacio libre en `C:\` | 88,072 | 297,663 | +209,591 | +237,98 |
| Espacio ocupado en `C:\` | 911,019 | 701,428 | −209,591 | −23,01 |
| Checkout completo, 2.242.890 → 34.716 archivos | 209,000 | 3,221 | −205,779 | −98,46 |
| Checkout, asignación NTFS estimada | 214,561 | 3,308 | −211,253 | −98,46 |
| `.git` | 0,210157 | 0,209933 | −0,000224 | −0,11 |
| `dist/` | 2,099 | 1,751 | −0,347 | −16,55 |
| `notes/agent-runs/` | 21,020 | 1,188 | −19,832 | −94,35 |
| Staging y descargas G1/G2 bajo `notes/agent-runs/` | 14,992 | 0,009 | −14,983 | −99,94 |
| Archivo histórico UX2 bajo `notes/agent-runs/` | 4,567 | 0,353 | −4,214 | −92,28 |
| Worktree `notes/worktrees/a1-supervised-linear` | 185,580 | 0 | −185,580 | −100,00 |
| Candidatos bajo el worktree | 77,291 | 0 | −77,291 | −100,00 |
| Ejecuciones bajo el worktree | 107,790 | 0 | −107,790 | −100,00 |
| `../PyxCybSim-preservacion-RC5-20261202` | 4,028 | 4,028 | 0 | 0 |

Los lotes con recibo borraron 205.875.504.614 bytes lógicos, incluidos temporales registrados fuera del checkout. La reducción neta del checkout fue de 205.778.773.198 bytes lógicos, tras contabilizar los archivos preservados y los recibos nuevos. Las estimaciones de asignación redondearon al clúster NTFS de 4.096 bytes y deduplicaron 231 pares de hardlinks observados al inicio. El inventario final no encontró hardlinks ni archivos ordinarios marcados como dispersos o comprimidos. El cambio de espacio libre incluye metadatos NTFS y actividad concurrente de todo el volumen. Los inventarios omitieron los puntos de reanálisis y sus destinos, incluidos los tres enlaces conservados a `book`, `CybSim` y `cybsim_book`.

## Borrado y preservación

- Se retiraron 55 candidatos generados y sus builds, incluido RC1–RC5 para 1.3.0. El recibo comprimido conserva manifiestos de compilación y los SHA-256 recalculados de los medios disponibles. Se eliminaron la caché de dependencias del builder y las copias RC13/RC5 que coincidían con sus huellas aceptadas.
- Se retiraron las descargas de borrador y públicas de G2 y los materiales de fabricación y comprobación de SOURCE de G1-R. Al cierre de la limpieza, `dist/pyxcybsim-1.3.0-g1` conservaba el SOURCE público exacto y los manifiestos pequeños, y el archivo RC5 conservaba D1 y D2. Se recalcularon antes y después los SHA-256 de los 230 archivos del manifiesto RC5 (4.028.201.692 bytes). El SHA-256 del manifiesto es `4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4`.
- Se retiraron payloads D1/D2, copias de intérpretes y toolchains temporales, pruebas sintéticas, staging de Windows Sandbox y un TAR de OpenModelica de 8,50 GB. Se compactaron tres ZIP de UX2 conservando los miembros de evidencia y sus integridades. Se retiraron 454 raíces temporales específicas del proyecto, así como fixtures pytest, cachés Ruff y bytecode en las rutas auditadas.
- Se comprobó que `wsb.exe list --raw` devolvía cero entornos y que los procesos observables no referenciaban los perfiles temporales. Windows Restart Manager registró cero procesos para 103 archivos de la muestra de calificación y staging. Se retiraron siete archivos `auth.json` de entradas de huéspedes desechables por nombre y ubicación, sin abrir ni copiar su contenido. Fue eliminación ordinaria.
- Se preservaron 170 logs históricos íntegros en un ZIP verificado por SHA-256 de 38 MB. Se movieron al área local de recibos 570 MB de evidencia residual, incluidos el código de referencia de Codex en su TAR original, manifiestos RC13, recibos y dos salidas científicas pequeñas. El directorio de esta campaña ocupa 0,681 GB e incluye esa evidencia y los manifiestos de candidatos. El informe y los recibos registran la ubicación.

## Git, entorno y publicación

| Identidad | Resultado |
| --- | --- |
| Fuente RC5 y destino de `v1.3.0` | `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` |
| Objeto anotado de `v1.3.0` | `6d2eccfd4623336b403bff5791c30c12b35fdcb2` |
| `origin/main` inicial | `351191e0b68d185827d64d25df22a191f42a0e58` |
| `main` inicial y ambas referencias al cierre de la limpieza | `4407f6b82cc75ca43532a8bfaaa5b90b9a0466fb` |
| HEAD del worktree retirado | `59b5812f78818c62eb8aa1d0a8e5b8db5b2de75a` |

Durante la limpieza se publicó por avance rápido únicamente el commit documental G2, con la excepción administrativa de revisión ya configurada. La API anónima devolvió los mismos IDs, tamaños, SHA-256 y fechas de los cuatro medios de cada release. [Release 1.3.0](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.0) · [Release RC13](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.2.0-l7-rc13)

La rama `codex/authenticated-product-integration` y sus 179 puntas de reflog observadas estaban incorporadas a `main`. Se retiró la rama local con `git branch -d` después de que Git dejara de registrar el worktree. El checkout principal es el único worktree registrado. Se conservaron `codex/l7-installed-product`, las referencias de archivo y los tags. La rama remota `agents-promptfile-task-execution-moments` tiene cuatro commits exclusivos. Las tres ramas remotas conservan sus nombres. `git fsck` pasó y enumeró 5 commits, 31 árboles y 38 blobs inalcanzables. Permanecen dos packs de 141,95 MiB y 57,67 MiB de objetos sueltos. Por su tamaño se mantuvo el almacenamiento Git sin compactación.

El chequeo externo del editable encontró una sola distribución 1.3.0. Core y Workbench se importaron desde el checkout principal y los cuatro archivos de Help comprobados se resolvieron en el paquete. `env_check.py` dio cero fallos requeridos y el aviso conocido por Ruff opcional. Se usaron controles estáticos y del entorno. Quedaron fuera los builds, la campaña científica y los runtimes Modelica/FMU/R/PKNCA.

## Bloqueos y comprobaciones

`git worktree remove` vació y desregistró el worktree, pero terminó con código 255 al intentar borrar su directorio raíz. Los reintentos no recursivos devolvieron una infracción de uso compartido. El sondeo por ID de archivo NTFS identificó handles de `explorer.exe` y `WindowsSandboxServer.exe`. No había una ventana visible de Explorer situada en esa ruta ni una instancia de Sandbox registrada. La carpeta vacía permanece pendiente y se mantuvieron ambos procesos. Cuatro directorios históricos de caché/pytest devolvieron acceso denegado incluso tras escalación, por lo que su tamaño queda fuera del inventario. Se conservaron 0,166 GB de otros temporales de nombre relacionado cuya redundancia no se acreditó.

En el reintento de las 17:28 CET del 2 de diciembre, Windows volvió a impedir el borrado no recursivo de las cinco rutas. El sondeo posterior detectó el handle del worktree vacío en `WindowsSandboxServer.exe`. La enumeración y la consulta de permisos de las otras cuatro rutas seguían devolviendo acceso denegado. No se liberó espacio atribuible a este reintento. Los recibos locales son `retry-inspection-20261202-172830.log` y `retry-deletions-20261202-172856.jsonl`.

La capa afectada fue almacenamiento operativo, Git y documentación. Se inspeccionaron `AGENTS.md`, `.github/copilot-instructions.md`, la guía operativa, el ciclo documental, el prompt de fases, los expedientes D/E/F/G1/G2, el manifiesto RC5, los catálogos de staging y las referencias Git. Este informe se incorpora a `main` en un commit independiente tras la [actualización editorial de las notas de 1.3.0](../validation/pyxcybsim_1_3_public_release.md#actualización-editorial-del-2026-12-02).

En la comprobación de la promoción documental del 2 de diciembre, `verify-archive.py` devolvió código 1 (`WinError 2`) al consultar la ruta adyacente de RC5. La verificación de los 230 archivos al cierre de la limpieza está respaldada por `post13_archive_final_172015.log`. La ubicación actual del archivo queda sin confirmar. El diagnóstico de la comprobación posterior consta en `post13-promotion-archive_175030.log`.

Los recibos están bajo `notes/agent-runs/2026-12-02/` y su subdirectorio `post-1.3-disk-cleanup/`.

| Control | Código | Recibo |
| --- | ---: | --- |
| Inventarios NTFS, comparación de 147 rutas iniciales de al menos 1 GB | 0 | `post13_inventory_before_165631.log`, `post13_inventory_final_172426.log`, `large-before-after.csv` |
| SHA-256 del archivo RC5 y de los candidatos | 0 | `post13_archive_165745.log`, `post13_archive_final_172015.log`, `post13_candidate_proof_170033.log` |
| Borrados permanentes por lote y verificación de archivos retenidos | 0 | `post13_remove_*.log`, `deleted-*.jsonl`, `ux2-reduced-receipt.json` |
| Push ordinario G2, `git ls-remote` y consultas de release | 0 | `g2-push.log`, `final-remote-refs.txt`, `final-release-*.json` |
| `git worktree remove`, reintentos y diagnóstico de handles | 255 / 1 / 0 | `worktree-git.log`, `worktree-git-recovery.log`, `post13_directory_lock_172015.log` |
| `git worktree prune`, `git branch -d`, `git fsck --full --no-dangling`, `git fsck --full --unreachable` | 0 | `final-git.log`, `git-unreachable.txt` |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` y comprobación de editable desde el directorio padre | 0 | `final-environment.log` |
| `check_notes_lifecycle.py`, `git status --short` y `git diff --check` | 0 | `final-documentation.log` |
