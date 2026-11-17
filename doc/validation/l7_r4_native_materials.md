# L7-R4 · Fuentes, licencias y correspondencia nativa

Estado a 17-11-2026: **correspondencia técnica RC9 y materiales de entrega
conciliados; interpretación jurídica pendiente**. RC9 está construido desde
`6df0980` y su aceptación instalada terminó con salida 0. Este documento
mantiene los resultados de procedencia y entrega de fuentes. La
[calificación R4](l7_r4_release_qualification.md) registra la construcción,
seguridad, proveedores y aceptación del producto. Las identidades RC9 se
registran separadas de los hashes, recuentos y pruebas históricos de RC8.

La capa afectada es empaquetado, integración nativa y evidencia de distribución.
Se preservan modelos, declaraciones, unidades, tiempo, solver, observables,
datasets, métricas y fronteras de runtimes externos. La adición del aviso
SuperLU_MT no cambia su solver. La reducción Qt y la retirada del fallback
OpenGL son decisiones expresas del autor sobre el conjunto nativo disponible.
La reconstrucción V8/ICU autorizada conserva la API Python y el frontend del
renderer. Los sucesores V8/ICU y lxml con MSVC 14.44 ya tienen build/export y
calificación de componentes con salida 0, incluido relink GNU libiconv.
Los exports intermedios se conservan con su alcance original. Los apartados
de preparación describen su estado en ese momento; la selección entregada es
Math V4/lxml V7 y la correspondencia RC9 al final. El resultado y hashes del
dossier final se registran en la calificación R4, evitando que un documento
incluido en él dependa de su propio hash ZIP.

**TECHNICAL LICENSING MATERIALS COMPLETE** significa que las identidades,
fuentes, modificaciones, recetas, avisos, información de reemplazo y mecanismo
de entrega del candidato final están preparados y conciliados. No requiere
una aprobación jurídica formal para cerrar el trabajo de ingeniería R4.
**LEGAL INTERPRETATION PENDING** identifica las preguntas jurídicas concretas
que se conservan al final. Ninguno de esos estados autoriza publicación.

## Referencia congelada y alcance histórico

RC8 procede de `b406ed87fc9d966a9b79a6abd2b1882f8c10b6ae` y permanece
inmutable junto a su dossier v2.

| Referencia RC8 | SHA-256 |
| --- | --- |
| D1 portátil | `0cd6e012335ba164317d77e99a20b8d91f727f579670c5f1bf908b453bed782e` |
| D2 instalador | `c518bfdb589789c6b173aab9fc9b66ff997967aefd030d7ebf103f8f4d237c27` |
| `source-compliance-v2.zip` | `9987c81f5034e7418395ec86e1c31cb5248763c00effdcb6858556b5d4221e10` |

La comprobación de referencia salió 0 en
`notes/agent-runs/2026-11-16/l7_r4_reference_artifacts_093550.log`.
El dossier v2 tiene 108 materiales y 111 entradas ZIP. La inspección R4
contrastó su índice interno con el local. Los informes
[R1](l7_r1_native_redistribution.md) y [R3](l7_r3_native_compliance.md)
conservan su alcance anterior: sus fallos, límites y pruebas no se borran ni
se convierten en resultados del candidato siguiente.

Los recibos y matrices operacionales de R4 se conservan bajo
`dist/l7-r4-licensing/` y `dist/l7-r4-native-provenance/`. Este documento
promueve sus hechos estables y sustituye sus recomendaciones anteriores
cuando una decisión posterior del autor cambió la selección. El nuevo dossier
debe mantener identificados los materiales históricos y los del candidato
final; una referencia histórica no se presenta como recibo actual.

## Qt, PySide6 y Shiboken

La opción de distribución elegida sigue siendo **LGPL-3.0-only**. Las ruedas
oficiales de origen son PySide6 Essentials y Shiboken 6.11.3 para Windows
amd64/ABI3. No se incorporan Addons ni QtWebEngine.

| Insumo | Identidad |
| --- | --- |
| Rueda PySide6 Essentials | SHA-256 `ea61687d2c27f8cc7a851c259481be1001dbffa3bebacea4491d9905e7a5d0cf` |
| Rueda Shiboken | SHA-256 `1d38919492d08417b7579ad077bc81110d05183d21eb21d66316bc556140a8a3` |
| Qt completo 6.11.3 | Archivo fuente SHA-256 `ad0112f2aef1b94b42a7ab653cebda2f7fc9ba88ef509ec456b17be80b0bfdab` |
| Qt for Python 6.11.3 | Archivo fuente SHA-256 `050819cb05e14d6689f42b56e4fa9c8ff63be2bb339e0c094c45b990b7cabde1`; commit `c76f06aa6ca36abbccdf211c6ea24c34d71ee43f` |
| Supermódulo Qt del build | `3bc7aa8942d31739ac6ef48c460ad9d4f66153ec`, con los pins de sus submódulos archivados |

