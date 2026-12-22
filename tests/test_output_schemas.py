"""Only reviewed schema pins can change public metadata; no resolver or network."""
import copy
from contextlib import closing
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess

import httpx
import pytest

from mcp_admin_core import output_schemas as contracts
from mcp_admin_core.policy import filter_list, listed_tool
from mcp_admin_core.products import ProductStore, TOOLS
from mcp_admin_core.surface import listing
from mcp_admin_core.tool_snapshot import LISTED
from test_tool_snapshot import own_listing

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'packages/mcp-admin-core/mcp_admin_core/output_schemas.json').read_text())
ENTRIES = DATA['entries']
# output_schemas.json records source-commit bytes. Later source edits get
# separate current-byte pins so the historical source commit remains verifiable.
CURRENT_POST_SOURCE_BYTES = {
    # Private LiteLLM health probe; the reviewed public output schemas remain unchanged.
    'apps/litellm/vendor/woow_litellm_mcp_server/server.py': (
        'litellm', '468d00f2f5827e383340000fc95e3b2fa549d3027a00241c941fc6c6d337b263'),
    # HA EMQX child middleware registration; output schemas are unchanged.
    'apps/emqx/vendor/emqx_mcp_server/server.py': ('emqx', '96bfac5d9c1cbe74d2df6d74eaebb65af64b9ced39354471bd3540d874d4bc89'),
    'packaging/unit.sh': ('n8n', '11f9b98b98c41777c3deeab8d78195c09577d22f0353ece60f994bd34ebefec4'),
    # The SQL-test tool's public write hint changed; its output pin did not.
    'apps/emqx/vendor/emqx_mcp_server/tools/integration.py': (
        'emqx', '89c6f167d6b9487a2ae6373ab498dd9eef9911895effe9e6d7c0c61c9ac4841d'),
    # HM-33: hermes_cron's description gains PaaS #156's two sentences (text only); its input and output schemas and
    # its handler do not change.
    # 2026-12-21 (woow-mcp-server #165, f8ef747a): the Dashboard login keeps the HTTPX cookie jar it was issued
    # (__Host-/__Secure- session cookie name, domain and path), requires {"ok": true} and a live session cookie, and
    # _dashboard_client takes httpx.Cookies; hermes_session's project read requires a sessions list. Private helpers
    # only: no tool, docstring, input or output schema change (docs/tool-surface.json changes only this digest).
    'apps/hermes/vendor/hermes_mcp_server/server.py': (
        'hermes', '9d2670fca1fb551fc62524543a01b0f24c22d6c68b30434cdd8319abe5244cd6'),
    # HM-32: the EMQX client asks for no idle backend connection (PaaS #135); no tool, schema or handler change.
    'apps/emqx/vendor/emqx_mcp_server/lifespan.py': (
        'emqx', 'acf72dc8655d6b702a600e4e936b4bfddfdb137824747de91022085f21e9d44b'),
    # HM-23 (PaaS #153): emqx_list_subscriptions' match_topic text (topics.py); emqx_prometheus_stats asks for
    # text/plain and refuses empty text (cluster.py, errors.py); a value a URL cannot carry gets the fixed
    # EMQX_DESTINATION_DENIED (_common.py, deps.py). No input or output schema or handler result shape changes.
    # PaaS #160 (topics.py again, and registry.py): emqx_list_topics' description no longer says that a topic missing
    # from the list has no subscriber (the docstring, and the registry's one-line text); text only, the tool's inputs,
    # output schema and handler are the ones before.
    'apps/emqx/vendor/emqx_mcp_server/tools/topics.py': (
        'emqx', '7e9e3704f60717a5b1cca317c0ae3d2d78ff0d0e1eac22e71d0a3fc3feec412b'),
    'apps/emqx/vendor/emqx_mcp_server/registry.py': (
        'emqx', '30d439ba0363a3caa9aa692260b88605d9970843d87ef80d3b8b765265d9f625'),
    'apps/emqx/vendor/emqx_mcp_server/tools/cluster.py': (
        'emqx', '4504eeddaf71a69d87acdfb671202f706a20b0199472284bbaee529a83df5dea'),
    'apps/emqx/vendor/emqx_mcp_server/errors.py': (
        'emqx', '313642a43e2f82c2260d868385e9eb1e28839ff8decd955fdf4ba178a27758dc'),
    'apps/emqx/vendor/emqx_mcp_server/tools/_common.py': (
        'emqx', '4498443ea16462a52621645b3b6625198fe0f20b12166fa7c7c9197557502b67'),
    'apps/emqx/vendor/emqx_mcp_server/deps.py': (
        'emqx', 'fef905c6b76e7b07e6a0c67264ae2981e0c4e2aaeb5ebf4a57927ed2eac95261'),
    # HM-04: the child port is a parameter (3000 by default); HM-20: WOOW_MCP_DENY_LOOPBACK once n8n is switched on;
    # HM-25: an additional profile's child (HOME, its own catalog copy, --port, none without a backend); its review: the
    # copy made through directory descriptors and again for another backend; HM-25 security review S-1 (2026-11-25): comments
    # only. No tool, schema or handler change.
    'apps/n8n/n8n_adapter.py': ('n8n', 'c26630383366d7bc36619e2e651abb070881f0fbeeb526a145d53a380c8a01e1'),
    # HM-20: loopback refusal for the configured instance behind WOOW_MCP_DENY_LOOPBACK; HM-25 security review S-1
    # (2026-11-25): the same refusal in createPinnedAgents, for the webhook, chat and form clients' connections; no
    # tool, schema or handler change.
    'apps/n8n/backend_policy.cjs': ('n8n', '665aed20ed757fd5baac46dd80de9fb0166f3cd1f205eac9db76f5e8c81806e6'),
    # HM-13b: the boot guard (restore_lock.guard) before the child and the listeners, and the bootstrap's
    # dormant_profiles; HM-13c: the restore notice (restore_lock.read_notice) for the bootstrap; HM-25: the runtime is
    # run_product's (the n8n adapter); no tool, schema or handler change.
    'apps/n8n/run.py': ('n8n', '71d86351c716ed6f40b25ca337205930686531f450fc16bc088f37bff2e13360'),
    'apps/hermes/launch.py': ('hermes', '68ebc3f2b72d59001fb9e26d7836fb47cd4c82d68676b15babe4d1f5ac9f8903'),
    # 0.4.14, 0.4.15 and 0.5.0 releases: the ARG BUILD_VERSION default changes (0.4.13 -> 0.4.14 -> 0.4.15 -> 0.5.0, n8n's own
    # version line from train B's 0.5.0); 0.4.15 also moves the Node base image 26.12.1 -> 26.13.1 (both FROM lines and the
    # node version check; Node CVEs fixed in 26.13.1). 2026-12-02: the shared generated OS upgrade block
    # pins all four PAM binaries and zlib to their fixed versions in the verified 20261201T194039Z snapshot;
    # the four earlier package pins stay. No tool, schema or handler change; historical source bytes stay pinned.
    # 2026-12-22 (Hermes 0.5.1 run 50914414177, cve-blocked): the same block moves to the verified 20261215T201358Z
    # snapshot and adds util-linux (8 binaries), glibc (libc6, libc-bin) and shadow (login, passwd) fixed versions;
    # the nine earlier pins stay. n8n's version is unchanged; no tool, schema or handler change.
    'apps/n8n/Dockerfile': ('n8n', 'b8ad2c9da106fc0a21490a05a5c9106e771d5ea46809373e0597a554bf911295'),
    # 0.4.14 and Headscale 0.4.19 releases: only dnspython 2.9.0 -> 2.9.2 in the child's lock (GHSA-vvf4-9x63-8xvv, a fixable
    # High the release scanner blocks; email-validator's dependency). No tool, schema or handler change.
    'apps/emqx/uv.lock': ('emqx', '297392a4f80abe5723b9518b1f7379ad64a1b638931e328577caf1e9f4fce16a'),
    'apps/litellm/uv.lock': ('litellm', '2e0157b5577feddfa53735f0230f826984767d579be8a851f59877deb8709dd6'),
    'apps/nextcloud/uv.lock': ('nextcloud', 'c5a1e3314a52c2518cc6a90bee0412decb123dd44713fea57b92fa2ace1b6453'),
    'apps/headscale/uv.lock': ('headscale', '5be6369410710dd909ee9946bddfb696926ee614c50efb287c7cf3b67f9fd2f5'),
}


