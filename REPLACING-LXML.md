# Reconstruir y sustituir lxml y su GNU libiconv estática

## Vía de cumplimiento LGPL-2.1, Sección 6.a

El dictamen consolidado recibido por el autor selecciona expresamente la
**Sección 6.a de LGPL-2.1** para GNU libiconv/libcharset enlazadas estáticamente.
No basta con mencionar un tar fuente: se entregan las fuentes completas de
libiconv/libcharset y lxml, los demás insumos fuente de la clausura, sus cambios
efectivos, headers, scripts e instrucciones de reconstrucción y relink.
El `MANIFEST.md` de la raíz de SOURCE vincula los paths exactos, hashes,
licencias, recetas y evidencias. El wheel upstream conservado es un insumo
binario identificado para preservar frontend y cinco helpers, no el runtime
corregido: el par, header y avisos se reemplazan antes de usar la rueda derivada.

El procedimiento y los recibos reales de relink normal/fixture descritos abajo
completan ese mecanismo; no se afirma cumplimiento por la mera existencia de
archivos fuente. Las restricciones de runtimes propietarios no limitan los
derechos de modificar, depurar, reemplazar y reenlazar permitidos por LGPL.
El runtime no compara los hashes nuevos de estas bibliotecas con el lock del
constructor; el pin de prompts y las verificaciones de artefactos permanecen
independientes. El dictamen y su implementación técnica se registran por
separado en `doc/legal/rc9_licensing_compliance_decision.md` del repositorio.

**Estado a 17-11-2026: reconstrucción y sustitución verificadas por componente.**
El par normal pasó las comprobaciones de carga, C API y funciones ordinarias;
una copia desechable del producto cargó el marcador de GNU libiconv en ambos
PYD. Los recibos se identifican al final. Son pruebas en el host de desarrollo,
separadas de la aceptación de D1/D2 RC9 en Windows limpio y de la interpretación
jurídica del paquete de fuentes. RC8 permanece intacto.

PyxCybSim incorpora GNU libiconv/libcharset mediante enlace estático dentro de
dos extensiones de lxml: `etree.cp312-win_amd64.pyd` y
`objectify.cp312-win_amd64.pyd`. Para modificar esa biblioteca se reconstruye y
se vuelve a enlazar **el par completo**, manteniendo compatible su interfaz con
CPython y el frontend lxml. La instalación no contiene una DLL iconv separada
que permita realizar esa sustitución por sí sola.

La unidad corregida de libxslt modifica además
`lxml/includes/libxslt/xsltInternals.h`. Esta cabecera se entrega mediante
`lxml.get_include()` y debe corresponder al runtime reconstruido: conserve
el asset exacto del export junto al par, no la cabecera anterior de la rueda
upstream. No se afirma compatibilidad binaria de clientes C que accedan a los
structs internos RVT; reconstruya esos clientes contra las fuentes/cabeceras
de su unidad. Los cinco helpers upstream de esta selección se califican
separadamente por su C API y comportamiento.

El procedimiento del receptor consiste en preparar una rueda local, instalarla
en staging y reemplazar el paquete y sus metadatos en una copia del producto.
La carga del paquete utiliza el mecanismo ordinario de Python: no requiere una
firma del productor, un servicio privado ni autorización de los hashes nuevos
por PyxCybSim. El lock del constructor de candidatos identifica los binarios
revisados para una distribución concreta; no es una restricción de ejecución de
la biblioteca modificada por el receptor.

## 1. Identificar el producto y reunir sus fuentes

Guarde el manifest del producto, `app/lxml/NATIVE-BUILD.json`, los hashes de
ambos PYD y los materiales de fuentes que acompañan a **esa versión exacta**.
El manifest nativo debe identificar frontend, fuentes, parches, toolchain,
bibliotecas estáticas, órdenes de enlace y archivos exportados. Una versión
informada como `libxml2 2.11.9` no identifica por sí sola sus backports.

La rueda upstream usada como base de frontend es:

```text
lxml-6.1.3-cp312-cp312-win_amd64.whl
SHA-256: 3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c
Fuente lxml: f9e4999ef79e1caa369f84cece0bdaf19a1ef550
Cython de la receta: 3.2.9
```

Esa rueda aporta el frontend y los cinco PYD auxiliares que se conservan. Sus
dos extensiones originales contienen la clausura nativa anterior: reinstalar
la rueda upstream completa volvería a instalar esa clausura y no equivale a
conservar las correcciones del producto.

