# PyxCybSim 1.3.0 · G1 · Preparación de publicación pública

**Cierre posterior — TECHNICAL PASS / READY FOR G2.** El
[dictamen G1-R2](pyxcybsim_1_3_gate_g1r2.md) registra las tres
autorizaciones de exposición, el cotejo vigente de RC13 y el staging
final. Debe usarse para la admisión de G2. Se conserva abajo el dictamen
inicial y la evidencia en que se basó.

**Dictamen inicial aceptado por el autor** sobre el commit
`3d11e72501637aac65e6eabfdcf401feaad1efd9`. El
[cierre G1-R](pyxcybsim_1_3_gate_g1r.md) sustituye las disposiciones de
la matriz inicial, registra el SOURCE y las sumas definitivas y
especifica las decisiones de publicación pendientes. Este informe
conserva los oráculos y el estado observados durante G1.

**G1 — BLOCKED · 2026-12-02.** La apertura expondría documentación y
metadatos internos del historial y los adjuntos de la release privada RC13.
El dossier técnico RC5 incorpora esos materiales históricos y contiene
copias de rutas de desarrollo. Hay que resolver el alcance público de esas
superficies y aprobar un SOURCE de entrega. D/E/F conservan su aceptación.
El repositorio sigue privado. No se creó `v1.3.0`.

## Identidades y alcance

- Auditoría e implementación documental en la capa de operaciones y
  empaquetado. Autoridades: `pyproject.toml`, el archivo de preservación,
  los manifiestos de producto y el estado autenticado del servidor.
  Distribución 1.3.0, fecha de versión 2026-12-01 y BSD-3-Clause.
- En admisión, `HEAD`, `main`, `origin/main` y `refs/heads/main`
  anunciado por GitHub coincidieron en
  `f992c2446840af2a0a60df35cd73eedfeebf3be7`. Repositorio
  `mpradovelasco/PyxCybSim`, ID `1025749647`. El checkout principal
  estaba limpio. Desde fuera del repo, `om_env` importó Core del checkout
  principal y reportó un editable 1.3.0 con el mismo origen.
- Fuente congelada `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`.
  `git merge-base --is-ancestor` devolvió 0. El delta hasta la base auditada
  solo corresponde al roadmap de producto, consolidación y Puerta F.
  El ZIP de Git en el dossier coincide con la copia de preservación y
  contiene esa identidad de commit.
- Archivo operativo junto al checkout, `PyxCybSim-preservacion-RC5-20261202`.
  `archive-manifest.json` SHA-256
  `4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4`.
  Verificadas 230 entradas y 4.028.201.692 bytes. Los candidatos y su
  preservación permanecen intactos.

## Matriz de exposición pública