@pytest.mark.parametrize('entry', ENTRIES, ids=lambda e: e['product'] + '/' + e['tool'])
def test_audited_schema_is_exact_and_isolated(entry):
    product, name, schema = entry['product'], entry['tool'], entry['schema']
    returned = contracts.reviewed_output_schema(product, name, copy.deepcopy(schema))
    assert returned == schema and returned is not schema
    returned.clear()
    assert contracts.reviewed_output_schema(product, name, schema) == schema
    assert contracts._digest(product, name, schema) == entry['binding_sha256']
    snapshot = next(t for t in LISTED[product] if t['name'] == name)
    assert snapshot['outputSchema'] == schema
    # Child-controlled product/title cannot select a pin for another product.
    assert contracts.reviewed_output_schema('wrong-product', name, schema) is None
    assert contracts.reviewed_output_schema(product, 'unreviewed-tool', schema) is None


def test_exact_source_bytes_are_reviewed_not_guessed_from_type_hints():
    assert {p: sum(e['product'] == p for e in ENTRIES) for p in DATA['sources']} == {
        'litellm': 35, 'nextcloud': 8, 'odoo': 41, 'n8n': 2, 'hermes': 11,
        'emqx': 39, 'headscale': 11, 'opendesign': 1}
    seen_current_pins = set()
    for product, source in DATA['sources'].items():
        assert source['ha_commit'] == {
            'litellm': 'e142a6e43170625fed945bc3eb4a4e45327559bf',
            'nextcloud': '9da728e13676264e0ab6c7cab2f79db0a2436eca',
            'odoo': '825b2a98bbf60373ccf269b9e2bf9e8eb665312b',
            'n8n': '1cbfcb9ddff30947e11ddfa92fd0b0f3ecdffff8',
            'hermes': 'c7baac6b21ce88a78a077179c3d6e6baa65498f0',
            'emqx': 'e142a6e43170625fed945bc3eb4a4e45327559bf',
            'headscale': '659ad84b158616a3d51bb7de61fccabee17e36f5',
            'opendesign': '659ad84b158616a3d51bb7de61fccabee17e36f5',
        }[product]
        ancestor = subprocess.run(
            ('git', '-c', f'safe.directory={ROOT}', 'merge-base', '--is-ancestor', source['ha_commit'], 'HEAD'),
            cwd=ROOT, capture_output=True, check=False,
        )
        assert ancestor.returncode == 0, (
            product, 'source commit not reachable from candidate',
            {name: subprocess.run(
                ('git', '-c', f'safe.directory={ROOT}', 'rev-parse', argument),
                cwd=ROOT, capture_output=True, check=False,
            ).stdout.decode().strip() for name, argument in (
                ('head', 'HEAD'), ('shallow', '--is-shallow-repository'),
                ('toplevel', '--show-toplevel'),
            )},
        )
        for name, expected in source['files'].items():
            if name in CURRENT_POST_SOURCE_BYTES:
                assert product == CURRENT_POST_SOURCE_BYTES[name][0]
                assert expected != CURRENT_POST_SOURCE_BYTES[name][1]
                seen_current_pins.add(name)
            current = CURRENT_POST_SOURCE_BYTES[name][1] if name in CURRENT_POST_SOURCE_BYTES else expected
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == current, name
            # A commit label must reproduce the recorded bytes, not merely pass a
            # hard-coded string assertion while the current worktree has new files.
            historical = subprocess.run(
                ('git', '-c', f'safe.directory={ROOT}', 'show', f"{source['ha_commit']}:{name}"),
                cwd=ROOT, capture_output=True, check=False,
            )
            assert historical.returncode == 0, (product, name, 'source commit unreadable')
            assert hashlib.sha256(historical.stdout).hexdigest() == expected, (product, name)
    assert seen_current_pins == set(CURRENT_POST_SOURCE_BYTES)
    assert 'woow_backend_probe' not in {e['tool'] for e in ENTRIES}
    assert 'get_file_content' not in {e['tool'] for e in ENTRIES}  # resource/content result, no output schema
    assert 'litellm_spend_logs' not in {e['tool'] for e in ENTRIES}  # no declared structured contract
    assert {e['handler_source'] for e in ENTRIES if e['product'] == 'odoo'} == {'apps/odoo/uv.lock'}
    assert DATA['sources']['odoo']['package'] == 'odoo-mcp==1.3.0'
    assert {e['handler_source'] for e in ENTRIES if e['product'] == 'n8n'} == {
        'apps/n8n/patches/fix_workflow_output_schema.py'}
    assert DATA['sources']['n8n']['package'] == 'n8n-mcp==2.96.2'
    assert {e['handler_source'] for e in ENTRIES if e['product'] == 'hermes'} == {
        'apps/hermes/vendor/hermes_mcp_server/server.py'}
    assert DATA['sources']['hermes']['sdk'] == {'mcp': '2.3.0', 'mcp-types': '2.3.0'}
    hermes_hashes = {e['tool']: e['schema_sha256'] for e in ENTRIES if e['product'] == 'hermes'}
    assert len(hermes_hashes) == 11
    assert hashlib.sha256(json.dumps(hermes_hashes, sort_keys=True,
        separators=(',', ':')).encode()).hexdigest() == (
        '442e23b55b5db7a24604296aa51f46c286383232576383b69b662a727aa3b83e')
    assert DATA['sources']['emqx']['sdk'] == {'fastmcp': '4.1.3', 'mcp': '2.3.0', 'mcp-types': '2.3.0'}
    emqx = {e['tool']: e for e in ENTRIES if e['product'] == 'emqx'}
    assert len(emqx) == 39
    assert all(e['handler_source'].startswith('apps/emqx/vendor/emqx_mcp_server/tools/')
               and e['handler_source'] in DATA['sources']['emqx']['files'] for e in emqx.values())
    assert hashlib.sha256(json.dumps({name: e['schema_sha256'] for name, e in emqx.items()},
        sort_keys=True, separators=(',', ':')).encode()).hexdigest() == (
        'dd6ef3dcc321b5537147b0a3df36a7dd1e98930de655c5dddbd0c1850715e0c0')
    receipt = json.loads((ROOT / 'docs/provenance/emqx-39-source-schemas.json').read_text())
    assert receipt['tool_count'] == 39
    assert receipt['scope'] == 'source and offline SDK declarations only, not OCI runtime or same broker'
    assert receipt['counts'] == {
        'paas_vs_ha_child_input_equal': 39, 'paas_vs_ha_gateway_input_equal': 39,
        'paas_vs_ha_child_output_equal': 39, 'paas_vs_ha_gateway_output_equal': 0,
        'paas_child_output_present': 39, 'ha_child_output_present': 39,
        'ha_gateway_output_present': 0}
    assert {name: row['ha_child_output_sha256'] for name, row in receipt['rows'].items()} == {
        name: entry['schema_sha256'] for name, entry in emqx.items()}
    headscale = {e['tool']: e for e in ENTRIES if e['product'] == 'headscale'}
    assert len(headscale) == 11
    assert all(e['schema'] == {'type': 'object'} for e in headscale.values())
    assert {e['handler_source'] for e in headscale.values()} == {
        'apps/headscale/vendor/headscale_mcp_server/server.py'}
    opendesign = [e for e in ENTRIES if e['product'] == 'opendesign']
    assert len(opendesign) == 1 and opendesign[0]['tool'] == 'read_file'
    assert opendesign[0]['schema'] == {
        'properties': {'result': {'title': 'Result', 'type': 'string'}},
        'required': ['result'], 'title': 'read_fileOutput', 'type': 'object'}
    assert opendesign[0]['handler_source'] == (
        'apps/opendesign/vendor/opendesign_mcp_server/od_mcp_server.py')


