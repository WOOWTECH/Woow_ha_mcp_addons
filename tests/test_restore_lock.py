"""HM-13b: the boot guard (multi-profile plan 8.4 "開機守門" A-F, 10.3, 12.3 HM-13b; contract 1.2, 3.5, 3.6, 4.1, 7, 8,
9 #20-#23, #67, #69, #118-#121; FM-04, 07, 13, 16, 79, 80, 118; I9; DQ-03 (b), DQ-39 (a); acceptance T-21).

restore_lock.guard() runs at every start of the management process, after the legacy migration and the default
profile's store, before any child starts or any listener exists (run_product, apps/n8n/run.py). These tests drive it
on a disk (tests/restore_guard_disk.py): HA backups and Supervisor restores of /data/mcp, the entrypoint's marker
(signal 1), the instance sentinel (signal 2). Not behind the multi-profile switch: a product that is not switched on
and has no profile data changes nothing but the marker of a restore; one with profile data, or switched on, gets the
whole guard. Dormant profiles are tests/test_dormant_profiles.py; "revoke all" is tests/test_revoke_all.py.

Every test runs under the HM-01 log scan (every token, child token, credential and label watched).
"""
import ast
import asyncio
from datetime import datetime, timedelta, timezone
import errno
import json
import os
from pathlib import Path
import secrets
from types import SimpleNamespace

import httpx
import pytest

from log_scan import log_scan  # noqa: F401  (fixture)
from mcp_admin_core import features, operations, products, profile_runtime, profiles, restore_detect as rd, \
    restore_lock, run_product
from mcp_admin_core.config import ConfigError
from mcp_admin_core.products import ProductStore
from multi_profile_runtime import Children, multi_profile_runtime
from restore_guard_disk import (DEFAULT, DISK_FULL, Disk, StopAt, break_state, during_the_record, lying_revocation,
                               newest_ctime, tree, unlistable_once)
from test_profile_routing import paths
from test_restore_detection import Crash, after_tick
from test_single_profile_golden import (ADMIN, BEARER_REQUIRED, GENUINE_CLIENT, NOT_FOUND, PRODUCTS as GOLDEN_PRODUCTS,
                                        MockChild, NoProcessSupervisor, answer, initialize_message)
from test_upgrade_zero_rewrite import runtime_sources

pytestmark = pytest.mark.usefixtures('log_scan')
ROOT = Path(__file__).resolve().parents[1]
PRODUCT = 'odoo'
A, B, C, Q = 'a' * 24, 'b' * 24, 'c' * 24, 'd' * 24
MARKER = profiles.RESTORE_MARKER_NAME
OLD_QUARANTINE = datetime(2026, 11, 1, 9, 30, 15, tzinfo=timezone.utc)  # only a name: an earlier start's quarantine
RESTORED = (410, 'operation_restored')
LOGGER = 'mcp_admin_core.restore_lock'
RECORD_ROW = ['id', 'label', 'is_default', 'token', 'identity', 'policy', 'reviewed_at']
POLICY_KEYS = ['writes_enabled', 'disabled', 'enabled_write_tools', 'denied_operations', 'odoo_write_switches',
               'odoo_allowed_methods', 'n8n_session']
# Every product run_product or apps/n8n/run.py starts (the golden regression's eight and Odoo Manage): the guard runs for
# each (HM-13b review S-8).
EVERY_PRODUCT = (*GOLDEN_PRODUCTS, 'odoo-manage')


def guard_clock():
    """(when, clock, stamp) for a guard that a test pins: the next whole second after now, so after every receipt the
    test made before it and never more than a second ahead of the host's clock (a fixed date fell behind the receipts
    once that date had passed: HM-13b review MF-1); stamp is when as a quarantine name shows it."""
    when = (datetime.now(timezone.utc) + timedelta(seconds=1)).replace(microsecond=0)
    return when, (lambda: when), when.strftime('%Y%m%dT%H%M%SZ')


def guard_lines(log_scan):
    """The guard's log lines (logger mcp_admin_core.restore_lock), as dispatched: (level, message)."""
    return [(record.levelname, record.getMessage()) for record in log_scan.records if record.name == LOGGER]


def record_of(disk):
    return restore_lock.read_record(disk.data)


def secrets_held(disk_states):
    """Every token, child token and stored credential value of states (dicts as stored), for the no-secret checks."""
    found = set()
    for value in disk_states:
        for key in ('token', 'child_token', 'backend_key', 'mcp_access_token'):
            if isinstance(value.get(key), str):
                found.add(value[key])
        for key, item in (value.get('connection') or {}).items():
            if key in ('password', 'api_key', 'gateway_api_key', 'dashboard_password', 'master_key', 'app_password',
                       'api_secret') and isinstance(item, str):
                found.add(item)
    return found


