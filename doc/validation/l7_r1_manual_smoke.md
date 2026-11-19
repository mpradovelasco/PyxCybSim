# RC13 · Única confirmación manual restante

El autor aceptó el smoke RC10 con una observación menor de diagnóstico y
confirmó creación de perfiles con proyecto externo y buen comportamiento D2.
Esa aceptación se conserva; no se repite el smoke completo.
El checklist histórico sigue en Git b7eaa4d6941488499c87eadf925325eeadd6754e,
en esta misma ruta. La nueva política de fechas también está aprobada por el autor.

| Artefacto RC13 | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc13-portable-win64.zip` | `111c8a762b70ede43c340c3dfc720a8e91d059b2e595ff25b1392b4ed132423d` |
| `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe` | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |
| `PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip` | `d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b` |

En **D1 o D2 RC13**, abre Profiles con Project association apuntando a la carpeta
del producto. Confirma que el mensaje explica esa causa y la recuperación.
En Settings selecciona una carpeta externa o deja el campo vacío, pulsa
**Use this project association**, reabre **Manage LLM profiles** y comprueba
que puedes crear o editar un perfil. No hace falta contactar un proveedor.

Registra PASS/FAIL, artefacto D1 o D2 utilizado, fecha/Windows e incidencia.
El recorrido sigue **PENDIENTE DEL AUTOR**; ambas variantes ya pasan automáticamente.
No se pide repetir upgrade/uninstall ni usar la instalación habitual como fixture.
[Calificación](l7_rc13_release_qualification.md) y [decisión de readiness](l7_rc13_code_readiness_decision.md).
