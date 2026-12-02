"""Fail-closed candidate gate. Private raw reports; only bound, sanitized evidence exits.

No signing claim: provenance is an unsigned CI-generated in-toto Statement.
Trust is the protected workflow/runner and independently reviewed approvals.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

from validate import version_for

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ('source-secrets', 'history-secrets', 'image-secrets', 'vulnerabilities', 'licenses', 'container')
EVIDENCE = ('sbom.syft.json', 'sbom.spdx.json', 'scan-summary.json')
PRODUCTS = tuple(json.loads((ROOT / 'packaging/inputs.json').read_text())['products'])  # 0.1.5: retired odoo-manage refused

# Diagnostic vocabulary is code-owned, never derived from scanner data, paths,
# exception text, commands or the environment. These are NOT passing gate receipts.
STAGES = frozenset((
    'unknown', 'command', 'candidate', 'candidate-preflight', 'container', 'scanner-integrity',
    'source-preflight', 'source-secrets', 'history-secrets', 'image-export', 'image-layers',
    'image-secrets', 'sbom-generation', 'sbom-validation', 'grype-db-update', 'grype-scan',
    'policy-configuration', 'licenses', 'grype-report', 'grype-db-validation', 'cve-policy',
    'evidence-assembly', 'bundle-verification', 'evidence-secrets', 'image-verification', 'evidence-export',
))
ERROR_CODES = frozenset((
    'precondition', 'invalid-command', 'unexpected-error', 'tool-exit', 'tool-timeout',
    'tool-unavailable', 'tool-error', 'tool-stderr', 'missing-evidence', 'invalid-json',
    'secret-findings', 'license-missing', 'license-denied', 'grype-report-invalid',
    'grype-db-invalid', 'grype-db-age', 'cve-blocked',
))
SECRET_STAGES = {label: label + '-secrets' for label in ('source', 'history', 'image', 'evidence')}


class Closed(ValueError):
    def __init__(self, message, *, stage='unknown', code='precondition'):
        super().__init__(message)
        self.stage = stage
        self.code = code


@contextmanager
def stage(name):
    """Keep the innermost failure boundary without changing a gate decision."""
    try:
        yield
    except Closed as error:
        if error.stage == 'unknown':
            error.stage = name
        raise
    except Exception:
        raise Closed('stage failed; raw diagnostics suppressed', stage=name, code='unexpected-error') from None


def failure_diagnostic(error):
    # Recheck even Closed attributes at the output boundary. Never stringify an
    # exception (including its cause/context), scanner report, argv or environment.
    name = error.stage if isinstance(error, Closed) else None
    code = error.code if isinstance(error, Closed) else None
    return {'schema': 1, 'status': 'closed',
            'stage': name if type(name) is str and name in STAGES else 'unknown',
            'code': code if type(code) is str and code in ERROR_CODES else 'unexpected-error'}


def require(condition, *, code='precondition'):
    if not condition:
        raise Closed('supply-chain precondition failed', code=code)


def read_json(path):
    try:
        return json.loads(path.read_text())
    except OSError:
        raise Closed('missing or malformed evidence', code='missing-evidence') from None
    except ValueError:
        raise Closed('missing or malformed evidence', code='invalid-json') from None


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pins():
    return read_json(ROOT / 'packaging/scanner-pins.json')


def policy_hash():
    return sha(ROOT / 'packaging/supply-chain-policy.json')


def run(command, *, cwd=ROOT, env=None, reject_stderr=False):
    # Never print raw scanner output/exceptions: even stderr can contain secrets.
    try:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, check=True, timeout=900)
        if reject_stderr:
            require(not result.stderr, code='tool-stderr')
        return result.stdout
    except subprocess.TimeoutExpired:
        raise Closed('tool failed; raw diagnostics suppressed', code='tool-timeout') from None
    except subprocess.CalledProcessError:
        raise Closed('tool failed; raw diagnostics suppressed', code='tool-exit') from None
    except OSError:
        raise Closed('tool failed; raw diagnostics suppressed', code='tool-unavailable') from None
    except subprocess.SubprocessError:
        raise Closed('tool failed; raw diagnostics suppressed', code='tool-error') from None


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


@stage('grype-db-validation')
def grype_db(report):
    # Normalise the DB descriptor: grype <=0.89 reports db.{schemaVersion,checksum,built};
    # grype 0.120 reports db.status.{schemaVersion 'v6.x', built, valid, from=...?checksum=sha256:...}.
    db = report.get('descriptor', {}).get('db', {})
    if isinstance(db.get('status'), dict):
        status = db['status']
        require(status.get('valid') is True and not status.get('error'), code='grype-db-invalid')
        match = re.search(r'[?&]checksum=sha256(?::|%3A)([0-9a-f]{64})(?:&|$)', str(status.get('from', '')))
        return {'schemaVersion': str(status.get('schemaVersion', '')).removeprefix('v'), 'built': status.get('built'),
                'checksum': match.group(1) if match else ''}
    require(not db.get('error'), code='grype-db-invalid')
    return {'schemaVersion': str(db.get('schemaVersion', '')), 'built': db.get('built'), 'checksum': db.get('checksum', '')}


OR_EXPRESSION = re.compile(r'\(?\s*([A-Za-z0-9.+-]+)(?:\s+OR\s+([A-Za-z0-9.+-]+))+\s*\)?')


def license_allowed(policy, package, value):
    # Default policy: exact allowed SPDX ids only; expressions are NOT split. Optional owner-approved
    # extensions, all off unless set in supply-chain-policy.json:
    #   debian_main_licenses = 'accept'          -> deb packages' Debian copyright names are recorded, not blocking
    #   or_expressions = 'accept-if-any-allowed' -> a pure 'A OR B' expression passes if one option is allowed
    allowed = policy['allowed_licenses']
    if value in allowed:
        return True
    if not isinstance(value, str) or not value:
        return False
    if policy.get('debian_main_licenses', 'deny') == 'accept' and package.get('type') == 'deb':
        return True
    if policy.get('or_expressions', 'deny') == 'accept-if-any-allowed' and OR_EXPRESSION.fullmatch(value.strip()):
        return any(token in allowed for token in re.findall(r'[A-Za-z0-9.+-]+', value) if token != 'OR')
    return False


def is_listed_fixture(fixtures, package):
    # Owner-approved exact SBOM locations that are example/test manifests, not installed packages.
    paths = [location.get('path') for location in package.get('locations') or []]
    return bool(paths) and all(path in fixtures for path in paths)


def known_package_license(policy, package):
    # Owner-approved, VERSION-PINNED map 'type:name:version' -> allowed SPDX id, for packages whose
    # shipped license text was checked but whose metadata is missing or not an SPDX id (e.g. 'BSD').
    # A version bump drops out of the map and must be re-reviewed.
    known = policy.get('known_package_licenses', {})
    key = '%s:%s:%s' % (package.get('type'), package.get('name'), package.get('version'))
    return [{'value': known[key]}] if key in known else []


def known_binary_license(policy, package):
    # Owner-approved map for binary artifacts syft cannot license (e.g. the python/node executables).
    known = policy.get('known_binary_licenses', {})
    if package.get('type') == 'binary' and package.get('name') in known:
        return [{'value': known[package['name']]}]
    return []


def enforce_policy(sbom, vulnerabilities):
    with stage('policy-configuration'):
        policy = read_json(ROOT / 'packaging/supply-chain-policy.json')
        require(policy.get('debian_main_licenses', 'deny') in ('deny', 'accept')
                and policy.get('or_expressions', 'deny') in ('deny', 'accept-if-any-allowed')
                and isinstance(policy.get('known_binary_licenses', {}), dict)
                and isinstance(policy.get('known_package_licenses', {}), dict)
                and all(re.fullmatch(r'[a-z]+:[^:\s]+:[^:\s]+', k) and v in policy['allowed_licenses']
                        for k, v in policy.get('known_package_licenses', {}).items())
                and isinstance(policy.get('non_package_fixtures', []), list)
                and all(isinstance(p, str) and p.startswith('/') and '*' not in p for p in policy.get('non_package_fixtures', []))
                and all(v in policy['allowed_licenses'] for v in policy.get('known_binary_licenses', {}).values()))
        require(policy['schema'] == 1 and policy['id'] == 'woow-conservative-v1'
                and policy['unknown_or_missing_license'] == 'deny'
                and policy['unfixed_vulnerabilities'] in ('include', 'exclude'))
    with stage('licenses'):
        require(isinstance(sbom.get('artifacts'), list) and bool(sbom['artifacts']))
        fixtures = policy.get('non_package_fixtures', [])
        for package in sbom['artifacts']:
            if is_listed_fixture(fixtures, package):
                continue
            licenses = known_package_license(policy, package) or package.get('licenses')
            if not licenses:
                licenses = known_binary_license(policy, package)
            require(isinstance(licenses, list) and bool(licenses), code='license-missing')
            for license_ in licenses:
                require(license_allowed(policy, package, license_.get('value')), code='license-denied')
    with stage('grype-report'):
        descriptor = vulnerabilities.get('descriptor', {})
        require(descriptor.get('name') == 'grype' and descriptor.get('version') == pins()['grype']['version'],
                code='grype-report-invalid')
    with stage('grype-db-validation'):
        db = grype_db(vulnerabilities)
        require(db['schemaVersion'].startswith('6.'), code='grype-db-invalid')
        require(bool(re.fullmatch(r'[0-9a-f]{64}', db.get('checksum', '').removeprefix('sha256:'))),
                code='grype-db-invalid')
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(db['built'].replace('Z', '+00:00'))).total_seconds()
        except (KeyError, ValueError, TypeError):
            raise Closed('missing database freshness', code='grype-db-age') from None
        require(0 <= age <= policy['grype_database_max_age_hours'] * 3600, code='grype-db-age')
    with stage('grype-report'):
        require(isinstance(vulnerabilities.get('matches'), list), code='grype-report-invalid')
        require(not vulnerabilities.get('ignoredMatches'), code='grype-report-invalid')
    with stage('cve-policy'):
        # 'include': every blocked-severity match fails. 'exclude' (owner decision 2026-10-05): matches whose
        # grype fix.state is exactly 'not-fixed' or 'wont-fix' are still reported in the scan evidence but do
        # not block; 'fixed', missing, 'unknown' or any other state still fails.
        for match in vulnerabilities['matches']:
            vulnerability = match.get('vulnerability', {})
            severity = vulnerability.get('severity')
            require(severity in policy['known_severities'], code='grype-report-invalid')
            if severity in policy['blocked_severities']:
                # Only an explicit upstream verdict may exempt a match; missing/unknown/other states block.
                state = vulnerability.get('fix', {}).get('state')
                require(policy['unfixed_vulnerabilities'] == 'exclude' and state in ('not-fixed', 'wont-fix'),
                        code='cve-blocked')


@stage('sbom-validation')
def validate_sbom(sbom, spdx, subject):
    require(sbom['descriptor']['name'] == 'syft' and sbom['descriptor']['version'] == pins()['syft']['version'])
    require(sbom['source']['type'] == 'image' and sbom['source']['metadata']['imageID'] == subject['image_id'])
    require(len(sbom['source']['metadata']['layers']) == len(subject['diff_ids']))
    require(sbom['descriptor']['configuration']['search']['scope'] == 'all-layers')
    kinds = {package['type'] for package in sbom['artifacts']}
    require({'deb', 'python'} <= kinds and (subject['app'] != 'n8n' or 'npm' in kinds))
    require(bool(sbom.get('files')) and sbom['descriptor']['configuration']['files']['selection'] == 'all')
    require(spdx['spdxVersion'] == 'SPDX-2.3' and spdx['SPDXID'] == 'SPDXRef-DOCUMENT' and bool(spdx['packages']))


def provenance(subject, directory):
    return {'_type': 'https://in-toto.io/Statement/v1',
            'subject': [{'name': 'local/mcp-' + subject['app'],
                         'digest': {'sha256': subject['image_id'].removeprefix('sha256:')}}],
            'predicateType': 'urn:woow:mcp:unsigned-candidate:v1',
            'predicate': {'trust': 'unsigned protected-workflow receipt; NOT SLSA certification',
                          'recipe': 'packaging/supply_chain.py candidate (source commit below)',
                          'subject': subject, 'evidence': {n: sha(directory / n) for n in EVIDENCE}}}


@stage('bundle-verification')
def verify_bundle(directory, subject):
    try:
        summary = read_json(directory / 'scan-summary.json')
        require(summary['subject'] == subject)
        require(summary['policy_sha256'] == policy_hash() and summary['tools'] == pins())
        require(summary['checks'] == dict.fromkeys(CHECKS, 'pass'))
        require(read_json(directory / 'provenance.json') == provenance(subject, directory))
        validate_sbom(read_json(directory / 'sbom.syft.json'), read_json(directory / 'sbom.spdx.json'), subject)
    except (OSError, KeyError, TypeError):
        raise Closed('incomplete evidence') from None


def verify_remote(raw_manifest, digest, pulled, subject):
    require(digest == 'sha256:' + hashlib.sha256(raw_manifest).hexdigest())
    manifest = json.loads(raw_manifest)
    require(manifest.get('schemaVersion') == 2 and 'manifests' not in manifest)
    require(manifest['config']['digest'] == subject['image_id'])
    # Docker's successful immutable anonymous pull verifies blob/config hashes
    # and uncompressed diffIDs; check its result against the tested image too.
    require(pulled['Id'] == subject['image_id'])
    require(pulled['RootFS']['Layers'] == subject['diff_ids'])
    require(len(manifest['layers']) == len(subject['diff_ids']) and bool(manifest['layers']))
    for layer in manifest['layers']:
        require(bool(re.fullmatch(r'sha256:[0-9a-f]{64}', layer['digest'])))


def fixed_image(app):
    require(app in PRODUCTS)
    return 'local/mcp-%s:%s' % (app, version_for(app))


def inspect_image(app):
    metadata = json.loads(run(['docker', 'image', 'inspect', fixed_image(app)]))[0]
    require(metadata['Architecture'] == 'amd64' and metadata['Os'] == 'linux')
    require(bool(re.fullmatch(r'sha256:[0-9a-f]{64}', metadata['Id'])))
    return metadata


@stage('image-verification')
def verify_current(app, directory):
    subject = read_json(directory / 'subject.json')
    metadata = inspect_image(app)
    require(subject['image_id'] == metadata['Id'] and subject['diff_ids'] == metadata['RootFS']['Layers'])
    require(subject['source'] == run(['git', 'rev-parse', 'HEAD']).decode().strip() and subject['app'] == app)
    verify_bundle(directory, subject)
    return subject


def regular_files(archive, destination):
    # Do not extract tar names, links, devices, permissions, owners or traversal.
    destination.mkdir(mode=0o700)
    for index, member in enumerate(archive):
        if member.isfile():
            suffix = Path(member.name).suffix[:16]
            with archive.extractfile(member) as source, (destination / (str(index) + suffix)).open('wb') as target:
                shutil.copyfileobj(source, target)


@stage('image-layers')
def unpack_image(archive_path, metadata, directory):
    scan = directory / 'image-files'
    scan.mkdir(mode=0o700)
    with tarfile.open(archive_path) as archive:
        manifest = json.load(archive.extractfile('manifest.json'))
        require(len(manifest) == 1)
        config = archive.extractfile(manifest[0]['Config']).read()
        require('sha256:' + hashlib.sha256(config).hexdigest() == metadata['Id'])
        require(json.loads(config)['rootfs']['diff_ids'] == metadata['RootFS']['Layers'])
        (scan / 'config.json').write_bytes(config)
        require(len(manifest[0]['Layers']) == len(metadata['RootFS']['Layers']))
        for index, (name, diff_id) in enumerate(zip(manifest[0]['Layers'], metadata['RootFS']['Layers'])):
            layer_path = directory / 'layer.tar'
            with archive.extractfile(name) as source, layer_path.open('wb') as target:
                shutil.copyfileobj(source, target)
            require('sha256:' + sha(layer_path) == diff_id)
            with tarfile.open(layer_path) as layer:
                regular_files(layer, scan / str(index))
            layer_path.unlink()
    return scan


def scanner_env(private):
    # Do not give scanners workflow credentials, user config, proxies or plugins.
    return {'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': str(private),
            'XDG_CACHE_HOME': str(private / 'cache'), 'GRYPE_DB_VALIDATE_AGE': 'true',
            'GRYPE_DB_MAX_ALLOWED_BUILT_AGE': '120h', 'GRYPE_CHECK_FOR_APP_UPDATE': 'false',
            'SYFT_CHECK_FOR_APP_UPDATE': 'false'}


def triaged_pins():
    # Only exact public sha256 file pins already triaged as false positives (packaging/secret-triage.json).
    triage = read_json(ROOT / 'packaging/secret-triage.json')
    require(triage.get('schema') == 1 and triage.get('requires_security_review') is True)
    values = [entry.get('sha256_pin') for entry in triage.get('values', [])]
    require(bool(values) and all(isinstance(v, str) and re.fullmatch(r'[0-9a-f]{64}', v) for v in values))
    require(len(set(values)) == len(values) and all(entry.get('seen_in') for entry in triage['values']))
    return sorted(values)


def recorded_digests():
    # The triage file itself publishes sha256 digests of image-layer hits (never the values); gitleaks
    # flags those digests next to the word 'secret', so they are allowed by exact value as well.
    entries = read_json(ROOT / 'packaging/secret-triage.json').get('image_findings', {}).get('entries', [])
    digests = [entry.get('secret_sha256') for entry in entries]
    require(all(isinstance(d, str) and re.fullmatch(r'[0-9a-f]{64}', d) for d in digests))
    return digests


FIXTURE_PATHS = (
    'tests/fixtures/owner_defaults/schema1-n8n-313ab01.json',
    'tests/fixtures/owner_defaults/schema3-n8n-v0.1.14-max.json',
    'tests/fixtures/owner_defaults/schema4-n8n-v0.2.2-max.json',
)
FIXTURE_VALUE_SHA256 = '38d8585ca5d880118cb3c80049378ed545fd37c3f517fc7bbcab7435b35caef9'


def reviewed_fixture_value():
    """Allow only the one synthetic backend key already committed in #26 history."""
    triage = read_json(ROOT / 'packaging/secret-triage.json')
    row = triage.get('fixture_false_positive', {})
    require(row.get('rule') == 'generic-api-key' and row.get('field') == 'backend_key'
            and row.get('sha256') == FIXTURE_VALUE_SHA256
            and row.get('paths') == list(FIXTURE_PATHS)
            and row.get('requires_security_review') is True
            and isinstance(row.get('review'), str) and bool(row['review']))
    values = []
    for name in FIXTURE_PATHS:
        value = read_json(ROOT / name).get('backend_key')
        require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{10,64}', value)
                and 'dummy' in value.lower())
        values.append(value)
    require(len(set(values)) == 1 and hashlib.sha256(values[0].encode()).hexdigest() == FIXTURE_VALUE_SHA256)
    return values[0]


