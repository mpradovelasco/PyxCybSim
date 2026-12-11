"""Validate the PB01.D documentary overlay against the accepted C2 checkpoint."""

import argparse
import csv
from collections import Counter
from graphlib import CycleError, TopologicalSorter
from importlib.metadata import distribution
import json
from pathlib import Path
import re
from urllib.request import url2pathname

import check_post_book_01_dynamic_reconciliation as accepted


BASE = "161ecadd877645e5c9dcb01863d5c63617c95554"
D = accepted.D
R = accepted.R
REPORT = "PB01-D-prioritization.md"
METHOD = "prioritization-methodology.md"
DECISIONS = "planning-decisions.md"
FINDINGS = "findings-prioritization.tsv"
CANDIDATES = "candidate-interventions.tsv"
INCIDENTS = "incidental-observations.tsv"
DEPS = "intervention-dependencies.tsv"
MATRIX = "prioritization-matrix.tsv"
PRODUCTS = (REPORT, METHOD, DECISIONS, FINDINGS, CANDIDATES, INCIDENTS, DEPS, MATRIX)
HELPER = "tools/agent/check_post_book_01_prioritization.py"

BASELINE = {
    "DEFECTO_ACTUAL_CONFIRMADO": 7,
    "FALLO_PRUEBA_ACTUAL_CONFIRMADO": 7,
    "FALLO_HISTORICO_NO_REPRODUCIDO": 3,
    "RESUELTO_EVIDENCIA_VERIFICADA": 18,
    "PARCIALMENTE_RESUELTO": 4,
    "LIMITACION_RETENIDA": 23,
    "BRECHA_DE_CALIFICACION": 14,
    "CALIFICACION_ACOTADA_OBTENIDA": 3,
    "DIFERIMIENTO_VIGENTE": 10,
    "MEJORA_PENDIENTE": 7,
    "COMPROMISO_PENDIENTE": 1,
    "CONTROL_RECONCILIADO": 6,
    "PROPUESTA_SIN_AUTORIZACION": 2,
    "SUPERADO_O_RETIRADO": 2,
    "INDETERMINADO": 2,
}
FAMILIES = {f"FAM{index}" for index in range(1, 6)}
RELATIONS = {
    "PRERREQUISITO_DURO", "DECISION_CONTRATO_CIENTIFICO", "DEPENDENCIA_ARQUITECTONICA",
    "REGRESION_COMPARTIDA", "DEPENDENCIA_CALIFICACION", "ORDEN_PREFERENTE", "COORDINACION",
    "INDEPENDIENTE",
}
HARD_EFFECTS = {"BLOQUEA_IMPLEMENTACION", "BLOQUEA_VERIFICACION_EN_ALCANCE"}
NONACTIVE = {
    "REFERENCIA_HISTORICA", "SIN_AUTORIZACION", "DIFERIMIENTO_VIGENTE",
}
REQUIRED_FIELDS = {
    "familia_primaria", "familias_secundarias", "naturaleza_B", "impacto_cientifico",
    "impacto_funcional", "impacto_operativo", "aplicabilidad_demostrada", "prevalencia",
    "detectabilidad_y_alternativa", "fuerza_evidencia", "verificacion_C2", "incertidumbre",
    "dependencias_tecnicas", "alcance", "riesgo_regresion", "urgencia", "elegibilidad_D",
    "autoridad_existente", "candidatos", "decisiones", "fundamento",
}
require, git, table = accepted.require, accepted.git, accepted.table


def keys(value):
    return set() if value == "NONE" else set(value.split(","))


def ids(prefix, count, width=2):
    return {f"{prefix}{index:0{width}}" for index in range(1, count + 1)}