def with_profiles(tmp_path, log_scan, *, orphan=True, quarantine=True):
    """The default profile, A (indexed), B (an orphan) and an old quarantine directory of Q, made after the first
    switched-on start (it made the sentinel; profile data without its record reads as a restore, HM-13a)."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()  # the first switched-on start: the sentinel
    disk.add(A)
    if orphan:
        disk.add(B, indexed=False)
    if quarantine:
        disk.add(Q, indexed=False)
        os.rename(disk.layout.profile(Q), disk.layout.profiles / profiles.quarantine_name(Q, OLD_QUARANTINE))
    assert disk.start(enabled=True) == restore_lock.Outcome()
    assert disk.detection(True) == rd.Detection(False, True, rd.CONSISTENT)
    return disk


# ---- a single-profile installation: today's, byte for byte ----

@pytest.mark.parametrize('product', EVERY_PRODUCT)
def test_a_single_profile_installation_without_a_restore_is_left_alone(tmp_path, log_scan, product):
    """Not switched on, no profile data, no marker (every installation today): the guard looks up four names and
    changes nothing, not even a ctime, and logs nothing (plan 3.3: "沒有帳號資料時只多一次存在檢查")."""
    disk = Disk(tmp_path, log_scan, product)
    store = ProductStore(disk.data, product)
    try:
        after_tick(tmp_path, newest_ctime(disk.data))
        before = tree(disk.data)
        assert restore_lock.guard(store, product, enabled=False) == restore_lock.Outcome()
        assert tree(disk.data) == before
    finally:
        store.close()
    assert guard_lines(log_scan) == []


@pytest.mark.parametrize('product', EVERY_PRODUCT)
def test_a_single_profile_restore_removes_the_marker_and_only_adds_the_notice(tmp_path, log_scan, product):
    """DQ-03 (b): a restore of an installation without profile data revokes nothing and leaves its state, receipts and
    every other entry exactly as restored; one WARNING says the token is back at its backup value; the marker goes. No
    sentinel, record or restore record is made (the product is not switched on). HM-13c (the owner's decision of
    2026-11-16 on the HM-13b review's Q-1: "面板與 log 提示"): the panel's restore notice is the one entry more
    (tests/test_restore_review.py)."""
    disk = Disk(tmp_path, log_scan, product)
    receipt = disk.receipt()
    disk.restore(disk.backup())
    store = ProductStore(disk.data, product)
    try:
        after_tick(tmp_path, newest_ctime(disk.data))
        before = tree(disk.data)
        assert restore_lock.guard(store, product, enabled=False) == restore_lock.Outcome(restored=True)
        after = tree(disk.data)
    finally:
        store.close()
    assert set(before) - set(after) == {MARKER} and set(after) - set(before) == {profiles.RESTORE_NOTICE_NAME}
    assert {name: facts for name, facts in after.items() if name not in ('.', profiles.RESTORE_NOTICE_NAME)} == {
        name: facts for name, facts in before.items() if name not in ('.', MARKER)}
    assert disk.replay(receipt) == 'completed'
    assert guard_lines(log_scan) == [('WARNING', restore_lock.KEPT_NOTICE)]
    assert disk.start(enabled=False) == restore_lock.Outcome()  # the next start: nothing to do
    assert len(guard_lines(log_scan)) == 1


def test_a_single_profile_restore_whose_marker_cannot_be_removed_still_starts(tmp_path, log_scan, monkeypatch):
    """Without profile data nothing is revoked, so a marker that cannot be removed (a read-only or failing disk) stops
    nothing: one more line says so and the next start tries again (as the entrypoint starts without profile data when
    it cannot save the marker)."""
    disk = Disk(tmp_path, log_scan)
    disk.restore(disk.backup())
    real = os.unlink

    def refused(path, *args, **kwargs):
        if os.fspath(path) == MARKER:
            raise OSError(30, 'Read-only file system')
        return real(path, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(os, 'unlink', refused)
        assert disk.start(enabled=False) == restore_lock.Outcome(restored=True)
    assert MARKER in disk.names()
    assert guard_lines(log_scan) == [('WARNING', restore_lock.KEPT_NOTICE),
                                     ('WARNING', restore_lock.MARKER_LEFT % 'a marker could not be removed')]
    assert disk.start(enabled=False) == restore_lock.Outcome(restored=True) and MARKER not in disk.names()


# ---- DQ-03: the default profile ----

def test_a_switched_on_restore_without_profile_data_keeps_the_default_token(tmp_path, log_scan):
    """DQ-03 (b) (A2): a switched-on product restored without profile data keeps the default profile's state and
    receipts as restored (§8.8 #21, contract 9 #121); the record says so for the panel (HM-13c), the log says the token
    is back at its backup value; the sentinel is rebuilt and the marker removed."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    receipt = disk.receipt()
    backup = disk.backup()
    disk.rotate()  # after the backup: lost by the restore
    disk.restore(backup)
    restored = (disk.data / 'state.json').read_bytes()
    when, clock, _ = guard_clock()
    assert disk.start(enabled=True, now=clock) == restore_lock.Outcome(restored=True)
    assert (disk.data / 'state.json').read_bytes() == restored
    assert disk.replay(receipt) == 'completed'
    assert MARKER not in disk.names() and disk.detection(True) == rd.Detection(False, True, rd.CONSISTENT)
    record = record_of(disk)
    assert record['restore'] == {'at': when.isoformat(timespec='seconds'), 'marker': True, 'sentinel': rd.MISMATCH}
    assert record['dormant'] is None and record['index'] == profiles.INDEX_ABSENT
    assert [(row['id'], row['token']) for row in record['profiles']] == [(DEFAULT, 'kept')]
    assert guard_lines(log_scan) == [('WARNING', restore_lock.KEPT_NOTICE)]
    assert disk.start(enabled=True) == restore_lock.Outcome()


def test_dq03_option_a_also_revokes_a_switched_on_default_profile(tmp_path, log_scan, monkeypatch):
    """DQ-03 (a), if it were chosen (DEFAULT_REVOKED_WHEN_SWITCHED_ON): every restore of a switched-on product revokes
    the default profile too, with a new child token and its receipts archived. A product that is not switched on and
    has no profile data is still only told (the plan's (a) is "開通的產品一律撤銷")."""
    monkeypatch.setattr(restore_lock, 'DEFAULT_REVOKED_WHEN_SWITCHED_ON', True)
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    receipt = disk.receipt()
    backup = disk.backup()
    token, child = disk.tokens()
    disk.restore(backup)
    assert disk.start(enabled=True) == restore_lock.Outcome(restored=True, default_revoked=True)
    now = disk.tokens()
    assert now[0] is None and now[1] not in (token, child)
    assert disk.state()['token_history'][0]['action'] == 'revoke'
    assert disk.replay(receipt) == RESTORED
    other = Disk(tmp_path / 'off', log_scan)
    before = (other.data / 'state.json').read_bytes()
    other.restore(other.backup())
    assert other.start(enabled=False) == restore_lock.Outcome(restored=True)
    assert (other.data / 'state.json').read_bytes() == before


# ---- a restore with profile data: A to F ----

@pytest.mark.parametrize('signals', ['both', 'sentinel only'])
def test_a_restore_with_profile_data_revokes_every_profile(tmp_path, log_scan, signals):
    """Plan 8.4 A-F with profile data on disk (DQ-03 (b): the default profile too): every token of S revoked (one
    history entry each), every child token new (none equal to anything the backup held, none shared), every receipt
    from before the restore answered 410 operation_restored (the restored journals archived as .restored), the record
    written without a single secret, the old quarantine directory only read, the sentinel rebuilt, the marker removed.
    The sentinel alone (no marker) is enough. The next start has nothing to do."""
    disk = with_profiles(tmp_path, log_scan)
    receipts = {where: disk.receipt(where) for where in (DEFAULT, A, 'index')}
    backup = disk.backup()
    held = disk.held()
    states = [disk.state(), disk.state(A), disk.state(B)]
    for where in (DEFAULT, A):
        disk.rotate(where)  # after the backup: lost by the restore
    lost = {where: disk.receipt(where) for where in (DEFAULT, A, 'index')}
    disk.restore(backup, marker=signals == 'both')
    when, clock, _ = guard_clock()  # after every receipt, the lost ones too (as a real restore comes after them)
    outcome = disk.start(enabled=True, now=clock)
    assert outcome == restore_lock.Outcome(restored=True, default_revoked=True, revoked=(A, B))
    children = set()
    for where in (DEFAULT, A, B):
        token, child = disk.tokens(where)
        assert token is None and child not in held and child not in children
        children.add(child)
    for where in (DEFAULT, A):
        assert disk.state(where)['token_history'][0]['action'] == 'revoke'
    for where in (DEFAULT, A, 'index'):
        assert disk.replay(receipts[where], where) == RESTORED
        assert disk.replay(lost[where], where) == RESTORED
    for config in (disk.data / 'state.json', disk.layout.profile(A) / 'state.json', disk.layout.index):
        archived = json.loads(config.with_name('.' + config.name + '.operations.json.restored').read_text())
        assert len(archived['receipts']) == 1
    # HM-13c: B never had a receipt, so its backup had no journal: it gets a new one all the same (an operation made
    # after the backup and lost with the restore answers 410), with nothing to archive.
    fresh = json.loads((disk.layout.profile(B) / '.state.json.operations.json').read_text())
    assert fresh['receipts'] == {} and fresh['restored_before_ms'] == int(when.timestamp() * 1000)
    assert not (disk.layout.profile(B) / '.state.json.operations.json.restored').exists()
    assert MARKER not in disk.names() and disk.detection(True) == rd.Detection(False, True, rd.CONSISTENT)
    record = record_of(disk)
    assert record['restore'] == {'at': when.isoformat(timespec='seconds'), 'marker': signals == 'both',
                                 'sentinel': rd.MISMATCH}
    assert [(row['id'], row['label'], row['is_default'], row['token']) for row in record['profiles']] == [
        (DEFAULT, 'Default', True, 'revoked'), (A, 'Ledger Alpha', False, 'revoked'), (B, None, False, 'revoked')]
    for row in record['profiles']:
        assert list(row) == RECORD_ROW and row['reviewed_at'] is None and list(row['policy']) == POLICY_KEYS
    assert record['profiles'][1]['identity'] == {'url': states[1]['connection']['url'],
                                                 'database': states[1]['connection']['database'],
                                                 'username': states[1]['connection']['username']}
    quarantine = profiles.quarantine_name(Q, OLD_QUARANTINE)
    assert record['quarantined'] == [{'name': quarantine, 'id': Q, 'new': False}]
    assert record['profiles_directory'] == 'present' and record['other_entries'] == 0
    raw = (disk.data / profiles.RESTORE_RECORD_NAME).read_text()
    assert not [value for value in held | secrets_held(states) if value in raw]
    lines = [text for level, text in guard_lines(log_scan)]
    assert lines[-1] == restore_lock.REVOKED_NOTICE and len(lines) == 4
    assert {line.split(']')[0] for line in lines[:-1]} == {'restore guard [profile=default', 'restore guard '
                                                           '[profile=aaaaaaaa', 'restore guard [profile=bbbbbbbb'}
    assert disk.start(enabled=True) == restore_lock.Outcome()
    assert len(guard_lines(log_scan)) == 4


@pytest.mark.parametrize('kind', ['no writer lock', 'an unknown key', 'a second link', 'too large', 'another product',
                                  'no state', 'not JSON'])
def test_a_profile_that_cannot_be_opened_is_quarantined(tmp_path, log_scan, kind):
    """Plan 8.4 C: a profile directory the store cannot open, for any reason, is renamed
    profiles/.quarantine-<id>-<UTC> (never routed, delete only); the record lists it; the rest of the guard goes on."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    disk.add(B)
    disk.restore(disk.backup())
    break_state(disk.layout.profile(B), kind)  # after the copy: copytree would make a second link a file of its own
    when, clock, _ = guard_clock()
    outcome = disk.start(enabled=True, now=clock)
    name = profiles.quarantine_name(B, when)
    assert outcome == restore_lock.Outcome(restored=True, default_revoked=True, revoked=(A,), quarantined=(name,))
    scan = profiles.scan_profiles(disk.layout)
    assert scan.profiles == (A,) and scan.quarantined == (name,)
    assert record_of(disk)['quarantined'] == [{'name': name, 'id': B, 'new': True}]
    assert [row['id'] for row in record_of(disk)['profiles']] == [DEFAULT, A]
    assert ('WARNING', restore_lock.QUARANTINED % 'bbbbbbbb') in guard_lines(log_scan)


def test_a_second_quarantine_in_the_same_second_gets_its_own_name(tmp_path, log_scan):
    """HM-07 review S-15: the quarantine name never replaces anything at it (rename would replace an empty
    directory): the second one in the same second is <name>-2; both are quarantine directories."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    disk.add(B)
    when, clock, stamp = guard_clock()
    first = disk.layout.profiles / profiles.quarantine_name(B, when)
    first.mkdir()
    backup = disk.backup()
    break_state(backup / 'profiles' / B, 'no state')
    disk.restore(backup)
    outcome = disk.start(enabled=True, now=clock)
    assert outcome.quarantined == (first.name + '-2',)
    assert profiles.parse_quarantine_name(first.name + '-2') == (B, stamp + '-2')
    assert profiles.scan_profiles(disk.layout).quarantined == (first.name, first.name + '-2')


async def test_a_quarantined_profile_is_never_served_at_any_later_start(tmp_path, log_scan):
    """Plan 10.3: a state the guard could not read is quarantined and no later start routes it, restored or not: its
    token (still readable in the moved state) gets an unknown token's bytes; the second start leaves it as it is."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    disk.add(B)
    backup = disk.backup()
    token = disk.tokens(B)[0]
    break_state(backup / 'profiles' / B, 'no writer lock')
    disk.restore(backup)
    for start in range(2):
        children = Children()
        children.add(3000, MockChild(PRODUCT, disk.data))
        async with multi_profile_runtime(PRODUCT, disk.data, children=children) as runtime:
            assert runtime.manager.get(B) is None
            async with runtime.mcp() as client:
                for path, headers in paths(token):
                    response = await client.post(path, headers=headers, json=initialize_message())
                    assert answer(response) == (NOT_FOUND if path.startswith('/private_') else BEARER_REQUIRED)
        assert [profiles.parse_quarantine_name(name)[0] for name in disk.quarantines()] == [B]
        assert MARKER not in disk.names()


# ---- failures keep the restore visible and start nothing ----

def test_a_quarantine_that_cannot_be_made_keeps_the_restore_and_stops(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 C: when the rename fails too, the marker stays and the start stops (ConfigError); the directory is
    left where it was, and a later start with a working rename finishes."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    disk.add(B)
    backup = disk.backup()
    break_state(backup / 'profiles' / B, 'not JSON')
    disk.restore(backup)
    real = os.rename

    def refused(source, target, *args, **kwargs):
        if '.quarantine-' in os.fspath(target):
            raise PermissionError(13, 'Permission denied')
        return real(source, target, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(os, 'rename', refused)
        with pytest.raises(ConfigError):
            disk.start(enabled=True)
    assert MARKER in disk.names() and disk.detection(True).restored
    assert profiles.scan_profiles(disk.layout).profiles == (A, B)
    assert ('WARNING', restore_lock.NOT_QUARANTINED % 'bbbbbbbb') in guard_lines(log_scan)
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'a quarantine could not be made')
    assert disk.start(enabled=True).quarantined
    assert MARKER not in disk.names()


def test_a_check_that_does_not_pass_keeps_the_restore_and_stops(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 E: the guard reads every directory again from disk, not through the stores that wrote; a token that is
    not None there keeps the marker and stops the start."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    backup = disk.backup()
    token = disk.tokens(A)[0]
    disk.restore(backup)
    with monkeypatch.context() as patch:
        lying_revocation(patch, A)
        with pytest.raises(ConfigError):
            disk.start(enabled=True)
    assert MARKER in disk.names() and disk.detection(True).restored and disk.tokens(A)[0] == token
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'the check after revoking did not pass')
    assert disk.start(enabled=True).restored and disk.tokens(A)[0] is None


def stray_token(disk, log_scan):
    """A write the guard never makes: another token in the default profile's state.json (atomically, as a store
    writes)."""
    path = disk.data / 'state.json'
    value = json.loads(path.read_text())
    value['token'] = secrets.token_urlsafe(32)
    log_scan.watch(value['token'])
    stray = disk.data / '.stray.json'
    fd = os.open(stray, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, json.dumps(value).encode())
    finally:
        os.close(fd)
    os.replace(stray, path)


def test_a_kept_default_profile_that_changes_before_the_check_stops_the_start(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 E (DQ-03 (b); HM-13b review S-2): the default profile the guard keeps must still be exactly as restored
    when the check reads it again (nothing else compares it: its own values are left out of the strict comparison); a
    stray write meanwhile keeps the marker and stops the start. The next start keeps it as it is then."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    disk.restore(disk.backup())
    with monkeypatch.context() as patch:
        during_the_record(patch, lambda: stray_token(disk, log_scan))
        with pytest.raises(ConfigError):
            disk.start(enabled=True)
    assert MARKER in disk.names() and disk.detection(True).restored
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'the check after revoking did not pass')
    assert disk.start(enabled=True) == restore_lock.Outcome(restored=True) and MARKER not in disk.names()


def test_a_quarantine_directory_that_does_not_stay_one_stops_the_start(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 E (.quarantine-* 不會被當帳號載入; HM-13b review S-2): every quarantine directory the guard found or made
    must still be one when the check lists profiles/ again; one gone meanwhile (here moved to another name right
    before the record) keeps the marker and stops the start."""
    disk = with_profiles(tmp_path, log_scan, orphan=False)
    old = disk.layout.profiles / profiles.quarantine_name(Q, OLD_QUARANTINE)
    disk.restore(disk.backup())
    with monkeypatch.context() as patch:
        during_the_record(patch, lambda: os.rename(old, old.with_name('moved-away')))
        with pytest.raises(ConfigError):
            disk.start(enabled=True)
    assert MARKER in disk.names() and disk.detection(True).restored
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'the check after revoking did not pass')


