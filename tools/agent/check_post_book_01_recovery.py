"""Check the documentary PB01.A records without importing PyxCybSim."""

import argparse
import csv
import json
import re
import subprocess
from collections import Counter
from hashlib import file_digest, sha256
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import ZipFile


BOOK = '1ca06821c06279d54e9c2f0ae6a8f438dffe11b3'
BASE = 'ff2e6ba57e118aa88569413b5c2e9f0a0cc85673'
RELEASE = 'ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe'
CYBSIM = '9b579ecaf7c901230f01ef1292d2bc37c36c9628'
ARCHIVE_HASH = 'b417608db5b130672fd6087f704d291146f36b5c5e6f763d66971514dd11dc4f'
ARCHIVE = 'book_phase11_software_evidence.zip'
PHASE_11 = 'pyxcybsim/editorial/phase11'
RECOVERY = Path('doc/validation/post_book_01')
CURRENT = 'CURRENT IMPLEMENTATION STATUS — NOT YET RECONCILED'
REQUIRED_FINDING_FIELDS = set('''id original titulo campana area fuentes revision artefacto
observado esperado consecuencia clasificacion_original disposicion_original
ultimo_estado_historico procedimiento evidencias alternativa condiciones relaciones
brecha pregunta recuento estado_implementacion_actual'''.split())
REQUIRED_BOOK_IDS = {
    'R05', 'R40', 'R170', 'R171', 'R173', 'R197', 'R202', 'R208',
    *(f'R{number}' for number in range(219, 226)), 'R236', 'R249',
    'R262', 'R268', 'R275', 'R278', 'R289', 'R299', 'R303', 'R306',
}
REPORTS = ('PB01-A-recovery.md', 'phase11-details.md', 'recovery-gaps.md')
REGISTERS = ('findings-recovery.tsv', 'source-register.tsv', 'evidence-register.tsv', 'coverage-matrix.tsv')
ROADMAP = Path('doc/pyxcybsim_next_product_stage_roadmap.md')


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(root, *arguments):
    return subprocess.check_output(['git', '-C', str(root), *arguments], timeout=30)


def verify_archive(book_root):
    published = Path('doc/validation')
    packed = published / ARCHIVE
    manifest = json.loads(packed.with_suffix('.json').read_text(encoding='utf-8-sig'))
    archive_bytes = packed.read_bytes()
    require(manifest['archive'] == ARCHIVE, 'Wrong archive in manifest')
    require(len(archive_bytes) == manifest['bytes'] == 1087105, 'Archive size mismatch')
    require(sha256(archive_bytes).hexdigest() == manifest['sha256'] == ARCHIVE_HASH,
            'Archive SHA-256 mismatch')
    require(git(book_root, 'rev-parse', 'HEAD').decode().strip() == BOOK,
            'Physical book checkout is on a different revision')
    book_documents = []
    with ZipFile(packed) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) == len(manifest['files']) == 50,
                'Archive member count or uniqueness mismatch')
        require(set(names) == set(manifest['files']), 'Archive and manifest name mismatch')
        require(archive.testzip() is None, 'Archive member CRC failure')
        for name, metadata in manifest['files'].items():
            member = PurePosixPath(name)
            require(not member.is_absolute() and '..' not in member.parts, name)
            data = archive.read(name)
            require(len(data) == archive.getinfo(name).file_size == metadata['bytes'], name)
            require(sha256(data).hexdigest() == metadata['sha256'], name)
            if member.parts[0] == 'libro':
                path = f'{PHASE_11}/{member.name}'
                blob = git(book_root, 'show', f'{BOOK}:{path}')
                physical = (book_root / path).read_bytes()
                require(blob == data, f'Book Git blob differs from archive: {path}')
                require(physical == blob or physical.replace(b'\r\n', b'\n') == blob,
                        f'Physical book file differs from Git: {path}')
                book_documents.append(path)
    require(len(book_documents) == 24, 'Expected 24 matched book documents')
    print(f'{ARCHIVE}: 50 names, sizes, CRCs and SHA-256 verified')
    for path in book_documents:
        print(f'{BOOK}:{path}')
    print('24 published book files matched to the physical checkout and archive')
    return manifest['files']


