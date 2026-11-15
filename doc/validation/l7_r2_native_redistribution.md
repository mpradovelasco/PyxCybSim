# L7-R2 · Mantenimiento y redistribución nativa de Windows

La [auditoría de RC4](l7_r1_native_redistribution.md) fija las identidades de partida y
documenta 70 distribuciones Python, 906 binarios, 275 archivos de avisos y
81 DLL de runtime Microsoft. Se partió del D1 congelado SHA-256
`ee54a24d651838b58c565e4c484a0666a7ad0282b3b80de12625a3cb1b66df26`.
La preparación local conserva ese artefacto y su instalador.

## Artefactos e inventario RC6

El candidato corresponde a `224312803c02b3e432b9766700a3c6b23b5162f2`.

| Artefacto local | Huella SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc6-portable-win64.zip`, 255.456.070 bytes | `fa72d27e4dee18fdc0c442db58390bb41118f4b635e1dc1b1823115980ef3407` |
| `PyxCybSim-1.2.0-l7-rc6-installer-win64.exe`, 177.125.161 bytes | `717db1698aae45dd14f1d70ca1f4eff23c087c5f88ecffe6a9de08085234dcd3` |
| `shipped-dependencies.json` | `714d2d631ca95ec485466b293108a7d8222a99e9c9bcd889b242f4b49ee261f7` |

El inventario exacto registra 70 distribuciones Python, 904 archivos binarios o
nativos y 285 archivos de licencia o aviso. El ZIP lleva dos DLL nativas menos
por la eliminación de las copias Conda de OpenSSL. Se añadieron once textos
de licencia y se retiró el aviso Conda de OpenSSL que correspondía a esas copias.
El ZIP embebido generado para este candidato tiene SHA-256
`c862a265d4992fd677caba7fbb94d59b495aca3e9f39b14340af3b04f0903ee9` y
se distingue de las dos entradas fijadas de Python. El archivo de inventario
independiente coincide byte a byte con el producido por el orquestador.
Los hashes de los dos artefactos se cotejaron localmente. El recibo
`release_PyxCybSim-1.2.0-l7-rc6_d2_input_equivalence_204249.log`, código de salida 0,
verifica la identidad con la entrada exacta de Inno. La comparación del producto
instalado en invitado se registra en la cualificación de Windows.

El catálogo de metadatos marca revisión adicional para Assimulo, certifi,
Matplotlib, OMPython, PyFMI, PySide6 Essentials y Shiboken. Las opciones BSD
de OMPython y los textos de Matplotlib permanecen documentados. La revisión
de avisos conserva las dos copias MPL-2.0 de certifi y los textos licenciatarios
de los componentes LGPL de esta auditoría.

## Selección y mantenimiento

| Componente | Evidencia técnica y disposición |
| --- | --- |
| CPython 3.12.16 | CPython ofrece esta versión solo como fuente. El constructor aplica `PC/layout --preset-embed` de esa fuente verificada a los binarios MSVC x86-64 de Astral 20261110 con ambos SHA-256 fijados. Se conserva la ABI cp312 de PyFMI y Assimulo y el arranque embebido. La sonda exige Python 3.12.16, OpenSSL 3.5.9, Expat 2.9.0 y SQLite 3.53.1. La versión incorpora la desconfianza TLS de eMudhra CVE-2026-115557 y la corrección tarfile CVE-2026-114583. [CPython 3.12.16](https://www.python.org/downloads/release/python-31216/) · [Publicación Astral 20261110](https://github.com/astral-sh/python-build-standalone/releases/tag/20261110). |
| Expat 2.9.0 | El Windows x64 comprobado conserva el Expat integrado en CPython, con enlaces estáticos en `pyexpat.pyd` y `_elementtree.pyd`. Expat 2.10.0 corrige CVE-2026-113351, CVE-2026-115506, CVE-2026-117610 y CVE-2026-118370. JATS desactiva DTD internas y entidades externas y limita longitud y estructura. El lector de metadatos de FMU analiza `modelDescription.xml` mediante ElementTree y el Python nativo permite parsear XML elegido por el usuario. Queda pendiente calificar una compilación corregida de ambos módulos o una entrega de CPython 3.12 con dichos parches. [Cambios de Expat 2.10.0](https://github.com/libexpat/libexpat/releases/tag/R_2_10_0). |
| OpenSSL 3.5.9 | Se retira el duplicado Conda 3.6.5, de rama fuera de soporte, y se comprueba el runtime cargado desde `python/`. Los avisos del 10 de noviembre cubren QUIC, AES-GCM-SIV y `CMS_encrypt()`. El producto usa TLS de Python sobre HTTP y las rutas examinadas carecen de QUIC y de llamadas explícitas a esas operaciones criptográficas. Python nativo permite consumir otras API en código de usuario. La publicación de la versión con correcciones 3.5.10 está prevista para el 1 de diciembre. [Aviso de OpenSSL](https://openssl-library.org/news/secadv/20261110.txt) · [Fin de servicio 3.6](https://openssl-library.org/post/2026-11-01-eol34-36/). |
| Qt y PySide6 6.11.3 | La actualización mantiene ruedas Windows amd64 compatibles con cp310-abi3, arquitectura dinámica y QtSvg. Qt 6.11.2 ya incluye las correcciones de SVG CVE-2026-6210 y CVE-2026-8168. La versión 6.11.3 corrige CVE-2026-105923 en QML VectorImage y CVE-2026-95620 en HTTP/2 de Qt Network. CVE-2026-116337 afecta a la recepción de respuestas HTTP en el módulo Qt Network entregado y sigue abierta. Los flujos de Asistente y Research usan HTTPX y urllib. El renderizado reconstruye SVG acotado y no entra en el tipo QML VectorImage. Python nativo puede usar explícitamente Qt Network. El 15 de noviembre PyPI aún no ofrecía Essentials 6.12.1 o 6.8.10 para calificar la corrección. Qt publica además dos parches 6.11. [Qt CVE-2026-105923](https://www.qt.io/blog/security-advisory-cve-2026-105923) · [Qt CVE-2026-95620](https://www.qt.io/blog/security-advisory-cve-2026-95620) · [Qt CVE-2026-116337](https://www.qt.io/blog/security-issue-cve-2026-116337). |
| pypdf 7.1.0 | Sustituye 6.21.4 para incorporar correcciones del productor de consumo de memoria al procesar referencias cruzadas, formularios XFA e imágenes. Los filtros fijos del paquete se cargan antes del bloqueo de E/S del lector. Se mantiene la barrera de E/S durante el análisis. Las pruebas comprueban límites de descompresión, inspección, selección, cifrado, acciones y contenido adjunto. [Publicación 7.1.0](https://github.com/py-pdf/pypdf/releases/tag/7.1.0) · [Avisos pypdf](https://github.com/py-pdf/pypdf/security/advisories). |
| pypdfium2 5.15.2 y PDFium 159.0.8149.0 | El visor local carga el DLL discreto al abrir un PDF seleccionado. La rueda conserva su atestación y avisos. Google anunció CVE-2026-121113 y CVE-2026-121179 para PDFium en Chrome. Falta enlazar la rueda con la revisión, parches y configuración de su propio PDFium para trasladar cada corrección al binario exacto. La contención del renderizador de matemáticas corresponde a otro proceso y no cubre este DLL. [Publicación pypdfium2](https://github.com/pypdfium2-team/pypdfium2/releases/tag/5.15.2) · [Avisos PDFium del productor Chrome](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop.html). |
| MiniRacer 0.14.1, V8 14.4.258.23 e ICU | Se conservan la rueda Windows y los recursos de RC4. Los avisos V8 de Chrome requieren correlacionar la rama, parches y configuración del DLL de MiniRacer. El commit de ICU identificado en la fuente V8 es una referencia, hasta obtener la procedencia del archivo de datos y del código incorporado. Los límites y la contención Windows de la parte R2-S complementan esta investigación. [MiniRacer](https://github.com/bpcreech/PyMiniRacer/releases/tag/v0.14.1) · [Avisos V8 de Chrome](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop_01744469280.html) · [Seguridad de ICU](https://github.com/unicode-org/icu/security). |
| MathJax 4.1.3 y STIX Two | Se conservan los recursos aceptados, las huellas del bundle y los textos Apache/OFL. La referencia de los contornos es el paquete npm MathJax STIX Two del generador. La revisión de los archivos tipográficos originales permanece en la auditoría de RC4. |
| PyFMI, Assimulo, SUNDIALS y FMPy | Se conservan PyFMI 2.22.0 `np2py312hb91199c_0`, Assimulo 3.6.0 `py312h5d292b3_0`, SUNDIALS 7.1.1, FMI Library 3.0.4 y FMPy 0.3.20. El binario FMU Ryu2022 y su procedencia científica conservan su identidad. |

`Qt6Xml.dll` y `QtXml.pyd` también están en RC6. Qt clasifica
CVE-2026-15037 como baja. Requiere insertar texto no confiable en
comentarios, nodos CDATA o instrucciones de procesamiento de QDom y
serializarlos. Se buscó esa ruta en `core/` y `gui/` sin encontrar
uso de QDom o QtXml. Los clientes nativos pueden usar ese módulo. Qt
6.12 cambia la política predeterminada y Qt publica una mitigación
para consumidores de 6.11. Incorporar el cotejo al seleccionar las
próximas ruedas. [Aviso oficial de QtXml](https://www.qt.io/blog/security-advisory-cve-2026-15037-xml-injection).

## Materiales locales de fuente y avisos

`dist/l7-r2-native-source-evidence/SOURCE-EVIDENCE.json` registra 89 archivos,
con SHA-256 `fed432deed814f2027163617d4743846e59ee08a85ca46007a19a61ed55c0261`
del propio recibo. Incluye la fuente completa de Qt 6.11.3 verificada y verificación
independiente de los archivos QtBase y QtSvg. Las ruedas son
`pyside6_essentials-6.11.3-cp310-abi3-win_amd64.whl` con SHA-256
`ea61687d2c27f8cc7a851c259481be1001dbffa3bebacea4491d9905e7a5d0cf` y
`shiboken6-6.11.3-cp310-abi3-win_amd64.whl` con SHA-256
`1d38919492d08417b7579ad077bc81110d05183d21eb21d66316bc556140a8a3`.

| Fuente o material | SHA-256 o ubicación exacta |
| --- | --- |
| Qt completo 6.11.3 | `ad0112f2aef1b94b42a7ab653cebda2f7fc9ba88ef509ec456b17be80b0bfdab`, 1.020.081.224 bytes. [Fuente oficial](https://download.qt.io/official_releases/qt/6.11/6.11.3/single/qt-everywhere-src-6.11.3.tar.xz). |
| QtBase y QtSvg 6.11.3 | `46de0710b594945a5d446ae44354daa386141c6903c53781b2ca547bc62f8f8f` y `9bdf6fa4b5a2d91c3eaa2edd12263fdff0ae19d0ac25d3c99946cd4189a07123`. [Submódulos oficiales](https://download.qt.io/official_releases/qt/6.11/6.11.3/submodules/). |
| Qt for Python 6.11.3 | `050819cb05e14d6689f42b56e4fa9c8ff63be2bb339e0c094c45b990b7cabde1`. De este archivo proceden los nuevos textos GPLv3/LGPLv3 bajo `licenses/qt/` en el producto. [Fuente oficial](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.3-src/pyside-setup-everywhere-src-6.11.3.tar.xz). |
| PyFMI y Assimulo | `fc4fb27e62364a7a2e9acbb93176f2e23d29f706b85247d887738862e5ad0c1f` y `d1fc9fa1bb2921290de014dcda1fa04cdb85c1be613df225e75bbb5ed4e06ae4`. El recibo contiene los paquetes Conda exactos, manifiestos de rutas, textos de licencia, recetas Windows y parches `no_distutils.patch`, `static.patch` y `link.patch`. Se eligió LGPL-3.0-only y los módulos nativos siguen siendo discretos. |
| CPython y OpenSSL | Fuente CPython `b5796915dc45ff745cfb4e990a7e7c93d6f546328a102ce31448d69ebc37575c`. Astral Windows stripped `355ee61b8207b91574491b1c6dc9b0ebb4408fc56bfafe498f3ef439314b52dc`. Astral Windows full `b7349ee5a36e10d2cab221822b6b0c0ad0ac715f17d4d78658c5d3c2c81c2500`. El archivo full aporta `PYTHON.json` y los nueve textos en `licenses/python/`, incluido Apache-2.0 de OpenSSL. |

El binario de Mesa llvmpipe en la rueda 6.11.3, `app/PySide6/opengl32sw.dll`,
tiene SHA-256 `726643a849cf529fb441756f0c88f557120338d0392f0db12361d6e6a850542a`.
El propio binario declara Mesa 11.2.2 y LLVM 3.6.2. Coincide con tres archivos
binarios oficiales de Qt al excluir el checksum PE, el directorio de firma
y los bytes de las firmas. El SHA-256 normalizado es
`d303dd60bbf11418063f4bb72292e481ca1e88d84915fbd049a21666b92c0ee0`.
El material local `mesa-llvm/` conserva fuentes de ambas versiones, avisos
originales y recibo de comparación
`mesa-loader-identities.json`, SHA-256
`4db67a1417f9e58695a97a40a9b12f417bba6a1fa0aeec6e07e5cde1cfc62469`.
El cotejo identifica el contenido ejecutable suministrado por Qt. Aún
faltan sus opciones y parches exactos, y confirmar la entrega al receptor
de los textos de Mesa y LLVM que corresponden al binario.
[Binarios publicados por Qt](https://download.qt.io/development_releases/prebuilt/llvmpipe/windows/) ·
[Mesa 11.2.2](https://docs.mesa3d.org/relnotes/11.2.2.html) ·
[Licencia LLVM 3.6.2](https://releases.llvm.org/3.6.2/LICENSE.TXT).

**Pendiente técnico · correspondencia y sustitución.** Queda asociar los
módulos y terceros de las ruedas con los parches, configuración y scripts
efectivos de compilación, en particular Mesa/LLVM de `opengl32sw.dll`.
Falta completar los avisos para ese binario. El material local incorpora
las fuentes verificadas y las recetas recuperadas. Falta la prueba de
sustitución de PyFMI/Assimulo por compilaciones compatibles distintas.
El índice Conda del productor ofrecía un solo build Windows cp312 por
versión seleccionada. En RC6 se verificó la sustitución en una copia
desechable de los conjuntos Qt/PySide6/Shiboken 6.11.3 y 6.11.2 con el
intérprete entregado, el broker contenido y el renderizado MathJax.

**LEGAL REVIEW REQUIRED · modalidad de entrega LGPL.** Una vez completa la
correspondencia, confirmar qué modalidad de entrega u oferta a receptores
cubre las ruedas de Qt/PySide6/Shiboken y los binarios de PyFMI/Assimulo,
incluidas las condiciones de sustitución que se deben comunicar.
[Condiciones y obligaciones Qt](https://www.qt.io/development/open-source-lgpl-obligations) · [Texto LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html) · [Atribución Mesa llvmpipe](https://doc.qt.io/qtcreator/qtcreator-binary-attribution-llvmpipe.html).

RC6 contiene además `app/PySide6/resources/icudtl.dat` de la familia ICU 74,
SHA-256 `5070de99fbd8a48378543511fb7a072f85bf36f94b4f4e1d420d54be1435d6f1`.
MiniRacer lleva un archivo distinto, de la familia ICU 77, SHA-256
`1cf67874b5a87a8363a86fb3f81e3cbbed54d389062dab8fb52308d5cf8c8612`.
Las ruedas Essentials aportan también plugins y stubs de Qt PDF y Qt
WebEngine. Las importaciones PE de `qpdf.dll`, `pdfquickplugin.dll` y
`qwebengineview.dll` requieren Qt6Pdf, Qt6PdfQuick o Qt6WebEngineWidgets,
ausentes del ZIP junto con Qt6WebEngineCore. Queda atribuir el archivo ICU 74
que sí se distribuye y precisar su procedencia Chromium. El visor del
Workbench emplea el DLL separado de pypdfium2.
[Recursos ICU de Qt WebEngine](https://doc.qt.io/qt-6/qtwebengine-deploying.html).

**LEGAL REVIEW REQUIRED · runtime Microsoft.** Contrastar los archivos Microsoft
de las ruedas Qt, Shiboken y pandas, el nuevo origen CPython Astral y los paquetes
Conda UCRT/VC/OpenMP con los medios autorizados y sus listas REDIST. Los
paquetes Conda aportan las recetas, manifiestos y términos exactos. Las DLL
Conda se copian de un prefijo de construcción y su procedencia queda vinculada
al paquete. La distribución contiene copias app-local de otros proveedores. El cotejo por ruta, bytes y origen identifica una DLL de pandas, diez
de Qt, diez de Shiboken, dos de CPython Astral, 46 del paquete Conda UCRT,
once de VC y uno de OpenMP. Hay diez grupos de nombres de DLL repetidos. Cada
aparición de un grupo tiene una huella distinta. El recibo final
`PyxCybSim-1.2.0-l7-rc6-microsoft-runtime.json`, SHA-256
`0889b8bb3848603a72dd738ff93c62279447a54db5ad77262fcd2e0fade45500`,
identifica las copias y las enlaza con las ruedas, los paquetes Conda o
el binario de Astral. Las versiones y nombres internos PE figuran en
`PyxCybSim-1.2.0-l7-rc6-microsoft-file-versions.json`, SHA-256
`95532447323535df7c98cd631311e96fbaa4e463ae4b6ed58d1edcc5c498c565`.
Las copias se conservaron para verificar en otro ensayo cuál puede eliminarse
para cada consumidor y repetir las pruebas instaladas. La revisión debe
confirmar los derechos del distribuidor sobre cada origen y las condiciones
de estas copias en D1 y D2. [Microsoft UCRT app-local](https://learn.microsoft.com/en-us/cpp/porting/upgrade-your-code-to-the-universal-crt) · [Lista REDIST de Visual Studio](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution).

## Evidencia focalizada

Los logs residen en `notes/agent-runs/2026-11-15/` del worktree de ejecución.

| Validación | Salida y recibo |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox tests/test_d4a_shipped_pip_contract.py tests/test_l7_portable_resources.py tests/test_d1_portable_pth_ordering.py` | 25 pruebas, código 0, `pytest_sandbox_all_testpaths_202045.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 tests/test_llm_research_pdf.py` | 24 pruebas, código 0, `pytest_sandbox_all_testpaths_202448.log`. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r2-runtime-compatibility.py` con `run_monitored.py` | Código 0, `l7-r2-runtime-compatibility_201957.log`. Intérprete embebido del montaje nuevo aplicado a una copia de RC4, `PATH` de Windows, ambos órdenes de importación y simulación del FMU en PyFMI/FMPy, carga de QtSvg y OMPython/ZeroMQ, y extracción del PDF de dos páginas. Evidencia diagnóstica anterior al build coordinado. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r2-native-source-receipt.py` con `run_monitored.py` | Código 0, `l7-r2-native-source-receipt_202314.log`. Cotejo de archivos de fuentes y manifiesto local. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r2-runtime-origin.py PyxCybSim-1.2.0-l7-rc6` con `run_monitored.py` | Código 0, `l7-r2-rc6-runtime-origin-final_204346.log`. Contraste del ZIP real, su manifiesto y el instalador, más origen y huella de cada DLL Microsoft. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r2-qt-icu-plugin-audit.py` con `run_monitored.py` | Código 0, `l7-r2-qt-icu-plugin-audit_204405.log`. Importaciones PE de tres plugins y SHA-256 de los archivos ICU. |
| `python -I -B notes/agent-runs/2026-11-15/l7-r2-qt-replacement.py` con `run_monitored.py` | Código 0, `l7-r2-qt-replacement_204251.log`. Dos copias desechables verificadas por archivo, mismo intérprete y broker de RC6, conjuntos completos PySide6/Shiboken de RC6 6.11.3 y RC4 6.11.2. Cada conjunto produjo dos imágenes MathJax sin diagnósticos desde el CWD de la prueba y con PATH de Windows. QtSvg tiene respectivamente SHA-256 `a3b777c531af16bd7c7329ee33f9d5d8e6d6b15b32b638013fd8a314ab0432cd` y `1eac8f7415b311a88cb3cb4e25c3098d0e059c24c831fbbb13f43a80f0df06b7`. |

