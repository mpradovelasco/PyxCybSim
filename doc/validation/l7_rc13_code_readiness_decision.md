# L7 / RC13 · Decisión de LLM Code-Readiness

Estado vigente, 21-11-2026: **LLM CODE-READINESS — PASS / AUTHOR APPROVED**.
**L7 — PASS / COMPLETE / AUTHOR ACCEPTED**.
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

En su instrucción de aceptación final el autor comunica que el smoke RC13 ha
pasado, incluido el [recorrido de Profiles](l7_r1_manual_smoke.md): asociación
protegida → mensaje → carpeta externa o vacío → aplicar → Profiles. Esta
confirmación completa el smoke general RC10 ya aceptado; no se atribuye al
agente una comprobación manual realizada por el autor.

El autor acepta expresamente las tres huellas RC13 de abajo y concede por
separado la aprobación Code-Readiness, condicionada al PASS de los dieciséis
gates. Su reconciliación individual no detecta una obligación normativa
pendiente. Se registra **LLM CODE-READINESS — PASS / AUTHOR APPROVED**.
El estado pendiente del cierre técnico del 19-11-2026 queda superado por
esta decisión, sin alterar sus recibos ni los resultados históricos.

La reanudación de publicación del 21-11-2026 autoriza únicamente el repositorio
GitHub privado, promoción fast-forward y release privada de los archivos exactos,
incluido SOURCE completo sin cambios. Véase el [registro de publicación](l7_rc13_private_publication.md).
No autoriza distribución pública, A1 ni Book Phase 10.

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
| PACKAGED PYXCYBSIM HELP UPDATED AND ACCEPTED | PASS — Ayuda de perfiles RC11 y demás Help RC10 sin cambio de bytes; ayuda de razonamiento actualizada y probada. Smoke RC13 confirmado y aceptado expresamente por el autor. |
| D1 PORTABLE + D2 INSTALLER UPDATED AND ACCEPTED | PASS — D1/D2 exactos y técnicamente calificados. Smoke general RC10 y recorrido final RC13 aceptados expresamente por el autor. |
| installed LLM workflow acceptance PASS | PASS técnico — INST perfiles y SDK real/HTTP simulado; Workbench/Python/IPython y rutas reales previas por identidad. |
| user-state lifecycle acceptance PASS | PASS técnico — REG, creación inicial externa/sin proyecto, uninstall normal; migración/upgrade RC10 por reglas y esquemas idénticos. |
| documentation/toolchain guidance PASS | PASS técnico — Procedimiento, política de fechas aprobada, ledger, hashes y packet mantenidos. |

REG: **7000 passed, 4 skipped, 37 deselected, 28 warnings; salida 0**. Consulte la [calificación y logs](l7_rc13_release_qualification.md).
Las condiciones numeradas 1–15 de §11 tienen evidencia técnica delimitada;
la aceptación final L7 completa la condición 1 y la aprobación expresa del
autor satisface la condición 16. Los dieciséis gates nombrados están PASS.
RDX3 conserva su alcance separado de procedencia del productor y no constituye
un bloqueo de estas puertas; no se implementa, reclasifica ni dispensa.
No se ha eliminado ninguna obligación normativa ni repetido calificación.