def test_n8n_workflow_issue_details_match_reviewed_object_response():
    schemas = {e['tool']: e['schema'] for e in ENTRIES if e['product'] == 'n8n'}
    assert set(schemas) == {'validate_node', 'validate_workflow'}
    workflow = schemas['validate_workflow']
    assert all(workflow['properties'][kind]['items']['properties']['details'] == {'type': 'object'}
               for kind in ('errors', 'warnings'))


def test_odoo_local_refs_are_bounded_and_external_refs_are_rejected():
    odoo = {e['tool']: e['schema'] for e in ENTRIES if e['product'] == 'odoo'}
    assert len(odoo) == 41
    for name in ('schema_catalog', 'list_models', 'search_employee', 'search_holidays'):
        assert contracts._safe_schema(odoo[name]), name
    assert not contracts._safe_schema({'type': 'object', 'properties': {
        'x': {'$ref': 'https://example.invalid/schema'}}})
    assert not contracts._safe_schema({'type': 'object', 'properties': {
        'x': {'$ref': '#/$defs/Missing'}}})
    assert not contracts._safe_schema({'type': 'object', '$defs': {
        'Loop': {'$ref': '#/$defs/Loop'}}, 'properties': {
        'x': {'$ref': '#/$defs/Loop'}}})
    assert not contracts._safe_schema({'type': 'object', 'description': 'bad\nheader'})
    assert not contracts._safe_schema({'type': 'object', 'default': {'from_child': True}})


