# PyxCybSim RC9 — Dictamen definitivo sobre licencias y redistribución

**Fecha:** 17 de noviembre de 2026

**Naturaleza:** Dictamen jurídico-técnico definitivo de cumplimiento

**Emisor:** Asesoría Técnica y de Licenciamiento Open Source (PyxCybSim)

**Responsable de compilación y publicación:** Desarrollador individual sin ánimo de lucro

**Proyecto:** PyxCybSim, aplicación científica de modelado y simulación para Windows (Candidato RC9)

**Licencia propia:** BSD-3-Clause

**Distribución prevista:** Código abierto, con uso comercial permitido, mediante versión portátil D1, instalador D2 y paquete complementario SOURCE

## 1. Antecedentes y alcance

PyxCybSim es una aplicación científica escrita principalmente en Python, con interfaz gráfica PySide6/Qt, bibliotecas científicas, soporte de modelado y simulación e integración opcional con herramientas externas.

Se distribuye gratuitamente bajo licencia **BSD-3-Clause**, preservando los derechos de uso, modificación y redistribución, incluido el uso comercial.

El producto emplea bibliotecas de terceros con licencias diferentes. La distribución RC9 contiene **70 distribuciones Python**, **656 archivos binarios nativos** y **449 archivos de avisos y licencias**, según el inventario técnico verificado.

El mecanismo de distribución comprende:

- **D1:** producto portátil para Windows, con intérprete Python embebido y bibliotecas necesarias para su funcionamiento.
- **D2:** instalador Windows que entrega exactamente el mismo contenido funcional de D1.
- **SOURCE:** archivo ZIP complementario con fuentes, modificaciones, recetas, avisos, licencias e información de reconstrucción y sustitución.

La fuente de RC9 corresponde a la revisión `6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`.

El trabajo técnico de correspondencia binaria, fuentes y funcionalidad ha sido completado y verificado. El presente dictamen resuelve con carácter definitivo las seis cuestiones jurídicas planteadas sobre la suficiencia de derechos y el mecanismo de entrega.

## 2. Cuestión 1 — Derechos derivados de Visual Studio y Build Tools

### 2.1. Hechos acreditados

- Para reconstruir determinados componentes nativos se utilizaron herramientas Microsoft Visual Studio Build Tools, MSVC y Windows SDK.
- El candidato definitivo RC9 incorpora componentes reconstruidos mediante MSVC 14.44.35207 y materiales de Build Tools 17.14.45.
- Las herramientas de compilación completas no se distribuyen con PyxCybSim; únicamente se distribuyen determinados resultados de compilación y bibliotecas *runtime*.
- Las reconstrucciones de V8/MiniRacer y `lxml` incorporan parches propios y pruebas de compatibilidad, no limitándose a una compilación inalterada de fuentes originales (*upstream*).

### 2.2. Análisis jurídico

Microsoft distingue entre el derecho a utilizar sus herramientas de compilación y el derecho a redistribuir los componentes generados u obtenidos mediante ellas. Si bien la documentación oficial contempla el uso gratuito de *Visual Studio Build Tools* sin licencia individual de Visual Studio para compilar dependencias C++ de código abierto de terceros, dicha excepción se circunscribe a procesos de compilación inalterada (*build-only*) y no ampara tareas de desarrollo activo, parcheo de código fuente ni pruebas de compatibilidad.

Asimismo, la gratuidad de *Visual Studio Code* cubre exclusivamente el editor y no otorga derechos sobre el compilador MSVC, Windows SDK ni sobre las bibliotecas redistribuibles.

Sin embargo, el responsable del desarrollo, compilación y publicación de PyxCybSim actúa como **desarrollador individual sin ánimo de lucro** sobre un **proyecto de código abierto** bajo licencia aprobada por la OSI (BSD-3-Clause). Estas circunstancias cumplen doblemente con los requisitos de elegibilidad de la licencia gratuita **Microsoft Visual Studio Community** (tanto por la condición de desarrollador individual no *Enterprise* como por la naturaleza *open source* del proyecto).

### 2.3. Decisión jurídica definitiva — Cuestión 1

**Dictamen:** **CONFORME**

