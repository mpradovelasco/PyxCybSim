# L7-R3 · Procedencia y alcance del stack matemático y PDF de RC6

Inspección a 2026-11-15. La revisión de build RC6 es
`224312803c02b3e432b9766700a3c6b23b5162f2`. Se recalcularon las
huellas D1 `fa72d27e4dee18fdc0c442db58390bb41118f4b635e1dc1b1823115980ef3407`
y D2 `717db1698aae45dd14f1d70ca1f4eff23c087c5f88ecffe6a9de08085234dcd3`.
Las huellas identifican exactamente los archivos probados en R2. Los
comandos de R3 solo leen ambos artefactos. El índice se conserva en
`rc6-native-exact-evidence.json`, SHA-256
`7bd3089c927ef8cf2fed74929664a27c3812fadf7563c92b3dd7698a27150560`.

## Identidad y prueba de compilación

| Objeto entregado | SHA-256 exacta y cadena |
| --- | --- |
| `app/py_mini_racer/mini_racer.dll` | `9a63534671beffc351e025b8a53b4cfd95c172841b1b8b1cc99b40c9dc706b37`. Rueda MiniRacer 0.14.1 Windows x64 `4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1`. Publicación PyPI con atestación de origen de `95b89887e74103a91747bca45a1e35ff0e1b81c3`, workflow `build.yml`, job `62109179520` del 1 de febrero. La receta release x64 enlaza V8 monolítico en la DLL, apuntando a `branch-heads/14.4`. El V8 cargado informa 14.4.258.23, etiqueta de referencia `d75d178c137447df1a3e8830eae86b0bd72b9ac6`. El log nativo devuelve 403. Falta recibo del checkout de V8, compilador, GN efectivo y mapa de enlace del job. [Rueda y atestación](https://pypi.org/project/mini-racer/0.14.1/#attestation-metadata-mini_racer-0.14.1-py3-none-win_amd64.whl) · [Receta exacta](https://github.com/bpcreech/PyMiniRacer/blob/95b89887e74103a91747bca45a1e35ff0e1b81c3/builder/v8_build.py). |
| `app/py_mini_racer/icudtl.dat` | `1cf67874b5a87a8363a86fb3f81e3cbbed54d389062dab8fb52308d5cf8c8612`, 10.822.192 bytes. Igual al blob de la rueda, y a `common/icudtl.dat` del fork Chromium ICU 77.1 `a86a32e67b8d1384b33f8fa48c83a6079b86f8cd`, fijado por V8 14.4.258.23. La igualdad de datos no prueba los parches del código estático de ICU integrado en la DLL MiniRacer. [Pin y blob de ICU 77.1](https://chromium.googlesource.com/chromium/deps/icu/+/a86a32e67b8d1384b33f8fa48c83a6079b86f8cd/common/icudtl.dat). |
| `app/PySide6/resources/icudtl.dat` | `5070de99fbd8a48378543511fb7a072f85bf36f94b4f4e1d420d54be1435d6f1`, 10.467.680 bytes. Igual al recurso en Essentials 6.11.3 y a `common/icudtl.dat` de Chromium ICU 74.2 `1b2e3e8a421efae36141a7b932b41e315b089af8`, fijado por QtWebEngine en submódulo `bcc09a68b50a40c60d8dc83f0e6b6dc872614812`. Los DLL Qt6WebEngineCore y Qt6Pdf no están en RC6. Los plugins/stubs entregados que los importan carecen de su cierre en RC6. El dato no ejecuta el código fuente ICU. Conservar el blob y su atribución. [Pin de QtWebEngine/Chromium](https://code.qt.io/cgit/qt/qtwebengine-chromium.git/plain/chromium/DEPS?id=bcc09a68b50a40c60d8dc83f0e6b6dc872614812) · [Blob de ICU 74.2](https://chromium.googlesource.com/chromium/deps/icu/+/1b2e3e8a421efae36141a7b932b41e315b089af8/common/icudtl.dat). |
| `app/pypdfium2_raw/pdfium.dll` | `42d87f68957d745ce9377dfb1d8d63691e19082a7ec29ff421d22779d3142b29`, 7.835.648 bytes. Rueda Windows x64 `74d1bace34fb01c660d0b64344d5a4b7d276942b7c6623c88ab59ea21c5acfbd` coincide byte a byte con D1. Publicación pypdfium2 5.15.2 sourcebuild y SLSA verificada en R1 para esa huella y commit del wrapper `03134b8716ca8791cefedb3ed7e3db12bbe865dd`. Job Windows sourcebuild `129240809321`, 9 de noviembre. Pin PDFium 8149, rama inspeccionada `6688c576fd851f4159c6fae39396da50939de110` del 6 de noviembre. El metadato binario informa `159.0.8149.0`, `sourcebuild-toolchained`, `flags=[]`, `hash=null`. La receta fija `pdf_enable_v8=false`, `pdf_enable_xfa=false`, `pdf_is_standalone=true` y selecciona parches Windows del commit citado. El log de build 403 deja el checkout y mapa de enlace locales sin recibo directo. [Receta exacta](https://github.com/pypdfium2-team/pypdfium2/blob/03134b8716ca8791cefedb3ed7e3db12bbe865dd/setupsrc/build_toolchained.py) · [Job y matriz](https://github.com/pypdfium2-team/pypdfium2/actions/runs/42640517128/job/129240809321) · [Rama oficial PDFium](https://pdfium.googlesource.com/pdfium/+/6688c576fd851f4159c6fae39396da50939de110). |
| ICU de código en PDFium | El DEPS de ese commit fija `a0ea93436c528ca316a6e698e483e258839101a5`, que declara **78.2**. `core/fxcrt/BUILD.gn` incluye `//third_party/icu:icuuc`. Es un tercer objeto. El texto exacto no tiene copia íntegra en RC6 y se preparó para acompañar el candidato. La presencia de un texto de licencia en la rueda no identifica por sí sola el ICU compilado. [Pin PDFium](https://pdfium.googlesource.com/pdfium/+/6688c576fd851f4159c6fae39396da50939de110/DEPS) · [Enlace GN](https://pdfium.googlesource.com/pdfium/+/6688c576fd851f4159c6fae39396da50939de110/core/fxcrt/BUILD.gn). |
| `mathjax-svg.js.gz` y contornos | Gzip `59be6dce3f379a0d0c7878a83fd812f7c0dc565ebfb45d1db20718feb34b0150`, descomprimido `0bfa3b3f08a931c6af0eb4a5d4239352846aa15d87a590d976b058e7fd28d98f`. Los tarball MathJax 4.1.3 y STIX Two SVG 4.1.3 coinciden con SHA-512 fijado. La etiqueta pública de MathJax-src fija `fb987178c2d279a99b0db5ea02e751691703955e`. npm identifica `MathJax-fonts@b3b77f655ed2d9009078301626e27b56dcfa90d9`, repositorio que devuelve 404 sin acceso. Su archivo def declara cinco OTF. Los correspondientes cinco OTF oficiales en `744a22a4dd626cd14d75728aef34fc8ad7c85db0` (STIX 2.13 b171) son referencia cotejada, no atribución de sus bytes como insumo exacto de aquel job. Los WOFF2 derivados de referencia llevan copyright STIX/OFL y versión propia 1.0.0. D1 entrega tablas SVG, Apache para código y OFL-1.1 para contornos con aviso propio, no los archivos OTF/WOFF2. [MathJax-src 4.1.3](https://github.com/mathjax/MathJax-src/tree/fb987178c2d279a99b0db5ea02e751691703955e) · [Generador no disponible](https://github.com/mathjax/MathJax-src/issues/973) · [STIX Two 2.13 b171](https://github.com/stipub/stixfonts/releases/tag/v2.13b171). |

## Avisos y exposición

| Aviso, publicación, versión fija según proveedor | Código, entrada y exposición RC6 | Disposición |
| --- | --- | --- |
| CVE-2026-121113, 03-11, Chrome 157.0.8103.38 | JPEG malformado en PDFium. Ruta alcanzable al rasterizar un PDF capturado. El cambio `4150fb564e0d83109f33a06385d22bb13cc3cd97` aparece en la ascendencia del pin 8149. [CL 159210](https://pdfium-review.googlesource.com/c/pdfium/+/159210). | Parche **verificado en la rama fuente del proveedor**. La rueda y el DLL de RC6 corresponden al release 8149. **UNKNOWN / REQUIRES EVIDENCE** para el checkout de compilación completo debido a `hash=null`/403. No se ejecutó el reproducer. |
| CVE-2026-121166, 03-11, Chrome 157.0.8103.38 | Type confusion en `CJS_Global::EnumProperties`. El código JS queda fuera por los flags de compilación, la rueda declara `flags=[]` y la ruta de Workbench omite inicialización de formularios. `cce5c5ed801f54cadb5b039d98ed43804994764c` también está en 8149. [CL 158890](https://pdfium-review.googlesource.com/c/pdfium/+/158890). | **NOT APPLICABLE — EVIDENCED** para la entrada del producto en el build sourcebuild con JavaScript desactivado. |
| CVE-2026-121179, 03-11, Chrome 157.0.8103.38 | Foco interactivo de formularios. El visor Workbench no inicializa formularios ni recibe eventos de foco. Prueba por llamada directa `PdfDocument(body)`, `draw_annots=False` y `may_draw_forms=False`. Fix `0a21f66dd0c665dc4d6dbdafc150e93528cb0020` en 8149. [CL 159451](https://pdfium-review.googlesource.com/c/pdfium/+/159451). | **NOT APPLICABLE — EVIDENCED** al visor. El API directo opcional conserva sus exportaciones de formulario y su evaluación separada. |
| CVE-2026-121031, 03-11, Chrome 157.0.8103.38 y CVE-2026-126901, 11-11, Chrome 157.0.8103.78 | Frames de la extensión Chrome PDF y descarga del wrapper Chrome `pdf/pdfium/pdfium_page.cc`, respectivamente. El visor llama al PDFium autónomo mediante `pypdfium2`, toma páginas por índice y transmite píxeles. Ausentes extensión, frames y `PDFiumPage::GenerateThumbnail` de Chromium. [CL 8503978](https://chromium-review.googlesource.com/c/chromium/src/+/8503978) · [CL 8694663](https://chromium-review.googlesource.com/c/chromium/src/+/8694663). | **NOT APPLICABLE — EVIDENCED**. |
| CVE-2026-78899, 25-08, Chrome 152.0.7977.65 | Wasm, `call_indirect`, búsqueda de módulo y compilación anidada. Backports M144-LTS de septiembre `cef603d1017e088fb173992c5bc3b245f0be503f` y `4bc95cf0929b611fa78fc5c2a78524ba071f856a` posteriores a la rueda de febrero. El contexto real de MathJax verifica ausencia de `WebAssembly`. [CL 8276449](https://chromium-review.googlesource.com/c/v8/v8/+/8276449) · [CL 8276450](https://chromium-review.googlesource.com/c/v8/v8/+/8276450). | **MITIGATED — EVIDENCED / RISK DECISION REQUIRED**. La mitigación se limita a Workbench y el AppContainer. El API general MiniRacer puede habilitar otras capacidades. |
| CVE-2026-78938, 25-08, Chrome 152.0.7977.65 | Builtins nativos strict en `shared-function-info`. Fix principal `6f81b563fa9e3fde15412b0e3ab2b1e2b7e6d0d7`. El broker solo admite TeX acotado, como argumento JSON literal de función fija. No hay prueba del parche en la DLL ni del caso de prueba sobre ese intérprete. [CL 8274474](https://chromium-review.googlesource.com/c/v8/v8/+/8274474). | **UNKNOWN / REQUIRES EVIDENCE** para cualquier llamada indirecta restante. La contención sigue aplicándose. |
| CVE-2026-79236, 25-08, Chrome 152.0.7977.65 | Compilador, invalida campos de `CheckMaps` al migrar instancias, principal `be842e713c8b12019099b2eec994f0d887ecfa2c`. Worker usa `--jitless` y no ejecuta JS de usuario. [CL 8251985](https://chromium-review.googlesource.com/c/v8/v8/+/8251985). | **MITIGATED — EVIDENCED / RISK DECISION REQUIRED** en MathJax. Sin atribuir el parche ni la mitigación a clientes nativos externos al worker. |
| CVE-2026-121082, 03-11, Chrome 157.0.8103.38 | Parser de declaraciones incluidas en funciones asíncronas/de flecha. La cadena compilada de llamada contiene función fija y datos serializados como JSON, no instrucciones de usuario. Las revisiones del tag V8 no acreditan el parche posterior. [CL 8537630](https://chromium-review.googlesource.com/c/v8/v8/+/8537630). | **MITIGATED — EVIDENCED / RISK DECISION REQUIRED** en el renderizador. Falta atribuir el patch al motor embebido y cualificar uso arbitrario de JS. |
| CVE-2026-118318, Chrome 156.0.8078.73 | Overflow de capacidad `CharString` de ICU, upstream `d37a22cb9921a76268e325fdca7d3e70a6851191` (ICU PR 4243). Fix Chromium ICU `83ffaeb85f98281e897f022d4ddc73ccd3cc1fb3` en pin 8149 de PDFium. En V8 77.1 no se comprueba el parche. Workbench limita expresión TeX a 2.000 caracteres y heap V8 a 144 MiB. [CL 8579140](https://chromium-review.googlesource.com/c/chromium/deps/icu/+/8579140). | PDFium, **verificado en fuente del pin**. Para código en MiniRacer, **MITIGATED — EVIDENCED / RISK DECISION REQUIRED**, sin demostración de todas las llamadas internas. El blob de datos Qt no incluye CharString. |
| CVE-2026-126864, 11-11, Chrome 157.0.8103.78 | `Intl.NumberFormat` de V8 y rango/dígitos de ICU; fixes ICU-23144/ICU-23539, Chromium ICU `f338a36b97f0324d780ff63e6be5198391907a5a` incluido por el pin de PDFium. La ruta Workbench no ofrece entrada JS arbitraria para formatear BigInt/decimal mediante NumberFormat. [CL ICU 8668341](https://chromium-review.googlesource.com/c/chromium/deps/icu/+/8668341) · [CL V8 8576041](https://chromium-review.googlesource.com/c/v8/v8/+/8576041). | PDFium, **verificado en fuente del pin**. MiniRacer, **MITIGATED — EVIDENCED / RISK DECISION REQUIRED** al usar el worker. El blob Qt no implementa el método de formato. |
| CVE-2026-126916, 11-11, Chrome 157.0.8103.78 | `usearch` índice CE 32 bits y bucle de FCD. Fix upstream ICU-23568/ICU-22511/ICU-23569, exactamente en el pin ICU de PDFium `a0ea93436c528ca316a6e698e483e258839101a5`. Workbench no exporta API ICU a JS/TeX. La exposición indirecta de la ICU 77.1 estática queda por evaluar. [CL ICU 8668040](https://chromium-review.googlesource.com/c/chromium/deps/icu/+/8668040). | PDFium, **verificado en fuente del pin**. MiniRacer, **UNKNOWN / REQUIRES EVIDENCE** para componentes de ICU compilados, con límites y contención existentes. |
| Aviso de inserción CSS anterior a MathJax 4.0.0-beta.7 | MathJax oficial lo corrigió en esa beta. RC6 verifica contenido de 4.1.3 exento del caso de la beta y limita paquetes a base, AMS y boldsymbol. No incluye paquete HTML. Reconstruye geometría SVG propia. [Notas oficiales](https://github.com/mathjax/MathJax/releases/tag/4.0.0-beta.7). | **FIXED AND VERIFIED** para ese aviso. El API upstream de advisories del repositorio fuente está vacío al día de consulta y no garantiza ausencia de fallos futuros. |

La consulta de boletines de noviembre obtuvo 333 identificadores y 38
registros CNA de interés. Se guardaron JSON originales y candidatos de
parche Gerrit. Entre otros casos, CVE-2026-121049 modifica `src/d8/d8.cc`
y los flags externos. El runtime Workbench no ejecuta d8 y fija de
forma explícita la ruta de sus datos. CVE-2026-126897 corrige
`MacroAssembler::Add` para ARM64, fuera del ejecutable x64. Los
resultados no permiten atribuir los demás cambios del navegador al
runtime de RC6 por la versión de Chrome. Los casos con prueba
insuficiente se mantienen como pistas de evaluación. [Boletín de escritorio 3-nov](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop.html) · [Boletín de escritorio 11-nov](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop_01744469280.html) · [Seguridad ICU](https://icu.unicode.org/security).

## Avisos exactos y decisión de mantenimiento

- Los tres textos de ICU están en `compliance-text/`. El SHA-256 del
  74.2 oficial es `17510cf7a58b4879b887ec05a45d72cf1b73544dd9ec7e72f20110ed104229ee`.
  Su copia íntegra tras normalizar finales de línea está en
  `app/pypdfium2-5.15.2.dist-info/licenses/BUILD_LICENSES/icu.txt`.
  La copia 77.1 oficial SHA-256 `451167c55c0fa447cc2d5632714f5e3c567fe4f1e1badefab2c1333852198aca`
  coincide normalizada con `app/gui/pyxcybsim_workbench/resources/mathjax/ICU-LICENSE.txt`.
  El texto 78.2 SHA-256 `e55522d81edc687a341a4411e0776e54ca654e90147f354a90458aaced4116af`
  no coincide con ningún aviso en RC6. Incorporar este aviso íntegro
  en el siguiente candidato si se reconstruye y asociar visiblemente
  la copia 74.2 al recurso Qt.
- MiniRacer 0.14.1 y pypdfium2 5.15.2 siguen siendo las últimas
  versiones Windows x64 registradas por PyPI el 15 de noviembre.
  V8 14.4.258.74, commit `2663b0c67781384f4a0fcc9c31fc8f67707e43f9`,
  incluye el backport wasm pero fija aún el mismo ICU 77.1, y no se
  acredita como solución a todos los boletines actuales. Antes de
  promover un sucesor, fijar el checkout V8 e ICU, registrar GN y
  enlace efectivo, verificar hashes y repetir el corpus nativo,
  contención y la aceptación exacta.
- Para PDFium se necesita un receipt del checkout exacto, configuración
  y mapa de dependencias de compilación en Windows para cierre
  de procedencia. Conservar avisos y parches sourcebuild. El visor
  toma bytes de PDFs seleccionados y usa un proceso hijo con límites
  y barrera de E/S de Python. El AppContainer pertenece al worker
  MathJax. Las tres correcciones principales están en la rama fuente
  8149 antes del build de la rueda publicada.
- STIX necesita confirmar la revisión de los OTF originales que el
  productor empleó, o recibir una identificación firmada del
  generador. El archivo npm y la huella instalada sí identifican
  exactamente los contornos distribuidos.

## Recibos locales

Comandos a través de `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py`.
Inspección de fuente y binarios sin alterar RC6, sin llamadas cloud.

| Operación | Recibo y resultado |
| --- | --- |
| Colección de ruedas publicadas, fuente y metadatos primarios | `l7_r3_native_primary_221715.log`, salida 0. Descarga de logs nativos MiniRacer 403 y trazas de datos preservadas. |
| Árboles fuentes, Gitiles, commits restaurados y hojas de avisos | `l7_r3_native_details_221925.log`, `l7_r3_native_links_222324.log`, `l7_r3_native_patches_222504.log`, salida 0. PDFium job logs 403 y repo fuentes MathJax-fonts 404. |
| Datos ICU exactos y verificación contra ZIP congelado | `l7_r3_native_icu_222641.log`, `l7_r3_native_exact_222824.log`, salida 0. Ambos .dat coinciden byte por byte con su objeto upstream. |
| Avisos recientes, revisiones públicas y ámbitos | `l7_r3_native_recent_223106.log`, `l7_r3_native_recent_changes_223335.log`, `l7_r3_native_icu_patches_223534.log`, salida 0. |
| Avisos ICU y comparación con el producto | `l7_r3_native_notices_223212.log`, `l7_r3_native_notices_all_223712.log`, salida 0. Los índices identifican exactamente las coincidencias y la copia 78.2 nueva. |

Conservar estos recibos como evidencia de RC6. Si RC7 retiene las mismas
ruedas y assets, verificar sus bytes antes de reusar estas filas.