El suplemento preparado en el repositorio se identifica como
`dist/l7-r4-lxml-correspondence/R4-lxml-material-index.json`, SHA-256
`00f7bc870f44a08b3347ba8c6ccf51ba7d30a26f31f53cf0a6d5ae5bcf35e2a2`.
Enumera 48 archivos: incluye seis archivos completos de fuentes, nueve avisos
extraídos, recetas y recibos de procedencia. Los tamaños y hashes de los 48
archivos fueron cotejados al preparar este borrador. Es un suplemento nuevo;
no modifica los índices ni archivos de fuentes previamente congelados.

| Material base | Revisión exacta |
| --- | --- |
| Frontend lxml 6.1.3 | `f9e4999ef79e1caa369f84cece0bdaf19a1ef550` |
| Receta `lxml/libxml2-win-binaries`, release 2026.05.17 | `4e8ae01f61145dc823ce2ae1d79f06241b7b46de` |
| libxml2, base previa a las correcciones adicionales | `bb84678855e3407fc88180295c992f9c984e28e0` |
| libxslt/libexslt | `c0076eaa6e0d1f99e01107e8db225a308eb1e543` |
| GNU libiconv/libcharset | `880a1fa8b5581e37e136a7b051947d3ea39097b6` |
| zlib | `0089522e62e6b5d4950e62bd20f0cb06a9288413` |

La identificación Winlibs 1.17.1 de libiconv se distingue de su base GNU 1.17;
no designa una release GNU independiente. El archivo y la revisión exactos
identifican las modificaciones del productor además de esa versión base.

`source-download-receipts.json` registra los nombres, tamaños y SHA-256 de los
seis archivos. El archivo de la receta no incorpora el contenido de sus
submódulos: se completa con los cuatro archivos nativos separados. Conserve
también los 2.488 bytes RAW de `libiconv.patch` dentro del archivo del
productor, SHA-256
`bcdef004ed4e1d2bf7569e2ba16236dd6b9e37b2658647626b9f7aba40a5b4bb`.
La vista textual conservada por el conector añade un LF final y tiene SHA-256
`e6194f78ee4762009ba5891134426fb34322ff595a864b500f0f209a17cbeb65`;
no es la identidad binaria del input aplicado.

Para reconstruir la clausura corregida deben acompañarse además los parches
efectivos de libxml2 y sus hashes, orden de aplicación, receta final y manifest
del nuevo build. El suplemento de 48 archivos documenta la base y su análisis;
por sí solo no acredita que ya contenga el conjunto ejecutable final de
correcciones. La reconstrucción debe conservar las correcciones identificadas
por el manifest del producto aunque la modificación deseada afecte únicamente
a GNU libiconv.

La correspondencia de la base procede de la rueda y el artefacto CI por hash,
los logs de enlace frontend, los ZIP nativos por hash, la receta y los commits
del productor. Los logs de compilación nativa originales de mayo expiraron
(HTTP 410); no se recuperaron sus objetos intermedios ni se reprodujeron esos
binarios de manera independiente. Los recibos no sustituyen los logs y hashes
de la nueva reconstrucción.

## 2. Preparar una reconstrucción aislada

Trabaje en una copia nueva de las fuentes y en directorios de salida nuevos.
Conserve intactos los archivos descargados para poder distinguir la fuente
base de sus modificaciones. Registre cada modificación como parche y su hash.
No reutilice objetos o C generado de una compilación anterior que puedan
ocultar el cambio de biblioteca.

La combinación prevista es CPython **3.12 x64**, ABI `cp312-win_amd64`, Cython
**3.2.9**, toolchain MSVC compatible de la familia mantenida **14.44** y SDK
identificado por la receta. Registre la versión real de Python, compilador,
linker y SDK, sus inputs verificados y las opciones usadas. Las bibliotecas y
las extensiones deben ser Release x64 con runtime C dinámico **`/MD`**. El
enlace estático de GNU libiconv no implica usar `/MT` para el runtime de MSVC.

En la fuente GNU libiconv, el proyecto estático del productor es
`MSVC17/libiconv_static/libiconv_static.vcxproj`; incluye `iconv.c`,
`localcharset.c` y `relocatable.c`. Aplique primero el parche del productor,
después su modificación documentada y conserve los headers correspondientes.
La receta usa el nombre `iconv_a.lib` para la biblioteca resultante. Reconstruya
o verifique las otras bibliotecas conforme al manifest del producto.

