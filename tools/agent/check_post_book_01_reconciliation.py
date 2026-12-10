"""Verify PB01.C records, comparison authorities and documentary-only scope."""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import ZipFile

import check_post_book_01_classification as classification
import check_post_book_01_recovery as recovery


ACCEPTED_B = 'b94663a607bedb9531d4eaba2635323f76cbc67c'
DOSSIER = recovery.RECOVERY
ROADMAP = recovery.ROADMAP
git = recovery.git
require = recovery.require
read = recovery.load_table
split = classification.split

C_NAMES = (
    'PB01-C-reconciliation.md', 'reconciliation-authorities.tsv', 'findings-reconciliation.tsv',
    'reconciliation-matrix.tsv', 'reconciliation-relationships.tsv',
    'reconciliation-verification-plan.md', 'reconciliation-verification-plan.tsv',
)
C_HELPER = 'tools/agent/check_post_book_01_reconciliation.py'
DIMENSIONS = ('disposicion_C', 'base_probatoria_C', 'alcance_C', 'preparacion_D', 'naturaleza_B',
              'elegibilidad_B', 'recuento_A', 'area', 'alcance_cierre_C', 'verificacion_C')
BASES = {'ESTATICA_E_HISTORICA_APLICABLE', 'HISTORICA_APLICABLE_A_IDENTIDAD', 'ESTATICA_Y_DOCUMENTAL',
         'DOCUMENTAL', 'ESTATICA_HISTORICA_SIN_EQUIVALENCIA_AMBIENTAL'}
SCOPES = {'FUENTE_CON_FIXTURE', 'FUENTE_Y_CONTRATO', 'ARTEFACTO_Y_FUENTE', 'CONFIGURACION_HISTORICA', 'CONTRATO'}
READINESS = {'SIN_GATE', 'DESEABLE', 'DIFERIBLE', 'ESENCIAL_CONTRATO'}
DECISION_IDS = {'CDEC-01': 'PB01-F0006', 'CDEC-02': 'PB01-F0008', 'CDEC-03': 'PB01-F0016'}
REPORT_TABLES = {
    'Disposición por registro': 'disposicion_C', 'Fundamento probatorio': 'base_probatoria_C',
    'Preparación para PB01.D': 'preparacion_D',
}
PRESERVE_A = {
    'original': 'original', 'titulo': 'titulo', 'area': 'area', 'recuento_A': 'recuento',
    'disposicion_A': 'disposicion_original', 'ultimo_estado_historico': 'ultimo_estado_historico',
    'observado_A': 'observado', 'esperado_A': 'esperado', 'revision_historica': 'revision',
    'medio_historico': 'artefacto', 'fuentes_A': 'fuentes', 'evidencias_A': 'evidencias',
    'condiciones_A': 'condiciones', 'limite_A': 'brecha',
}
PRESERVE_B = {
    'naturaleza_B': 'naturaleza', 'elegibilidad_B': 'elegibilidad',
    'autoridad_compromiso_B': 'autoridad_compromiso', 'contrato_B': 'contrato',
    'evidencias_RC5': 'evidencias_RC5', 'pregunta_B': 'pregunta_PB01_C',
}