def gitleaks_config():
    # Default rules unchanged. Allowlist matches only reviewed whole values:
    # the existing 64-hex digests and the one hash-bound synthetic fixture key.
    # Source/history reports stay --redact=100; every other finding fails closed.
    values = sorted(set(triaged_pins()) | set(recorded_digests()) | {reviewed_fixture_value()})
    return ('[extend]\nuseDefault = true\n\n[[allowlists]]\n'
            'description = "reviewed exact values: sha256 pins, hit digests, one synthetic fixture key (packaging/secret-triage.json)"\n'
            "regexes = ['''^(?:" + '|'.join(values) + ")$''']\n")


def approved_image_findings():
    # Third-party image-layer hits approved by owner/security review: (gitleaks rule, sha256 of value).
    # Values are never stored; entries still PENDING approval do not count.
    section = read_json(ROOT / 'packaging/secret-triage.json').get('image_findings', {})
    approved = set()
    for entry in section.get('entries', []):
        rule, digest = entry.get('rule'), entry.get('secret_sha256')
        require(isinstance(rule, str) and bool(rule) and isinstance(digest, str)
                and bool(re.fullmatch(r'[0-9a-f]{64}', digest)) and bool(entry.get('seen')))
        if entry.get('approved') is True:
            approved.add((rule, digest))
    return approved


