# L7 / RC13 · Calificación final del diagnóstico y política de fechas

Estado vigente, 21-11-2026: **L7 — PASS / COMPLETE / AUTHOR ACCEPTED**.
El cierre técnico del 19-11-2026 dejó la confirmación final pendiente;
el autor la ha concedido expresamente. Los recibos técnicos se conservan.
19-11-2026, stop_after_each_phase / MAX_PHASES_PER_RUN=1. Base inicial local
b7eaa4d6941488499c87eadf925325eeadd6754e, rama codex/l7-installed-product.
Main verificado: 9186bb64c832d91c04bb79b18e7b70dc66c80660.
Producto congelado: `93844432e9078e17aaa2bb70a98f3624b77301e0`. Calificación externa y REG:
9677e6b5dd3dc72d04ea428875a8cd76922807ff. El cierre posterior sólo modifica doc.

## Cambios y autoridad

El diagnóstico original ocultaba StateError(state_inside_installation_forbidden).
Profiles y Storage explican la asociación al producto sólo cuando ese tipo/código
y la regla canónica is_inside_installation confirman la causa. La recuperación
requiere carpeta externa o campo vacío, Use this project association y reabrir
Manage LLM profiles. No se reescribe automáticamente la selección ni el estado.
Errores independientes conservan sus diagnósticos. Un párrafo de Help documenta
el recorrido. El autor declaró satisfactorio el smoke RC10 con esta observación
menor; no se lo convierte en fallo global ni se repite su smoke completo.

El autor aprobó expresamente la [política de fechas](l7_llm_evidence_renewal.md):
review_until conserva formato/nombre interno compatible, con significado de
revisión recomendada. La edad no desactiva soporte ni cambia plan, consentimiento
o caché. Cambios técnicos reales siguen invalidando snapshots. La ayuda de
razonamiento muestra fechas y mantenimiento pendiente sin nuevas acciones.
Modelo, endpoint, SDK, wire, parámetros, permisos y frescura conservan sus gates.
No hay llamadas automáticas, fallback nuevo, modelos descargados, agente ni
cambio de unidades, orden, matrices, eventos, solver, datasets o métricas.

## Identidades e inventario