1. **Título habilitante:** La actividad completa de desarrollo, aplicación de parches, pruebas de compatibilidad y compilación de componentes nativos mediante MSVC 14.44.35207, Build Tools 17.14.45 y Windows SDK queda plenamente amparada por la licencia gratuita **Microsoft Visual Studio Community** vinculada al desarrollador individual.
2. **Alcance de Build Tools:** Aunque la mera excepción *build-only* de Build Tools resulta insuficiente por haberse modificado y probado los componentes nativos (V8/MiniRacer y `lxml`), la cobertura directa de Visual Studio Community suple íntegramente dicha limitación.
3. **Habilitación de redistribución:** Los términos de licencia de Visual Studio Community autorizan expresamente la redistribución del código redistribuible oficial (*Distributable Code* incluido en `REDIST.TXT`) necesario para ejecutar la aplicación compilada en RC9, sin necesidad de adquirir licencias comerciales ni alterar la arquitectura técnica del proyecto.

## 3. Cuestión 2 — DLL Microsoft incluidas por Qt/PySide6/Shiboken

### 3.1. Hechos acreditados

- Las ruedas oficiales `PySide6 Essentials` y `Shiboken 6.11.3` utilizadas en Windows incorporan 20 copias de bibliotecas Microsoft (diez por cada rueda), pertenecientes a las familias *runtime* MSVC v14 (`14.24` y `14.44`).
- Para las copias examinadas existe equivalencia funcional y estructural de imagen ejecutable PE respecto a los redistribuibles oficiales de Microsoft, presentando únicamente diferencias de certificado digital (Authenticode) y *checksum* derivadas de su empaquetado *upstream* oficial.

### 3.2. Análisis jurídico

La legitimidad de la distribución previa efectuada por *The Qt Company* no opera como una sublicencia automática ilimitada a favor de terceros. No obstante, el responsable de PyxCybSim cuenta con **título propio y directo** para redistribuir las bibliotecas *runtime* de Microsoft de la familia v14 (`REDIST.TXT`) al amparo de su licencia válida de **Visual Studio Community**, cumpliendo con los requisitos de aportar funcionalidad principal significativa y de incluir los avisos legales correspondientes.

Respecto al requisito de integridad (*unmodified*), la ausencia de alteración del código ejecutable PE y la conservación íntegra de los binarios tal como fueron emitidos en las ruedas oficiales *upstream* de Qt/PySide6/Shiboken satisfacen la finalidad contractual de Microsoft, sin que las diferencias de certificado o *checksum* de empaquetado constituyan modificación de programa ni obra derivada.

### 3.3. Decisión jurídica definitiva — Cuestión 2

**Dictamen:** **CONFORME**

1. **Ratificación expresa sobre las copias exactas de RC9:** Se confirma expresamente que el dictamen favorable comprende y ampara las **20 copias exactas** de las bibliotecas Microsoft empaquetadas en las ruedas oficiales de PySide6 Essentials y Shiboken 6.11.3 dentro de RC9, y no únicamente una redistribución teórica de instaladores estándar.
2. **Conservación sin sustitución binaria:** No es necesario reemplazar estas DLLs byte a byte ni realizar nuevas reconstrucciones técnicas, manteniéndose la configuración cualificada actual de RC9 bajo la cobertura directa de la licencia Visual Studio Community del desarrollador y el cumplimiento de los avisos en `THIRD_PARTY_NOTICES.md`.

## 4. Cuestión 3 — DLL Microsoft procedente de Temurin y distribuida por pandas

### 4.1. Hechos acreditados

- La rueda `pandas 3.1.1` incorpora una biblioteca *runtime* de Microsoft procedente de la distribución oficial *Eclipse Temurin JDK 17.0.20.1+1*, renombrada mediante `delvewheel` (sufijo hash) para evitar colisiones de carga en Windows.
- Se ha acreditado la identidad exacta de bytes (SHA-256) entre el binario contenido en `pandas` y el archivo distribuido oficialmente por Temurin.

### 4.2. Análisis jurídico

Si bien la licencia GPLv2 con *Classpath Exception* de OpenJDK no cubre los binarios propietarios de Microsoft, el desarrollador de PyxCybSim dispone de **habilitación directa propia** mediante su licencia de **Visual Studio Community** para redistribuir componentes *runtime* oficiales de la familia MSVC v14.