def secret_scan(tool, mode, target, private, label, env):
    with stage(SECRET_STAGES.get(label, 'unknown')):
        _secret_scan(tool, mode, target, private, label, env)


def _secret_scan(tool, mode, target, private, label, env):
    config = private / 'gitleaks.toml'
    config.write_text(gitleaks_config())
    ignore = private / 'empty-ignore'
    ignore.write_text('')
    report = private / (label + '.json')
    # Image layers hold third-party files whose hits are triaged by value hash; the retained evidence
    # (SBOMs) is derived from that same image and repeats its metadata (e.g. the base image GPG_KEY),
    # so both use the SAME approved (rule, value-hash) list. Only these scans read unredacted values,
    # inside this private temporary directory, scrubbed right after hashing. Source/history stay
    # redacted and zero-tolerance.
    hashed = label in ('image', 'evidence')
    command = [str(tool), mode, str(target), '--config', str(config),
               '--gitleaks-ignore-path', str(ignore), '--ignore-gitleaks-allow',
               '--max-decode-depth', '5', '--max-archive-depth', '5', '--max-target-megabytes', '0',
               '--log-level', 'warn', '--redact=0' if hashed else '--redact=100', '--no-banner',
               '--report-format', 'json', '--report-path', str(report)]
    if hashed:
        command += ['--exit-code', '0']
    if mode == 'git':
        command += ['--log-opts=--all --full-history -m']
    run(command, cwd=private, env=env, reject_stderr=not hashed)
    findings = read_json(report)
    if not hashed:
        require(findings == [], code='secret-findings')
        return
    try:
        allowed = approved_image_findings()
        keys = [(f.get('RuleID'), hashlib.sha256(str(f.get('Secret', '')).encode()).hexdigest()) for f in findings]
    finally:
        report.write_text('[]\n')  # never leave raw values behind, even on failure
        findings = None
    require(isinstance(keys, list) and all(key in allowed for key in keys), code='secret-findings')


