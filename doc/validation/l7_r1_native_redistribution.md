# L7-R1 · Auditoría de redistribución nativa de RC4

La auditoría del 14 de noviembre de 2026 se refiere al producto de
`d7b78e6cf1980a2235e6d37d7c65837faf4bf4d6`. Las huellas de D1 y D2
coinciden con los recibos de [calificación de RC4](l7_windows_release_qualification.md).
D1 tiene SHA-256 `ee54a24d651838b58c565e4c484a0666a7ad0282b3b80de12625a3cb1b66df26`
y D2 `eb5480405074d6aebcfe6a54aadc9ca2ddcd9d5852c97c628dc573bca7e5294f`.
Se cotejaron `portable-manifest.json`, `shipped-dependencies.json`,
`wheels/runtime-wheels.json`, la extracción verificada y las recetas de
los paquetes Conda enlazados. El inventario de RC4 registró 70 distribuciones,
906 archivos nativos o binarios y 275 archivos de aviso o licencia.
Los binarios congelados conservaron sus huellas.

## Qt, PyFMI y Assimulo

| Componente entregado | Identidad y evidencia |
|---|---|
| PySide6 Essentials y Shiboken 6.11.2 | Ruedas Windows amd64 con SHA-256 `c8a29def77032773a30879f7f24415b5395ad08592d147c170824ef4c735dfc1` y `6ab0eba1c904455df621f9a6df3ca2bb896bab8670572d2bc4e37804ae91f19a`. El inventario contiene `Qt6Svg.dll` y `QtSvg.pyd` con huellas `1eac8f7415b311a88cb3cb4e25c3098d0e059c24c831fbbb13f43a80f0df06b7` y `2d128bbd2839aaad93f96d4d0705912065d2dcc20c92cb028f0441979bdb7280`. Las dos ruedas declaran una opción LGPL-3.0-only en sus metadatos y contienen el texto de referencia comercial. La extracción no aportó un texto LGPL/GPL dentro de estos dos paquetes. [Obligaciones publicadas por Qt](https://www.qt.io/development/open-source-lgpl-obligations). |
| PyFMI 2.22.0, `np2py312hb91199c_0` | Paquete Conda de SHA-256 `d0912e77807a50d137a2074fd9389904ea0d7c9e8da1a65805c815790d2f2596`. `app/pyfmi/LICENSE` y `licenses/conda/pyfmi/LICENSE` acompañan al producto. La receta Windows aplica `no_distutils.patch` y `static.patch`. La disponibilidad del archivo de fuente se verificó con su SHA-256, `fc4fb27e62364a7a2e9acbb93176f2e23d29f706b85247d887738862e5ad0c1f`. [PyFMI](https://github.com/modelon-community/PyFMI/tree/PyFMI-2.22.0). |
| Assimulo 3.6.0, `py312h5d292b3_0` | Paquete Conda de SHA-256 `62f2bb2ec8531d1e91e581c88094e5ce50a1fa195077e3902ef38c3f3ceb7110`. `app/assimulo/LICENSE`, los textos de `thirdparty` y `licenses/conda/assimulo/LICENSE` acompañan al producto. La receta Windows aplica `link.patch` y `no_distutils.patch`. La disponibilidad del archivo de fuente se verificó con SHA-256 `d1fc9fa1bb2921290de014dcda1fa04cdb85c1be613df225e75bbb5ed4e06ae4`. [Assimulo](https://github.com/modelon-community/Assimulo/tree/Assimulo-3.6.0). |

La descarga local verificó además Qt for Python 6.11.2, SHA-256
`cba47efbaad1bedd529725cbc14e21f156c7a19366f07b3edfbb076ffd7afdf8`,
y QtSvg 6.11.2, SHA-256
`d594337feca84c26fb67fe87b85e6a5c12fda404b611d905f9d138210c311876`.
Qt publica un archivo de fuentes completo de unos 972 MiB, SHA-256
`6dcfbca271d76a6502741a2c0dc6fc98ef7dd0b7b4cfd0abcebb285a86a26f33`.
Se verificaron su publicación y huella declarada. La descarga completa de
ese archivo queda pendiente. El registro de PySide6 informa de una
compilación del 14 de agosto. Los archivos de fuentes se publicaron el 18.
Falta cotejar los módulos y artefactos de terceros de la rueda Windows con
la receta, parches y configuración exacta de esa compilación.
[Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.2-src/pyside-setup-everywhere-src-6.11.2.tar.xz.mirrorlist) ·
[QtSvg](https://download.qt.io/archive/qt/6.11/6.11.2/submodules/qtsvg-everywhere-src-6.11.2.tar.xz.mirrorlist) ·
[Fuentes completas de Qt](https://download.qt.io/archive/qt/6.11/6.11.2/single/qt-everywhere-src-6.11.2.tar.xz.mirrorlist).

La rueda también entrega `app/PySide6/opengl32sw.dll`, de 20.639.544 bytes
y SHA-256 `34b444c016289b560662ff896deceb7f4b2c0723aed3d319ae167c9186ce42b3`.
Qt documenta ese nombre como su distribución Windows de Mesa llvmpipe
para el modo OpenGL por software. El inventario no localizó avisos
específicos de Mesa en el payload. Falta asociar esa huella con la versión
y configuración de Mesa/LLVM y cotejar los textos correspondientes. El
mismo cotejo por módulos debe cubrir las demás dependencias de terceros.
[OpenGL en Qt para Windows](https://doc.qt.io/qt-6/windows-graphics.html) ·
[Atribución de llvmpipe](https://doc.qt.io/qtcreator/qtcreator-binary-attribution-llvmpipe.html) ·
[Terceros en Qt](https://doc.qt.io/qt-6/licenses-used-in-qt.html).

La prueba de sustitución Qt 6.11.2 → 6.11.3 se hizo en una extracción
independiente de RC2, desde otro CWD y con el intérprete embebido.
Workbench, Help, el flujo simulado y MathJax pasaron en Windows con ambos
conjuntos. Los binarios Qt pertinentes coinciden con los de RC4.
Para PyFMI y Assimulo, los módulos de extensión son discretos. El recibo
de ejecución real de ambas rutas FMI valida el conjunto entregado. Falta
la prueba de sustitución con un par compatible construido por separado.
Los cambios de una pareja PyFMI/Assimulo o del cierre SUNDIALS requieren
volver a probar el uso separado y ambos órdenes de PyFMI/FMPy.

**LEGAL REVIEW REQUIRED · entrega LGPL.** La revisión debe aprobar la
modalidad de entrega al receptor de los textos LGPLv3 y GPLv3 aplicables,
los avisos, el código correspondiente exacto y la información de
sustitución de Qt, PySide6, Shiboken, PyFMI y Assimulo. Debe incluir las
modificaciones y los scripts de compilación pertinentes, así como las
licencias de terceros incorporados realmente. Los archivos descargados
forman una base comprobada para preparar esa entrega. El enlace de un tag,
el aviso general del producto y la prueba de sustitución cubren
obligaciones distintas. [Texto LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html) ·
[Orientación de Qt sobre LGPL](https://www.qt.io/development/open-source-lgpl-obligations).

## Runtime Microsoft en el payload

El cotejo verificó por ruta y SHA-256 81 DLL que coinciden con los nombres
de runtime Microsoft de la auditoría. Hay diez en `app/PySide6/` y diez
en `app/shiboken6/`, una en `app/pandas.libs/`, dos en `python/` y 58
en `native/`. Se registraron sus versiones PE. Entre las copias de las
ruedas hay DLL con igual nombre y diferente huella. En `native/`, 46
proceden de `ucrt 10.0.26100.0 h57928b3_0`, 11 de
`vc14_runtime 14.51.36247 h072b54c_43` y una de
`vcomp14 14.51.36247 h1c3f1cb_43`. Los tres directorios de
`licenses/conda/` contienen los términos que venían en sus paquetes.

La receta de UCRT identifica el paquete SDK de SHA-256
`bbaf94039238e84a532088189728133c3753a085a8c2ae060d5eb511ae610f97`.
La de VC y OpenMP identifica `vc_redist.x64.exe` de SHA-256
`843068991daaa1f73ad9f6239bce4d0f6a07a51f18c37ea2a867e9beca71295c`.
Microsoft documenta el despliegue local de UCRT y sus API sets, y
condiciona el derecho de redistribución de VC a los términos de la
herramienta y a una copia válidamente licenciada. La presencia de los
términos del proveedor acredita su entrega en RC4.
[UCRT y despliegue local](https://learn.microsoft.com/en-us/cpp/porting/upgrade-your-code-to-the-universal-crt) ·
[Lista REDIST de Visual Studio](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution).

**LEGAL REVIEW REQUIRED · DLL Microsoft.** Verificar la base de derechos
del distribuidor, las listas REDIST aplicables por origen y las
condiciones de redistribución de las copias provenientes de las ruedas,
CPython y el cierre Conda. La revisión necesita cotejar los archivos
exactos con los medios autorizados y decidir cómo conservar los términos.
La selección de los runtimes que realmente necesita el producto es una
tarea técnica y requiere repetir las pruebas en invitado limpio si cambia
un archivo del cierre.

## MathJax, V8, ICU, PDFium y FMU

| Componente entregado | Evidencia y disposición |
|---|---|
| MathJax 4.1.3 y contornos STIX Two | La receta `tools/agent/ux2_m_r/build.mjs` comprueba que el bundle toma código de los dos paquetes npm fijados en el manifest. Los 25 fragmentos de contornos son parte del bundle offline. El SHA-256 comprimido de RC4 es `59be6dce3f379a0d0c7878a83fd812f7c0dc565ebfb45d1db20718feb34b0150`, y el descomprimido `0bfa3b3f08a931c6af0eb4a5d4239352846aa15d87a590d976b058e7fd28d98f`. Son los bytes de la revisión correctiva `a8c8bf5`. Se incluyen Apache-2.0, la nota de adaptación y el aviso OFL-1.1 de STIX con su nombre reservado. El archivo npm fijado identifica los contornos distribuidos. Queda por acreditar la revisión exacta de los originales OTF que empleó el generador de MathJax y consignar la atribución como parte del conjunto final de avisos. [MathJax 4.1.3](https://github.com/mathjax/Mathjax-src/releases) · [STIX](https://www.stixfonts.org/). |
| MiniRacer 0.14.1, V8 e ICU | La rueda oficial de SHA-256 `4abd58c62c9955988dbc0cbf5a798914334fe570d2b192f8890bec20135ab6d1` conserva ISC y autores. `mini_racer.dll` tiene SHA-256 `9a63534671beffc351e025b8a53b4cfd95c172841b1b8b1cc99b40c9dc706b37` e `icudtl.dat` tiene `1cf67874b5a87a8363a86fb3f81e3cbbed54d389062dab8fb52308d5cf8c8612`. V8 informa 14.4.258.23. La receta usa `branch-heads/14.4`. El commit de referencia V8 `d75d178c137447df1a3e8830eae86b0bd72b9ac6` remite al ICU `a86a32e67b8d1384b33f8fa48c83a6079b86f8cd`. El recurso lleva textos V8, Strongtalk, fdlibm e ICU. Falta el recibo de compilación que vincule ambos binarios a commits, parches, configuración y bibliotecas enlazadas estáticamente para comprobar el alcance completo de los avisos. [Receta MiniRacer](https://github.com/bpcreech/PyMiniRacer/blob/v0.14.1/builder/v8_build.py) · [Rueda oficial](https://pypi.org/project/mini-racer/0.14.1/). |
| pypdf 6.21.4 y pypdfium2 5.15.2 | La rueda Windows de pypdfium2 tiene SHA-256 `74d1bace34fb01c660d0b64344d5a4b7d276942b7c6623c88ab59ea21c5acfbd`. `pdfium.dll` tiene SHA-256 `42d87f68957d745ce9377dfb1d8d63691e19082a7ec29ff421d22779d3142b29`. Su metadato informa `159.0.8149.0`, origen `sourcebuild-toolchained`, `flags: []` y `hash: null`. El directorio de licencias contiene 37 textos del wrapper y de opciones de compilación, incluidas variantes no activas. Los ensayos nativos de PDF validan el uso del binario. Queda por mapear a su commit exacto y a la lista de componentes compilados en Windows, así como sus parches. [pypdfium2 5.15.2](https://github.com/pypdfium2-team/pypdfium2/releases/tag/5.15.2) · [PDFium 8149](https://pdfium.googlesource.com/pdfium.git/+/refs/heads/chromium/8149). |
| FMU Ryu2022 | SHA-256 `44e71e5728609e74be1f9df502d6ea4feab44e375496abddaafa2c11dd3a5a78`. El recibo empaquetado identifica CybSim `4955da55448b6703d80d4014e7b0afa7ff4ee936` bajo BSD-3-Clause, OpenModelica `v1.28.0-dev.752+g997b1dbf27.cmake` y su opción BSD New, y winpthreads MIT/BSD-3-Clause. El cierre de avisos debe conservar las atribuciones concretas del FMU. No cambian los parámetros, ecuaciones ni dependencias científicas por esta auditoría. [Procedencia del FMU](../../models/models_mo/fmu/Ryu2022/PROVENANCE.md). |

RC4 incluye certifi 2026.10.23 y otra copia vendida por pip 26.2.1,
certifi 2026.6.17. Sus `cacert.pem` tienen SHA-256
`2ef52ad56b4803e264045c915e55c236cbfa045b84b81efefc218a19eb44bd2b` y
`bbc7e9c01d7551bb8a159b5dedd989b8ee3ce105aff522b68eb1b01bf854cab0`.
Ambas copias llevan su texto MPL-2.0. La verificación de entrega debe
abarcar las dos copias. El código en forma de fuente conserva avisos y
términos. Si se transmite código cubierto en forma ejecutable, se debe
facilitar al receptor el acceso a su fuente correspondiente.
[MPL-2.0](https://www.mozilla.org/en-US/MPL/2.0/).

Se cotejaron localmente los SHA-512 de los dos archivos npm 4.1.3 con el
manifest. El archivo de MathJax aporta su texto Apache. El de contornos
declara Apache para el código de tablas, y el aviso OFL de la geometría
se encuentra en la distribución PyxCybSim. PyPI publica declaraciones
de publicación que nombran los mismos SHA-256 que RC4 para MiniRacer
y pypdfium2. Identifican respectivamente `bpcreech/PyMiniRacer`,
workflow `build.yml`, y `pypdfium2-team/pypdfium2`, workflow `main.yaml`.
En ambas declaraciones el campo `predicate` es nulo. La consulta
reconcilia remitente y artefacto. El certificado adjunto a MiniRacer
identifica el commit `95b89887e74103a91747bca45a1e35ff0e1b81c3`,
que coincide con el tag, y el job de compilación Windows x64
`62109179520` del run `21554766024`. La publicación pypdfium2 incluye
además una declaración de build SLSA con el mismo SHA-256 de rueda,
el commit productor `03134b8716ca8791cefedb3ed7e3db12bbe865dd` y el
run `42640517128`. `gh attestation verify` verificó la declaración en la
rueda exacta, con el workflow, commit productor y runner alojado exigidos.
La dependencia resuelta de esa declaración es el repositorio del wrapper.
La rama PDFium `chromium/8149` resolvió a
`6688c576fd851f4159c6fae39396da50939de110` durante esta auditoría. Se
conserva como referencia upstream. Los endpoints de logs de los dos
jobs devolvieron HTTP 403 sin credenciales. Queda la validación
criptográfica de la declaración de publicación de MiniRacer y el
vínculo de build con los materiales, opciones y parches internos de
los dos proyectos.
[Publicación MiniRacer](https://pypi.org/integrity/mini-racer/0.14.1/mini_racer-0.14.1-py3-none-win_amd64.whl/provenance) ·
[Publicación pypdfium2](https://pypi.org/integrity/pypdfium2/5.15.2/pypdfium2-5.15.2-py3-none-win_amd64.whl/provenance) ·
[Atestación de build pypdfium2](https://github.com/pypdfium2-team/pypdfium2/releases/download/5.15.2/pypdfium2-attestation.json).

## Seguridad y mantenimiento

- **CPython 3.12.7.** SHA-256 del ZIP embebible
  `0d57bb6cb078b74d23dbfe91f77d6780d45bed328911609f1f7ee2ba1606bf44`.
  CPython 3.12.16 recoge correcciones posteriores para TLS, Expat y
  tarfile. Python 3.12.10 fue la última entrega oficial de binarios
  Windows de esta rama. Un candidato de mantenimiento requiere una
  fuente de binarios 3.12 con los parches de seguridad vigentes o un
  cambio explícitamente calificado de ABI. Verificar SSL y XML desde el
  propio intérprete, así como arranque, Qt, pip e importación y ejecución de
  los puentes nativos tras cada cambio.
  [Correcciones publicadas de CPython](https://www.python.org/downloads/release/python-31216/).
- **Qt 6.11.2.** Las correcciones publicadas para QtSvg
  CVE-2026-6210 y CVE-2026-8168 ya entran en este rango. RC4 también
  entrega `Qt6QuickVectorImage.dll`, `Qt6Network.dll` y sus componentes
  auxiliares. Los avisos CVE-2026-105923, CVE-2026-95620 y
  CVE-2026-116337 afectan a versiones de módulos presentes. El
  formateador del Asistente usa un `QTextDocument` cerrado,
  reconstruye SVG acotado y no usa QML VectorImage ni
  `QNetworkAccessManager`. La ausencia de llamadas directas en ese
  flujo limita su exposición observada. El intérprete nativo sí expone
  módulos entregados y queda pendiente la evaluación de rutas indirectas
  y el servicio de esos binarios. El ensayo de sustitución 6.11.3
  demuestra compatibilidad funcional focal. CVE-2026-116337 requiere
  una versión con la corrección o su parche calificado.
  [QtSvg CVE-2026-6210](https://www.qt.io/blog/security-advisory-type-confusion-and-heap-buffer-overflow-vulnerability-in-qt-svg-marker-handling) ·
  [QtSvg CVE-2026-8168](https://www.qt.io/blog/security-advisory-cve-2026-8168) ·
  [Qt Quick CVE-2026-105923](https://www.qt.io/blog/security-advisory-cve-2026-105923) ·
  [Avisos de Qt](https://wiki.qt.io/List_of_known_vulnerabilities_in_Qt_products) ·
  [Qt Network CVE-2026-116337](https://www.qt.io/blog/security-issue-cve-2026-116337).
- **V8, ICU y PDFium.** Los avisos de Chromium permiten identificar
  correcciones que cotejar con los commits y sus backports. Entre ellas
  figuran las alertas V8 CVE-2026-78899, CVE-2026-78938 y
  CVE-2026-79236 de agosto, y PDFium CVE-2026-121166,
  CVE-2026-121113 y CVE-2026-121179 de noviembre. Los datos del wrapper
  son insuficientes para declarar esos parches presentes o ausentes en
  los binarios de RC4. El proceso V8 limita tiempo, memoria y procesos
  hijos. La cobertura de archivos y red frente a un compromiso nativo es
  otra condición de la calificación. Las regresiones de cada actualización
  deben cubrir datos locales no confiables de PDF y de TeX, límites,
  cancelación, timeout, aislamiento nativo, PNG/SVG, Light/Dark y DPI.
  [Avisos Chromium de agosto](https://chromereleases.googleblog.com/2026/08/) ·
  [Aviso Chromium de noviembre](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop.html).

El responsable de mantenimiento debe quedar identificado antes de
publicar. En cada actualización debe registrar los avisos y su
aplicabilidad a los artefactos concretos, seleccionar las ruedas o
fuentes y parches verificados, actualizar el inventario y avisos y
reconstruir D1/D2 con la ruta de
[candidatos Windows](../operations/release_candidate_windows.md).
La evidencia de calificación debe referirse a los hashes de ese
candidato, con regresión focal y pruebas de producto y ciclo de vida.

## Recibos y disposición

`run_monitored.py --review-after 120 --hard-timeout 300 --label
l7-r1-native-redistribution -- <PowerShell> -NoProfile -File
notes/agent-runs/2026-11-14/l7_r1_native_receipts.ps1` salió 0.
`l7-r1-native-redistribution_192156.log` conserva la verificación D1/D2,
las 81 DLL y las cuatro fuentes descargadas y cotejadas. Las fuentes
quedaron en `dist/l7-r1-native-source-evidence/`. La prueba es estática.
La sustitución Windows tiene salida 0 en
`l7-qt-replaceability_181606.log`. El inventario del producto se conserva
en `release_PyxCybSim-1.2.0-l7-rc4_d1_exact_inventory_183524.log`, salida 0.
La verificación `gh attestation verify` de PDFium con fuente y workflow
fijados salió 0 en `l7-r1-pdfium-attestation_193256.log`.
Las fuentes descargadas y la comprobación de los binarios son evidencia
local de investigación.

**Puerta de redistribución bloqueada.** La disponibilidad observada de las
fuentes y la sustituibilidad demostrada de Qt acotan el trabajo restante.
Queda pendiente la entrega verificable del conjunto LGPL, el derecho de
redistribución de las DLL Microsoft, el cotejo final de avisos y
procedencia nativa, y un cierre técnico de parches y aislamiento. La
huella de RC4 sigue siendo la autoridad de la calificación existente.

El [dossier técnico de R3](l7_r3_native_compliance.md) continúa el cotejo
con RC6 y su sucesor. Conserva la correspondencia histórica de estas
cuatro fuentes e identifica qué materiales adicionales exige el nuevo
payload.