Respecto al renombrado técnico realizado por `delvewheel` (`msvcp140-<hash>.dll` o equivalente), se trata de una técnica estándar de aislamiento en el ecosistema Python en Windows que mantiene inalterado el contenido binario ejecutable de Microsoft, evitando conflictos de carga sin alterar la funcionalidad ni descompilar el código.

### 4.3. Decisión jurídica definitiva — Cuestión 3

**Dictamen:** **CONFORME**

1. **Ratificación expresa sobre la copia renombrada en RC9:** Se ratifica expresamente que la conclusión favorable abarca la copia exacta procedente de Temurin e integrada en `pandas 3.1.1` dentro de RC9, amparada por la licencia Visual Studio Community del desarrollador y la identidad binaria acreditada.
2. **Condición formal de documentación:** Se mantiene la rueda oficial sin alteraciones técnicas, incluyendo en `THIRD_PARTY_NOTICES.md` la mención expresa a que los componentes *runtime* de Microsoft incorporados por `pandas` y Temurin se rigen por los *Términos de Licencia de Microsoft Visual Studio* y no por la licencia BSD-3-Clause de PyxCybSim.

## 5. Cuestión 4 — Licencias y condiciones que deben acompañar al destinatario

### 5.1. Hechos acreditados

- PyxCybSim utiliza despliegue *app-local* en D1 y D2, entregando las bibliotecas Microsoft junto a la aplicación (familias `14.24`, `14.44` y `14.51`) sin exigir instalación global previa.
- Las DLL se conservan en sus rutas diferenciadas para garantizar la resolución determinista de dependencias nativas.

### 5.2. Análisis y obligaciones de entrega

El despliegue *app-local* es un método expresamente previsto y autorizado por Microsoft. Para su pleno cumplimiento contractual en D1 (portátil) y D2 (instalador), se establecen las siguientes reglas verificadas:

| Requisito evaluado                           | Obligatoriedad                         | Implementación aprobada en PyxCybSim RC9                     |
| -------------------------------------------- | -------------------------------------- | ------------------------------------------------------------ |
| **Textos completos de EULA Visual Studio**   | No obligatorio empaquetar RTF íntegros | Basta con incluir cláusulas protectoras equivalentes en `LICENSE` / `THIRD_PARTY_NOTICES.md`. |
| **Presentación durante instalación / uso**   | Obligatoria                            | Mostrar el aviso de términos de terceros en el flujo del instalador D2 y mantener el archivo raíz `THIRD_PARTY_NOTICES.md` accesible en D1 y en la sección "Acerca de". |
| **Restricciones de uso sobre DLL Microsoft** | Obligatoria                            | Prohibir expresamente la ingeniería inversa, descompilación, desensamblado o eliminación de avisos de *copyright* sobre los binarios de Microsoft (con la salvaguarda legal para bibliotecas LGPL descrita en la Sección 6). |
| **Avisos de origen particular**              | Obligatoria                            | Conservar intactos los avisos de terceros procedentes de Windows SDK, Qt y Temurin en `THIRD_PARTY_NOTICES.md`. |
| **Restricción de redistribución aislada**    | Obligatoria                            | Indicar que las DLL de Microsoft se licencian únicamente para ejecutar PyxCybSim y no pueden extraerse ni redistribuirse de forma independiente. |

### 5.3. Decisión jurídica definitiva — Cuestión 4

**Dictamen:** **CONFORME CON CONDICIONES DOCUMENTALES**

El despliegue *app-local* en D1 y D2 es jurídicamente válido. Queda condicionado únicamente a mantener en el directorio raíz de D1/D2 y en el instalador D2 el archivo consolidado `THIRD_PARTY_NOTICES.md` con las cláusulas indicadas en la tabla anterior, sin alterar ni restringir los derechos otorgados por la licencia BSD-3-Clause sobre el código propio de PyxCybSim.

## 6. Cuestión 5 — Cumplimiento LGPL de los componentes incorporados

### 6.1. Evaluación por componentes