| Superficie | Cobertura y evidencia a 2026-12-02 | Disposición |
| --- | --- | --- |
| `main` y ramas históricas | Tres ramas. `codex/l7-installed-product` en `450725eabded9506ef96955c6386563901ec89ff`, cero commits exclusivos. `agents-promptfile-task-execution-moments` en `bfd48ba8d007091e32007c032787c72f18e99904`, cuatro exclusivos, delta de siete archivos de métricas, tests, notebooks, XLSX y documentación. | Quedarían consultables y clonables. El estado experimental de la rama exclusiva requiere decisión editorial del autor. No se intervino en refs. |
| Tags, PR refs y eliminaciones | Tags `v0.1_alpha` (tres commits exclusivos), `v1.1.0` y `v1.2.0-l7-rc13` (cero exclusivos). Los ocho PR heads están alcanzados por `main`. Los 21 tips de ramas retiradas pertenecen a la historia de `main`. | Se incluirían en la auditoría y descarga del historial. Los enlaces por SHA y las vistas cacheadas requieren revisión si se remedia contenido. |
| Objetos y credenciales Git | 1.031 commits, 6.353 blobs, 5.767 árboles, un tag anotado, 1.715 rutas históricas y 115 rutas con eliminación. Cero `auth.json`. Las 35 detecciones de forma de credencial se atribuyeron a fixtures, ejemplos, un transporte HTTP simulado sin salida de red y etiquetas de error. `.codex/` contiene tres rutas de configuración y hooks. | Conforme en ese alcance. El escaneo por patrones y refs anunciadas no certifica todos los formatos de secretos ni referencias internas de GitHub. |
| Documentación y metadatos Git | Registros de validación, notebooks y configuraciones contienen rutas absolutas. Hay referencias a un repositorio editorial cuya privacidad se verificó por API. Cuatro direcciones distintas ajenas al mecanismo noreply aparecen en metadatos históricos. | Impedimento de privacidad mientras no haya disposición expresa para las referencias y los metadatos personales/internos. Un ajuste a `main` por sí solo deja accesible el historial. |
| Binarios históricos y LFS | Seis blobs de al menos 10 MiB, todos revisiones del XLSX Straube. Máximo 36.587.515 bytes. Cero punteros LFS. Cotejados 146 objetos con firma de contenedor/PDF, 1.943 miembros ZIP, seis PDF, dos gzip y doce hojas XML grandes revisadas en streaming. Detectadas rutas de equipo y autoría de Office. El escaneo de las doce hojas no encontró patrones de credenciales ni etiquetas directas de identidad de los tipos buscados. | Pendientes de procedencia pública el manuscrito y los PDF históricos sin aviso identificado, y la clasificación de metadatos de los libros. |
| Issues, PR y comentarios | Ocho entradas en Issues, todas PR. Ocho comentarios de conversación, 70 comentarios inline, 66 revisiones, cero comentarios de commit. Cero detecciones en campos de texto revisados. | Conforme para la cobertura de texto. Las conversaciones y revisiones pasarían a ser consultables. |
| Actions y mecanismos de publicación | Un workflow registrado, 33 ejecuciones dinámicas de revisión, 33 ZIP de logs recuperados, 66 miembros, 33 anotaciones, cero artefactos conservados y cero caches. Se detectaron rutas de máquina en los logs y no se detectaron patrones de credenciales. Cero despliegues y forks. Pages, wiki y discusiones inactivos. | Los logs e historial de Actions se harían visibles. Catalogar las huellas de runner en la revisión de apertura. GitHub Packages respondió HTTP 403 para los tipos consultados y los endpoints de alertas de secretos y avisos respondieron 404. Esos estados no prueban inventario vacío. |
| Releases y assets ya distribuidos | Tres releases existentes. `v0.1_alpha` (prerelease) y `v1.1.0` (estable) carecen de adjuntos propios y sus árboles no incluyen `LICENSE` ni avisos raíz. GitHub ofrece archivos fuente automáticos para los tags. `v1.2.0-l7-rc13` es la prerelease privada 453885660. Se cotejaron los bytes de sus cuatro adjuntos con los digests de la API usando la descarga autenticada del portátil y checksum y las copias preservadas de D2 y SOURCE. Se revisaron 17.963 miembros del D1 y sus avisos. La API anónima devolvió 404 para el repo y RC13. | Todo lo publicado en esas releases quedaría accesible al abrir el repo. El expediente acredita distribución privada previa de RC13. Para exposición pública siguen pendientes el alcance de licencia de los tags antiguos y la disposición de registros y materiales del SOURCE histórico. |
| Custodia local histórica | Siete rutas locales llamadas `auth.json` en el worktree de integración ignorado. Inventario solo por nombre. Ausentes en las refs revisadas y en las entradas del archivo de preservación. | Custodia fuera del repositorio. Sus contenidos permanecen sin leer y la operación de limpieza sigue separada. |