def verify_scope(root):
    allowed = {(DOSSIER / name).as_posix() for name in C_NAMES} | {ROADMAP.as_posix(), C_HELPER}
    changed = set(git(root, 'diff', '--name-only', ACCEPTED_B).decode().splitlines())
    changed.update(git(root, 'ls-files', '--others', '--exclude-standard').decode().splitlines())
    require(changed == allowed, f'Unexpected or missing C paths: {sorted(changed ^ allowed)}')
    git(root, 'merge-base', '--is-ancestor', ACCEPTED_B, 'HEAD')
    require(git(root, 'rev-parse', f'{ACCEPTED_B}^').decode().strip() == classification.SUPPLEMENT,
            'Accepted B parent mismatch')
    require(git(root, 'rev-parse', f'{ACCEPTED_B}^^').decode().strip() == classification.ACCEPTED_A,
            'Accepted A ancestry mismatch')
    accepted_paths = {(DOSSIER / name).as_posix() for name in (
        recovery.REPORTS + recovery.REGISTERS + classification.SUPPLEMENT_NAMES + classification.CLASSIFICATION_NAMES
    )} | {classification.A_HELPER, classification.B_HELPER}
    for path in accepted_paths:
        contents = Path(path).read_bytes().replace(b'\r\n', b'\n')
        require(contents == git(root, 'show', f'{ACCEPTED_B}:{path}'), f'Accepted artifact rewritten: {path}')
    current = ROADMAP.read_text(encoding='utf-8-sig')
    accepted = git(root, 'show', f'{ACCEPTED_B}:{ROADMAP.as_posix()}').decode()
    start, end = '## POST-BOOK-01', '## Current LLM planning authority'
    require(current.split(start, 1)[0] == accepted.split(start, 1)[0] and
            current.split(end, 1)[1] == accepted.split(end, 1)[1], 'A different roadmap section changed')
    require(all(f'validation/post_book_01/{name}' in current for name in C_NAMES), 'Missing C roadmap links')
    require('PB01.B — Author acceptance and PB01.C authorization' in current and
            'STATIC RECONCILIATION COMPLETE / DOCUMENTARY VALIDATION PASS' in current and
            'CDEC-01' in current, 'Author approval or actual stopping state absent from coordinator')
    require(current.count('Not started. Separate author authorization required.') ==
            accepted.count('Not started. Separate author authorization required.') - 1 and
            'PB01.D remains not started' in current and 'PB01.E remains not started' in current,
            'Later phases or their gates changed unexpectedly')
    git(root, 'diff', '--check', ACCEPTED_B)


def verify_authorities(root, book, cybsim, evidence_root, rc5_root, authorities):
    pinned = {'PYX': recovery.BASE, 'REL': recovery.RELEASE, 'BOOK': recovery.BOOK,
              'CYB': recovery.CYBSIM, 'DOC': ACCEPTED_B}
    observed = {
        'PYX': git(root, 'rev-parse', 'refs/heads/main').decode().strip(),
        'REL': git(root, 'rev-parse', 'refs/tags/v1.3.0^{}').decode().strip(),
        'BOOK': git(book, 'rev-parse', 'HEAD').decode().strip(),
        'CYB': git(cybsim, 'rev-parse', 'HEAD').decode().strip(),
        'DOC': git(root, 'rev-parse', ACCEPTED_B).decode().strip(),
    }
    require(observed == pinned and all(authorities[key]['identidad'] == value for key, value in pinned.items()),
            'Comparison revisions differ')
    require(git(root, 'rev-parse', 'refs/tags/v1.3.0').decode().strip() ==
            '6d2eccfd4623336b403bff5791c30c12b35fdcb2', 'Annotated tag identity differs')
    require(git(root, 'rev-parse', 'refs/remotes/origin/main').decode().strip() == recovery.BASE,
            'Local tracking reference differs')
    require(git(root, 'rev-list', '--count', f'{recovery.RELEASE}..{recovery.BASE}').decode().strip() == '69',
            'Release-to-main ancestry count differs')
    require(not git(root, 'diff', '--name-only', recovery.RELEASE, recovery.BASE, '--', 'core', 'gui', 'tests',
                    'tools/agent', 'experiments', 'models', 'packaging', 'pyproject.toml', 'om_env.yml',
                    'INSTALL-TOOLCHAINS.md').strip(), 'Protected comparison trees differ')
    for key in ('H-LTI-DT', 'H-DECIMAL', 'H-RECORD', 'H-BIODATA'):
        repo, accepted = (cybsim, recovery.CYBSIM) if key in {'H-RECORD', 'H-BIODATA'} else (root, recovery.RELEASE)
        git(repo, 'merge-base', '--is-ancestor', authorities[key]['identidad'], accepted)
    rc5_manifest = rc5_root / 'archive-manifest.json'
    classification.regular(rc5_root, directory=True)
    require(authorities['RC5']['identidad'] == f'sha256:{classification.MANIFEST_SHA}' and
            classification.regular(rc5_manifest).st_size == 50389 and
            recovery.sha(rc5_manifest) == classification.MANIFEST_SHA,
            'RC5 manifest identity')
    provenance = evidence_root / 'notes/agent-runs/2026-12-02/post-1.3-disk-cleanup'
    archive_path = provenance / 'candidate-provenance.zip'
    require(recovery.sha(archive_path) == '487e096bfe1818552a452c38cdfd164d197f402fff035463ba934c45d7afdb01',
            'Accepted candidate provenance identity')
    with ZipFile(archive_path) as archive:
        manifest = json.loads(archive.read('PyxCybSim-1.3.0-rc5/portable-manifest.json'))
    require(len(manifest['files']) == 18007 and manifest['source_head'] == recovery.RELEASE,
            'D1 manifest dimensions and source')
    files = {item['path']: item for item in manifest['files']}
    for package, count in {'openpyxl': 0, 'pyfmi': 53, 'fmpy': 444, 'assimulo': 104, 'rpy2': 0}.items():
        pattern = re.compile(rf'^app/{package}(?:[/.\-])', re.IGNORECASE)
        require(sum(bool(pattern.match(path)) for path in files) == count, f'D1 scoped package count: {package}')
    release_receipt = json.loads((provenance / 'final-release-v1.3.0.json').read_text(encoding='utf-8-sig'))
    for key, asset_id in [('D1', 822851669), ('D2', 822853639), ('SOURCE', 822855496)]:
        asset = next(item for item in release_receipt['assets'] if item['id'] == asset_id)
        require(authorities[key]['identidad'] == asset['digest'], f'Published asset identity: {key}')
    rc13 = git(root, 'show', f'{recovery.BASE}:doc/validation/l7_rc13_private_publication.md').decode()
    require(all(identity.removeprefix('sha256:') in rc13 for identity in split(authorities['RC13']['identidad'])),
            'RC13 comparator digest missing from its publication receipt')
    require(authorities['D1R']['identidad'] == authorities['D1']['identidad'],
            'D1R must cite sampled comparison against exact D1')
    tutorial = 'experiments/tutorial/Sweep_Runners.ipynb'
    tutorial_sha = files[f'app/{tutorial}']['sha256']
    require(tutorial_sha == recovery.sha(root / tutorial) ==
            '1a6b83fb3787704379a9e564baf2785c4c92646be8b9d6e885178c51e6f00053', 'Sweep tutorial identity')
    repo_ids = {'PYX': root, 'BOOK': book, 'CYB': cybsim}
    return {key: set(git(repo, 'ls-tree', '-r', '-z', '--name-only', pinned[key]).decode().split('\0'))
            for key, repo in repo_ids.items()}


