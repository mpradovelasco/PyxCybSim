"""Verify PB01.C2 accounting, replay receipts, and preservation of C1."""
from collections import Counter
import argparse
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

import check_post_book_01_reconciliation as static

BASE = "600bbd576d91eafb96d99a88d814a07323edd0c7"
BRANCH = "codex/post-book-01"
D = static.DOSSIER
R = static.ROADMAP
REPORT = "PB01-C2-dynamic-reconciliation.md"
DECISIONS = "contract-decisions.md"
INTEGRATED = "findings-reconciliation-final.tsv"
DELTA = "reconciliation-disposition-delta.tsv"
RESULTS = "empirical-verification-results.tsv"
EVIDENCE = "empirical-evidence-register.tsv"
BUNDLE = "PB01-C2-evidence.zip"
HELPER = "tools/agent/check_post_book_01_dynamic_reconciliation.py"
SUPPLEMENT = "PB01-S01"
LOG_FIELDS = {"comando_hijo": "COMMAND", "cwd": "CWD", "interprete_wrapper": "PYTHON", "codigo": "EXIT_CODE",
              "segundos": "DURATION_SECONDS", "terminacion": "TERMINATION_REASON"}
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-proj-|AKIA)[a-zA-Z0-9_-]{16,}"
                    r"|(?i:\bauthorization:\s*bearer\s+[a-z0-9._-]{12,})")

require = static.require
git = static.git


def table(name, key):
    with (D / name).open(encoding="utf-8-sig", newline="") as stream:
        return unique_rows(csv.DictReader(stream, delimiter="\t"), key)


def unique_rows(reader, key):
    rows = {}
    for entry in reader:
        require(None not in entry and all(value is not None for value in entry.values()), "Malformed TSV row")
        identifier = entry[key]
        require(bool(identifier) and identifier not in rows, f"Empty or repeated TSV id: {identifier}")
        rows[identifier] = entry
    return rows


def fields(text, name):
    return [match.strip() for match in re.findall(rf"^{name}=(.*)$", text, re.M)]


def verify_scope(root, main):
    allowed = {str(D / name).replace("\\", "/")
               for name in (REPORT, DECISIONS, INTEGRATED, DELTA, RESULTS, EVIDENCE, BUNDLE)}
    allowed.update({R.as_posix(), HELPER})
    paths = set(git(root, "diff", "--name-only", BASE).decode().splitlines())
    paths.update(git(root, "ls-files", "--others", "--exclude-standard").decode().splitlines())
    require(paths == allowed, f"Unexpected or missing C2 paths: {sorted(paths ^ allowed)}")
    git(root, "merge-base", "--is-ancestor", BASE, "HEAD")
    require(git(root, "branch", "--show-current").decode().strip() == BRANCH, "Unexpected campaign branch")
    require(git(root, "rev-parse", f"{BASE}^").decode().strip() == static.ACCEPTED_B, "C1 ancestry mismatch")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    require(head == BASE or git(root, "rev-parse", "HEAD^").decode().strip() == BASE, "C2 must be a direct child of C1")
    require(not git(main, "status", "--porcelain").strip(), "Primary checkout changed")
    old = git(root, "show", f"{BASE}:{R.as_posix()}").decode()
    new = R.read_text(encoding="utf-8-sig")
    start = "## POST-BOOK-01"
    end = "## Current LLM planning authority"
    require(old.split(start, 1)[0] == new.split(start, 1)[0]
            and old.split(end, 1)[1] == new.split(end, 1)[1], "Different roadmap section changed")
    historic_marker = "### PB01.C — Static reconciliation record"
    require(old.split(historic_marker, 1)[1].split(end, 1)[0].strip()
            in new.split(end, 1)[0], "Historic C1 checkpoint text rewritten")
    for marker in (BASE, "AUTHOR APPROVED", "EMPIRICAL VERIFICATION ACCOUNTED FOR",
                   "DOCUMENTARY VALIDATION PASS", "RECONCILIATION COMPLETE", "AUTHOR REVIEW PENDING",
                   "PB01.D", "PB01.E", "NOT STARTED", "CDEC-01", "CDEC-02", "CDEC-03", REPORT):
        require(marker in new.split(end, 1)[0], f"Missing roadmap state: {marker}")
    git(root, "diff", "--check", BASE)