`main` tenía revisión obligatoria con un aprobador, CODEOWNERS, descartado
de revisiones obsoletas, excepción administrativa vigente y protección
contra force-push y borrado. Cero rulesets reportados. Actions está habilitado
con permisos de workflow por defecto de lectura. Antes y después de abrir
hay que comparar la protección y la política efectiva, especialmente la
desactivación de push rulesets y la publicidad del historial de Actions.
[Cambio de visibilidad en GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility)
· [Retirada de material sensible en GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Firma Windows

**Decisión: D2 `NotSigned` y firma aplazada.** `Get-AuthenticodeSignature`
devolvió `Status=NotSigned`, `SignatureType=None`. No se contrataron
servicios ni se tramitaron certificados. SmartScreen puede advertir y Smart
App Control o una política administrada pueden impedir la ejecución. Los
checksums comprueban integridad del archivo descargado.
[Reputación de SmartScreen](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)
· [Smart App Control](https://learn.microsoft.com/windows/apps/develop/smart-app-control/overview).

| Modalidad revisada | Condiciones pertinentes |
| --- | --- |
| SignPath Foundation | Certificado y publisher bajo la identidad de la fundación, servicio técnico SignPath.io, autoría y copyright del proyecto conservados. Exige proyecto ya distribuido en la forma a firmar, revisión del paquete y proceso de admisión. La excepción de bibliotecas de sistema requeriría evaluar los redistribuibles exactos. El certificado para RC5 no está disponible ni hay inscripción autorizada. |
| Microsoft Artifact Signing | Public Trust exige Azure de pago y validación de identidad. Microsoft limita la inscripción individual a EE. UU. y Canadá según su guía de firma. La opción de Store para MSIX es otro canal y el flujo Store para MSI/EXE exige firma previa del publisher. |
| Certum Open Source | Certificado con verificación de identidad, apto en principio para proyectos abiertos y con tarifa publicada. |

El nombre de publisher en Inno identifica al editor del producto. La
identidad de Authenticode corresponde al titular del certificado, cuando
existe. La autoría y el copyright del producto corresponden al titular
identificado en `LICENSE`, y el código propio conserva BSD-3-Clause.
[SignPath Foundation](https://signpath.org/terms)
· [Microsoft Artifact Signing](https://learn.microsoft.com/azure/artifact-signing/faq)
· [Opciones de firma Windows](https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options)
· [Tarifas Certum](https://shop.certum.eu/code-signing.html).

## Cumplimiento exacto de RC5 y retención de SOURCE

- Aplicación: licencia BSD-3-Clause íntegra con copyright 2025–2026 de
  Manuel Prado-Velasco. La gratuidad y el carácter no lucrativo de esta
  campaña permiten el uso comercial bajo BSD-3-Clause. Los avisos de
  terceros mantienen su atribución y términos propios.
- Comparación exacta: 18.007 miembros en D1, 70 distribuciones, 449 avisos
  de licencia y 656 nativos idénticos por ruta, tamaño y SHA-256 a RC13.
  Se cotejaron 452 materiales de `rc5-payload/` contra D1. La equivalencia
  con D2 y la presentación del aviso en Inno se apoyan en F y en
  `InfoBeforeFile` del setup preservado. El archivo de aviso de Inno
  coincide con el de D1 una vez normalizadas las terminaciones de línea.
  No se volvió a instalar el producto.
- Microsoft: la igualdad de los nativos permite trasladar la evidencia
  técnica de los 20 binarios de Qt/PySide/Shiboken, la copia Temurin vía
  pandas y el régimen app-local. El aviso exacto registra los 35 binarios
  discretos, la copia renombrada, las familias y el CRT/UCRT estático de
  MiniRacer/V8, con salvaguarda LGPL. El [dictamen RC9](../legal/LicYDist.md)
  y su [registro](../legal/rc9_licensing_compliance_decision.md) se aplican
  por identidad a esos componentes. La autorización del distribuidor y
  las condiciones para los adjuntos históricos tienen alcance separado.
  [Microsoft REDIST](https://learn.microsoft.com/visualstudio/releases/2022/redistribution)
  · [Despliegue C++ app-local](https://learn.microsoft.com/cpp/windows/choosing-a-deployment-method).
- Qt/PySide6/Shiboken 6.11.3 y PyFMI 2.22.0/Assimulo 3.6.0 conservan
  fuentes, avisos, recetas, parches y reemplazo dinámico. DASP3, GLIMDA,
  SuperLU_MT y las demás dependencias conservan condiciones propias. GNU
  libiconv/libcharset con lxml conserva la vía de LGPL-2.1 §6.a, fuentes,
  modificaciones, cabeceras, receta, instrucciones y evidencia de relink.
  El índice designa el wheel de referencia como insumo binario. Los
  compiladores y SDK propietarios se adquieren por separado. Se verificó
  correspondencia por contenido usando el ledger y los inventarios de
  ambos candidatos. El dossier y los recibos de F son la evidencia técnica,
  con la modalidad real anterior registrada por candidato.
  [LGPL-2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html)
  · [LGPL-3.0](https://www.gnu.org/licenses/lgpl-3.0.html).
- El ZIP D1 no trae ejecutable Codex ni archivos llamados `auth.json`.
  Los escaneos del dossier y del ZIP histórico, el índice de contenido y
  el cotejo de patrones no encontraron una credencial activa. Se verificaron
  todos los hashes indexados, incluidos 48 contenedores tar upstream por
  identidad externa registrada. El análisis interno no expande esos 48
  archivos íntegramente. Sí se expandieron los ZIP inspeccionados, incluido
  el árbol Git RC5 de 1.302 miembros. Un análisis por patrones es acotado.
- **Retención.** SOURCE técnico RC5 de F contiene 457 materiales,
  incluido SOURCE RC13 íntegro con 2.227 entradas. Entre estas figuran
  105 rutas bajo `notes/` con evidencia operativa, además de recibos/logs
  heredados con rutas de máquina. El árbol fuente RC5 y el payload
  distribuible también contienen rutas de desarrollo en notebooks,
  metadatos XLSX y material del FMU. Se requiere disposición de privacidad
  de esos bytes reales y de los adjuntos históricos. No se designa el ZIP
  de F como asset público. Se preparó un borrador de índice de entrega
  enlazado a las rutas, huellas y recetas exactas. Las partes requeridas
  para LGPL deben conservarse al seleccionar o redactar evidencia no
  normativa. Los originales mantienen su lugar y su identidad.

Para reanudar, registra por material la autorización o acción de saneado y
relaciona cada cambio con la receta y avisos aplicables. Usa
`tools/agent/build_release_compliance.py --candidate-dir <RC5-preservado>
--materials <materiales-admitidos> --recipe <indice-revisado>
--master-index <MANIFEST-revisado> --out <PyxCybSim-1.3.0-SOURCE.zip>`.
Vuelve a verificar índices y rutas, integridad de todas las entradas,
correspondencia nativa, clausura de reconstrucción/relink y resultado de
una segunda generación. Registra el hash final y genera `SHA256SUMS.txt`
sobre los tres nombres públicos definitivos. Si el ámbito de saneado
abarca bytes D1/D2, se requiere una decisión de candidato y calificación
focal. El archivo técnico completo ya está por debajo de 2 GiB con
391.259.231 bytes de margen. Si cambia el tamaño en el cierre, verifica
cada asset y registra un canal alternativo de entrega simultánea si hiciera
falta, con huellas verificables y acceso público gratuito.
[Límites de GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

## Staging y procedencia

Staging local ignorado `dist/pyxcybsim-1.3.0-g1/`. Consultar
`STAGING-PROVENANCE.json` allí. Estado de admisión para carga: **retenida**.

| Archivo | Bytes | SHA-256 y estado |
| --- | ---: | --- |
| `PyxCybSim-1.3.0-portable-win64.zip` | 203728934 | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` · Copia exacta D1 |
| `PyxCybSim-1.3.0-installer-win64.exe` | 143700065 | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` · Copia exacta D2, NotSigned |
| `PyxCybSim-1.3.0-SOURCE.zip` | Pendiente | Pendiente de admisión pública. Dossier técnico existente 1756224417 bytes, SHA-256 `8e6daa3953379fd08a69e58a893332aec5aa46b94e3751b9ba356dc828b73382`. |
| `SHA256SUMS.txt` | Pendiente | Se genera con SOURCE definitivo. Preliminar `SHA256SUMS-D1-D2.txt` 205 bytes, SHA-256 `1c4499573c5df997eb39d4e82a34795d580861018758777bf2bee117cdeedfc9`. |
| `RELEASE-NOTES.md` | 6373 | `24bf2954a4326bb607037af20c540cccdcc3f7d0417baf5e0e0f2e52e959eff2` · Copia de preparación con links fijados a la base auditada. |
| `source-public-index.md` | 12902 | `5fc2bc9848e86069972bc05699eb2526fd614807ef730584d21dc7abf967d3db` · Borrador de índice en el expediente local. |

El [texto de release](../operations/release_notes_1_3_0.md) documenta
instalación limpia con preservación de datos desde L7 RC13, D1 portátil,
el estado de firma, Workbench, proveedores, Codex externo opcional,
notebooks, límites y modalidades de prueba. Verifica los enlaces
publicables de la copia de release tras resolver la auditoría. Los avisos
de entrega están embebidos en los dos medios y cotejados con el dossier.

## Comprobaciones y revisión

| Comando o comprobación | Código y evidencia |
| --- | --- |
| `git status --short --branch`, `git worktree list --porcelain`, `git rev-parse HEAD main origin/main`, `git merge-base --is-ancestor`, `git ls-remote --symref origin HEAD 'refs/heads/*' 'refs/tags/*' 'refs/pull/*'` | 0 en admisión Git, con refs protegidas y autenticación en la escalación Windows cuando correspondía. Copia bare aislada para el escaneo de refs anunciadas. |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0 por escalación administrada, cero fallos requeridos, Ruff opcional ausente. Intento restringido 1 por permisos de los directorios Conda. Verificación externa de versión, importación y editable 0. |
| `run_monitored.py` con `github_audit.py`, `actions_audit.py`, `git_audit.py`, `historic_artifacts.py`, `pdf_inventory.py`, `review_detections.py` | 0 en cada pasada válida. Logs `g1-github-surfaces_125646.log`, `g1-actions-logs_125858.log`, `g1-git-history-reviewed_130259.log`, `g1-historic-artifacts_130504.log`, `g1-history-pdf_130714.log` y `g1-detection-disposition_130837.log`. |
| `run_monitored.py` con `inspect_materials.py`, `distribution_audit.py`, `stage_source.py` sin extracción y `staging_receipt.py` | 0 en cada pasada válida. Logs `g1-preservation_125812.log`, `g1-distribution-reviewed_130259.log`, `g1-source-index_130400.log` y `g1-staging-receipt_131144.log`. |
| `run_monitored.py` con `large_members.py`, `gh release download v1.2.0-l7-rc13` y `historic_release_media.py` | 0 en la repetición con miembros reales del ZIP, descarga y cotejo. Logs `g1-large-members-reviewed_131735.log`, `g1-rc13-asset-read_131555.log` y `g1-rc13-media-review_131659.log`. |
| `Get-FileHash -Algorithm SHA256` y `Get-AuthenticodeSignature` sobre D1/D2 preservados y hash de staging | 0 en PowerShell. Cotejado con SHA-256 de Python y los dos manifiestos de origen. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_release_compliance.py tests/test_source_master_index.py --timeout 360` | 0, 24 PASS, dos avisos de caché pytest. `pytest_sandbox_tests_test_release_compliance.py_tests_test_source_master_index.py_130908.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0. Ciclo documental y espacio en blanco. |

Logs en el directorio ignorado de ejecuciones del 2026-12-02. El registro
primario de G1, los scripts del escaneo y sus resultados por ruta/categoría
quedan en su subdirectorio `gate-g1/`. Las primeras pasadas extensivas
emplearon una expresión de correo sin cota y agotaron `g1-git-history_125812.log`
y `g1-distribution_130022.log` con salida 124. Se sustituyeron por las
pasadas acotadas con progreso observado y timeout explícito. La primera
lectura de hojas grandes terminó 1 al presuponer dos hojas en cada
revisión. La repetición cotejó los miembros reales. La revisión
por otro método confirmó con PowerShell y la biblioteca estándar las
huellas, los 656 nativos, las condiciones textuales y los índices de ambos
ZIP. Es evidencia independiente de los generadores y de la campaña F.
Queda pendiente un segundo revisor para la decisión de publicación.

Inspeccionados `AGENTS.md`, instrucciones del repositorio y guía operativa,
workflow de fases, roadmap técnico, consolidación, F, notas y procedimiento
Windows, política de documentación, expediente de licencias, materiales
R4/RC9 y calificación y publicación L7 RC13. Se cotejaron además el
instalador Inno, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `REPLACING-*`,
`INSTALL-TOOLCHAINS.md`, `pyproject.toml`, código de integración,
manifiestos y recetas preservados.

Cambios versionables de G1: este informe, el prompt G2, las notas públicas,
la referencia de consolidación y el estado del roadmap de producto.
Se preservan la semántica científica, el empaquetado congelado y la
separación de runtimes externos. No se repiten regresiones científicas,
instaladas o autenticadas. Se conserva el traspaso editorial sin iniciar
Phase 10. El [prompt de G2](../operations/pyxcybsim_1_3_gate_g2.md#prompt)
queda preparado y condicionado a un nuevo PASS de G1 y a autorización
expresa del autor.
