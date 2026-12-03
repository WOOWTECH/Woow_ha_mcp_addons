"""Offline failure diagnostics only; these tests never build or certify an image."""
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import supply_chain as s


class SupplyChainDiagnosticTests(unittest.TestCase):
    # Deliberately not a credential. Contains log/annotation injection characters.
    sensitive = 'private-fixture\n::notice::must-not-appear\x1b[31m'

    def diagnostic(self, stderr, stage, code):
        self.assertNotIn(self.sensitive, stderr)
        self.assertNotIn('must-not-appear', stderr)
        self.assertNotIn('Traceback', stderr)
        self.assertNotIn('PASS', stderr)
        prefix = 'supply-chain gate CLOSED; '
        self.assertTrue(stderr.startswith(prefix), stderr)
        self.assertEqual(json.loads(stderr[len(prefix):]), {
            'schema': 1, 'status': 'closed', 'stage': stage, 'code': code})

    def test_cli_invalid_arguments_fail_closed_without_echo(self):
        result = subprocess.run([sys.executable, str(s.ROOT / 'packaging/supply_chain.py'),
                                 self.sensitive], capture_output=True, text=True,
                                env=dict(os.environ, DIAGNOSTIC_TEST_VALUE=self.sensitive))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.diagnostic(result.stderr, 'command', 'invalid-command')

    def test_cli_malformed_evidence_reports_stage_without_payload_or_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'subject.json').write_text(self.sensitive)
            result = subprocess.run([sys.executable, str(s.ROOT / 'packaging/supply_chain.py'),
                                     'verify', 'odoo', str(root)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertNotIn(directory, result.stderr)
        self.diagnostic(result.stderr, 'image-verification', 'invalid-json')

    def closed_operation(self, operation, stage, code):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(s, 'candidate', side_effect=lambda *_: operation()), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            result = s.main(['candidate', 'odoo', 'unused-tools', 'unused-output'])
        self.assertEqual(result, 1)
        self.assertEqual(stdout.getvalue(), '')
        self.diagnostic(stderr.getvalue(), stage, code)

    def test_unexpected_exception_does_not_format_message_or_context(self):
        class UnprintableError(Exception):
            def __str__(self):
                raise AssertionError('diagnostics must never format exceptions')

        def fail():
            with s.stage('image-secrets'):
                try:
                    raise ValueError(self.sensitive)
                except ValueError:
                    raise UnprintableError(self.sensitive)

        self.closed_operation(fail, 'image-secrets', 'unexpected-error')

    def test_diagnostic_rejects_tainted_tags_and_non_string_attributes(self):
        for value in (self.sensitive, {}, [], None):
            with self.subTest(type=type(value).__name__):
                error = s.Closed(self.sensitive, stage=value, code=value)
                def fail():
                    raise error
                self.closed_operation(fail, 'unknown', 'unexpected-error')

    def test_nested_boundary_keeps_innermost_failure(self):
        def fail():
            with s.stage('candidate'), s.stage('grype-scan'):
                s.require(False)
        self.closed_operation(fail, 'grype-scan', 'precondition')

    def test_scanner_failure_categories_suppress_command_output_and_environment(self):
        payload = self.sensitive.encode()
        cases = (
            (subprocess.CalledProcessError(2, [self.sensitive], output=payload, stderr=payload), 'tool-exit'),
            (subprocess.TimeoutExpired([self.sensitive], 900, output=payload, stderr=payload), 'tool-timeout'),
            (OSError(self.sensitive), 'tool-unavailable'),
            (subprocess.SubprocessError(self.sensitive), 'tool-error'),
        )
        def fail():
            with s.stage('sbom-generation'):
                s.run([self.sensitive], env={'DIAGNOSTIC_TEST_VALUE': self.sensitive})
        for error, code in cases:
            with self.subTest(code=code), patch.object(s.subprocess, 'run', side_effect=error):
                self.closed_operation(fail, 'sbom-generation', code)
        with patch.object(s.subprocess, 'run', return_value=subprocess.CompletedProcess(
                [self.sensitive], 0, stdout=payload, stderr=payload)):
            def reject_stderr():
                with s.stage('history-secrets'):
                    s.run([self.sensitive], reject_stderr=True)
            self.closed_operation(reject_stderr, 'history-secrets', 'tool-stderr')

    def test_nonempty_secret_reports_still_deny_and_hash_reports_are_scrubbed(self):
        for label in ('source', 'history', 'image', 'evidence'):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                report = root / (label + '.json')
                def scanner(*_args, **_kwargs):
                    s.write_json(report, [{'RuleID': self.sensitive, 'Secret': self.sensitive}])
                with patch.object(s, 'run', side_effect=scanner):
                    self.closed_operation(lambda: s.secret_scan(root / 'gitleaks', 'dir', root,
                                          root, label, {}), label + '-secrets', 'secret-findings')
                if label in ('image', 'evidence'):
                    self.assertEqual(report.read_text(), '[]\n')

    def candidate_fixture(self, root, fault):
        """Run real candidate orchestration/policy with offline tool responses; no Docker/scanners."""
        tools = root / 'tools'
        tools.mkdir()
        for name in s.pins():
            (tools / name).write_text('offline diagnostic fixture only')
            (tools / (name + '.sha256')).write_text(s.sha(tools / name))
        source, image_id = 'a' * 40, 'sha256:' + 'b' * 64
        metadata = {'Id': image_id, 'RootFS': {'Layers': ['sha256:' + 'c' * 64]},
                    'Config': {'Labels': {'org.opencontainers.image.revision': source}}}
        sbom = {'descriptor': {'name': 'syft', 'version': s.pins()['syft']['version'],
                 'configuration': {'search': {'scope': 'all-layers'}, 'files': {'selection': 'all'}}},
                'source': {'type': 'image', 'metadata': {'imageID': image_id, 'layers': [{}]}},
                'files': [{'id': 'offline diagnostic fixture only'}],
                'artifacts': [{'type': kind, 'name': self.sensitive, 'licenses': [{'value': 'MIT'}]}
                              for kind in ('deb', 'python')]}
        report = {'descriptor': {'name': 'grype', 'version': s.pins()['grype']['version'],
                  'db': {'schemaVersion': '6.1.10', 'checksum': 'd' * 64,
                         'built': datetime.now(timezone.utc).isoformat()}}, 'matches': []}
        if fault == 'licenses':
            sbom['artifacts'][1]['licenses'] = [{'value': self.sensitive}]
        if fault == 'license-missing':
            sbom['artifacts'][1]['licenses'] = []
        if fault == 'cve-policy':
            report['matches'] = [{'vulnerability': {'id': self.sensitive, 'severity': 'Critical',
                                                   'fix': {'state': 'fixed'}}}]
        if fault == 'grype-db-validation':
            report['descriptor']['db']['built'] = '2000-01-01T00:00:00Z'
        if fault == 'grype-db-invalid':
            report['descriptor']['db']['checksum'] = self.sensitive
        if fault == 'grype-report':
            report['descriptor']['version'] = self.sensitive
        if fault == 'scanner-integrity':
            (tools / 'gitleaks.sha256').write_text('wrong digest')
        events = []

        def tool_run(command, **kwargs):
            name = Path(command[0]).name
            events.append(name + ':' + command[1])
            data = b''
            if name == 'git':
                if command[1:] == ['rev-parse', 'HEAD']:
                    data = source.encode()
                elif command[1:] == ['rev-parse', '--is-shallow-repository']:
                    data = b'false'
                elif command[1] == 'archive':
                    with tarfile.open(next(x[9:] for x in command if x.startswith('--output=')), 'w'):
                        pass
            elif name == 'gitleaks':
                if command[1] == 'version':
                    data = s.pins()['gitleaks']['version'].encode()
                else:
                    path = Path(command[command.index('--report-path') + 1])
                    if fault == path.stem + '-secrets' and path.stem in ('source', 'history'):
                        raise subprocess.CalledProcessError(1, command, self.sensitive, self.sensitive)
                    findings = ([{'RuleID': self.sensitive, 'Secret': self.sensitive}]
                                if fault == path.stem + '-secrets' else [])
                    s.write_json(path, findings)
            elif name == 'docker':
                Path(command[command.index('--output') + 1]).write_bytes(b'offline image archive placeholder')
            elif name == 'syft':
                if fault == 'sbom-generation':
                    raise subprocess.CalledProcessError(2, command, self.sensitive, self.sensitive)
                private = Path(kwargs['cwd'])
                if fault == 'sbom-validation':
                    (private / 'sbom.syft.json').write_text(self.sensitive)
                else:
                    s.write_json(private / 'sbom.syft.json', sbom)
                s.write_json(private / 'sbom.spdx.json', {'spdxVersion': 'SPDX-2.3',
                             'SPDXID': 'SPDXRef-DOCUMENT', 'packages': [{'name': self.sensitive}]})
            elif name == 'grype':
                if command[1] == 'db':
                    if fault == 'grype-db-update':
                        raise subprocess.TimeoutExpired(command, 900, self.sensitive, self.sensitive)
                else:
                    if fault == 'grype-scan':
                        raise subprocess.CalledProcessError(2, command, self.sensitive, self.sensitive)
                    data = json.dumps(report).encode()
            else:
                raise AssertionError('unexpected tool in offline fixture')
            return subprocess.CompletedProcess(command, 0, stdout=data, stderr=b'')

        stdout, stderr = io.StringIO(), io.StringIO()
        output = root / 'output'
        with patch('container_acceptance.main', side_effect=lambda *_args, **_kwargs: events.append('container')) as container, \
                patch.object(s, 'inspect_image', return_value=metadata), \
                patch.object(s, 'unpack_image', side_effect=lambda _image, _metadata, private: private / 'image-files'), \
                patch.object(s.subprocess, 'run', side_effect=tool_run), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            previous_umask = os.umask(0o077)
            try:
                result = s.main(['candidate', 'odoo', str(tools), str(output)])
            finally:
                os.umask(previous_umask)
        container.assert_called_once_with('odoo', s.fixed_image('odoo'), expected_id=image_id)
        self.assertLess(events.index('container'), events.index('gitleaks:version')
                        if 'gitleaks:version' in events else len(events))
        return result, output, stdout.getvalue(), stderr.getvalue(), events

    def test_candidate_failure_boundaries_never_export_pass_receipt_or_continue(self):
        cases = (
            ('scanner-integrity', 'scanner-integrity', 'precondition'),
            ('source-secrets', 'source-secrets', 'tool-exit'),
            ('history-secrets', 'history-secrets', 'tool-exit'),
            ('image-secrets', 'image-secrets', 'secret-findings'),
            ('sbom-generation', 'sbom-generation', 'tool-exit'),
            ('sbom-validation', 'sbom-validation', 'invalid-json'),
            ('grype-db-update', 'grype-db-update', 'tool-timeout'),
            ('grype-scan', 'grype-scan', 'tool-exit'),
            ('grype-report', 'grype-report', 'grype-report-invalid'),
            ('grype-db-validation', 'grype-db-validation', 'grype-db-age'),
            ('grype-db-invalid', 'grype-db-validation', 'grype-db-invalid'),
            ('licenses', 'licenses', 'license-denied'),
            ('license-missing', 'licenses', 'license-missing'),
            ('cve-policy', 'cve-policy', 'cve-blocked'),
            ('evidence-secrets', 'evidence-secrets', 'secret-findings'),
        )
        for fault, stage, code in cases:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                result, output, stdout, stderr, events = self.candidate_fixture(Path(directory), fault)
                self.assertEqual(result, 1)
                self.assertFalse(output.exists())
                self.assertEqual(stdout, '')
                self.diagnostic(stderr, stage, code)
                self.assertNotIn(directory, stderr)
                if fault in ('scanner-integrity', 'source-secrets', 'history-secrets', 'image-secrets'):
                    self.assertNotIn('syft:scan', events)
                if fault in ('sbom-generation', 'sbom-validation'):
                    self.assertNotIn('grype:db', events)

    def test_offline_success_fixture_keeps_required_checks_and_evidence_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            result, output, stdout, stderr, events = self.candidate_fixture(Path(directory), None)
            self.assertEqual(result, 0)
            self.assertEqual(stderr, '')
            self.assertIn('PASS: exact tested candidate', stdout)
            self.assertEqual(s.read_json(output / 'scan-summary.json')['checks'], dict.fromkeys(s.CHECKS, 'pass'))
            s.verify_bundle(output, s.read_json(output / 'subject.json'))
            self.assertLess(events.index('syft:scan'), events.index('grype:db'))
            self.assertEqual(events.count('gitleaks:dir'), 3)  # source, all layers, retained evidence
            self.assertEqual(events.count('gitleaks:git'), 1)  # full history


if __name__ == '__main__':
    unittest.main()