El frontend debe enlazar contra los inputs locales identificados:
`libxslt_a.lib`, `libexslt_a.lib`, `libxml2_a.lib`, `iconv_a.lib`, `zlib.lib` y
la biblioteca del SDK `WS2_32.lib`. La fuente lxml permite seleccionar esos
inputs mediante `LXML_STATIC_INCLUDE_DIRS`, `LXML_STATIC_LIBRARY_DIRS`,
`LXML_STATIC_CFLAGS` y `LXML_STATIC_BINARIES`. La receta configura
`STATIC=true`, `STATIC_DEPS=false`, deja `STATICBUILD` sin definir y aporta los
defines `/DLIBXML_STATIC /DLIBXSLT_STATIC /DLIBEXSLT_STATIC`. Así utiliza las
bibliotecas preparadas localmente sin resolver una release nativa móvil.
Limite esas variables al proceso de construcción.

La preparación de fuentes sí tiene una interfaz ejecutada. Desde la raíz del
árbol de fuentes de PyxCybSim, con su Python de desarrollo `om_env` y los
archivos fijados ya disponibles:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_lxml_native.py --phase prepare --cache dist/lxml-fuentes-nuevas
```

El destino debe ser nuevo; no se sobrescribe una preparación anterior.
`--source-dir <directorio-de-archivos>` puede repetirse para indicar sus
ubicaciones. `--fixture` prepara otra copia, con el marcador inocuo de GNU
libiconv. No lo aplique a la preparación normal. El tool verifica los seis
archivos fuente y los patches fijados, deriva sólo los finales LF de tres
proyectos Visual Studio y aplica el parche RAW del productor y las unidades
de seguridad libxslt/zlib. Verifica las pre/postimágenes de ocho archivos C/H
y registra inventario y receta.
Los archivos descargados originales permanecen intactos.

Esta fase **no ejecuta el compilador ni produce una rueda**. Para construir,
prepare antes el layout aislado con `tools/agent/provision_msvc_layout.py` y
conserve su lock revisado y SHA-256. El builder vuelve a verificar el árbol
completo y usa una copia privada de Python. Los siete wheels de construcción
fijados deben estar disponibles; no se resuelven dependencias arbitrarias.
Obtenga el SHA-256 de `PREPARATION.json` y use una salida nueva:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_lxml_native.py --phase build --cache "<preparacion>" --preparation-sha256 "<SHA256-preparacion>" --toolchain-lock "<TOOLCHAIN-LOCK.json>" --toolchain-lock-sha256 "<SHA256-lock>" --build-wheel-dir "<siete-wheels-fijados>" --out "<export-nuevo>"
```

Para la variante inocua, use `--fixture` tanto en su preparación separada como
en su build. Nunca reutilice una preparación que contenga `BUILD-STARTED.json`.
Los configuradores Windows del productor necesitan CScript bajo los controles
vigentes; el builder no cambia políticas, claves WSH ni ACL para habilitarlo.
Ante un bloqueo, conserve su diagnóstico y resuelva el target de construcción.

El contrato del export es `BUILD-PROVENANCE.json`, schema
`pyxcybsim.lxml-native-build.v1`, las dos extensiones, el asset de cabecera y
sus avisos. El manifest
identifica `frontend`, `components`, `source_patches`, inventarios fuente,
`inputs`, `commands`, `static_libraries`, `artifacts`, `asset_files`
y `license_files`. `asset_files` admite únicamente
`includes/libxslt/xsltInternals.h`; no es una licencia ni una autorización
para sustituir genéricamente el árbol de includes.
La propuesta de lock de producción usa
`pyxcybsim.lxml-native-runtime.v1`. Un export de prueba con modificación inocua
debe permanecer separado del export y lock de producción.

## 3. Preparar una rueda local con el par reconstruido

La rueda completa que produzca el backend es un intermediario de construcción.
Para mantener el frontend del producto, prepare la rueda de sustitución desde
la rueda upstream exacta identificada en la sección 1:

1. Verifique su SHA-256 y extraiga su contenido a un directorio nuevo. Conserve
   intactos todos sus miembros excepto los dos PYD, la cabecera dependiente
   exacta indicada por el manifest y RECORD.
   Esto incluye `__init__.py`, los cinco helpers PYD, los demás archivos Python,
   los demás headers y los metadatos de versión/ABI originales.
2. Copie el nuevo `etree.cp312-win_amd64.pyd` y el nuevo
   `objectify.cp312-win_amd64.pyd` juntos, procedentes del mismo build compatible.
   Añada el manifest real como `lxml/NATIVE-BUILD.json` y conserve los avisos
   nativos del export bajo `lxml/licenses/`, además de los avisos originales.
   Copie también el único header de `asset_files` a su path correspondiente;
   verifique sus bytes/hash contra el manifest.
