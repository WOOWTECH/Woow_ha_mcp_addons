"""Real 0.5.3 stores/admin routes; synthetic children, no HA or Odoo connection."""
from contextlib import closing
import json

import pytest

from admin_write_headers import reviewed_headers
from log_scan import log_scan  # noqa: F401
from multi_profile_runtime import Children, all_tokens, create_profile, multi_profile_runtime, stored
from mcp_admin_core import profiles
from mcp_admin_core.products import ProductStore
from test_odoo_identity_rotation import routed_to
from test_profile_admin_api import Panel, csrf_of
from test_single_profile_golden import ADMIN, configure, settle


IDS = ('default', *(f'{number:024x}' for number in range(1, 13)))
pytestmark = pytest.mark.usefixtures('log_scan')


def directory(data, profile_id):
    return data if profile_id == 'default' else profiles.Layout(data).profile(profile_id)


def history(number):
    return [dict(action='rotate', rotated_at=f'2026-12-01T12:34:{number:02d}.123456+00:00',
                 previous_token_masked='ABCD' + '*' * 20 + 'WXYZ'),
            dict(action='revoke', rotated_at=f'2026-12-01T12:33:{number:02d}.000000+00:00',
                 previous_token_masked='')]


async def test_thirteen_profile_precise_history_survives_api_revoke_reissue_and_restart(tmp_path, monkeypatch, log_scan):
    # Admission inputs only; no child process, real backend or 5 GiB allocation.
    monkeypatch.setattr(profiles, 'memory_limit_mib', lambda: 5120)
    monkeypatch.setattr(profiles, 'available_memory_mib', lambda: 5120)
    monkeypatch.setattr(profiles, 'port_occupied', lambda _port: None)
    data = tmp_path / 'data'
    configure(data, 'odoo')
    children = Children()
    children.profile_child(3000, 'history-default', 'odoo', data)
    for number, profile_id in enumerate(IDS[1:], 1):
        label = f'History account {number}'
        log_scan.watch(label, kind='name')
        create_profile(data, 'odoo', profile_id, label=label, port=18000 + number)
        children.profile_child(18000 + number, f'history-{number}', 'odoo', directory(data, profile_id))
    for number, profile_id in enumerate(IDS):
        with closing(ProductStore(directory(data, profile_id), 'odoo', existing_only=True)) as store:
            store.update(connection={'url': 'https://odoo.invalid', 'database': 'DUMMY-db',
                                     'username': f'DUMMY-history-user-{number}',
                                     'password': f'DUMMY-history-secret-{number}'},
                         disabled=['read_record'] if number % 2 else [],
                         enabled_write_tools=['chatter_post'] if number % 2 else [],
                         token_history=history(number))
        log_scan.watch(f'DUMMY-history-secret-{number}', kind='secret')
    log_scan.watch(*all_tokens(data))
    before = {pid: (directory(data, pid) / 'state.json').read_bytes() for pid in IDS}
    index = profiles.Layout(data).index.read_bytes()
    expected = {pid: json.loads(raw) for pid, raw in before.items()}
    old_tokens = {pid: value['token'] for pid, value in expected.items()}

    async with multi_profile_runtime('odoo', data, children=children) as runtime:
        await settle(runtime, 'configured')
        panel = Panel(runtime, await csrf_of(runtime))
        assert len((await panel.list())[0]['profiles']) == 13
        assert {pid: (directory(data, pid) / 'state.json').read_bytes() for pid in IDS} == before
        for number, profile_id in enumerate(IDS):
            others = {pid: (directory(data, pid) / 'state.json').read_bytes() for pid in IDS if pid != profile_id}
            async with runtime.admin(profile_id) as admin:
                boot = (await admin.get('/api/bootstrap', headers=ADMIN)).json()
                assert boot['profile']['id'] == profile_id
                assert boot['token_history'] == history(number)
                revoked = await admin.post('/api/token/revoke', headers=reviewed_headers(boot, ADMIN))
                assert revoked.status_code == 200
                assert runtime.token(profile_id) is None
                assert routed_to(runtime, old_tokens[profile_id]) == []
                boot = (await admin.get('/api/bootstrap', headers=ADMIN)).json()
                assert boot['token_history'][1:] == history(number)
                assert boot['token_history'][0]['action'] == 'revoke'
                raw = (directory(data, profile_id) / 'state.json').read_bytes()
                again = await admin.post('/api/token/revoke', headers=reviewed_headers(boot, ADMIN))
                assert again.status_code == 200
                assert (directory(data, profile_id) / 'state.json').read_bytes() == raw
                boot = (await admin.get('/api/bootstrap', headers=ADMIN)).json()
                issued = await admin.post('/api/token/rotate', headers=reviewed_headers(boot, ADMIN))
                assert issued.status_code == 200
                new = issued.json()['token']
                log_scan.watch(new)
                assert new not in old_tokens.values()
                assert routed_to(runtime, new) == [profile_id]
                assert routed_to(runtime, old_tokens[profile_id]) == []
                boot = (await admin.get('/api/bootstrap', headers=ADMIN)).json()
                assert boot['token_history'][2:] == history(number)
                assert [event['action'] for event in boot['token_history'][:2]] == ['rotate', 'revoke']
                assert new not in json.dumps(boot) and old_tokens[profile_id] not in json.dumps(boot)
            assert {pid: (directory(data, pid) / 'state.json').read_bytes() for pid in others} == others
            current = stored(directory(data, profile_id))
            for key in ('connection', 'disabled', 'enabled_write_tools', 'denied_operations', 'child_token'):
                assert current[key] == expected[profile_id][key]
        final = {pid: (directory(data, pid) / 'state.json').read_bytes() for pid in IDS}
        assert profiles.Layout(data).index.read_bytes() == index

    async with multi_profile_runtime('odoo', data, children=children) as runtime:
        await settle(runtime, 'configured')
        assert {pid: (directory(data, pid) / 'state.json').read_bytes() for pid in IDS} == final
        for number, profile_id in enumerate(IDS):
            assert stored(directory(data, profile_id))['token_history'][2:] == history(number)
            assert routed_to(runtime, old_tokens[profile_id]) == []
            assert routed_to(runtime, runtime.token(profile_id)) == [profile_id]
