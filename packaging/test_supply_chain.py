"""Offline evidence validator negatives, NOT scanner/image success fixtures."""
import copy
from datetime import datetime, timezone
import hashlib
import io
import json
import re
from pathlib import Path
import shutil
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import supply_chain as s


class SupplyChainTests(unittest.TestCase):
    def test_python_base_includes_compromised_certificate_distrust_fix(self):
        # PSF CVE-2026-115557: Python 3.13 before 3.13.18 is affected.
        # Require both build-time dependencies and runtime to use the same fixed,
        # immutable official base, including retained/retired source Dockerfiles.
        inputs = json.loads((s.ROOT / 'packaging/inputs.json').read_text())
        base = inputs['bases']['python']
        match = re.fullmatch(r'python:3\.13\.(\d+)-slim-bookworm@sha256:[0-9a-f]{64}', base)
        self.assertIsNotNone(match)
        self.assertGreaterEqual(int(match[1]), 18)
        for path in sorted((s.ROOT / 'apps').glob('*/Dockerfile')):
            with self.subTest(product=path.parent.name):
                stages = re.findall(r'^FROM\s+(\S+)\s+AS\s+(dependencies|runtime)$', path.read_text(), re.M)
                self.assertEqual(stages, [(base, 'dependencies'), (base, 'runtime')])

    def test_fixed_critical_python_certificate_vulnerability_still_blocks(self):
        # Actual gate shape from 2026-10-30, not a scanner-success fixture.
        package = {'type': 'binary', 'name': 'python', 'version': '3.13.16',
                   'licenses': [{'value': 'PSF-2.0'}]}
        report = {'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.1.10', 'checksum': 'a' * 64,
                         'built': datetime.now(timezone.utc).isoformat()}},
                  'matches': [{'artifact': package, 'vulnerability': {
                      'id': 'CVE-2026-115557', 'severity': 'Critical',
                      'fix': {'state': 'fixed', 'versions': ['3.13.18']}}}]}
        clean = copy.deepcopy(report)
        clean['matches'] = []
        s.enforce_policy({'artifacts': [package]}, clean)
        with self.assertRaises(s.Closed):
            s.enforce_policy({'artifacts': [package]}, report)

    def test_policy_unknown_missing_and_high_vulnerabilities_deny(self):
        sbom = {'artifacts': [{'name': 'fixture', 'licenses': [{'value': 'MIT'}]}]}
        report = {'matches': [], 'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.0.2', 'checksum': 'a' * 64, 'error': '',
                         'built': datetime.now(timezone.utc).isoformat()}}}
        s.enforce_policy(sbom, report)
        for severity in ('High', 'Critical', 'Unknown', '', 'invented'):
            bad = copy.deepcopy(report)
            bad['matches'] = [{'vulnerability': {'severity': severity, 'fix': {'state': 'fixed'}}}]
            with self.subTest(severity=severity), self.assertRaises(s.Closed):
                s.enforce_policy(sbom, bad)
        for value in ('NOASSERTION', 'UNKNOWN', 'invented', ''):
            with self.subTest(license=value), self.assertRaises(s.Closed):
                s.enforce_policy({'artifacts': [{'licenses': [{'value': value}]}]}, report)
        for bad in ({}, {'artifacts': []}, {'artifacts': [{'licenses': []}]}):
            with self.assertRaises(s.Closed):
                s.enforce_policy(bad, report)
        for bad in ({}, {'matches': []}, {**report, 'descriptor': {'db': {'error': 'invalid'}}}):
            with self.assertRaises(s.Closed):
                s.enforce_policy(sbom, bad)

    def test_unfixed_vulnerability_policy_switch(self):
        sbom = {'artifacts': [{'name': 'fixture', 'licenses': [{'value': 'MIT'}]}]}
        report = {'matches': [], 'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.0.2', 'checksum': 'a' * 64, 'error': '',
                         'built': datetime.now(timezone.utc).isoformat()}}}
        policy = json.loads((s.ROOT / 'packaging/supply-chain-policy.json').read_text())
        self.assertEqual(policy['unfixed_vulnerabilities'], 'exclude')  # owner decision 2026-10-05
        match = lambda sev, state: {'vulnerability': {'severity': sev, 'fix': {'state': state}}}
        real = s.read_json
        for mode, matches, ok in (
                ('include', [match('High', 'not-fixed')], False),
                ('exclude', [match('High', 'not-fixed'), match('Critical', 'wont-fix')], True),
                ('exclude', [match('Unknown', 'unknown')], False),
                ('exclude', [{'vulnerability': {'severity': 'High'}}], False),
                ('exclude', [match('High', '')], False),
                ('exclude', [match('Critical', 'fixed')], False),
                ('exclude', [match('High', 'fixed'), match('High', 'not-fixed')], False),
                ('exclude', [match('Medium', 'fixed')], True),
                ('exclude', [match('invented', 'not-fixed')], False),
                ('maybe', [], False)):
            doc = dict(policy, unfixed_vulnerabilities=mode)
            with self.subTest(mode=mode, matches=str(matches)[:60]), patch.object(
                    s, 'read_json', side_effect=lambda path: doc if path.name == 'supply-chain-policy.json' else real(path)):
                if ok:
                    s.enforce_policy(sbom, dict(report, matches=matches))
                else:
                    with self.assertRaises(s.Closed):
                        s.enforce_policy(sbom, dict(report, matches=matches))

    def test_optional_license_extensions_default_off(self):
        repo = json.loads((s.ROOT / 'packaging/supply-chain-policy.json').read_text())
        self.assertEqual((repo['debian_main_licenses'], repo['or_expressions']), ('accept', 'accept-if-any-allowed'))
        self.assertEqual(repo['known_binary_licenses'], {'python': 'PSF-2.0', 'node': 'MIT', 'Simple Launcher': 'PSF-2.0'})
        policy = {k: v for k, v in repo.items()
                  if k not in ('debian_main_licenses', 'or_expressions', 'known_binary_licenses', 'non_package_fixtures')}
        deb = {'type': 'deb', 'name': 'libc6'}
        npm = {'type': 'npm', 'name': 'x'}
        self.assertFalse(s.license_allowed(policy, deb, 'BSD-3-clause'))
        self.assertFalse(s.license_allowed(policy, npm, '(MIT OR WTFPL)'))
        self.assertEqual(s.known_binary_license(policy, {'type': 'binary', 'name': 'python'}), [])
        on = dict(policy, debian_main_licenses='accept', or_expressions='accept-if-any-allowed',
                  known_binary_licenses={'python': 'PSF-2.0'})
        self.assertTrue(s.license_allowed(on, deb, 'BSD-3-clause'))
        self.assertFalse(s.license_allowed(on, npm, 'BSD-3-clause'))  # deb rule never covers npm
        self.assertFalse(s.license_allowed(on, deb, ''))
        for value, ok in (('(MIT OR WTFPL)', True), ('(BSD-2-Clause OR MIT OR Apache-2.0)', True), ('MIT OR GPL-3.0', True),
                          ('(GPL-3.0 OR WTFPL)', False), ('(MIT AND GPL-3.0)', False), ('MIT WITH x', False),
                          ('(MIT OR (GPL-3.0 AND x))', False), ('OR', False)):
            with self.subTest(value=value):
                self.assertEqual(s.license_allowed(on, npm, value), ok)
        self.assertEqual(s.known_binary_license(on, {'type': 'binary', 'name': 'python'}), [{'value': 'PSF-2.0'}])
        self.assertEqual(s.known_binary_license(on, {'type': 'npm', 'name': 'python'}), [])
        real = s.read_json
        sbom = {'artifacts': [{'type': 'binary', 'name': 'python', 'licenses': []}]}
        report = {'matches': [], 'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.0.2', 'checksum': 'a' * 64, 'error': '',
                         'built': datetime.now(timezone.utc).isoformat()}}}
        for doc, ok in ((policy, False), (on, True), (dict(on, known_binary_licenses={'python': 'GPL-3.0'}), False),
                        (dict(on, debian_main_licenses='maybe'), False)):
            with self.subTest(doc=str({k: doc.get(k) for k in ('debian_main_licenses', 'known_binary_licenses')})), patch.object(
                    s, 'read_json', side_effect=lambda path: doc if path.name == 'supply-chain-policy.json' else real(path)):
                if ok:
                    s.enforce_policy(sbom, report)
                else:
                    with self.assertRaises(s.Closed):
                        s.enforce_policy(sbom, report)

    def test_non_package_fixtures_are_exact_paths_only(self):
        fx = ['/opt/x/node_modules/a/example/package.json']
        self.assertTrue(s.is_listed_fixture(fx, {'locations': [{'path': fx[0]}]}))
        self.assertFalse(s.is_listed_fixture(fx, {'locations': [{'path': fx[0]}, {'path': '/opt/x/other/package.json'}]}))
        self.assertFalse(s.is_listed_fixture(fx, {'locations': []}))
        self.assertFalse(s.is_listed_fixture(fx, {}))
        self.assertFalse(s.is_listed_fixture([], {'locations': [{'path': fx[0]}]}))
        policy = json.loads((s.ROOT / 'packaging/supply-chain-policy.json').read_text())
        real = s.read_json
        sbom = {'artifacts': [{'type': 'npm', 'name': 'beep-boop', 'licenses': [], 'locations': [{'path': fx[0]}]},
                              {'type': 'npm', 'name': 'ok', 'licenses': [{'value': 'MIT'}]}]}
        report = {'matches': [], 'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.0.2', 'checksum': 'a' * 64, 'error': '',
                         'built': datetime.now(timezone.utc).isoformat()}}}
        for doc, ok in ((dict(policy, non_package_fixtures=[]), False), (dict(policy, non_package_fixtures=fx), True),
                        (dict(policy, non_package_fixtures=['/opt/x/*']), False),
                        (dict(policy, non_package_fixtures=['relative/package.json']), False)):
            with self.subTest(fixtures=doc['non_package_fixtures']), patch.object(
                    s, 'read_json', side_effect=lambda path: doc if path.name == 'supply-chain-policy.json' else real(path)):
                if ok:
                    s.enforce_policy(sbom, report)
                else:
                    with self.assertRaises(s.Closed):
                        s.enforce_policy(sbom, report)

    def test_deb_packages_only_come_from_the_pinned_official_base(self):
        # debian_main_licenses=accept relies on this: no Dockerfile installs OS packages or adds package
        # sources, so every deb in an image is from the pinned official python slim image (Debian main
        # plus security). Adding apt/dpkg/apk or a sources list here must force a policy re-review.
        # The ONLY allowed OS package step is the exact block rendered from inputs.json
        # os_security_upgrades (fixed debian-security snapshot, exact versions), at most once.
        import os_upgrades
        inputs = json.loads((s.ROOT / 'packaging/inputs.json').read_text())
        allowed = os_upgrades.render(inputs) if 'os_security_upgrades' in inputs else None
        forbidden = re.compile(r'\b(apt-get|apt|aptitude|dpkg|dpkg-query|apk|add-apt-repository)\b|sources\.list|/etc/apt/', re.I)
        for dockerfile in sorted((s.ROOT / 'apps').glob('*/Dockerfile')):
            with self.subTest(dockerfile=dockerfile.parent.name):
                text = dockerfile.read_text()
                if allowed is not None:
                    self.assertEqual(text.count(allowed), 1)
                    text = text.replace(allowed, '')
                self.assertIsNone(forbidden.search(text))
                bases = re.findall(r'^FROM\s+(\S+)', text, re.M)
                runtime = [b for b in re.findall(r'^FROM\s+(\S+)\s+AS\s+runtime', text, re.M)]
                self.assertEqual(runtime, [json.loads((s.ROOT / 'packaging/inputs.json').read_text())['bases']['python']])
                self.assertTrue(bases)

    def test_known_package_licenses_are_version_pinned(self):
        policy = json.loads((s.ROOT / 'packaging/supply-chain-policy.json').read_text())
        self.assertEqual(policy['known_package_licenses'], {  # owner decisions 2026-10-05 and 2026-10-08 (defusedxml)
            'python:exceptiongroup:1.3.1': 'MIT', 'python:markdown-it-py:4.2.0': 'MIT',
            'python:pyperclip:1.11.0': 'BSD-3-Clause', 'python:defusedxml:0.7.1': 'PSF-2.0'})
        policy = dict(policy, known_package_licenses={})
        on = dict(policy, known_package_licenses={'python:pyperclip:1.11.0': 'BSD-3-Clause'})
        if 'BSD-3-Clause' not in on['allowed_licenses']:
            on['allowed_licenses'] = on['allowed_licenses'] + ['BSD-3-Clause']
        pkg = {'type': 'python', 'name': 'pyperclip', 'version': '1.11.0', 'licenses': [{'value': 'BSD'}]}
        self.assertEqual(s.known_package_license(on, pkg), [{'value': 'BSD-3-Clause'}])
        self.assertEqual(s.known_package_license(on, dict(pkg, version='1.12.0')), [])
        self.assertEqual(s.known_package_license(on, dict(pkg, type='npm')), [])
        real = s.read_json
        report = {'matches': [], 'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.0.2', 'checksum': 'a' * 64, 'error': '',
                         'built': datetime.now(timezone.utc).isoformat()}}}
        for doc, sbom_pkg, ok in ((on, pkg, True), (policy, pkg, False), (on, dict(pkg, version='1.12.0'), False),
                                  (dict(on, known_package_licenses={'python:pyperclip:1.11.0': 'GPL-3.0'}), pkg, False),
                                  (dict(on, known_package_licenses={'pyperclip': 'BSD-3-Clause'}), pkg, False)):
            with self.subTest(doc=str(doc.get('known_package_licenses')), version=sbom_pkg['version']), patch.object(
                    s, 'read_json', side_effect=lambda path: doc if path.name == 'supply-chain-policy.json' else real(path)):
                if ok:
                    s.enforce_policy({'artifacts': [sbom_pkg]}, report)
                else:
                    with self.assertRaises(s.Closed):
                        s.enforce_policy({'artifacts': [sbom_pkg]}, report)

    def test_os_upgrade_block_is_exact_and_pinned(self):
        # 0.1.5: the 2026-10-06 base carries the last upgrade, so inputs.json has none now; the generator stays
        # tested with that last spec, ready for the next Debian security fix that is not yet in the base.
        import os_upgrades
        inputs = json.loads((s.ROOT / 'packaging/inputs.json').read_text())
        inputs.setdefault('os_security_upgrades', {'snapshot': '20261003T211304Z', 'suite': 'bookworm-security',
                                                   'packages': {'libpcre2-8-0': '10.42-1+deb12u2'}})
        spec = inputs['os_security_upgrades']
        self.assertRegex(spec['snapshot'], r'^\d{8}T\d{6}Z$')
        self.assertEqual(spec['suite'], 'bookworm-security')
        for name, version in spec['packages'].items():
            self.assertRegex(name, r'^[a-z0-9][a-z0-9+.-]+$')
            self.assertRegex(version, r'^[0-9A-Za-z.+~:-]+$')
        block = os_upgrades.render(inputs)
        self.assertIn('/archive/debian-security/%s ' % spec['snapshot'], block)
        self.assertIn('--only-upgrade', block)
        self.assertIn('rm -rf /var/lib/apt/lists/*', block)
        self.assertNotIn('deb.debian.org', block)

    def test_os_security_pins_cover_zlib_and_all_pam_binaries(self):
        # The verified 0.5.2 SBOM with the 2026-12-02 Grype DB blocks these five
        # packages. Keep the PAM family together (modules Pre-Depends on the
        # exact modules-bin version), the zlib epoch, and the four earlier fixes.
        # This is a source regression, not proof that an image passed its gate.
        # 2026-12-22: later pins are added beside these (see the next test), so
        # this one only requires that the nine stay, unchanged.
        import os_upgrades
        inputs = json.loads((s.ROOT / 'packaging/inputs.json').read_text())
        expected = {
            'apt': '2.6.2', 'libapt-pkg6.0': '2.6.2',
            'libssl3': '3.0.22-1~deb12u2', 'openssl': '3.0.22-1~deb12u2',
            'libpam-modules': '1.5.2-6+deb12u3', 'libpam-modules-bin': '1.5.2-6+deb12u3',
            'libpam-runtime': '1.5.2-6+deb12u3', 'libpam0g': '1.5.2-6+deb12u3',
            'zlib1g': '1:1.2.13.dfsg-1+deb12u1',
        }
        packages = inputs['os_security_upgrades']['packages']
        self.assertEqual({k: packages.get(k) for k in expected}, expected)
        block = os_upgrades.render(inputs)
        for name, version in expected.items():
            with self.subTest(package=name):
                self.assertIn('%s=%s' % (name, version), block)
                self.assertIn('test "$(dpkg-query -W -f=\'${Version}\' %s)" = "%s"' % (name, version), block)

    def test_os_security_pins_cover_util_linux_glibc_and_shadow(self):
        # Hermes 0.5.1 candidate run 50914414177 closed at cve-policy / cve-blocked. The published Odoo 0.5.3
        # image (same OS block and base as that source) with the 2026-12-21 Grype DB blocks 20 matches in
        # these twelve base packages: util-linux CVE-2026-53613/CVE-2026-53615, glibc CVE-2026-136270, shadow
        # CVE-2026-150246. Pin each source family together (mount/util-linux Pre-Depend on libmount1 and
        # libsmartcols1; libc-bin Depends on libc6 >> 2.36 << 2.37; login/passwd share one version), keep the
        # bsdutils/login/passwd epochs, and keep the nine earlier pins. The fixed versions are first in
        # debian-security snapshot 20261215T201358Z. A source regression, not proof that an image passed its gate.
        import os_upgrades
        inputs = json.loads((s.ROOT / 'packaging/inputs.json').read_text())
        spec = inputs['os_security_upgrades']
        self.assertEqual(spec['snapshot'], '20261215T201358Z')
        util_linux = '2.38.1-5+deb12u4'
        added = {
            'bsdutils': '1:' + util_linux, 'libblkid1': util_linux, 'libmount1': util_linux,
            'libsmartcols1': util_linux, 'libuuid1': util_linux, 'mount': util_linux,
            'util-linux': util_linux, 'util-linux-extra': util_linux,
            'libc6': '2.36-9+deb12u15', 'libc-bin': '2.36-9+deb12u15',
            'login': '1:4.13.1+dfsg1-0+deb12u1', 'passwd': '1:4.13.1+dfsg1-0+deb12u1',
        }
        earlier = {
            'apt': '2.6.2', 'libapt-pkg6.0': '2.6.2',
            'libssl3': '3.0.22-1~deb12u2', 'openssl': '3.0.22-1~deb12u2',
            'libpam-modules': '1.5.2-6+deb12u3', 'libpam-modules-bin': '1.5.2-6+deb12u3',
            'libpam-runtime': '1.5.2-6+deb12u3', 'libpam0g': '1.5.2-6+deb12u3',
            'zlib1g': '1:1.2.13.dfsg-1+deb12u1',
        }
        self.assertEqual(spec['packages'], dict(earlier, **added))
        block = os_upgrades.render(inputs)
        self.assertIn('/archive/debian-security/20261215T201358Z bookworm-security main', block)
        for name, version in added.items():
            with self.subTest(package=name):
                self.assertIn(' %s=%s ' % (name, version), block)
                self.assertIn('test "$(dpkg-query -W -f=\'${Version}\' %s)" = "%s"' % (name, version), block)

    def test_grype_0120_status_descriptor_is_normalised(self):
        sbom = {'artifacts': [{'name': 'fixture', 'licenses': [{'value': 'MIT'}]}]}
        built = datetime.now(timezone.utc).isoformat()
        status = {'schemaVersion': 'v6.1.10', 'built': built, 'valid': True,
                  'from': 'https://grype.anchore.io/databases/v6/db.tar.zst?checksum=sha256%3A' + 'b' * 64}
        report = {'matches': [], 'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'status': status, 'providers': {}}}}
        s.enforce_policy(sbom, report)
        self.assertEqual(s.grype_db(report), {'schemaVersion': '6.1.10', 'built': built, 'checksum': 'b' * 64})
        for bad_status in (dict(status, valid=False), dict(status, schemaVersion='v5.0.0'),
                           dict(status, built='2000-01-01T00:00:00Z'), dict(status, error='x'),
                           dict(status, **{'from': 'https://x/db?checksum=sha256%3Azz'})):
            bad = copy.deepcopy(report)
            bad['descriptor']['db']['status'] = bad_status
            with self.subTest(status=str(bad_status)[:50]), self.assertRaises(s.Closed):
                s.enforce_policy(sbom, bad)

    def test_scanner_nonzero_and_missing_executable_deny_without_output(self):
        with self.assertRaises(s.Closed):
            s.run(['/bin/sh', '-c', 'echo INVENTED-SENSITIVE >&2; exit 2'])
        with self.assertRaises(s.Closed):
            s.run(['/does-not-exist'])

    def fixture(self, directory):
        root = Path(directory)
        subject = {'image_id': 'sha256:' + 'a' * 64, 'diff_ids': ['sha256:' + 'b' * 64],
                   'source': 'c' * 40, 'app': 'n8n', 'archive_sha256': 'd' * 64}
        sbom = {'descriptor': {'name': 'syft', 'version': s.pins()['syft']['version'],
                 'configuration': {'search': {'scope': 'all-layers'}, 'files': {'selection': 'all'}}},
                'source': {'type': 'image', 'metadata': {'imageID': subject['image_id'], 'layers': [{}]}},
                'files': [{'id': 'offline-fixture-only'}],
                'artifacts': [{'type': kind, 'name': 'offline-fixture-only', 'licenses': [{'value': 'MIT'}]}
                              for kind in ('deb', 'python', 'npm')]}
        s.write_json(root / 'sbom.syft.json', sbom)
        s.write_json(root / 'sbom.spdx.json', {'spdxVersion': 'SPDX-2.3', 'SPDXID': 'SPDXRef-DOCUMENT',
                                            'packages': [{'name': 'offline-fixture-only'}]})
        summary = {'subject': subject, 'policy_sha256': s.policy_hash(),
                   'tools': s.pins(), 'checks': dict.fromkeys(s.CHECKS, 'pass')}
        (root / 'scan-summary.json').write_text(json.dumps(summary))
        provenance = s.provenance(subject, root)
        (root / 'provenance.json').write_text(json.dumps(provenance))
        return root, subject

    def test_missing_or_wrong_scan_subject_sbom_provenance_deny(self):
        for name in ('scan-summary.json', 'sbom.syft.json', 'sbom.spdx.json', 'provenance.json'):
            with tempfile.TemporaryDirectory() as d:
                root, subject = self.fixture(d)
                (root / name).unlink()
                with self.subTest(missing=name), self.assertRaises(s.Closed):
                    s.verify_bundle(root, subject)
        for field in ('source', 'image_id', 'app', 'diff_ids'):
            with tempfile.TemporaryDirectory() as d:
                root, subject = self.fixture(d)
                bad = dict(subject, **{field: 'WRONG'})
                with self.subTest(subject=field), self.assertRaises(s.Closed):
                    s.verify_bundle(root, bad)
        for file in ('sbom.syft.json', 'sbom.spdx.json', 'provenance.json', 'scan-summary.json'):
            with tempfile.TemporaryDirectory() as d:
                root, subject = self.fixture(d)
                (root / file).write_text('{}')
                with self.subTest(changed=file), self.assertRaises(s.Closed):
                    s.verify_bundle(root, subject)

    def test_wrong_sbom_subject_or_scope_denies_even_rehashed(self):
        for field in ('image', 'scope', 'packages'):
            with tempfile.TemporaryDirectory() as d:
                root, subject = self.fixture(d)
                sbom = s.read_json(root / 'sbom.syft.json')
                if field == 'image':
                    sbom['source']['metadata']['imageID'] = 'sha256:' + 'f' * 64
                elif field == 'scope':
                    sbom['descriptor']['configuration']['search']['scope'] = 'squashed'
                else:
                    sbom['artifacts'] = []
                s.write_json(root / 'sbom.syft.json', sbom)
                s.write_json(root / 'provenance.json', s.provenance(subject, root))
                with self.subTest(field=field), self.assertRaises(s.Closed):
                    s.verify_bundle(root, subject)

    def test_failed_missing_unknown_policy_scan_denies_even_rehashed(self):
        for key, value in (('policy_sha256', 'wrong'), ('tools', {}), ('checks', {}),
                           ('checks', dict.fromkeys(s.CHECKS, 'error'))):
            with tempfile.TemporaryDirectory() as d:
                root, subject = self.fixture(d)
                summary = json.loads((root / 'scan-summary.json').read_text())
                summary[key] = value
                (root / 'scan-summary.json').write_text(json.dumps(summary))
                (root / 'provenance.json').write_text(json.dumps(s.provenance(subject, root)))
                with self.assertRaises(s.Closed):
                    s.verify_bundle(root, subject)

    def test_remote_manifest_config_and_layer_mismatch_denies(self):
        config = json.dumps({'rootfs': {'diff_ids': ['sha256:' + 'b' * 64]}}).encode()
        image_id = 'sha256:' + hashlib.sha256(config).hexdigest()
        subject = {'image_id': image_id, 'diff_ids': ['sha256:' + 'b' * 64]}
        manifest = {'schemaVersion': 2, 'config': {'digest': image_id},
                    'layers': [{'digest': 'sha256:' + 'c' * 64}]}
        raw = json.dumps(manifest).encode()
        digest = 'sha256:' + hashlib.sha256(raw).hexdigest()
        pulled = {'Id': image_id, 'RootFS': {'Layers': subject['diff_ids']}}
        s.verify_remote(raw, digest, pulled, subject)
        for changed in ({**subject, 'image_id': 'sha256:' + 'f' * 64},
                        {**subject, 'diff_ids': []}):
            with self.assertRaises(s.Closed):
                s.verify_remote(raw, digest, pulled, changed)
        with self.assertRaises(s.Closed):
            s.verify_remote(raw, 'sha256:' + 'f' * 64, pulled, subject)
        with self.assertRaises(s.Closed):
            s.verify_remote(raw, digest, dict(pulled, Id='sha256:' + 'f' * 64), subject)

    def test_saved_image_config_and_every_layer_bound_before_scanning(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            layer = io.BytesIO()
            with tarfile.open(fileobj=layer, mode='w') as tar:
                info = tarfile.TarInfo('../../must-not-escape.txt')
                data = b'owned layer fixture only'
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
            layer_bytes = layer.getvalue()
            diff_id = 'sha256:' + hashlib.sha256(layer_bytes).hexdigest()
            config = json.dumps({'rootfs': {'diff_ids': [diff_id]}}).encode()
            metadata = {'Id': 'sha256:' + hashlib.sha256(config).hexdigest(), 'RootFS': {'Layers': [diff_id]}}
            archive = root / 'image.tar'
            with tarfile.open(archive, 'w') as tar:
                for name, data in [('manifest.json', json.dumps([{'Config': 'config.json', 'Layers': ['layer.tar']}]).encode()),
                                   ('config.json', config), ('layer.tar', layer_bytes)]:
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
            scan = s.unpack_image(archive, metadata, root)
            self.assertEqual((scan / '0/0.txt').read_bytes(), b'owned layer fixture only')
            self.assertFalse((root / 'must-not-escape.txt').exists())
            shutil.rmtree(scan)
            with self.assertRaises(s.Closed):
                s.unpack_image(archive, dict(metadata, Id='sha256:' + 'f' * 64), root)
            shutil.rmtree(scan)
            with self.assertRaises(s.Closed):
                s.unpack_image(archive, dict(metadata, RootFS={'Layers': ['sha256:' + 'f' * 64]}), root)

    def test_workflow_enforces_candidate_before_login_push_and_persists_evidence(self):
        from validate import ROOT, load
        for workflow, job in (('release', 'candidate'), ('ci', 'images')):
            value = load(ROOT / '.github/workflows' / (workflow + '.yaml'))
            steps = value['jobs'][job]['steps']
            text = '\n'.join(x.get('run', '') for x in steps)
            self.assertIn('supply_chain.py candidate', text)
            self.assertEqual(sum('docker/build-push-action@' in x.get('uses', '') for x in steps), 1)
            self.assertTrue(any(x.get('with', {}).get('fetch-depth') == 0 for x in steps))
            if workflow == 'release':
                # The candidate job tests and scans without registry authority; the publish job, which needs it, logs
                # in only after re-verifying the handed-over image against the same evidence.
                self.assertFalse(any('docker/login-action@' in x.get('uses', '') for x in steps))
                self.assertEqual(value['jobs'][job]['permissions'], {'contents': 'read'})
                publish = value['jobs']['publish']
                self.assertEqual(publish['needs'], ['gate', 'candidate'])
                published = '\n'.join(x.get('run', '') for x in publish['steps'])
                self.assertIn('supply_chain.py verify', published)
                self.assertIn('registry_gate.py public', published)
                self.assertNotIn('supply_chain.py candidate', published)
                self.assertEqual(sum('docker/build-push-action@' in x.get('uses', '') for x in publish['steps']), 0)
                verify = next(i for i, x in enumerate(publish['steps']) if 'supply_chain.py verify' in x.get('run', ''))
                login = next(i for i, x in enumerate(publish['steps']) if 'docker/login-action@' in x.get('uses', ''))
                self.assertLess(verify, login)
