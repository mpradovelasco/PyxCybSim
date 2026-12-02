# PyxCybSim 1.3.0 · G1-R2 · Dictamen final de preparación pública

**G1 — TECHNICAL PASS / READY FOR G2 · 2026-12-02.**

Los tres puntos históricos cuentan con decisión expresa del autor. Los
activos exactos de RC13, los originales de RC5 y el staging 1.3.0
coinciden con sus identidades aprobadas. La reconciliación de seguridad
y distribución no deja bloqueantes materiales. El repositorio permanece
privado. El [prompt G2](../operations/pyxcybsim_1_3_gate_g2.md#prompt)
requerirá aceptación formal de G1 y autorización independiente para abrir
el repositorio y publicar la release estable.

## Admisión y fuente

La intervención pertenece a documentación y validación de publicación.
El checkout principal llegó limpio con `HEAD` y `main` en
`5ffb8731c39a279c1da7743141e0613004ea0e8a`. El commit G1-R comunicado
`e98aca37dc3212dc463ab44e081252faf61013da` es su ancestro directo.
El delta entre ambos contiene solo el registro de las decisiones del
autor sobre atribución Git y PDF. `origin/main` y `main` anunciado por
GitHub coinciden en `f992c2446840af2a0a60df35cd73eedfeebf3be7`.
La fuente congelada es `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`,
ancestro de ambas ramas. Todo el delta desde la fuente hasta el cierre
es documental.

`pyproject.toml` y el editable de `om_env` acreditan PyxCybSim 1.3.0,
BSD-3-Clause y fecha de versión 2026-12-01 según el metadato de producto.
La comprobación del editable se hizo desde fuera del checkout. No hay
valores de versión derivados de la fecha de publicación ni se atribuye
el build a un commit documental. D, E y F siguen AUTHOR APPROVED.

## Decisiones del autor

1. **Atribución Git — RESOLVED / NOT A PRIVACY BLOCKER.** El autor autoriza
   conservar `codex@local.invalid` y sus cuatro commits. Es una identidad
   técnica ficticia que aparece en ocho campos de autor y committer. El
   dominio reservado confirma la rectificación del hallazgo inicial.
   [RFC 2606, sección 2](https://www.rfc-editor.org/rfc/rfc2606.html#section-2).
   Commits `3f91abd527c954aa159d376c111d0b4ece056023`,
   `6c54ab5b9c7c1f65c9cb171cf2666a858e73ba4f`,
   `5799473976b432e0b3316dd20e20a4d9fd6a2d2a` y
   `211332d85efc63125074b215b96a6153728e1a90`.
2. **PDF históricos — AUTHOR APPROVED / RESOLVED.** El autor confirma su
   autoría y autoriza que los cuatro archivos exactos permanezcan
   accesibles al abrir el repositorio. Los dos libros son ediciones
   históricas no publicadas. El cotejo previo distingue la copia Git de
   `MainRevisitingVd.pdf` de la edición oficial y conserva la atribución
   de esa edición. La revisión no acreditó una restricción material
   concreta de terceros para los ejemplares cuyo acceso se autoriza.
3. **RC13 HISTORICAL RELEASE — PUBLIC EXPOSURE AUTHOR APPROVED / VERIFIED.**
   El autor amplía el canal a público para la prerelease exacta y sus
   cuatro adjuntos. La apertura efectiva corresponde a G2.

| PDF aprobado | Revisión que contiene el archivo | Blob Git | Ubicación |
| --- | --- | --- | --- |
| `doc/MainRevisitingVd.pdf` | `2a9921cd540d34037697bfbbc0a11241266aea80` | `dc6855e4c2aa46959b9e245d2a0bbd4b2f85c20f` | Árbol actual e historial |
| `doc/CybSimPKMetrics.pdf` | `2bcbda09a57eb9a5091584acf235e06cfb5d7b24` | `57591f542b9fb44a7c255c8c0f55c4ea447bd64c` | Árbol actual e historial. La revisión `2a9921c` conserva la exportación anterior. |
| `doc/PyxCybsim_book.pdf` | `ccdffe47133842bc872ffd43369ef3d6f66619f1` | `a33eb4f2bff192046a9deb860d349c818fa75526` | Historial |
| `doc/PKMetricsDoc.pdf` | `c1a089e5993a71cbd46ca3f89dc892003e4e72d9` | `f4e541d4f8855b0b0ea36099af842855875c7900` | Historial |

Se conservan los SHA históricos y las variantes originales. El ámbito
de esta autorización es su accesibilidad al abrir GitHub. El índice y
la selección del SOURCE 1.3.0 conservan sus bytes.

## Release histórica RC13

Repositorio `mpradovelasco/PyxCybSim`, ID `1025749647`. La release
`453885660` sigue publicada en el repositorio privado como prerelease
`v1.2.0-l7-rc13`, con `draft=false`. El objeto del tag anotado
`3c3d9a13faad3910a30289f262ee54dd45d1076e` conserva como destino
`d6e78bf6e783350208d7c7b4be7c4e635b3ee69b`. La fuente de build de RC13 es
`93844432e9078e17aaa2bb70a98f3624b77301e0`. La API autenticada de releases
y la lista paginada de adjuntos coinciden con el acta L7. Se calcularon
de nuevo las cuatro huellas de las copias exactas: D2 y SOURCE preservados,
y D1 y checksum obtenidos por descarga autenticada en G1-R.

| Adjunto RC13 | ID | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `PyxCybSim-1.2.0-l7-rc13-portable-win64.zip` | 776447678 | 203636672 | `111c8a762b70ede43c340c3dfc720a8e91d059b2e595ff25b1392b4ed132423d` |
| `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe` | 776450842 | 143556926 | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |
| `PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip` | 776452589 | 1711779433 | `d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b` |
| `SHA256SUMS.txt` | 776461741 | 334 | `afa14faf2e663adf9716c06f045e6878f0722496e4e57ea5fd9f1e36fd0a15e0` |

**Observado en G1-R2.** Cuatro adjuntos en estado `uploaded` en la
misma release. Las tres huellas listadas en el checksum coinciden.
`candidate.json` vincula la fuente RC13, D1 y D2 por nombre, tamaño
y SHA-256. El índice tiene 2.227 materiales. El manifiesto de SOURCE,
`LICENSE`, `THIRD_PARTY_NOTICES.md` y las guías de sustitución/reenlace
coinciden con los registros previos y, donde se entregan en ambos,
con los bytes del portátil. Los 656 nativos de los inventarios RC13 y
RC5 coinciden. El SOURCE de RC13 acompaña a sus binarios en la propia
release, con el checksum exacto y bajo el mismo canal.

**Evidencia transferida por identidad.** El dictamen aportado de RC9,
la incorporación de condiciones en RC10 y la calificación L7 acreditan
los avisos Microsoft app-local y CRT estático, atribución de terceros,
reemplazo LGPL y relink de libiconv/lxml para los mismos componentes.
La equivalencia de D2 con el portátil, la presentación del aviso en el
instalador y el relink son resultados previos. La auditoría G1/G1-R
revisó 17.963 miembros del portátil RC13, examinó los ZIP de software y
clasificó coincidencias de patrones y registros de compilación. No
identificó credenciales activas o información sensible material en los
activos. Se mantiene el alcance acotado del escaneo, incluido el cotejo
por huella de los contenedores upstream. Los siete archivos de
autenticación custodiados localmente permanecen fuera del inventario
público. [Acta L7](l7_rc13_private_publication.md) ·
[Calificación RC13](l7_rc13_release_qualification.md) ·
[Dictamen RC9 y condiciones](../legal/rc9_licensing_compliance_decision.md).

## Matriz final de exposición

| Superficie | Control vigente | Resultado |
| --- | --- | --- |
| Git, archivo histórico, ramas, tags y LFS | Las 14 refs de ramas, tags y PR concuerdan con G1. Los objetos Git, las rutas eliminadas, LFS y las ramas históricas conservan la evidencia por identidad de G1/G1-R. | Sin nueva incidencia. La rama experimental conserva su historia y los tags antiguos sus términos históricos. |
| Metadatos de autoría y PDF | Cotejo de identidad y revisiones Git más autorizaciones de esta fase. | Puntos 1 y 2 cerrados. |
| PR, comentarios, Actions, reglas, Pages y otras superficies | Las 30 consultas REST reproducen las identidades, estados y resultados del inventario G1 para esas superficies. Se transfiere el escaneo detallado de logs y artefactos conforme a ese alcance. | Sin cambio material observado. La apertura exige confirmar sus efectos, incluida la exposición de Actions y las reglas aplicadas. |
| Releases, adjuntos y términos | Tres releases previas y RC13 exacta. La autorización del autor cubre la exposición de los cuatro adjuntos originales. | Punto 3 cerrado. La lista vigente carece de `v1.3.0`. |
| GitHub Packages | GraphQL autenticada del repositorio devuelve `totalCount=0`, `hasNextPage=false` y salida 0. La sonda REST de cuenta `container` devuelve 403, salida 1, por falta de `read:packages`. G1-R registró el mismo límite en los seis tipos consultados. | Inventario vinculado vacío acreditado por GraphQL. REST de cuenta limitada por alcance y sin exposición de paquetes vinculados demostrada. |
| Datos sensibles locales | Se mantiene la custodia fuera de las refs y de los medios. Los índices ZIP consultados en G1-R2 carecen de un miembro `auth.json`. | Riesgo local separado de la apertura. |

Los endpoints de avisos de seguridad y alertas de secretos mantienen
la respuesta 404 registrada en G1. Esa respuesta no acredita un
inventario vacío. El dictamen se apoya en el escaneo de las superficies
y los recibos de los medios exactos.

[Matriz G1 original](pyxcybsim_1_3_gate_g1.md#matriz-de-exposición-pública) ·
[Revisión focal G1-R](pyxcybsim_1_3_gate_g1r.md#matriz-revisada-de-exposición) ·
[Efectos de la visibilidad en GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility) ·
[GraphQL Packages](https://docs.github.com/en/graphql/reference/packages).

## Staging 1.3.0 admitido

Ruta `dist/pyxcybsim-1.3.0-g1/`. Los originales D1/D2 se cotejaron
contra `archive-manifest.json` y `release-candidate.json` del archivo
hermano `PyxCybSim-preservacion-RC5-20261202`. Las copias de distribución
conservan sus bytes. Authenticode devuelve `NotSigned` para D2, conforme a
la decisión del autor.

| Archivo | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.3.0-portable-win64.zip` | 203728934 | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` |
| `PyxCybSim-1.3.0-installer-win64.exe` | 143700065 | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` |
| `PyxCybSim-1.3.0-SOURCE.zip` | 1751358896 | `318365a78364e688a132c594d0d43acc3ea9039d8efa2dce786dbaa0b83134e7` |
| `SHA256SUMS.txt` | 296 | `d52e9126c5d57132dcb25b762ba3ee50da1950ff4c5f35d4a6820ae62bae9e5d` |

`SHA256SUMS.txt` verifica exactamente D1, D2 y SOURCE con los nombres
públicos. El índice de SOURCE conserva sus 2.641 materiales, las
relaciones con la fuente RC5 y los binarios, y su manifiesto tiene
SHA-256 `bccd8a5bb83ae590873933bf9842eb1b3263c12fe52009616e382db6268f2bbc`.
Las notas de staging `RELEASE-NOTES.md` tienen
SHA-256 `24bf2954a4326bb607037af20c540cccdcc3f7d0417baf5e0e0f2e52e959eff2`.
Ambos paquetes SOURCE y los demás activos están por debajo del límite
por archivo. Se preservan las fuentes, parches, avisos e instrucciones
LGPL ya verificados en G1-R. [Límite de GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas).

## Revisión y comprobaciones de cierre

**Revisión independiente favorable, sin bloqueantes materiales.**
Cotejó las tres autorizaciones, las cuatro
revisiones PDF, la API autenticada de RC13 y las huellas de sus cuatro
copias locales. Verificó por un segundo método los medios RC5, los tres
renglones del checksum, los dos índices SOURCE y su correspondencia,
los avisos, Packages y la vigencia del prompt G2. La verificación
pública anónima de los cuatro adjuntos RC13 queda explícita en G2.

| Comprobación | Código y evidencia |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label g1r2-admission --review-after 60 --hard-timeout 240 -- python notes/agent-runs/2026-12-02/gate-g1/g1r2_verify.py` | 0. Registro `g1r2-admission_142934.log` y recibo redactado `g1r2-admission.json`. Coteja refs, API, originales, ambos índices y staging. |
| `Get-AuthenticodeSignature` y diagnóstico externo del editable en `om_env` | 0. `NotSigned` y `SignatureType=None`. Core y metadata 1.3.0 importados desde el checkout principal. |
| `check_notes_lifecycle.py`, `git diff --check` y `git show --check` | 0. Verificación exclusivamente documental. |

Los logs se conservan en el directorio ignorado de ejecuciones del
2026-12-02. Se retienen los scripts y recibos de admisión con los
de G1-R en `gate-g1/`. `g1r2-final-verification.json` registra el SHA
del cierre documental y el estado remoto final de esta fase.
Se consultaron las instrucciones operativas,
el roadmap, G1, G1-R, el prompt G2, consolidación, F, el expediente
L7/RC13, el registro jurídico RC9, los avisos y los índices de SOURCE.
Los cambios versionados se limitan a esos estados de publicación y a
este cierre. El cierre conserva las verificaciones técnicas previas y
el checkout principal limpio. G2 queda pendiente de aceptación formal
y de autorización expresa para cambiar visibilidad, etiquetar y publicar.
