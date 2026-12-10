"""Verify PB01.B's documentary classification and the bounded RC5 supplement."""

import argparse
import csv
import json
import re
import stat
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import check_post_book_01_recovery as recovery


ACCEPTED_A = 'f70e674dda3cc37782848ce028fa4d35d5b8823e'
SUPPLEMENT = 'fea4bb33e1ab176caa9fe47e05c2fc7b35155f22'
MANIFEST_SHA = '4da7bc05570fa176675a468c3aeec56788c85c6a02139e5454c9884511988cd4'
LIVE_REPORT = '885eaf5a536dea21cf904ab9f114e864c4d0a36a'
LIVE_DIGEST = 'ee5de5e8c4bc94a0246720b88e0651897ed2d402586aac4336cb0ebeeb7090e7'
RECOVERY = recovery.RECOVERY
ROADMAP = recovery.ROADMAP
require = recovery.require
git = recovery.git

SUPPLEMENT_NAMES = ('RC5-supplement.md', 'rc5-source-supplement.tsv',
                    'rc5-evidence-supplement.tsv', 'rc5-gap-supplement.tsv')
CLASSIFICATION_NAMES = ('PB01-B-classification.md', 'classification-schema.md',
                        'findings-classification.tsv', 'classification-matrix.tsv',
                        'reconciliation-questions.tsv')
B_HELPER = 'tools/agent/check_post_book_01_classification.py'
A_HELPER = 'tools/agent/check_post_book_01_recovery.py'
BASE_COUNTS = {
    'defecto histórico': 7, 'fallo de prueba': 10, 'limitación': 22, 'brecha': 20,
    'compromiso diferido': 13, 'mejora': 9, 'observación': 8, 'entorno': 2,
    'propuesta': 2, 'resuelto': 14, 'retirado': 2,
}
PRESERVED = {
    **dict.fromkeys(('id', 'original', 'titulo', 'campana', 'area', 'revision', 'artefacto', 'fuentes',
                     'clasificacion_original', 'disposicion_original', 'ultimo_estado_historico',
                     'estado_implementacion_actual'), None),
    'recuento_A': 'recuento', 'evidencias_A': 'evidencias', 'relaciones_historicas': 'relaciones',
    'limite_evidencia_A': 'brecha', 'aplicabilidad': 'condiciones', 'pregunta_abierta_A': 'pregunta',
}
AXES = ('observacion', 'expectativa', 'infraccion', 'causalidad', 'disponibilidad', 'alcance_evidencia')
DIMENSIONS = ('naturaleza', 'secundarias', 'area', 'manifestacion', 'capa_causal', 'contexto',
              *AXES, 'elegibilidad', 'autoridad_compromiso', 'recuento_A')
MULTIPLE = {'secundarias', 'contexto'}
EXTRA_FIELDS = {
    *AXES, 'naturaleza', 'secundarias', 'manifestacion', 'capa_causal', 'capas_relacionadas',
    'contexto', 'contrato', 'evidencias_RC5', 'modalidades', 'precision_modal', 'fuentes_RC5',
    'nota_RC5', 'consecuencia_observada', 'consecuencia_potencial', 'relaciones_B', 'elegibilidad',
    'autoridad_compromiso', 'pregunta_PB01_C', 'fundamento',
}
REPORT_TABLES = {
    'Naturaleza primaria': 'naturaleza', 'Área de software': 'area',
    'Capa de manifestación': 'manifestacion', 'Elegibilidad provisional': 'elegibilidad',
}


def read(name, key):
    return recovery.load_table(name, key)


def split(value):
    return [] if value == 'NONE' else value.split(',')


def section(document, heading, level):
    prefix = '#' * level
    pattern = rf'^{prefix} {re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)'
    match = re.search(pattern, document, re.MULTILINE | re.DOTALL)
    require(match is not None, f'Missing section: {heading}')
    return match.group(1)


