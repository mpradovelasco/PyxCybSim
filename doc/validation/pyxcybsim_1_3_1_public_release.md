# PyxCybSim 1.3.1 · Acta de publicación estable

**PBM-09 PASS / COMPLETE / PUBLISHED. Bloque A cerrado.** El autor aceptó la
revisión independiente de PBM-08 sobre la base publicada
`02f801428784eab738bcc9295c84dc3e09ccbbbc`. PBM-08-R1 quedó **NOT REQUIRED**.
I01–I07 quedan **COMPLETE / AUTHOR APPROVED / PUBLISHED / INDEPENDENT REVIEW PASS**.
La autorización de PBM-09 incluyó las cinco etapas internas y la publicación
condicionada, con `stop_after_each_phase` y `MAX_PHASES_PER_RUN = 1`.
[Roadmap correctivo](../pyxcybsim_corrective_maintenance_roadmap.md#cierre-pbm-09--2026-12-12)

| Identidad | Valor |
| --- | --- |
| Versión y fecha normativa en `pyproject.toml` | `1.3.1`, `2026-12-12` |
| Fuente exacta calificada | `c38d5bc725879068e73e218f5bad952be1a312ee` |
| Tag Git anotado | `v1.3.1`, objeto `cb8ac974b0ff886585f9bb55e3804a329f29fc65` |
| Publicación en GitHub | ID `479562120`, estable y marcada como última, `2026-12-12T15:07:34Z` |

[Release pública](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.1) ·
[Fuente etiquetada](https://github.com/mpradovelasco/PyxCybSim/tree/v1.3.1) ·
[Notas de release](../operations/release_notes_1_3_1.md)

## Aceptación y construcción

Las 11 selecciones focales de `tools/agent/run_tests.py` en `om_env` devolvieron
0. Se acumularon 773 pases correctivos, contando selecciones solapadas, y 12 de
construcción y cumplimiento. Hubo cero fallos, cero skips y 294 deselecciones
intencionales en dos filtros. El guard verificó las preferencias de Qt. Los
oráculos cubrieron duración y cantidad del bolo R197 en cuatro representaciones
temporales, soporte causal R208 en lineal e híbrido, propagación R170 con salto
en y entre puntos de reporte, cola DG03 con controles M1/M2, estimandos finitos
y rechazo explícito, orden e identidad R236 y los dos dry runs ModelSpec con
temporales vacíos. `tools/agent/run_notebook.py` devolvió 0 para las 22 celdas del
tutorial de desarrollo y la copia de comprobación de oráculos.

El commit calificado añade a la base aceptada únicamente versión y fecha en
`pyproject.toml`. `tools/agent/build_release_candidate.py` produjo D1 y D2
(salida 0). En el primer intento, los bytes del parche CPython/Expat descargado
diferían del pin. Se recuperó ese pin desde el SOURCE histórico cotejado y se
repitió en un directorio nuevo. Los 656 archivos nativos del candidato igualan
los de RC5 por ruta y SHA-256. El inventario registró 70 distribuciones, 449
avisos y cero incidencias. Se conservan las políticas de licencias,
redistribución, firma y runtimes opcionales. D2 tiene versión PE 1.3.1 y
estado `NotSigned`.

Los constructores `tools/agent/generate_source_master_index.py` y
`tools/agent/build_release_compliance.py` devolvieron 0. SOURCE contiene la
instantánea Git del commit calificado, 2.639 materiales indexados y las fuentes
correspondientes, avisos y recetas. Respeta las dos exclusiones históricas
de PDF de investigación en la instantánea del dossier. La reconstrucción
del SOURCE devolvió 0 y fue idéntica por SHA-256.

| Manifiesto del candidato | SHA-256 |
| --- | --- |
| `release-candidate.json` | `2cf65c81fd405389fbd188a564a2a92a2ace7cc1d88d87a124d64ead01d81df8` |
| `portable-manifest.json` | `147d369cbf2c1641eb3f5860983380dacc89e8e522cdcdef6c889fe925d2de48` |
| `shipped-dependencies.json` | `d3d1bac2e7f7d6df9c0ac0986ba109f615370123b8df168909164ce238d79264` |
| `BUILD-PROVENANCE.json` | `be4b59c7cfa3a2d083e537e210e266795c4a8528e57a2564bdc235b47eca9ddb` |

## Windows x64 y compatibilidad

El control de D1 y D2 recorrió la Puerta F aplicable al delta en un Windows
Sandbox desechable y sin red. El primer arranque del arnés agotó el plazo con
código 124 por la política de ejecución de PowerShell. Por autorización del
autor se aplicó `RemoteSigned` en `LocalMachine` dentro del invitado.
La comprobación de la política del host coincidió antes y después.
La primera ronda limpia instaló D2 y aprobó 22 de 24 controles. Las dos
comprobaciones de matemáticas de Assistant fallaron con el usuario automático
del invitado. La ronda definitiva repitió los mismos medios con usuario
estándar y aprobó los **34 controles**, incluida la misma comprobación de
Assistant y el escalado al 100 % y al 125 %. Se cerraron los invitados.
[Puerta F y alcance histórico](pyxcybsim_1_3_gate_f.md)

D1 se extrajo y arrancó desde un directorio escribible. D2 arrancó desde el
menú Inicio y desde un directorio de trabajo alternativo. Ambos ejecutaron
los controles correctivos R197, R208, R170, DG03 y R236 con Python integrado
3.12.16 e imports de su propio medio. La instalación D2 comparó su payload
con D1 conforme a las excepciones registradas de Inno. El instalador público
genuino 1.3.0 se usó para el ensayo de transición. El intento directo se
rechazó de forma segura (código 7) y la instalación 1.3.0 conservó sus
archivos y seguía arrancando. El recorrido verificado es desinstalar 1.3.0
e instalar 1.3.1 en limpio. El ensayo comprobó la conservación del proyecto,
estado de usuario y archivo ajeno al instalador.

Las 22 celdas de `Sweep_Runners.ipynb` distribuidas en D1 se ejecutaron con el
IPython integrado. Se confirmaron 18 resultados agrupados, seis por terapia,
incluidas identidad, metadatos de caso y las diez parejas de `CL` y
`DiseaseGrade`. Las 918 comparaciones analíticas dieron un error máximo
absoluto de `1.7763568394002505e-15`. La prueba de Assistant instalada usó un
proveedor sintético offline. La evidencia de tutorial cubre el cuaderno y el
intérprete del medio. La ejecución por el protocolo Jupyter de Workbench y
las pruebas con OpenModelica/FMU, R/PKNCA, proveedores externos y Codex
autenticado quedan fuera de esta nueva calificación. Sus evidencias previas
conservan el alcance de sus expedientes.

**DG03.** Las peticiones inadmisibles con `tail=True` lanzan `ValueError`,
también cuando la llamada omite ese argumento y se aplica el valor por
defecto. `tail=False` conserva el estimando de ventana finita. El aviso
histórico orienta la reevaluación selectiva de estudios calculados en 1.3.0.
[Cambio de compatibilidad](../operations/release_notes_1_3_1.md#dg03-compatibility-change) ·
[Aviso técnico de 1.3.0](../operations/known_issues_1_3_0.md)

## Activos públicos verificados

Se descargaron los cuatro activos completos del borrador y, tras publicar,
se descargaron de nuevo sin autenticación. Coincidieron con el staging por
nombre, tamaño y SHA-256 y conservaron los mismos IDs. El verificador cotejó
las tres líneas de `SHA256SUMS.txt`, el objeto anotado y su destino. Coincidieron
con el registro histórico el tag `v1.3.0`, su destino, la release `466509862`
y los cuatro activos históricos por ID, tamaño y SHA-256.
[Acta histórica](pyxcybsim_1_3_public_release.md)

| Activo | ID de GitHub | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `PyxCybSim-1.3.1-portable-win64.zip` | 870539538 | 203941381 | `5b2a6c29c086b46a405c26eec540d3b999529c6b1729ee0b8758ee68b4007a0e` |
| `PyxCybSim-1.3.1-installer-win64.exe` | 870541180 | 143712888 | `a384505263c8e678688d444a551eff9a284818b71bc01f7e4a674abc21a38b19` |
| `PyxCybSim-1.3.1-SOURCE.zip` | 870542477 | 1753933917 | `16254ae502f0c4cd658d4da52d625587fc1f180c001f35aea2b3eddb347d9f21` |
| `SHA256SUMS.txt` | 870554044 | 296 | `39714ddcdb698192e67cf8ab3ffcbcf0de69f228950c9b109ae7862bd21bd0c5` |

## Custodia, entorno y traspaso

El archivo de recuperación `E:/Backups/PyxCybSim-preservacion-PBM-09-20261212`
cotejó 367 archivos y 2.432.476.257 bytes. Contiene los cuatro medios
publicados, manifiestos, insumos de recuperación, instantánea Git y evidencia
de oráculos, instalación y publicación. El SHA-256 de `archive-manifest.json`
es `3f6747758230343951f9643922dab6e775381398360c217b753dd0fe2e8751ab`.
El checkout principal en `main` y `om_env` quedaron consolidados mediante
`tools/agent/install_editable.py --no-deps` y `tools/agent/env_check.py`,
ambos con salida 0. Python aislado 3.12.16 verificó una única distribución
editable 1.3.1 y los imports de Core y Workbench desde ese checkout.
`env_check.py` avisó que Ruff, opcional, estaba ausente. El cierre
documental en `main` desciende del commit calificado. El tag identifica
el commit calificado original.

Los comandos exactos y sus registros se conservan bajo
`notes/agent-runs/PBM-09/` y `notes/agent-runs/2026-12-12/`.

| Control | Salida | Recibo |
| --- | ---: | --- |
| `run_tests.py` en selecciones focales | 0 | `PBM-09/focused-wrapper-commands.log`, `pytest_sandbox_*_120659.log` y logs de la selección |
| `run_notebook.py` en copias aisladas | 0 | `PBM-09/Sweep_Runners-wrapper.log`, `PBM-09/Sweep_Runners_evidence-wrapper.log` |
| Construcción Windows `build_release_candidate.py` | 0 | `PBM-09/build-wrapper-rc2.log`, `release_PyxCybSim-1.3.1-pbm09-rc2_*.log` |
| Índice y construcción SOURCE `build_release_compliance.py` | 0 | `pbm09-source-materials_133043.log`, `pbm09-build-source_142027.log`, `pbm09-reproduce-source_154906.log` |
| Calificación Windows offline `resume-windows.ps1 -Mode migration` | 0 | `pbm09-migration-qualified_154800.log`, `PBM-09/qualification-passed.json` |
| Verificación del borrador, publicación estable y descargas públicas | 0 | `pbm09-draft-downloads_160409.log`, `pbm09-github-stable_160730.log`, `PBM-09/public-verification.json` |
| Consolidación del editable y comprobación de entorno | 0 | `pbm09-consolidate-dev_161224.log`, `PBM-09/development-env-final.log` |
| Copia de recuperación y cotejo SHA-256 | 0 | `pbm09-preserve_161320.log`, `archive-manifest.json` |
| Diff, ciclo de vida de notas y cotejo documental | 0 | `pbm09-closeout-checks_161717.log` |

El alcance editable de la fuente calificada fue `pyproject.toml`. Este
cierre actualiza README, el aviso 1.3.0, las notas 1.3.1, esta acta y los
roadmaps correctivo y coordinador. La inspección para PBM-09 abarcó
`AGENTS.md`, las instrucciones y el ejecutor de fases, los oráculos
PBM-01–PBM-08, la guía Windows, las puertas F y G1-R2, el acta G2 y el
programa POST-BOOK-01.

La siguiente intervención recomendada del Bloque B es **I25**. Antes de
arrancar una copia instrumental de Workbench, acreditar el `conftest`
canónico, las preferencias privadas por proceso y el cotejo antes/después
de las preferencias compartidas. I25 requiere autorización propia.
[Prompt I25](../pyxcybsim_corrective_maintenance_roadmap.md#i25--prompt-para-autorización-separada) ·
[Programa POST-BOOK-01](post_book_01/PB01-E-development-roadmap.md#consolidación-y-calificación-condicional)
