"""Headscale's owned backend fixture and bind-address guard; the direct child bearer check (HM-06); the restore stage
(multi-profile HM-13a; its check after the boot guard, HM-13b; the two log lines of its start, HM-16); the mock address
of a switched-on product and the single-profile path every candidate runs unchanged (multi-profile HM-16). Without
Docker or root."""
import ast
import asyncio
import io
import json
import logging
import os
import secrets
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'packages/mcp-admin-core'), str(ROOT / 'apps/n8n')]
with patch.object(sys, 'argv', ['container_probe.py', 'headscale']):
    import container_probe as probe
from mcp_admin_core import features  # noqa: E402  (HM-16: the products whose child refuses a loopback backend)
from mcp_admin_core import restore_lock  # noqa: E402  (HM-16: the boot guard's own log lines)
from mcp_admin_core.products import ProductStore  # noqa: E402

RUNTIME = (10001, 10001)


class HeadscaleBackendTests(unittest.TestCase):
    def setUp(self):
        probe.CALLS.clear()
        probe.OFFLINE.clear()
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), probe.Backend)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = httpx.Client(trust_env=False)
        self.url = f'http://127.0.0.1:{self.server.server_port}/api/v1/health'

    def tearDown(self):
        self.client.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        probe.OFFLINE.clear()
        probe.CALLS.clear()

    def test_native_health_requires_key_and_returns_probe_shape(self):
        for headers in ({}, {'Authorization': 'Bearer wrong'}):
            self.assertEqual(self.client.get(self.url, headers=headers).status_code, 401)
        response = self.client.get(self.url, headers={'Authorization': 'Bearer DUMMY'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'databaseConnectivity': True})
        self.assertTrue(probe.probe_success('headscale', response.json()))
        self.assertEqual(self.client.get(self.url.replace('/health', '/node'),
                                         headers={'Authorization': 'Bearer DUMMY'}).status_code, 404)

    def test_offline_health_is_unavailable(self):
        probe.OFFLINE.set()
        self.assertEqual(self.client.get(self.url, headers={'Authorization': 'Bearer DUMMY'}).status_code, 503)

    def test_switched_odoo_outage_observes_actual_http_failure(self):
        probe.container_profiles.ODOO_OUTAGE_CHECKS.clear()
        self.addCleanup(probe.container_profiles.ODOO_OUTAGE_CHECKS.clear)
        probe.OFFLINE.set()
        with patch.object(probe, 'APP', 'odoo'), switched('odoo'):
            response = self.client.post(self.url.replace('/api/v1/health', '/xmlrpc/2/common'), content=b'')
        self.assertEqual(response.status_code, 503)
        self.assertEqual(len(probe.container_profiles.ODOO_OUTAGE_CHECKS), 1)
        self.assertIsInstance(probe.container_profiles.ODOO_OUTAGE_CHECKS[0], float)

    def test_headscale_requires_private_non_loopback_bind_address(self):
        with patch.object(probe.socket, 'gethostname', return_value='candidate'), \
             patch.object(probe.socket, 'gethostbyname', return_value='172.18.0.2'):
            self.assertEqual(probe.mock_bind_host('headscale'), '172.18.0.2')
        for address in ('127.0.0.1', '169.254.1.2', '100.64.0.1', '192.0.2.1'):
            with self.subTest(address=address), patch.object(probe.socket, 'gethostbyname', return_value=address):
                with self.assertRaises(AssertionError):
                    probe.mock_bind_host('headscale')
        with switched():  # HM-23: a product not switched on, whatever the repository switches on
            self.assertEqual(probe.mock_bind_host('emqx'), '127.0.0.1')


def switched(*products):
    """The product switch as an upgrade PR sets it (the repository keeps it empty), for this test only."""
    return patch.object(features, 'MULTI_PROFILE_PRODUCTS', frozenset(products))


class SwitchedOnMockBackendTests(unittest.TestCase):
    """Multi-profile HM-16 (HM-20 review MF-2; HM-20 left a tripwire here, now the rule itself): every child of a
    switched-on product (features.MULTI_PROFILE_PRODUCTS) refuses a loopback backend (WOOW_MCP_DENY_LOOPBACK=1), as
    Headscale's always does, so its mock backend listens where Headscale's does: on this container's private address on
    container_acceptance's one-use internal bridge (packaging/test_container_acceptance.py), never on 127.0.0.1; the
    test double tests/loopback_backends.py is in no image. Every product is checked switched on and off."""

    def test_a_switched_on_product_s_mock_listens_on_the_container_s_private_address(self):
        for app in sorted(features.KNOWN_PRODUCTS):
            with self.subTest(app=app), switched(app), patch.object(probe.socket, 'gethostname', return_value='candidate'), \
                    patch.object(probe.socket, 'gethostbyname', return_value='172.18.0.2'):
                self.assertEqual(probe.mock_bind_host(app), '172.18.0.2')
            for address in ('127.0.0.1', '169.254.1.2', '100.64.0.1', '192.0.2.1', '8.8.8.8'):
                with self.subTest(app=app, address=address), switched(app), \
                        patch.object(probe.socket, 'gethostbyname', return_value=address):
                    with self.assertRaises(AssertionError):
                        probe.mock_bind_host(app)

    def test_a_product_not_switched_on_keeps_its_mock_on_loopback_and_headscale_its_bridge(self):
        with switched(), patch.object(probe.socket, 'gethostname', return_value='candidate'), \
                patch.object(probe.socket, 'gethostbyname', return_value='172.18.0.2'):
            for app in sorted(features.KNOWN_PRODUCTS):
                with self.subTest(app=app):
                    self.assertEqual(probe.mock_bind_host(app), '172.18.0.2' if app == 'headscale' else '127.0.0.1')

    def test_the_repository_switch_decides_it(self):
        """What HM-20's tripwire guarded: a product an upgrade PR switches on gets the private address at once."""
        with patch.object(probe.socket, 'gethostname', return_value='candidate'), \
                patch.object(probe.socket, 'gethostbyname', return_value='172.18.0.2'):
            for app in sorted(features.KNOWN_PRODUCTS):
                with self.subTest(app=app):
                    private = app == 'headscale' or app in features.MULTI_PROFILE_PRODUCTS
                    self.assertEqual(probe.mock_bind_host(app), '172.18.0.2' if private else '127.0.0.1')