def verify_scope(root):
    def changes(base):
        names = git(root, 'diff', '--name-only', base).decode().splitlines()
        names += git(root, 'ls-files', '--others', '--exclude-standard').decode().splitlines()
        return set(names)

    supplement_paths = {(RECOVERY / name).as_posix() for name in SUPPLEMENT_NAMES}
    b_paths = {(RECOVERY / name).as_posix() for name in CLASSIFICATION_NAMES}
    b_paths |= {B_HELPER, ROADMAP.as_posix()}
    require(changes(ACCEPTED_A) == b_paths | supplement_paths, 'Paths differ from the PB01.B scope')
    require(changes(SUPPLEMENT) == b_paths, 'Supplement or historical recovery was rewritten')
    require(git(root, 'rev-parse', f'{SUPPLEMENT}^').decode().strip() == ACCEPTED_A,
            'Supplement does not directly follow accepted A')
    git(root, 'merge-base', '--is-ancestor', SUPPLEMENT, 'HEAD')
    require(git(root, 'rev-parse', f'{ACCEPTED_A}^').decode().strip() == recovery.BASE,
            'Accepted A ancestry differs from the published starting point')
    for path in [A_HELPER, *((RECOVERY / name).as_posix() for name in recovery.REPORTS + recovery.REGISTERS)]:
        original = git(root, 'show', f'{ACCEPTED_A}:{path}')
        require(Path(path).read_bytes().replace(b'\r\n', b'\n') == original,
                f'Accepted A file differs on disk: {path}')
    roadmap = ROADMAP.read_text(encoding='utf-8-sig')
    previous = git(root, 'show', f'{ACCEPTED_A}:{ROADMAP.as_posix()}').decode()
    start = '## POST-BOOK-01'
    end = '## Current LLM planning authority'
    for marker in (start, end):
        require(roadmap.count(marker) == previous.count(marker) == 1, f'Roadmap anchor: {marker}')
    require(roadmap.split(start)[0] == previous.split(start)[0] and
            roadmap.split(end)[1] == previous.split(end)[1], 'A different roadmap section changed')
    for name in recovery.REPORTS + recovery.REGISTERS + CLASSIFICATION_NAMES + SUPPLEMENT_NAMES:
        require(f'validation/post_book_01/{name}' in roadmap, f'Roadmap link missing: {name}')
    require('PB01.C | Reconcile findings' in roadmap and 'PB01.C is **NOT STARTED**' in roadmap,
            'PB01.C pre-authorization state missing')
    phase = section(roadmap, 'PB01.C — Proposed phase prompt', 3)
    require('```text\nROADMAP_EXECUTION_MODE = stop_after_each_phase\nMAX_PHASES_PER_RUN = 1' in phase,
            'PB01.C proposed invocation missing the exact mode/cap')
    git(root, 'diff', '--check', ACCEPTED_A)


