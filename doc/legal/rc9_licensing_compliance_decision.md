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
| §2, Visual Studio Community | Registrar la base identificada para el uso de MSVC/SDK y los runtimes exactos | Incorporación documental en curso |
| §3, veinte copias Qt/PySide/Shiboken | Conservar sus bytes y procedencia, sin recompilar o sustituir | Preservación RC10 pendiente de comparación |
| §4, DLL renombrada pandas/Temurin | Conservar identidad y atribuir sus términos Microsoft, separados de BSD | Incorporación documental en curso |
| §5, términos al receptor | Archivo raíz, visor About y aviso durante la instalación D2 | About focal aprobado; entrega instalada pendiente |
| §6, LGPL | Salvaguarda de derechos, Sección 6.a, mecanismo real de relink y MANIFEST raíz SOURCE | Integración y calificación pendientes |
| §7, CRT/UCRT estático | Conservar bytes, contribuciones PDB y atribución del runtime propio | Sin rebuild; comparación final pendiente |

Los hechos técnicos de origen se conservan en
[materiales R4](../validation/l7_r4_native_materials.md) y en la
[calificación RC9](../validation/l7_r4_release_qualification.md).
Las fuentes, modificaciones y recetas ya calificadas se reutilizan; L7-LC
no autoriza construir nuevas dependencias nativas. La aplicación del dictamen
a RC10 se sustenta en la preservación verificada de esos componentes y en el
cierre de sus condiciones documentales, no en una nueva opinión del agente.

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
