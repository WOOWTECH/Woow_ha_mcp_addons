"""Odoo 0.5.3: twenty accounts in HA's own runtime; synthetic backends, no HA/container acceptance."""
import json

import pytest

from log_scan import log_scan  # noqa: F401
from multi_profile_runtime import Children, all_tokens, create_profile, multi_profile_runtime, stored
from mcp_admin_core import profile_runtime, profiles, reply_memory, request_budget, restore_lock
from restore_guard_disk import Disk
from test_odoo_identity_rotation import opened_by, save
from test_profile_admin_api import Panel, csrf_of
from test_revoke_all import revoke_all
from test_single_profile_golden import configure, settle

pytestmark = pytest.mark.usefixtures('log_scan')
EXTRAS = tuple(f'{number:08x}' + 'a' * 16 for number in range(1, 20))
ALL = ('default', *EXTRAS)


@pytest.fixture(autouse=True)
def sufficient_memory(monkeypatch):
    # Five GiB is a simulated admission input, not a measurement of twenty running Odoo processes.
    monkeypatch.setattr(profiles, 'memory_limit_mib', lambda: 5120)
    monkeypatch.setattr(profiles, 'available_memory_mib', lambda: 5120)
    monkeypatch.setattr(profiles, 'port_occupied', lambda port: None)


def account(number):
    return {'url': 'https://odoo.invalid', 'database': 'DUMMY-db',
            'username': f'DUMMY-twenty-user-{number}', 'password': f'DUMMY-twenty-password-{number}'}


def states(data):
    return {profile_id: stored(data if profile_id == 'default' else profiles.Layout(data).profile(profile_id))
            for profile_id in ALL}


def prepared(data, log_scan):
    configure(data, 'odoo')
    children = Children()
    children.profile_child(3000, 'default', 'odoo', data)
    for number, profile_id in enumerate(EXTRAS):
        label = f'Twenty account desk {number}'
        log_scan.watch(label, kind='name')
        create_profile(data, 'odoo', profile_id, label=label, port=18000 + number)
        children.profile_child(18000 + number, f'desk{number}', 'odoo', profiles.Layout(data).profile(profile_id))
    log_scan.watch(*all_tokens(data))
    return children


def test_index_accepts_nineteen_extras_and_rejects_twenty():
    entries = [profiles.IndexEntry(profile_id, f'Desk {number}', 18000 + number)
               for number, profile_id in enumerate(EXTRAS)]
    assert profiles.parse_index(profiles.encode_index(entries)) == tuple(entries)
    value = {'version': 1, 'profile_index': {entry.id: {'label': entry.label, 'port': entry.port}
                                          for entry in entries}}
    value['profile_index']['f' * 24] = {'label': 'Over quota', 'port': 18019}
    with pytest.raises(profiles.IndexCorrupt):
        profiles.parse_index(json.dumps(value).encode())


def test_twenty_account_memory_fd_stream_and_reply_guards():
    assert request_budget.runtime_inputs('odoo', switched_on=True, memory_limit=5120) == (20, 100)
    assert request_budget.ODOO_MAX_STREAMS == 176
    assert request_budget.ODOO_STREAM_RESERVE_MIB == 352
    assert profiles.mcp_listener_limit('odoo') == 672
    assert profile_runtime.open_file_budget('odoo') == (1384, 1730)
    assert profile_runtime.STAGGER_SLOTS == 2
    for source, reserve in (('cgroup', 0), ('meminfo', 256)):
        assert not request_budget.odoo_switched_memory_fits(4590 - reserve, 20, source)
        assert request_budget.odoo_switched_memory_fits(4591 - reserve, 20, source)
        assert not request_budget.odoo_switched_memory_fits(4096 - reserve, 20, source)
        assert request_budget.odoo_switched_memory_fits(5120 - reserve, 20, source)
    assert not request_budget.odoo_switched_memory_fits(None, 20, 'none')
    assert request_budget.AMPLIFICATION == 20 and request_budget.ODOO_ADMISSION_AMPLIFICATION == 64
    shared = reply_memory.ReplyMemory()
    held = ['default'] * 3 + list(EXTRAS[:5])
    for profile_id in held:
        assert shared.take(profile_id)
    assert shared.held == 512 * profiles.MiB
    assert not shared.take('default')
    for profile_id in EXTRAS:
        assert not shared.take(profile_id)  # all twenty share eight tickets, not twenty tickets
    for profile_id in held:
        shared.give(profile_id)
    for profile_id in EXTRAS:
        assert shared.take(profile_id)
        assert not shared.take(profile_id)  # an extra account still gets only one
        shared.give(profile_id)
    assert shared.held == 0 and shared.by_profile == {}