@stage('source-preflight')
def source_scans(tool, private, env):
    require(run(['git', 'rev-parse', '--is-shallow-repository']).strip() == b'false')
    require(run(['git', 'status', '--porcelain', '--untracked-files=all']) == b'')
    require(b'160000 commit' not in run(['git', 'ls-tree', '-r', 'HEAD']))
    exported = private / 'source.tar'
    run(['git', 'archive', '--format=tar', '--output=' + str(exported), 'HEAD'])
    with tarfile.open(exported) as archive:
        regular_files(archive, private / 'source-files')
    secret_scan(tool, 'dir', private / 'source-files', private, 'source', env)
    secret_scan(tool, 'git', ROOT, private, 'history', env)


@stage('candidate')
def candidate(app, tools, output):
    from container_acceptance import main as container_test
    os.umask(0o077)
    with stage('candidate-preflight'):
        require(not output.exists())
        # Test exact ID, not a mutable tag. No rebuild anywhere in this gate.
        metadata = inspect_image(app)
        source = run(['git', 'rev-parse', 'HEAD']).decode().strip()
        require(metadata['Config']['Labels'].get('org.opencontainers.image.revision') == source)
    with stage('container'):
        container_test(app, fixed_image(app), expected_id=metadata['Id'])
    with tempfile.TemporaryDirectory(prefix='private-supply-chain-') as temporary:
        private = Path(temporary)
        env = scanner_env(private)
        with stage('scanner-integrity'):
            for name in pins():
                require(sha(tools / name) == (tools / (name + '.sha256')).read_text())
            require(run([str(tools / 'gitleaks'), 'version'], cwd=private, env=env).decode().strip()
                    == pins()['gitleaks']['version'])
        source_scans(tools / 'gitleaks', private, env)
        image = private / 'image.tar'
        with stage('image-export'):
            run(['docker', 'image', 'save', '--output', str(image), metadata['Id']])
        image_files = unpack_image(image, metadata, private)
        secret_scan(tools / 'gitleaks', 'dir', image_files, private, 'image', env)
        syft = private / 'sbom.syft.json'
        spdx = private / 'sbom.spdx.json'
        with stage('sbom-generation'):
            syft_config = private / 'syft.yaml'
            syft_config.write_text('check-for-app-update: false\nfile:\n  metadata:\n    selection: all\n'
                                   'package:\n  search-unindexed-archives: true\n'
                                   'javascript:\n  include-dev-dependencies: true\n')
            run([str(tools / 'syft'), 'scan', 'docker-archive:' + str(image), '--scope', 'all-layers',
                 '--config', str(syft_config), '-o', 'syft-json=' + str(syft),
                 '-o', 'spdx-json=' + str(spdx)], cwd=private, env=env)
        with stage('sbom-validation'):
            sbom = read_json(syft)
            subject = {'app': app, 'source': source, 'image_id': metadata['Id'],
                       'diff_ids': metadata['RootFS']['Layers'], 'archive_sha256': sha(image)}
            validate_sbom(sbom, read_json(spdx), subject)
        with stage('grype-db-update'):
            grype_config = private / 'grype.yaml'
            grype_config.write_text('check-for-app-update: false\ndb:\n  validate-age: true\n  max-allowed-built-age: 120h\n')
            vulnerabilities = private / 'vulnerabilities.json'
            # Fetch and validate the DB first, alone; then scan the SBOM against it.
            run([str(tools / 'grype'), 'db', 'update', '--config', str(grype_config)], cwd=private, env=env)
        with stage('grype-scan'):
            raw = run([str(tools / 'grype'), 'sbom:' + str(syft), '--config', str(grype_config),
                       '-o', 'json'], cwd=private, env=env)
            vulnerabilities.write_bytes(raw)
            vulnerability_report = read_json(vulnerabilities)
        enforce_policy(sbom, vulnerability_report)
        # SBOM fields can themselves contain a secret; gate retained evidence too.
        with stage('evidence-assembly'):
            evidence = private / 'evidence'
            evidence.mkdir(mode=0o700)
            shutil.copyfile(syft, evidence / syft.name)
            shutil.copyfile(spdx, evidence / spdx.name)
            write_json(evidence / 'subject.json', subject)
            write_json(evidence / 'scan-summary.json', {'subject': subject, 'policy_sha256': policy_hash(),
                       'tools': pins(), 'checks': dict.fromkeys(CHECKS, 'pass'),
                       'vulnerability_database': grype_db(vulnerability_report),
                       'package_count': len(sbom['artifacts']),
                       'vulnerability_count': len(vulnerability_report['matches'])})
            write_json(evidence / 'provenance.json', provenance(subject, evidence))
        verify_bundle(evidence, subject)
        secret_scan(tools / 'gitleaks', 'dir', evidence, private, 'evidence', env)
        with stage('image-verification'):
            require(inspect_image(app)['Id'] == metadata['Id'])
        with stage('evidence-export'):
            shutil.copytree(evidence, output)
    print('PASS: exact tested candidate; source/history/all-layer secrets, SBOM, CVE/license policy; unsigned evidence')


def main(argv=None):
    try:
        with stage('command'):
            args = sys.argv[1:] if argv is None else argv
            if len(args) == 4 and args[0] == 'candidate':
                candidate(args[1], Path(args[2]), Path(args[3]))
            elif len(args) == 3 and args[0] == 'verify':
                verify_current(args[1], Path(args[2]))
                print('PASS: current local image matches tested/scanned evidence')
            else:
                raise Closed('invalid command', code='invalid-command')
    except Exception as error:
        print('supply-chain gate CLOSED; ' + json.dumps(failure_diagnostic(error), sort_keys=True),
              file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
