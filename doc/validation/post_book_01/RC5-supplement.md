# PB01.B · Suplemento del archivo operativo RC5

El autor aceptó PB01.A en `f70e674dda3cc37782848ce028fa4d35d5b8823e`, incluidas sus brechas y la cobertura completa para el corpus identificado en diez áreas y parcial en seis. Se mantiene la instantánea aceptada de 109 registros. Este suplemento registra únicamente qué fuentes y recibos se han localizado desde entonces. No añade hallazgos ni modifica disposiciones históricas. [Informe aceptado de PB01.A](PB01-A-recovery.md) · [Inventario aceptado](findings-recovery.tsv) · [Brechas de PB01.A](recovery-gaps.md)

## Identidad e integridad

En `E:/Backups/PyxCybSim-preservacion-RC5-20261202` se localizó el directorio ordinario y su `archive-manifest.json` de **50.389 bytes**. El SHA-256 medido `4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4` coincide con el de la consolidación. El catálogo registra fuente `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`, informe F-LIVE `885eaf5a536dea21cf904ab9f114e864c4d0a36a` y **230 rutas únicas por 4.028.201.692 bytes**. Las 230 rutas manifestadas existen como ficheros ordinarios con las longitudes declaradas. [Cierre 1.3.0](../../operations/pyxcybsim_1_3_consolidation.md) · [Fuente suplementaria](rc5-source-supplement.tsv)

Se recalculó SHA-256 en **29 recibos seleccionados (123.876 bytes)** y todos coincidieron. Se preservan el localizador interno relativo, los bytes, la huella y la afirmación que cada recibo permite sostener. La comprobación de metadatos cubrió los 230 miembros del catálogo. La comprobación de contenido se limitó a los 29 seleccionados. El archivo, los binarios y los originales de los recibos permanecen en la copia de preservación. [Evidencias suplementarias](rc5-evidence-supplement.tsv)

## Disposición de las brechas

| Tramo | Aporte recuperado | Frontera que se conserva |
| --- | --- | --- |
| D | Sonda de profundidad, intento paralelo de ruta corta, dos controles secuenciales, fake-first, ciclo de notebook y paridad P1-C. | El manifiesto carece de `om-depth-probe.json`, `10-external-real.log` y `11b-monitor-retention-isolated.log`. El 0 de la sonda de profundidad acredita su finalización. Los resultados por rama conservan el acta D como autoridad. |
| B1 | Acta D archivada con referencias a B1, a su calificación y a las exclusiones de Source. | Cero rutas de recibos directos B1 en el manifiesto. El acta pública B1 continúa siendo referencia de NTFS fijo local y de los ensayos de corte. |
| E y F-OM-01 | Rueda E, suite focal de drivers, firma del medio y recibo embebido. | Evidencia de esa rueda y de los oráculos de generación/ejecución para W7. La reproducibilidad de dos builds completos sigue con su propio alcance. |
| F offline | Códigos e identidades por invitado. El carril `science-repaired` registró 0 para FMU en D1/D2 y 1 para OM en ambos. El carril `science-memory` registró 0 para OM en D1/D2 y acreditó su propio tramo de migración. La recaptura sintética D1/D2 pertenece a `science-sanitized`. | El éxito de una repetición queda vinculado al runtime y a su configuración de ensayo. Los recibos no aportan una prueba XLSX específica en D2 ni un PASS paralelo de OM. |
| F-LIVE-RC5 | Recibo redactado original, auditoría y revisión. El invitado registra un intento, confirmación de modelo de sesión, terminal asociado, cero pendientes y Undo no habilitado. | El digest semántico histórico del recibo es `ee5de5e8c4bc94a0246720b88e0651897ed2d402586aac4336cb0ebeeb7090e7`. El SHA-256 del fichero conservado es `fb95d76221e4f8eb0d1a35973aa7f3b4e28c06d29aab74942235670b919c2c04`. Se mantiene la falta de observación directa del modelo efectivo y el alcance de ese único turno. |

La localización resuelve la incertidumbre de custodia de PB01-F0087. La cobertura adicional de D, B1 y F queda registrada por recibo, y la nueva disponibilidad del recibo redactado de F-LIVE-RC5 se incorpora a PB01-F0051 y a los cruces de permisos y Undo. Se conservan tal cual las disposiciones originales de PB01.A y el estado de implementación sin reconciliar. [Registro suplementario de brechas](rc5-gap-supplement.tsv) · [Acta D](../pyxcybsim_1_3_gate_d.md) · [Acta B1](../workbench_source_integrity_b1.md) · [Acta F](../pyxcybsim_1_3_gate_f.md)

## Comprobaciones del checkpoint

| Comprobación | Resultado | Recibo |
| --- | --- | --- |
| Verificador original de PB01.A bajo `om_env` y `run_monitored.py` sobre el commit aceptado | 0. Incluye ZIP 50/24, PDFs, procedencia selectiva y correspondencia documental. | `pb01b-accepted-a_185312.log`, en los recibos del candidato |
| Verificador local de catálogo y selección RC5 bajo `om_env` y `run_monitored.py` | 0. Huella del manifiesto, metadatos de 230 y SHA-256 en 29. | `pb01b-rc5-inventory_185711.log`, en los recibos del checkout principal |

Los recibos están bajo `notes/agent-runs/2026-12-10/`. El registro de selección conserva la autoridad del manifiesto y evita duplicar evidencias que siguen preservadas. En PB01.C, las verificaciones propuestas podrán usar el original identificado como `RC5-SROOT` al seleccionar un carril concreto.