# The single-profile probe as reviewed: d922d3c is HM-13c's c5dd7d3 (claude-delivery 53ffe61 with HM-13b's restore
# check after the boot guard and HM-13c's restore notice) with HM-16's switched-on parts and HM-16's two deliberate
# changes of the single-profile path: the start after the restore stage's restore logs to a file that check_restore_log
# reads (573bb21, HM-13b review S-3), and check_restore_log refuses any other line of the boot guard (d922d3c, HM-16's
# second review). HM-16's provenance note lists each delta (sections 19 and 20). Before it: 573bb21, c5dd7d3 (HM-16
# merged with HM-13c), f4c7718 (HM-16 first). A slice that changes that path on purpose moves BASE to the commit its
# change is reviewed against, and says why in its provenance note. Both sides are compared without their switched-on
# parts (review MF-3).
BASE = 'd922d3c'
# The switched-on parts beyond BASE's, by kind ('branch': an `if ... features.enabled(...)` statement, which must hand
# over to container_profiles; 'container_profiles' and 'features': the two imports). BASE has HM-13b's (the
# features import, check_restored_start's branch) and HM-16's (the import of container_profiles and three branches
# handing over to it: mock_bind_host, fixture_snapshot, run). A slice that adds one for a switched-on product lists it.
# Release 44971234030: Odoo's switched-on two-failure outage contract.
# Both new branches delegate to container_profiles; the legacy path is unchanged.
# Owner decision 2026-11-24: a third, the longer wait for a switched-on product's two-check outage verdict
# (container_profiles.wait_unready); the statements of the product that is not switched on stay BASE's.
# Release train B, 2026-11-25: a fourth, the denial checks' wait for the gateway's own backend check
# (container_profiles.after_backend_check): Headscale's candidate failed "unknown tool: backend contacted" when that
# check, which a switched-on product's monitor also makes as its child first answers, fell in a denial window.
ADDED_BEYOND_BASE = ('branch', 'branch', 'branch', 'branch')


def is_switched_on_branch(node):
    return isinstance(node, ast.If) and any(
        isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == 'enabled'
        and isinstance(call.func.value, ast.Name) and call.func.value.id == 'features' for call in ast.walk(node.test))


class WithoutSwitchedOnAdditions(ast.NodeTransformer):
    """The probe module without its switched-on parts: the imports of features and container_profiles, and every `if`
    statement whose test calls features.enabled, wherever it stands. removed: [(kind, the node)] of each."""

    def __init__(self):
        self.removed = []

    def drop(self, kind, node):
        self.removed.append((kind, node))

    def visit_If(self, node):
        if is_switched_on_branch(node):
            return self.drop('branch', node)
        return self.generic_visit(node)

    def visit_Import(self, node):
        if [alias.name for alias in node.names] == ['container_profiles']:
            return self.drop('container_profiles', node)
        return node

    def visit_ImportFrom(self, node):
        if node.module == 'mcp_admin_core' and [alias.name for alias in node.names] == ['features']:
            return self.drop('features', node)
        return node


def without_switched_on_parts(source):
    """(the module's AST without its switched-on parts, {ast.dump of a removed part: (kind, node, how many)})."""
    tree = ast.parse(source)
    stripping = WithoutSwitchedOnAdditions()
    stripping.visit(tree)
    parts = {}
    for kind, node in stripping.removed:
        dump = ast.dump(node)
        parts[dump] = (kind, node, parts.get(dump, (None, None, 0))[2] + 1)
    return tree, parts


def hands_over_to_container_profiles(node):
    return any(isinstance(name, ast.Name) and name.id == 'container_profiles' for name in ast.walk(node))


def base_source():
    """BASE's packaging/container_probe.py (the CI's checkout has the whole history)."""
    return subprocess.run(['git', '-c', f'safe.directory={ROOT}', '-C', str(ROOT), 'show',
                           f'{BASE}:packaging/container_probe.py'], capture_output=True, text=True, check=True).stdout


class SingleProfilePathTests(unittest.TestCase):
    """Multi-profile HM-16 (plan 12.3 HM-16 acceptance: the single-profile probe path does not change): a product that
    is not switched on runs BASE's probe statement for statement; the switched-on additions are only guarded
    branches, the stage call last."""

    def test_without_the_switched_on_branches_the_probe_is_the_reviewed_one(self):
        base_tree, base_parts = without_switched_on_parts(base_source())
        tree, parts = without_switched_on_parts(Path(probe.__file__).read_text())
        self.assertEqual(ast.dump(tree), ast.dump(base_tree))  # every other statement as BASE has it
        # every switched-on part BASE has is still here, unchanged
        self.assertEqual({dump: count for dump, (_, _, count) in base_parts.items()
                          if parts.get(dump, (None, None, 0))[2] < count}, {})
        added = [(kind, node) for dump, (kind, node, count) in parts.items()
                 for _ in range(count - base_parts.get(dump, (None, None, 0))[2])]
        self.assertEqual(sorted(kind for kind, _ in added), sorted(ADDED_BEYOND_BASE))
        self.assertTrue(all(hands_over_to_container_profiles(node) for kind, node in added if kind == 'branch'))

    def test_base_s_switched_on_parts_are_hm13b_s_and_hm16_s(self):
        """What BASE itself has beyond its single-profile path: HM-13b's features import and check_restored_start's
        branch (the one that does not hand over to container_profiles), HM-16's import of container_profiles and its
        three branches, each handing over to it."""
        stripping = WithoutSwitchedOnAdditions()
        stripping.visit(ast.parse(base_source()))
        self.assertEqual(sorted(kind for kind, _ in stripping.removed),
                         ['branch', 'branch', 'branch', 'branch', 'container_profiles', 'features'])
        self.assertEqual(sorted(hands_over_to_container_profiles(node) for kind, node in stripping.removed
                                if kind == 'branch'), [False, True, True, True])

    def test_the_backend_check_wait_stands_right_before_the_denial_checks(self):
        """Release train B (2026-11-25): the branch is the statement just before the denial checks, hands over to
        container_profiles and does nothing else."""
        run = next(node for node in ast.parse(Path(probe.__file__).read_text()).body
                   if isinstance(node, ast.AsyncFunctionDef) and node.name == 'run')
        client = next(node for node in ast.walk(run) if isinstance(node, ast.AsyncWith)
                      and ast.unparse(node.items[0].context_expr).startswith('httpx.AsyncClient'))
        index = next(i for i, statement in enumerate(client.body) if ast.unparse(statement).startswith('await assert_denials('))
        wait = client.body[index - 1]
        self.assertTrue(is_switched_on_branch(wait))
        self.assertEqual(ast.unparse(wait.test), 'features.enabled(APP)')
        self.assertEqual([ast.unparse(statement) for statement in wait.body],
                         ['await container_profiles.after_backend_check(sys.modules[__name__])'])
        self.assertEqual(wait.orelse, [])

    def test_the_stage_runs_last_and_only_switched_on(self):
        run = next(node for node in ast.parse(Path(probe.__file__).read_text()).body
                   if isinstance(node, ast.AsyncFunctionDef) and node.name == 'run')
        branches = [node for node in ast.walk(run) if is_switched_on_branch(node)]
        self.assertEqual(len(branches), 4)  # the backend check wait, Odoo outage, the switched-on outage wait, the stage
        branch = branches[-1]
        self.assertEqual(ast.unparse(branch.test), 'features.enabled(APP)')
        self.assertEqual([ast.unparse(statement) for statement in branch.body],
                         ['await container_profiles.stage(sys.modules[__name__], client)'])
        client = next(node for node in ast.walk(run) if isinstance(node, ast.AsyncWith)
                      and ast.unparse(node.items[0].context_expr).startswith('httpx.AsyncClient'))
        self.assertIs(client.body[-1], branch)  # after the last stop of the single-profile path


