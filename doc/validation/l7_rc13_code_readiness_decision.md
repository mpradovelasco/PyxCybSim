# L7 / RC13 · Decisión de LLM Code-Readiness

Estado: **TECHNICAL READINESS EVIDENCE COMPLETE / AUTHOR APPROVAL PENDING**.
Fuente de producto: `93844432e9078e17aaa2bb70a98f3624b77301e0`.
Fuente de calificación externa: `9677e6b5dd3dc72d04ea428875a8cd76922807ff`.
La segunda sólo corrige el comprobador, su guard SOURCE, tests y documentación;
no modifica ninguno de los bytes entregados de D1/D2.

El autor aceptó el smoke RC10 con una observación menor. RC11 corrige el
mensaje de Profiles/Storage sin cambiar la protección ni el proyecto seleccionado.
Su regresión fallida se conserva. RC12 fue pausado después de congelar D1 y
se retiene. RC13 añade la política de fechas aprobada expresamente por el autor.

## Fechas, evidencia y disponibilidad

Las fechas indican revisión de mantenimiento. Su transcurso no desactiva
capacidades ni cambia identidades, preparaciones, consentimiento o caché.
Permanecen los controles de modelo, SDK, endpoint, serialización, parámetros,
permisos y frescura de fuente/solicitud. Editar el registro real sigue creando
otra identidad. Se revisa la evidencia antes de publicar; no hay comprobaciones
remotas ni revocación o renovación automáticas. SDK/HTTP simulado demuestra
compatibilidad local, no una llamada real ni disponibilidad actual de una cuenta.
Las rutas reales se reutilizan como evidencia fechada R4 → RC10 → RC13, con
identidades y limitaciones conservadas; no hubo nuevas llamadas cloud.

## Confirmación del autor

La única comprobación adicional es el [recorrido de Profiles](l7_r1_manual_smoke.md):
asociación protegida → mensaje → carpeta externa o vacío → aplicar → Profiles.
No se repite el smoke general, ciencia, seguridad, proveedores o ciclo de instalación.
La aceptación anterior no equivale a aprobar automáticamente este candidato.

Declaraciones preparadas, sólo después de esa comprobación:

- «Confirmo el recorrido corregido y acepto el cierre L7 para RC13 y sus
  huellas D1/D2/SOURCE identificadas en este paquete».
- Separadamente: «LLM CODE-READINESS — AUTHOR APPROVED para ese software y evidencia».

Hasta entonces: **LLM CODE-READINESS — AUTHOR APPROVAL PENDING**.
Publicación, implementación A1 y Book Phase 10 requieren autorización propia.

## Handoff preparado de A-P0 — sin ejecución

Después del cierre L7 y readiness, una autorización propia de A1 podrá iniciar
la autoría supervisada de un único `.modelspec` LINEAR del usuario, conforme
al [A-P0 aceptado](../design/assistant_agentic_roadmap_p0.md).

- Reutilizar `modelspec_linear`, propuestas L5, parser/IR/validador y tooling;
  la fuente declarativa sigue siendo autoridad.
- Propuesta inerte y diff acotado; Apply explícito controlado por el host.
  Verificar propiedad, frescura, buffers y validación de forma independiente.
- Interfaz neutral y seam fake primero. Codex prioritario y la ruta elegible
  de cuenta ChatGPT se califican temprano dentro de A1: turno remoto mínimo
  aislado, cuenta elegible y sin API key obligatoria, con autorización propia.
  La neutralidad no permite trasladar ese requisito a A2.
- Separar fuente propuesta/generada, validación declarativa, interpretación
  científica y ejecución. A1 no importa ni ejecuta código del usuario o simulaciones.
- Preservar unidades, orden, orientación LTI, eventos, solver y métricas nativas.

No se implementan seam, autenticación, dispatcher, Apply ni integración Codex aquí.
**AGENTIC A1/A2/A3/A4 — NOT STARTED**.
**BOOK PHASE 10 — NOT STARTED**.
**RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED**.

## Artefactos y ledger normativo exacto

| Artefacto RC13 | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc13-portable-win64.zip` | `111c8a762b70ede43c340c3dfc720a8e91d059b2e595ff25b1392b4ed132423d` |
| `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe` | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |
| `PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip` | `d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b` |

| Puerta normativa exacta | Estado y evidencia RC13 |
| --- | --- |
| core contract tests PASS | PASS técnico — REG final y focales; contratos compartidos preservados. |
| fake-provider deterministic tests PASS | PASS técnico — Fake D1 del builder, SDK HTTP simulado D1/D2 e instalación RC10 por identidad. |
| scientific/declarative boundaries PASS | PASS técnico — REG; fuentes científicas y nativos sin cambios; sin campaña científica nueva. |
| privacy/data-egress contract PASS | PASS técnico — REG, controles egress/frescura intactos; estado temporal, consentimiento negativo y cero conexiones en la sonda. |
| provenance/RAG contract PASS | PASS técnico — C3/RAG/PDF RC10 por identidad y REG; RDX3 conserva su residual, no se dispensa. |
| selected provider capability qualification PASS | PASS técnico — Rutas reales LOCAL/CLOUD/HYBRID R4 → RC10 → RC13 por identidad de SDK/modelo/endpoint/wire; sin llamadas reales nuevas. |
| exact shipped dependency inventory PASS | PASS técnico — VERIFY: 17963 archivos, 70 distribuciones, 656 nativos y 449 avisos; seis cambios previstos. |
| licensing/distribution audit PASS | PASS técnico — Dictamen definitivo suministrado, condiciones RC10 cumplidas y materiales nativos conservados; sin nueva certificación legal del agente. |
| third-party notices/manifests PASS | PASS técnico — LICENSE, avisos, About, fuentes/relink/reemplazo conservados; SOURCE correspondiente y reproducible. |
| D1 portable acceptance PASS | PASS técnico — INST D1, proceso embebido aislado y dos recuperaciones de asociación; igualdad antes del SDK opt-in. |
| D2 installer/payload-equivalence acceptance PASS | PASS técnico — INST D2 y 17963 archivos equivalentes antes del opt-in; instalador sólo del ZIP aceptado. |
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | PASS técnico — Ayuda de perfiles RC11 y demás Help RC10 sin cambio de bytes; ayuda de razonamiento actualizada y probada. Confirmación puntual RC13 del autor pendiente. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | PASS técnico — D1/D2 exactos y técnicamente calificados. RC10 smoke aceptado; confirmación puntual RC13 del autor pendiente. |
| installed LLM workflow acceptance PASS | PASS técnico — INST perfiles y SDK real/HTTP simulado; Workbench/Python/IPython y rutas reales previas por identidad. |
| user-state lifecycle acceptance PASS | PASS técnico — REG, creación inicial externa/sin proyecto, uninstall normal; migración/upgrade RC10 por reglas y esquemas idénticos. |
| documentation/toolchain guidance PASS | PASS técnico — Procedimiento, política de fechas aprobada, ledger, hashes y packet mantenidos. |

REG: **7000 passed, 4 skipped, 37 deselected, 28 warnings; salida 0**. Consulte la [calificación y logs](l7_rc13_release_qualification.md).
Las condiciones numeradas 1–15 de §11 tienen evidencia técnica delimitada;
la aceptación final L7 de la condición 1 y la declaración formal de la 16
siguen siendo del autor. No se ha dispensado una obligación normativa.