def verify_references(row, trees, authorities):
    for ref in split(row['anclas_actuales']):
        location, _, fragment = ref.partition('#')
        key, colon, path = location.partition(':')
        require(key in authorities, f"Unknown current authority in {row['id']}: {key}")
        if colon:
            relative = PurePosixPath(path)
            require(key in trees and not relative.is_absolute() and '..' not in relative.parts and
                    path in trees[key], f"Unpinned location in {row['id']}: {ref}")
        if fragment.startswith('L') and fragment[1:].isdigit():
            require(colon and int(fragment[1:]) > 0, f"Invalid line anchor in {row['id']}: {ref}")


def verify_rows(rows, historic, earlier, questions, authorities, trees, plans, links, report):
    require(rows.keys() == historic.keys() == earlier.keys() == {f'PB01-F{i:04}' for i in range(1, 110)},
            'Missing or additional reconciliation IDs')
    rules = classification.section(report, 'Criterios y recuentos', 2).split('### Naturaleza', 1)[0]
    rules = rules.split('### Disposición por registro', 1)[0]
    vocabulary = set(re.findall(r'^\| ([A-Z_]+) \| ', rules, re.MULTILINE))
    for identifier, row in rows.items():
        for field, a_field in PRESERVE_A.items():
            require(row[field] == historic[identifier][a_field], f'Historical A field: {identifier} {field}')
        for field, b_field in PRESERVE_B.items():
            require(row[field] == earlier[identifier][b_field], f'Historical B field: {identifier} {field}')
        qid = row['pregunta_B']
        require(questions[qid]['hallazgo'] == identifier and
                questions[qid]['oraculo_o_control'] == row['control_existente'], f'B question reference: {identifier}')
        require(row['disposicion_C'] in vocabulary and row['base_probatoria_C'] in BASES and
                row['alcance_C'] in SCOPES and row['preparacion_D'] in READINESS, f'Vocabulary: {identifier}')
        require(row['anclas_actuales'] != 'NONE', f'Missing current reference: {identifier}')
        verify_references(row, trees, authorities)
        expected_plans = {plan for plan, entry in plans.items() if identifier in split(entry['hallazgos'])}
        expected_links = {link for link, entry in links.items() if identifier in {entry['hallazgo_a'], entry['hallazgo_b']}}
        require(set(split(row['planes_C'])) == expected_plans and set(split(row['relaciones_C'])) == expected_links,
                f'Nonreciprocal C reference: {identifier}')
        require(row['verificacion_C'] == ('PROPUESTA' if expected_plans else 'SIN_PROPUESTA_ESPECIFICA'),
                f'Verification state: {identifier}')
        require(row['canonico_duplicado'] == 'NONE', f'Unjustified canonical duplicate: {identifier}')
        require(row['decision_autor'] == next((key for key, id_ in DECISION_IDS.items() if id_ == identifier), 'NONE'),
                f'Missing contract decision: {identifier}')
        for field in ('cotejo_actual', 'cambio_desde_la_observacion', 'incertidumbre_y_consecuencia', 'fundamento_C'):
            require(len(row[field]) >= 40, f'Unsubstantiated reconciliation field: {identifier} {field}')
        if historic[identifier]['recuento'] == 'retirado':
            require(row['disposicion_C'] == 'SUPERADO_O_RETIRADO', f'Withdrawal changed: {identifier}')
        if historic[identifier]['recuento'] == 'resuelto':
            require(row['disposicion_C'] == 'RESUELTO_EVIDENCIA_VERIFICADA', f'Historical closure changed: {identifier}')
        if row['autoridad_compromiso_B'] == 'APLAZAMIENTO_RATIFICADO_AUTOR':
            require(row['disposicion_C'] == 'DIFERIMIENTO_VIGENTE', f'Approved deferral disposition: {identifier}')
    confirmed = {item for item, row in rows.items() if row['disposicion_C'] == 'DEFECTO_ACTUAL_CONFIRMADO'}
    require(confirmed == {f'PB01-F{i:04}' for i in range(1, 8)}, 'Confirmed current source cases changed')
    b_defects = {item for item, row in earlier.items() if row['naturaleza'].startswith('DEFECTO_')}
    b_corrections = {item for item, row in earlier.items() if row['elegibilidad'] == 'CORRECCION'}
    require(b_defects == confirmed | {'PB01-F0029'} and b_corrections == confirmed and
            rows['PB01-F0029']['disposicion_C'] == 'RESUELTO_EVIDENCIA_VERIFICADA', 'Historical defect count mapping')
    require(rows['PB01-F0006']['preparacion_D'] == 'ESENCIAL_CONTRATO' and
            rows['PB01-F0060']['disposicion_C'] == 'PARCIALMENTE_RESUELTO', 'Contract or test-scope resolution missing')
    for number in range(31, 41):
        qt = rows[f'PB01-F{number:04}']
        require(qt['disposicion_C'] == 'INDETERMINADO' and 'PB01-CV01' in split(qt['planes_C']),
                f"Qt attribution or matched test missing: {qt['id']}")
        require(number < 38 or all(value in qt['cotejo_actual'] for value in ('altura', '183', '195')),
                f"Qt attachment height changed: {qt['id']}")


