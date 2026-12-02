# PyxCybSim 1.3.0 · G2 · Acta de publicación pública

**PYXCYBSIM 1.3.0 — PUBLIC RELEASE PUBLISHED / TECHNICAL PASS.**

GitHub publicó [PyxCybSim 1.3.0](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.0)
el 2026-12-02 a las 16:36:56 CET (`2026-12-02T15:36:56Z`). La release estable
`466509862` corresponde a `v1.3.0`, con `draft=false`, `prerelease=false`
y marcada como la última release.
El repositorio público `mpradovelasco/PyxCybSim` tiene ID `1025749647`.
La fecha normativa de versión es 2026-12-01.

## Admisión, fuente y referencias

El autor aceptó formalmente [G1-R2](pyxcybsim_1_3_gate_g1r2.md) y autorizó
G2, incluida la exposición de los cuatro PDF y los cuatro adjuntos
originales de RC13. D, E y F conservan su aprobación. Se cotejaron los
medios originales del archivo de preservación, los manifiestos y el staging.
Se verificaron el índice interno de SOURCE, sus avisos y la correspondencia
con RC5. PyxCybSim 1.3.0 se distribuye bajo BSD-3-Clause, con uso comercial
permitido y distribución gratuita sin ánimo de lucro por el autor. SOURCE
incluye las licencias, fuentes y procedimientos de sustitución y reenlace.
D2 conserva sus bytes originales y Authenticode devuelve `NotSigned`.

| Referencia | Identidad |
| --- | --- |
| Fuente RC5 y destino del tag | `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe` |
| Objeto anotado `v1.3.0` | `6d2eccfd4623336b403bff5791c30c12b35fdcb2` |
| `origin/main` al admitir G2 | `f992c2446840af2a0a60df35cd73eedfeebf3be7` |
| `main` local al admitir G2 y `origin/main` al publicar | `351191e0b68d185827d64d25df22a191f42a0e58` |

El cierre aceptado de G1 se publicó mediante avance rápido documental.
GitHub registró que la cuenta administradora usó la excepción existente
al requisito de PR (`enforce_admins=false`). El push conservó la
ascendencia y las reglas de protección. El SHA del commit local de esta
acta y el remoto observado al cierre constan en `final-verification.json`.

## Efectos de la apertura pública

El repositorio se abrió el 2026-12-02 a las 16:22 CET. Se compararon 30
superficies REST y las referencias de Git con el inventario admitido de
G1-R2. El delta documental incorporado a `main` pasó la revisión de
exposición. La rama sigue protegida con una aprobación y CODEOWNERS,
y conserva las restricciones de force push y eliminación. El inventario
de rulesets está vacío y el permiso predeterminado de Actions sigue en
lectura. GitHub permite forks públicos y el conteo al abrir fue cero.
Pages, wiki y discusiones estaban deshabilitados. La opción de releases
inmutables seguía deshabilitada. La conexión GraphQL de Packages del
repositorio devolvió 0 paquetes vinculados en la admisión. La sonda REST
de cuenta de G1-R2 devolvió HTTP 403 por falta de `read:packages`.

- La [prerelease histórica RC13](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.2.0-l7-rc13)
  conserva el ID `453885660`, el tag y los cuatro assets originales. La
  API anónima devolvió los cuatro IDs, tamaños y digests aprobados. Los
  cuatro enlaces respondieron a HEAD anónimo y a GET de un byte.
- Las cuatro revisiones Git de los PDF autorizados son accesibles
  anónimamente. La identidad Git ficticia autorizada permanece en el
  historial.
- La API anónima enumeró 33 ejecuciones de Actions y 0 artefactos. La
  consulta anónima del archivo de logs de una ejecución histórica por
  REST devolvió HTTP 403. La consulta de avisos de seguridad devolvió
  HTTP 200 y un inventario vacío. La consulta de alertas de secretos
  devolvió HTTP 404. La valoración de exposición conserva el alcance
  de la auditoría G1 y sus comprobaciones de contenido.

## Archivos de la release

| Nombre | ID GitHub | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `PyxCybSim-1.3.0-portable-win64.zip` | 822851669 | 203728934 | `5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34` |
| `PyxCybSim-1.3.0-installer-win64.exe` | 822853639 | 143700065 | `b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98` |
| `PyxCybSim-1.3.0-SOURCE.zip` | 822855496 | 1751358896 | `318365a78364e688a132c594d0d43acc3ea9039d8efa2dce786dbaa0b83134e7` |
| `SHA256SUMS.txt` | 822870705 | 296 | `d52e9126c5d57132dcb25b762ba3ee50da1950ff4c5f35d4a6820ae62bae9e5d` |