3. Use `python -m wheel pack` para regenerar
   `lxml-6.1.3.dist-info/RECORD` para el contenido final: una entrada por
   archivo con ruta relativa al interior de la rueda, hash
   `sha256=<digest en base64url sin relleno>` y tamaño en bytes. La propia
   entrada de RECORD lleva hash y tamaño vacíos. El algoritmo se aplica a los
   bytes finales de cada archivo, incluidos ambos PYD, header, manifest y avisos.
4. Empaquete el contenido en una rueda local con los tags
   `cp312-cp312-win_amd64`. Guárdela en un directorio separado de la original,
   aunque mantenga el nombre `lxml-6.1.3-cp312-cp312-win_amd64.whl`. Registre el
   nuevo SHA-256 e identifíquela como reconstrucción local; no la atribuya al
   hash publicado por upstream.
5. Compruebe el inventario y RECORD del archivo terminado. Todos los miembros
   originales deben coincidir byte a byte salvo el par, el header fijado y RECORD;
   los añadidos deben corresponder al manifest y avisos declarados. Compruebe
   también la compatibilidad de la C API con los helpers upstream conservados.

El empaquetado no demuestra que las extensiones funcionen. Conserve los hashes
de las bibliotecas estáticas y las órdenes de enlace que muestran que ambos
PYD incorporaron la biblioteca modificada.

## 4. Sustituir el paquete en una copia del producto

Cierre Workbench y todos los procesos de su Python. Prepare una copia
desechable del producto con archivos físicos independientes del original y
guarde una copia restaurable de `app/lxml/` y
`app/lxml-6.1.3.dist-info/`. No escriba dentro de archivos que compartan
hardlinks con el candidato conservado o un entorno de desarrollo.

Instale la rueda local en un directorio **nuevo y vacío**, con el Python de esa
copia. En PowerShell, sustituya los marcadores por rutas absolutas:

```powershell
& "<copia-producto>\python\python.exe" -m pip install --no-index --no-deps --no-compile --target "<staging-nuevo>" "<rueda-local>\lxml-6.1.3-cp312-cp312-win_amd64.whl"
```

Verifique en staging los hashes del par, header, manifest, avisos y RECORD instalado.
Con el producto todavía cerrado, sustituya **completos** `app/lxml/` y
`app/lxml-6.1.3.dist-info/` por los dos directorios de staging. Mantenga el resto
del producto y los datos del usuario sin cambios. No mezcle un PYD nuevo con
otro anterior ni superponga archivos dejando residuos de otra instalación.

La sustitución de ambos directorios no es una operación atómica conjunta.
Si falla cualquiera de los dos pasos, restaure ambos desde la copia guardada
antes de iniciar Python. No es necesario volver a enlazar el ejecutable de
PyxCybSim: las unidades nativas sustituidas son las dos extensiones lxml.

## 5. Comprobar la modificación y la compatibilidad

La demostración usa una modificación inocua en una copia de GNU
libiconv: una función exportada devuelve una cadena constante identificable y
no cambia las conversiones. Se comprueba ese marcador en **ambos PYD cargados**,
junto con sus rutas y hashes, además del recibo de enlace. Una fecha de archivo
o una versión informada por libxml2 no prueban por sí solas el relink.

Esa variante de demostración se conserva separada y no se introduce en el
candidato normal. El parche y la invocación exactos de la demostración deben
acompañar a su recibo final. El constructor del producto rechaza esa fixture,
incluso si se le suministra un lock coincidente; el Python instalado no impone
esa guarda de construcción al reemplazo compatible realizado por el receptor.

La calificación funcional debe guardar comandos, códigos de salida y logs,
usando el intérprete instalado desde un directorio de trabajo ajeno al repo.
Debe comprobar imports y compatibilidad de los helpers, parsing/conversión de
XML benigno UTF-8 y Windows-1252 con el par reconstruido, y los flujos FMI
existentes mediante FMPy y PyFMI por separado y en ambos órdenes, en procesos
nuevos. Conserve el modelo, entradas, solver, tiempos, salidas y métricas de la
referencia. Un fallo de compatibilidad no se corrige cambiando esos contratos
científicos: restaure la copia y diagnostique el build o sus dependencias.

Incluya ambos órdenes de importación en procesos nuevos, las firmas de las
45 entradas C API de etree de la referencia y una transformación XSLT local
ordinaria con variable/result-tree. Compruebe también una escritura comprimida
gzip satisfactoria y su lectura, con un XML pequeño válido y una carpeta temporal
ajena al producto; no provoque errores de escritura ni reintentos para esta
calificación. Un test del helper sobre RC8 sólo valida
el procedimiento de prueba; la unidad corregida necesita sus propios recibos.

### Evidencia ejecutada de reconstrucción y relink