class FixtureSnapshotTests(unittest.TestCase):
    """fixture_snapshot (C4-SF-5): only a switched-on product's /data/mcp may hold the multi-profile layout."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.data = Path(temporary.name) / 'mcp'
        self.data.mkdir(mode=0o700)
        self.data.chmod(0o700)
        for name in ('state.json', '.writer.lock'):
            (self.data / name).write_bytes(b'{"fixture": true}')
            (self.data / name).chmod(0o600)
        patcher = patch.object(probe, 'DATA', self.data)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_product_not_switched_on_keeps_today_s_bounded_regular_files(self):
        with switched():
            found = probe.fixture_snapshot()
            self.assertEqual(sorted(found), ['.writer.lock', 'state.json'])
            self.assertEqual(len(found['state.json']), 8)
            (self.data / 'profiles').mkdir()
            with self.assertRaises(AssertionError):
                probe.fixture_snapshot()
            (self.data / 'profiles').rmdir()
            for number in range(15):
                (self.data / f'extra-{number}').write_bytes(b'')
            with self.assertRaises(AssertionError):
                probe.fixture_snapshot()

    def test_a_switched_on_product_s_is_the_layout_s_tree(self):
        with switched(probe.APP), patch.object(probe.container_profiles, 'tree_snapshot', return_value={'x': 1}) as tree:
            self.assertEqual(probe.fixture_snapshot(), {'x': 1})
        tree.assert_called_once_with(self.data)


CHILD_TOKEN = 'C' * 43  # tests/fixtures/owner_defaults/README.md: a child token in test data
INITIALIZE = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
    'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'container-mock', 'version': '1'}}}


class FakeChild(BaseHTTPRequestHandler):
    """A child on a private port (never 3000): serves only Bearer CHILD_TOKEN unless a fault is set."""
    fault = None
    seen = []

    def log_message(self, *args):
        pass

    def served(self):
        value = self.headers.get('Authorization')
        if self.fault == 'open':
            return True
        if self.fault == 'any bearer':
            return value is not None and value.startswith('Bearer ') and len(value) == len('Bearer ') + 43
        return value == 'Bearer ' + CHILD_TOKEN and self.fault != 'refuses its own'

    def answer(self, status, data=b'', headers=()):
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        message = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        own = self.headers.get('Authorization') == 'Bearer ' + CHILD_TOKEN
        FakeChild.seen.append(('POST', own, self.headers.get('Authorization') is None))
        if not self.served():
            self.answer(401, headers=[('WWW-Authenticate', 'Bearer')])
            return
        reply = {'jsonrpc': '2.0', 'id': message['id'], 'result': {'protocolVersion': '2025-03-26', 'capabilities': {},
                                                                  'serverInfo': {'name': 'fake', 'version': '0'}}}
        self.answer(200, json.dumps(reply).encode(),
                    [('Content-Type', 'application/json'), ('Mcp-Session-Id', 'fake-1')])

    def do_DELETE(self):
        own = self.headers.get('Authorization') == 'Bearer ' + CHILD_TOKEN
        FakeChild.seen.append(('DELETE', own, self.headers.get('Mcp-Session-Id'),
                               self.headers.get('MCP-Protocol-Version')))
        if not self.served():
            self.answer(401)
        else:
            self.answer(404 if self.fault == 'keeps the session' else 200)


class ChildBearerCheckTests(unittest.TestCase):
    """assert_child_bearer, the container probe's direct check of the child on 3000 (here: a fake on a private port)."""

    def setUp(self):
        FakeChild.fault = None
        FakeChild.seen = []
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), FakeChild)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/mcp'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def check(self):
        async def run():
            async with httpx.AsyncClient(trust_env=False, timeout=10) as client:
                await probe.assert_child_bearer(client, CHILD_TOKEN, INITIALIZE, url=self.url)
        asyncio.run(run())

    def test_a_child_serving_only_its_own_bearer_passes(self):
        self.assertEqual(probe.CHILD, 'http://127.0.0.1:3000/mcp')
        self.check()
        # No bearer, another token of the same form, the own one; then the session it opened is ended.
        self.assertEqual(FakeChild.seen, [('POST', False, True), ('POST', False, False), ('POST', True, False),
                                          ('DELETE', True, 'fake-1', '2025-03-26')])

    def test_any_other_child_fails_without_showing_the_token(self):
        for fault, message in (('open', 'child served without its bearer'),
                               ('any bearer', 'child served without its bearer'),
                               ('refuses its own', 'child refused its own bearer'),
                               ('keeps the session', 'child kept the session it opened')):
            with self.subTest(fault=fault):
                FakeChild.fault = fault
                with self.assertRaises(AssertionError) as failed:
                    self.check()
                self.assertEqual(str(failed.exception), message)  # a fixed message: never a token