def verify_scope(root, main):
    allowed = {(D / name).as_posix() for name in PRODUCTS} | {R.as_posix(), HELPER}
    changed = set(git(root, "diff", "--name-only", BASE).decode().splitlines())
    changed.update(git(root, "ls-files", "--others", "--exclude-standard").decode().splitlines())
    require(changed == allowed, f"Unexpected or missing PB01.D paths: {sorted(changed ^ allowed)}")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    require(git(root, "branch", "--show-current").decode().strip() == accepted.BRANCH, "Unexpected campaign branch")
    require(head == BASE or git(root, "rev-parse", "HEAD^").decode().strip() == BASE, "PB01.D ancestry")
    require(git(root, "rev-parse", f"{BASE}^").decode().strip() == accepted.BASE, "Accepted C2 ancestry")
    git(root, "diff", "--check", BASE)
    git(root, "diff", "--cached", "--check")
    require(not git(main, "status", "--porcelain").strip(), "Primary checkout changed")
    for ref, sha in (
        ("HEAD", accepted.static.recovery.BASE), ("refs/heads/main", accepted.static.recovery.BASE),
        ("refs/remotes/origin/main", accepted.static.recovery.BASE),
        ("refs/tags/v1.3.0", "6d2eccfd4623336b403bff5791c30c12b35fdcb2"),
        ("refs/tags/v1.3.0^{}", accepted.static.recovery.RELEASE),
    ):
        require(git(main, "rev-parse", ref).decode().strip() == sha, f"Primary reference changed: {ref}")
    editable = json.loads(distribution("PyxCybSim").read_text("direct_url.json") or "{}")
    require(editable.get("dir_info", {}).get("editable") is True
            and editable.get("url", "").startswith("file:")
            and Path(url2pathname(editable["url"].removeprefix("file:"))).resolve() == main.resolve(), "Primary editable binding changed")
    old = git(root, "show", f"{BASE}:{R.as_posix()}").decode()
    new = R.read_text(encoding="utf-8-sig")
    start, end = "## POST-BOOK-01", "## Current LLM planning authority"
    require(old.split(start, 1)[0] == new.split(start, 1)[0]
            and old.split(end, 1)[1] == new.split(end, 1)[1], "Different roadmap section changed")
    old_record = old.split(end, 1)[0].strip()
    new_record, addition = new.split(end, 1)[0].split("### PB01.C author acceptance and PB01.D authorization", 1)
    def preserved(text):
        return [line for line in text.strip().splitlines() if not line.startswith(("| PB01.C |", "| PB01.D |"))]

    require(preserved(old_record) == preserved(new_record), "Accepted roadmap history changed")
    for marker in (BASE, "AUTHOR APPROVED", "SPECIFIC QUALIFICATION AND EVIDENCE GAPS RETAINED",
                   "PRIORITIZATION COMPLETE", "DOCUMENTARY VALIDATION PASS", "AUTHOR REVIEW PENDING",
                   "CDEC-01", "CDEC-02", "CDEC-03", "PB01.E — Proposed phase prompt for later authorization",
                   "MAX_PHASES_PER_RUN = 1", "Production software changes **NONE**"):
        require(marker in addition, f"Missing roadmap gate: {marker}")
    for name in PRODUCTS:
        require(f"validation/post_book_01/{name}" in addition, f"Missing roadmap dossier link: {name}")
        contents = (D / name).read_text(encoding="utf-8-sig")
        require(not accepted.SECRET.search(contents), f"Sensitive material pattern in {name}")
        if name.endswith(".md"):
            for target in re.findall(r"\[[^\]\n]+\]\(([^ )]+)\)", contents):
                local_file = target.split("#", 1)[0]
                if local_file and "://" not in local_file:
                    require((D / local_file).is_file(), f"Missing documentary target in {name}: {target}")


def verify_baseline():
    recovered = table("findings-recovery.tsv", "id")
    classified = table("findings-classification.tsv", "id")
    static = table("findings-reconciliation.tsv", "id")
    integrated = table(accepted.INTEGRATED, "id")
    delta = table(accepted.DELTA, "id")
    planned = table("reconciliation-verification-plan.tsv", "id")
    relations = table("reconciliation-relationships.tsv", "id")
    results = table(accepted.RESULTS, "verificacion")
    evidence = table(accepted.EVIDENCE, "evidencia")
    require(set(recovered) == set(classified) == set(static) == set(integrated) == ids("PB01-F", 109, 4),
            "Accepted 109 IDs must agree across A/B/C")
    require(len(relations) == 255 and all(row["canonico_duplicado"] == "NONE" for row in integrated.values()),
            "Accepted relationship or duplicate count changed")
    counts = accepted.verify_accounting(planned, static, integrated, delta, results, evidence)
    require(counts == BASELINE, f"Accepted disposition counts changed: {counts}")
    return integrated, results, evidence