## Servicio de vulnerabilidades

1. El mantenedor que prepara el candidato consulta las publicaciones de seguridad de CPython,
   OpenSSL, Expat, Qt, MiniRacer/V8, ICU, MathJax/STIX, pypdf y PDFium antes de cada
   propuesta de distribución. Contrasta avisos con los componentes de la última entrega,
   sus SHA-256 y las rutas que la aplicación o sus clientes nativos exponen.
2. Registra el aviso, rango, severidad, requisito de entrada, versión fija y evidencia
   de presencia y alcanzabilidad. Los datos de la rama upstream y las declaraciones
   de producción se registran junto al binario exacto y sus incertidumbres.
3. Actualiza solo entradas afectadas y fija los hashes. Añade los textos y las
   fuentes correspondientes. Ejecuta los tests focalizados y el sandbox canónico.
   Para Python/Qt/SSL comprueba la ABI, rutas de carga, solo dependencias locales,
   IPv4/IPv6 donde corresponda, Ayuda, renderizado y la matriz FMU. Para un
   cambio en PDF comprueba límites y selección con archivos locales de prueba.
4. Ejecuta `tools/agent/build_release_candidate.py` con nombre explícito,
   `--iscc`, `--conda-prefix`, `--cache` y, si hay replay, `--runtime-lock`
   del conjunto aprobado. Conserva el manifest de D1, identidad de D2, inventario,
   avisos y documentación de fuentes en el recibo de esa revisión.
5. Califica D1 y D2 en el invitado limpio, repite la sustitución pertinente y
   completa la revisión y el registro de aceptación del autor antes de publicar.

El [dossier técnico de R3](l7_r3_native_compliance.md) registra la
remediación de Expat, el inventario Microsoft por origen y los pendientes
que subsisten. El [informe de procedencia del renderizado](l7_r3_rendering_provenance.md)
documenta las identidades verificadas y las brechas de build.