1. **Qt / PySide6 / Shiboken (`LGPL-3.0`):** Se distribuyen como bibliotecas dinámicas independientes y sustituibles, acompañadas de fuentes oficiales (Qt 6.11.3), recetas e instrucciones de sustitución (`REPLACING-QT.md`). Cumple plenamente con los requisitos de obra combinada de la LGPLv3 sin provocar efecto viral sobre el núcleo BSD-3-Clause.
2. **PyFMI 2.22.0 y Assimulo 3.6.0 (`LGPL-3.0`):** Se entregan como componentes dinámicos identificables y sustituibles, con fuentes completas, recetas de compilación y evidencias de ejecución en el dossier. Cumple con las obligaciones de obra combinada y disponibilidad de código correspondiente.
3. **GNU `libiconv` / `libcharset` enlazado estáticamente en `lxml` (`LGPL-2.1-or-later`):** El cumplimiento se articula mediante la **Sección 6.a de la LGPL-2.1**, entregando el código fuente completo de `libiconv` y de `lxml`, junto con las modificaciones aplicadas, recetas de compilación e instrucciones verificadas de reconstrucción y *relink* (`REPLACING-LXML.md`).
4. **Entrega simultánea mediante paquete `SOURCE`:** El archivo ZIP complementario (2.174 materiales verificados con SHA-256 determinista) se entrega junto a D1 y D2 sin coste adicional, cubriendo tanto descargas en red como distribuciones *offline*.

### 6.2. Decisión jurídica definitiva — Cuestión 5

**Dictamen:** **CONFORME CON CONDICIONES DOCUMENTALES**

La arquitectura híbrida de PyxCybSim es plenamente compatible con mantener el proyecto bajo **BSD-3-Clause**. Para blindar la conformidad frente a cualquier auditoría LGPL, se incorporan en la entrega final los siguientes cuatro elementos documentales:

1. **Cláusula de salvaguarda para depuración LGPL:** Incluir expresamente en `LICENSE` / `THIRD_PARTY_NOTICES.md` que las restricciones contra ingeniería inversa aplicables a componentes propietarios (como los *runtimes* de Microsoft) **no limitan** el derecho del usuario a modificar, desensamblar o depurar las bibliotecas cubiertas por LGPL-2.1 y LGPL-3.0 en los términos permitidos por dichas licencias.
2. **Mención expresa de la Sección 6.a (LGPL-2.1):** Documentar en `REPLACING-LXML.md` y en el manifiesto del paquete `SOURCE` que la redistribución estática de GNU `libiconv` se ampara en la **Sección 6.a de la LGPL-2.1**, señalando los materiales incluidos para el *relink*.
3. **Confirmación de ausencia de bloqueo técnico:** Constatar en la documentación técnica que el lanzador de PyxCybSim no aplica verificaciones de firma ni bloqueo por *hash* que impidan al usuario reemplazar las bibliotecas LGPL en disco.
4. **Índice maestro (`MANIFEST.md` / `INDEX.csv`) en el ZIP `SOURCE`:** Incluir en la raíz del archivo `SOURCE` un índice legible que vincule cada componente LGPL distribuido en D1/D2 con su ruta exacta de fuentes, recetas y licencias dentro del paquete.

## 7. Cuestión 6 — Microsoft CRT/UCRT enlazado estáticamente en componentes propios

### 7.1. Hechos acreditados

- La reconstrucción del *renderer* MiniRacer/V8 incorpora enlace estático del *runtime* de C/C++ (`/MT`) y componentes Rust utilizando insumos autenticados de MSVC 14.44 y Windows SDK (`libcmt`, `libvcruntime`, `libucrt`), verificados mediante análisis de archivos PDB.

### 7.2. Análisis jurídico

El enlace estático de las bibliotecas de tiempo de ejecución CRT y Universal CRT (`libcmt.lib`, `libvcruntime.lib`, `libucrt.lib`) está expresamente autorizado por los términos de licencia de **Microsoft Visual Studio Community** y **Windows SDK**, siempre que el código resultante forme parte de una aplicación con funcionalidad propia significativa y no exponga las bibliotecas estáticas como un SDK independiente.

### 7.3. Decisión jurídica definitiva — Cuestión 6

**Dictamen:** **CONFORME**

