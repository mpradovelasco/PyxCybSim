# L7 / RC13 · Aceptación y preservación en GitHub privado

Fecha: 21-11-2026. Responsable de aceptación y autorización: el autor,
`mpradovelasco`, propietario del repositorio. Registro de cierre administrativo;
no cambia software, dependencias ni artefactos.

**L7 — PASS / COMPLETE / AUTHOR ACCEPTED**.
**LLM CODE-READINESS — PASS / AUTHOR APPROVED**.

## Autoridad, identidades y evidencia

El autor comunica smoke final RC13 satisfactorio, incluido el recorrido corregido
de asociación de proyecto/Profiles, complementando el smoke general RC10 aceptado.
Acepta las tres identidades siguientes y aprueba expresamente Code-Readiness
sujeto al ledger. La [decisión formal](l7_rc13_code_readiness_decision.md)
reconcilia los dieciséis gates de §11 con PASS; la [calificación](l7_rc13_release_qualification.md)
conserva los comandos, resultados y limitaciones de cada evidencia.

| Identidad | Revisión |
| --- | --- |
| Main remoto inicial | `9186bb64c832d91c04bb79b18e7b70dc66c80660` |
| Cierre local inicial | `2edb774b9c2297e78cc36a7c694fa9691991c8b3` |
| Fuente del producto congelado | `93844432e9078e17aaa2bb70a98f3624b77301e0` |
| Calificación externa y correcciones SOURCE | `9677e6b5dd3dc72d04ea428875a8cd76922807ff` |

Los commits posteriores de aceptación/publicación sólo cambian documentación.
No se afirma que D1/D2 se hayan reconstruido desde ellos. Se conserva la revisión
independiente RC13 sin críticos/mayores abiertos, REG 7000/4/37 con salida 0,
INST 16/16, equivalencia de 17963 archivos y 656 nativos sin cambios. No se
repiten regresión científica, GUI, proveedores ni compilación.

| Asset original | Bytes | SHA-256 |
| --- | ---: | --- |
| `PyxCybSim-1.2.0-l7-rc13-portable-win64.zip` | 203636672 | `111c8a762b70ede43c340c3dfc720a8e91d059b2e595ff25b1392b4ed132423d` |
| `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe` | 143556926 | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |
| `PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip` | 1711779433 | `d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b` |

Se adjunta además SHA256SUMS.txt. SOURCE no se reduce, renombra ni regenera:
su auditoría de tamaño y 2227 materiales fue aceptada expresamente. Mezcla
fuentes/relink, avisos y evidencia histórica; no todo su contenido es una
obligación legal independiente. Optimizarlo requiere otra autorización.

## Permisos y procedimiento autorizado

Destino exclusivo: `mpradovelasco/PyxCybSim`, privado. La sesión GitHub CLI
pertenece a mpradovelasco, con admin/push; enforce_admins=false, sin rulesets
efectivos adicionales, main sin bloqueo ni restricción de push. La configuración
de revisión de PR no impone PR al administrador en este estado; CODEOWNERS no
demuestra por sí solo esa obligación. No se modifican reglas ni se usan overrides.

La autorización reanudada permite primero preservar la rama L7 y después
promoción directa normal a main, conservando historia y comprobando inmediatamente
su SHA/ascendencia. Un rechazo real del servidor detiene esa operación y se
comunica al autor; no se fuerza ni se cambia de método automáticamente.

Tag previsto: `v1.2.0-l7-rc13`, sobre el commit documental de aceptación.
Título: «PyxCybSim 1.2.0 — L7 RC13 Accepted». Prerelease privada, inicialmente
draft hasta verificar los tres assets y checksum. Cada archivo está por debajo
del límite individual de 2 GiB. Los binarios no se incorporan al historial Git.

La revisión focal del rango saliente comprende 85 commits previos al registro de
aceptación y 144 paths históricos: sin archivos de credenciales identificados,
sin archivos binarios de distribución y sin coincidencias de los patrones
seleccionados de tokens GitHub/OpenAI o claves privadas. Es un control focal,
no una garantía de ausencia de todo secreto. SOURCE conserva paths técnicos
históricos esperados; no se retiran materiales legales ni se alteran archivos.

## Resultado remoto

Preparación autorizada; publicación aún no declarada completada. Se registrarán
commit de promoción, tag, ID/URL de release, tamaños/digests de sus assets y
visibilidad después de verificarlos mediante la API autenticada. Los recibos
operacionales se conservan en notes/agent-runs/2026-11-21/ y los adjuntos de
preparación en dist/l7-rc13-private-publication/, fuera del historial ordinario.

## Límites y handoff

El [handoff A-P0](l7_rc13_code_readiness_decision.md#handoff-preparado-de-a-p0--sin-ejecución)
queda preparado, sin implementación: un modelo LINEAR del usuario, propuesta/diff,
frescura y validadores canónicos, Apply explícito del host, backend neutral y
posterior integración Codex según su autorización propia. No se ejecuta ciencia
desde resultados LLM ni se cambia la autoridad declarativa.

**AGENTIC A1/A2/A3/A4 — NOT STARTED**.
**BOOK PHASE 10 — NOT STARTED**.
**RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED**.
