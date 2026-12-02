# PyxCybSim 1.3.0 · Prompt de ejecución G2

G2 se ejecutó el 2026-12-02 tras la aceptación formal de G1 y la
autorización expresa del autor. El prompt se conserva como registro del
procedimiento ejecutado. El staging y las decisiones de exposición
constan en el [dictamen G1-R2](../validation/pyxcybsim_1_3_gate_g1r2.md).
Las identidades publicadas y los controles finales constan en el
[acta de G2](../validation/pyxcybsim_1_3_public_release.md).

## Prompt

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta únicamente G2, publicación de PyxCybSim 1.3.0, cuando este mensaje
incluya la aceptación formal de G1 por el autor y la autorización expresa
para hacer público mpradovelasco/PyxCybSim y publicar la release estable.
Roadmap: doc/design/assistant_agentic_roadmap_p0.md, sección «Puertas G1 y G2».
Lee AGENTS.md, .github/copilot-instructions.md, la guía operativa,
.github/prompts/action-execute-roadmap-phases.prompt.md, el dictamen vigente
doc/validation/pyxcybsim_1_3_gate_g1r2.md y sus recibos redactados,
doc/operations/pyxcybsim_1_3_consolidation.md, las notas de versión y el
expediente de F. Trabaja desde el checkout principal. Preserva D/E/F y todos
los medios congelados. No repitas sus campañas.

1. Admisión de la fuente y cuatro archivos:
   - Repositorio GitHub mpradovelasco/PyxCybSim, ID 1025749647, main como
     rama predeterminada. Main remoto observado en G1-R2:
     f992c2446840af2a0a60df35cd73eedfeebf3be7.
   - Fuente RC5 y destino de la etiqueta anotada v1.3.0:
     ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe. Verifica su ascendencia
     desde main y que todo delta admitido sea documental. Fija el tag en la
     fuente exacta para que los archivos automáticos de GitHub apunten a ella.
     Una remediación que cambie una identidad exige un nuevo dictamen y la
     confirmación del destino exacto antes de cualquier cambio remoto.
   - Versión 1.3.0, fecha de versión 2026-12-01, BSD-3-Clause. D2
     NotSigned salvo variante posterior con propia aprobación y calificación.
   - D1 PyxCybSim-1.3.0-portable-win64.zip, 203728934 bytes, SHA-256
     5511e0f9063847b437bc4744fdaf59a419fd91d7958a8f8712f05792deed8b34.
   - D2 PyxCybSim-1.3.0-installer-win64.exe, 143700065 bytes, SHA-256
     b28bffe0541236876a4ceb95c8af33ac5fb8b1f2c15a9fe00d5d70102f935d98.
   - PyxCybSim-1.3.0-SOURCE.zip, 1751358896 bytes, SHA-256
     318365a78364e688a132c594d0d43acc3ea9039d8efa2dce786dbaa0b83134e7.
   - SHA256SUMS.txt, 296 bytes, SHA-256
     d52e9126c5d57132dcb25b762ba3ee50da1950ff4c5f35d4a6820ae62bae9e5d.
     Los cuatro assets están preparados en dist/pyxcybsim-1.3.0-g1/.
   - RELEASE-NOTES.md está en la misma ruta de staging, SHA-256
     24bf2954a4326bb607037af20c540cccdcc3f7d0417baf5e0e0f2e52e959eff2.
     Recalcula SHA-256 con Get-FileHash y mediante una
     segunda implementación. Verifica que SHA256SUMS.txt tenga exactamente
     las tres entradas D1/D2/SOURCE. Valida el índice interno de SOURCE, la
     correspondencia de binarios, los avisos y que cada archivo mida menos
     de 2147483648 bytes. D2 se conserva byte a byte.

2. Vigencia de la auditoría. Exige G1 PASS y cierre de cada condición
   material de seguridad, privacidad y redistribución, incluidas las
   releases históricas que se harán públicas con el repositorio. Repite el
   inventario por Git y API paginada de ramas, tags, refs de PR, contenido
   histórico conocido, releases/assets, conversaciones y revisiones,
   Actions/logs/artefactos, reglas, Pages, Packages y LFS. Compara los
   objetos/IDs y digests con el último recibo admitido. Revisa cualquier
   delta antes de avanzar. En Packages verifica el total y paginación de
   la conexión GraphQL del repositorio. El inventario admitido de paquetes
   vinculados tiene totalCount=0 y hasNextPage=false. La atribución
   técnica Git, los cuatro PDF y los cuatro adjuntos originales de RC13
   ya están resueltos. Usa el inventario admitido de G1-R2 para confirmar
   el tag histórico y la prerelease 453885660 con sus cuatro IDs de
   adjunto, tamaños y digests. Ante una discrepancia o una incidencia
   material de seguridad o redistribución, termina sin mutaciones.

3. Estados remotos iniciales. Registra la identidad autenticada y su acceso
   administrativo, visibilidad, rama protegida, reglas aplicadas incluidas
   las de tags, permisos/forks, Actions, configuración de seguridad y
   releases inmutables. Verifica ausencia de v1.3.0 en tags locales/remotos
   y en el listado autenticado de releases (incluidos borradores), o admisión
   explícita del estado de reanudación. El cierre documental se conserva
   localmente y su SHA consta en g1r2-final-verification.json. Si la
   autorización de G2 incluye publicarlo en main, comprueba el SHA exacto,
   que el delta sea documental y que el remoto admita el avance rápido
   ordinario desde el SHA observado. Verifica servidor y reaudita el delta.
   Verifica de nuevo git ls-remote origin y el estado autenticado antes de
   cada cambio irreversible. Prohíbe force, cambios de reglas implícitos y
   cualquier modificación de releases, referencias o assets históricos.

