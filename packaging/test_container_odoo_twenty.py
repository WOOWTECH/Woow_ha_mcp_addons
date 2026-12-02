"""Exercise the twenty-account OCI probe's fixtures, protocol checks, failure paths and dispatch without Docker."""
import asyncio
from contextlib import ExitStack
import io
import json
from pathlib import Path
import secrets
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

import test_container_profiles as fixtures  # sets the checkout's core import path, as in the container tests
from test_container_profiles import Owners, temporary, layout_tree
import container_odoo_twenty as twenty
from mcp_admin_core import profiles, restore_lock
from mcp_admin_core.products import ProductStore

checks = twenty.checks


class FixtureTests(unittest.TestCase):
    def test_real_storage_primitives_build_nineteen_unique_extras(self):
        data = temporary(self) / 'mcp'
        store = ProductStore(data, 'odoo')
        default = store.update(connection={'url': 'http://backend.invalid', 'database': 'DUMMY',
                                           'username': 'DUMMY', 'password': 'DUMMY'})
        store.close()
        with patch.object(checks, 'os', Owners()):
            made = checks.create_profiles(SimpleNamespace(DATA=data, fixture_update=lambda: default), count=19)
        self.assertEqual([port for _, port in made], list(range(18000, 18019)))
        view = profiles.read_index(profiles.Layout(data).index)
        self.assertEqual(len(view.entries), 19)
        self.assertEqual([row.label for row in view.entries], list(checks.LABELS))
        found = checks.credentials(data, made)
        self.assertEqual(len(found), 20)
        self.assertEqual(len({value for _, _, token, child in found for value in (token, child)}), 40)
        for profile_id, _ in made:
            extra = ProductStore(profiles.Layout(data).profile(profile_id), 'odoo', existing_only=True)
            try:
                self.assertEqual(extra.load().connection, default.connection)
            finally:
                extra.close()

    def test_only_the_restore_record_may_exceed_one_mib(self):
        data = layout_tree(temporary(self))
        with patch.object(checks, 'os', Owners()):
            record = data / profiles.RESTORE_RECORD_NAME
            record.write_bytes(b' ' * restore_lock.RECORD_LIMIT)
            record.chmod(0o600)
            checks.tree_snapshot(data)
            state = data / 'state.json'
            state.write_bytes(b' ' * (checks.MAX_FILE_BYTES + 1))
            with self.assertRaisesRegex(AssertionError, 'oversize entry'):
                checks.tree_snapshot(data)


class RoutingTwentyTests(unittest.TestCase):
    def setUp(self):
        self.labels = ('default', *(f'{number:08x}' for number in range(1, 20)))
        self.tokens = {secrets.token_urlsafe(32): label for label in self.labels}
        self.child_tokens = {label: secrets.token_urlsafe(32) for label in self.labels}

    def test_all_twenty_protocol_peers_and_both_connection_methods_are_checked(self):
        fixtures.RoutingTests.check(self)
        self.assertEqual(self.left, {})

    def test_crossed_sessions_fail_and_every_opened_session_is_closed(self):
        with self.assertRaisesRegex(AssertionError, 'session served with the token of'):
            fixtures.RoutingTests.check(self, {'crosses sessions'})
        self.assertEqual(self.left, {})


class MemoryAndLogTests(unittest.TestCase):
    def test_cgroup_v2_and_v1_counters_are_read_and_four_gib_is_rejected(self):
        for version in (1, 2):
            with self.subTest(version=version):
                root = temporary(self)
                directory = root if version == 2 else root / 'memory'
                directory.mkdir(exist_ok=True)
                names = ('memory.max', 'memory.peak', 'memory.events') if version == 2 else (
                    'memory.limit_in_bytes', 'memory.max_usage_in_bytes', 'memory.oom_control')
                for name, value in zip(names, ('5368709120', '1610612736', 'oom_kill 0\n')):
                    (directory / name).write_text(value)
                self.assertEqual(twenty.memory_snapshot(root), {'limit_mib': 5120, 'peak_mib': 1536, 'oom_kill': 0})
                (directory / names[0]).write_text('4294967296')
                with self.assertRaisesRegex(AssertionError, '5 GiB'):
                    twenty.memory_snapshot(root)

    def test_logs_reject_every_token_child_token_and_profile_label_without_printing_it(self):
        found = [(str(i), 18000 + i, secrets.token_urlsafe(32), secrets.token_urlsafe(32)) for i in range(20)]
        twenty.check_private_log(io.BytesIO(b'profile 00000001 stopped'), found)
        for value in [v for _, _, token, child in found for v in (token, child)] + list(checks.LABELS):
            with self.assertRaisesRegex(AssertionError, '^profile credential or label exposed in runtime log$'):
                twenty.check_private_log(io.BytesIO(value.encode()), found)