def regular(path, directory=False):
    metadata = path.lstat()
    require(not getattr(metadata, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f'Reparse point in RC5 location: {path.name}')
    predicate = stat.S_ISDIR if directory else stat.S_ISREG
    require(predicate(metadata.st_mode), f'Unexpected RC5 file type: {path.name}')
    return metadata


def verify_rc5(root, known_sources, findings, receipts, extra_sources):
    regular(root, directory=True)
    manifest_path = root / 'archive-manifest.json'
    require(regular(manifest_path).st_size == 50389 and recovery.sha(manifest_path) == MANIFEST_SHA,
            'RC5 manifest identity')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8-sig'))
    require(manifest['receipt_digest'] == LIVE_DIGEST and manifest['live_report_commit'] == LIVE_REPORT,
            'Recorded live receipt identity differs')
    items = manifest['files']
    inventory = {row['path']: row for row in items}
    require(len(items) == len({path.casefold() for path in inventory}) == 230 and
            sum(row['bytes'] for row in items) == 4028201692, 'RC5 inventory dimensions')
    verified_dirs = {root}
    for slug, member in inventory.items():
        parts = slug.split('/')
        require(all(part and part not in {'.', '..'} and not re.search(r'[\\:<>|?*"]', part)
                    for part in parts), f'Invalid RC5 relative locator: {slug}')
        target = root
        for directory in parts[:-1]:
            target /= directory
            if target not in verified_dirs:
                regular(target, directory=True)
                verified_dirs.add(target)
        require(regular(target / parts[-1]).st_size == member['bytes'], f'RC5 size differs: {slug}')
    require(len(extra_sources) == 6 and all(item['base_fuente'] in known_sources for item in extra_sources.values()),
            'RC5 source register links')
    require(extra_sources['RC5-SROOT']['identidad'] == f'sha256:{MANIFEST_SHA}', 'RC5-SROOT digest')
    require(len({row['ruta_interna'] for row in receipts.values()}) == len(receipts) == 29,
            'Expected 29 distinct RC5 selected receipts')
    total = 0
    sensitive_name = re.compile(r'(?i)(^|/)(auth\.json|credentials?[^/]*|secrets?[^/]*|[^/]*\.(pfx|pem|key))(/|$)')
    for key, receipt in receipts.items():
        slug = receipt['ruta_interna']
        require(slug in inventory and not sensitive_name.search(slug) and
                receipt['fuente'] in extra_sources and set(split(receipt['hallazgos'])) <= findings.keys(),
                f'RC5 scope or references: {key}')
        member = inventory[slug]
        size = int(receipt['bytes'])
        require(size == member['bytes'] < 1_000_000 and receipt['sha256'] == member['sha256'] and
                recovery.sha(root.joinpath(*slug.split('/'))) == member['sha256'], f'RC5 proof differs: {key}')
        total += size
    require(total == 123876, 'RC5 selected byte count differs')
    missing = {'10-external-real.log', 'om-depth-probe.json', '11b-monitor-retention-isolated.log'}
    b1_path = re.compile(r'(?i)(?:^|/)(?:b1(?:[-._/]|$)|[^/]*source[-_]integrity)')
    require(not missing.intersection(slug.rsplit('/', 1)[-1] for slug in inventory) and
            not any(b1_path.search(slug) for slug in inventory),
            'RC5 gap inventory differs')
    gaps = read('rc5-gap-supplement.tsv', 'alcance')
    require(len(gaps) == 6 and all(set(split(row['evidencia_nueva'])) <= receipts.keys() | extra_sources.keys()
                                   for row in gaps.values()), 'Invalid RC5 gap references')
    print(f'RC5 manifest and 230 type/size checks verified; SHA-256 verified for 29 receipts ({total} bytes)')


def verify_rows(rows, findings, evidence, receipts, questions, schema):
    require(rows.keys() == findings.keys() == {f'PB01-F{i:04}' for i in range(1, 110)},
            'Classification must cover all 109 original IDs, with zero additions')
    require(len(questions) == 109, 'Each finding requires a proposed PB01.C question')
    vocabulary = {field: set(re.findall(r'^\| ([A-Z0-9_ ]+) \| ',
                                        section(schema, field, 3), re.MULTILINE))
                  for field in ('naturaleza', 'manifestacion', 'contexto', *AXES, 'elegibilidad',
                                'autoridad_compromiso', 'relaciones_B')}
    for identifier, original in findings.items():
        row = rows[identifier]
        require(row.keys() == PRESERVED.keys() | EXTRA_FIELDS, f'Classification fields: {identifier}')
        for key, old_key in PRESERVED.items():
            require(row[key] == original[old_key or key], f'Historical field changed: {identifier} {key}')
        for key in ('naturaleza', 'manifestacion', *AXES, 'elegibilidad', 'autoridad_compromiso'):
            require(row[key] in vocabulary[key], f'Invalid {key}: {identifier}')
        layers = vocabulary['manifestacion']
        require(row['capa_causal'] in layers | {'UNDETERMINED', 'NOT APPLICABLE'}, f'Invalid cause layer: {identifier}')
        for key, allowed in [('secundarias', vocabulary['naturaleza'] - {row['naturaleza']}),
                             ('capas_relacionadas', layers - {row['manifestacion'], 'UNKNOWN'}),
                             ('contexto', vocabulary['contexto'])]:
            values = split(row[key])
            require(len(set(values)) == len(values) and set(values) <= allowed, f'Invalid {key}: {identifier}')
        require(row['contexto'] != 'NONE', f'Missing context: {identifier}')
        require((row['causalidad'] == 'NOT APPLICABLE') == (row['capa_causal'] == 'NOT APPLICABLE') and
                (row['causalidad'] != 'MECANISMO_HISTORICO_DELIMITADO' or
                 row['capa_causal'] in layers - {'UNKNOWN'}), f'Unjustified layer status: {identifier}')
        require(row['infraccion'] != 'ESTABLECIDA' or row['expectativa'] == 'ESTABLECIDA',
                f'Violation without established expectation: {identifier}')
        require(row['consecuencia_observada'] != row['consecuencia_potencial'],
                f'Observed/hypothetical effects must stay separate: {identifier}')
        original_receipts = split(original['evidencias'])
        selected = {ref for ref, proof in receipts.items() if identifier in split(proof['hallazgos'])}
        require(set(split(row['evidencias_RC5'])) == selected, f'Supplement backlinks: {identifier}')
        extra_sources = {'RC5-SROOT', *(receipts[ref]['fuente'] for ref in selected)} if selected else set()
        require(set(split(row['fuentes_RC5'])) == extra_sources, f'Supplement sources: {identifier}')
        require(row['disponibilidad'] != 'COMPLEMENTO_RC5_SELECTIVO' or selected, f'RC5 proof absent: {identifier}')
        expected_modes = {f"{ref}={evidence[ref]['clase']}" for ref in original_receipts}
        expected_modes |= {f"{ref}={receipts[ref]['modalidad']}" for ref in selected}
        require(set(row['modalidades'].split('; ')) == expected_modes, f'Evidence modalities: {identifier}')
        typed_links = [] if row['relaciones_B'] == 'NONE' else row['relaciones_B'].split('; ')
        links = set()
        for relation in typed_links:
            match = re.fullmatch(r'(PB01-F\d{4}) \[([A-Z_]+)\]', relation)
            require(match and match[1] in findings and match[1] != identifier and match[2] in vocabulary['relaciones_B'],
                    f'Invalid relationship: {identifier} {relation}')
            links.add(match[1])
        require(set(re.findall(r'PB01-F\d{4}', original['relaciones'])) <= links,
                f'Historical counterpart missing: {identifier}')
        qid = f'PB01-CQ{identifier[-4:]}'
        require(row['pregunta_PB01_C'] == qid and qid in questions, f'Missing question: {identifier}')
        question = questions[qid]
        for key, expected in {
            'hallazgo': identifier, 'fuentes_fijadas': original['fuentes'], 'revision_historica': original['revision'],
            'medio_historico': original['artefacto'], 'contrato': row['contrato'],
            'procedimiento_historico': original['procedimiento'], 'evidencias_A': original['evidencias'],
            'fuentes_RC5': row['fuentes_RC5'], 'evidencias_RC5': row['evidencias_RC5'],
            'pregunta_de_A': original['pregunta'], 'brecha_de_A': original['brecha'],
            'limite_suplemento': row['nota_RC5'], 'autorizacion': 'PROPUESTA DOCUMENTAL PARA PB01.C',
        }.items():
            require(question[key] == expected, f'Reconciliation provenance: {qid} {key}')
        require(question.get('criterio_propuesto') and question.get('oraculo_o_control'), f'Question/oracle: {qid}')
        dispositions = {'resuelto': 'RESUELTO', 'retirado': 'RETIRADO'}
        if original['recuento'] in dispositions:
            require(row['naturaleza'] == dispositions[original['recuento']] and row['elegibilidad'] == 'REFERENCIA',
                    f'Historical closure/withdrawal changed: {identifier}')
        if row['naturaleza'] == 'DIFERIDO':
            require(row['autoridad_compromiso'] != 'NOT APPLICABLE' and
                    (row['autoridad_compromiso'] != 'PREVISION_EN_DISENO' or row['elegibilidad'] == 'RECONCILIAR'),
                    f'Deferred planning authority: {identifier}')
        require(row['estado_implementacion_actual'] == recovery.CURRENT, f'Current status: {identifier}')


def verify_mandatory(rows):
    cases = {
        1: ('DEFECTO_NUMERICO', '120,24 h', '49,102317650854914', '48,95033615'),
        2: ('DEFECTO_DIMENSIONAL', '6 min', '0,1 h', '3600 mg'),
        3: ('DEFECTO_EVENTOS', '24 h', '3900', '4290', 'PRUEBAS_INDEPENDIENTES'),
        4: ('DEFECTO_EVENTOS', '120 h', '368,41910524429346', 'PRUEBAS_INDEPENDIENTES'),
        5: ('DEFECTO_API', 'TypeError', 'SweepPlan', 'seis casos'),
        6: ('DEFECTO_CIENTIFICO', '4,72635471818652', '5,030405031312609', 'AUMC'),
        7: ('DEFECTO_TUTORIAL', 'UnknownOverrideKeysError', '22 celdas', '18 casos'),
        23: ('EMPAQUETADO', 'D1R', 'D2', 'openpyxl', 'om_env'),
        24: ('MEJORA', '501', 'table_formats.dataset', 'written_paths'),
        25: ('MEJORA', 'D-FIX-01', 'resultado válido'),
        26: ('MEJORA', '500', '99', '501'),
        51: ('BRECHA_CALIFICACION', 'RC5-E27', 'Undo deshabilitado', 'modelo efectivo'),
        58: ('RESTRICCION_ACEPTADA', 'NotSigned'),
        87: ('CUSTODIA', 'RC5-SROOT', '230', '29'),
        96: ('RESUELTO', 'D-FIX-01', '5→5'),
    }
    for number, (nature, *terms) in cases.items():
        row = rows[f'PB01-F{number:04}']
        require(row['naturaleza'] == nature and all(term.casefold() in ' '.join(row.values()).casefold()
                                                    for term in terms), f'Mandatory finding: {number}')
    qt = [row for row in rows.values() if row['naturaleza'] == 'FALLO_PRUEBA']
    require({row['id'] for row in qt} == {f'PB01-F{i:04}' for i in range(31, 41)} and
            all(row['expectativa'] == 'ASERCION_HISTORICA' and row['observacion'] == 'ESTABLECIDA' and
                row['infraccion'] == row['causalidad'] == 'UNDETERMINED' and row['contexto'] == 'OFFSCREEN' for row in qt),
            'Qt classifications are separate, scoped and causally unresolved')
    for number in range(38, 41):
        observed = rows[f'PB01-F{number:04}']['consecuencia_observada'].casefold()
        require(all(term in observed for term in ('altura', '183', '195')), 'Each Qt attachment height is required')
    require(rows['PB01-F0003']['causalidad'] == rows['PB01-F0004']['causalidad'] == 'INDICIO_LOCALIZADO',
            'R208 must preserve local evidence and unresolved mechanism')


def verify_matrix(rows, report):
    with (RECOVERY / 'classification-matrix.tsv').open(encoding='utf-8-sig', newline='') as stream:
        matrix = {}
        for row in csv.DictReader(stream, delimiter='\t'):
            key = row['dimension'], row['categoria']
            require(key not in matrix and row['denominador'] == str(len(rows)), f'Matrix key: {key}')
            require(row['regla'] == ('SOLAPADA' if key[0] in MULTIPLE else 'EXCLUSIVA'), f'Matrix rule: {key}')
            matrix[key] = int(row['cantidad'])
    counts = Counter()
    for dim in DIMENSIONS:
        for row in rows.values():
            categories = split(row[dim]) if dim in MULTIPLE else [row[dim]]
            counts.update((dim, category) for category in categories)
    require(dict(counts) == matrix, 'Matrix must count each classification axis independently')
    for title, dim in REPORT_TABLES.items():
        subsection = section(report, title, 3)
        table = {category: int(value) for category, value in
                 re.findall(r'^\| (.+?) \| (\d+) \|$', subsection, re.MULTILINE)}
        expected = {category: value for (dimension, category), value in counts.items() if dimension == dim}
        require(table.pop('Total', 0) == len(rows) and table == expected, f'Report matrix mismatch: {title}')
    require('109 de 109' in report and '0** hallazgos' in report and recovery.CURRENT in report,
            'Report totals, supplement and current status')
    require(f'**{sum(count for (dim, _), count in counts.items() if dim == "secundarias")} asignaciones secundarias**'
            in report, 'Overlapping secondary count differs')


def verify_portability():
    secret = re.compile(
        r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-proj-|AKIA)[a-zA-Z0-9_-]{16,}'
    )
    for name in CLASSIFICATION_NAMES + SUPPLEMENT_NAMES:
        path = RECOVERY / name
        document = path.read_text(encoding='utf-8-sig')
        require(not secret.search(document) and '\u200b' not in document and '\x00' not in document,
                f'Unexpected sensitive material or encoding: {name}')
        if path.suffix == '.md':
            for target in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^\s)]+)\)', document):
                link = urlsplit(target)
                if not link.scheme and link.path:
                    require((RECOVERY / link.path).is_file(), f'Broken local link: {name} {target}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for directory in ('book', 'cybsim', 'evidence', 'rc5'):
        parser.add_argument(f'--{directory}-root', required=True, type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    book = args.book_root.resolve(strict=True)
    cybsim = args.cybsim_root.resolve(strict=True)
    evidence_root = args.evidence_root.resolve(strict=True)
    verify_scope(root)
    recovery.verify_archive(book)
    recovery.verify_book_release(book)
    findings, sources, evidence = (read(name, 'id') for name in recovery.REGISTERS[:3])
    coverage = read(recovery.REGISTERS[3], 'area')
    source_roots = {'PyxCybSim': root, 'simulation_books': book, 'CybSim': cybsim, 'Evidencia local': evidence_root}
    require(git(cybsim, 'rev-parse', 'HEAD').decode().strip() == recovery.CYBSIM, 'CybSim reference')
    require(recovery.verify_findings(findings, sources, evidence) == BASE_COUNTS, 'Accepted counting categories')
    recovery.verify_sources(sources, source_roots, findings)
    recovery.verify_evidence(evidence, sources, source_roots, findings)
    recovery.verify_coverage(coverage, findings, sources)
    require(Counter(row['cobertura'] for row in coverage.values()) ==
            {'COMPLETE FOR IDENTIFIED SOURCE CORPUS': 10, 'PARTIAL — SPECIFIC SOURCES PENDING': 6}, 'A coverage')
    recovery.verify_portable_provenance(evidence_root)
    receipts = read('rc5-evidence-supplement.tsv', 'id')
    verify_rc5(args.rc5_root.absolute(), sources, findings, receipts, read('rc5-source-supplement.tsv', 'id'))
    rows = read('findings-classification.tsv', 'id')
    questions = read('reconciliation-questions.tsv', 'pregunta_id')
    schema = (RECOVERY / 'classification-schema.md').read_text(encoding='utf-8-sig')
    verify_rows(rows, findings, evidence, receipts, questions, schema)
    verify_mandatory(rows)
    verify_matrix(rows, (RECOVERY / 'PB01-B-classification.md').read_text(encoding='utf-8-sig'))
    verify_portability()
    print('PASS: 109 preserved IDs, 109 classifications and PB01.C questions, zero additions')
    print('PASS: mandatory science, Qt and distribution cases; matrix, closure, links and scope')


if __name__ == '__main__':
    main()