def test_emqx_scalar_defaults_keep_the_reviewed_vocabulary_bounded():
    good = {'type': 'object', 'properties': {
        'retained': {'type': 'integer', 'default': 0},
        'succeeded': {'type': 'boolean', 'default': True},
    }}
    assert contracts._safe_schema(good)
    for value in (1.5, [], {}, 1000001, -1000001, True):
        wrong = copy.deepcopy(good)
        wrong['properties']['retained']['default'] = value
        assert not contracts._safe_schema(wrong)
    wrong = copy.deepcopy(good)
    wrong['properties']['succeeded']['default'] = 1
    assert not contracts._safe_schema(wrong)


def test_emqx_changed_child_contract_does_not_leak_through_gateway():
    schema = next(e['schema'] for e in ENTRIES if e['product'] == 'emqx'
                  and e['tool'] == 'emqx_broker_stats')
    changed = copy.deepcopy(schema)
    changed['properties']['retained']['default'] = 1
    assert contracts._safe_schema(changed)
    assert contracts.reviewed_output_schema('emqx', 'emqx_broker_stats', changed) is None
    assert contracts.reviewed_output_schema('emqx', 'emqx_broker_stats', schema) == schema


def test_headscale_and_opendesign_changed_child_contracts_are_omitted():
    assert contracts.reviewed_output_schema('headscale', 'headscale_health',
                                            {'type': 'object', 'additionalProperties': True}) is None
    read_file = next(e['schema'] for e in ENTRIES if e['product'] == 'opendesign'
                     and e['tool'] == 'read_file')
    changed = copy.deepcopy(read_file)
    changed['properties']['result']['type'] = 'integer'
    assert contracts.reviewed_output_schema('opendesign', 'read_file', changed) is None
    assert contracts.reviewed_output_schema('opendesign', 'read_file', read_file) == read_file