Se descargaron los cuatro archivos del borrador mediante la API autenticada
y se recalcularon sus SHA-256 antes de publicar. Tras publicar, `curl.exe`
descargó los cuatro archivos completos desde sus URL públicas sin sesión
de GitHub. Los SHA-256 y tamaños de ambas descargas coincidieron con
el staging y con los digests de la API. Las tres entradas de `SHA256SUMS.txt`
verifican D1, D2 y SOURCE. Se cotejaron las notas públicas del borrador y
de la release con el staging aprobado y se comprobaron ocho enlaces
de las notas, licencia, avisos y guías de sustitución (HTTP 200).

## Validación y evidencia

**Revisión independiente favorable.** Cotejó la apertura y la protección
de `main`, los cuatro PDF aprobados, RC13 y sus adjuntos exactos, el tag,
la release estable y sus notas. `Get-FileHash` y un cotejo separado del
archivo de sumas confirmaron las cuatro descargas anónimas y las tres
entradas. La revisión del acta no detectó un impedimento material.

| Operación | Resultado y recibo |
| --- | --- |
| `python notes/agent-runs/2026-12-02/gate-g2/preflight.py` bajo `run_monitored.py` | 0 · `g2-admission_161858.log` · inventario autenticado, procedencia y staging. `Get-FileHash` verificó las cuatro identidades por separado. |
| `git push origin 351191e0b68d185827d64d25df22a191f42a0e58:refs/heads/main` | 0 · `g2-g1-documentary-push_162102.log`. |
| `gh repo edit mpradovelasco/PyxCybSim --visibility public --accept-visibility-change-consequences` | 0 · `g2-visibility_162211.log` · `public_state.py`, 0 · `g2-public-opening_162327.log`. |
| `git push origin refs/tags/v1.3.0:refs/tags/v1.3.0` | 0 · `g2-tag-push_162536.log` · objeto anotado y destino cotejados con el servidor. |
| `gh release create v1.3.0 --verify-tag --draft --title "PyxCybSim 1.3.0" --notes-file <notas-validadas>` | 0 · `g2-draft-create_162614.log`. |
| `gh release upload v1.3.0 <archivo>` | 0 para cada archivo · `g2-upload-d1_162811.log`, `g2-upload-d2_162841.log`, `g2-upload-source_162907.log`, `g2-upload-checksums_163246.log`. |
| `verify_release.py draft` bajo `run_monitored.py` | 0 · `g2-draft-verification_163316.log` · 4 descargas autenticadas y 3 entradas verificadas. |
| `gh release edit v1.3.0 --draft=false --prerelease=false --latest` | 0 · `g2-publish-stable_163653.log`. |
| `verify_release.py public` bajo `run_monitored.py` | 0 · `g2-public-verification_164103.log` · 4 descargas anónimas, 3 entradas y 8 enlaces verificados. |

La primera consulta de conflictos de tag falló por el tratamiento de
comillas en PowerShell. Se corrigió el filtro antes de crear el objeto.
Tras crear el borrador, una lectura inicial de la lista aún devolvía el
estado anterior. Una consulta autenticada fresca y el GET por ID
confirmaron el borrador antes de subir archivos.
El primer control público (`g2-public-verification_163709.log`, salida 1)
completó las cuatro descargas y verificó sus SHA-256. La comprobación de
enlaces recibió HTTP 503 en `LICENSE`. El segundo control recalculó las
huellas de esas mismas descargas y verificó los ocho enlaces con HTTP 200.

Los logs y recibos redactados se conservan como evidencia operativa en
`notes/agent-runs/2026-12-02/`, con los JSON y scripts de verificación en
`gate-g2/`. El control del ciclo documental y las comprobaciones de Git
constan en `g2-doc-lifecycle_164135.log` y en la verificación final del checkout.
El alcance de G2 fue publicación y documentación. La
calificación científica, instalada y autenticada se acredita mediante los
expedientes D/E/F de los mismos medios. El siguiente trabajo editorial
queda identificado como `BOOK_CANDIDATE` en el
[traspaso de consolidación](../operations/pyxcybsim_1_3_consolidation.md#traspaso-editorial).

## Actualización editorial del 2026-12-02

El commit `929edc4248bcb2980253799aeb226fdd8403a17b` publicó en `main` la
[traducción inglesa de las notas](../operations/release_notes_1_3_0.md).
El cuerpo de la release `466509862` se actualizó con el mismo texto y enlaces
absolutos. La verificación anónima confirmó la coincidencia íntegra del texto,
las cuatro secciones visibles y HTTP 200 para sus cuatro enlaces. También
confirmó el objeto y destino del tag, las fechas registradas, el estado estable
como última release y los IDs, tamaños, fechas y SHA-256 de los cuatro adjuntos.
El control terminó con código 0 y consta en `release-notes-en-public_174105.log`.