4. Apertura. Solo con los pasos 1–3 conformes y autorización expresa, abre
   el repositorio con:
     gh repo edit mpradovelasco/PyxCybSim --visibility public --accept-visibility-change-consequences
   Si la ejecución se interrumpe, consulta por ID y visibilidad antes de
   considerar otro intento. Un estado público solo permite reanudar si
   queda vinculado al recibo de una apertura G2 autorizada y coincidente.
   El paso puede inducir copias o forks y su reversión no retira esas copias.

5. Efectos de la apertura. Haz una consulta anónima (curl.exe -q, sin
   cabeceras de autenticación ni credenciales heredadas) al API de repositorio, refs y
   releases históricas. Verifica main y sus protecciones con la sesión
   autenticada, reglas activas de ramas y tags, pérdida de aplicación de
   push rulesets, Actions/logs y referencias de workflows, forks, Pages,
   seguridad y visibilidad de los adjuntos conforme al estado esperado.
   Comprueba anónimamente v1.2.0-l7-rc13, objeto y destino del tag,
   release 453885660, su condición de prerelease y los cuatro adjuntos.
   Compara cada ID, tamaño, estado y digest con la tabla de G1-R2 y
   comprueba acceso HTTP a sus URL públicas sin exponer URLs firmadas.
   Verifica las reglas efectivas y los efectos sobre forks privados,
   estrellas y observadores que correspondan al cambio de visibilidad.
   Ante exposición o cambios inesperados, detén el tag y la carga. Registra
   estado y solicita decisión separada para corregir permisos o visibilidad.

6. Etiqueta. Con la identidad RC5 admitida, si la etiqueta está ausente,
   ejecuta:
     git tag -a v1.3.0 ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe -m "PyxCybSim 1.3.0"
   Confirma git rev-parse "v1.3.0^{commit}" y
   publica con git push origin refs/tags/v1.3.0:refs/tags/v1.3.0.
   Confirma objeto del tag anotado y SHA resuelto en git ls-remote origin.
   Una etiqueta preexistente solo es reutilizable si el recibo de esta
   operación acredita su objeto y destino exactos. Nunca mueve ni reemplaza
   tags. Registra el conflicto si la etiqueta no cumple.

7. Release. Crea un borrador de release estable con:
     gh release create v1.3.0 --repo mpradovelasco/PyxCybSim --verify-tag --draft --title "PyxCybSim 1.3.0" --notes-file <notas-validadas>
   Sustituye el marcador por la ruta exacta validada. No uses notas
   autogeneradas. Registra el ID de release. Recupera un borrador de esta G2
   por el listado autenticado y GET /releases/{id}. Un 404 de /releases/tags/
   v1.3.0 durante el borrador no prueba ausencia. Si el mismo nombre
   corresponde a otra release o estado, detente.

8. Assets. Usa gh release upload v1.3.0 <ruta-del-asset> --repo
   mpradovelasco/PyxCybSim para cada uno de los cuatro, sin --clobber.
   Supervisa especialmente SOURCE con plazo explícito y recibo privado, sin
   registrar URLs firmadas. Tras un tiempo agotado o error transitorio
   consulta la lista completa de assets por ID. Reintenta solo los ausentes.
   Reusa un asset previo únicamente si nombre, estado uploaded, tamaño y
   digest coinciden. Un asset incompatible o incompleto que requiera
   eliminación se trata como conflicto sujeto a autorización propia.
   Compara cada digest de la API con la huella local y descarga los cuatro
   en una carpeta nueva mediante GET /releases/assets/{id} con
   Accept: application/octet-stream o gh release download autenticado.
   Recalcula SHA-256 de esos bytes y verifica título, cuerpo, tag, condición
   draft=true, prerelease=false e inventario exacto.

9. Publicación estable. Solo con todos los controles de borrador en 0,
   ejecuta:
     gh release edit v1.3.0 --repo mpradovelasco/PyxCybSim --draft=false --prerelease=false --latest
   Si se interrumpe, consulta el mismo ID antes de reintentar. Comprueba
   published_at, draft=false, prerelease=false y coincidencia con releases/latest.

10. Verificación pública. Sin sesión ni cabeceras de autenticación, verifica
    el tag y la release v1.3.0 por API. Descarga los cuatro assets desde sus
    browser_download_url con curl.exe -q --fail --location --silent --show-error
    y archivo de salida en una carpeta nueva. Nunca publiques URLs intermedias
    con firmas. Recalcula los cuatro hashes, verifica SHA256SUMS, comprueba los
    tamaños y el digest público de la API y confirma que los enlaces de
    notas, licencia y guías conducen a material publicable. Conserva los IDs
    y códigos de salida. Si una descarga difiere, conserva la evidencia y
    detén el cierre. La intervención sobre una release publicada requiere
    una decisión propia.

11. Cierre. Registra UTC de publicación, SHA de main y fuente, objeto del
    tag, release y assets, digests, configuración antes/después, comandos,
    códigos y logs redactados. Actualiza el acta de consolidación y el
    roadmap técnico. Ejecuta check_notes_lifecycle.py y git diff --check
    con las instrucciones canónicas. No edites simulation_books, no inicies
    Phase 10 y no pases a otra fase. Entrega el acta y detente.
```

Consulta las [consecuencias del cambio de visibilidad](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility),
la [API de assets](https://docs.github.com/en/rest/releases/assets) y el
[procedimiento de borrador y publicación](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