@pytest.mark.parametrize('candidate', [None, True, [], 'object', {}, {'type': 'array'},
    {'type': 'object'}, {'type': 'object', 'additionalProperties': False},
    {'type': 'object', '$ref': 'https://schema.invalid/private'},
    {'type': 'object', '$ref': '#/$defs/Local', '$defs': {'Local': {'type': 'object'}}},
    {'type': 'object', '$id': 'https://schema.invalid/'},
    {'type': 'object', 'properties': {'x': {'type': 'string', 'pattern': '(a+)+$'}}},
    {'type': 'object', 'properties': {'x': {'type': 'string', 'format': 'uri'}}},
    {'type': 'object', 'properties': {'x': {'$dynamicRef': 'https://schema.invalid/'}}},
    {'type': 'object', 'x-unknown': True},
    {'type': 'object', 'additionalProperties': True, 'description': 'child supplied text'},
    {'type': 'object', 'additionalProperties': 1},
    {'type': 'object', 'properties': [], 'required': ['x']},
])
def test_changed_unknown_external_and_unsupported_schema_is_omitted(candidate):
    assert contracts.reviewed_output_schema('litellm', 'litellm_list_models', candidate) is None


def test_cycles_and_deep_or_oversize_schema_fail_closed():
    cycle = {'type': 'object'}; cycle['properties'] = {'loop': cycle}
    assert contracts.reviewed_output_schema('litellm', 'litellm_list_models', cycle) is None
    assert contracts.reviewed_output_schema('litellm', 'litellm_list_models',
        {'type': 'object', 'properties': {'x' * 50000: {'type': 'string'}}}) is None


@pytest.mark.parametrize('tamper', ['digest', 'product', 'duplicate', 'external_ref',
                                    'pattern', 'format_boolean', 'format_float', 'missing_file'])
def test_packaged_registry_corruption_does_not_open_a_general_relay(tmp_path, monkeypatch, tamper):
    data = copy.deepcopy(DATA); entry = data['entries'][0]
    if tamper == 'format_boolean': data['format'] = True
    if tamper == 'format_float': data['format'] = 1.0
    if tamper == 'digest': entry['binding_sha256'] = '0' * 64
    if tamper == 'product': entry['product'] = 'another-product'
    if tamper == 'duplicate': data['entries'].append(entry)
    if tamper in ('external_ref', 'pattern'):
        entry['schema'] = {'type': 'object', 'properties': {'x': (
            {'$ref': 'https://schema.invalid/'} if tamper == 'external_ref' else {'type': 'string', 'pattern': '(a+)+$'})}}
        # Even a recomputed digest cannot bless a new schema vocabulary.
        entry['binding_sha256'] = contracts._digest(entry['product'], entry['tool'], entry['schema'])
        entry['schema_sha256'] = hashlib.sha256(contracts._encoded(entry['schema'])).hexdigest()
    path = tmp_path / 'pins.json'
    if tamper != 'missing_file': path.write_text(json.dumps(data))
    monkeypatch.setattr(contracts, '_DATA', path); contracts._reviewed.cache_clear()
    try:
        assert contracts.reviewed_output_schema('litellm', 'litellm_list_models', ENTRIES[0]['schema']) is None
    finally:
        contracts._reviewed.cache_clear()