def verify_book_release(book_root):
    manifest_path = 'pyxcybsim/editorial/phase12/manifiesto-release.json'
    manifest = json.loads((book_root / manifest_path).read_text(encoding='utf-8-sig'))
    for language, pdf in manifest['approved_editions'].items():
        relative = f'pyxcybsim/{pdf["path"]}'
        physical = book_root / relative
        blob = git(book_root, 'rev-parse', f'{BOOK}:{relative}').decode().strip()
        require(blob == pdf['blob'], f'Book PDF Git blob differs: {language}')
        require(physical.stat().st_size == pdf['bytes'] and sha(physical) == pdf['sha256'],
                f'Book PDF physical identity differs: {language}')
    print('Both approved book PDFs matched their published Git blobs, lengths and SHA-256')


def load_table(filename, key):
    with (RECOVERY / filename).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        require(reader.fieldnames and key in reader.fieldnames, f'Invalid header: {filename}')
        rows = {}
        for line, row in enumerate(reader, 2):
            require(None not in row and all(value and value.strip() for value in row.values()),
                    f'Incomplete row: {filename}:{line}')
            identifier = row[key]
            require(identifier not in rows, f'Duplicate ID: {filename}:{line} {identifier}')
            rows[identifier] = row
        require(rows, f'Empty register: {filename}')
        return rows


def keys(text):
    return set(text.split(','))


def verify_findings(findings, sources, evidence):
    original_r_ids = set()
    qt_cases = set()
    for identifier, row in findings.items():
        require(re.fullmatch(r'PB01-F\d{4}', identifier), identifier)
        require(REQUIRED_FINDING_FIELDS <= row.keys(), f'Finding fields: {identifier}')
        require(row['estado_implementacion_actual'] == CURRENT, f'Current status: {identifier}')
        references = set(re.findall(r'([A-Za-z0-9_-]+)#', row['fuentes']))
        require(references and references <= sources.keys(), f'Finding source: {identifier}')
        evidence_keys = keys(row['evidencias'])
        require(evidence_keys <= evidence.keys(), f'Finding evidence: {identifier}')
        references |= {evidence[item]['fuente'] for item in evidence_keys}
        for source in references:
            require(identifier in keys(sources[source]['hallazgos']), f'Source backlink: {identifier}, {source}')
        for ref in evidence_keys:
            require(identifier in keys(evidence[ref]['hallazgos']), f'Evidence backlink: {identifier}, {ref}')
        related = set(re.findall(r'PB01-F\d{4}', row['relaciones']))
        require(related <= findings.keys() and identifier not in related, f'Relationship: {identifier}')
        original_r_ids.update(re.findall(r'\bR\d+\b', row['original']))
        if row['recuento'] == 'fallo de prueba':
            qt_cases.add(row['original'])
    require(REQUIRED_BOOK_IDS <= original_r_ids, f'Missing book IDs: {REQUIRED_BOOK_IDS - original_r_ids}')
    with ZipFile(RECOVERY.parent / ARCHIVE) as archive:
        raw_log = next(name for name in archive.namelist() if name.startswith('registros/fallos-qt/'))
        log_lines = archive.read(raw_log).decode('utf-8').splitlines()
    original_qt_cases = {line.split()[1] for line in log_lines if line.startswith('FAILED tests/gui/')}
    require(len(original_qt_cases) == 10 and qt_cases == original_qt_cases, 'Qt node mismatch')
    return Counter(finding['recuento'] for finding in findings.values())


def verify_sources(sources, roots, findings):
    trees = {}
    for identifier, row in sources.items():
        require(row['hallazgos'].startswith('NOT APPLICABLE') or keys(row['hallazgos']) <= findings.keys(),
                f'Source register has unknown findings: {identifier}')
        authority = row['autoridad']
        if authority not in {'PyxCybSim', 'simulation_books', 'CybSim'}:
            continue
        revision = row['revision']
        path = row['ruta']
        repo = roots[authority]
        link = urlsplit(row['referencia_fijada'])
        target = f'commit/{revision}' if path == 'NA' else f'blob/{revision}/{path}'
        require(link.netloc == 'github.com' and link.path == f'/mpradovelasco/{authority}/{target}',
                f'Unpinned source link: {identifier}')
        if path == 'NA':
            require(git(repo, 'cat-file', '-t', revision).strip() == b'commit', identifier)
            if authority == 'PyxCybSim':
                git(repo, 'merge-base', '--is-ancestor', revision, RELEASE)
            if authority == 'CybSim':
                git(repo, 'merge-base', '--is-ancestor', revision, CYBSIM)
            continue
        index_key = authority, revision
        if index_key not in trees:
            entries = git(repo, 'ls-tree', '-r', '-z', '--full-tree', '--name-only', revision).decode('utf-8')
            trees[index_key] = set(entries.split('\0'))
        require(path in trees[index_key] and (repo / path).is_file(), f'Missing pinned source: {identifier}')