| Artefacto RC13 | SHA-256 |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc13-portable-win64.zip` | `111c8a762b70ede43c340c3dfc720a8e91d059b2e595ff25b1392b4ed132423d` |
| `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe` | `91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa` |
| `PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip` | `d43b2b171e2d0f14a0020bc6fe2dbfee19fe676b45556cc23203d5330b28260b` |

D1/D2: dist/candidates/PyxCybSim-1.2.0-l7-rc13/. SOURCE: dist/.
D2 se construye sólo de la extracción verificada del ZIP D1. Delta desde RC11:
**seis cambios, cero altas/bajas, 17957 archivos idénticos; 656 nativos idénticos**.
Cambian ambos registros core, widgets/llm_assist.py, services/llm_profile_service.py,
RECORD y BUILD-PROVENANCE. No se recompila ninguna dependencia nativa.
70 distribuciones, 449 avisos; 323 filas propias RECORD verificadas.
Diagnóstico y ayuda de Profiles RC11, prompts, LICENSE, avisos y About conservados.

SOURCE: **2227 materiales**, 44 fuentes
propias cotejadas con su objeto Git; 63 referencias del
índice a 61 destinos. MANIFEST SHA-256:
`aab697979bca2ca8d7ca677d46facce17dd4b91ab0ea3cb463a5c464ea80df3c`. Dos generaciones dan exactamente el mismo hash.
Esto acredita SOURCE reproducible; no demuestra dos builds binarios D1/D2 idénticos.
El índice registra producto 93844432 y post-build 9677e6b5. Conserva cinco
originales del build en historical/PyxCybSim-1.2.0-l7-rc13-build-source/ y sus
correcciones externas. Ninguna corrección post-build toca módulos entregados.
La comparación adicional Git/D1/SOURCE de los cuatro módulos runtime y la
ayuda de Profiles termina en 0, rc13_runtime_source_identity_210337.log.

La matriz nativa, correspondiente source, instrucciones Section 6.a/relink,
reemplazo Qt/lxml y dictamen de licencias siguen siendo los aceptados en
[RC10](l7_lc_rc10_qualification.md). Las condiciones no se reabren ni se
atribuyen conclusiones legales adicionales al agente. Inventario de estos
artefactos, no del entorno completo. El SDK opcional se prueba después de la
igualdad base, en árboles guest desechables: no se incorpora al ZIP ni al setup.

## Comandos, salidas y logs

Desde el worktree, om_env con wrappers; REG/focales usan el clon autorizado
dist/r4env y las importaciones del worktree. Logs bajo notes/agent-runs/2026-11-19/.

| Gate | Orden / resultado | Log |
| --- | --- | --- |
| FOCAL política/SDK/GUI | run_tests.py --scope sandbox --paths tests/test_llm_evidence_review.py tests/test_llm_capabilities.py tests/test_llm_message_transport.py tests/test_llm_structured_outputs.py tests/gui/test_workbench_llm_budgeting.py; 235 passed, salida 0 | rc13_calendar_policy_focal_202745.log |
| FOCAL empaquetado/perfiles | run_tests.py --scope sandbox --paths tests/test_documentary_repackaging.py tests/test_source_master_index.py tests/test_release_compliance.py tests/gui/test_workbench_llm_profile_editor.py tests/test_llm_profile_configuration.py; 74 passed, salida 0 | rc13_packaging_profile_focal_203044.log |
| FOCAL definitivo de fecha | run_tests.py --scope sandbox --paths tests/test_llm_evidence_review.py; 8 passed, salida 0 | rc13_calendar_invariance_final_203232.log |
| FOCAL post-build SOURCE | run_tests.py --scope sandbox --paths tests/test_source_master_index.py; 18 passed, salida 0 | rc13_source_guard_final_204701.log |
| REG final | dist/r4env/python.exe notes/agent-runs/2026-11-16/l7-r4-clone-regression.py full; **7000 passed, 4 skipped, 37 deselected, 28 warnings; salida 0** | rc13_final_source_sandbox_205427.log y pytest_sandbox_all_testpaths_205427.log |
| BUILD | build_release_candidate.py --candidate PyxCybSim-1.2.0-l7-rc13 --iscc <ISCC verificado> --repackage-from dist/candidates/PyxCybSim-1.2.0-l7-rc11 --overlay-policy packaging/rc13_calendar_policy_overlay.json; salida 0, 338,703 s | rc13_final_build_203332.log |
| INST limpio | python notes/agent-runs/2026-11-19/rc13-installed-host-v2.py -Output notes/agent-runs/2026-11-19/rc13-clean-installed-v2; **16/16, salida 0** | rc13_clean_installed_final_204901.log |
| SOURCE | prepare_repackaged_compliance.py con --post-build-revision 9677e6b5 y base SOURCE RC11; build_release_compliance.py dos veces, salidas 0 | rc13_source_prepare_final_204900.log; rc13_source_build_1_205016.log; rc13_source_build_2_205125.log |
| VERIFY | python notes/agent-runs/2026-11-19/rc13-verify-artifacts.py --source dist/PyxCybSim-1.2.0-l7-rc13-source-compliance-v1.zip --repeat dist/PyxCybSim-1.2.0-l7-rc13-source-compliance-v1-repro-check.zip --out notes/agent-runs/2026-11-19/rc13-final-artifact-verification.json; salida 0 | rc13_final_artifact_verify_v2_205346.log |

Órdenes largas: run_monitored.py --review-after 60, hard-timeouts acotados y
logs duraderos. REG usa run_tests.py --scope sandbox --timeout 7200 --maxfail 0;
se conserva el -k not test_native_worker_memory_limit_and_input_egress aprobado
para reutilizar R2 sin repetir negativos OS. Skips/deselecciones se registran,
no sustituyen puertas. QSettings compartido permanece sin cambios. REG se hizo
sin construcciones o sesiones de aceptación concurrentes.

INST usa Windows Sandbox sin red/GPU y actor estándar, con el bootstrap
RemoteSigned ya autorizado, sin Bypass ni cambios de políticas del host.
Profiles/Storage, recuperación externa/vacía, primer perfil y visor About offline
pasan en ambos productos. La equivalencia base 17963/17963 se mide antes del
opt-in SDK. Cinco ruedas fijadas se instalan con --no-index --no-deps
--require-hashes sólo dentro del guest. SDK OpenAI 2.44.0/HTTPX 0.28.1 reales,
HTTP simulado, consentimiento rechazado y provenance se verifican sin llamadas
reales. El calendario real y una proyección 2031 dan la misma identidad.
Cada sonda registra dos gethostname denegados y cero eventos de red restantes;
el guard sigue denegando todos socket.*. No se confunde eso con nueva prueba OS.
Uninstall normal elimina lanzador, intérprete, acceso y registro propios.

## Reuso e historial sin borrar

RC10: 27/27 funcionales y 10/10 transición; smoke aceptado por el autor.
Se reutilizan por identidad prompts, otros Help, Python/IPython, C3/RAG/PDF,
servicios científicos, migración/esquemas, lifecycle y AppContainer/Job Object.
Rutas reales LOCAL/CLOUD/HYBRID: R4 → RC10 → RC13, con sus versiones/recibos y
límites originales. No hay llamadas pagadas nuevas ni certificación científica.

RC11 conserva D1/D2/SOURCE y el FAIL global 78/6910/4/37; sus cuatro tiempos
pasaron aislados, sin invalidar aquella ejecución. RC12 conserva D1 congelado,
SHA fde83baf846ea7b1e92ff01eec49d916da71ff28ec434d0bba844f947bf5e4b4,
sin D2 por pausa del autor. El primer guest RC13 fue 7/8 y falló por clasificación
del contador; se conserva rc13_clean_installed_204030.log. La corrección externa
se prueba mediante recibo v2, sin editar D1/D2. El primer verificador de SOURCE
falló por importar tools desde un helper operacional; se corrigió leyendo el
índice y cotejando Git directamente, sin alterar imports del producto.

Revisión independiente del delta, artefactos y recibos: acta operacional
rc13-focused-review.md; su cierre final se registra por separado. No se reabre
la campaña legal, científica o de contención. El [packet de decisión](l7_rc13_code_readiness_decision.md)
conserva los dieciséis gates exactos y la aprobación separada del autor.

## Revisión y comprobaciones de cierre

La revisión independiente final no mantiene hallazgos críticos o mayores.
Acta rc13-focused-review.md, SHA-256:
`aac53740b79afdb7c7e96b34f0f13e6b5455faf993e3bf9992d28bd0e0124467`.
Verifica los recibos finales, diferencias de fuente/payload y la separación
de aceptación técnica, recorrido del autor y aprobación formal.

Comandos canónicos finales en om_env, todos salida 0:

- manage_prompt_projection.py --check: rc13_final_prompt_check_212501.log.
- check_notes_lifecycle.py: rc13_final_lifecycle_check_212500.log.
- rc13-doc-check.py: cotejo de dieciséis gates exactos, enlaces y delta sólo
  documental desde 9677e6b5; rc13_final_doc_check_212501.log, seguido del
  recibo definitivo tras incorporar este cierre.
- git diff --check; main remoto sigue en 9186bb64; guard Sandbox con cero
  clientes. No se infiere automáticamente el estado de Hyper-V ni se usa CUA.

Las 28 advertencias se conservan en el log: incluyen deprecaciones de
dependencias y PytestReturnNotNoneWarning de tests de sweeps. No se modifica
código científico ajeno para eliminarlas. No hubo fallo ni timeout; pytest
duró 1610,68 s y el wrapper cerró ordinariamente en 1731,094 s, incluido teardown.
Las expiraciones operativas de credenciales, caché/TTL y timeouts conservan
su política; sólo la fecha de revisión de capacidades deja de ser un bloqueo.

## Pendiente en el cierre técnico del 19-11-2026 — resuelto

Sólo el [recorrido corregido](l7_r1_manual_smoke.md) en D1 o D2 RC13. Después,
aceptación L7 y declaración formal de Code-Readiness son decisiones distintas.
No publicación, push, PR, merge, tag, A1/A2/A3/A4 ni Book Phase 10 autorizados.
RDX3-RESULT-PROVENANCE-01 — OPEN / UNIMPLEMENTED / NOT WAIVED.

## Aceptación final y preservación privada, 21-11-2026

El autor comunica smoke RC13 satisfactorio, acepta las identidades D1/D2/SOURCE
de este documento y concede la aprobación Code-Readiness sujeta al ledger exacto.
La [decisión formal](l7_rc13_code_readiness_decision.md) reconcilia sus dieciséis
gates PASS y la condición expresa del autor. El smoke general RC10 y la
confirmación focal RC13 se reutilizan, sin nueva campaña de pruebas.

La nueva autorización supera exclusivamente el pendiente de aceptación y la
prohibición de publicación privada del cierre anterior. Permite conservar el
historial completo y los tres archivos originales en el GitHub privado mediante
fast-forward y prerelease. No permite publicación pública, cambios de protección,
force-push, reconstrucción nativa ni otro candidato. SOURCE completo permanece
inmutable tras la auditoría de tamaño aceptada. El cierre sólo cambia documentos;
el producto sigue siendo 93844432 y la calificación externa 9677e6b5.

El [registro de publicación](l7_rc13_private_publication.md) distingue autorización,
ejecución y comprobación remota. A1/A2/A3/A4 y Book Phase 10 no se inician;
RDX3 permanece OPEN / UNIMPLEMENTED / NOT WAIVED.

Publicación privada verificada: [v1.2.0-l7-rc13](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.2.0-l7-rc13),
release ID 453885660, publicada 2026-11-21T18:21:25Z como prerelease, draft=false.
Tag y promoción inicial: d6e78bf6e783350208d7c7b4be7c4e635b3ee69b. La API
confirma los tamaños y SHA-256 exactos de D1, D2 y SOURCE, más SHA256SUMS.txt;
repositorio privado. El registro de publicación conserva el aviso del servidor
sobre la excepción existente del propietario, sin cambiar reglas ni opciones
administrativas. El cierre posterior sólo añade este resultado documental.
**L7 — PASS / COMPLETE / AUTHOR ACCEPTED / PRIVATE GITHUB RELEASE PUBLISHED**.