def verify_registers(baseline, checks, evidence, decisions, findings, candidates, incidents):
    require(set(findings) == set(baseline), "Individual coverage mismatch")
    require(set(candidates) == ids("PB01-I", 25), "Candidate coverage mismatch")
    require(set(incidents) == ids("PB01-INC", 3), "Incidental coverage mismatch")
    require(set(decisions) == ids("PB01-DG", 11), "Decision coverage mismatch")
    correction = {row["id"] for row in findings.values()
                  if row["elegibilidad_D"] in {"CORRECCION_CANDIDATA", "CORRECCION_TRAS_CONTRATO"}}
    require(correction == ids("PB01-F", 7, 4), "Unexpected correction eligibility")
    for identifier, row in findings.items():
        historic = baseline[identifier]
        for field in ("original", "disposicion_C2", "naturaleza_B", "verificacion_C2"):
            require(row[field] == historic[field], f"{identifier}: altered C2 field {field}")
        require(REQUIRED_FIELDS <= row.keys() and all(value.strip() for value in row.values()),
                f"{identifier}: incomplete prioritization")
        require(row["prevalencia"] == "UNKNOWN", f"{identifier}: unsupported prevalence estimate")
        primary = row["familia_primaria"]
        require(primary in FAMILIES and keys(row["familias_secundarias"]) <= FAMILIES - {primary},
                f"{identifier}: invalid family")
        refs = keys(row["candidatos"])
        require(refs <= candidates.keys() and keys(row["decisiones"]) <= decisions, f"{identifier}: dangling link")
        require(row["elegibilidad_D"] not in NONACTIVE or not refs, f"{identifier}: inactive work linked as a candidate")
        if historic["disposicion_C2"] == "FALLO_PRUEBA_ACTUAL_CONFIRMADO":
            require(row["elegibilidad_D"] == "INVESTIGACION", f"{identifier}: Qt investigation converted to correction")
        if historic["disposicion_C2"] == "FALLO_HISTORICO_NO_REPRODUCIDO":
            require(row["elegibilidad_D"] == "SEGUIMIENTO_ACOTADO", f"{identifier}: non-reproduction promoted")
        require(len(row["fundamento"]) >= 30, f"{identifier}: rationale missing")

    for identifier, row in incidents.items():
        require(row["verificacion_C2"] in checks and keys(row["contexto_original"]) <= findings.keys()
                and row["candidato"] in candidates and keys(row["evidencias"]) <= evidence.keys(),
                f"{identifier}: incidental provenance or candidate link missing")
        require(bool(keys(row["evidencias"])) and all(
            row["verificacion_C2"] in keys(evidence[receipt]["checks"]) for receipt in keys(row["evidencias"])
        ), f"{identifier}: evidence belongs to a different verification")
    for identifier, row in candidates.items():
        linked = {finding for finding, assessment in findings.items() if identifier in keys(assessment["candidatos"])}
        observations = {incident for incident, sighting in incidents.items() if sighting["candidato"] == identifier}
        require((linked or observations) and keys(row["hallazgos"]) == linked
                and keys(row["observaciones_incidentales"]) == observations, f"{identifier}: broken reciprocal links")
        require(row["familia_primaria"] in FAMILIES and keys(row["decisiones"]) <= decisions
                and keys(row["verificaciones_C2"]) <= checks.keys(), f"{identifier}: invalid authority or decision")
        require(all(Path(path).exists() for path in keys(row["autoridades"])), f"{identifier}: missing path authority")
        require(all(value.strip() for value in row.values()), f"{identifier}: incomplete candidate")
    require(keys(candidates["PB01-I01"]["hallazgos"]) >= {"PB01-F0002", "PB01-F0003", "PB01-F0004"},
            "Dose equivalence and both R208 oracles must remain individually linked")
    require(keys(findings["PB01-F0006"]["candidatos"]) == {"PB01-I03", "PB01-I04"},
            "R249 contract preparation and correction must remain separate")
    require({key for key, row in findings.items() if row["elegibilidad_D"] == "COMPROMISO_CON_PUERTA"}
            == {"PB01-F0077"}, "Existing gated commitment has changed")