def verify_evidence(evidence, sources, roots, findings):
    checked = 0
    for identifier, row in evidence.items():
        source = sources[row['fuente']]
        associated = {key for key, finding in findings.items() if identifier in keys(finding['evidencias'])}
        if associated:
            require(associated == keys(row['hallazgos']), f'Evidence reverse links: {identifier}')
        else:
            require(row['hallazgos'].startswith('NOT APPLICABLE'), f'Orphaned evidence ID: {identifier}')
        members = re.findall(r'zip:([^;]+)', row['localizador'])
        if not members:
            continue
        path = roots.get(source['autoridad'], roots['Evidencia local']) / source['ruta']
        with ZipFile(path) as archive:
            for name in members:
                data = archive.read(name)
                identity = f'{name} {len(data)} B sha256={sha256(data).hexdigest()}'
                require(identity in row['identidad_evidencia'].split(' | '), f'Evidence identity: {identifier}/{name}')
                checked += 1
    print(f'{checked} ZIP evidence locators and member SHA-256 verified')


def verify_portable_provenance(root):
    local = root / 'notes/agent-runs/2026-12-02/post-1.3-disk-cleanup'
    archive_path = local / 'candidate-provenance.zip'
    require(sha(archive_path) == '487e096bfe1818552a452c38cdfd164d197f402fff035463ba934c45d7afdb01',
            'RC5 provenance archive SHA-256 mismatch')
    with ZipFile(archive_path) as archive:
        manifest = json.loads(archive.read('PyxCybSim-1.3.0-rc5/portable-manifest.json'))
        candidate = json.loads(archive.read('PyxCybSim-1.3.0-rc5/release-candidate.json'))
    official = json.loads((local / 'final-release-v1.3.0.json').read_text(encoding='utf-8-sig'))
    require(manifest['source_head'] == RELEASE and len(manifest['files']) == 18007,
            'D1 source or file count mismatch')
    for kind, asset_id in [('D1', 822851669), ('D2', 822853639)]:
        recorded = next(asset for asset in official['assets'] if asset['id'] == asset_id)
        media = candidate['artifacts'][kind]
        require(recorded['size'] == media['bytes'] and recorded['digest'] == f'sha256:{media["sha256"]}',
                f'{kind} RC5 retained and published media differ')
    d1 = candidate['artifacts']['D1']
    require(manifest['sha256'] == d1['sha256'] and manifest['bytes'] == d1['bytes'], 'D1 manifest identity')
    entries = {item['path']: item for item in manifest['files']}
    package_members = [name for name in entries if re.search(r'(^|/)openpyxl([-/]|\.py)', name)]
    require(package_members and all('/typeshed/stubs/' in name for name in package_members),
            'D1 openpyxl inventory differs from the original match')
    for name in ('BUILD-PROVENANCE.json', 'python/python.exe', 'app/core/api.py',
                 'app/experiments/tutorial/Sweep_Runners.ipynb'):
        require(sha(root / 'notes/D1R' / name) == entries[name]['sha256'], f'D1R sample differs: {name}')
    print('RC5 D1/D2 publication receipts matched; D1R matched four manifest samples; openpyxl matches are stubs')
    source_asset = next(asset for asset in official['assets'] if asset['id'] == 822855496)
    retained_source = root / 'dist/pyxcybsim-1.3.0-g1' / source_asset['name']
    require(retained_source.stat().st_size == source_asset['size']
            and f'sha256:{sha(retained_source)}' == source_asset['digest'], 'Retained public SOURCE identity')
    print('Retained public SOURCE length and SHA-256 matched its publication receipt')