class StageTests(unittest.TestCase):
    def run_stage(self, fault=None):
        created = [(f'{i:024x}', 18000 + i - 1) for i in range(1, 20)]
        found = [('default' if i == 0 else f'{i:08x}', 3000 if i == 0 else 17999 + i,
                  secrets.token_urlsafe(32), secrets.token_urlsafe(32)) for i in range(20)]
        pids = {port: i + 100 for i, (_, port, _, _) in enumerate(found)}
        process = Mock(**{'poll.return_value': None})
        probe = SimpleNamespace(APP='odoo', DATA=Path('/data/mcp'), start=Mock(return_value=process),
                                ready_listener=AsyncMock(), stop=Mock(), check_restore_log=Mock(),
                                restore_as_supervisor=Mock(return_value=(['state.json'], b'fixture')))
        picture = ({'state.json': {}}, b'index')
        values = [picture, ({}, b'changed') if fault == 'restart data' else picture]
        memory = {'limit_mib': 5120, 'peak_mib': 1400, 'oom_kill': 0}
        replacements = {
            'check_marker_ended': Mock(),
            'detect_as_runtime': Mock(return_value=checks.detected(False, twenty.restore_detect.CONSISTENT)),
            'create_profiles': Mock(return_value=created[:18] if fault == 'nineteen only' else created),
            'credentials': Mock(return_value=found), 'restore_picture': Mock(side_effect=values),
            'tree_snapshot': Mock(return_value={'state.json': ()}), 'check_revoked_restore': Mock(),
            'check_n8n_catalogs': Mock(),
            'profiles_up': AsyncMock(return_value=pids), 'check_refused': AsyncMock(),
            'child_ports': Mock(return_value=pids), 'stop_within': Mock(return_value=1),
        }
        with ExitStack() as stack:
            stack.enter_context(patch.multiple(checks, **replacements))
            ordinary = stack.enter_context(patch.object(twenty, 'ordinary_start', AsyncMock(return_value={
                'startup_seconds': 30, 'stop_seconds': 1})))
            stack.enter_context(patch.object(twenty, 'memory_snapshot', side_effect=[memory, {
                **memory, 'oom_kill': 1 if fault == 'oom' else 0}]))
            output = stack.enter_context(patch('builtins.print'))
            if fault:
                with self.assertRaises(AssertionError):
                    asyncio.run(twenty.stage(probe, 'client'))
                output.assert_not_called()
            else:
                asyncio.run(twenty.stage(probe, 'client'))
                report = json.loads(output.call_args.args[0].split(': ', 1)[1])
                self.assertEqual((report['accounts'], report['restore_revoked'], report['ha_e2e']), (20, 20, False))
                self.assertEqual([c.kwargs['kill_one'] for c in ordinary.await_args_list], [True, False])
                for call in ordinary.await_args_list:
                    self.assertEqual(len(call.args[2]), 19)
                    self.assertEqual(len(call.args[3]), 20)
                replacements['create_profiles'].assert_called_once_with(probe, count=19)
                replacements['check_refused'].assert_awaited_once_with('client', found, checks.initialize_message())
                self.assertEqual(len(probe.check_restore_log.call_args.kwargs['revoked']), 20)
                probe.stop.assert_not_called()
            replacements['check_n8n_catalogs'].assert_not_called()

    def test_twenty_accounts_restart_then_restore_with_all_old_credentials_refused(self):
        self.run_stage()

    def test_missing_account_changed_restart_data_and_oom_cannot_pass(self):
        for fault in ('nineteen only', 'restart data', 'oom'):
            with self.subTest(fault=fault):
                self.run_stage(fault)

    def test_existing_candidate_stage_dispatches_odoo_to_the_twenty_account_probe(self):
        probe = SimpleNamespace(APP='odoo')
        with patch.object(twenty, 'stage', AsyncMock()) as run:
            asyncio.run(checks.stage(probe, 'client'))
        run.assert_awaited_once_with(probe, 'client')

    def test_ordinary_start_preserves_tokens_and_closes_the_process_even_on_failure(self):
        found = [(str(i), 18000 + i, secrets.token_urlsafe(32), secrets.token_urlsafe(32)) for i in range(20)]
        pids = {port: i + 100 for i, (_, port, _, _) in enumerate(found)}
        for failure in (False, True):
            with self.subTest(failure=failure):
                process = Mock(**{'poll.return_value': None})
                probe = SimpleNamespace(DATA=Path('/data/mcp'), start=Mock(return_value=process),
                                        ready_listener=AsyncMock(), stop=Mock())
                with patch.multiple(checks, profiles_up=AsyncMock(return_value=pids),
                                    check_routing=AsyncMock(), check_child_bearers=AsyncMock(),
                                    check_resources=Mock(), child_ports=Mock(return_value=pids),
                                    kill_one=AsyncMock(return_value=pids),
                                    credentials=Mock(return_value=[] if failure else found),
                                    stop_within=Mock(return_value=1)):
                    if failure:
                        with self.assertRaisesRegex(AssertionError, 'changed profile credentials'):
                            asyncio.run(twenty.ordinary_start(probe, 'client', [], found, kill_one=True))
                        probe.stop.assert_called_once_with(process)
                    else:
                        result = asyncio.run(twenty.ordinary_start(probe, 'client', [], found, kill_one=True))
                        self.assertEqual(result['stop_seconds'], 1)
                        probe.stop.assert_not_called()


if __name__ == '__main__':
    unittest.main()