class Seen:
    """A stat result with the owner Owners records."""

    def __init__(self, info, owner):
        self._info = info
        self.st_uid, self.st_gid = owner

    def __getattr__(self, name):
        return getattr(self._info, name)


class Owners:
    """container_probe's os module without root: chown only changes this map, (st_dev, st_ino) -> owner, and lstat
    reports it; an inode not in it is the runtime user's, as the probe's fixture leaves every entry."""

    def __init__(self):
        self.owners = {}

    def __getattr__(self, name):
        return getattr(os, name)

    def chown(self, path, uid, gid):
        info = os.lstat(path)
        self.owners[(info.st_dev, info.st_ino)] = (uid, gid)

    def lstat(self, path):
        info = os.lstat(path)
        return Seen(info, self.owners.get((info.st_dev, info.st_ino), RUNTIME))


class RestoreStageTests(unittest.TestCase):
    """The restore stage that runs in every release's container acceptance. tests/test_restore_detection.py runs it
    against the real entrypoint as well (unprivileged, and as root in the CI)."""

    def fixture(self):
        """/data/mcp as the first, unconfigured start leaves it: the runtime user's state.json and .writer.lock."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        data = Path(temporary.name) / 'mcp'
        data.mkdir(mode=0o700)
        data.chmod(0o700)  # no setgid bit from a setgid TMPDIR
        for name, content in (('state.json', b'{"fixture": true}'), ('.writer.lock', b'')):
            (data / name).write_bytes(content)
            (data / name).chmod(0o600)
        return data

    def setUp(self):
        self.data = self.fixture()
        self.os = Owners()
        # HM-26: the probe's app (Headscale) as a release that does not switch it on: every product off, whatever the
        # repository switches on (tests/switch_modes.py's rule); a test that needs it on switches it on itself.
        for patcher in (patch.object(probe, 'DATA', self.data), patch.object(probe, 'os', self.os), switched()):
            patcher.start()
            self.addCleanup(patcher.stop)

    def owner(self, path):
        info = path.lstat()
        return self.os.owners.get((info.st_dev, info.st_ino), RUNTIME)

    def test_a_restore_gives_every_entry_to_root_while_stopped(self):
        (self.data / 'child').mkdir(mode=0o700)
        (self.data / 'child' / 'leftover').write_bytes(b'')
        restored, state = probe.restore_as_supervisor()
        self.assertEqual(restored, ['.writer.lock', 'child', 'child/leftover', 'state.json'])
        self.assertEqual(state, b'{"fixture": true}')
        entries = [self.data, *self.data.rglob('*')]
        self.assertEqual({self.owner(path) for path in entries}, {(0, 0)})
        self.assertEqual({str(path.relative_to(self.data)): stat.S_IMODE(path.lstat().st_mode) for path in entries},
                         {'.': 0o700, '.writer.lock': 0o644, 'child': 0o755, 'child/leftover': 0o644,
                          'state.json': 0o644})

    def test_a_restore_refuses_what_the_fixture_never_holds_before_changing_anything(self):
        for unexpected in ('a link', 'a second link', 'a marker'):
            with self.subTest(unexpected=unexpected):
                path = self.data / (probe.MARKER if unexpected == 'a marker' else 'extra')
                if unexpected == 'a link':
                    path.symlink_to('state.json')
                elif unexpected == 'a second link':
                    os.link(self.data / 'state.json', path)
                else:
                    path.write_bytes(b'')
                with self.assertRaises(AssertionError):
                    probe.restore_as_supervisor()
                self.assertEqual(self.os.owners, {})
                self.assertEqual(stat.S_IMODE((self.data / 'state.json').lstat().st_mode), 0o600)
                path.unlink()

    def repaired(self, data):
        """data restored, then as the start leaves it: every entry the runtime user's again (the entrypoint), the
        marker gone and the panel's restore notice saved (the boot guard, HM-13b, HM-13c: no switch, no profile
        data)."""
        restored, state = probe.restore_as_supervisor()
        self.os.owners.clear()
        for name in restored:
            (data / name).chmod(0o600)
        (data / probe.RESTORE_NOTICE_NAME).write_bytes(b'')
        (data / probe.RESTORE_NOTICE_NAME).chmod(0o600)
        return restored, state

    def test_the_check_after_the_restore_start_passes_a_repaired_restore(self):
        probe.check_restored_start(*self.repaired(self.data))

    def test_a_switched_on_candidate_keeps_its_sentinel_and_gets_a_restore_record(self):
        restored, state = self.repaired(self.data)
        for name in (probe.SENTINEL_NAME, probe.INSTANCE_RECORD_NAME, probe.RESTORE_RECORD_NAME):
            (self.data / name).write_bytes(b'')
            (self.data / name).chmod(0o600)
        with patch.object(probe.features, 'MULTI_PROFILE_PRODUCTS', frozenset({probe.APP})):
            probe.check_restored_start(restored, state)
        with self.assertRaises(AssertionError):
            probe.check_restored_start(restored, state)

    def test_a_switched_on_candidate_needs_each_of_them_private(self):
        # HM-13c: the restore notice too (no profile data: the token is kept)
        names = (probe.SENTINEL_NAME, probe.INSTANCE_RECORD_NAME, probe.RESTORE_RECORD_NAME, probe.RESTORE_NOTICE_NAME)
        changes = {'missing': lambda path: path.unlink(), 'readable': lambda path: path.chmod(0o644),
                   'root-owned': lambda path: self.os.chown(path, 0, 0), 'a directory': lambda path: (
                       path.unlink(), path.mkdir(mode=0o700))}
        for name in names:
            for label, change in changes.items():
                with self.subTest(name=name, change=label), patch.object(probe, 'DATA', self.fixture()) as data:
                    restored, state = self.repaired(data)
                    for each in names:
                        (data / each).write_bytes(b'')
                        (data / each).chmod(0o600)
                    change(data / name)
                    with patch.object(probe.features, 'MULTI_PROFILE_PRODUCTS', frozenset({probe.APP})):
                        with self.assertRaises(AssertionError):
                            probe.check_restored_start(restored, state)

    def test_the_check_after_the_restore_start_needs_the_repair_and_the_guard(self):
        def made(name):
            return lambda data: ((data / name).write_bytes(b''), (data / name).chmod(0o600))
        notice = probe.RESTORE_NOTICE_NAME
        changes = {
            'the marker left': made(probe.MARKER),
            'no restore notice (HM-13c)': lambda data: (data / notice).unlink(),
            'a restore notice others can read': lambda data: (data / notice).chmod(0o644),
            'a root-owned restore notice': lambda data: self.os.chown(data / notice, 0, 0),
            'a restore notice that is a directory': lambda data: ((data / notice).unlink(),
                                                                  (data / notice).mkdir(mode=0o700)),
            'a sentinel without the switch': made(probe.SENTINEL_NAME),
            'a sentinel record without the switch': made(probe.INSTANCE_RECORD_NAME),
            'a restore record without the switch': made(probe.RESTORE_RECORD_NAME),
            'a restored entry still root-owned': lambda data: self.os.chown(data / '.writer.lock', 0, 0),
            'a restored entry still 0644': lambda data: (data / 'state.json').chmod(0o644),
            'a rewritten state': lambda data: (data / 'state.json').write_bytes(b'{"fixture": false}'),
        }
        for label, change in changes.items():
            with self.subTest(label=label), patch.object(probe, 'DATA', self.fixture()) as data:
                restored, state = self.repaired(data)
                change(data)
                with self.assertRaises(AssertionError):
                    probe.check_restored_start(restored, state)

    def stage(self, check=None, exited=False, logged=None):
        events = []
        process = Mock(**{'poll.return_value': 1 if exited else None})

        async def ready(client, running):
            events.append(('ready', client, running))

        def restore():
            events.append('restore')
            return ['state.json'], b'S'

        def checked(*args):
            events.append(('check', *args))
            if check:
                raise check

        def started(log=None):
            events.append(('start', log))
            return process

        def read(log, entries, revoked=()):
            events.append(('log', log, entries, tuple(revoked), log.closed))
            if logged:
                raise logged
        with patch.object(probe, 'restore_as_supervisor', restore), patch.object(probe, 'start', started), \
             patch.object(probe, 'ready_listener', ready), patch.object(probe, 'check_restored_start', checked), \
             patch.object(probe, 'check_restore_log', read), \
             patch.object(probe, 'stop', lambda running: events.append(('stop', running))):
            try:
                asyncio.run(probe.restored_start('client'))
            except AssertionError:
                events.append('failed')
        return events, process

    def test_the_restore_happens_while_stopped_then_the_start_is_checked_and_stopped(self):
        """HM-16 (HM-13b review S-3): the start's stderr goes to a file of its own, read back once it stopped (one
        restored entry and the marker: 2), then closed: the file had no name and is gone."""
        events, process = self.stage()
        log = events[1][1]
        self.assertTrue(callable(getattr(log, 'fileno', None)))
        self.assertEqual(events, ['restore', ('start', log), ('ready', 'client', process),
                                  ('check', ['state.json'], b'S'), ('stop', process), ('log', log, 2, (), False)])
        self.assertTrue(log.closed)

    def test_a_failed_check_still_stops_the_runtime_and_fails(self):
        events, process = self.stage(check=AssertionError('restore marker left'))
        self.assertEqual(events[-2:], [('stop', process), 'failed'])
        self.assertNotIn('log', [event[0] for event in events if isinstance(event, tuple)])  # never read, gone
        self.assertTrue(events[1][1].closed)
        events, process = self.stage(check=AssertionError('restore marker left'), exited=True)
        self.assertNotIn(('stop', process), events)  # an exited runtime has nothing to stop
        self.assertEqual(events[-1], 'failed')

    def test_a_start_that_did_not_say_both_lines_fails_once_stopped(self):
        events, process = self.stage(logged=AssertionError('the restore repair not logged once'))
        self.assertEqual([event[0] if isinstance(event, tuple) else event for event in events[-3:]],
                         ['stop', 'log', 'failed'])
        self.assertTrue(events[1][1].closed)

    def test_every_container_acceptance_runs_the_restore_stage_before_configuring(self):
        # The probe is only run for real by the builder: pin where run() takes the stage, by its source.
        run = next(node for node in ast.parse(Path(probe.__file__).read_text()).body
                   if isinstance(node, ast.AsyncFunctionDef) and node.name == 'run')
        named = (node for node in ast.walk(run) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name))
        calls = sorted(named, key=lambda node: (node.lineno, node.col_offset))
        names = [node.func.id for node in calls]
        self.assertEqual(names.count('restored_start'), 1)
        self.assertLess(names.index('stop'), names.index('restored_start'))
        self.assertLess(names.index('restored_start'), names.index('fixture_update'))
        awaited = [node.value for node in ast.walk(run) if isinstance(node, ast.Await)]
        self.assertIn(calls[names.index('restored_start')], awaited)


class StartTests(unittest.TestCase):
    """start(): the runtime's stdout is always dropped, and its stderr unless a log file is given (HM-16)."""

    def test_stderr_goes_to_the_log_only_when_one_is_given(self):
        calls = []
        with patch.object(probe.subprocess, 'Popen', lambda *args, **kwargs: calls.append((args, kwargs))), \
                tempfile.TemporaryFile() as log:
            probe.start()
            probe.start(log)
        argv = (['/usr/local/bin/python', '/opt/woow/packaging/entrypoint.py', probe.APP],)
        self.assertEqual(calls, [(argv, {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}),
                                 (argv, {'stdout': subprocess.DEVNULL, 'stderr': log})])