def verify_coverage(coverage, findings, sources):
    require(len(coverage) == 16 and {row['area'] for row in findings.values()} == coverage.keys(),
            'Coverage areas differ from inventory')
    for area, row in coverage.items():
        included = {identifier for identifier, finding in findings.items() if finding['area'] == area}
        expected_evidence = {ref for identifier in included for ref in keys(findings[identifier]['evidencias'])}
        require(included == keys(row['hallazgos']) and int(row['cantidad']) == len(included),
                f'Coverage findings count: {area}')
        require(keys(row['evidencias']) == expected_evidence, f'Coverage evidence links: {area}')
        require(keys(row['roadmaps_y_calificaciones']) <= sources.keys(), f'Coverage sources: {area}')


def verify_summary_and_scope(counts, sources, evidence, coverage):
    summary = (RECOVERY / REPORTS[0]).read_text(encoding='utf-8-sig')
    for heading, count in (dict(counts) | {'Total': sum(counts.values())}).items():
        require(re.search(rf'^\| {re.escape(heading)} \| {count} \|$', summary, re.MULTILINE),
                f'Count not documented correctly: {heading}, {count}')
    require(f'{len(sources)} fuentes' in summary and f'{len(evidence)} registros de evidencia' in summary,
            'Summary provenance counts mismatch')
    table_statuses = Counter(row['cobertura'] for row in coverage.values())
    for state, count in table_statuses.items():
        require(f'{count} — {state}' in summary, f'Coverage summary mismatch: {state}')
    allowed = {ROADMAP.as_posix(), 'tools/agent/check_post_book_01_recovery.py'}
    allowed.update((RECOVERY / name).as_posix() for name in REPORTS + REGISTERS)
    changed = set(git(Path.cwd(), 'diff', '--name-only', BASE).decode('utf-8').splitlines())
    changed.update(git(Path.cwd(), 'ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines())
    require(changed == allowed, f'Unexpected or missing paths: {sorted(changed ^ allowed)}')
    old = git(Path.cwd(), 'show', f'{BASE}:{ROADMAP.as_posix()}').decode('utf-8')
    new = ROADMAP.read_text(encoding='utf-8-sig')
    next_heading = '\n## Current LLM planning authority'
    require(old[old.index(next_heading):] == new[new.index(next_heading):], 'Other roadmap sections changed')
    for filename in REPORTS + REGISTERS:
        require(f'validation/post_book_01/{filename}' in new, f'Missing roadmap link: {filename}')
    sensitive_pattern = re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-proj-)[a-zA-Z0-9_-]{20,}')
    for filename in allowed:
        if filename.endswith(('.md', '.tsv')):
            require(not sensitive_pattern.search(Path(filename).read_text(encoding='utf-8-sig')),
                    f'Possible credential material: {filename}')
    for filename in REPORTS:
        text = (RECOVERY / filename).read_text(encoding='utf-8-sig')
        for target in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^\s)]+)\)', text):
            link = urlsplit(target)
            if not link.scheme and link.path:
                require((RECOVERY / link.path).is_file(), f'Broken local link: {filename} {target}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book-root', type=Path, required=True)
    parser.add_argument('--cybsim-root', type=Path)
    parser.add_argument('--evidence-root', type=Path)
    parser.add_argument('--archive-only', action='store_true')
    args = parser.parse_args()
    book = args.book_root.resolve(strict=True)
    verify_archive(book)
    verify_book_release(book)
    if args.archive_only:
        return
    if not args.cybsim_root or not args.evidence_root:
        parser.error('--cybsim-root and --evidence-root are required for full recovery validation')
    evidence_root = args.evidence_root.resolve(strict=True)
    roots = {'PyxCybSim': Path.cwd(), 'simulation_books': book,
             'CybSim': args.cybsim_root.resolve(strict=True), 'Evidencia local': evidence_root}
    findings, sources, evidence = (load_table(filename, 'id') for filename in REGISTERS[:3])
    coverage = load_table(REGISTERS[3], 'area')
    counts = verify_findings(findings, sources, evidence)
    verify_sources(sources, roots, findings)
    verify_evidence(evidence, sources, roots, findings)
    verify_portable_provenance(evidence_root)
    verify_coverage(coverage, findings, sources)
    verify_summary_and_scope(counts, sources, evidence, coverage)
    print(f'{len(findings)} findings, {len(sources)} sources, {len(evidence)} evidence rows, {len(coverage)} areas')
    print('PASS: mandatory original identifiers, ten raw Qt nodes, coverage, summary and documentary scope')


if __name__ == '__main__':
    main()
