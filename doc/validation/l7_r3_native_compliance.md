# L7-R3 · Seguridad nativa, fuentes y redistribución

## Método de verificación autorizado

El autor acotó la ejecución de R3 a revisión estática, avisos oficiales,
identidad de componentes, evidencia existente y pruebas funcionales
ordinarias. Desde esa instrucción se conservan las pruebas de R2 de
AppContainer, archivos, procesos y WFP y se coteja su aplicabilidad al
payload nuevo. Los recursos o rutas modificados que no queden cubiertos
se registran como **NOT VERIFIED / QUALIFICATION PENDING**.

Los recibos de extracción de archivos anteriores a ese ajuste son
históricos. El arnés que los produjo se conserva en las notas fechadas.
No se incorporan nuevas pruebas de ese tipo al producto.

La suite establecida contiene un caso de límite de memoria y egress
del worker. La ejecución conservadora deja ese caso sin repetir y
reutiliza su evidencia R2, con código, entorno declarado y configuración
comparados. Se registra su alcance separado de la nueva ejecución.

La referencia histórica corresponde al build `224312803c02b3e432b9766700a3c6b23b5162f2`,
D1 SHA-256 `fa72d27e4dee18fdc0c442db58390bb41118f4b635e1dc1b1823115980ef3407`
y D2 SHA-256 `717db1698aae45dd14f1d70ca1f4eff23c087c5f88ecffe6a9de08085234dcd3`.
Las pruebas de modificación se realizaron en copias y las huellas de RC6
siguen siendo la autoridad del producto probado.

La rama `codex/l7-installed-product` comenzó limpia en
`7bbaa77b458fe3bc20c8bb17d409911283ef9914` y contiene el `main`
remoto verificado `9186bb64c832d91c04bb79b18e7b70dc66c80660`.
La [calificación R2](l7_r2_native_qualification.md) se conserva como
evidencia de RC6. La nueva
[matriz de MathJax, V8, ICU y PDFium](l7_r3_rendering_provenance.md)
separa origen del archivo, receta del productor, código alcanzable,
corrección en fuente y evidencia del binario exacto.

## Candidato correctivo local

RC8 procede del árbol limpio
`b406ed87fc9d966a9b79a6abd2b1882f8c10b6ae`. Conserva versión de
producto 1.2.0. El orquestador terminó con salida 0 y creó D2 desde
la extracción verificada del ZIP D1.

