"""Odoo's mandatory candidate OCI stage: twenty real children, on the owned mock backend.

Called by container_profiles.stage inside release.yaml's disposable, 5 GiB / 2 CPU candidate container. No build,
Ingress bypass or production backend. Uses the actual packaged entrypoint, stores, tokens, watchdog and restore guard.
Fixture creation uses the panel's storage primitives while stopped; HTTP create/refuse-21 is covered by core tests.
Only aggregate numbers and fixed failure messages leave the container; captured runtime logs never leave it.
"""
import json
from pathlib import Path
import tempfile
import time

import container_profiles as checks
from mcp_admin_core import restore_detect

EXTRAS = 19
UP_SECONDS = 180  # twenty children still start through the unchanged two-slot stagger
MIB = 1024 * 1024


def memory_snapshot(root=Path('/sys/fs/cgroup')):
    """Read the actual container's cgroup counters, v2 or v1; unavailable counters fail this acceptance gate."""
    if (root / 'memory.max').is_file():
        limit = int((root / 'memory.max').read_text())
        peak = int((root / 'memory.peak').read_text())
        events = dict(line.split() for line in (root / 'memory.events').read_text().splitlines())
        oom = int(events['oom_kill'])
    else:
        root = root / 'memory'
        limit = int((root / 'memory.limit_in_bytes').read_text())
        peak = int((root / 'memory.max_usage_in_bytes').read_text())
        events = dict(line.split() for line in (root / 'memory.oom_control').read_text().splitlines())
        oom = int(events['oom_kill'])
    assert limit == 5120 * MIB and 0 <= peak <= limit and oom >= 0, 'Odoo acceptance needs its 5 GiB cgroup'
    return {'limit_mib': limit // MIB, 'peak_mib': round(peak / MIB, 2), 'oom_kill': oom}


def check_private_log(log, found):
    log.seek(0)
    raw = log.read()
    hidden = [value for _, _, token, child in found for value in (token, child) if value]
    hidden.extend(checks.LABELS[:EXTRAS])
    assert all(value.encode() not in raw for value in hidden), 'profile credential or label exposed in runtime log'


async def ordinary_start(probe, client, created, found, *, kill_one):
    """Every child must serve its own sessions; a normal stop/restart must preserve every credential."""
    ports = [port for _, port, _, _ in found]
    message = checks.initialize_message()
    with tempfile.TemporaryFile() as log:
        began = time.monotonic()
        process = probe.start(log)
        try:
            await probe.ready_listener(client, process)
            pids = await checks.profiles_up(probe, process, ports, timeout=UP_SECONDS)
            up = time.monotonic() - began
            await checks.check_routing(client, found, message)
            await checks.check_child_bearers(probe, client, [(label, port, child) for label, port, _, child in found],
                                              message)
            checks.check_resources(process, pids)
            assert checks.child_ports(probe, process) == pids, 'unexpected child restart during twenty-account routing'
            if kill_one:
                pids = await checks.kill_one(probe, process, ports[-1])
                # The last additional profile must recover with its existing bearer and secret URL too.
                await checks.check_routing(client, found, message)
            assert checks.child_ports(probe, process) == pids, 'unexpected child restart after watchdog recovery'
            assert checks.credentials(probe.DATA, created) == found, 'ordinary start changed profile credentials'
            stopped = checks.stop_within(probe, process)
            process = None
        finally:
            if process is not None and process.poll() is None:
                probe.stop(process)
        check_private_log(log, found)
    return {'startup_seconds': round(up, 2), 'stop_seconds': round(stopped, 2)}


async def stage(probe, client):
    assert probe.APP == 'odoo', 'twenty-account probe is Odoo only'
    started = time.monotonic()
    memory_before = memory_snapshot()
    data = Path(probe.DATA)
    checks.check_marker_ended(data)
    consistent = checks.detected(False, restore_detect.CONSISTENT)
    assert checks.detect_as_runtime(data) == consistent, 'sentinel not made by the runtime'
    created = checks.create_profiles(probe, count=EXTRAS)
    found = checks.credentials(data, created)
    assert len(created) == EXTRAS and len(found) == 20, 'candidate did not create twenty accounts'
    assert len({value for _, _, token, child in found for value in (token, child)}) == 40, 'profile tokens not isolated'
    before = checks.restore_picture(data, created)
    first = await ordinary_start(probe, client, created, found, kill_one=True)
    restart = await ordinary_start(probe, client, created, found, kill_one=False)
    assert checks.restore_picture(data, created) == before, 'normal restart changed saved accounts or index'
    assert checks.detect_as_runtime(data) == consistent, 'sentinel touched by the runtime'
    entries = len(checks.tree_snapshot(data))
    restored, _ = probe.restore_as_supervisor()
    with tempfile.TemporaryFile() as log:
        process = probe.start(log)
        try:
            await probe.ready_listener(client, process)
            checks.check_revoked_restore(data, restored, before, created)
            pids = await checks.profiles_up(probe, process, [port for _, port, _, _ in found], timeout=UP_SECONDS)
            await checks.check_refused(client, found, checks.initialize_message())
            assert checks.child_ports(probe, process) == pids, 'unexpected child restart after restore'
            checks.stop_within(probe, process)
            process = None
        finally:
            if process is not None and process.poll() is None:
                probe.stop(process)
        probe.check_restore_log(log, len(restored) + 1, revoked=[label for label, _, _, _ in found])
        check_private_log(log, found + checks.credentials(data, created))
    assert checks.detect_as_runtime(data) == consistent, 'restore did not finish'
    checks.tree_snapshot(data)
    memory = memory_snapshot()
    assert memory['oom_kill'] == memory_before['oom_kill'] == 0, 'candidate suffered an OOM kill'
    print('PASS Odoo twenty-account OCI/mock: ' + json.dumps({
        'accounts': len(found), 'first': first, 'restart': restart, 'memory': memory,
        'unexpected_child_restarts_after_ready': 0, 'watchdog_recoveries': 1, 'restore_revoked': len(found),
        'tree_entries': entries, 'elapsed_seconds': round(time.monotonic() - started, 2), 'ha_e2e': False,
    }, sort_keys=True))