def verify_c1(root, args, current):
    # The historic checker bounds A–C1 diffs. C2 checks its own path boundary above.
    # Reuse every actual authority, content, relationship, matrix and portability check.
    old_tree = git(root, "ls-tree", "-r", "--name-only", BASE, "--", D.as_posix()).decode().splitlines()
    for path in old_tree:
        data = Path(path).read_bytes().replace(b"\r\n", b"\n")
        require(data == git(root, "show", f"{BASE}:{path}"), f"Overwritten C1 data: {path}")
    require(len(current) == 109 and len(old_tree) > 10, "C1 dossier absent")
    authorities = static.read("reconciliation-authorities.tsv", "id")
    trees = static.verify_authorities(root, args.book_root, args.cybsim_root, args.evidence_root,
                                      args.rc5_root, authorities)
    historic = static.read("findings-recovery.tsv", "id")
    earlier = static.read("findings-classification.tsv", "id")
    questions = static.read("reconciliation-questions.tsv", "pregunta_id")
    plans = static.read("reconciliation-verification-plan.tsv", "id")
    links = static.read("reconciliation-relationships.tsv", "id")
    report = (D / "PB01-C-reconciliation.md").read_text(encoding="utf-8-sig")
    plan_report = (D / "reconciliation-verification-plan.md").read_text(encoding="utf-8-sig")
    static.verify_rows(current, historic, earlier, questions, authorities, trees, plans, links, report)
    static.verify_links_and_checks(current, earlier, links, plans, plan_report)
    static.verify_matrix(current, report)
    static.verify_portability()
    return plans