| Artefacto | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc8-portable-win64.zip` | `0cd6e012335ba164317d77e99a20b8d91f727f579670c5f1bf908b453bed782e` |
| `PyxCybSim-1.2.0-l7-rc8-installer-win64.exe` | `c518bfdb589789c6b173aab9fc9b66ff997967aefd030d7ebf103f8f4d237c27` |

El manifiesto de dependencias tiene SHA-256
`9fb9ca9dc9e07d7fcfbe702c910ce3f6531d0f70ced77f459cd160955e536b05`.
Sus mismas reglas de recuento producen 70 distribuciones, 857 archivos
nativos y 288 avisos, dentro de 19.749 archivos de payload.
El recibo `RC8-comparison.json`, SHA-256
`741a2ca833b2f30c0a03a99ebc6ff6be43f5762263c920ff02a383872b32919c`,
identifica 19.703 archivos iguales a RC6, 41 modificados, cinco avisos
añadidos y 49 retirados. Los retirados son las 46 DLL del paquete UCRT,
el Expat discreto y dos textos asociados. Las 35 copias Microsoft
restantes conservan sus bytes y su análisis por origen.

La comprobación estática del broker y la política del renderer confirma
que conservan sus bytes. El cierre del worker incorpora los dos módulos
CPython actualizados y un ZIP de biblioteca estándar regenerado.
La evidencia R2 de las primitivas Windows sigue aplicando al mecanismo
sin cambios. La comprobación del proceso y sus permisos sigue ocurriendo
antes de reanudar el worker. La revisión final confirmó que el cambio de
los módulos XML no invalida esas restricciones. Se conserva la
calificación por reuso trazado, junto al renderizado ordinario de RC8.
Los experimentos OS nuevos permanecen sin ejecutar.

La revisión final precisa la interpretación inicial de las notas y del
dossier v1, que habían tratado la falta de un recibo nuevo como otra
puerta bloqueada. La instrucción conservadora del autor permite
reutilizar las pruebas de R2 cuando la implementación y sus condiciones
relevantes se preservan. Las restricciones impuestas por Windows y
el código del caso reutilizado mantienen esa correspondencia. La
evidencia disponible no establece identidad criptográfica del entorno
completo.

La comparación estática de `python312.zip` confirmó 599 miembros
idénticos y diferencias del contenedor ZIP. Su recibo es
`l7_r3_stdlib_identity_001527.log`, salida 0. Las variantes de
`RECORD` corresponden a metadatos de instalación y entry points
externos excluidos del producto. La revisión independiente cotejó
esos cambios. Los dos módulos Expat actualizados conservan las
huellas de los ensayos de compilación anteriores. Se conserva el
alcance limitado de la prueba de reproducibilidad de esos módulos.

La validación del D1 congelado `l7_r3_rc8_exact_d1_native_001010.log`,
salida 0, verificó todos los archivos, la carga de UCRT desde System32,
Expat 2.10.0 y la FMU de referencia con PyFMI y FMPy en ambos órdenes.
El resultado de generación y embeddings LOCAL de Ollama con ese D1
está en `l7_r3_rc8_local_real_001408.log`, salida 0. Ambos logs
pertenecen a `notes/agent-runs/2026-11-16/`.

Las correspondencias del build nativo están en
`RC8-native-build-inputs.json`. Incluyen las 16 huellas finales
de FMI/PyFMI, los dos módulos CPython, las fuentes, los parches y
la receta. El dossier separa esa vista de entrega de la copia
original de `BUILD-PROVENANCE.json` identificada por hash.

RC7 conserva su ZIP intermedio y los recibos de preparación. Se
interrumpió antes de D2 para corregir tres afirmaciones de los textos
entregados sobre certifi, MiniRacer y el tratamiento de añadidos al
desinstalar. RC8 incorpora esas correcciones.

## Reconciliación del inventario de referencia

El recibo exacto de RC6 precede a cualquier sustitución. El inventario
`shipped-dependencies.json` de SHA-256
`714d2d631ca95ec485466b293108a7d8222a99e9c9bcd889b242f4b49ee261f7`
cuenta 70 distribuciones leídas de metadatos instalados bajo `app/`,
904 archivos de extensiones `.dll`, `.pyd`, `.exe`, `.lib`,
`.so`, `.fmu` o `.dat`, y 285 rutas de textos localizadas por
nombre o por su árbol de licencias. El recuento de 81 rutas Microsoft
es un subconjunto de los archivos nativos identificados por las copias
de runtime en los recibos, con cada ruta física contada una vez.
Las huellas se enlazan al ZIP D1 y a la equivalencia instalada de D2.
La repetición del auditor en `om_env` salió 0 con
`l7_r3_rc6_exact_inventory_224258.log`.

## Parsers XML, Qt y OpenSSL

Estas son las identidades de referencia donde se evaluó la
aplicabilidad. Para V8, ICU, PDFium, MathJax y STIX se conserva la
[matriz por objeto y aviso](l7_r3_rendering_provenance.md).

| Archivo en RC6 | SHA-256 |
| --- | --- |
| `python/python312.dll`, CPython 3.12.16 | `f4ee82750281a43282d2d6bfcf03812f2ac62725ae8c958b6e6182ba203c3cef` |
| `python/pyexpat.pyd` | `242b09f1023c0c1e29ca09c86b280f6512253c78993604f3d0d9b9f898cbb3b5` |
| `python/_elementtree.pyd` | `4196ada9e7e41b6f980822c14072102c8729e3545f5820f5242b211d7f011c37` |
| `native/fmilib_shared.dll`, FMI Library 3.0.4 | `9ee2185c0f595a69b082b5112fa428cd4185c5f75395ff1c072d9df92192020f` |
| `native/libexpat.dll`, Conda libexpat 2.9.0 | `05997b58cea2c628e97590120338957d2178a34dac3086f49211f70640ba1c44` |
| `app/lxml/etree.cp312-win_amd64.pyd`, lxml 6.1.3 | `b42ee5cb764ab38afb290d5aa62fa4c81ee0bdbe09b1bf06d906b02d9a56e170` |
| `app/PySide6/Qt6Network.dll`, Qt 6.11.3 | `1b2d85b153bfd769c8863b528ee891c10cd41adbce65a486513557e0ead56f11` |
| `app/PySide6/Qt6Svg.dll`, Qt 6.11.3 | `a3b777c531af16bd7c7329ee33f9d5d8e6d6b15b32b638013fd8a314ab0432cd` |
| `app/shiboken6/shiboken6.abi3.dll`, Shiboken 6.11.3 | `5c8709fa6d33ec2186950e2d7e61dcf857299a34cbac7580f56bfea2055fa63d` |
| `python/libssl-3-x64.dll`, OpenSSL 3.5.9 | `f92b48f4bc8e61bd6c780ce4a7cf5ff4e91ac78f3ba86e232558e12d403247fa` |
| `python/libcrypto-3-x64.dll`, OpenSSL 3.5.9 | `b36cfb21dc3dad939aabab2e479c6e179b65e3a674105b15bfcc8b5ca7cad526` |

| Aviso y publicación | Exposición y acción |
| --- | --- |
| Expat CVE-2026-113351, CVE-2026-115506, CVE-2026-117610 y CVE-2026-118370, correcciones del 02-11-2026 en 2.10.0 | Las correcciones afectan reset del parser, expansión de entidades, una llamada al subparser con entrada vacía y aritmética al almacenar atributos. CPython en RC6 informa Expat 2.9.0. ElementTree procesa metadatos FMU elegidos por el usuario. El parser JATS bloquea DTD y entidades externas y acota longitud y estructura. FMI Library 3.0.4 tiene un Expat 2.6.4 integrado por su receta Windows y procesa XML en PyFMI. `native/libexpat.dll` es otra copia. El auditor PE incluyó 692 imágenes y tablas de importación normal y diferida, sin un consumidor del DLL suelto. [Expat 2.10.0](https://github.com/libexpat/libexpat/releases/tag/R_2_10_0). |
| CPython CVE-2026-115557 y CVE-2026-114583 | CPython 3.12.16 incorpora la actualización de confianza TLS y la corrección de tarfile. Se conserva esa base ABI, con el parche de Expat de la rama 3.12 fijado por commit. La compilación de los dos módulos se verifica por importación y versión. [Publicación 3.12.16](https://www.python.org/downloads/release/python-31216/) · [Backport 3.12](https://github.com/python/cpython/pull/161218). |
| Qt CVE-2026-6210, CVE-2026-8168, CVE-2026-105923 y CVE-2026-95620 | Qt 6.11.3 conserva los fixes oficiales de QtSvg y aporta los de VectorImage y HTTP/2. Se confirmó la identidad del conjunto entregado y los módulos se prueban con el corpus MathJax. **FIXED AND VERIFIED** para esos avisos y ese build de Qt. [Listado de Qt](https://wiki.qt.io/List_of_known_vulnerabilities_in_Qt_products). |
| Qt Network CVE-2026-116337, 09-11-2026 | Respuestas de servidores hostiles pueden agotar memoria. La rueda PySide6 Essentials contiene Qt Network y dependencias PE del conjunto Qt/QML/TLS. Assistant y Research usan HTTPX o urllib. Python nativo permite invocar las API afectadas y no se descartó toda llamada indirecta de plugins. Qt propone 6.8.10, 6.12.1 o dos parches. El canal de ruedas Windows comprobado carece de un par corregido PySide6/Shiboken. **OPEN / BLOCKING** para la promoción. [Aviso oficial de Qt](https://www.qt.io/blog/security-issue-cve-2026-116337?hsLang=en). |
| QtXml CVE-2026-15037, 23-07-2026 | El módulo entregado incluye la serialización QDom. Se requiere inyectar texto en nodos de comentario, CDATA o instrucción de procesamiento y serializarlo. La búsqueda en la aplicación no observó esa cadena. Sigue disponible a clientes Python nativos. **OPEN / BLOCKING** para esa exposición, con ajuste de política del consumidor o Qt 6.12 pendiente. [Aviso oficial de QtXml](https://www.qt.io/blog/security-advisory-cve-2026-15037-xml-injection). |
| OpenSSL CVE-2026-88822 y CVE-2026-95691, 10-11-2026 | Las entradas afectadas requieren QUIC. Las rutas de Assistant/Research usan HTTP sobre sockets TLS de Python, con HTTPX o urllib y sin un transporte QUIC en ese flujo. **NOT APPLICABLE — EVIDENCED** para esas rutas. La biblioteca general conserva alcance separado. [Boletín de OpenSSL](https://openssl-library.org/news/secadv/20261110.txt). |
| OpenSSL CVE-2026-88823, CVE-2026-95692 y CVE-2026-107496, 10-11-2026 | Requieren uso explícito de AAD/IV de AES-GCM-SIV o cifrado CMS con certificado atacante. El producto usa TLS y hashing, sin una ruta que exponga esas operaciones. **NOT APPLICABLE — EVIDENCED** en esos flujos. El uso nativo opcional de las API de la biblioteca queda separado. La rama 3.5 conserva soporte y 3.5.10 está anunciada para el 1 de diciembre. [Boletín de OpenSSL](https://openssl-library.org/news/secadv/20261110.txt). |
| libxml2 CVE-2026-6732, 16-04-2026 | La rueda lxml 6.1.3 SHA-256 `3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c` informa libxml2 2.11.9 y libxslt 1.1.45. El CNA sitúa la introducción del fallo en 2.13.0. La rama base identificada precede a esa introducción. Además, FMPy valida con XSD sobre el árbol ya analizado y el aviso exige SAX de validación activo durante el parseo con referencias internas. **NOT APPLICABLE — EVIDENCED** para ese aviso y esa ruta. El productor refiere backports de seguridad cuyo inventario general sigue **UNKNOWN / REQUIRES EVIDENCE**. El ensayo alternativo de Conda con libxml2 2.15.4 pasó ambas simulaciones y añadiría 17 DLL y licencias. Se conserva la rueda identificada. [CNA](https://access.redhat.com/security/cve/cve-2026-6732) · [Parche upstream](https://gitlab.gnome.org/GNOME/libxml2/-/merge_requests/411). |
| pypdf seguridad PR 4364, 4363 y 4361, 06-11-2026 | La rueda 7.1.0 SHA-256 `47cca6b24bdcf4c4d65b5f7b8b972535c61710a061261e737688777cfd9a7bfb` incorpora las correcciones de desplazamientos, amplificación XFA y tamaño de imágenes de 7.0.0. El worker de extracción recibe PDF seleccionado, con límites de E/S y recursos. Se conserva la rueda y se valida PDF/RAG en el producto. **FIXED AND VERIFIED** para esas correcciones del productor. [Notas del productor](https://github.com/py-pdf/pypdf/releases/tag/7.0.0). |

### Correcciones de Expat y compatibilidad FMI

- CPython conserva la base x64 3.12.16 distribuida por Astral. El
  constructor usa el cambio de fuente para 3.12
  `d2d07acf6e8c38b3bdccce594a9aa3315279d9b6`, SHA-256
  `4573de57bdcd6d6a74f1a3190059205e326fd6e0e66a13f148fe578ef1d93c01`.
  Es un backport local, tomado de una propuesta todavía abierta en
  3.12. Ambos `.pyd` se reconstruyen contra la ABI elegida y el
  constructor comprueba Expat 2.10.0 y ElementTree. Dos compilaciones
  aisladas de los módulos coincidieron por hash. Los ZIP completos del
  intérprete difirieron. Recibo
  `l7_r3_expat_canonical_runtime_deterministic_224459.log`, salida 0.
- PyFMI enlaza FMI Library estáticamente. Sustituir solo el DLL
  independiente no cambia el parser usado en una simulación. R3
  conserva 3.0.4 y PyFMI 2.22.0, y reconstruye la biblioteca estática,
  el DLL de exportaciones y las extensiones nativas exactas. Usa la
  fuente fijada en la receta Conda de FMI Library, el Expat 2.10.0
  oficial y las dos modificaciones efectivas de la receta PyFMI.
  El origen de los `.py`, datos y metadatos de PyFMI sigue siendo su
  build conda-forge cotejado. El recibo final identifica por separado
  los binarios recompilados.
- En copias diagnósticas se cotejaron 836 exportaciones de
  `fmilib_shared.dll`, carga directa, 2.431 variables de metadatos FMI
  y simulación real PyFMI/FMPy en ambos órdenes. El ensayo de la
  variante PyFMI reconstruida salió 0 en
  `l7_r3_pyfmi_static_expat_abi_230127.log`. Se eliminó de la selección
  de construcción el DLL Expat suelto, que no tiene importador en la
  prueba PE de RC6. El proceso de release valida el payload del
  candidato con todos esos cambios.

### Extracción ZIP de FMI Library

Al cotejar la clausura de FMI se reprodujo una escritura por ruta
absoluta y una creación de directorio con segmentos de ascenso en
el extractor de FMI Library. Solo se usaron sentinelas en un árbol
de prueba. La DLL ensayada coincide con RC6, SHA-256
`9ee2185c0f595a69b082b5112fa428cd4185c5f75395ff1c072d9df92192020f`.
El código vive también en la biblioteca que PyFMI enlaza estáticamente.
`l7_r3_rc6_fmilib_zip_probe_231337.log`, salida 0, registra la
reproducción de los dos accesos fuera del destino.

La corrección se aplica al código fuente con
`packaging/patches/fmilib-3.0.4-zip-paths.patch` antes de compilar el DLL
discreto y el enlace estático de PyFMI. Rechaza nombres absolutos,
segmentos de ascenso, alias de dispositivos de Windows, flujos NTFS y
nombres truncados o con NUL. Une los nombres admitidos al destino,
propaga los errores y evita cambiar el directorio del proceso. El límite
de confianza es el directorio de extracción fresco y controlado por el
llamante. La prueba no abarca un atacante local que pueda sustituir los
directorios durante la extracción ni la ejecución de una FMU de origen
desconocido.

En una copia desechable del runtime, la compilación canónica con el
parche salió 0 en `l7_r3_fmi_canonical_zip_overlay_231923.log`. Usó 15
extensiones PyFMI reconstruidas y el DLL discreto, y ensayó la FMU
de referencia con FMPy y PyFMI en ambos órdenes. La prueba de
extracción `l7_r3_fmi_zip_isolated_acceptance_232755.log` salió 0
con 14 nombres malformados rechazados por el DLL y dos rutas de escape
rechazadas mediante el punto de entrada real de PyFMI. Se comprobaron
rutas relativas válidas y continuidad del directorio de trabajo. Estas
pruebas preceden al ajuste de estrategia y a la calificación del
candidato congelado. La revisión Astra confirmó el alcance del parche
por inspección. La calificación nueva de RC7 conserva las pruebas
ordinarias con FMU conocida y el cotejo de fuentes y binarios.

FMI Library 3.0.4 compila su adaptación de zlib 1.3.1 y minizip.
El boletín de zlib 1.4, 04-11-2026, identifica cambios de ABI en MSVC
y correcciones de minizip. CVE-2026-85091 afecta la escritura gzip no
bloqueante. El lector FMU descomprime entradas ZIP mediante minizip.
La decisión sobre ese CVE en ese flujo es **NOT APPLICABLE — EVIDENCED**.
**OPEN / BLOCKING** para el alcance de los cambios de lectura Zip64 y
los otros avisos de minizip del fork 1.3.1. El parche de nombres actúa
cuando el lector ya abrió el archivo y obtuvo sus metadatos. Hace falta
cotejar y probar los cambios pertinentes del lector antes de aceptar la
exposición a archivos no confiables.
[Publicación y alcance de zlib 1.4](https://www.zlib.net/) ·
[Informe upstream sobre nombres de ZIP](https://github.com/madler/zlib/issues/1299).

## LGPL y materiales de fuente

| Descarga de R1 | Identidad verificada y alcance |
| --- | --- |
| `PyFMI-2.22.0.tar.gz` | `fc4fb27e62364a7a2e9acbb93176f2e23d29f706b85247d887738862e5ad0c1f`. Fuente de versión para RC4 y RC6. Adjuntar receta Windows Conda `np2py312hb91199c_0`, sus `no_distutils.patch` y `static.patch`, manifiesto, datos de compilación y licencia. |
| `Assimulo-3.6.0.tar.gz` | `d1fc9fa1bb2921290de014dcda1fa04cdb85c1be613df225e75bbb5ed4e06ae4`. Fuente de versión para RC4 y RC6. Adjuntar receta Windows Conda `py312h5d292b3_0`, sus `link.patch` y `no_distutils.patch`, manifiesto, datos de compilación, licencia y avisos de terceros. |
| `pyside-setup-everywhere-src-6.11.2.tar.xz` | `cba47efbaad1bedd529725cbc14e21f156c7a19366f07b3edfbb076ffd7afdf8`. Bindings PySide6 y Shiboken de RC4. Para RC6 corresponde el archivo de Qt for Python 6.11.3 `050819cb05e14d6689f42b56e4fa9c8ff63be2bb339e0c094c45b990b7cabde1`. El archivo de bindings no contiene todos los módulos C++ Qt. |
| `qtsvg-everywhere-src-6.11.2.tar.xz` | `d594337feca84c26fb67fe87b85e6a5c12fda404b611d905f9d138210c311876`. Solo QtSvg de RC4. Para RC6 corresponde QtSvg 6.11.3 `9bdf6fa4b5a2d91c3eaa2edd12263fdff0ae19d0ac25d3c99946cd4189a07123` y Qt completo 6.11.3 `ad0112f2aef1b94b42a7ab653cebda2f7fc9ba88ef509ec456b17be80b0bfdab`. |

La correspondencia de versiones y los parches de PyFMI/Assimulo están
inventariados. La sustitución dinámica probada de Qt aplica a las ruedas
y huellas registradas en R2. En R3 una copia independiente de D1
cargó PyFMI 2.21.0 `np2py312hb91199c_1` y Assimulo 3.5.2
`py312h5d292b3_2`, con SUNDIALS 7.1.1 y FMPy de RC6. Las dos
rutas FMI simularon la FMU Ryu entregada en ambos órdenes de importación.
Se usaron productos Conda oficiales fijados por huella. Esta prueba
demuestra la sustitución sin cambiar los componentes del candidato.
Faltan la configuración efectiva y parches
de todos los binarios y terceros de las ruedas Qt. La elección LGPL y
los textos GPLv3/LGPLv3 figuran en RC6.

**LEGAL REVIEW REQUIRED.** El distribuidor debe verificar quién mantiene
disponibles el código correspondiente, las modificaciones, los scripts
necesarios y las instrucciones de reemplazo para las huellas que publique.
Para distribución mediante descarga, la propuesta es ofrecer el paquete
de fuentes asociado al binario, con acceso equivalente y hashes
publicados. La licencia LGPLv3 §4(d)(1) da el criterio del mecanismo de
biblioteca compartida sustituible. La GPLv3 §6(d) da el criterio de
disponibilidad al ofrecer código objeto mediante una descarga.
La prueba de sustitución y la entrega de fuentes cubren condiciones
distintas. [LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html) ·
[GPLv3](https://www.gnu.org/licenses/gpl-3.0.html) ·
[Guía de Qt](https://www.qt.io/development/open-source-lgpl-obligations).

### Mesa llvmpipe

`app/PySide6/opengl32sw.dll` SHA-256
`726643a849cf529fb441756f0c88f557120338d0392f0db12361d6e6a850542a`
corresponde a la imagen ejecutable de los paquetes Qt Mesa llvmpipe
11.2.2 / LLVM 3.6.2 comparados en R2. El inventario de fuentes incluye
los dos archivos tar y el recibo de comparación. R3 cotejó la página
`docs/license.html` de Mesa que atribuye el núcleo MIT, además de
su `docs/COPYING` y el `LICENSE.TXT` original de LLVM. Se añadió el
texto Boost 1.0 del titular, indicado en la atribución Qt para Mesa
llvmpipe. Si un candidato nuevo lleva esa misma imagen,
incorpora estos cuatro textos a su payload y referencia sus versiones y
huellas. Los bytes de RC6 se conservan y la evidencia de sus avisos se
prepara por separado. Faltan la receta, configuración y parches de esa
compilación de llvmpipe. La carga de `opengl32sw.dll` puede ser un
fallback interno de Qt según la configuración OpenGL. [Binarios de Qt](https://download.qt.io/development_releases/prebuilt/llvmpipe/windows/) ·
[Atribución](https://doc.qt.io/qt-6.5/qt-attribution-llvmpipe.html) ·
[Fallback OpenGL](https://doc.qt.io/qt-6.8/windows-graphics.html).

## Microsoft

Las 81 son rutas de DLL de los grupos de runtime del inventario, incluidas
copias con igual nombre y distinta huella. El recibo JSON mantiene nombre,
versión u observación de ausencia de versión PE, fabricante, huella,
wheel o distribución de procedencia y correspondencia por bytes.

| Origen RC6 | Cantidad | Evidencia nueva y condición de distribución |
| --- | --- | --- |
| Windows SDK UCRT, vía Conda | 46 | Los archivos son byte a byte los del CAB x64 del MSI Universal CRT Redistributable en SDK 10.0.26100.4654. ISO oficial `bbaf94039238e84a532088189728133c3753a085a8c2ae060d5eb511ae610f97`. Comparación estática, sin ejecutar el instalador. Microsoft documenta que Windows 10/11 cargan el UCRT del sistema. La copia diagnóstica sin esas 46 DLL conservó las 19.747 restantes por hash, cargó `System32/ucrtbase.dll` y pasó ambas rutas FMI, Assistant, MathJax y PDF, fuera del checkout y con Windows System32 como único PATH. Calificar otra vez cualquier producto que las omita. |
| MSVC y OpenMP de Conda | 12 | Las 11 de `vc14_runtime` y la de `vcomp14` son byte a byte las del CAB x64 del Redist oficial 14.51.36247. EXE SHA-256 `843068991daaa1f73ad9f6239bce4d0f6a07a51f18c37ea2a867e9beca71295c`. |
| CPython de Astral | 2 | `python/vcruntime140.dll` y `python/vcruntime140_1.dll` son byte a byte las de Redist oficial 14.44.35211. EXE SHA-256 `cc0ff0eb1dc3f5188ae6300faef32bf5beeba4bdd6e8e445a9184072096b713b`. |
| PySide6 y Shiboken | 20 | Diez por rueda. Ocho x64 por rueda corresponden a la imagen PE de Redist 14.44.35211. `vcamp140.dll` y `vcomp140.dll` corresponden a la imagen de Redist 14.24.28127, EXE SHA-256 `40ea2955391c9eae3e35619c4c24b5aaf3d17aeaa6d09424ee9672aa9372aeed`. Para comparar se excluyeron checksum PE, entrada del directorio Authenticode y bytes del certificado. Los hashes completos difieren. |
| pandas | 1 | `app/pandas.libs/msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll` se vincula con la rueda exacta Windows 3.1.1. Su imagen no coincide con los Redist evaluados y su recurso de versión no aporta versión PE. |

**LEGAL REVIEW REQUIRED.** Verificar el derecho concreto del distribuidor
a usar y acompañar el runtime, incluidos los términos del Windows SDK,
la edición y licencia habilitante de Visual Studio, qué copias se
consideran intactas en la ruta de terceros y qué términos se entregarán
a receptores. En particular, resolver el alcance del requisito
«unmodified» en las 20 copias de las ruedas con firmas diferentes y
la DLL renombrada que aporta pandas. El cotejo de bytes determina
identidad técnica y acota estas preguntas. [Lista REDIST](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution) ·
[Términos de Visual Studio](https://visualstudio.microsoft.com/license-terms/) ·
[UCRT del sistema](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment) ·
[SDK oficial](https://learn.microsoft.com/en-us/windows/apps/windows-sdk/downloads).

## Recibos

La carpeta `dist/l7-r3-redistribution-evidence/` mantiene recibos primarios y
anexos de investigación. El paquete de fuentes revisable usa la lista de
materiales de este directorio y excluye ISO, EXE, DLL y paquetes de binarios.
Los siguientes comandos se ejecutaron con el monitor canónico de la rama
L7 en `om_env`, salida 0. Los logs están en
`notes/agent-runs/2026-11-15/`.

| Validación | Recibo |
| --- | --- |
| `python -I -B notes/agent-runs/2026-11-15/l7-r3-ms-redist-proof.py` | `l7_r3_ms_redist_static_222318.log`. CAB oficial moderno, 12 coincidencias. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r3-ms-legacy-proof.py` | `l7_r3_ms_legacy_redist_static_222858.log`. Recibo combinado `RC6-microsoft-redist-expanded-evidence.json` SHA-256 `2edae96ff5de74dc0a215ad956177037756f77b1d64b02cb65ecaa98e7cc77dc`. |
| `l7-r3-inspect-sdk.ps1` con el monitor | `l7_r3_ms_sdk_ucrt_bytes_223400.log`. `RC6-microsoft-ucrt-sdk-byte-evidence.json` SHA-256 `1aef1296837ccfaf75961a8c7dac6e556755d6e79ac5172fcae4e97e3f0d5202`. El ISO de investigación se desmontó al terminar. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r3-ucrt-probe.py --verify-existing` | `l7_r3_ucrt_variant_222208.log`. Windows 26300, salida 0. Sustitución efectiva por el UCRT del sistema, PyFMI/FMPy reales en ambos órdenes, IPython y verificación Assistant/PDF/MathJax. Afecta a la copia diagnóstica y requiere volver a probar el candidato exacto. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r3-fmi-replacement.py` | `l7_r3_fmi_replacement_224127.log`, salida 0. Dos bibliotecas reemplazadas y ambas rutas simuladas con la FMU entregada. Recibo `RC6-fmi-replacement-evidence.json` SHA-256 `5182130d5d3994fe486e7cb8cf5abc565a5797c6f21286b5bb727940472f8db0`. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r3-compliance-materials.py` | `l7_r3_compliance_materials_223121.log`. Cuatro fuentes históricas verificadas y mapa inicial de materiales sin binarios. |

## Mantenimiento del stack nativo

La persona que prepara el candidato mantiene el inventario por ruta,
hash y productor. Revisa avisos antes de cada publicación y al recibir
un aviso de exposición material sobre una versión entregada. Durante
una corrección abierta, compara los nuevos builds del proveedor al
menos semanalmente hasta documentar una disposición. El autor decide
la promoción de artefactos. La determinación jurídica corresponde al
distribuidor con asesoramiento cualificado. El procedimiento es manual.

1. Consulta las publicaciones de seguridad de
   [CPython](https://github.com/python/cpython/security),
   [Expat](https://github.com/libexpat/libexpat/releases),
   [OpenSSL](https://openssl-library.org/news/vulnerabilities/),
   [Qt](https://wiki.qt.io/List_of_known_vulnerabilities_in_Qt_products),
   [MiniRacer](https://github.com/bpcreech/PyMiniRacer/releases),
   [Chromium y sus cambios de V8, ICU y PDFium](https://chromereleases.googleblog.com/),
   [pypdf](https://github.com/py-pdf/pypdf/security/advisories) y los
   productores de parsers y runtimes seleccionados. Contrasta cada
   aviso con la plataforma, build, dependencia estática o dinámica,
   patch efectivo y entrada que ejecuta la función.
2. Registra fecha del aviso, rango afectado, revisión fija, ruta y
   SHA-256 instalada, alcance de datos, límite efectivo y validación.
   Usa `FIXED AND VERIFIED`, `NOT APPLICABLE — EVIDENCED`,
   `MITIGATED — EVIDENCED / RISK DECISION REQUIRED`,
   `OPEN / BLOCKING` o `UNKNOWN / REQUIRES EVIDENCE`. La ubicación
   de un parche en una rama candidata y la identidad del binario
   verificado son evidencias distintas.
3. Si hay explotación activa, ejecución de código o corrupción a
   través de archivos, red o plugins que el producto procesa, suspende
   la promoción del candidato, conserva sus huellas, acota exposición
   y prepara un build correctivo. Si existe solo mitigación, presenta
   su alcance medido y la exposición restante al autor para una
   decisión independiente. Los requisitos de evidencia siguen vigentes.
4. Fija el origen, los hashes de ruedas, fuentes, parches y opciones
   efectivas de compilación. Refresca licencias y disponibilidad de
   fuentes para la identidad resultante. Para cambios ABI y de parsers
   combina regresión focal, origen de DLL, pruebas reales de FMU en
   ambos órdenes, corpus MathJax, PDF/RAG y diagnósticos de errores
   ordinarios. Registra las verificaciones pendientes según el
   método autorizado. Ejecuta la regresión sin build concurrente.
5. Usa [el procedimiento D1/D2 y de dossier](../operations/release_candidate_windows.md).
   Congela D1, construye D2 desde ese ZIP exacto y califica archivos,
   contención y ciclo de estado en un invitado limpio. Verifica los
   avisos del nuevo payload y la sustitución afectada. Conserva el
   informe independiente y solicita las decisiones restantes con las
   huellas exactas.