def verify_dependencies(dependencies, candidates, decisions):
    nodes = set(candidates) | decisions
    topology = TopologicalSorter({node: set() for node in nodes})
    blocking = set()
    seen = set()
    for identifier, row in dependencies.items():
        origin, target, relation = row["origen"], row["destino"], row["relacion"]
        link = origin, target, relation
        effect = row["efecto"]
        require(origin in nodes and target in nodes and origin != target and relation in RELATIONS
                and link not in seen and row["alcance"] and row["fundamento"], f"Invalid dependency {identifier}")
        require(effect in HARD_EFFECTS | {"NO_BLOQUEA"}, f"Unknown dependency effect {identifier}")
        require(effect == "NO_BLOQUEA" or relation not in {
            "REGRESION_COMPARTIDA", "ORDEN_PREFERENTE", "COORDINACION", "INDEPENDIENTE",
        }, f"Informative edge became blocking: {identifier}")
        require(relation != "PRERREQUISITO_DURO" or effect in HARD_EFFECTS,
                f"Hard prerequisite without stated effect: {identifier}")
        seen.add(link)
        if effect in HARD_EFFECTS:
            blocking.add((origin, target))
            topology.add(target, origin)
    require({("PB01-I03", "PB01-I04"), ("PB01-DG03", "PB01-I04"),
             ("PB01-I25", "PB01-I08"), ("PB01-I25", "PB01-I09"), ("PB01-DG09", "PB01-I23")} <= blocking,
            "Required hard gates missing")
    require({relation for _, _, relation in seen} == RELATIONS, "Missing a dependency relationship type")
    try:
        tuple(topology.static_order())
    except CycleError as error:
        require(False, f"Blocking dependency cycle: {' -> '.join(error.args[1])}")
    return len(blocking), len(dependencies) - len(blocking)


def verify_matrix(findings, candidates, incidents, dependencies):
    rows = table_by_counts(D / MATRIX)
    expected = {}
    groups = (
        ("HALLAZGOS_ORIGINALES", findings,
         ("disposicion_C2", "familia_primaria", "urgencia", "elegibilidad_D", "fuerza_evidencia",
          "impacto_cientifico", "impacto_funcional", "impacto_operativo")),
        ("CANDIDATOS", candidates, ("familia_primaria", "tipo", "urgencia", "alcance")),
        ("OBSERVACIONES_INCIDENTALES", incidents, ("familia_primaria", "estado")),
        ("RELACIONES_DE_PLANIFICACION", dependencies, ("relacion", "efecto")),
    )
    for name, items, dimensions in groups:
        expected[name, "TOTAL", "TOTAL"] = len(items)
        for dimension in dimensions:
            counts = Counter(row[dimension] for row in items.values())
            expected.update({(name, dimension, key): count for key, count in counts.items()})
    require(rows == expected, "Planning count matrix does not match registers")
    report = (D / REPORT).read_text(encoding="utf-8")
    disposition_counts = sorted(int(count) for count in re.findall(r"^\| [^|\n]+ \| (\d+) \|$", report, re.M))
    require(disposition_counts == sorted([109, *BASELINE.values()]), "Report disposition counts mismatch")
    family_counts = re.findall(r"^\| ([1-5]) · [^|]+ \| (\d+) \| (\d+) \|", report, re.M)
    require(len(family_counts) == 5 and all(
        rows["HALLAZGOS_ORIGINALES", "familia_primaria", "FAM" + index] == int(individuals)
        and rows["CANDIDATOS", "familia_primaria", "FAM" + index] == int(interventions)
        for index, individuals, interventions in family_counts
    ), "Report family counts mismatch")


def table_by_counts(path):
    counts = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = row["poblacion"], row["dimension"], row["valor"]
            require(key not in counts, f"Duplicate matrix count: {key}")
            counts[key] = int(row["registros"])
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-root", required=True, type=Path)
    args = parser.parse_args()
    verify_scope(Path.cwd(), args.main_root)
    baseline, checks, evidence = verify_baseline()
    decision_text = (D / DECISIONS).read_text(encoding="utf-8")
    decisions = set(re.findall(r"^### (PB01-DG[0-9]{2})\b", decision_text, re.M))
    findings = table(FINDINGS, "id")
    candidates = table(CANDIDATES, "id")
    incidents = table(INCIDENTS, "id")
    dependencies = table(DEPS, "id")
    verify_registers(baseline, checks, evidence, decisions, findings, candidates, incidents)
    hard, advisory = verify_dependencies(dependencies, candidates, decisions)
    verify_matrix(findings, candidates, incidents, dependencies)
    print(f"PASS: {len(findings)} preserved dispositions, {len(candidates)} candidates, {len(incidents)} incidentals.")
    print(f"PASS: {hard} scoped blocking and {advisory} advisory dependencies. Blocking graph is acyclic.")
    print("PASS: Accepted records, published refs, editable binding, and production paths protected.")


if __name__ == "__main__":
    main()