def verify_archive(pack, evidence, check_ids):
    zip_members = pack.namelist()
    require(len(zip_members) == len(set(zip_members)) == len(evidence), "Archive and register differ in count")
    require(set(zip_members) == {row["miembro_zip"] for row in evidence.values()}, "Missing or unregistered ZIP entries")
    for identifier, item in evidence.items():
        name = item["miembro_zip"]
        path = PurePosixPath(name)
        require(not path.is_absolute() and ".." not in path.parts and "\\" not in name
                and "qsettings-before.json" not in name and "qsettings-after.json" not in name,
                f"Unsafe or private archive member: {name}")
        require(set(item["checks"].split(",")) <= check_ids | {"ADMISION"}, f"Unknown evidence owner: {identifier}")
        content = pack.read(name)
        require(len(content) == int(item["bytes"]) and hashlib.sha256(content).hexdigest() == item["sha256"],
                f"Corrupt evidence member: {name}")
        if path.suffix in {".mat", ".png"}:
            if path.suffix == ".png":
                require(content.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid capture signature: {name}")
            continue
        decoded = content.decode("utf-8-sig", errors="replace")
        require(not SECRET.search(decoded), f"Private material pattern in {name}")
        if item["tipo"] == "LOG":
            for col, exact in LOG_FIELDS.items():
                values = fields(decoded, exact)
                require(values and values[-1] == item[col], f"Receipt {exact} differs: {name}")
            require(item["comando_hijo"] and item["cwd"] and item["interprete_wrapper"], f"Incomplete log: {name}")
    for name in (REPORT, DECISIONS, INTEGRATED, DELTA, RESULTS, EVIDENCE):
        require(not SECRET.search((D / name).read_text(encoding="utf-8-sig")), f"Private pattern in {name}")


def verify_accounting(plans, base, integrated, delta, results, evidence):
    expected = {name: plan["hallazgos"] for name, plan in plans.items()} | {SUPPLEMENT: "PB01-F0007"}
    require(set(results) == set(expected) == {f"PB01-CV{n:02}" for n in range(1, 16)} | {SUPPLEMENT},
            "Unexpected or unaccounted verification IDs")
    mapped = {finding: check for check, ids in expected.items() for finding in ids.split(",")}
    require(len(mapped) == 38 and len(delta) == 38 and set(delta) == set(mapped), "37+1 mapping mismatch")
    require(list(integrated) == list(base) and len(base) == 109, "Missing or reordered C1 identifiers")
    require(Counter(row["ejecucion"] for row in results.values()) == {"EJECUTADA": 12, "PARCIAL": 3, "BLOQUEADA": 1},
            "Execution count differs")
    for check, row in results.items():
        require(row["hallazgos"] == expected[check], f"Finding IDs changed: {check}")
        ids = row["evidencias_C2"].split(",")
        require(len(set(ids)) == len(ids) and all(identifier in evidence for identifier in ids),
                f"Missing evidence IDs: {check}")
        linked = {identifier for identifier, item in evidence.items() if check in item["checks"].split(",")}
        require(linked == set(ids) and any(evidence[e]["tipo"] == "LOG" for e in ids), f"Missing commands: {check}")
        require(all(row[k] for k in ("observacion", "contrato", "calificacion", "resultado_y_limite")),
                f"Unqualified interpretation: {check}")
    for identifier, original in base.items():
        new = integrated[identifier]
        require({key: new[key] for key in original} == original, f"Lost baseline columns: {identifier}")
        if identifier in mapped:
            entry = delta[identifier]
            require(entry["antes"] == original["disposicion_C"] and entry["despues"] == new["disposicion_C2"],
                    f"Broken disposition chain: {identifier}")
            require(entry["cambio"] == ("SI" if entry["antes"] != entry["despues"] else "NO")
                    and entry["verificacion_C2"] == (check := mapped[identifier])
                    and entry["evidencias_C2"] == results[check]["evidencias_C2"], f"Untraced delta: {identifier}")
            for key in ("verificacion_C2", "observacion_C2", "evidencias_C2", "fundamento_C2"):
                require(new[key] == entry[key] and bool(entry[key]), f"Integrated {key} mismatch: {identifier}")
        else:
            require(new["disposicion_C2"] == original["disposicion_C"] and not new["evidencias_C2"]
                    and new["verificacion_C2"] == "NINGUNA", f"Unjustified out-of-scope change: {identifier}")
    require(sum(entry["cambio"] == "SI" for entry in delta.values()) == 15, "Disposition delta count")
    return Counter(row["disposicion_C2"] for row in integrated.values())


def verify_empirical(pack, report):
    def payload(name):
        return json.loads(pack.read(f"results/{name}.json").decode("utf-8-sig"))

    def result(name):
        return payload(name)["result"]

    binding = payload("identity-before")["binding"]
    require(binding == payload("identity-after")["binding"] and binding["revision"] == static.recovery.BASE,
            "Primary environment identity changed")
    require(binding["prefix"].lower().endswith("om_env"), "Unexpected environment")
    qt = result("CV01-v2-original-instrumented-visible")["runs"]
    require(Counter(q["mode"] for q in qt) == {"original": 10, "instrumented": 10, "visible": 10}, "Qt pair count")
    for run in qt:
        expected = 1 if int(run["finding"][-2:]) < 38 else 0
        log = pack.read("logs/" + Path(run["raw_log"]).name)
        require(int(fields(log.decode("utf-8"), "EXIT_CODE")[-1]) == expected == run["exit"]
                and b"collected 1 item" in log and "QT_SETTINGS_GUARD=UNCHANGED" in run["wrapper_status_lines"],
                f"Unverified Qt result: {run['mode']} {run['finding']}")
        if run["mode"] == "visible":
            require(run["desktop"]["local_active_default"] and run["qpa"] == "windows",
                    "Desktop qualification lacks active local input desktop")
        if expected == 0:
            require(b'"transcript": [458, 212]' in log, "Qt attachment height changed in receipt")
    require(payload("qt-settings-restoration")["all_values_restored"], "Settings remediation failed verification")
    preconditions = payload("qualification-preconditions")
    require(not preconditions["exact_d2_identified"] and not preconditions["reader_observed_modalities"],
            "Blocked qualification reported without evidence")
    mon = result("CV03")
    csv_rows = list(csv.DictReader(StringIO(pack.read("fixtures/Monitor501.csv").decode("utf-8-sig"))))
    require(len(csv_rows) == mon["CSV"]["rows"] == 501 and float(csv_rows[-1]["VALUE"]) == 9999.
            and mon["preview"] == {"rows": 500, "max": 499.}, "Preview mismatch")
    nl = result("CV04")
    sample = next(x for x in nl["R170"]["historical_grid"]["samples"] if x["time_h"] == 120.24)
    require(abs(sample["depot_obs_mg"] - sample["depot_ref_mg"] - .15198149812175) < 1e-10
            and nl["R171"]["historical"]["negative_count"][4] == 220, "Untraceable R170/R171 numbers")
    scaling = result("CV04-scale")
    require(len(scaling["same_problem"]) == 3 and all(not any(row["max_abs_delta_by_state_nmol"])
                for row in scaling["same_problem"]) and [row["negative_samples"] for row in scaling["physical_dose_variation"]]
            == [777, 0, 220, 0], "State scale and unit-representation controls differ")
    doses = result("CV05")["cases"]
    require([d["integrated_amount_mg"] for d in doses] == [60., 3600., 216000., 2.5], "R197 dose control differs")
    onset = result("CV06")
    require(onset["linear"]["observed_grouped_area_mg"] == 3900.
            and abs(onset["hybrid"]["grouped_amount_mg"] - 19965.) < 1e-8, "R208 dose evidence differs")
    require(len(result("CV07")["direct"]) == 6 and result("CV07")["expert"]["error"] == "TypeError",
            "R236 distinction missing")
    mom = result("CV08")
    require(len(mom["moments"]) == 4 and all(m["observed_14_15"] > 0 and m["toe_14_15"] > 0 for m in mom["moments"])
            and mom["strict"]["MRT_moments_zero"]["error"] == mom["strict"]["Rbar_single_dose_zero"]["error"] == "ValueError",
            "R249 and strict controls differ")
    end = result("CV09")["endpoint"]
    require(end["last_source_h"] == 1440. and end["time_requested_h"] == 1441.
            and end["abs_error_from_rounded_nM"] <= .5e-6, "R224 endpoint receipt differs")
    r_raw = pack.read("logs/pb01c2-v10-rscript-values_005651.log")
    require(b"ERROR_PKNCADOSE 'length = 2'" in r_raw and b"13.4101064033336" in r_raw, "PKNCA comparisons missing")
    om = result("CV11")["cases"]
    require(om["short"]["report"]["comparison"]["max_abs_error"] == 0
            and om["long"]["report"]["status"] == "failed", "W7 depth results misrecorded")
    direct = result("CV12")
    require(direct["sequential"]["ok"] and direct["process_isolated"]["ok"]
            and direct["timeout_pre_dispatch"]["error"] == "OMExternalBackendOptionError", "Direct OM results misrecorded")
    require(all(row["max_abs_error_vs_left"] == 0 and not row["worker_active_after_return"]
                for row in direct["process_isolated"]["outcomes"]), "Direct OM isolation or left-limit mismatch")
    cli = pack.read("logs/pytest_safe_all_testpaths_002656.log")
    require(b"2 failed, 1 passed" in cli, "Expected distinct CLI outcomes absent")
    fmu = result("CV14")
    require(fmu["backend_used"] == "fmpy" and len(fmu["dataset"]) == 8 and fmu["successful"] == len(fmu["failed"]) == 1
            and fmu["absolute_error_vs_rc5_kg"] <= 1e-15, "FMPy population evidence differs")
    tutorial = result("R40-R202")
    grouped = next(x["text"] for x in tutorial["book"]["text_outputs"] if x["cell_zero_based"] == 30)
    require(tutorial["distributed"]["exit"] == 1 and tutorial["book"]["exit"] == 0 and grouped.count("ok        6") == 3,
            "Tutorial supplement not demonstrated")
    for claim in ("255 vínculos", "quince disposiciones", "once valores", "109 registros"):
        require(claim in report, f"Important accounting missing in report: {claim}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "cybsim", "evidence", "rc5"):
        parser.add_argument(f"--{name}-root", required=True, type=Path)
    args = parser.parse_args()
    base = table("findings-reconciliation.tsv", "id")
    verify_scope(Path.cwd(), args.evidence_root)
    plans = verify_c1(Path.cwd(), args, base)
    integrated = table(INTEGRATED, "id")
    delta = table(DELTA, "id")
    results = table(RESULTS, "verificacion")
    evidence = table(EVIDENCE, "evidencia")
    baseline = Counter(row["disposicion_C"] for row in base.values())
    require(baseline["DEFECTO_ACTUAL_CONFIRMADO"] == 7 and baseline["RESUELTO_EVIDENCIA_VERIFICADA"] == 18
            and baseline["INDETERMINADO"] == 13 and baseline["BRECHA_DE_CALIFICACION"] == 18, "Baseline count mismatch")
    counts = verify_accounting(plans, base, integrated, delta, results, evidence)
    report = (D / REPORT).read_text(encoding="utf-8")
    reported = [(int(before), int(after)) for before, after in re.findall(r"^\| [^|\n]+ \| (\d+) \| (\d+) \|$",
                                                                           report, re.M)]
    required_pairs = sorted([(baseline[label], counts[label]) for label in baseline.keys() | counts.keys()] + [(109, 109)])
    require(sorted(reported) == required_pairs, "Report count matrix mismatch")
    with ZipFile(D / BUNDLE) as pack:
        verify_archive(pack, evidence, set(results))
        verify_empirical(pack, report)
    print("PASS: A/B/C1 validators and receipts preserved, scope and environment binding verified.")
    print("PASS: CV01–CV15 plus S01, 37+1 findings, 109 original IDs, 255 relationships, 0 duplicates.")
    print(f"PASS: 15 traced disposition changes and {len(evidence)} hashed receipts including blocked and failing outcomes.")
    print(json.dumps(dict(sorted(counts.items())), ensure_ascii=False))


if __name__ == "__main__":
    main()