def verify_links_and_checks(rows, earlier, links, plans, plan_report):
    by_pair = defaultdict(set)
    for link in links.values():
        a, b = link['hallazgo_a'], link['hallazgo_b']
        require(a in rows and b in rows and a < b and link['canonico_duplicado'] == 'NONE',
                f"Invalid relationship: {link['id']}")
        require(link['tipo_C'] not in by_pair[a, b], f"Duplicate relationship: {link['id']}")
        by_pair[a, b].add(link['tipo_C'])
    require(len(links) == 255, 'Relationship count differs')
    require(by_pair['PB01-F0003', 'PB01-F0004'] >= {'CAUSA_COMUN_VERIFICADA',
                                                  'MISMO_INCIDENTE_HISTORICO', 'PRUEBAS_INDEPENDIENTES'},
            'R208 requirements or evidenced mechanism missing')
    require(by_pair['PB01-F0045', 'PB01-F0072'] == {'CALIFICACION_COMPARTIDA'},
            'Parallel qualification consolidation must preserve separate requirements')
    require(all(not re.search(r'DUPLICADO', label) for group in by_pair.values() for label in group),
            'Definitive duplicate assertion requires an equivalent contract and canonical ID')
    for fid, original in earlier.items():
        for target in re.findall(r'PB01-F\d{4}', original['relaciones_B']):
            require(tuple(sorted((fid, target))) in by_pair, f'B relationship lost: {fid}/{target}')
    required = {'pregunta', 'insuficiencia_nivel_1', 'fixture', 'referencia_y_objetivo', 'entorno_requerido',
                'criterio', 'oraculo_y_tolerancia', 'comando_propuesto', 'aislamiento', 'evidencia_esperada',
                'recursos_dependencias_y_limites', 'necesidad'}
    require(plans.keys() == {f'PB01-CV{i:02}' for i in range(1, 16)}, 'Missing or additional verification proposals')
    covered = set()
    for pid, row in plans.items():
        ids = set(split(row['hallazgos']))
        require(ids and ids <= rows.keys() and required <= row.keys() and row['estado'] == 'PROPUESTA_NO_EJECUTADA',
                f'Unscoped or executed verification: {pid}')
        require(pid in plan_report and 'conda run' in row['comando_propuesto'], f'Plan trace/command: {pid}')
        covered.update(ids)
    require(len(covered) == 37 and all(decision in plan_report for decision in DECISION_IDS),
            'Verification coverage or open decisions differ')