async def test_create_twenty_refuse_twenty_first_and_restart_tokens_and_routing(tmp_path, log_scan):
    data = tmp_path / 'data'
    configure(data, 'odoo')
    children = Children()
    children.profile_child(3000, 'default', 'odoo', data)
    created = []
    async with multi_profile_runtime('odoo', data, children=children) as runtime:
        await settle(runtime, 'configured')
        panel = Panel(runtime, await csrf_of(runtime))
        for number in range(19):
            label = f'Twenty created desk {number}'
            log_scan.watch(label, kind='name')
            response = await panel.create(label)
            assert response.status_code == 201, response.text
            profile_id = response.json()['id']
            created.append(profile_id)
            log_scan.watch(*all_tokens(data))
            assert 'token' not in response.json()
            port = response.json()['port']
            child = children.profile_child(port, f'desk{number}', 'odoo', runtime.directory(profile_id))
            issued = runtime.token(profile_id)
            connection = account(number)
            log_scan.watch(connection['password'], kind='secret')
            saved = await save(runtime, profile_id, 'backend', {'connection': connection})
            assert saved.status_code == 200, saved.text
            assert runtime.token(profile_id) == issued
            assert await opened_by(runtime, issued, child)
            env = runtime.manager.get(profile_id).runtime.supervisor.spec.env
            assert env['ODOO_USERNAME'] == connection['username'] and env['ODOO_PASSWORD'] == connection['password']
        listed, revision = await panel.list()
        assert len(listed['profiles']) == 20
        assert len({row['port'] for row in listed['profiles']}) == 20
        assert all(row['disabled_reason'] is None for row in listed['profiles'])
        before = {profile_id: stored(runtime.directory(profile_id)) for profile_id in ('default', *created)}
        assert len({value['token'] for value in before.values()}) == 20
        assert len({value['child_token'] for value in before.values()}) == 20
        refused = await panel.create('Twenty first refused desk')
        assert refused.status_code == 409
        assert refused.json()['detail'] == {'code': 'profile_limit_reached', 'limit': 19}
        assert await panel.list() == (listed, revision)
        assert {profile_id: stored(runtime.directory(profile_id)) for profile_id in before} == before
    async with multi_profile_runtime('odoo', data, children=children) as runtime:
        await settle(runtime, 'configured')
        assert {profile_id: stored(runtime.directory(profile_id)) for profile_id in before} == before
        assert runtime.limits() == {'admin': 64, 'mcp': 672}
        for profile_id in before:
            entry = runtime.manager.get(profile_id)
            assert await opened_by(runtime, runtime.token(profile_id), children.by_port[entry.port])


@pytest.mark.parametrize('limit,available', [(4096, 5120), (None, 4096), (None, None)])
async def test_low_or_unknown_ram_preserves_all_twenty_saved_accounts(tmp_path, log_scan, monkeypatch, limit, available):
    data = tmp_path / 'data'
    children = prepared(data, log_scan)
    before = states(data)
    index = profiles.Layout(data).index.read_bytes()
    monkeypatch.setattr(profiles, 'memory_limit_mib', lambda: limit)
    monkeypatch.setattr(profiles, 'available_memory_mib', lambda: available)
    async with multi_profile_runtime('odoo', data, children=children) as runtime:
        assert not runtime.manager.odoo_memory_enabled
        assert runtime.manager.capacity.limit == 0 and runtime.manager.reply_memory is None
        assert runtime.limits() == {'admin': 64, 'mcp': 64}
        panel = Panel(runtime, await csrf_of(runtime))
        rows = (await panel.list())[0]['profiles']
        assert len(rows) == 20
        for profile_id in EXTRAS:
            entry = runtime.manager.get(profile_id)
            assert entry.disabled['disabled_reason'] == 'memory_capacity'
            assert entry.runtime.supervisor.starts == 0
        assert states(data) == before and profiles.Layout(data).index.read_bytes() == index
    assert states(data) == before and profiles.Layout(data).index.read_bytes() == index
    monkeypatch.setattr(profiles, 'memory_limit_mib', lambda: 5120)
    monkeypatch.setattr(profiles, 'available_memory_mib', lambda: 5120)
    async with multi_profile_runtime('odoo', data, children=children) as runtime:
        assert runtime.manager.odoo_memory_enabled
        assert all(runtime.manager.get(profile_id).disabled is None for profile_id in ALL)
        assert states(data) == before and profiles.Layout(data).index.read_bytes() == index


@pytest.mark.parametrize('operation', ['restore', 'revoke-all'])
def test_restore_and_revoke_all_revoke_every_one_of_twenty_tokens(tmp_path, log_scan, operation):
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    for number, profile_id in enumerate(EXTRAS):
        disk.add(profile_id, label=f'Twenty restored desk {number}')
    before = disk.held()
    assert len(before) == 40
    if operation == 'restore':
        disk.restore(disk.backup())
        outcome = disk.start(enabled=True)
        assert outcome.default_revoked and set(outcome.revoked) == set(EXTRAS)
        record = restore_lock.read_record(disk.data)
        assert {row['id'] for row in record['profiles']} == set(ALL)
        assert all(row['token'] == 'revoked' for row in record['profiles'])
    else:
        outcome = revoke_all(disk)
        assert outcome.finished
        assert {row.profile_id for row in outcome.results} == set(ALL)
        assert all(row.result == 'revoked' for row in outcome.results)
    for profile_id in ALL:
        assert disk.tokens(profile_id)[0] is None
        assert disk.tokens(profile_id)[1] not in before
        disk.watch(disk.state(profile_id))
    assert len(disk.held()) == 20


def test_twenty_profiles_warning_cache_keeps_each_live_situation(log_scan):
    # Sixteen existing refusal situations per profile must survive a full round before the minute expires.
    reports = request_budget.Reports()
    reports.clock = lambda: 1000.0
    start = len(log_scan.records)
    for _ in range(2):
        for profile_id in ALL:
            for situation in range(16):
                reports.warn(profile_id, f'case-{situation}', f'MCP gateway [profile={profiles.log_id(profile_id)}]: busy')
    assert len(log_scan.records) - start == 320
    assert len(reports.state) == 320
