# PyxCybSim RC9 · Registro del dictamen y condiciones de entrega

**Emisor declarado:** Asesoría Técnica y de Licenciamiento Open Source
(PyxCybSim). **Fecha del dictamen:** 17 de noviembre de 2026.
**Ámbito jurídico:** RC9, fuente `6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`,
D1, D2 y SOURCE v2 identificados en la calificación R4.
**Decisión suministrada:** CONFORME, con condiciones documentales en las
cuestiones 4 y 5. Este registro técnico no modifica sus conclusiones.

La fuente íntegra es [LicYDist.md](LicYDist.md), designada expresamente por el
autor como dictamen consolidado definitivo y documento importante de esta
campaña. Se conserva sin cambios: 19.952 bytes, SHA-256
`f350d4e54b14b168cc226620adfbb012a4325bacf5164ab73c6ecdf4a9512e1d`.
Se recibió desde `doc/LicYDist.md` del checkout principal; ese original no se
modificó. No se dispone aquí de los originales separados de las aclaraciones;
no se reconstruyen ni se atribuyen frases adicionales al emisor. No se afirma
verificación independiente de sus credenciales.

## Decisiones y ejecución

| Decisión del dictamen | Implementación requerida en L7-LC | Estado |
| --- | --- | --- |
| §2, Visual Studio Community | Registrar la base identificada para el uso de MSVC/SDK y los runtimes exactos | Implementado en THIRD_PARTY_NOTICES; opinión íntegra conservada |
| §3, veinte copias Qt/PySide/Shiboken | Conservar sus bytes y procedencia, sin recompilar o sustituir | Verificados dentro de los 656 nativos idénticos RC9/RC10 |
| §4, DLL renombrada pandas/Temurin | Conservar identidad y atribuir sus términos Microsoft, separados de BSD | Bytes idénticos; atribución y términos incorporados |
| §5, términos al receptor | Archivo raíz, visor About y aviso durante la instalación D2 | D1/D2 About offline, Light/Dark y contenido real pasan; aviso previo íntegro observado |
| §6, LGPL | Salvaguarda de derechos, Sección 6.a, mecanismo real de relink y MANIFEST raíz SOURCE | Textos implementados; fuentes/patches/headers/recetas y relink RC9 conservados; índice validado al generar SOURCE |
| §7, CRT/UCRT estático | Conservar bytes, contribuciones PDB y atribución del runtime propio | Nativos idénticos y PDB/recetas conservados; sin rebuild |

Los hechos técnicos de origen se conservan en
[materiales R4](../validation/l7_r4_native_materials.md) y en la
[calificación RC9](../validation/l7_r4_release_qualification.md).
Las fuentes, modificaciones y recetas ya calificadas se reutilizan; L7-LC
no autoriza construir nuevas dependencias nativas. La aplicación del dictamen
a RC10 se sustenta en la preservación verificada de esos componentes y en el
cierre de sus condiciones documentales, no en una nueva opinión del agente.

## Verificación de la implementación documental

RC10 deriva de la fuente `94e45e41561369ee4836343aab05bb0ba0316c0f`.
El delta tiene siete archivos y cero altas/bajas: dos módulos About,
notices raíz y dist-info, REPLACING-LXML, RECORD y provenance. Los demás
17.956 archivos son idénticos, incluidos todos los nativos. LICENSE BSD
permanece byte a byte igual al de RC9. No se restringen derechos LGPL
mediante firmas o hashes de productor: la integridad del build/ZIP y de
prompts es distinta del reemplazo compatible de bibliotecas.

La verificación independiente del payload/RECORD salió 0; las pruebas GUI
focales, 40/40; producto Windows limpio, 27/27; transición real RC9→RC10,
10/10, salidas 0. Los recibos concretos y los hashes congelados D1/D2 se
registran en la calificación L7-LC externa y en los manifiestos compañeros.
El generador SOURCE rechaza cualquier material sin path/tamaño/hash
concordante, y entrega MANIFEST.md legible junto a source-index.json.
La identidad final del ZIP y su segunda generación se registran fuera de
ese mismo ZIP, evitando una autorreferencia de checksum.

El aviso previo D2 se observó íntegro en TRichEditViewer: 20.730 caracteres,
archivo SHA-256 `0f248472218399499253ea02f9fcd37c80482ab7e6eec621c721d008a36f17e4`.
La sonda completa salió **1** porque no confirmó el cierre normal posterior;
no se convierte ese comando en PASS ni se presume su causa. La presentación
sí quedó demostrada, separada de **cancelación interactiva pendiente de
comprobación manual del autor**. No se forzó cierre ni elevación.

## Límites de la decisión

La sección 10 del dictamen expresa su conclusión favorable a publicación,
condicionada a las incorporaciones indicadas. Se preserva literalmente en
el documento fuente. La autorización operativa actual del autor para L7-LC
**NO autoriza publicación**, push, merge, tag, release ni distribución pública.
La opinión jurídica, la verificación de sus condiciones, la aceptación manual
del candidato y la autorización de publicación son decisiones distintas.

El estado de cumplimiento final se registrará en el ledger L7 para RC10,
manteniendo R4 como evidencia histórica. No se concede aceptación L7 ni
`LLM CODE-READINESS — AUTHOR APPROVED` en nombre del autor.