def test_a_default_profile_that_cannot_be_written_keeps_the_restore_and_stops(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 B: a write of the default profile that fails keeps the marker and stops the start (the other profiles
    are revoked all the same: nothing that could be revoked is left); the next start finishes."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    disk.restore(disk.backup())
    real = ProductStore.change_token

    def change_token(self, token, *, action):
        if self.directory == disk.data:
            raise ConfigError('durable state write failed; manual recovery required')
        return real(self, token, action=action)
    with monkeypatch.context() as patch:
        patch.setattr(ProductStore, 'change_token', change_token)
        with pytest.raises(ConfigError):
            disk.start(enabled=True)
    assert MARKER in disk.names() and disk.tokens()[0] is not None
    assert disk.tokens(A)[0] is None and disk.tokens(B)[0] is None
    assert ('WARNING', restore_lock.NOT_REVOKED % ('default', 'ConfigError')) in guard_lines(log_scan)
    assert disk.start(enabled=True).default_revoked and disk.tokens()[0] is None


def test_a_record_that_cannot_be_saved_keeps_the_restore_and_stops(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 D: the restore record not saved keeps the marker and stops the start."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    disk.restore(disk.backup())
    real = os.replace

    def refused(source, target, *args, **kwargs):
        if os.fspath(target).endswith(profiles.RESTORE_RECORD_NAME):
            raise OSError(5, 'Input/output error')
        return real(source, target, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(os, 'replace', refused)
        with pytest.raises(ConfigError):
            disk.start(enabled=True)
    assert MARKER in disk.names() and not (disk.data / profiles.RESTORE_RECORD_NAME).exists()
    assert not [name for name in disk.names() if name.startswith('.' + profiles.RESTORE_RECORD_NAME)]
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'the restore record could not be saved')
    assert disk.start(enabled=True).restored and record_of(disk)['restore'] is not None


def crash_disk(tmp_path, log_scan):
    """A restored disk for the fault injection: the default profile, A (indexed, with receipts), B (an orphan) and C
    (indexed, its writer lock missing in the backup: quarantined), receipts in four journals (HM-27: the Origin
    policy's beside it too)."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    disk.add(C)
    receipts = {where: disk.receipt(where) for where in (DEFAULT, A, 'index', 'origin')}
    backup = disk.backup()
    break_state(backup / 'profiles' / C, 'no writer lock')
    return disk, backup, receipts, disk.held()


def finished(disk, held, receipts):
    """What a finished guard left: no restore to see, every token of S revoked, new and distinct child tokens, C
    quarantined once, every old receipt 410, every archive holding the backup's receipt, the record written."""
    assert MARKER not in disk.names() and disk.detection(True) == rd.Detection(False, True, rd.CONSISTENT)
    children = [disk.tokens(where)[1] for where in (DEFAULT, A, B)]
    assert all(disk.tokens(where)[0] is None for where in (DEFAULT, A, B))
    assert len(set(children)) == 3 and not set(children) & held
    assert [profiles.parse_quarantine_name(name)[0] for name in disk.quarantines()] == [C]
    assert profiles.scan_profiles(disk.layout).profiles == (A, B)
    for where, operation in receipts.items():
        assert disk.replay(operation, where) == RESTORED
        config = {'index': disk.layout.index, 'origin': disk.layout.origin_policy}.get(where)
        config = config or disk.directory(where) / 'state.json'
        archive = json.loads(config.with_name('.' + config.name + '.operations.json.restored').read_text())
        assert list(archive['receipts']) == [operation]
    assert [row['id'] for row in record_of(disk)['profiles']] == [DEFAULT, A, B]


def test_a_start_stopped_anywhere_is_finished_by_the_next(tmp_path, log_scan):
    """Plan 8.4 F, 10.3 (故障注入：每一步中途中斷): the guard is stopped at every call that changes the disk, before the
    call and right after it; until the marker is gone the restore stays visible, and the next start finishes the
    job. A finished start's archives keep the backup's receipts (a rerun never archives the empty journal it wrote)."""
    disk, backup, receipts, held = crash_disk(tmp_path, log_scan)
    disk.restore(backup)
    counting = StopAt()
    disk.start_under(counting, enabled=True)
    finished(disk, held, receipts)
    total = counting.count
    assert total >= 40 and counting.calls[-2:] == [('unlink', MARKER), ('fsync', None)]
    for after in (False, True):
        for nth in range(1, total + 1):
            disk.restore(backup)
            with pytest.raises(Crash):
                disk.start_under(StopAt(nth, after=after), enabled=True)
            if MARKER in disk.names():
                assert disk.detection(True).restored
            else:  # stopped after the marker went: everything was done before
                assert (after, nth) in ((True, total - 1), (False, total), (True, total))
            disk.start(enabled=True)
            finished(disk, held, receipts)


def test_a_full_disk_stops_the_start_until_there_is_room(tmp_path, log_scan):
    """10.3 (磁碟滿): nothing can be created, written or synced: the start stops, the restore stays visible and no state
    or journal is lost (each is still the backup's); with room again the next start finishes."""
    disk, backup, receipts, held = crash_disk(tmp_path, log_scan)
    disk.restore(backup)
    states = {where: (disk.directory(where) / 'state.json').read_bytes() for where in (DEFAULT, A, B)}
    with pytest.raises(ConfigError):  # the start's own store was opened before the disk filled up
        disk.start_under(StopAt(fail={'open', 'write', 'fsync'}, error=DISK_FULL), enabled=True)
    assert MARKER in disk.names() and disk.detection(True).restored
    for where, raw in states.items():
        assert (disk.directory(where) / 'state.json').read_bytes() == raw
    for where, operation in receipts.items():
        assert disk.replay(operation, where) == 'completed'
    disk.start(enabled=True)
    finished(disk, held, receipts)


# ---- the receipts (FM-07; contract 3.5, 4.1, 9 #67) ----

def test_each_restore_keeps_one_archive_and_old_ids_answer_410(tmp_path, log_scan):
    """Every profile keeps one archive (.restored): a second restore replaces the first one's; ids of both timelines
    answer 410 operation_restored; a new id is a new operation; a journal the guard wrote and nothing used since is
    not archived again (its restored_before_ms moves forward)."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    first = disk.receipt(A)
    backup = disk.backup()
    disk.restore(backup)
    disk.start(enabled=True)
    config = disk.layout.profile(A) / 'state.json'
    journal = config.with_name('.state.json.operations.json')
    archive = config.with_name('.state.json.operations.json.restored')
    assert list(json.loads(archive.read_text())['receipts']) == [first]
    fresh = json.loads(journal.read_text())
    assert fresh['receipts'] == {} and fresh['restored_before_ms'] >= int(first.split('.')[0])
    second = disk.receipt(A)
    again = disk.backup()
    disk.restore(again)
    disk.start(enabled=True)
    assert list(json.loads(archive.read_text())['receipts']) == [second]
    assert [disk.replay(operation, A) for operation in (first, second)] == [RESTORED, RESTORED]
    assert disk.replay(f'{int(datetime.now(timezone.utc).timestamp() * 1000)}.{"n" * 16}', A) == 'new'
    disk.restore(disk.backup())  # nothing happened since the last restore: its journal holds no receipt
    before = json.loads(journal.read_text())['restored_before_ms']
    disk.start(enabled=True)
    assert list(json.loads(archive.read_text())['receipts']) == [second]
    assert json.loads(journal.read_text())['restored_before_ms'] > before


def test_a_slow_clock_never_lets_a_restored_id_through(tmp_path, log_scan):
    """The new journal's cutoff is never below the archived journal's newest operation id (as PaaS
    _read_journal_floor): a host clock behind the backup's receipts still refuses every one of them."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    operation = disk.receipt(A)
    disk.restore(disk.backup())
    behind = datetime.fromtimestamp(int(operation.split('.')[0]) / 1000 - 3600, timezone.utc)
    assert disk.start(enabled=True, now=lambda: behind).restored
    journal = json.loads((disk.layout.profile(A) / '.state.json.operations.json').read_text())
    assert journal['restored_before_ms'] == int(operation.split('.')[0])
    assert disk.replay(operation, A) == RESTORED


def test_a_far_future_id_in_a_restored_journal_moves_the_cutoff_one_retention_period_at_most(tmp_path, log_scan):
    """A forged backup whose journal holds an id years ahead cannot make every new id 410 for years: the cutoff follows
    the journal's newest id only up to one retention period (24 h) past the restore."""
    disk = Disk(tmp_path, log_scan)
    disk.receipt()
    journal = disk.data / '.state.json.operations.json'
    value = json.loads(journal.read_text())
    (key, item), = value['receipts'].items()
    value['receipts'] = {'9' * 13 + key[13:]: item}
    journal.write_text(json.dumps(value))
    journal.chmod(0o600)
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    assert operations.archive_for_restore(disk.data / 'state.json', now) == 'archived'
    assert json.loads(journal.read_text())['restored_before_ms'] == now + operations.TTL_MS


def test_an_archive_left_without_its_new_journal_gets_one(tmp_path, log_scan):
    """operations.archive_for_restore stopped between moving the journal and writing the new one: the next call writes
    the new one (old ids 410), and with neither a journal nor an archive it writes nothing."""
    disk = Disk(tmp_path, log_scan)
    config = disk.data / 'state.json'
    operation = disk.receipt()
    journal = config.with_name('.state.json.operations.json')
    os.replace(journal, journal.with_name(journal.name + '.restored'))
    assert operations.archive_for_restore(config, 2 ** 41) == 'renewed'
    assert disk.replay(operation) == RESTORED
    other = disk.layout.root / 'other.json'
    assert operations.archive_for_restore(other, 2 ** 41) == 'none' and not list(disk.data.glob('.other.json*'))


def test_an_archive_left_without_its_new_journal_keeps_the_floor_of_a_slow_clock(tmp_path, log_scan):
    """Stopped between the two moves, then run again with a host clock behind the backup's receipts: the new journal's
    cutoff is still not below the archive's newest operation id (as for a journal not yet moved, c5999ed), so that id
    answers 410 operation_restored, never a new operation."""
    disk = Disk(tmp_path, log_scan)
    config = disk.data / 'state.json'
    operation = disk.receipt()
    journal = config.with_name('.state.json.operations.json')
    os.replace(journal, journal.with_name(journal.name + '.restored'))
    made = int(operation.split('.')[0])
    assert operations.archive_for_restore(config, made - 3_600_000) == 'renewed'
    assert json.loads(journal.read_text())['restored_before_ms'] == made
    assert disk.replay(operation) == RESTORED


def test_a_journal_from_before_this_slice_still_reads(tmp_path, log_scan):
    """The new optional key restored_before_ms only appears in journals the guard wrote: every journal written before
    keeps reading as before, and a malformed value refuses the journal (503)."""
    disk = Disk(tmp_path, log_scan)
    operation = disk.receipt()
    assert disk.replay(operation) == 'completed'
    journal = disk.data / '.state.json.operations.json'
    value = json.loads(journal.read_text())
    assert set(value) == {'version', 'key', 'expired_before_ms', 'receipts'}
    for bad in (True, -1, 1.5, '1'):
        journal.write_text(json.dumps({**value, 'restored_before_ms': bad}))
        assert disk.replay(operation) == (503, 'operation_journal_unavailable')


# ---- HM-27 (merged after HM-13b and HM-13c): the add-on's Origin policy and its receipts ----

ORIGIN_POLICY_BYTES = b'{"version":1,"mode":"enforce","allowed_origins":["https://claude.ai"]}'


def restored_as(path, kind, content):
    """What a backup holds at path: content (a 0600 file), nothing, or a directory a forged backup put there."""
    if kind == 'a directory':
        path.mkdir()
        (path / 'kept').write_bytes(b'')
    elif kind != 'absent':
        path.write_bytes(content)
        path.chmod(0o600)


@pytest.mark.parametrize('receipts', ['kept', 'absent', 'not JSON', 'a directory'])
@pytest.mark.parametrize('policy', ['saved', 'absent', 'not JSON', 'a directory'])
def test_a_restore_leaves_the_origin_policy_as_it_came_back_and_renews_its_receipts(tmp_path, log_scan, policy,
                                                                                    receipts):
    """HM-27 with the guard (contract 1.3, 3.5, 8, 9 #67, #120): the add-on's Origin policy (origin-policy.json, the
    panel's save of a switched-on product) holds no credential and the guard never opens it: saved, absent or one the
    add-on cannot use, the restore leaves it exactly as it came back, and the start goes on (origin_policy.py reads it
    once the product serves: an unusable one refuses the secret path, tests/test_origin_policy.py). Its receipts beside
    it (.origin-policy.json.operations.json) are the index's kind: the journal the restore brought back, readable or
    not, becomes the one archive and a new journal refuses every older operation id with 410 operation_restored, also
    where the backup had none (a save made after the backup is lost with the restore, and is not taken as a new one)."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()  # the first switched-on start: the sentinel
    kept = disk.receipt('origin') if receipts == 'kept' else None  # a save before the backup
    backup = disk.backup()
    restored_as(backup / profiles.ORIGIN_POLICY_NAME, policy,
                ORIGIN_POLICY_BYTES if policy == 'saved' else b'not a policy')
    if receipts != 'kept':
        restored_as(backup / profiles.ORIGIN_POLICY_OPERATIONS_NAME, receipts, b'not a journal')
    lost = disk.receipt('origin')  # a save after the backup: lost with the restore
    disk.restore(backup)
    name = profiles.ORIGIN_POLICY_NAME
    as_restored = {key: facts for key, facts in tree(disk.data).items() if key.split('/')[0] == name}
    when, clock, _ = guard_clock()
    assert disk.start(enabled=True, now=clock) == restore_lock.Outcome(restored=True)
    assert {key: facts for key, facts in tree(disk.data).items() if key.split('/')[0] == name} == as_restored
    assert bool(as_restored) is (policy != 'absent')
    journal = disk.data / profiles.ORIGIN_POLICY_OPERATIONS_NAME
    archive = journal.with_name(journal.name + operations.RESTORED_SUFFIX)
    fresh = json.loads(journal.read_text())
    assert fresh['receipts'] == {} and fresh['restored_before_ms'] >= int(when.timestamp() * 1000)
    if receipts == 'kept':
        assert list(json.loads(archive.read_text())['receipts']) == [kept]
    elif receipts == 'not JSON':
        assert archive.read_bytes() == b'not a journal'  # archived as it was
    elif receipts == 'a directory':
        assert (archive / 'kept').exists()
    else:
        assert not os.path.lexists(archive)  # nothing to archive: a new journal all the same
    for operation in filter(None, (kept, lost)):
        assert disk.replay(operation, 'origin') == RESTORED
    assert not [line for _, line in guard_lines(log_scan) if 'Origin' in line or 'not finished' in line]
    assert disk.start(enabled=True) == restore_lock.Outcome()  # the next start: nothing to do


def test_receipts_beside_the_origin_policy_that_cannot_be_archived_stop_the_start(tmp_path, log_scan):
    """As the index's (contract 1.3, 9 #120): a journal that is a directory beside an archive that is a file cannot be
    moved there (a forged backup): its own line, the start stops with every marker kept and the policy untouched,
    every start again until another backup is restored. Removing what blocks it lets the next start finish."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    backup = disk.backup()
    restored_as(backup / profiles.ORIGIN_POLICY_NAME, 'saved', ORIGIN_POLICY_BYTES)
    restored_as(backup / profiles.ORIGIN_POLICY_OPERATIONS_NAME, 'a directory', None)
    restored_as(backup / (profiles.ORIGIN_POLICY_OPERATIONS_NAME + operations.RESTORED_SUFFIX), 'file', b'archived')
    disk.restore(backup)
    with pytest.raises(ConfigError):
        disk.start(enabled=True)
    assert MARKER in disk.names() and disk.detection(True).restored
    assert (disk.data / profiles.ORIGIN_POLICY_NAME).read_bytes() == ORIGIN_POLICY_BYTES
    assert ('WARNING', restore_lock.ORIGIN_NOT_ARCHIVED) in guard_lines(log_scan)
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'receipts could not be archived')
    (disk.data / (profiles.ORIGIN_POLICY_OPERATIONS_NAME + operations.RESTORED_SUFFIX)).unlink()
    assert disk.start(enabled=True) == restore_lock.Outcome(restored=True)
    assert MARKER not in disk.names()


def test_switched_off_without_profile_data_a_restore_leaves_the_origin_policy_and_its_receipts_alone(tmp_path,
                                                                                                    log_scan):
    """Plan 3.3, 7.1; contract 1.2, 1.3, 9 #121: a product switched off again (plan 7.4) keeps its Origin policy and its
    receipts on disk, never read while it is off (HM-27 review S-6 (b)). Without profile data a restore there is
    today's: the panel's notice and the marker only (HM-13c); the policy and its journal stay exactly as restored, no
    archive and no new journal (as the default profile's receipts: an earlier save replays as completed)."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    kept = disk.receipt('origin')
    restored_as(disk.data / profiles.ORIGIN_POLICY_NAME, 'saved', ORIGIN_POLICY_BYTES)
    disk.restore(disk.backup())
    names = (profiles.ORIGIN_POLICY_NAME, profiles.ORIGIN_POLICY_OPERATIONS_NAME)
    as_restored = {key: facts for key, facts in tree(disk.data).items() if key in names}
    assert disk.start(enabled=False) == restore_lock.Outcome(restored=True)
    assert {key: facts for key, facts in tree(disk.data).items() if key in names} == as_restored
    assert set(as_restored) == set(names)
    assert not os.path.lexists(disk.data / (profiles.ORIGIN_POLICY_OPERATIONS_NAME + operations.RESTORED_SUFFIX))
    assert disk.replay(kept, 'origin') == 'completed'
    assert guard_lines(log_scan) == [('WARNING', restore_lock.KEPT_NOTICE)]


# ---- UC-24 (plan 8.4: 三個會發生的情境) ----

def test_the_three_restore_situations_of_uc24(tmp_path, log_scan):
    """(i) a backup from before HM-13 restored, its old image started, then updated: no marker, no sentinel, no record,
    no profile data: the first switched-on start only makes the sentinel (nothing revoked; the documented gap, §8.8
    #69). (ii) Supervisor kept the current image for old data: the entrypoint marked the root-owned restore: guarded.
    (iii) a restore of the same version: marker and sentinel: guarded."""
    old = Disk(tmp_path / 'i', log_scan)
    token = old.tokens()
    assert old.start(enabled=True) == restore_lock.Outcome() and old.tokens() == token
    assert old.detection(True) == rd.Detection(False, True, rd.CONSISTENT)
    mixed = Disk(tmp_path / 'ii', log_scan)
    mixed.add(A)
    mixed.restore(mixed.backup())  # the old data, no sentinel yet; the current entrypoint's marker
    assert mixed.start(enabled=True) == restore_lock.Outcome(restored=True, default_revoked=True, revoked=(A,))
    same = with_profiles(tmp_path / 'iii', log_scan, orphan=False, quarantine=False)
    same.restore(same.backup())
    assert same.start(enabled=True) == restore_lock.Outcome(restored=True, default_revoked=True, revoked=(A,))


# ---- the guard's own names (HM-13a review SF-7) ----

@pytest.mark.parametrize('name', [profiles.SENTINEL_NAME, profiles.INSTANCE_RECORD_NAME,
                                  profiles.INSTANCE_RECORD_TEMPORARY_NAME, MARKER, profiles.REVOKE_ALL_MARKER_NAME])
def test_a_directory_at_one_of_the_guards_names_is_moved_aside(tmp_path, log_scan, name):
    """A restored directory at the sentinel's, its record's, the record's temporary, the marker's or the revoke-all
    marker's name (a forged backup: the restore repair accepts directories) is moved aside to
    <name>.quarantine-<UTC>, never deleted: the sentinel is rebuilt, the markers go, and the next start is an ordinary
    one (without it, every rebuild failed and the add-on never started again)."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    backup = disk.backup()
    target = backup / name
    if target.exists():
        target.unlink()
    target.mkdir()
    (target / 'kept').write_bytes(b'')
    disk.restore(backup, marker=name != MARKER)
    _, clock, stamp = guard_clock()
    assert disk.start(enabled=True, now=clock).restored
    assert (disk.data / (name + '.quarantine-' + stamp) / 'kept').exists()
    if name in (profiles.SENTINEL_NAME, profiles.INSTANCE_RECORD_NAME):
        assert (disk.data / name).is_file()  # rebuilt
    else:
        assert name not in disk.names()
    assert disk.detection(True) == rd.Detection(False, True, rd.CONSISTENT)
    assert disk.start(enabled=True) == restore_lock.Outcome()


@pytest.mark.parametrize('where', ['the restore record', "the default profile's receipts archive",
                                   "a profile's receipts archive", "the index's receipts archive",
                                   "the Origin policy's receipts archive"])
def test_a_directory_at_a_name_the_guard_writes_is_moved_aside(tmp_path, log_scan, where):
    """HM-13b review S-1 (SF-7 for the guard's other names): a restored directory where the guard saves the restore
    record, or where it moves a journal to its archive (a forged backup), is moved aside to <name>.quarantine-<UTC>,
    never deleted; the record and every archive are saved and every old receipt answers 410 (without it, every start
    stopped there). HM-27: the archive of the receipts beside the add-on's Origin policy too."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    receipts = {key: disk.receipt(key) for key in (DEFAULT, A, 'index', 'origin')}
    backup = disk.backup()
    state, index, origin = (operations.journal_path(Path(name)).name + operations.RESTORED_SUFFIX
                            for name in ('state.json', profiles.INDEX_NAME, profiles.ORIGIN_POLICY_NAME))
    directory, name = {'the restore record': ('.', profiles.RESTORE_RECORD_NAME),
                       "the default profile's receipts archive": ('.', state),
                       "a profile's receipts archive": (f'profiles/{A}', state),
                       "the index's receipts archive": ('.', index),
                       "the Origin policy's receipts archive": ('.', origin)}[where]
    (backup / directory / name).mkdir()
    (backup / directory / name / 'kept').write_bytes(b'')
    disk.restore(backup)
    _, clock, stamp = guard_clock()
    aside = name + '.quarantine-' + stamp
    assert disk.start(enabled=True, now=clock) == restore_lock.Outcome(restored=True, default_revoked=True,
                                                                       revoked=(A,))
    assert (disk.data / directory / aside / 'kept').exists() and (disk.data / directory / name).is_file()
    for key, operation in receipts.items():
        assert disk.replay(operation, key) == RESTORED
    assert ('WARNING', restore_lock.SET_ASIDE % (name, aside) if directory == '.' else
            restore_lock.SET_ASIDE_IN_PROFILE % ('aaaaaaaa', name, aside)) in guard_lines(log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()


def test_the_names_set_aside_are_the_ones_the_guard_writes():
    """profiles.ASIDE_NAMES (what the guard may move aside) are its own names, the receipts archives as operations
    names them (HM-27: the Origin policy's receipts too, whose journal operations names as it names the index's; the
    policy itself is no name of the guard's: it never writes, renames or removes it)."""
    assert profiles.RECEIPT_ARCHIVE_NAMES == tuple(operations.journal_path(Path(name)).name + operations.RESTORED_SUFFIX
                                                   for name in ('state.json', profiles.INDEX_NAME,
                                                                profiles.ORIGIN_POLICY_NAME))
    for config, journal in ((profiles.INDEX_NAME, profiles.INDEX_OPERATIONS_NAME),
                            (profiles.ORIGIN_POLICY_NAME, profiles.ORIGIN_POLICY_OPERATIONS_NAME)):
        assert operations.journal_path(Path(config)).name == journal
    assert profiles.ORIGIN_POLICY_NAME not in profiles.ASIDE_NAMES
    assert set(profiles.ASIDE_NAMES) == {profiles.SENTINEL_NAME, profiles.INSTANCE_RECORD_NAME,
                                         profiles.INSTANCE_RECORD_TEMPORARY_NAME, MARKER,
                                         profiles.REVOKE_ALL_MARKER_NAME, profiles.RESTORE_RECORD_NAME,
                                         *profiles.RECEIPT_ARCHIVE_NAMES,
                                         profiles.RESTORE_NOTICE_NAME}  # HM-13c: the panel's restore notice


def test_an_unlistable_profiles_entry_is_reported_and_nothing_in_it_is_served(tmp_path, log_scan):
    """A restored profiles entry that is not a directory (contract 9 #119): nothing in it can be listed or opened (and
    HM-08 serves no token while profiles/ cannot be listed); the guard says so, revokes the default profile (profile
    data is on disk) and records it, instead of never starting."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    backup = disk.backup()
    (backup / 'profiles').write_bytes(b'not a directory')
    disk.restore(backup)
    assert disk.start(enabled=True) == restore_lock.Outcome(restored=True, default_revoked=True)
    assert record_of(disk)['profiles_directory'] == 'unlistable'
    assert ('WARNING', restore_lock.UNLISTABLE) in guard_lines(log_scan)


@pytest.mark.parametrize('case', ['a restore', 'dormant profiles', 'a restore, its profiles entry not even known'])
def test_a_profiles_directory_that_cannot_be_listed_stops_the_start(tmp_path, log_scan, monkeypatch, case):
    """HM-13b review MF-2 (I9, I13; plan 8.4 E: 不過 → 保留標記、不開 listener): profiles/ is a directory the guard cannot
    list for a while (EMFILE, EIO, ENOMEM, no permission: anything but "not a directory", contract 9 #119), or what it
    is cannot even be looked up. What is in it may hold the backup's tokens, so nothing in it is revoked or served: the
    start stops with every marker kept (only the default profile is revoked first, as its profile data asks). The next
    start that lists it finishes."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    restore = case != 'dormant profiles'
    tokens = {where: disk.tokens(where)[0] for where in (A, B)}
    if restore:
        disk.restore(disk.backup())
    with monkeypatch.context() as patch:
        unlistable_once(patch)
        if case.endswith('not even known'):
            real = os.lstat

            def lstat(path, *args, **kwargs):
                if os.fspath(path) == os.fspath(disk.layout.profiles):
                    raise OSError(errno.EIO, 'Input/output error')
                return real(path, *args, **kwargs)
            patch.setattr(os, 'lstat', lstat)
        with pytest.raises(ConfigError):
            disk.start(enabled=restore)
    assert {where: disk.tokens(where)[0] for where in (A, B)} == tokens and None not in tokens.values()
    assert (MARKER in disk.names()) is restore and not (disk.data / profiles.RESTORE_RECORD_NAME).exists()
    assert guard_lines(log_scan)[0] == ('WARNING', restore_lock.UNLISTABLE)
    assert guard_lines(log_scan)[-1] == ('WARNING', restore_lock.UNFINISHED % 'the profiles directory cannot be listed')
    assert disk.start(enabled=restore) == (
        restore_lock.Outcome(restored=True, default_revoked=True, revoked=(A, B)) if restore
        else restore_lock.Outcome(dormant=2, revoked=(A, B)))
    assert all(disk.tokens(where)[0] is None for where in (A, B)) and MARKER not in disk.names()


def test_a_restore_of_states_as_large_as_the_store_takes_still_finishes(tmp_path, log_scan):
    """The record shows each profile's policy as stored, and the store takes a state of up to 64 KiB. The default
    profile, nineteen indexed profiles and ten orphans (a deletion's rmtree that failed) with policies that large (each
    policy validator at its bound) make a record over 1 MiB: it fits RECORD_LIMIT (2 MiB), so their restore
    finishes instead of stopping at every start."""
    disk = Disk(tmp_path, log_scan)
    assert disk.start(enabled=True) == restore_lock.Outcome()
    store = disk.store()
    try:
        store.update(disabled=[f'tool_{n:03d}_' + 't' * 119 for n in range(250)],
                     denied_operations={f'tool_{n:03d}': ['op_' + f'{n:03d}' + 'o' * 121] for n in range(100)},
                     odoo_allowed_methods=[f'model_{n:03d}.method_' + 'm' * 234 for n in range(60)])
    finally:
        store.close()
    indexed = [f'{number:08x}' + 'a' * 16 for number in range(19)]
    orphans = [f'{number:08x}' + 'b' * 16 for number in range(10)]
    for profile_id in indexed:
        disk.add(profile_id, label='Ledger indexed ' + profile_id[:8])  # copies the default policy (DQ-02)
    for profile_id in orphans:
        disk.add(profile_id, indexed=False, label='Ledger orphan ' + profile_id[:8])
    disk.restore(disk.backup())
    assert disk.start(enabled=True).restored
    for where in (DEFAULT, *indexed, *orphans):
        assert disk.tokens(where)[0] is None
        assert 60_000 < (disk.directory(where) / 'state.json').stat().st_size < 65_536
    assert 1048576 < (disk.data / profiles.RESTORE_RECORD_NAME).stat().st_size <= restore_lock.RECORD_LIMIT == 2 * 1048576
    assert [row['id'] for row in record_of(disk)['profiles']] == [DEFAULT, *sorted(indexed + orphans)]
    assert MARKER not in disk.names()


@pytest.mark.parametrize('product', sorted(products.NO_PROFILE_PRODUCTS))
def test_a_profile_directory_of_a_product_without_profiles_is_revoked(tmp_path, log_scan, product):
    """HM-07 review S-06 (handed to HM-13b): OpenDesign and Odoo Manage never create a profile, but existing_only still
    opens a profile directory that came back with a restore (a backup put together by hand): profile data without the
    sentinel's record reads as a restore, so the guard revokes it and, with profile data on disk, the default profile
    (DQ-03 (b)); the next start finds both revoked and does nothing more."""
    disk = Disk(tmp_path, log_scan, product)
    default = disk.state()
    state = {**default, 'token': secrets.token_urlsafe(32), 'child_token': secrets.token_urlsafe(32)}
    log_scan.watch(state['token'], state['child_token'])
    os.mkdir(disk.layout.profiles, 0o700)
    os.mkdir(disk.layout.profile(B), 0o700)
    for name, raw in (('.writer.lock', b''), ('state.json', json.dumps(state).encode())):
        fd = os.open(disk.layout.profile(B) / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, raw)
        finally:
            os.close(fd)
    outcome = disk.start(enabled=False)
    assert outcome == restore_lock.Outcome(restored=True, dormant=1, default_revoked=True, revoked=(B,))
    assert disk.tokens(B)[0] is None and disk.tokens(B)[1] != state['child_token'] and disk.tokens()[0] is None
    assert disk.start(enabled=False) == restore_lock.Outcome(dormant=1)


# ---- HM-10's interrupted deletion and index quarantine meet the guard ----

def test_the_guard_meets_an_interrupted_deletion_and_index_quarantine(tmp_path, log_scan):
    """HM-10 handed over: a backup taken while a deletion was half way (the directory without its state, the index
    still listing it, a pending profile.delete receipt beside the index), with an old quarantined index file and a
    pending "revoke all". The half-deleted directory is quarantined, every other profile revoked, the pending
    deletion's id answers 410, the quarantined index file is not touched, both markers go."""
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    disk.add(B)
    journal = operations.OperationJournal(disk.layout.index, results=operations.PROFILE_RESULTS, subjects=True)
    pending = f'{int(datetime.now(timezone.utc).timestamp() * 1000)}.{"p" * 16}'
    data, _, fingerprint = journal.inspect(pending, 'profile.delete', 'restore-guard-tester', B)
    journal.begin(pending, data, 'profile.delete', 'restore-guard-tester', fingerprint, subject=B)
    (disk.data / 'profiles.json.quarantine-20261101T000000Z').write_bytes(b'{"version": 1}')
    (disk.layout.profile(B) / 'state.json').unlink()  # the deletion was removing the directory
    os.close(os.open(disk.data / profiles.REVOKE_ALL_MARKER_NAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    backup = disk.backup()
    disk.restore(backup)
    before = (disk.data / 'profiles.json.quarantine-20261101T000000Z').read_bytes()
    when, clock, _ = guard_clock()  # after the pending receipt
    outcome = disk.start(enabled=True, now=clock)
    assert outcome == restore_lock.Outcome(restored=True, revoke_all=True, default_revoked=True, revoked=(A,),
                                           quarantined=(profiles.quarantine_name(B, when),))
    assert disk.replay(pending, 'index') == RESTORED
    assert (disk.data / 'profiles.json.quarantine-20261101T000000Z').read_bytes() == before
    assert MARKER not in disk.names() and profiles.REVOKE_ALL_MARKER_NAME not in disk.names()


# ---- the order of a start (plan 8.4; contract 7 啟動順序) ----

async def run_until_listening(args, events, *, module=run_product):
    """run_product.run (or apps/n8n/run.py's run) with the outside replaced, until both listeners serve: events
    records the guard's start and end, every Supervisor made, every child started and every listener made."""
    class Recorded(NoProcessSupervisor):
        def __init__(self, *a, **k):
            events.append('supervisor')
            super().__init__(*a, **k)

        def _start_child(self):
            events.append('child')
            super()._start_child()

    class Listener(run_product.Listener):  # HM-25: n8n's runtime is run_product's too
        def __init__(self, config):
            events.append('listener')
            super().__init__(config)

        async def serve(self, sockets=None):
            events.append('serving')
            self.started = True
            while not self.should_exit:
                await asyncio.sleep(.01)
    real = restore_lock.guard

    def guard(*a, **k):
        events.append('guard')
        outcome = real(*a, **k)
        events.append('guarded')
        return outcome

    async def administrator(user):
        return user == ADMIN['X-Remote-User-Id']

    def client(*a, **k):
        if k.get('transport') is None or isinstance(k['transport'], profile_runtime.ListenerGuard):
            k['transport'] = httpx.MockTransport(MockChild(args.product, args.data))
        return GENUINE_CLIENT(*a, **k)
    with pytest.MonkeyPatch.context() as patch:
        owner = profile_runtime  # HM-05: run_product's profile is made there (HM-25: n8n's too)
        patch.setattr(owner, 'Supervisor', Recorded)
        patch.setattr(owner.httpx, 'AsyncClient', client)
        patch.setattr(run_product, 'make_ha_admin_verifier', lambda: administrator)
        patch.setattr(run_product, 'Listener', Listener)
        patch.setattr(restore_lock, 'guard', guard)
        if module is not run_product:
            patch.setattr(module, 'prepare_catalog', lambda: None)
        task = asyncio.create_task(module.run(args))
        try:
            async with asyncio.timeout(15):
                while events.count('serving') < 2:
                    if task.done():
                        task.result()
                        raise AssertionError('the runtime ended before its listeners served')
                    await asyncio.sleep(.01)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@pytest.mark.parametrize('switched_on', [True, False])
async def test_the_guard_finishes_before_any_child_or_listener(tmp_path, log_scan, monkeypatch, switched_on):
    """Contract 7: legacy migration, then the guard, then the default profile, then the additional ones; the guard has
    finished before any Supervisor exists, any child starts or any listener is made, switched on or off."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    disk.restore(disk.backup())
    if switched_on:
        monkeypatch.setattr(features, 'MULTI_PROFILE_PRODUCTS', frozenset({PRODUCT}))
        monkeypatch.setattr(profile_runtime, 'STAGGER_SECONDS', 0.05)
    events = []
    args = SimpleNamespace(data=disk.data, product=PRODUCT, host='127.0.0.1', admin_port=8099, mcp_port=8081)
    await run_until_listening(args, events)
    assert events[:2] == ['guard', 'guarded'] and {'supervisor', 'listener'} <= set(events[2:])
    assert disk.tokens()[0] is None and MARKER not in disk.names()


async def test_n8n_runs_the_guard_before_its_child_and_listeners(tmp_path, log_scan):
    """apps/n8n/run.py too (not gated: every product's next release)."""
    import run as n8n_run
    disk = Disk(tmp_path, log_scan, 'n8n')
    disk.restore(disk.backup())
    events = []
    args = SimpleNamespace(data=disk.data, host='127.0.0.1', admin_port=8099, mcp_port=8081, product='n8n')
    await run_until_listening(args, events, module=n8n_run)
    assert events[:2] == ['guard', 'guarded'] and MARKER not in disk.names()


async def test_a_guard_that_does_not_finish_serves_nothing(tmp_path, log_scan, monkeypatch):
    """Plan 8.4 E (不過 → 保留標記、不開 listener): run_product.run raises ConfigError (main: "runtime unavailable")
    before any Supervisor or listener exists; the marker stays."""
    disk = with_profiles(tmp_path, log_scan, quarantine=False)
    disk.restore(disk.backup())
    monkeypatch.setattr(features, 'MULTI_PROFILE_PRODUCTS', frozenset({PRODUCT}))
    lying_revocation(monkeypatch, A)
    events = []
    args = SimpleNamespace(data=disk.data, product=PRODUCT, host='127.0.0.1', admin_port=8099, mcp_port=8081)
    with pytest.raises(ConfigError):
        await run_until_listening(args, events)
    assert events == ['guard'] and MARKER in disk.names()


# ---- the sentinel is never chmodded or chowned (HM-13a's invariant; plan 8.4, 12.3) ----

# Every call that sets a mode, an owner or a time in the image's Python sources, reviewed (runtime_sources() of
# tests/test_upgrade_zero_rewrite.py): what each one targets, and why that is never the sentinel. A new call site fails
# here until it is reviewed and added.
REVIEWED = {
    ('apps/headscale/tests/test_headscale_child.py', 'save_state', 'chmod'): 'test code (never run by the add-on)',
    ('apps/headscale/tests/test_headscale_child.py', 'state_path', 'chmod'): 'test code (never run by the add-on)',
    ('apps/headscale/tests/test_headscale_child.py',
     'test_missing_symlink_duplicate_and_wrong_mode_state_fail_closed', 'chmod'): 'test code (never run by the add-on)',
    ('packages/mcp-admin-core/mcp_admin_core/config.py', 'Store.__init__', 'chmod'):
        "the store's own directory (/data/mcp, or profiles/<id>), never a file",
    ('packages/mcp-admin-core/mcp_admin_core/config.py', 'Store._owned_directory', 'fchmod'):
        "an additional profile's directory, through the descriptor it opened",
    ('packages/mcp-admin-core/mcp_admin_core/config.py', 'Store._owned_lock', 'fchmod'):
        "the store's .writer.lock, through its descriptor",
    ('packages/mcp-admin-core/mcp_admin_core/config.py', 'Store.load', 'fchmod'):
        "the store's state.json, through the descriptor it reads",
    ('packages/mcp-admin-core/mcp_admin_core/capacity_metrics.py', 'write_evidence', 'fchmod'):
        'the opt-in capacity snapshot temporary file in /tmp, mode 0600 before atomic replacement; never /data/mcp',
    ('packages/mcp-admin-core/mcp_admin_core/operations.py', 'OperationJournal._read', 'fchmod'):
        'the operation journal, through the descriptor it reads',
    # HM-27 (merged after HM-13b and HM-13c): exactly 0600 whatever the umask, before the rename puts it in place
    ('packages/mcp-admin-core/mcp_admin_core/origin_policy.py', 'PolicyFile.write', 'fchmod'):
        "the Origin policy's new temporary file (.origin-policy.json-<hex>), through its descriptor",
    ('packages/mcp-admin-core/mcp_admin_core/profiles.py', 'ensure_profiles_directory', 'fchmod'):
        'profiles/, through its descriptor',
    ('packages/mcp-admin-core/mcp_admin_core/profiles.py', 'write_index', 'fchmod'):
        "the index's new temporary file, through its descriptor",
    ('packaging/entrypoint.py', '_reown_restored', 'chmod'): 'the restore repair (a restore replaced the sentinel)',
    ('packaging/entrypoint.py', '_reown_restored', 'chown'): 'the restore repair (a restore replaced the sentinel)',
    ('packaging/entrypoint.py', '_reown_restored', 'fchmod'): 'the restore repair (a restore replaced the sentinel)',
    ('packaging/entrypoint.py', '_reown_restored', 'fchown'): 'the restore repair (a restore replaced the sentinel)',
    ('packaging/entrypoint.py', '_repair_restored', 'fchmod'): '/data/mcp itself, at the end of the restore repair',
    ('packaging/entrypoint.py', '_repair_restored', 'fchown'): '/data/mcp itself, at the end of the restore repair',
    ('packaging/entrypoint.py', 'prepare_data', 'fchown'): 'a /data/mcp it just created',
}
MODE_AND_OWNER = frozenset({'chmod', 'fchmod', 'lchmod', 'chown', 'fchown', 'lchown', 'utime', 'copymode',
                            'copystat', 'chflags', 'lchflags'})


def mode_and_owner_calls():
    """(file, enclosing function, call name) of every call named in MODE_AND_OWNER in the image's Python sources."""
    found = {}
    for path in runtime_sources():
        def visit(node, scope):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    visit(child, scope + (child.name,))
                    continue
                if isinstance(child, ast.Call):
                    callee = child.func
                    name = callee.attr if isinstance(callee, ast.Attribute) else getattr(callee, 'id', None)
                    if name in MODE_AND_OWNER:
                        key = (str(path.relative_to(ROOT)), '.'.join(scope) or '<module>', name)
                        found[key] = found.get(key, 0) + 1
                visit(child, scope)
        visit(ast.parse(path.read_text(), str(path)), ())
    return found


def test_every_mode_and_owner_call_site_is_reviewed():
    """Plan 8.4 (HM-13b 加測試掃描所有 chmod／chown 呼叫點): the sentinel's ctime is its identity; every call that could
    change it by a mode, an owner or a time is listed here with its target. restore_lock and restore_detect have none."""
    found = mode_and_owner_calls()
    assert set(found) == set(REVIEWED) and set(found.values()) == {1}
    assert not [key for key in found if key[0].endswith(('restore_lock.py', 'restore_detect.py'))]


def recorded_targets(monkeypatch):
    """Every inode a mode, owner or time call is made on from now on, by any module (os is wrapped; pathlib's chmod
    goes through os.chmod)."""
    targets = []

    def wrapped(real, follow):
        def call(target, *args, **kwargs):
            try:
                if isinstance(target, int):
                    info = os.fstat(target)
                else:
                    info = os.stat(target, dir_fd=kwargs.get('dir_fd'),
                                   follow_symlinks=follow and kwargs.get('follow_symlinks', True))
                targets.append((info.st_dev, info.st_ino))
            except OSError:
                pass
            return real(target, *args, **kwargs)
        return call
    for name, follow in (('chmod', True), ('chown', True), ('utime', True), ('lchown', False), ('fchmod', True),
                         ('fchown', True), ('lchmod', False)):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, wrapped(getattr(os, name), follow))
    return targets


def sentinel_key(data):
    info = os.lstat(Path(data) / profiles.SENTINEL_NAME)
    return info.st_dev, info.st_ino


async def test_nothing_chmods_or_chowns_the_sentinel(tmp_path, log_scan, monkeypatch):
    """Every path that writes the data directory while the add-on runs or starts, with every mode, owner and time call
    recorded: the switched-on runtime with profiles (starts, token changes, a profile created and deleted through 8099),
    a "revoke all", a restore and its guard, a dormant start. The sentinel's inode is never a target, and after each
    phase it is still the file its record names (restore detection: consistent)."""
    from test_profile_admin_api import Panel, children_of, csrf_of
    disk = with_profiles(tmp_path, log_scan, orphan=False, quarantine=False)
    monkeypatch.setattr(profiles, 'port_occupied', lambda port: None)
    monkeypatch.setattr(profiles, 'memory_limit_mib', lambda: None)
    monkeypatch.setattr(profiles, 'available_memory_mib', lambda: 5120)
    targets = recorded_targets(monkeypatch)
    key = sentinel_key(disk.data)  # each phase below checks the targets it made (an inode number freed is reused)
    async with multi_profile_runtime(PRODUCT, disk.data, children=children_of(disk.data, (A,))) as runtime:
        panel = Panel(runtime, await csrf_of(runtime))
        for profile_id in (DEFAULT, A):
            async with runtime.admin(profile_id) as admin:
                boot = (await admin.get('/api/bootstrap', headers=ADMIN)).json()
                rotated = await admin.post('/api/token/rotate', headers={
                    **ADMIN, 'X-CSRF-Token': boot['csrf'], 'If-Match': '"' + boot['configuration']['revision'] + '"',
                    'Idempotency-Key': f'{int(datetime.now(timezone.utc).timestamp() * 1000)}.{"r" * 16}'})
                assert rotated.status_code == 200
                log_scan.watch(rotated.json()['token'])
        created = await panel.create('Kept Desk')
        assert created.status_code == 201, created.content
        log_scan.watch('Kept Desk', kind='name')
        assert (await panel.delete(created.json()['id'])).status_code == 200
    assert key not in targets and disk.detection(True).sentinel == rd.CONSISTENT
    targets.clear()
    store = ProductStore(disk.data, PRODUCT)
    try:
        assert {item.result for item in restore_lock.revoke_all(store, PRODUCT).results} == {'revoked'}
    finally:
        store.close()
    assert key not in targets and disk.detection(True).sentinel == rd.CONSISTENT
    disk.restore(disk.backup())
    disk.start(enabled=True)  # the restore made a new sentinel and the guard another: only consistency says anything
    assert disk.detection(True).sentinel == rd.CONSISTENT
    key = sentinel_key(disk.data)
    targets.clear()
    assert disk.start(enabled=False).dormant == 1
    assert key not in targets and disk.detection(False).sentinel == rd.CONSISTENT