Se conservan los [archivos oficiales Qt](https://download.qt.io/official_releases/qt/6.11/6.11.3/single/)
y [Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.3-src/),
sus hashes, los textos LGPLv3/GPLv3 y las recetas del productor. El archivo
completo de fuentes es un **superset declarado** del subconjunto distribuido;
no significa que todos sus módulos o licencias sean parte del payload.

R4 recuperó la [integración oficial Coin 1792649189](https://testresults.qt.io/coin/integration/pyside/pyside-setup/1792649189),
ref `refs/builds/qtci/6.11.3/1792649188`. La configuración Windows x64
MSVC2022 y los trabajos de dependencias registran flags efectivos, árboles
fuente, compilador y órdenes de compilación. El build PySide usa árbol
`64fb7c89f48acf50e04c99a4c57d13f03d9304a8`, MSVC 14.44.35207, Python 3.10,
Release, standalone, unity, limited API y rutas cortas. Las fechas de generación
concuerdan con los `_config.py` entregados.

El trabajo QtBase reutilizado identifica commit
`b21f6a785516e898388cda2fe5d3e7dacd6d4b7d`; el tag final identifica
`138f955f0b5e50e4a6c2ee1e78a2279db52ae9e3`. **Ambos tienen árbol fuente
idéntico** `2cddbe6776b1d3cb254db2005737a7d897769eb6`, según Coin y la
[API Git oficial](https://api.github.com/repos/qt/qtbase/git/commits/138f955f0b5e50e4a6c2ee1e78a2279db52ae9e3).
Se distinguen identidad de commit e identidad de contenido; no se inventa un
parche para reconciliarlas. QtSvg usa commit
`f5d99721911e4a1989965a087813cf1277519bc6`, árbol
`182cab5e06edce7c20f0e0e940bb334429fc302b`.

Los logs PySide/QtBase/QtSvg preparados tienen, respectivamente, SHA-256
`9fb90d8950fc3fcdb9c692b3a4230abc7efcaf805f6e4aaab7e188fd5ad15431`,
`d34e1941fa297255854050399aa73f29cfcfe7f240650123bc5846a3342b5df8` y
`bbda0e8cd014f55a5b05a73d5d15ba75597b290ddb2d32e7024e143b863c042d`.
Las órdenes QtBase registran Ninja Multi-Config, Debug/RelWithDebInfo y selección
de bibliotecas integradas. Se extrajeron además 21 archivos de receta CI y
459 materiales de avisos de fuente, con 91 `qt_attribution.json` y cero
referencias `LicenseFile` sin resolver.

El log no publica hashes de las ruedas finales y los contenedores de artifacts
consultados devolvieron 404. No se afirma atestación criptográfica de rueda a
job ni reproducción independiente byte a byte. Sí se conserva el origen oficial
de las ruedas, sus hashes y los registros primarios de fuente/configuración.
La ausencia de un formato particular de recibo no anula esa evidencia.

### Selección autorizada para el candidato correctivo

El builder conserva Core/Gui/Widgets/Svg/Test y grupos de plugins
`iconengines`, `imageformats`, `platforms` y `styles`. Excluye QML/Quick,
Designer, Network, Xml y sus módulos y herramientas dependientes; tampoco
entrega TUIO, teclado virtual ni `qpdfimageplugin`, cuya dependencia Qt6Pdf
queda fuera de la selección. Se retira el dato ICU propio de PySide no usado.
`qt_product_selection` en `BUILD-PROVENANCE.json` registra cada archivo
retirado con path y hash; los bytes de las bibliotecas retenidas no se parchean.

La prueba ordinaria sobre una copia nueva y verificada de RC8, ya sin
`opengl32sw.dll`, contó 1.950 retirados y 36 PE Qt retenidos; su cierre PE y
recorrido funcional terminaron en salida 0 en
`l7_r4_qt_without_mesa_functional_104909.log`. Es evidencia diagnóstica de esa
copia, **no calificación del futuro RC9**. La calificación posterior RC9
incorporó su inventario efectivo y pasó en Windows Sandbox sin GPU, incluidas
QtSvg, PDF, Light/Dark y escalas 100/125.

Las instrucciones de reemplazo mantenidas están en
[`REPLACING-QT.md`](../../REPLACING-QT.md). El receptor puede sustituir conjuntos
compatibles de bibliotecas discretas y metadatos, sin reconstruir PyxCybSim.
Debe conservar ABI Python/Windows x64, coherencia PySide/Shiboken/Qt y QtSvg.
Las [instrucciones Qt Windows](https://doc.qt.io/qt-6.11/windows-building.html)
y [Qt for Python Windows](https://doc.qt.io/qtforpython-6.11/building_from_source/windows.html)
complementan las recetas exactas. La prueba de sustituibilidad y la entrega de
fuentes son evidencias distintas.

## PyFMI, Assimulo y la clausura estática

Se mantienen componentes LGPL discretos y reemplazables. El inventario final
debe mapear las extensiones recompiladas a sus fuentes y parches; sustituir
solo el DLL FMI separado no actualiza la biblioteca FMI estática de PyFMI.
PyFMI y Assimulo usan LGPLv3. FMI Library mantiene BSD-3-Clause, Expat MIT y
minizip/zlib su licencia zlib; el enlace estático no elimina sus avisos.

| Componente | Fuente, origen y modificaciones |
| --- | --- |
| PyFMI 2.22.0 | Conda `np2py312hb91199c_0`, paquete `d0912e77807a50d137a2074fd9389904ea0d7c9e8da1a65805c815790d2f2596`; [fuente](https://github.com/modelon-community/PyFMI/tree/PyFMI-2.22.0) `fc4fb27e62364a7a2e9acbb93176f2e23d29f706b85247d887738862e5ad0c1f`. Receta, variantes y cambios efectivos `no_distutils.patch`/`static.patch` preparados. El builder registra eliminación de setup.cfg, Cython/NumPy, flags y recompilación de las 15 extensiones. |
| FMI Library 3.0.4 y Expat 2.10.0 | Fuentes `99bb1381f67fbc521faf8229ddeb9ae47aaa9d764989dcbc9af296ec565cd34f` y `c624ba2998fc65df1163a49641ff3f9ab73138b11641d92c86bee0fb01b1bc7f`. Se compilan la biblioteca compartida y la estática, con la selección Expat explícita y el parche de paths de archivo. [FMI Library](https://github.com/modelon-community/fmi-library/tree/3.0.4) · [Expat](https://github.com/libexpat/libexpat/releases/tag/R_2_10_0). |
| Backport minizip de R4 | `packaging/patches/fmilib-3.0.4-minizip-zip64.patch`, SHA-256 `4f2cbfef04069a0b68eb740a7dbf84821c9e319664e5bc7b1901c8d4ff8e5a0c`. Derivado de [4c94e39f](https://github.com/madler/zlib/commit/4c94e39fc37017055d6fa8b1b3c7f49775c6f592) y [31881fd2](https://github.com/madler/zlib/commit/31881fd238a89904582e2d45f54343f0f2dbbb45), limitado al lector Zip64. Sus parches originales, hashes y comparación de funciones están preparados. Conserva ABI zlib 1.3.1/minizip, NOUNCRYPT, Expat y el parche de paths; los outputs del candidato corregido deberán identificarse por separado de RC8. |
| Assimulo 3.6.0 | Conda `py312h5d292b3_0`, paquete `62f2bb2ec8531d1e91e581c88094e5ce50a1fa195077e3902ef38c3f3ceb7110`; [fuente](https://github.com/modelon-community/Assimulo/tree/Assimulo-3.6.0) `d1fc9fa1bb2921290de014dcda1fa04cdb85c1be613df225e75bbb5ed4e06ae4`. Receta Windows, entorno/variantes y `link.patch`/`no_distutils.patch` preparados. |
| SuperLU_MT 4.0.1 integrado en Assimulo | Tag resuelto a `1300aec2a46327ecdd34fc7460d56e86e5431f79`; [archivo fuente fijado](https://codeload.github.com/xiaoyeli/superlu_mt/tar.gz/1300aec2a46327ecdd34fc7460d56e86e5431f79) `eff4a0860441e12ed3d07821d60089eac526036602446508aee567844c4bc07c`. La receta compila la biblioteca OpenMP estática y el `radau5ode` de RC8 contiene sus paths y cadenas de algoritmos. Su aviso BSD-3-Clause faltaba en RC8; se añadió la copia íntegra de 1.684 bytes, SHA-256 `5ae57ff762cfa3a25d10f8fe88dcc861194a35e8753a5877fce0828a3b02f915`, para el nuevo payload y dossier. |

Assimulo incluye DASP3 LGPLv3 y GLIMDA LGPL-2.1-or-later; esta última permite
la opción posterior LGPLv3 usada en el expediente. Sus fuentes y avisos están
dentro del archivo Assimulo. Se conservan también Hairer, ODEPACK y ODASSL.
SUNDIALS, BLAS y LAPACK mantienen sus identidades/licencias separadas. No se
añaden las bibliotecas SuiteSparse GPL excluidas ni R/rpy2 al producto.

La receta PyFMI usa VS 17 2022 x64, CMake Release,
`FMILIB_BUILD_TESTS=OFF`/`FMILIB_EXTERNAL_LIBS=OFF`, NumPy 2.5.4 y el Cython
fijado. La compilación del wheel enlaza `fmilib` estático y `shlwapi` con
`FMILIB_STATIC_LIB_ONLY`. Toda modificación fuente y script efectivo debe ir
con el candidato que la usa, incluida la clausura permisiva integrada en una
biblioteca LGPL. Los receipts R3 de sustitución PyFMI/Assimulo y uso de ambas
rutas FMI conservan su alcance histórico. Un reemplazo nuevo requiere probar
FMPy y PyFMI separados y en ambos órdenes con la FMU conocida, preservando los
inputs y contratos científicos.

## PDFium y pypdfium2

Se conserva la rueda pypdfium2 5.15.2 SHA-256
`74d1bace34fb01c660d0b64344d5a4b7d276942b7c6623c88ab59ea21c5acfbd` y su DLL
`42d87f68957d745ce9377dfb1d8d63691e19082a7ec29ff421d22779d3142b29`.
El [job oficial Windows 129240809321](https://github.com/pypdfium2-team/pypdfium2/actions/runs/42640517128/job/129240809321)
y el artifact `13687150011`, SHA-256
`c71d401bb80a919e43abeddf54697371c3ef80503e5ab0f5bfc00d9d1abf15e2`, enlazan
la rueda y DLL exactas. La revisión del workflow
`03134b8716ca8791cefedb3ed7e3db12bbe865dd` es distinta del checkout efectivo
del wrapper, `a618c900bc03ab071e5ee8aea3c196a935cfa8a7`; se conserva la fuente
de este último (`9ffe9f7e9fa2e11fcb61803b8b6311121ea9637e93d2ad3bd30c017daf4535a7`).

El job sincroniza `origin/chromium/8149` el 9 de noviembre. El head público
`6688c576fd851f4159c6fae39396da50939de110`, fechado el día 6, y el historial
registrado no ofrecen otro candidato posterior previo al build. Se deriva
explícitamente esa revisión; no se afirma un `git rev-parse` ni un checkout SHA
criptográficamente atestado. La [fuente PDFium preparada](https://pdfium.googlesource.com/pdfium/+archive/6688c576fd851f4159c6fae39396da50939de110.tar.gz)
tiene SHA-256 `6fabfde1234b456251d8035fd9783325517a9e08e38560901dbe2494e9f4c0a1`.

Se conservan `use_resources_rc.patch`, `build.patch`, transformaciones de
headers/librería compartida y las flags GN efectivas: release, standalone,
no componente, V8/XFA/Skia/partition allocator desactivados. El productor usa
Clang `llvmorg-24-init-14453-ge063be79-1`, MSVC headers/libs 14.51.36231 y
SDK 10.0.28000.0. ICU 78.2 está fijado a
`a0ea93436c528ca316a6e698e483e258839101a5`, archivo fuente
`18c88585dbad8998201e919d933f9d85c4e5ec1a23e245412e42f81dc2fdf9c7`.
Los doce árboles DEPS y el árbol PDFium cubren los 1.167 paths C/C++ observados,
sin ausentes. El conteo no demuestra hashes de contenido compilado ni abarca
assembly NASM, headers, generadores o el `.rsp` final no publicado.

La revisión independiente de correspondencia R4 acepta esa cadena y sus
límites como base técnica para conservar el componente; no exige un rebuild
especulativo. El wrapper conserva Apache-2.0/BSD-3-Clause y los avisos PDFium,
ICU y terceros aplicables. Los contenedores binarios del job se retienen como
investigación; el dossier fuente incorpora sus hashes/registros, las fuentes,
recetas y avisos, sin redistribuir accidentalmente otra rueda de investigación.

## V8/ICU: reconstrucción fijada y calificada

El comienzo de esta sección identifica el **export intermedio con CRT 14.40**,
conservado como evidencia histórica. El apartado «Build V4 con insumos MSVC
14.44» identifica el sucesor realmente incorporado en RC9; los recibos y
versiones del intermedio no se atribuyen a ese sucesor.

El frontend Python de MiniRacer 0.14.1 conserva la rueda Windows original
`4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1`.
Su fuente es `95b89887e74103a91747bca45a1e35ff0e1b81c3`; los diez módulos
verificados difieren del tar sólo por LF→CRLF en la rueda, con RECORD válido.
El frontend C++ usa esa misma base más el patch compatible explícito descrito
abajo. El DLL histórico RC8 y su referencia
V8 14.4.258.23 no constituyen evidencia del checkout efectivo del productor:
el job nativo previo devuelve 410 y la receta usaba una rama móvil. Esa
limitación histórica no se acepta como recibo del binario correctivo.

La receta versionada `tools/agent/build_math_native.py` fija:

| Insumo | Identidad verificada |
| --- | --- |
| V8 15.7.112.43 | `307108153d1e35e6e74528ee55f97b0cd59bf182`; [fuente](https://chromium.googlesource.com/v8/v8/+archive/307108153d1e35e6e74528ee55f97b0cd59bf182.tar.gz) `9709950a3e58318530fcd718d61b24fe566a96f862bf358d316435bd66001b12` |
| ICU 78.2 seleccionado expresamente | `c670d124c9b6aa92c0b492cf543808300e0e6103`; [fuente](https://chromium.googlesource.com/chromium/deps/icu/+archive/c670d124c9b6aa92c0b492cf543808300e0e6103.tar.gz) `84a1741c24bc4d9c6c83fc5be6d2a7e23646407c29bb1f8e04eb7118770c587b` |
| Frontend MiniRacer | Archivo fuente fijado `9e4b2e23e8bd8e9ba47fbe5e799c31934c275bd2b7997f4ef8ac998cb4f5bd87` |

La selección ICU sigue el DEPS de Chrome 157.0.8103.78, porque el DEPS
independiente de V8 todavía apunta a ICU anterior a las correcciones. La
auditoría estática relaciona 36 CVE del alcance, 43 commits y 84 blobs oficiales
coincidentes; no es una garantía sobre todos los avisos históricos o futuros.
El grafo incluye Temporal/ICU4X: se inventariaron 45 paquetes Rust externos,
14 componentes stdlib y dos allocator, separando macros/host del runtime;
RustSec fijado y avisos upstream se conservan con sus límites.

La configuración efectiva es V8 monolítico compartido x64, release, Clang,
startup data integrado, `symbol_level=1`, sin remoteexec/siso. Se verifican
HEAD/estado tracked de doce repositorios, 6.399 archivos fuente, hashes del
frontend, adaptador, herramientas y SDK. Se usó LLVM
`llvmorg-24-init-7747-g62397f8b-67`, Rust snapshot
`1edd55dcfcd573872c727fa3e086369a71661ee0`, MSVC headers/libs 14.40.33807
del Build Tools existente y SDK NuGet 10.0.28000.2270 extraído en caché aislada.
El adaptador invoca `VsDevCmd -winsdk=none`; no instala SDK/VS ni cambia
registro, ACL o el om_env original.

El patch `packaging/patches/mini-racer-0.14.1-v8-15.7.patch`, SHA-256
`ec12801c96c6c099cc4f9e011052068d0bab0a1384abc269f1177f650d8bed07`,
adapta tres archivos: aliases UTF8 equivalentes, DataV2 con IsValue antes del
cast y descarte explícito de un future ya descartado. Conserva excepciones,
vida del temporal y cancelación, sin añadir otra espera/get. Los fallos reales,
la variante previa del patch y las transiciones cerradas de caché se conservan.
El cotejo final distingue 6.396 archivos idénticos a archivos oficiales, tres
modificaciones explícitas base+patch y 813 entradas generadas: cero ausentes
o diferencias no explicadas.

`dist/r4math` quedó congelado tras Ninja salida 0 y export independiente salida
0. Sus objetos son:

| Objeto | Bytes | SHA-256 |
| --- | ---: | --- |
| mini_racer.dll | 33.726.464 | `0200fafda0192af995cf03a1913fadd5f203d8649b73e627eabc63dbc670d607` |
| icudtl.dat | 10.824.576 | `e1ed8f674bb8449731b79cae956042da59f9ecbd37c8d3f86586a22b4836e5b2` |
| BUILD-PROVENANCE.json | — | `8c1b6ed49b39598cccc9804713543bf088bb54a8c88460a20883c5267aacf1ab` |

El dato coincide con el blob ICU fijado. El recibo distingue receta de
compilación `465f0b46...` de export `75e11543...`; la segunda sólo amplió
metadatos/licencias sin recompilar ni cambiar los objetos. La receta futura
usa dos `gclient --revision` para fijar el ICU principal sin crear una copia
anidada innecesaria; las recetas realmente usadas se entregan separadas.
No se afirma reproducibilidad binaria independiente.

El export contiene 151 archivos de avisos/materiales como superset conservador,
no 151 textos jurídicos distintos ni prueba de que todos sus componentes se
enlacen. GN, comandos, `.rsp`, inventarios y PDB identifican bibliotecas y
miembros con contribuciones finales; COMDAT no se suma como bytes distintos.
Se retienen libcmt/libvcruntime de MSVC y libucrt/soporte del SDK; oldnames no
presenta contribuciones positivas, y los import libraries pueden aportar sólo
thunks/metadata. Los hashes/orígenes exactos están en
`LINK-LIBRARY-PROVENANCE.json`, con las cuestiones Microsoft en su matriz.
Las actualizaciones del sistema no reemplazan el CRT enlazado estáticamente:
su servicing requiere revisar la familia real y reconstruir cuando proceda.

Compiler-rt aporta ocho miembros con contribuciones positivas de
`clang_rt.builtins-x86_64.lib`, cotejada byte a byte con el paquete LLVM oficial.
Se entrega su subtree fuente de 4,9 MB en
`62397f8b3c3986f54187ce08f00b3448ea1f8880`, licencias y receta tools/clang
`47fbf574...`; sus dos cherry-picks no tocan compiler-rt. El commit sintético
`86922d...` que informa el compilador no se presenta como archivo público ni
como commit regenerado aquí. No se redistribuyen .lib/SDK/compiladores en el
dossier fuente.

La DLL mantiene AMD64, cabeceras OS/subsystem 10.0 y los mismos 30 exports C.
Los seis imports nuevos son APIs Microsoft anteriores a Windows 10, sin
nuevas DLL; esto es evidencia estática, no prueba de cada versión Windows.
La integración en el clon preservó el om_env original. El bloque focal real
terminó con 149 passed, una deselected y una warning, incluyendo corpus
MathJax, en el log `pytest_sandbox_tests_test_build_math_native.py_tests_test_l7_portable_resources.py_tests_test_release_candidat_122603.log`.
Unicode/call/callback y cuatro tests upstream pasaron con la pareja exacta en
`l7_r4_mini_racer_positive_wheel_fixture_123229.log`; el primer FAIL del fixture
tar/LF se conserva y no motivó cambios del frontend instalado. La receta
futura tiene once tests offline PASS en
`pytest_sandbox_tests_test_build_math_native.py_123527.log`. La calificación
del candidato instalado y su AppContainer permanece en los recibos propios
del workflow final.

### Build V4 con insumos MSVC 14.44

La referencia intermedia anterior conserva sus bytes y límites. El sucesor
`dist/r4math-v4` se compiló con el manifiesto de 29 paquetes y el lock
`2ea3298e…`. Ninja terminó 0; el primer export falló al no normalizar las
rutas PDB sintéticas de `vs-adapter`. Se corrigió exclusivamente el exportador
en `834782f9598d9568794c79d1cc1a5820d68d0743`, con 37 pruebas focales,
salida 0. Se conservan el fallo y sus logs. La nueva ejecución
`--phase export` terminó 0 en 65,094 s, sin recompilar ni alterar DLL/datos:
`l7_r4_math_v4_metadata_export_020207.log`, del 17 de noviembre.

| Material V4 | SHA-256 |
| --- | --- |
| DLL, 33.731.072 bytes | `c8b6cd878bd62b23e6601192f7ed30a5aa383a347381a3d38e50864c9da7189f` |
| ICU, 10.824.576 bytes | `e1ed8f674bb8449731b79cae956042da59f9ecbd37c8d3f86586a22b4836e5b2` |
| BUILD-PROVENANCE.json | `a4ad79c506f6296bd6426a2125e12e981da3ca7a9a6900d4a0396c27f90ba42d` |
| RUNTIME-LOCK-PROPOSAL.json | `1e6ad9145196ff2d127242d7ef990a9df0984852cbe6a7fee0701d2a7bba0628` |
| LINK-LIBRARY-PROVENANCE.json | `4280d4d87f45c5d0375536c7edde69728c7d6055f0bfeb902adae1151bf885b2` |

El cotejo estático salió 0, `l7_r4_math_v4_export_correspondence_020621.log`:
153 archivos registrados, incluidos 151 materiales de avisos idénticos a la
selección anterior. Sólo cambian en la propuesta la identidad de DLL y la
procedencia del build. Se preservan los pins V8/ICU y frontend, sus parches y
los argumentos GN aceptados. La receta de compilación es `fb9b5826…`; la del export,
`d279ef9a…`, queda diferenciada como export posterior sólo de metadatos.

El PDB resuelve siete archivos de biblioteca. MSVC 14.44 aporta 34 miembros
con contribuciones positivas de libcmt y 39 de libvcruntime; oldnames tiene
tres módulos debug y cero contribuciones positivas. Se identifican también
libucrt, kernel32 y odbccp32 del SDK fijado y compiler-rt del paquete LLVM
fijado. Las contribuciones pueden solaparse por ICF y no se suman como bytes
físicos distintos. Las herramientas MSVC/SDK no se entregan por ello al
usuario; la interpretación jurídica de las bibliotecas realmente retenidas
permanece separada.

Para CVE-2026-85091 se concluye **N/A_BINARY_MECHANISM_ABSENT** exclusivamente
en esa DLL y su PDB correspondiente: cero módulos gzip, cero exports gz*,
pareja GUID/age comprobada y enlace selectivo sin LTO/WHOLEARCHIVE. De diez
módulos zlib debug, sólo Adler-32 y detección de CPU tienen contribuciones
positivas. La copia fuente sigue sin el fix; no se declara zlib corregido ni
N/A en otros componentes. El recibo estático tiene SHA-256
`5cacf614ad64eb55d8494093539c42f903623643573b64b080690d0539431002`;
el acta independiente, `f08644048e38ffd4cdd2e7bf66796f2ceb6e475ac163ce857402469bbd9605d7`.
No se ejecutaron triggers ni la DLL para obtener esa evidencia.

La propuesta se registra como insumo de calificación. Export y correspondencia
no acreditan aún renderer funcional, contención positiva ni producto D1/D2;
su integración en el clon desechable y pruebas posteriores se registran por
separado. El dossier final debe incorporar los índices de V4, sin sustituir
los materiales históricos de la referencia anterior.

## MathJax/STIX y fuentes en forma de código

MathJax y las tablas STIX Two permanecen 4.1.3. Los
[tarballs MathJax](https://registry.npmjs.org/@mathjax/src/-/src-4.1.3.tgz)
y [STIX](https://registry.npmjs.org/@mathjax/mathjax-stix2-font/-/mathjax-stix2-font-4.1.3.tgz)
tienen SHA-256 `4611bed26b338dfc4b5757b8ed2d7ba82a85bcbd05d2729fb3465fba17b8896c`
y `664c8c40d739a231016cd6108cb6401166151772913e82b802bdd4b64812acf5`; se
verificó además su SHA-512 contra el manifiesto del bundle. Las tablas SVG
editables, definición TypeScript, builder, manifiesto y hashes del bundle
identifican el objeto efectivamente distribuido. Se conservan código
Apache-2.0, contornos OFL-1.1, copyright STIX 2001–2021, RFN `TM Math` y la
nota de adaptación, con sus términos separados.

Los OTF ancestrales exactos y el generador privado no recuperable son límites
históricos. No se sustituyen por fuentes parecidas ni se altera la geometría.
El criterio técnico de R4 cierra la correspondencia de las tablas SVG
entregadas; la [OFL oficial](https://openfontlicense.org/open-font-license-official-text/)
y su [FAQ](https://openfontlicense.org/ofl-faq/) no imponen aquí una obligación
general de entregar los OTF ancestrales comparable a fuente correspondiente
LGPL. No se afirma la recuperación del job privado del generador.

Se distinguen también certifi 2026.10.23 y el certifi 2026.06.17 incluido dentro de
pip. Ambos entregan `.py`, `cacert.pem` y sus avisos MPL-2.0; una sola versión
de metadatos no describe las dos copias. OMPython conserva su opción
BSD-3-Clause. El veredicto automático más restrictivo para licencias alternativas
no reemplaza esas elecciones documentadas.

## Mesa/LLVM: material histórico fuera de la nueva selección

RC8 contenía `app/PySide6/opengl32sw.dll`, SHA-256
`726643a849cf529fb441756f0c88f557120338d0392f0db12361d6e6a850542a`. Su
imagen PE normalizada coincide con el prebuilt oficial Qt de Mesa 11.2.2 y
LLVM 3.6.2. La [revisión Wiki 28758](https://wiki.qt.io/index.php?title=MesaLlvmpipe&oldid=28758)
aporta VS2015 Update 2, Python 2.7, SCons 2.4.1 y flags MT/MTd, pero dice que
hubo parches adicionales sin enumerarlos. Procedencia del binario oficial y
fuente modificada exacta son evidencias distintas.

El autor decidió retirar ese fallback opcional y sus avisos propios del
candidato nuevo. Las fuentes, avisos y recibos Mesa/LLVM se mantienen como
historia de RC8. No son una dependencia ni una obligación de fuente del payload
correctivo que los excluya; tampoco se declara resuelto el patchset histórico.
La prueba diagnóstica sin Mesa figura en la sección Qt. La capacidad de
software OpenGL para código nativo arbitrario cambia de forma autorizada;
no se afirma que esa capacidad siga incluida.

## Microsoft: procedencia y mecanismo propuesto

El inventario exacto de RC8 conserva **35 rutas**, re-leídas de D1 y cotejadas
por hash. El candidato final deberá recalcular su subconjunto retenido y
cualquier nueva copia; 35 no se traslada automáticamente a RC9.

| Grupo RC8 | Evidencia técnica |
| --- | --- |
| 12 Conda | Once vc14_runtime 14.51.36247 `h072b54c_43` y una vcomp14 `h1c3f1cb_43`; coincidencia de bytes con el CAB x64 del redist oficial `843068991daaa1f73ad9f6239bce4d0f6a07a51f18c37ea2a867e9beca71295c`. |
| 2 CPython Astral | vcruntime140/vcruntime140_1 idénticos a redist 14.44.35211 `cc0ff0eb1dc3f5188ae6300faef32bf5beeba4bdd6e8e445a9184072096b713b`. |
| 20 PySide/Shiboken | Diez por rueda. Ocho por rueda coinciden como imagen PE con 14.44.35211; vcamp140/vcomp140 con 14.24.28127, EXE `40ea2955391c9eae3e35619c4c24b5aaf3d17aeaa6d09424ee9672aa9372aeed`. La comparación excluye checksum, directorio de certificado y Authenticode: los archivos completos difieren. |
| 1 pandas | Rueda pandas 3.1.1 `eef35cb3f07dbc8e10e298b8a55ee4aa04d6511f27d5277f13c3df45d3bbef5c`. El [job 126644499074](https://github.com/pandas-dev/pandas/actions/runs/41850099493/job/126644499074) toma msvcp140 de Temurin 17.0.20.1+1 y lo renombra con delvewheel 1.13.2. La DLL conserva exactamente SHA-256 `a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde` del [ZIP oficial](https://github.com/adoptium/temurin17-binaries/releases/tag/jdk-17.0.20.1%2B1), cuyo hash es `e53a79c3c3d86865bd7e787903884331068e71321714ffd44f145785affc7cb0`. El hash prefijado del nombre corresponde a esos mismos bytes. |

Los nombres, tamaños, hashes, versiones PE observadas y orígenes individuales
están en `RC8-licensing-static-inventory.json`. El UCRT del sistema no es una
nueva DLL redistribuida: RC8 retiró las 46 copias del SDK y verificó resolución
desde System32. La equivalencia se comprobará otra vez en el candidato final.

El mecanismo propuesto conserva dependencias **app-local** con sus archivos y
avisos originales, para mantener el contrato portátil/offline. No se introduce
un instalador central ni una deduplicación de copias con versiones/rutas de
carga distintas sin calificación. El mantenedor del producto asume su servicing.
Microsoft recomienda la instalación central del redist para servicio
independiente; los mecanismos y sus condiciones se documentan en las listas
REDIST [2019](https://learn.microsoft.com/en-us/visualstudio/releases/2019/redistribution),
[2022](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution),
[2026](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution),
[despliegue VC](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
y [UCRT](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment).

Se prepararon `license.rtf` originales 14.24/14.44, ligados por hash a sus
manifiestos, y el DOCX oficial al que redirige
[VCRedistLicense](https://aka.ms/VCRedistLicense) para 14.51. La conversión de
Conda `LICENSE.TXT` se identifica a sí misma como no autoritativa y no sustituye
esos originales. La procedencia está completa para las 35 copias auditadas;
eso no demuestra por sí mismo el derecho de redistribución del distribuidor.

### Runtime de la nueva compilación

Las 35 DLL históricas no incluyen el CRT/UCRT estático del V8 reconstruido.
El export intermedio ya identifica contribuciones libcmt/libvcruntime 14.40 y
UCRT/soporte SDK en su DLL/PDB, como se detalla arriba. Su configuración usa
`/MT` y Rust `crt-static`. Para el **sucesor 14.44**, la propagación real quedó
conciliada mediante comandos, bibliotecas con sus hashes y contribuciones del
DLL/PDB V4, descritos arriba. Una biblioteca especificada o
descartada no se declara incorporada. Instalar un redist posterior no sustituye
código estático del binario intermedio.

El intermedio usó Build Tools 2022 instalado 17.10.4 (17.10.35027.167), con
MSVC 14.40.33807. Queda congelado por separado y no será la base CRT final.
Los paquetes SDK CPP/x64/x86 10.0.28000.2270 remiten al RTF Microsoft
`WIN10SDK.RTM.AUG_2018_en-US`, SHA-256
`dd07eb178e00c6bba4148457fc00ff77cd4887eb521d504186fe59c9ec8bbe62`.
Se conservan ese RTF, los EULA originales Build Tools y Visual Studio 2022,
las listas REDIST y el recibo en
`dist/l7-r4-licensing/SELF-BUILT-NATIVE-RUNTIME-RECORD.md`, con índice adicional
separado del snapshot de 554 materiales. Las fuentes Microsoft de sistema
no se presuponen obligatorias por usar esa toolchain.

El derecho a usar el compilador y la propagación del runtime son cuestiones
separadas. La [EULA Build Tools](https://visualstudio.microsoft.com/license-terms/vs2022-ga-diagnosticbuildtools/)
describe uso como suplemento de Visual Studio y una vía condicionada para
compilar dependencias abiertas. El [REDIST SDK](https://learn.microsoft.com/en-us/legal/windows-sdk/redist)
incluye bibliotecas UM/UCRT integradas en programas; no se entregan `.lib`
como materiales. Si se retiene runtime estático, su servicing exige revisar
y, cuando proceda, reconstruir el binario que lo contiene.

### Inputs 14.44 autenticados y manifiesto promovido

La transferencia Hyper-V y los exit 0 de layout/verify no resolvieron la
discrepancia del catálogo: `Catalog.json`, 17.959.942 bytes/SHA `d1d81098…`,
continúa rechazado frente al descriptor 30.447.538 bytes/SHA `da49c304…`.
Se mantiene su histórico; no se cambió el pin para aceptar esos bytes. La vía
independiente califica las partes concretas mediante OPC y RFC3161.

El lote real final autenticó **26 VSIX, 1.819 Contents y 26 manifiestos firmados**,
salida 0/37,813 s, `l7_r4_opc_26_package_policy_v3_223134.log`. El plan de
alcance SHA `4645461c…`, las fuentes ejecutadas congeladas C# `c8f24734…` y
wrapper `90152c6e…`, el batch SHA
`2e5273c90317d75a25f13e58f32ee1127dca54d3fcb31631d8c28ee1e91b39d9`
y la revisión POST SHA
`5fbd2881a67baee48f1831332b5cbd19d23cec27af4376f50b021fab6e633f62`
quedan identificados con hashes completos y recibos en la
[calificación de inputs](l7_r4_release_qualification.md#autenticación-opc-completa-y-admisión-de-los-bytes-de-build).
La comparación preserva la URI OPC exacta, incluidos escapes, y coteja cada
miembro ZIP real por tamaño/SHA con el plan y la parte firmada.

La política exige toda la ruta válida al tiempo autenticado, la raíz externa
Microsoft 2010 confiable hoy y revocación actual de **cada no-root** con su
emisor DER consecutivo. No usa ignore-time ni instala certificados. Conserva
los fallos previos: evaluación de hoja expirada con TIMESTAMP_TIME, requisito
propio excesivo de vigencia CA-now y limitación PathTooLong antes de comprobar
Base.Resources. La vigencia CA-now fallida sigue como observación; no se
transforma en PASS. La copia corta fresca del último lote conserva exactamente
los bytes originales, sin cambios de ACL ni exclusiones antimalware.

La derivación de datos salió 0 en 6,282 s,
`l7_r4_msvc_input_manifest_proposal_223934.log`, y fue revisada de forma
independiente, SHA `4d4e9b6f9e474a409484500905a654e61399daceec127a9bbcd518d4b1b601f3`.
Se promovió `packaging/msvc_build_inputs.json`, schema
`pyxcybsim.msvc-build-inputs.v1`, 386.965 bytes, SHA
`bd33b5f728bb794487b7986f5ee30abb606efbedf481715a6add5b090dda931e`,
junto a su pin explícito en `tools/agent/provision_msvc_layout.py`.
**Ese pin admite los bytes exactos enumerados**; una etiqueta VERIFIED o un
catálogo observado no puede ampliar la selección. La revisión posterior del
manifiesto no forma un ciclo de hash con la nota POST de los paquetes.

| Grupo de inputs | Alcance fijado |
| --- | --- |
| VS/MSVC | 26 contenedores y 1.819 miembros Contents, con 26 identidades de manifest firmadas; selector físico 14.44.35207 |
| SDK | Tres NuGet 10.0.28000.2270 rehasheados; mapa de 6.939 archivos, layout 10.0.28000.0 |
| Python de build | Archivo CPython 3.12.16 fijado, 22.365.213 bytes/SHA `355ee61b…`, rehasheado; mapa de 3.421 archivos |

El selector físico y las versiones de servicing de cada paquete son campos
distintos. Los mapas identifican archivos fuente de la provisión, no prueban
ejecución de cl/MSBuild, resolución de dependencias, ABI o mantenimiento de un
binario que aún no se construyó. No se redistribuyen automáticamente los SDK,
compiladores o contenedores de investigación dentro del dossier fuente.

La receta matemática declara por separado las entradas OS que Chromium
CopyDlls toma de System32/SysWOW64, con path/hash/versión y comprobación de sus
copias de build. Una versión de origen como 14.50 no es el selector 14.44 ni
evidencia del código estático retenido; tampoco garantiza servicing. Esas
copias OS están excluidas de los assets del overlay. El par final requiere
inventario propio de enlace, dependencias, licencias y salidas.

Antes de ejecutar, ambos builders incorporaron la validación completa del
loader común antes del export, incluido el export independiente math y su
copia SDK local. lxml clona su Python base al caché y usa `-I -B` explícitos,
para no confiar sólo en `PYTHONDONTWRITEBYTECODE`, ignorado por `-I`.
La focal conjunta posterior registra 153 passed/1 warning/exit 0 y QSettings
intacto, log terminado en `_224916.log` identificado en la calificación R4.
El FAIL previo del fixture GN/SDK se conserva y se corrigió su acoplamiento,
sin reducir la guarda de identidad. La revisión final de los fixes,
SHA `d813c7fae60c91f989e4a0049e7b635d95847f5e2bf7254fe5f1cb487ca04034`,
cerró los dos hallazgos estáticamente y autorizó provisión de datos y
calificación ordinaria acotada, sin atribuirles un runtime PASS anticipado.

La provisión de datos posterior salió 0 en 184,734 s, log
`l7_r4_msvc_qualified_provision_225204.log`. El destino `dist/r4toolchain`
contiene 12.179 inputs cotejados, más `TOOLCHAIN-LOCK.json`: 12.180 archivos y
2.128.611.288 bytes con el lock. Éste tiene 2.101.351 bytes y SHA
`53ea7b060326fcf371fed6c60d7795a57e2935792024748d93aef22f634d51ed`.
Se comprobaron los mapas completos y roles/selector; no se ejecutaron exe del
proveedor, venv ni compiladores en esa provisión. La calificación real de
herramientas, Math V4, lxml V7 y su fixture se ejecutó posteriormente y tiene
recibos propios. La admisión técnica de inputs y su extracción no conceden
licencia Microsoft ni califican por sí solas RC9.

### Manifiesto ampliado de MSVC

El conjunto de 26 paquetes anterior es evidencia histórica. Su primer
sucesor admitió 27 paquetes / 1.823 Contents, 389.788 bytes, SHA-256
`e0be884f48642b54743973013c753d1c4ccb01dc9948864e354f8521d1eac053`.
Añade cuatro metadatos firmados de
`Microsoft.VisualCpp.Servicing.Redist,version=14.44.35211`, necesarios para
los imports de los props auténticos de MSBuild. No añade DLL ni EXE Redist.
El selector del compilador sigue siendo 14.44.35207; Redist declara
14.44.35112, con su servicing y versión de paquete separados.

La [calificación R4](l7_r4_release_qualification.md#primeras-ejecuciones-del-layout-aislado-fallos-conservados)
conserva revisión incremental, firma, hashes y la provisión nueva con salida 0.
Su lock `3cc1be2d…148ffd` identifica 12.183 inputs más el lock; no se modifica
el árbol ni el lock inicial `53ea7b06…`. La disponibilidad del input no prueba
compatibilidad de MSBuild, compilación, enlace, ABI o producto final.

La selección registrada actual amplía ese conjunto con dos paquetes de
recursos en-US para Hostx64/Targetx64 y Hostx64/Targetx86: ocho DLL de
recursos por arquitectura, incluidos CLUI, LINKUI y NMAKEUI. La falta de
CLUI produjo C1510 en el intento ordinario V4. Los 16 archivos y sus dos
identidades firmadas se autenticaron y revisaron antes de admitirlos.
El manifiesto actual tiene 29 paquetes / 1.839 Contents, SHA-256
`03d9940b9a9093477a29200c15841bfd0b210e0b5652d4204003912341715b42`;
su lock nuevo tiene SHA-256
`2ea3298ea76f903855e0e1f4424ddf20f9e44c002673b20235f5ac3a73082168`.
No se distribuyen por ello las herramientas o sus recursos dentro de D1/D2.

La preparación matemática usa el cliente nativo CIPD fijado por el depot y
tres entradas derivadas explícitas. Conserva sus pre/postimágenes y diff en
el export de fuentes, junto a los manifests originales y el recibo del
bootstrap. No ejecuta el wrapper histórico que modifica Zone.Identifier,
no lo sustituye por una política PowerShell relajada y mantiene los hooks.
La revisión previa y los resultados reales tienen evidencias separadas.
Un rebuild requiere un cliente exacto mediante `--cipd-client-source`, con
SHA-256 `453cc58cc06b84f0d6566c112b8e86a4784db391388dd1870065c55e8c369ebf`,
del backend del productor `https://chrome-infra-packages.appspot.com`, revisión
`git_revision:7a04966073ee0fee4501e766b6200e98faae91b1`, windows-amd64.
Es un prerrequisito de build y no una dependencia del producto instalado.
Una marca Zone.Identifier presente o no verificable detiene la preparación;
el tool no la elimina ni dispone de fallback a otro cliente.

El suplemento operacional v3, aún asociado al conjunto de 27 paquetes,
conserva 60 materiales y restaura 54 archivos, incluidas sus 38 referencias
con duplicados consistentes. Su índice tiene SHA-256
`b68983ec1d5cec23adbe1e2d6f1903892f57515654415a44bd5569d13433732d`.
Incluye los términos/procedencia de Build Tools 17.14.45; su restauración
exacta salió 0. Es histórico respecto al manifiesto de 29 paquetes: el
dossier final debe incorporar expresamente los nuevos recibos y fuentes.
La restauración de evidencias no concede derechos Microsoft ni califica un
build. Los recursos del compilador permanecen excluidos del paquete fuente.

El suplemento sucesor seleccionado es `dist/l7-r4-msvc-operational-evidence-v4-r2`.
Su índice tiene SHA-256
`9543c67bbb67a485c989130273a574b60f96bd6f813b17f707e0b5b90e788943`:
81 materiales / 6.741.588 bytes, correspondientes al manifiesto actual de
29 paquetes. Incluye 44 referencias, 42 paths obligatorios distintos y 33
archivos adicionales: 75 archivos restaurables. Conserva los recibos y fuentes
de los nuevos recursos, los términos de Build Tools y el material de
FileTracker con su licencia MIT propia. No entrega compiladores, SDK ni VSIX.

La preparación y la restauración en una carpeta nueva terminaron con salida
0, logs del 17 de noviembre `l7_r4_operational_evidence_v4_r2_005143.log` y
`l7_r4_operational_evidence_v4_r2_restore_005218.log`: 75/75 archivos y 44/44
referencias cotejados. La revisión corrigió el cálculo prematuro de raíz del
helper para permitir restaurar en una ubicación poco profunda; se conservan
los bytes y recibos de las entregas v2/v3 y de la primera v4. El índice r2 es
un suplemento SOURCE preparado, no el dossier del candidato final ni una
concesión de derechos Microsoft. El ensamblado final debe seleccionarlo
explícitamente mediante `--additional-index`.

## lxml y GNU libiconv: correspondencia y preparación histórica

La rueda lxml 6.1.3 de RC8, SHA-256
`3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c`,
se ha vinculado al frontend `f9e4999ef79e1caa369f84cece0bdaf19a1ef550`
y a los jobs originales de construcción y entrega. Sus extensiones `etree`
y `objectify` enlazan estáticamente libxml2, libxslt/libexslt, **GNU libiconv**
y zlib. No se atribuye a esa clausura la licencia MIT de win-iconv.

| Componente original | Fuente exacta del productor |
| --- | --- |
| libxml2 2.11.9 | `winlibs/libxml2@bb84678855e3407fc88180295c992f9c984e28e0` |
| libxslt/libexslt 1.1.45 | `winlibs/libxslt@c0076eaa6e0d1f99e01107e8db225a308eb1e543` |
| GNU libiconv 1.17.1 | `winlibs/libiconv@880a1fa8b5581e37e136a7b051947d3ea39097b6`, con el parche del productor |
| zlib 1.3.2 | `winlibs/zlib@0089522e62e6b5d4950e62bd20f0cb06a9288413` |

La versión 1.17.1 es la identificación del productor Winlibs sobre base GNU
1.17; se conserva separada de la versión upstream y del commit exacto.

La biblioteca iconv/libcharset conserva LGPL-2.1-or-later; el programa iconv
y documentos incluidos en el archivo fuente tienen sus propios términos GPL.
Entregar el archivo fuente completo no significa entregar ese programa como
binario del producto. El enlace estático obliga a preparar materiales y un
mecanismo práctico de relink; una copia de la licencia o un import correcto
no demuestra esa capacidad.

El suplemento `dist/l7-r4-lxml-correspondence/R4-lxml-material-index.json`
fija 48 materiales / 28.059.239 bytes, SHA-256
`00f7bc870f44a08b3347ba8c6ccf51ba7d30a26f31f53cf0a6d5ae5bcf35e2a2`.
Contiene seis archivos fuente completos, nueve avisos, recetas y registros
primarios; los logs originales del job de bibliotecas nativas han expirado.
No se afirma reproducción independiente de sus binarios. La correspondencia
resuelve el origen anterior, pero no convierte su libxml2 en una base corregida.

La [calificación R4](l7_r4_release_qualification.md#correspondencia-lxml-y-corrección-pendiente)
registra el grupo de correcciones libxml2 necesario. La reconstrucción mínima,
la modificación inocua de GNU libiconv, el relink de ambas extensiones y las
pruebas normales FMI estaban pendientes en esa preparación; se completaron
con V7 y la fixture V4, descritas más adelante. El dossier final incorpora las
fuentes y recetas efectivamente utilizadas, además de mantener identificados
estos materiales históricos. Esa condición técnica se verifica separada de
las preguntas jurídicas sobre el mecanismo de entrega.

La revisión selecciona la revisión mínima descendiente corregida
`c8797dc3b7964fabdb94d0b3176afb461afbd40b`: 19 commits lineales / 39 blobs
distintos respecto a la base anterior. Los siete backports podrían aplicarse
solos textualmente, pero los doce anteriores incluyen correcciones pertinentes
para RelaxNG y catálogos configurados del API lxml general. No se excluyen por
la ruta propia FMI más estrecha. El archivo fuente tiene 5.646.034 bytes,
SHA-256 `e5a678d9d1bbd6b8e6b491fc99462c0971f7bb99ffd7258e9a9050a4d8906b19`.
La selección conserva la declaración 2.11.9; sus backports se identifican por
revisión y fuente, no por esa cadena nominal.

El preparador canónico `tools/agent/build_lxml_native.py --phase prepare`
ha terminado con salida 0: 7.972 archivos y receta de construcción, sin
compilador, rueda o export nativo. Usa el parche RAW de 2.488 bytes del
archivo productor, SHA-256
`bcdef004ed4e1d2bf7569e2ba16236dd6b9e37b2658647626b9f7aba40a5b4bb`.
La vista textual del conector añade exactamente un LF y conserva su hash
histórico `e6194f78...`; no se sustituye esa vista por el input RAW en el
índice congelado. Tres proyectos vcxproj del cache se derivan CRLF→LF con
hash antes/después para aplicar los contextos exactos del parche, sin opciones
de tolerancia. Los archivos originales permanecen intactos.

La [guía de reconstrucción y sustitución](../../REPLACING-LXML.md) mantiene
la interfaz y los pasos técnicos ejecutados. El ensamblador del
dossier incorpora también los módulos auxiliares propios que importan las
recetas, junto a sus licencias, evitando depender de un checkout privado.
La interpretación legal y la prueba práctica de relink siguen separadas;
esta última tiene los recibos reales V7/V4 identificados abajo.

El índice adicional de preparación de 16 materiales / 8.354.922 bytes,
`dist/l7-r4-lxml-build-inputs/R4-lxml-preparation-material-index.json`,
SHA-256 `e9f642b957a643e20e0ec6628dbb08a596cc539f14db4c46edac7f61f77c5486`,
queda congelado como **SOURCE_SELECTED_BINARY_PENDING**. Conserva fuentes y
recetas intermedias; no acredita que toda la clausura nativa esté corregida.
La revisión posterior de avisos libxslt/zlib está preparando otra unidad
acotada de correcciones y no altera ese snapshot ni el suplemento de 48
materiales. Los inputs finales siguen pendientes de revisión y construcción.

### Preparación corregida V2 de libxslt/zlib

La unidad V2 conserva esas fuentes originales y añade cinco correcciones
libxslt identificadas en Chromium: CVE-2025-10911, CVE-2026-9947,
CVE-2026-11196, CVE-2026-87636 y CVE-2026-125350. El parche agregado
`packaging/patches/libxslt-1.1.45-security.patch` tiene SHA-256
`81264535d866aece637cfbe96ba1844ddce298672d60426dd3c33ba0b78efe36`.
Registra dos adaptaciones revisadas: contexto exacto de la definición no
refactorizada y asignación `list->RVT = RVT` en el wrapper público antes de
delegar. No se atribuye esa asignación local al parche upstream original.

Para zlib 1.3.2 se conserva el fix acotado upstream `df84af25...` de
CVE-2026-85091, sin cambiar a otra familia de API. El parche
`packaging/patches/zlib-1.3.2-gzwrite.patch` tiene SHA-256
`4e69433578dfdb9044b399b7cfc8332fce66f6c001d4ab0dd276bd5408d0424d`.
La preparación verifica ocho preimágenes y ocho postimágenes C/H exactas.
Las rutas XSLT y escritura gzip están disponibles en la API lxml general;
no se descartan por no usarse en el flujo FMI propio. No se ejecutaron
reproductores de vulnerabilidad ni errores de escritura inducidos.

La cabecera dependiente `includes/libxslt/xsltInternals.h`, 58.247 bytes,
SHA-256 `69eef29dc76fd24c572a181d3a6fd11d40fac90b677c81061a3ffecebfe0e3f0`,
debe acompañar al par de extensiones. El export la separa como `asset_files`
y el consumidor sólo admite ese path. Se conserva el resto de headers del
frontend. No se afirma ABI compatible para clientes C que accedan a structs
RVT internos: necesitan reconstruirse contra sus fuentes/cabeceras.

El índice V2 independiente contiene **17 materiales / 2.781.098 bytes**:
`dist/l7-r4-lxml-build-inputs-v2/R4-lxml-preparation-material-index-v2.json`,
SHA-256 `bbb87c96e5ed53212fe1cfe827c0df90128445615f8fac512f193df264affa39`.
Conserva receta, tests, patches, asset y recibos de preparación. Referencia,
sin sobrescribirlos, los snapshots anteriores y la propuesta de 26 materiales,
índice SHA-256 `9a611f68fb725361ce440702ca1646ca489dd4abd11a514be2d4d971e957d42c`.

Ambas preparaciones V2, normal y fixture separada, registran 7.972 archivos
y salida 0. La focal conjunta de preparación, overlay y contratos de release
registra **59 passed, 1 warning**, salida 0, log
`pytest_sandbox_tests_test_build_lxml_native.py_tests_test_lxml_native_overlay.py_tests_test_l7_portable_resour_192658.log`;
QSettings intacto. La revisión independiente de PREP V2 y la del overlay no
identificaron críticos/mayores pendientes en esos incrementos. Son evidencia
de **SOURCE_SELECTED_BINARY_PENDING**, sin compilación nativa, relink ni
calificación del candidato final. Los bytes MSVC 14.44 ya tienen manifiesto
promovido y provisión de datos con lock completo. La ejecución ordinaria del
adaptador y los builds siguen pendientes de recibos propios. Un JSON
autodeclarado verificado no sustituye el pin revisado ni esas ejecuciones.

La revisión posterior acotada de zlib 1.4 distingue otros ocho fixes de
seguridad cuyos estados/API requeridos no se identificaron en los callers
ordinarios de esta unidad lxml/libxml2, de cinco bugs funcionales de lectura
gzip que sí afectan a una ruta disponible. No es una exclusión global de
zlib ni de otras copias del producto; el enlace y los exports PE del par
definitivo siguen pendientes. Se mantiene 1.3.2 con `df84af25...` para el
alcance de seguridad demostrado, sin afirmar que contiene todos los fixes 1.4.

El residual de `gzread` comprende los cambios upstream `a05eacf0...`,
`930cdf07...`, `ec63cd60...`, `03a7e0d1...` y `9d314c34...`: comunicación de
truncación, primer miembro y entrega de datos/errores. Son bugs aplicables,
no `NOT APPLICABLE`; la revisión primaria e independiente no identificó en
esos cambios otra corrección de memoria o frontera de seguridad aplicable
que obligue a ampliar esta unidad antes del build. No se conceden aceptación
de riesgo ni garantías de integridad gzip completa. Una futura corrección
de ese comportamiento requiere revisar la unidad y sus prerrequisitos, con
sus propios recibos, sin actualizar toda la familia por conveniencia.

La evidencia primaria e independiente queda identificada en el directorio
fechado por `l7-r4-zlib14-bounded-upstream-source-review.json`, SHA-256
`d27759017db9e9a73bcf1fe923f0e251f7a79083383dc60f72c8417e5f4cc21f`,
y `l7-r4-zlib14-independent-scope-decision.md`, SHA-256
`6e2035263a2708342b69c88bcf36fc5ff84ab7f0dc5cd03aa2d64251e0aec5e3`.
El positivo ordinario de lectura y escritura gzip sobre RC8 salió 0 en
`l7_r4_lxml_gzip_roundtrip_baseline_200559.log`, sin entradas truncadas,
errores inducidos ni triggers. Califica un XML válido pequeño, los helpers
y las 45 firmas C API originales; no el par nuevo ni todos los casos de error.

### Lxml V7: construcción y relink de componentes ejecutados

El autor eligió expresamente ejecutar los dos configuradores fijados en
contexto gestionado. Se conserva el rechazo anterior de la ayuda CScript;
la autorización nueva no modifica políticas, ACL, claves WSH ni otros
controles. El build normal V7 terminó 0 en 209,563 s, once pasos con salida
0; la fixture separada V4 también terminó 0. La receta en ambos casos es
`250138434c34eef2ee024c07731e75578d7c485e33a3273361bd396ae5bdc63f`
y el lock de insumos es `2ea3298e…082168`.

| Material normal | SHA-256 |
| --- | --- |
| etree, 4.029.952 bytes | `a0dbc74b7c6b75bf8dac6ee9736f264d5fbd7636e43680c3a5e41d933d487e6e` |
| objectify, 1.745.920 bytes | `481ec4df198202f308a35ec18d8977c5f81c000a88437e8692569c058d153f5b` |
| BUILD-PROVENANCE.json | `67a3933390677026e56eaddc4f722bb4f331dc9e9ef5f6114f74c79901ecd90d` |
| RUNTIME-LOCK.json | `22092c830143b79bc4445d289f537b81ae8f6cd35bf2d99110f824d291d05107` |

El lock identifica dos PYD, el header exacto y trece avisos de fuentes. La
revisión independiente cotejó fuentes, logs, bibliotecas y PE sin cargarlos,
sin nuevos críticos/mayores: acta SHA-256
`84adc8ba8c68c2e04992804a9c8cdc0600d968a052e93d98a65b7760723e4704`.
El registro del lock es un input de calificación, no aceptación del producto.

El par normal, integrado por el consumidor canónico en el clon alineado a la
rueda PyPI original, pasó ambos órdenes de carga, cinco helpers, 45 firmas
C API y funciones ordinarias. Se conservó la instalación Conda anterior del
clon como backup; el paquete lxml del entorno compartido no cambió. RECORD
pip y NATIVE-BUILD identifican el reemplazo, no la antigua metadata Conda.

La rueda local de fixture conserva todos los miembros upstream excepto el
par, el header y RECORD, e incorpora sólo su manifest y avisos. Se verificaron
sus 192 miembros y todos los hashes/tamaños RECORD. En una copia nueva del
producto se reemplazaron completos paquete y metadatos, conservando backups.
El Python embebido cargó y llamó al marcador inocuo en ambos PYD, en dos
órdenes de importación, desde `C:\Windows` y sin Conda en PATH. El recibo
agregado tiene SHA-256 `be90511311b9ab78ebbab86bba95c71e041ccaad077c65e2d2ff47073d06bd57`.

La compatibilidad real FMI normal y de fixture pasó en ambos órdenes,
reutilizando el arnés canónico y la FMU Ryu2022 sin cambiar sus opciones.
La primera copia anidada falló al cargar Assimulo por longitud de ruta; una
copia corta con los mismos binarios pasó, sin cambios Windows. El agregado
de esta última tiene SHA-256
`7365190dbc82ca16e50bb9c142c58abce0f86f224e5e3436b1da87ddbc1ac627`.
No se afirma soporte de toda profundidad de ruta, rollback automático,
equivalencia científica general ni host limpio. La revisión funcional es
favorable, acta SHA-256
`cd4a3c932814039f86adb2a8de83b464e83eae58ea42f62a2f0b17a0e4f237c7`.

Los comandos, fallos preservados, referencias y procedimiento están en
[`REPLACING-LXML.md`](../../REPLACING-LXML.md). El dossier sucesor debe incluir
las fuentes, recetas y recibos reales como archivos. La aceptación instalada
RC9 y los resultados del ensamblado se registran por separado en la
calificación final R4.

## Entrega de fuentes, mantenimiento y preguntas jurídicas

El mecanismo preparado usa un ZIP fuente/compliance compañero del mismo
candidato D1/D2, con identidad y hashes explícitos. El distribuidor conserva
las fuentes, modificaciones, recetas, avisos e instrucciones bajo su control
y ofrece acceso equivalente al de los binarios, sin cargo adicional de acceso
a fuentes. Una entrega offline incluye también el ZIP. No se depende solo
de que los enlaces upstream continúen disponibles ni se crea aquí una oferta
escrita alternativa de duración plurianual. Referencias del mecanismo:
[LGPLv3 §§4–5](https://www.gnu.org/licenses/lgpl-3.0.html),
[GPLv3 §6](https://www.gnu.org/licenses/gpl-3.0.html) y
[obligaciones publicadas por Qt](https://www.qt.io/development/open-source-lgpl-obligations).

El estado local es **PREPARED_NOT_PUBLISHED**. Las URLs de descarga para
receptores y su comprobación efectiva son trabajo de publicación separado,
que esta campaña no autoriza. La elección de descarga compañera conserva la
propuesta ya documentada; no exige una nueva decisión sobre otro mecanismo.

El mantenedor que prepara el release conserva el inventario por path/hash,
fuentes y recibos junto al candidato. Revisa avisos oficiales antes de publicar
y al recibir una alerta material; mientras exista una corrección abierta,
contrasta al menos semanalmente nuevos builds del productor. Actualiza pins,
parches, licencias y disponibilidad antes de construir y recalificar. Registra
aplicabilidad y límites por artefacto. El autor decide promoción/publicación.

Quedan como **LEGAL INTERPRETATION PENDING** estas preguntas precisas:

1. ¿Qué licencia/edición válida de Visual Studio o Build Tools da a este
   distribuidor derechos de redistribución de cada familia Microsoft exacta?
   La instalación de herramientas y una descarga pública no prueban esa base.
2. ¿Las 20 copias firmadas por el proveedor Qt/Shiboken satisfacen la condición
   aplicable de archivo «unmodified», dadas las diferencias de certificado y
   checksum registradas? La equivalencia PE no responde esa interpretación.
3. ¿Qué derecho habilita redistribuir el Microsoft DLL exacto de la cadena
   Temurin/pandas bajo su nombre renombrado? La igualdad de bytes no implica
   que GPL/ClassPath del JDK licencie código Microsoft.
4. ¿Qué términos Microsoft exactos deben acompañar al receptor en la entrega
   app-local propuesta, incluido el documento enlazado por el redist 14.51?
5. ¿El conjunto de fuentes, modificaciones, información de instalación y
   mecanismo compartido preparado satisface las obligaciones LGPL aplicables
   a esta forma de distribución? Se entrega la evidencia técnica para esa
   interpretación, sin sustituirla por un aviso genérico o una prueba de import.
6. Para el build propio, ¿qué título ampara Build Tools 17.14.45 y los inputs
   14.44 ahora seleccionados, además del build 17.10.4 histórico; qué
   EULA/derecho y condiciones a receptores se
   aplican a cada familia estática MSVC/SDK realmente retenida? La excepción
   de compilar dependencias abiertas no se interpreta como concesión genérica
   de redistribución de toda biblioteca instalada.

Estas preguntas jurídicas no son un impedimento de ingeniería para terminar
R4 ni autorizan una afirmación de distribución pública aprobada. El cierre
técnico final sí exige los materiales del build y candidato realmente usados.

## Correspondencia exacta del candidato RC9

RC9 procede de la fuente limpia `6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`.
Su D1 tiene SHA-256
`82d98a686d821bc5b3b4a90f0e93fdb04d236d81c5a45059836e2304e8343140`;
D2, `c28faa236287603e46d46f86940ed378e441c98f4ccf2ee71a20751106369a83`.
Los 17.963 archivos congelados contienen los exports Math V4 y lxml V7
identificados arriba. El inventario efectivo registra 70 distribuciones,
656 archivos nativos y 449 textos de aviso/licencia, sin incidencias del
auditor. No se transfieren los recuentos de RC8 al nuevo producto.

El recibo técnico seleccionado
`dist/l7-r4-rc9-native-evidence/RC9-native-correspondence.json`, SHA-256
`a95dcf6a57f09a6e6a00a16e0b7ace8ad21bef5d5fba37f88f9cdac4c6f474ee`,
vincula D1/D2 con las 15 extensiones PyFMI y el DLL FMI reconstruidos, sus
inputs y parches, los locks/provenance Math y lxml, la identidad CPython y
la selección Qt. Coteja las **35 DLL Microsoft discretas**, todas con los
mismos bytes y origen documentado de RC8; no elimina duplicados por su nombre.
Las contribuciones estáticas 14.44 de Math permanecen separadas de esas copias.
No contiene rutas absolutas del host. Su índice compañero tiene SHA-256
`61edbd020a456324d83e746c356e1cf2fa5cab6540274d8fceb61601625b4419`.
La generación salió 0 en `l7_r4_rc9_native_delivery_record_r2_105437.log`.
Se conserva el rechazo anterior del guard de privacidad por una expresión
que confundía `https:/` con una letra de unidad; se corrigió la clasificación,
sin alterar payloads ni excluir material requerido.

La sustitución Qt reutiliza una prueba ordinaria real RC6: baseline 6.11.3
y sustituto 6.11.2 en **dos copias desechables distintas**, no una restauración
de ida y vuelta en una misma instalación. Los 584 archivos PySide/Shiboken
retenidos (48 DLL/PYD) son idénticos a RC6 y la clausura seleccionada de 36 PE
no tiene imports Qt sin resolver. Las primitivas de carga/reemplazo no cambian;
los nuevos positivos RC9 confirman QtSvg/MathJax, PDF, temas y DPI. El recibo
`l7-r4-rc9-qt-reuse-v2.json` y el log `l7_r4_rc9_qt_reuse_v2_122420.log`
registran ese reuso; la ejecución nueva no se atribuye a RC9 ni se acepta
Qt 6.11.2 como su base de seguridad. La revisión independiente admite este
alcance. La entrega de fuentes y su interpretación jurídica son independientes.

El índice nativo SOURCE v5 contiene 854 registros, SHA-256
`94a6272c2276407f56cb87b571546ed00d625be4c6f617dc8a00afc44e13ff63`.
Incluye fuentes lxml, recibos, fuentes/recetas efectivas, avisos y pruebas de
relink; conserva los 746 registros heredados. Los dos `COPYING.LIB` son textos
LGPL exactos de 26.530 bytes, SHA-256
`dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551`;
se distinguen de bibliotecas `.lib` compiladas. Su excepción estrecha tiene
revisión independiente favorable y no admite una biblioteca arbitraria.
El suplemento SOURCE de diez textos tiene índice SHA-256
`efd9a9f273e46adc33191ab928eff095e12292194e04125d7da8b492fb6bf17b`.
La unión de metadatos salió 0 en
`l7_r4_source_v5_metadata_inspect_102911.log`; la copia final debe releer y
verificar cada material y no se sustituye por ese resultado.

## Ensamblado y validación del dossier

La preparación se apoya en el índice v2 de 108 materiales, el índice R4 de
licencias de 554 materiales y el índice nativo actualizado tras la reconstrucción.
El snapshot de licencias tiene índice SHA-256
`dc8af5f55f06dae0b26c1c79a45c0391b11f69446d1337d238b60cf0b9c26682`.
Sus recuentos se refieren a snapshots distintos; no se suman como un inventario
final sin resolver duplicados, exclusiones e identidades. Los contenedores
binarios de investigación, SDK/compiladores de build y código del cliente Coin
no se incorporan automáticamente al paquete de fuentes.

El helper operativo `notes/agent-runs/2026-11-16/l7-r4-assemble-compliance-recipe.py`
preparó la primera carpeta RC9 y su receta revisable. Conserva los bytes
históricos desde el ZIP v2 RC8, incorpora
fuentes/scripts del commit del candidato, extrae sus avisos efectivos desde
D1 y registra hashes y exclusiones. No genera un dossier, no sobrescribe RC8
y no inventa hashes finales. La construcción del ZIP permanece separada.

La preparación parcial posterior usa
`dist/l7-r4-native-provenance-v4/R4-native-material-index-v4-partial.json`,
SHA-256 `4918e2d7853ee25115ad670ebc9efac986d8695afdb1d1b4195f607d3c1e292e`.
Tiene 746 registros: preserva 554 registros heredados sin releer sus payloads,
reubica físicamente un snapshot histórico del builder obtenido del Git blob
exacto y añade materiales textuales Math V4, sus 151 avisos y evidencias.
Así evita que la receta histórica colisione con el Git blob del candidato.
No se modifica el índice anterior de 555 registros ni se relaja el rechazo
de archivos distintos bajo un mismo path.

Su preparación salió 0, `l7_r4_native_source_v4_partial_prepare_023910.log`,
y el `inspect` canónico con ese `--native-index` y suplementos salió 0,
`l7_r4_native_source_v4_partial_final_metadata_inspect_024004.log`, ambos
del 17 de noviembre. Las 1.566 entradas de esa unión son metadatos de
preparación, no el inventario de un dossier o producto final. Antes de
ensamblar debe generarse un índice sucesor que incorpore lxml definitivo y
registre como archivos entregables el helper, plan y recibos de preparación;
sus referencias con hash en metadatos no los copian automáticamente.
Selecciona el índice sucesor con `--native-index`, sustituyendo el histórico,
y los suplementos con `--additional-index`; no sumes ambos índices nativos
como si sus recetas fueran intercambiables. El índice v5 sucesor y la
preparación RC9 completan posteriormente ese cotejo y vinculación.

El builder canónico sigue siendo:

```powershell
conda run --no-capture-output -n om_env python tools/agent/build_release_compliance.py --candidate-dir <candidato-final> --materials <preparacion/materials> --recipe <preparacion/materials-recipe.json> --out <archivo-nuevo.zip>
```

Después de conciliar V8/ICU, minizip, selección Qt, Microsoft y avisos, se
ejecuta dos veces en nombres nuevos. Se cotejan SHA-256 e inventario de
archivos; el builder verifica D1/D2, el manifiesto, los materiales y las
distribuciones/avisos/nativos dentro del ZIP D1. Una preparación o una salida 0
de un colector de fuentes no equivale a esa generación determinista.

La evidencia de este frente es estática, de registros oficiales y de la copia
diagnóstica Qt expresamente identificada. Los comandos usan los wrappers
canónicos de `tools/agent/` en `om_env`; sus logs quedan en el directorio
fechado. Los recibos principales de materiales son
`l7_r4_licensing_inventory_094009.log`,
`l7_r4_qt_notices_nonstrict_095346.log`,
`l7_r4_pandas_original_container_095624.log`,
`l7_r4_qt_supplier_build_evidence_101054.log` y
`l7_r4_licensing_material_index_final_102219.log`, todos salida 0.
El primer extractor de atribuciones falló por aceptar estrictamente JSON con
saltos literales; se corrigió el helper, sin cambiar Qt. El extractor DEPS
tuvo un fallo inicial con entradas CIPD sin URL; la lectura corregida resolvió
los pins. Los 404/410 de fuentes/jobs externos se conservan como límites de
disponibilidad y no se trataron como regresiones del producto.

El dossier RC9 v1 se conserva inmutable: SHA-256
`bdc743d76b00a416144ff25e8d29f2ce57f79f8e4eaa5d4120108a6a8d6b78ee`,
2.166 materiales y 2.169 miembros; dos generaciones idénticas. La revisión
final solicitó una selección v2: excluye cuatro contenedores binarios
históricos libxml2/libxslt/iconv/zlib que no son inputs del build RC9.
Conserva sus hashes y recetas. La derivación del ensamblador sólo añade esos
cuatro paths a la exclusión y tiene revisión independiente favorable.

V2 conserva explícitamente el contenedor del wheel upstream lxml
`3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c`
como **insumo binario de la receta del receptor** para preservar frontend y
cinco helpers. No es fuente ni runtime corregido. Sus dos PYD originales
deben sustituirse, con header y avisos, antes de instalar/ejecutar la rueda
derivada. `SOURCE-V2-SELECTION.json` y `BINARY-INPUT-SCOPE.md` lo documentan.
El dossier combina fuentes, avisos, recetas y evidencia; no se etiqueta como
«sólo fuentes» ni como anonimizado: algunos logs históricos contienen paths
de compilación. No entrega SDK/compiladores, Ollama/modelos de ensayo,
credenciales ni claves del host. El recibo de las dos generaciones v2 y el
rehash completo se mantiene en la calificación R4.

No se han ejecutado aquí nuevas negativas OS, exploits ni fuzzing. Los
positivos instalados y las llamadas sintéticas autorizadas se registran en
la calificación R4. Fuentes descargadas, evidencia estática, build real,
runtime real y calificación instalada permanecen estados separados.