def test_only_output_schema_is_added_existing_metadata_rules_remain():
    name = 'litellm_update_model'; local = TOOLS['litellm'][name]
    tool = {'name': name, 'product': 'litellm', 'inputSchema': {'type': 'object'},
            'outputSchema': {'type': 'object', 'additionalProperties': True},
            'description': 'D', 'title': 'T', 'icons': [{'src': 'https://x.invalid'}],
            '_meta': {'secret': 'x'}, 'execution': {'taskSupport': 'required'},
            'annotations': {'readOnlyHint': True, 'idempotentHint': True, 'destructiveHint': False,
                            'openWorldHint': False, 'title': 'A', 'extra': True}}
    before = listed_tool(tool, local)
    after = listed_tool(tool, local, product='litellm')
    assert after.pop('outputSchema') == tool['outputSchema']
    assert before == after and before['annotations'] == {'title': 'A'}
    assert set(before) == {'name', 'inputSchema', 'description', 'title', 'annotations'}
    assert 'outputSchema' not in listed_tool(tool, replace(local, child_schema=False), product='litellm')
    assert 'outputSchema' not in listed_tool({k:v for k,v in tool.items() if k != 'outputSchema'}, local, product='litellm')


@pytest.mark.parametrize('product', ['litellm', 'nextcloud', 'odoo', 'hermes', 'emqx'])
async def test_fallback_output_schema_stable_and_policy_still_filters(tmp_path, product):
    available = {'child': 'backoff', 'ready': False, 'backend': 'unknown', 'reason': None}
    with closing(ProductStore(tmp_path / product, product)) as store:
        first = await own_listing(store, product, available)
        second = await own_listing(store, product, available)
        assert first == second
        expected = {'litellm': 35, 'nextcloud': 8, 'odoo': 41, 'hermes': 11, 'emqx': 39}[product]
        assert sum('outputSchema' in t for t in first['tools']) == expected
        name = {'litellm': 'litellm_update_model', 'nextcloud': 'delete_file_checked',
                'odoo': 'chatter_post', 'hermes': 'hermes_chat', 'emqx': 'emqx_kick_client'}[product]
        store.update(disabled=[name])
        disabled = await own_listing(store, product, available)
        assert name not in {t['name'] for t in disabled['tools']}
        assert next(t for t in listing(product) if t['name'] == name)['outputSchema']
        store.update(disabled=[], enabled_write_tools=[])
        no_grant = await own_listing(store, product, available)
        assert name not in {t['name'] for t in no_grant['tools']}


async def test_n8n_fallback_exposes_only_corrected_validator_contracts(tmp_path):
    available = {'child': 'backoff', 'ready': False, 'backend': 'unknown', 'reason': None}
    with closing(ProductStore(tmp_path / 'n8n', 'n8n')) as store:
        first = await own_listing(store, 'n8n', available)
        assert {t['name'] for t in first['tools'] if 'outputSchema' in t} == {
            'validate_node', 'validate_workflow'}
        store.update(disabled=['validate_node'])
        denied = await own_listing(store, 'n8n', available)
        assert 'validate_node' not in {t['name'] for t in denied['tools']}
        assert {t['name'] for t in denied['tools'] if 'outputSchema' in t} == {'validate_workflow'}


def test_first_entry_and_cursor_rules_still_apply(tmp_path):
    with closing(ProductStore(tmp_path, 'litellm')) as store:
        name='litellm_list_models'; tools=[{'name':name,'outputSchema':{'type':'object'}},
            {'name':name,'outputSchema':ENTRIES[0]['schema']}, {'name':'unknown','outputSchema':ENTRIES[0]['schema']}]
        result=filter_list({'result':{'tools':tools,'nextCursor':'next','_meta':{'x':1}}},TOOLS['litellm'],store.load())['result']
        assert list(result)==['tools','nextCursor'] and len(result['tools'])==1
        assert 'outputSchema' not in result['tools'][0]  # duplicate cannot supply a later accepted schema