1. **Mantenimiento del enlace estático (`/MT`):** Se aprueba conservar la configuración técnica actual de enlace estático en MiniRacer/V8 sin necesidad de migrar a enlace dinámico.
2. **Trazabilidad documental:** Se conservan los informes de análisis de los PDB y la verificación de autenticidad de MSVC 14.44 en el expediente técnico, incorporando la mención a las bibliotecas estáticas enlazadas (`libcmt`, `libvcruntime`, `libucrt` y componentes estáticos de Windows SDK) dentro del bloque de avisos de Microsoft en `THIRD_PARTY_NOTICES.md`.

## 8. Resumen ejecutivo de calificación por cuestión

| Cuestión evaluada                              | Calificación definitiva      | Condición / Acción documental de cierre                      |
| ---------------------------------------------- | ---------------------------- | ------------------------------------------------------------ |
| **1. Visual Studio y Build Tools**             | **CONFORME**                 | Cobertura acreditada por licencia gratuita **Visual Studio Community** (desarrollador individual sin ánimo de lucro en proyecto *open source* OSI). |
| **2. DLL Microsoft en Qt/PySide6/Shiboken**    | **CONFORME**                 | Ratificadas las 20 copias exactas de RC9; amparadas por VS Community del distribuidor e integridad de imagen PE. |
| **3. DLL Microsoft de Temurin en pandas**      | **CONFORME**                 | Ratificada la copia exacta renombrada en RC9; identidad SHA-256 acreditada y mención en `THIRD_PARTY_NOTICES.md`. |
| **4. Comunicación de condiciones (App-local)** | **CONFORME CON CONDICIONES** | Incluir `THIRD_PARTY_NOTICES.md` en la raíz de D1/D2 y mostrar aviso en el instalador D2. |
| **5. Cumplimiento LGPL (Qt, PyFMI, libiconv)** | **CONFORME CON CONDICIONES** | Añadir salvaguarda de depuración LGPL, referencia a Sección 6.a (LGPL-2.1) e índice maestro en el ZIP `SOURCE`. |
| **6. CRT/UCRT estático en MiniRacer/V8**       | **CONFORME**                 | Conservar enlace `/MT`; registrar bibliotecas enlazadas en `THIRD_PARTY_NOTICES.md` y archivar análisis PDB. |

## 9. Documentación base del expediente RC9

El presente dictamen se fundamenta en la revisión de los siguientes artefactos y fuentes normativas:

**Artefactos del proyecto:**

- `doc/validation/l7_r4_native_materials.md`
- `doc/validation/l7_r4_release_qualification.md`
- `doc/validation/l7_windows_release_qualification.md`
- `doc/pyxcybsim_licensing_and_distribution.md`
- `REPLACING-QT.md` y `REPLACING-LXML.md`
- `THIRD_PARTY_NOTICES.md` e `INSTALL-TOOLCHAINS.md`
- Paquete complementario `SOURCE` e inventario nativo RC9 (revisión `6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`)

**Fuentes normativas:**

- Términos de Licencia de Microsoft Visual Studio Community y lista oficial `REDIST.TXT` (Visual Studio 2022 / MSVC 14.44)
- Términos de Licencia de Microsoft Windows SDK (`REDIST`)
- Licencia GNU Lesser General Public License, versiones 2.1 (`LGPL-2.1`) y 3.0 (`LGPL-3.0`)
- Licencia BSD-3-Clause

## 10. Conclusión jurídica final y autorización de publicación

**Dictamen global:** **CONFORME PARA PUBLICACIÓN**

Se concluye que la distribución de **PyxCybSim RC9** (en sus modalidades portátil **D1**, instalador **D2** y paquete complementario **SOURCE**) bajo licencia **BSD-3-Clause** es **plenamente conforme a derecho**, resultando válida la arquitectura técnica actual sin requerir reconstrucciones adicionales de binarios ni sustituciones de bibliotecas DLL.

Una vez incorporadas en la entrega final las menciones documentales especificadas en las Secciones 4, 5, 6 y 7 dentro de `THIRD_PARTY_NOTICES.md`, `REPLACING-LXML.md` y el índice del archivo `SOURCE`, queda autorizada la publicación y distribución pública del producto.