def verify_matrix(rows, report):
    counts = Counter((dimension, row[dimension]) for dimension in DIMENSIONS for row in rows.values())
    with (DOSSIER / 'reconciliation-matrix.tsv').open(encoding='utf-8-sig', newline='') as stream:
        matrix = {}
        for row in csv.DictReader(stream, delimiter='\t'):
            key = row['dimension'], row['categoria']
            require(key not in matrix and row['denominador'] == '109' and row['regla'] == 'EXCLUSIVA_POR_ID',
                    f'Invalid matrix row: {key}')
            matrix[key] = int(row['cantidad'])
    require(dict(counts) == matrix, 'C matrix differs from the reconciliation register')
    for heading, dimension in REPORT_TABLES.items():
        table = classification.section(report, heading, 3)
        declared = {name: int(value) for name, value in re.findall(r'^\| (.+?) \| (\d+) \|$', table, re.MULTILINE)}
        expected = {key[1]: value for key, value in counts.items() if key[0] == dimension}
        require(declared.pop('Total', 0) == 109 and declared == expected, f'Report matrix mismatch: {heading}')
    require('109 de 109' in report and '**6 incidentes**' in report and '**0 duplicados definitivos**' in report,
            'Report record/incident/duplicate accounting missing')


def verify_portability():
    sensitive = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-proj-|AKIA)[a-zA-Z0-9_-]{16,}')
    for name in C_NAMES:
        path = DOSSIER / name
        document = path.read_text(encoding='utf-8-sig')
        require(not sensitive.search(document) and not any(code in document for code in ('\x00', '\u200b', '\u00ad')),
                f'Unexpected sensitive material or encoding: {name}')
        if path.suffix == '.md':
            for target in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^\s)]+)\)', document):
                link = urlsplit(target)
                if not link.scheme and link.path:
                    require((DOSSIER / link.path).is_file(), f'Broken local link: {name} {target}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for dirname in ('book', 'cybsim', 'evidence', 'rc5'):
        parser.add_argument(f'--{dirname}-root', required=True, type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    verify_scope(root)
    authorities = read('reconciliation-authorities.tsv', 'id')
    trees = verify_authorities(root, args.book_root, args.cybsim_root, args.evidence_root, args.rc5_root, authorities)
    historic = read('findings-recovery.tsv', 'id')
    earlier = read('findings-classification.tsv', 'id')
    questions = read('reconciliation-questions.tsv', 'pregunta_id')
    rows = read('findings-reconciliation.tsv', 'id')
    plans = read('reconciliation-verification-plan.tsv', 'id')
    links = read('reconciliation-relationships.tsv', 'id')
    report = (DOSSIER / 'PB01-C-reconciliation.md').read_text(encoding='utf-8-sig')
    plan_report = (DOSSIER / 'reconciliation-verification-plan.md').read_text(encoding='utf-8-sig')
    verify_rows(rows, historic, earlier, questions, authorities, trees, plans, links, report)
    verify_links_and_checks(rows, earlier, links, plans, plan_report)
    verify_matrix(rows, report)
    verify_portability()
    print('PASS: A/B and RC5 preserved, pinned current/release and historical artifact references verified')
    print('PASS: 109 reconciliations, 7 confirmed records in 6 incidents, 255 relationships, 0 duplicates')
    print('PASS: 15 unexecuted empirical proposals, 37 linked IDs, scientific decisions and documentary scope')


if __name__ == '__main__':
    main()
