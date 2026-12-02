# PyxCybSim 1.3.0 · G1-R · Resolución focal de publicación

**Cierre posterior — TECHNICAL PASS / READY FOR G2.** El autor autorizó
la exposición pública de los cuatro adjuntos exactos de RC13. El
[dictamen G1-R2](pyxcybsim_1_3_gate_g1r2.md) cierra el punto 3, reconcilia
los puntos 1 y 2 y acredita la vigencia de las identidades. El estado de
G1-R y sus evidencias se conservan a continuación como historial.

**G1 — BLOCKED, pendiente de la autorización pública de RC13 · 2026-12-02.**
**G1-R cierra la preparación técnica de SOURCE y de las sumas definitivas.**
El autor aceptó el dictamen inicial en
`3d11e72501637aac65e6eabfdcf401feaad1efd9`. Este cierre reclasifica su
[matriz G1](pyxcybsim_1_3_gate_g1.md#matriz-de-exposición-pública) y
registra el cierre de los puntos 1 y 2 por el autor. D, E y F siguen AUTHOR APPROVED.
Se aplica el estado `NotSigned` aceptado para D2.

## Matriz revisada de exposición

| Superficie | Tipo, procedencia y efecto de hacerla pública | Disposición |
| --- | --- | --- |
| Ramas, refs de PR, commits eliminados y LFS | Mismo inventario que G1. El historial conserva código, tests, notebooks y resultados. La rama experimental conserva cuatro commits exclusivos. No se hallaron punteros LFS ni referencias adicionales. | Publicables como historial técnico dentro de la decisión sobre los contenidos de cada objeto. El carácter experimental de una rama no impide su exposición. |
| Configuración, rutas y pruebas | Los 678 objetos con hallazgos de contexto se revisaron por objeto y ruta. Las categorías incluyen rutas de desarrollo, cuentas locales genéricas, nombres en ejemplos y configuración compartida de Codex. Las coincidencias de forma de credencial de G1 pertenecen a fixtures, ejemplos y estados de error. Una URL documenta un repositorio editorial privado cuyo control de acceso es propio. | Información técnica ordinaria. La ruta o la URL por sí sola no confiere acceso ni acredita un secreto. La configuración compartida de `.codex/` contiene política y hooks. |
| Atribución Git | La identidad presente en cuatro commits y ocho campos de autor/committer es `codex@local.invalid`. El autor confirma que es una identidad técnica ficticia. La dirección que figura en siete commits coincide con el contacto académico de la edición oficial pública. Las demás son atribución pública del propietario y direcciones de servicio/noreply. | **Punto 1 resuelto.** Se corrige la clasificación inicial del identificador técnico. El dominio `.invalid` está reservado para nombres deliberadamente inválidos. [RFC 2606, sección 2](https://www.rfc-editor.org/rfc/rfc2606.html#section-2). |
| XLSX y FMU históricos | Los libros Straube y Bjornsson contienen resultados de los estudios in silico y metadatos de aplicación/ofimática. El escaneo de las doce hojas grandes no encontró las etiquetas de identidad buscadas. Las rutas del FMU registran su procedencia de generación. | Sin impedimento material identificado por G1-R. La evidencia es de inventario y patrones, no una revisión clínica fila por fila. |
| Manuscrito de distribución `doc/MainRevisitingVd.pdf` | La versión v1 publicada por Research Square por Manuel Prado-Velasco y Laura García-Ruesgas se identifica por DOI `10.21203/rs.3.rs-9896762/v1` y CC BY 4.0 en Crossref y en la portada oficial. Se comparó con la copia exacta Git. Son 38 frente a 40 páginas, 20 páginas coinciden tras normalizar texto y el 99,05 % de las palabras del ejemplar Git aparece en la edición pública según recuento multiconjunto. Los bytes difieren. [Edición oficial](https://www.researchsquare.com/article/rs-9896762/v1) · [Registro Crossref](https://api.crossref.org/works/10.21203/rs.3.rs-9896762/v1). | **Punto 2 resuelto.** El autor autoriza conservar accesible la variante exacta de Git al pasar a público. Se mantiene la atribución documentada de la edición oficial. |
| Suplemento `doc/CybSimPKMetrics.pdf` y libros históricos | Dos exportaciones del suplemento contienen atribución provisional. El autor identifica `doc/PyxCybsim_book.pdf` y `doc/PKMetricsDoc.pdf` como ediciones históricas de su autoría que se conservan únicamente en Git. Los cuatro nombres de PDF de investigación y libros están ausentes de los D1 examinados RC5 y RC13. D2 usa sus payloads equivalentes ya calificados. | **Punto 2 resuelto.** El autor autoriza que el suplemento y los libros sigan accesibles en el historial público. El PDF sintético de prueba se clasifica como fixture. |
| Tags `v0.1_alpha` y `v1.1.0` | Los tags conservan sus árboles históricos sin archivos raíz de licencia ni adjuntos propios. GitHub ofrece sus snapshots al hacer público el repositorio. | Se pueden identificar como archivos históricos con sus términos originales. G1-R no les atribuye BSD-3-Clause retroactivamente ni modifica sus referencias. |
| Issues, PR, Actions y otros mecanismos | La cobertura G1 permanece vigente. Los 33 registros de Actions son revisiones dinámicas y conservan rutas de runner. Cero artefactos, caches, despliegues y forks en el inventario precedente. El aviso de que la apertura expone logs y puede desactivar push rulesets sigue aplicando. | Información técnica ordinaria en los campos auditados. Revalidar los cambios de superficie autorizados al abrir. |
| GitHub Packages | REST devolvió 403 en los seis tipos consultados y especificó que el cliente carece de `read:packages`. GraphQL devolvió salida 0 para `Repository.packages { totalCount pageInfo { hasNextPage } }` del ID `1025749647`, con `totalCount=0` y `hasNextPage=false`. | Cerrado para paquetes vinculados a este repositorio según esa consulta. El resultado no cubre el inventario general de la cuenta ni da permiso para leer campos privados de paquete. [Conexión GraphQL Packages](https://docs.github.com/en/graphql/reference/packages). |
| Custodia local | Los siete nombres `auth.json` inventariados en G1 se encuentran en el worktree histórico ignorado y fuera de la preservación distribuible. | Fuera de exposición. Se mantiene la decisión independiente de custodia. |

### Los cuatro adjuntos de RC13

| Adjunto exacto | Conclusión independiente |
| --- | --- |
| D1 portátil, ID `776447678` | Huella y avisos verificados. Los contenidos pertinentes son el producto y la atribución de terceros. Rutas de desarrollo y datos de prueba ordinarios. Puede conservarse intacto con la ampliación autorizada del canal y su SOURCE correspondiente. |
| D2 instalador, ID `776450842` | Huella verificada y equivalencia instalada documentada en L7. Puede conservarse intacto con el mismo conjunto de distribución. |
| SOURCE, ID `776452589` | Huella y 2.227 entradas según el expediente L7. Incluye evidencia operativa prescindible para el nuevo 1.3.0. Los tres logs con patrones de red corresponden a builds upstream de Qt. La terminología de cuentas en otros dos registros es técnica. Sin token activo ni identidad de cuenta comprobados en esos registros. Puede conservarse intacto con aprobación del cambio de canal. |
| `SHA256SUMS.txt`, ID `776461741` | Nombres y huellas históricas. Puede conservarse intacto junto con los tres bytes-objetivo de su lista. |

El [acta de RC13](l7_rc13_private_publication.md) autorizó la distribución
privada. La auditoría no identificó un elemento de los cuatro que exija
sustitución. Su exposición pública conjunta requiere ampliar la decisión de
canal de RC13. Deben mantenerse los tres medios acompañados de sus sumas
y las fuentes correspondientes.

El cotejo dirigido del identificador técnico de Git inspeccionó 69.606 miembros
y variantes de codificación habituales sin registrar la dirección.
No se encontró en los ZIP portátiles ni en el SOURCE RC13 o el SOURCE
final. Los archivos upstream cerrados se verifican por procedencia y
huella. La evidencia de ambos instaladores se apoya en su equivalencia
calificada con sus portátiles.

## SOURCE público preparado

La fuente de D1 y D2 sigue siendo
`ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. El paquete se ensambló desde
el dossier de F (SHA-256 `8e6daa3953379fd08a69e58a893332aec5aa46b94e3751b9ba356dc828b73382`)
y el SOURCE RC13 (SHA-256
`d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b`).
Sus originales se conservan. Se trasladaron 2.181 materiales RC13 byte a
byte a rutas directamente navegables y se excluyeron 45 logs locales
crudos y una revisión interna de privacidad. Se mantienen los archivos
fuente, parches, licencias, scripts, recibos estructurados, guías y la
rueda lxml de referencia dentro de su ZIP productor. Se conservan
los registros de proveedor relacionados con Qt, lxml y PDFium.

El árbol de aplicación derivado conserva 1.300 miembros RC5 byte a byte.
Quedan fuera de esa vista de software dos PDF de investigación ajenos a
la construcción y auxilio de relink. La huella y procedencia de cada
miembro y exclusión constan en `correspondence/public-source-selection.json`.
Hay 2.641 materiales y cuatro documentos de control, incluido
`MANIFEST.md`. El índice vincula fuentes, recetas y licencias con 66
destinos distintos y conserva los 656 nativos de referencia inalterados.
Los 452 materiales exactos de `rc5-payload/`, incluidos los 449 textos de
licencia o aviso, cotejan con D1. La correspondencia y avisos también
apoyan D2 mediante la equivalencia calificada en F.

El [dictamen de licencias](../legal/rc9_licensing_compliance_decision.md)
y las recetas acreditadas siguen sustentando las condiciones de entrega.
Se verificaron Qt, PySide6 y Shiboken, PyFMI y Assimulo, la reconstrucción
de lxml/libiconv según LGPL-2.1 §6.a, la rueda upstream por su huella, y la
separación de términos aplicables a bibliotecas Microsoft y al resto.
Este control reutiliza la evidencia de relink de R4/RC13 por identidad
binaria. G1-R no recompila ni ejecuta nuevamente los componentes. Los 48
contenedores upstream cerrados se verifican por tamaño y SHA-256. El
escaneo recursivo de ZIP abarca las entradas aptas de SOURCE y distingue
ejemplos de URL, atribución de terceros e insumos upstream. [LGPL-2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html)
· [LGPL-3.0](https://www.gnu.org/licenses/lgpl-3.0.html).

### Inventario de staging

En `dist/pyxcybsim-1.3.0-g1/` están los cuatro assets y los documentos
auxiliares `SOURCE-MANIFEST.md`, `RELEASE-NOTES.md` y
`STAGING-PROVENANCE.json`. Están preparados localmente y su carga sigue
sujeta al cierre de G1 y a G2.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.3.0-portable-win64.zip` | 203728934 | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` |
| `PyxCybSim-1.3.0-installer-win64.exe` | 143700065 | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` |
| `PyxCybSim-1.3.0-SOURCE.zip` | 1751358896 | `318365a78364e688a132c594d0d43acc3ea9039d8efa2dce786dbaa0b83134e7` |
| `SHA256SUMS.txt` | 296 | `d52e9126c5d57132dcb25b762ba3ee50da1950ff4c5f35d4a6820ae62bae9e5d` |

SHA-256 del manifiesto
`bccd8a5bb83ae590873933bf9842eb1b3263c12fe52009616e382db6268f2bbc`.
SHA-256 de las notas preparadas
`24bf2954a4326bb607037af20c540cccdcc3f7d0417baf5e0e0f2e52e959eff2`.
El SOURCE tiene un margen de 396.124.752 bytes respecto al límite
individual de 2 GiB. La suma definitiva contiene tres líneas en ASCII/LF.

## Revisión independiente y comprobaciones

Una segunda instancia revisó la matriz y los cuatro adjuntos históricos.
Con un lector ZIP y SHA-256 de PowerShell/.NET comprobó los 2.641
materiales indexados, los 452 avisos/materiales extraídos de D1, la rueda
de referencia, los 656 nativos y el checksum de tres assets sin discrepancias.
La observación sobre el estado de autorización histórico del ledger se
corrigió en el manifiesto sin editar ese ledger. La revisión confirmó
la suficiencia técnica del paquete. El cotejo con el preprint público
identificó el contacto académico publicado. La comprobación posterior
identificó la otra dirección como un identificador técnico de Codex.
La autorización posterior del autor resuelve la exposición de los PDF.

Las ejecuciones usaron `om_env`. Logs bajo el directorio ignorado de
ejecuciones de 2026-12-02. Los scripts, recibos por objeto y receta se
conservan en su subdirectorio `gate-g1/`.

| Comprobación | Código y evidencia |
| --- | --- |
| `gh api -i users/mpradovelasco/packages?package_type=...` y `gh api graphql -f query=...` | REST 1/403, alcance ausente confirmado. GraphQL reducido 0, recibo `g1r-packages.json`. Git remoto y lista paginada de releases 0, recibos `g1r-github-refs.txt` y `g1r-github-releases.jsonl`. |
| `run_monitored.py` con `g1r_inventory.py`, `g1r_exposure_records.py` y `g1r_compare_preprint.py` | 0. Logs `g1r-inventory_133526.log`, `g1r-exposure-records_133926.log` y `g1r-preprint-compare_134222.log`. |
| `run_monitored.py` con `g1r_prepare_source.py --out <preparación>` y dos ejecuciones de `build_release_compliance.py --candidate-dir <RC5 preservado> --materials <preparación>/materials --recipe <preparación>/source-recipe.json --master-index <preparación>/MANIFEST.md --out <archivo>` | 0/0/0. `g1r-source-prepare-final_134143.log`, `g1r-source-build-final_134205.log` y `g1r-source-rebuild-final_134216.log`. Las dos salidas coinciden por SHA-256. |
| `run_monitored.py` con `g1r_verify_source.py` y `Get-FileHash -Algorithm SHA256` | 0, cotejo completo y verificación independiente de las tres líneas. `g1r-verify-source_134332.log`. |
| `run_monitored.py` con `g1r_verify_private_contact.py` | 0, coincidencias 0 en los cuatro ZIP de software revisados. `g1r-private-contact-distribution_134736.log`. |
| `run_tests.py --scope sandbox --paths tests/test_release_compliance.py tests/test_source_master_index.py --timeout 360` | 0, 24 PASS. `pytest_sandbox_tests_test_release_compliance.py_tests_test_source_master_index.py_134330.log`. |
| `check_notes_lifecycle.py` y `git diff --check` | 0, ciclo documental y comprobación de espacios. |

Consultados los documentos operativos de G1, consolidación, F, L7/RC13,
el registro RC9 y las instrucciones de sustitución, las recetas y los
manifiestos del producto, los recibos de inventario y la documentación
editorial asociada a los PDF. Cambios versionados: este informe, la
actualización de G1, la consolidación, el roadmap de producto y el
prompt G2. La intervención pertenece a documentación y empaquetado.

## Decisiones concretas para autorizar una futura apertura

1. **Atribución Git — RESUELTO.** El autor confirma que
   `codex@local.invalid` identifica técnicamente a Codex en cuatro commits.
2. **Ediciones de investigación y libros — AUTHOR APPROVED / RESUELTO.**
   El autor confirma su autoría y autoriza que los cuatro PDF exactos
   permanezcan accesibles cuando se abra el repositorio, incluidas las
   versiones históricas conservadas únicamente en Git. La decisión
   permite preservar todos los archivos y commits. El SOURCE definitivo
   conserva su selección y huella verificadas.
3. **Cambio de canal de RC13 — PENDIENTE.** Ampliar la autorización privada de RC13 a
   sus cuatro adjuntos exactos y conservar su relación D1/D2/SOURCE/sumas.
   Si deben seguir privados, aprobar otra estrategia de publicación que los
   preserve fuera de la superficie pública. Una apertura del repositorio
   actual haría accesible la release existente.

La [admisión de G2](../operations/pyxcybsim_1_3_gate_g2.md#prompt)
sigue condicionada a la decisión de canal RC13 y a autorización expresa.
Se mantienen las comprobaciones de vigencia de seguridad y redistribución
previstas en ese prompt.