KEPT, REVOKED_NOTICE = restore_lock.KEPT_NOTICE, restore_lock.REVOKED_NOTICE


class RestoreLogTests(unittest.TestCase):
    """check_restore_log (HM-16; HM-13b review S-3): what the start after a restore said, read back once it stopped:
    the entrypoint's repair once with its count, the boot guard's notice once and the other never, a REVOKED line once
    for each revoked profile and for no other, and no other line of the guard (HM-16's second review). Never a line of
    the log in a message."""

    def log(self, *lines):
        log = tempfile.TemporaryFile()
        self.addCleanup(log.close)
        log.write(''.join(line + '\n' for line in lines).encode())
        return log

    def fails(self, lines, entries, revoked=()):
        secret = secrets.token_urlsafe(32)  # a child's line with a token in it
        with self.assertRaises(AssertionError) as failed:
            probe.check_restore_log(self.log(*lines, 'child: ' + secret), entries, revoked)
        self.assertNotIn(secret, str(failed.exception))
        return str(failed.exception)

    def test_a_restore_without_profile_data_says_the_repair_and_the_kept_token_once(self):
        probe.check_restore_log(self.log('child: starting', probe.REOWNED % 5, KEPT, 'child: ready'), 5)

    def test_any_other_word_of_a_restore_without_profile_data_fails(self):
        repair = probe.REOWNED % 5
        for label, lines in {'no repair line': [KEPT], 'the repair line twice': [repair, repair, KEPT],
                             'another count': [probe.REOWNED % 4, KEPT], 'no notice': [repair],
                             'the notice twice': [repair, KEPT, KEPT], 'the revoked notice too': [repair, KEPT,
                                                                                                  REVOKED_NOTICE],
                             'the revoked notice instead': [repair, REVOKED_NOTICE],
                             'a profile said revoked': [repair, KEPT, restore_lock.REVOKED % 'default']}.items():
            with self.subTest(label=label):
                self.fails(lines, 5)

    def test_a_restore_with_profile_data_says_each_profile_revoked_and_the_notice_once(self):
        revoked = ['default', 'aaaaaaaa', 'bbbbbbbb']
        said = [restore_lock.REVOKED % label for label in revoked]
        probe.check_restore_log(self.log(probe.REOWNED % 21, said[2], said[0], said[1], REVOKED_NOTICE), 21, revoked)

    def test_any_other_word_of_a_restore_with_profile_data_fails(self):
        revoked = ['default', 'aaaaaaaa', 'bbbbbbbb']
        repair, said = probe.REOWNED % 21, [restore_lock.REVOKED % label for label in revoked]
        for label, lines in {'a profile not said revoked': [repair, *said[:2], REVOKED_NOTICE],
                             'another profile said revoked': [repair, *said, restore_lock.REVOKED % 'cccccccc',
                                                              REVOKED_NOTICE],
                             'a profile said revoked twice': [repair, *said, said[1], REVOKED_NOTICE],
                             'no notice': [repair, *said], 'the notice twice': [repair, *said, REVOKED_NOTICE,
                                                                                REVOKED_NOTICE],
                             'the kept notice instead': [repair, *said, KEPT],
                             'the kept notice too': [repair, *said, KEPT, REVOKED_NOTICE],
                             'no repair line': [*said, REVOKED_NOTICE]}.items():
            with self.subTest(label=label):
                self.fails(lines, 21, revoked)

    def test_any_other_line_of_the_boot_guard_fails(self):
        """HM-16's second review: a restore the guard finished says its notice and the revoked profiles, nothing else
        of the guard's; any other of its lines fails, whatever another check of the stage would catch too."""
        repair, revoked = probe.REOWNED % 21, ['default', 'aaaaaaaa', 'bbbbbbbb']
        said = [restore_lock.REVOKED % label for label in revoked]
        others = [restore_lock.SET_ASIDE % ('x', 'y'), restore_lock.SET_ASIDE_IN_PROFILE % ('aaaaaaaa', 'x', 'y'),
                  restore_lock.QUARANTINED % 'cccccccc', restore_lock.NOT_REVOKED % ('cccccccc', 'OSError'),
                  restore_lock.NOT_ARCHIVED % 'aaaaaaaa', restore_lock.NOTICE_NOT_REMOVED,
                  restore_lock.MARKER_LEFT % 'ENOSPC', restore_lock.UNFINISHED % 'the check did not pass',
                  restore_lock.DORMANT_NOTICE % 2, restore_lock.REVOKE_ALL_NOTICE, restore_lock.RECORD_KEPT,
                  # HM-27: the two lines a _Sweep.archive call is given, the receipts beside the index or beside the
                  # add-on's Origin policy not archived (the guard then stops: nothing is served)
                  restore_lock.INDEX_NOT_ARCHIVED, restore_lock.ORIGIN_NOT_ARCHIVED]
        for line in others:
            with self.subTest(line=line):
                self.assertEqual(self.fails([repair, KEPT, line], 21), 'another line of the boot guard')
                self.assertEqual(self.fails([repair, *said, REVOKED_NOTICE, line], 21, revoked),
                                 'another line of the boot guard')

    def test_every_line_the_boot_guard_logs_starts_with_guard(self):
        """check_restore_log tells the guard's lines by GUARD: every line restore_lock logs (the first argument of a
        logger call, the third of a _Sweep._fail call, and since HM-27 the line a _Sweep.archive call is given or
        its default) names one of its constants, and each of them starts with it."""
        def names(line):
            if isinstance(line, ast.IfExp):  # REVOKED_NOTICE if revoke_default else KEPT_NOTICE
                return names(line.body) | names(line.orelse)
            self.assertIsInstance(line, ast.Name)
            return {line.id}
        named = set()
        for node in ast.walk(ast.parse(Path(restore_lock.__file__).read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                called = ast.unparse(node.func)
                if called.startswith('logger.'):
                    named |= names(node.args[0])
                elif called == 'self._fail':
                    named |= names(node.args[2])
                elif node.func.attr == 'archive':  # HM-27: what it fails with is its fourth argument (line)
                    for given in [*node.args[3:], *(word.value for word in node.keywords if word.arg == 'line')]:
                        named |= names(given)
            elif isinstance(node, ast.FunctionDef) and node.name == 'archive':
                for default in node.args.defaults:  # line's default: the receipts beside the index
                    named |= names(default)
        self.assertEqual(named - set(vars(restore_lock)), {'line'})  # _fail's own call logs the line it is given
        named.discard('line')
        self.assertLessEqual({'KEPT_NOTICE', 'REVOKED_NOTICE', 'REVOKED', 'SET_ASIDE', 'UNFINISHED',
                              'INDEX_NOT_ARCHIVED', 'ORIGIN_NOT_ARCHIVED'}, named)
        for name in sorted(named):
            with self.subTest(name=name):
                self.assertTrue(getattr(restore_lock, name).startswith(probe.GUARD))

    def test_the_messages_name_what_is_missing(self):
        self.assertEqual(self.fails([KEPT], 5), 'the restore repair not logged once')
        self.assertEqual(self.fails([probe.REOWNED % 5], 5), "the boot guard's notice not logged once")
        self.assertEqual(self.fails([probe.REOWNED % 5, REVOKED_NOTICE], 5, ['default']),
                         'the revoked profiles not logged once each')

    def test_the_repair_line_is_the_entrypoint_s(self):
        """packaging/entrypoint.py prints it (prepare_data; tests/test_restore_detection.py checks the real output, as
        root in the CI); the probe keeps the one copy, so a change of the text has to change both."""
        source = (ROOT / 'packaging/entrypoint.py').read_text()
        self.assertIn(f'print({probe.REOWNED!r} % repaired, file=sys.stderr, flush=True)', source)


def guard_lines(run):
    """What the boot guard logs while run() runs, as the add-on's stderr shows it: the management process configures
    no logging before the guard, so logging's last resort writes each message alone on its line (this handler has its
    format: no formatter)."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    logger = logging.getLogger(restore_lock.__name__)
    logger.addHandler(handler)
    try:
        run()
    finally:
        logger.removeHandler(handler)
    return stream.getvalue()


class GuardLogTests(unittest.TestCase):
    """The probe's expectation against the real boot guard (HM-13b, HM-13c, HM-27), not a copy of its strings: what
    restore_lock.guard logs at the start after a restore of an installation without profile data, behind the
    entrypoint's line, passes check_restore_log (the restore with profile data:
    packaging/test_container_profiles.py)."""

    def test_a_restore_without_profile_data_passes(self):
        from mcp_admin_core import restore_detect
        for enabled in (False, True):  # not switched on (every product today), and a switched-on candidate
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as directory:
                data = Path(directory) / 'mcp'
                ProductStore(data, 'emqx').close()
                if enabled:  # the first switched-on start made the sentinel; the restore changed its ctime
                    restore_detect.detect(data, enabled=True)
                    (data / probe.SENTINEL_NAME).chmod(0o644)
                    (data / probe.SENTINEL_NAME).chmod(0o600)
                restored = [path for path in data.rglob('*')]
                (data / probe.MARKER).write_bytes(b'')  # the entrypoint's, saved before its repair
                store = ProductStore(data, 'emqx')
                try:
                    said = guard_lines(lambda: restore_lock.guard(store, 'emqx', enabled=enabled))
                finally:
                    store.close()
                self.assertFalse(os.path.lexists(data / probe.MARKER))
                with tempfile.TemporaryFile() as log:
                    log.write((probe.REOWNED % (len(restored) + 1) + '\n' + said).encode())
                    probe.check_restore_log(log, len(restored) + 1)
                    with self.assertRaises(AssertionError):
                        probe.check_restore_log(log, len(restored) + 1, revoked=['default'])

    def test_a_switched_on_restore_with_a_saved_origin_policy_passes(self):
        """HM-16 stacked on HM-27: the panel of a switched-on product saved the add-on's Origin policy before the
        backup. At the start after the restore the real guard leaves the policy as it came back and archives the
        receipts of its saves as the index's, and says nothing more than its notice: check_restore_log passes, and
        what it leaves is the layout's (container_profiles.tree_snapshot, a switched-on product's fixture_snapshot)."""
        from mcp_admin_core import operations, origin_policy, profiles, restore_detect
        saved_policy = b'{"version":1,"mode":"enforce","allowed_origins":["https://claude.ai"]}'
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'mcp'
            ProductStore(data, 'emqx').close()
            restore_detect.detect(data, enabled=True)  # the first switched-on start made the sentinel
            policy = profiles.Layout(data).origin_policy
            policy.write_bytes(saved_policy)
            policy.chmod(0o600)
            journal = operations.OperationJournal(policy, results=origin_policy.RESULTS)
            save = f'{int(time.time() * 1000)}.{secrets.token_hex(12)}'  # the save's operation id
            document, _, fingerprint = journal.inspect(save, origin_policy.KIND, 'probe-tester')
            journal.begin(save, document, origin_policy.KIND, 'probe-tester', fingerprint)
            journal.complete(save, document)
            (data / probe.SENTINEL_NAME).chmod(0o644)  # the restore changed the sentinel's ctime
            (data / probe.SENTINEL_NAME).chmod(0o600)
            restored = [path for path in data.rglob('*')]
            (data / probe.MARKER).write_bytes(b'')  # the entrypoint's, saved before its repair
            store = ProductStore(data, 'emqx')
            try:
                said = guard_lines(lambda: restore_lock.guard(store, 'emqx', enabled=True))
            finally:
                store.close()
            self.assertEqual(policy.read_bytes(), saved_policy)
            archive = data / probe.container_profiles.ORIGIN_JOURNAL_ARCHIVE
            self.assertEqual(list(json.loads(archive.read_bytes())['receipts']), [save])
            with tempfile.TemporaryFile() as log:
                log.write((probe.REOWNED % (len(restored) + 1) + '\n' + said).encode())
                probe.check_restore_log(log, len(restored) + 1)
            with patch.object(probe.container_profiles, 'os', Owners()):  # the runtime user's, as repaired
                left = probe.container_profiles.tree_snapshot(data)
            self.assertLessEqual({profiles.ORIGIN_POLICY_NAME, profiles.ORIGIN_POLICY_OPERATIONS_NAME, archive.name},
                                 set(left))




class OutageWaitTests(unittest.TestCase):
    """The wait for the 503 after the mock backend goes offline. A switched-on product's monitor needs two failed checks
    15 s apart (HM-09, DQ-25: tolerance 2), so container_profiles.wait_unready gives it 40 s and needs three 503 in a
    row (a 503 seen while a check runs is no verdict); a product that is not switched on keeps the probe's 22 s and one
    (the probe's own statements, pinned to BASE)."""

    class Client:
        def __init__(self, codes):
            self.codes, self.calls = list(codes), 0

        async def get(self, url):
            self.calls += 1
            return Mock(status_code=self.codes.pop(0) if self.codes else 200)

    def run_wait(self, codes):
        client = self.Client(codes)
        real_sleep = asyncio.sleep
        with patch.object(probe.container_profiles.asyncio, 'sleep', new=lambda seconds: real_sleep(0)):
            asyncio.run(probe.container_profiles.wait_unready(probe, client))
        return client.calls

    def test_the_numbers(self):
        self.assertEqual((probe.container_profiles.OUTAGE_SWITCHED_SECONDS,
                          probe.container_profiles.OUTAGE_SWITCHED_STABLE), (40, 3))
        self.assertGreaterEqual(probe.container_profiles.OUTAGE_SWITCHED_SECONDS, 2 * 15 + 10)

    def test_three_503_in_a_row(self):
        self.assertEqual(self.run_wait([200, 503, 200, 503, 503, 503]), 6)

    def test_a_lone_503_is_not_enough(self):
        with patch.object(probe.container_profiles, 'OUTAGE_SWITCHED_SECONDS', .05), self.assertRaises(AssertionError):
            self.run_wait([503, 200] * 100000)

    def test_the_probe_waits_there_only_for_a_switched_on_product(self):
        run = next(node for node in ast.parse(Path(probe.__file__).read_text()).body
                   if isinstance(node, ast.AsyncFunctionDef) and node.name == 'run')
        calls = [node for node in ast.walk(run) if is_switched_on_branch(node)
                 and 'wait_unready' in ast.unparse(node)]
        self.assertEqual([ast.unparse(node.test) for node in calls], ['features.enabled(APP)'])
        # the wait of a product that is not switched on stays 22 s and one 503, as BASE has it
        self.assertIn('asyncio.timeout(22)', ast.unparse(run))


TRAIN_B = ('hermes', 'n8n', 'headscale')


class TrainBProductsTests(unittest.TestCase):
    """Train B's 0.5.0 switches Hermes, n8n and Headscale on, so their candidates take every switched-on branch of the probe
    (the private mock address, the layout's tree, the restore check with the sentinel, the longer outage wait, the
    multi-profile stage), as train A's EMQX, LiteLLM and Nextcloud did (container_probe.py and container_profiles.py ask
    features.enabled(APP), never a list of products). Each branch is checked here for these three by name, with the switch
    set by the test; without Docker."""

    def test_the_probe_names_no_product_in_a_switched_on_branch(self):
        """The only products the probe and the stage compare APP with are the ones whose single-profile path differs on
        purpose: Odoo (its outage and twenty-account stages), Odoo Manage (no write grants to persist), Headscale (its mock address and its two
        starts) and n8n (its documentation child runs without a backend; its catalogs). Hermes, EMQX, LiteLLM, Nextcloud
        and OpenDesign are in no condition, so the three products of train B get the same stage as train A's, with no
        list to extend."""
        named = {}
        for name in ('container_probe.py', 'container_profiles.py'):
            tree = ast.parse((Path(probe.__file__).parent / name).read_text())
            found = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Compare):
                    for value in (node.left, *node.comparators):
                        if isinstance(value, ast.Constant) and value.value in features.KNOWN_PRODUCTS:
                            found.add(value.value)
            named[name] = found
        self.assertEqual(named['container_probe.py'], {'odoo', 'odoo-manage', 'headscale', 'n8n'})
        self.assertEqual(named['container_profiles.py'], {'n8n', 'odoo'})

    def test_the_mock_listens_on_the_private_address_and_the_fixture_is_the_layouts_tree(self):
        for app in TRAIN_B:
            with self.subTest(app=app), switched(app), patch.object(probe, 'APP', app), \
                    tempfile.TemporaryDirectory() as directory, patch.object(probe, 'DATA', Path(directory)):
                with patch.object(probe.socket, 'gethostname', return_value='candidate'), \
                        patch.object(probe.socket, 'gethostbyname', return_value='172.18.0.2'):
                    self.assertEqual(probe.mock_bind_host(app), '172.18.0.2')
                with patch.object(probe.container_profiles, 'tree_snapshot', return_value={'x': 1}) as tree:
                    self.assertEqual(probe.fixture_snapshot(), {'x': 1})
                tree.assert_called_once_with(Path(directory))

    def test_the_restore_check_wants_the_sentinel_its_record_the_restore_record_and_the_notice(self):
        names = (probe.SENTINEL_NAME, probe.INSTANCE_RECORD_NAME, probe.RESTORE_RECORD_NAME, probe.RESTORE_NOTICE_NAME)
        for app in TRAIN_B:
            for present in (names, names[:-1]):  # the four, and without the notice
                with self.subTest(app=app, files=len(present)), tempfile.TemporaryDirectory() as directory:
                    data = Path(directory) / 'mcp'
                    data.mkdir(mode=0o700)
                    data.chmod(0o700)
                    for name in ('state.json', '.writer.lock', *present):
                        (data / name).write_bytes(b'{"fixture": true}' if name == 'state.json' else b'')
                        (data / name).chmod(0o600)
                    with patch.object(probe, 'APP', app), patch.object(probe, 'DATA', data), \
                            patch.object(probe, 'os', Owners()), switched(app):
                        if present == names:
                            probe.check_restored_start(['state.json', '.writer.lock'], b'{"fixture": true}')
                        else:
                            with self.assertRaises(AssertionError):
                                probe.check_restored_start(['state.json', '.writer.lock'], b'{"fixture": true}')

    def test_a_product_that_is_not_switched_on_gets_none_of_them(self):
        for app in TRAIN_B:
            with self.subTest(app=app), switched(), patch.object(probe, 'APP', app):
                self.assertFalse(features.enabled(app))
                with patch.object(probe.socket, 'gethostname', return_value='candidate'), \
                        patch.object(probe.socket, 'gethostbyname', return_value='172.18.0.2'):
                    self.assertEqual(probe.mock_bind_host(app), '172.18.0.2' if app == 'headscale' else '127.0.0.1')


if __name__ == '__main__':
    unittest.main()