El build normal V7 terminó 0, 209,563 s,
`notes/agent-runs/2026-11-17/l7_r4_lxml_build_v7_083856.log`.
La procedencia exportada tiene SHA-256
`67a3933390677026e56eaddc4f722bb4f331dc9e9ef5f6114f74c79901ecd90d`;
su lock, `22092c830143b79bc4445d289f537b81ae8f6cd35bf2d99110f824d291d05107`.
El par y su header se integraron con el consumidor canónico en el clon
desechable. Las pruebas `l7_r4_lxml_v7_capi_etree_first_090206.log` y
`l7_r4_lxml_v7_capi_objectify_first_090206.log` salieron 0: cinco helpers
originales, 45 firmas C API, XML/encoding, esquema, XSLT, gzip, SAX y HTML diff.

La fixture V4 se construyó separadamente, salida 0,
`l7_r4_lxml_relink_fixture_v4_build_084406.log`, sin lock de producción.
Su manifest tiene SHA-256
`62936eb6decdfb041ea05ee135ee3293e940a44fac525d96ab8aa3b91fc01a54`.
El helper operacional entregable `l7-r4-lxml-replacement-wheel.py` reproduce
los pasos de `wheel unpack`/`wheel pack` usando wheel 0.48.0 fijado y verifica
todos los miembros y entradas RECORD. La rueda de prueba tiene SHA-256
`85f3b863cca1fbb2f6537052fb5c4f9c23b67ff2014920de84615ccf3cb786a9`;
sus 192 miembros conservan el frontend y los helpers salvo los cambios
declarados. No es la rueda upstream ni un artefacto de producción.

Se instaló en staging y se sustituyeron los dos directorios completos en una
copia nueva del ZIP RC8 verificado, preservando los originales como backup.
El Python embebido de esa copia, desde `C:\Windows` y sin Conda en PATH,
cargó y llamó al marcador en ambos PYD en dos procesos de orden inverso.
También pasaron sus comprobaciones C API y funcionales. Recibo
`notes/agent-runs/2026-11-17/l7-r4-lxml-relink-runtime.json`, log
`l7_r4_lxml_relink_runtime_r2_090931.log`, salida 0. El primer driver falló
antes de lanzar Python por la capitalización de una clave del entorno;
se conservan su fuente y el log fallido, sin cambios de binarios o controles.

Los parámetros fuente, build, rueda, sustitución y pruebas se conservan junto
a los recibos. El índice final de materiales debe entregar esos helpers y
recibos como archivos, además de las fuentes y los parches. Estas pruebas no
se presentan como aceptación del candidato RC9 ni como certificación jurídica.

La compatibilidad real FMI reutiliza las funciones `s6_pyfmi`/`s7_fmpy` del
arnés canónico con la FMU Ryu2022 entregada, sin alterar opciones científicas.
El par normal pasó ambos órdenes en el clon, logs
`l7_r4_lxml_v7_fmi_pyfmi_first_091447.log` y
`l7_r4_lxml_v7_fmi_fmpy_first_091447.log`, salida 0. La copia con relink pasó
también ambos órdenes, `l7_r4_lxml_relink_real_fmi_r2_092540.log`, salida 0:
ambos motores devolvieron 15 puntos/filas; PyFMI registró final 1,000 y
FMPy ejecutó con `stop_time=1.0` solicitado, sin registrar aquí su último tiempo.

Use una ruta corta para la copia de calificación. La primera copia muy
anidada devolvió «The filename or extension is too long» al cargar una extensión
de Assimulo; se conserva `l7_r4_lxml_relink_real_fmi_091702.log`, salida 1.
Una copia nueva en `dist/lxr`, con el mismo ZIP y rueda, resolvió esa carga.
No se modificaron binarios, solver, DLLs del sistema ni políticas Windows para
repetirla. No se afirma compatibilidad con toda profundidad de ruta Windows.

## Avisos y entrega de materiales

Conserve los textos de licencia y avisos de cada componente. La fuente GNU
libiconv/libcharset declara LGPL-2.1-or-later; es distinta de win-iconv MIT y de
los términos del frontend lxml. El archivo completo de fuentes también
contiene el programa iconv y documentación con sus propios textos GPL; ello
no describe por sí solo los binarios incorporados a los dos PYD.

Al entregar una reconstrucción, mantenga vinculados su manifest y hashes con
las fuentes exactas, modificaciones, recetas, configuración y procedimiento
de sustitución correspondiente. Esta guía describe el mecanismo técnico y su
evidencia pendiente. La suficiencia del mecanismo de entrega y las decisiones
de redistribución requieren su revisión específica; el documento no constituye
una aprobación jurídica.
