"""Pinned child contracts. No arbitrary commands/env or legacy admin imports.

The W2b allowlists are deliberately bounded; docs/tool-surface.json enumerates
all upstream tools and the individually deferred capabilities.
"""
from pathlib import Path
from datetime import datetime, timezone
import ipaddress
import json
import re
import secrets
from urllib.parse import unquote, urlsplit, urlunsplit
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, AfterValidator, field_validator, model_validator

from . import features, identity_fields
from .access import masked_token
from .config import FRESH_WRITES_ENABLED, ConfigError, State, Store, http_url
from .lifecycle import CHILD_PORT, ChildSpec, child_port_text
from .odoo_methods import AllowedMethods, FIELD as ODOO_ALLOWED_METHODS
from .policy import Tool
from .surface import FULL_PRODUCTS, full_tools

PRODUCTS = ('odoo', 'odoo-manage', 'hermes', 'opendesign', 'emqx', 'litellm', 'nextcloud', 'headscale')
Product = Literal['n8n', 'odoo', 'odoo-manage', 'hermes', 'opendesign', 'emqx', 'litellm', 'nextcloud', 'headscale']
ROOT = Path(__file__).resolve().parents[3]
URL = Annotated[str, AfterValidator(http_url)]


def backend_destination(value):
    """A URL that apps/runtime/backend_policy.Destination refuses on every call: '.'/'..' path segments, '%' or '\\'
    after percent-decoding, a metadata host name; also an empty '?' or '#', or an '@' in the authority, which the
    parsers drop or read differently. A non-ASCII host never matches: the policy compares it with the IDNA (xn--) host
    httpx sends."""
    parts = urlsplit(value)
    path = unquote(parts.path)
    if ('%' in path or '\\' in path or any(part in ('.', '..') for part in path.split('/'))
            or '?' in value or '#' in value or '@' in parts.netloc
            or (parts.hostname or '').lower().rstrip('.') in ('metadata', 'metadata.google.internal', 'instance-data')):
        raise ValueError('URL refused by the backend policy')
    if not (parts.hostname or '').isascii():
        raise ValueError('use the ASCII (xn--) form of an internationalized host name')
    return value


def credential(value):
    if not value or len(value) > 8192 or any(not 32 <= ord(c) <= 126 for c in value):
        raise ValueError('invalid credential')
    return value


Credential = Annotated[str, AfterValidator(credential)]
Name = Annotated[str, Field(min_length=1, max_length=256, pattern=r'^[A-Za-z0-9_@. -]+$')]


class Connection(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)


class OdooConnection(Connection):
    url: URL
    database: Name
    username: Name
    password: Credential = Field(repr=False)


class ManageConnection(Connection):
    url: URL
    database: Name
    username: Name
    api_key: Credential = Field(repr=False)
    # module requires an ALREADY installed MCP backend module; no full YOLO.
    mode: Literal['read', 'module'] = 'read'


class HermesConnection(Connection):
    gateway_url: URL
    gateway_api_key: Credential = Field(repr=False)
    dashboard_url: URL | None = None
    dashboard_username: Name | None = None
    dashboard_password: Credential | None = Field(default=None, repr=False)

    @model_validator(mode='after')
    def dashboard_complete(self):
        values = (self.dashboard_url, self.dashboard_username, self.dashboard_password)
        if any(v is not None for v in values) and not all(v is not None for v in values):
            raise ValueError('incomplete dashboard connection')
        return self


class OpenDesignConnection(Connection):
    url: URL  # Upstream sends no backend Authorization header.


class EmqxConnection(Connection):
    url: URL
    api_key: Credential = Field(repr=False)
    api_secret: Credential = Field(repr=False)

    @field_validator('url')
    @classmethod
    def base_only(cls, value):
        # The child appends /api/v5 itself: a pasted ".../api/v5" root is saved without it (the PaaS server accepts both).
        parts = urlsplit(value)
        if parts.path.endswith('/api/v5'):
            value = urlunsplit((parts.scheme, parts.netloc, parts.path[:-len('/api/v5')], '', ''))
        if '/api/v5' in urlsplit(value).path:
            raise ValueError('provide the broker base URL')
        return value


class LiteLLMConnection(Connection):
    url: URL
    master_key: Credential = Field(repr=False)

    @field_validator('url')
    @classmethod
    def gateway_root(cls, value):
        # http_url has validated the URL and removed trailing slashes. Only
        # origin-root /v1 is an API suffix; /proxy/v1 is an intentional mount.
        return value[:-3] if urlsplit(value).path == '/v1' else value


class NextcloudConnection(Connection):
    url: URL  # the Nextcloud root URL (NEXTCLOUD_MCP_BASE_URL)
    username: Annotated[str, Field(min_length=1, max_length=256)]
    app_password: Annotated[str, Field(min_length=1, max_length=8192)] = Field(repr=False)

    @field_validator('url')
    @classmethod
    def child_destination(cls, value):
        """Refused when saved, not on every call (backend_destination); the child's Settings refuse the same URLs."""
        return backend_destination(value)

    @field_validator('username', 'app_password')
    @classmethod
    def no_outer_whitespace(cls, value):
        # The child strips both and refuses an empty result (exit 2): refuse blank and padded values when saved.
        if (not value.strip() or value != value.strip()
                or any(ord(c) < 32 or ord(c) == 127 for c in value)):
            raise ValueError('invalid credential')
        return value

    @field_validator('username')
    @classmethod
    def basic_username(cls, value):
        if ':' in value:
            raise ValueError('invalid username')
        return value


class HeadscaleConnection(Connection):
    url: URL
    api_key: Credential = Field(repr=False)

    @field_validator('api_key')
    @classmethod
    def headscale_bearer(cls, value):
        if any(ord(char) <= 32 or ord(char) >= 127 for char in value):
            raise ValueError('Headscale API key must not contain whitespace')
        return value

    @field_validator('url')
    @classmethod
    def api_origin(cls, value):
        # Headscale appends /api/v1 itself. Accept a pasted API root, but no
        # other prefix: the native child and the saved-destination guard must
        # agree on the exact origin that receives this bearer credential.
        parts = urlsplit(value)
        if parts.path == '/api/v1':
            value = urlunsplit((parts.scheme, parts.netloc, '', '', ''))
        elif parts.path:
            raise ValueError('provide the Headscale origin or /api/v1 root')
        return backend_destination(value)


CONNECTIONS = dict(zip(PRODUCTS, (OdooConnection, ManageConnection, HermesConnection,
                                  OpenDesignConnection, EmqxConnection, LiteLLMConnection, NextcloudConnection,
                                  HeadscaleConnection)))
URL_FIELDS = {'odoo': ('url',), 'odoo-manage': ('url',), 'hermes': ('gateway_url', 'dashboard_url'),
              'opendesign': ('url',), 'emqx': ('url',), 'litellm': ('url',), 'nextcloud': ('url',),
              'headscale': ('url',)}
# The address rule of apps/runtime/backend_policy.allowed_address (that module checks its pinned httpx sources when it is
# imported, so the gateway keeps a copy; tests/test_saved_destinations.py fails if the two ever differ).
_V4_DENY = tuple(map(ipaddress.ip_network, (
    '0.0.0.0/8', '169.254.0.0/16', '100.64.0.0/10', '224.0.0.0/4',
    '192.0.0.0/24', '192.0.2.0/24', '192.88.99.0/24', '198.51.100.0/24',
    '203.0.113.0/24', '240.0.0.0/4', '168.63.129.16/32')))
_V6_DENY = tuple(map(ipaddress.ip_network, ('2002::/16', '2001::/32', '2001:db8::/32', 'fd00:ec2::254/128')))


def allowed_address(value):
    try:
        if '%' in value:
            return False
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if ip.version == 4:
        return not any(ip in network for network in _V4_DENY)
    return (ip == ipaddress.ip_address('::1') or ip in ipaddress.ip_network('fc00::/7') or
            ip in ipaddress.ip_network('2000::/3')) and not any(ip in network for network in _V6_DENY)


# HM-20 (multi-profile plan 8.7, DQ-10, DQ-40 (7); docs/multi-profile/contract.md section 9 #39; unreleased): once a
# product is switched on, none of its backend URLs may be loopback: 127.0.0.0/8, ::1 or a localhost name. Every add-on
# runs on Supervisor's bridge network (host_network: false), so a loopback address reaches only the add-on's own
# listeners: the gateway (8081), the panel (8099) and the children (3000; 18000 and up for additional profiles), never a
# backend. The add-on's own bridge address and host name are not covered (DQ-10's scope; a known limitation,
# docs/multi-profile/threat-model.md section 3): only 8081 and 8099 answer there, as the children listen on 127.0.0.1
# only. It is refused when saved (check_saved_destinations, n8n's URL included) and when a child connects: child_spec
# and n8n_adapter.child_spec give a switched-on product's child DENY_LOOPBACK_ENV=1 on every port, and
# apps/runtime/backend_policy.py and apps/n8n/backend_policy.cjs then refuse 127.0.0.0/8 and ::1 for every address they
# connect the backend on, numeric or resolved. Switched off, nothing changes: every URL saved before is saved as before,
# and no child gets the variable (tests/contract/child_spec_default.json).
DENY_LOOPBACK_ENV = 'WOOW_MCP_DENY_LOOPBACK'
# The names the PaaS strict SSRF check (Pc/util/ssrf.py LOCALHOST_NAMES) and the Hermes MCP server guard
# (apps/hermes/vendor/hermes_mcp_server/guards.py) refuse, and *.localhost below them (RFC 6761).
LOOPBACK_NAMES = ('localhost', 'localhost.localdomain')
_LOOPBACK_V4, _LOOPBACK_V6 = ipaddress.ip_network('127.0.0.0/8'), ipaddress.ip_address('::1')
_IPV4_PART = re.compile(r'0[xX][0-9A-Fa-f]*|0[0-7]*|[1-9][0-9]*')


def loopback_refused(product) -> bool:
    """Whether *product*'s backend URLs may not be loopback: once it is switched on (features.enabled, read at this
    call). Nothing else decides it: no option, request, file or environment variable. A test that needs a loopback fake
    backend for a switched-on product replaces this function inside its own process (tests/loopback_backends.py, which
    no image carries); every caller looks it up here at each call, so that one replacement covers all of them."""
    return features.enabled(product)


def _ipv4_number(text):
    """The IPv4 address a resolver or a URL parser reads from *text* when it is not a plain dotted quad, or None: what
    inet_aton(3) accepts (glibc's getaddrinfo reads a numeric host the same way) and what the WHATWG URL standard's IPv4
    parser accepts (n8n's Node child parses its URL so): one to four parts and one trailing dot, each part decimal,
    octal (a leading 0) or hexadecimal (0x; alone, 0), the last part filling the remaining bytes: '127.1',
    '0x7f000001', '2130706433', '0177.0.0.1', '127.0.0.1.'."""
    parts = text.split('.')
    if len(parts) > 1 and parts[-1] == '':
        parts.pop()
    if not 1 <= len(parts) <= 4 or not all(_IPV4_PART.fullmatch(part) for part in parts):
        return None
    numbers = [int(part[2:] or '0', 16) if part[:2] in ('0x', '0X') else int(part, 8 if part[0] == '0' else 10)
               for part in parts]
    *head, last = numbers
    if any(number > 255 for number in head) or last >= 256 ** (5 - len(numbers)):
        return None
    return ipaddress.IPv4Address(sum(number << (24 - 8 * index) for index, number in enumerate(head)) + last)


def numeric_host(host):
    """The address a URL host (urlsplit's hostname: lower case, no brackets) is as a number, or None for a name: an IP
    literal, or an IPv4 address in another spelling (_ipv4_number)."""
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return _ipv4_number(host)


def loopback_host(host):
    """Whether a URL host is loopback: localhost, localhost.localdomain or a name under .localhost (any case, trailing
    dots), or 127.0.0.0/8 or ::1 in any spelling numeric_host reads, IPv4-mapped included."""
    name = host.lower().rstrip('.')
    if name in LOOPBACK_NAMES or name.endswith('.localhost'):
        return True
    address = numeric_host(host.lower())
    if address is None:
        return False
    if address.version == 6 and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    return address in _LOOPBACK_V4 or address == _LOOPBACK_V6


def saved_destination(value, *, loopback=False):
    """backend_destination, plus what the policy refuses once it connects and a saved URL already shows: a numeric host
    outside the allowed addresses (169.254.169.254, a 100.64.0.0/10 address, a documentation range, an IPv4-mapped
    IPv6 address...), an IPv6 zone id, port 0.

    loopback (HM-20: the product is switched on): also a loopback host (loopback_host), and a host a resolver reads as
    a number outside the allowed addresses in another spelling ('0' and '0x0' are 0.0.0.0, which reaches this host
    too). A name is checked once resolved, when the child connects."""
    backend_destination(value)
    parts = urlsplit(value)
    host = parts.hostname or ''
    try:
        numeric = ipaddress.ip_address(host)
    except ValueError:
        numeric = None
    if '%' in parts.netloc or parts.port == 0 or (numeric is not None and not allowed_address(host)):
        raise ValueError('URL refused by the backend policy')
    if loopback:
        number = numeric_host(host)
        if loopback_host(host) or (number is not None and not allowed_address(str(number))):
            raise ValueError('URL refused by the backend policy')
    return value


def check_saved_destinations(state, previous=None):
    """Refuse, when a connection is saved through the admin API, a URL backend_policy would refuse on every call. Only
    the URLs this save changes are checked, and the check is kept out of the Connection models (Nextcloud's had the
    path rule from the start): a state saved before this check still loads after an upgrade, and a URL it holds does
    not block editing the other fields, so its administrator can open the page and correct it.

    HM-20: once the product is switched on (loopback_refused), a URL this save changes is also refused when its host is
    loopback (saved_destination(loopback=True)), and n8n's backend URL, which had no check, gets that whole one.
    The refusal is the one every refused save gets (gateway.admin_action: 400, {"error":"request denied"}). A stored
    loopback URL still loads, as above; the child refuses it when it connects."""
    product = getattr(state, 'product', 'n8n')  # a state without one is n8n's, as gateway.admin_action reads it
    refused = loopback_refused(product)
    connection = getattr(state, 'connection', None)
    before = getattr(previous, 'connection', None)
    for name in URL_FIELDS.get(product, ()):
        value = getattr(connection, name, None)
        if value is not None and value != getattr(before, name, None):
            saved_destination(value, loopback=refused)
    if refused and product == 'n8n':
        value = getattr(state, 'backend_url', None)
        if value is not None and value != getattr(previous, 'backend_url', None):
            saved_destination(value, loopback=True)


# HM-12 (multi-profile plan 9 Odoo row, 12.3 HM-12; DQ-05, DQ-40 ⑩ (a); contract 3.1, section 9 #40; I11; unreleased):
# the products whose MCP token is bound to one backend identity once they are switched on: Odoo (PaaS #131,
# woow-mcp-server 69ac425 apps/odoo/odoo_mcp_admin/routers/config.py ODOO_IDENTITY_KEYS) and, HM-22 (plan 9 Nextcloud
# row), Nextcloud: its url and username, not its app password (PaaS #154, woow-mcp-server 0f94aa4
# apps/nextcloud/nextcloud_mcp_admin/routers/config.py IDENTITY_KEYS). Hermes (HM-24) is not in it: as PaaS (owner,
# 2026-11-20) a Hermes backend identity change retains the existing MCP token (contract section 9 #134), so the fields
# identity_fields.TOKEN_ROTATING names for it are data that nothing acts on. Other protections still apply.
IDENTITY_BOUND = frozenset({'odoo', 'nextcloud'})


_NEXTCLOUD_PAGE = re.compile(r"/(index\.php|remote\.php|ocs|apps|login|settings)(/.*)?$", re.IGNORECASE)


def normalize_nextcloud_url(value):
    """Normalize a submitted root URL after validating the entire original destination."""
    value = value.strip()
    value = backend_destination(http_url(value))
    parts = urlsplit(value)
    host = parts.hostname
    if ':' in host:
        host = f'[{host}]'
    if parts.port is not None and (parts.scheme, parts.port) not in (('http', 80), ('https', 443)):
        host += f':{parts.port}'
    return urlunsplit((parts.scheme, host, _NEXTCLOUD_PAGE.sub('', parts.path).rstrip('/'), '', ''))


def same_identity(product, name, before, after) -> bool:
    """Compare Nextcloud URLs after PaaS root normalization; other identity fields compare as stored.

    Path case remains significant and invalid legacy URLs never compare equal to a different value.
    """
    if before == after:
        return True
    if (name not in identity_fields.SAME_SERVER_URLS.get(product, ()) or not isinstance(before, str)
            or not isinstance(after, str)):
        return False
    try:
        return normalize_nextcloud_url(before) == normalize_nextcloud_url(after)
    except ValueError:
        return False


def identity_rebound(previous, candidate) -> bool:
    """Whether saving candidate over previous (gateway.admin_action: backend, backend/patch) moves the MCP token to a
    new backend identity, so that the token is rotated in the same write (ProductStore.rebind): the product is in
    IDENTITY_BOUND and switched on (features.enabled, read at this call), the token is active, a complete connection
    is saved, and one of its identity fields (identity_fields.rotating_fields: Odoo url, database, username; Nextcloud
    url, username) names another identity in candidate (same_identity), a cleared connection included (PaaS
    patch_connection_bound: a cleared identity field is a change; were it not, clearing and then saving another account
    would keep the token, as a first setup does). The first setup (no connection saved yet), a revoked token and a
    change of a password or key alone keep the token as they do today. Switched off, never (plan 3.3: the token stays,
    byte for byte)."""
    product = getattr(previous, 'product', 'n8n')
    if product not in IDENTITY_BOUND or not features.enabled(product):
        return False
    before = getattr(previous, 'connection', None)
    if previous.token is None or before is None:
        return False
    after = getattr(candidate, 'connection', None)
    return any(not same_identity(product, name, getattr(before, name), getattr(after, name, None))
               for name in identity_fields.rotating_fields(product))

# Owner decision 2026-10-27 (the PaaS woow-mcp-server owner_defaults of 2026-10-25, for the HA add-ons): the state
# field that marks the one-time all-on migration of a legacy (schema 1/2/3) state. Same name as the PaaS marker.
OWNER_DEFAULTS = 'owner_defaults_20261025'
ODOO_WRITE_SWITCHES = 'odoo_write_switches'
TOKEN_HISTORY = 'token_history'
N8N_SESSION = 'n8n_session'
Timestamp = Annotated[str, Field(pattern=r'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00$')]
# PaaS persists Python UTC isoformat with up to microsecond precision.
TokenTimestamp = Annotated[str, Field(pattern=r'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{6})?\+00:00$')]


class OwnerDefaults(BaseModel):
    """Written once, in the same atomic state write as the all-on policy (owner_defaults.apply_legacy_upgrade).

    applied: always 'migrated' (a new installation and an existing schema 4 state never get this field). at: when
    the all-on policy was written (UTC). from_schema: the legacy schema. restored_at / acknowledged_at: when the
    administrator restored the pre-upgrade limits or chose to keep everything on; either ends the panel notice."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    applied: Literal['migrated']
    at: Timestamp
    from_schema: int = Field(ge=1, le=3)  # strict int: JSON true is not schema 1
    restored_at: Timestamp | None = None
    acknowledged_at: Timestamp | None = None


class OdooWriteSwitches(BaseModel):
    """Child-only PaaS #89 switches. Every pre-existing HA Odoo child ran with these four values on."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    enable_writes: bool
    allow_direct_writes: bool
    allow_unknown_methods: bool
    chatter_direct: bool

    @model_validator(mode='before')
    @classmethod
    def complete(cls, value):
        if not isinstance(value, cls) and (not isinstance(value, dict) or set(value) != set(cls.model_fields)):
            raise ValueError('all four Odoo child switches are required')
        return value


class TokenHistoryEntry(BaseModel):
    """One masked credential transition; never contains a usable token."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    action: Literal['rotate', 'revoke']
    rotated_at: TokenTimestamp
    previous_token_masked: str = Field(pattern=r'^(?:[A-Za-z0-9_-]{4}\*{20}[A-Za-z0-9_-]{4})?$')

    @field_validator('rotated_at')
    @classmethod
    def actual_utc_timestamp(cls, value):
        try:
            precision = 'microseconds' if '.' in value else 'seconds'
            if datetime.fromisoformat(value).isoformat(timespec=precision) != value:
                raise ValueError('noncanonical timestamp')
        except ValueError:
            raise ValueError('invalid UTC timestamp') from None
        return value


class N8nSession(BaseModel):
    """Seconds in the API; the pinned native child rounds up to whole minutes."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    timeout_seconds: int = Field(ge=60, le=86400)
    max_sessions: int = Field(ge=1, le=100)

    @property
    def timeout_minutes(self):
        return (self.timeout_seconds + 59) // 60


class ProductState(State):
    # 4 (0.2.0): the full child surface; every state migrated from 3 (or older) gets every write grant once.
    schema_version: int = 4
    enabled_write_tools: list[str] = Field(default_factory=list)
    # Additive schema 4: denies never grant writes. Keep stale entries on disk so
    # a temporarily removed operation/tool cannot silently regain permission.
    denied_operations: dict[str, list[str]] = Field(default_factory=dict)
    product: Product
    connection: OdooConnection | ManageConnection | HermesConnection | OpenDesignConnection | EmqxConnection | LiteLLMConnection | NextcloudConnection | HeadscaleConnection | None = Field(default=None, repr=False)
    # 0.2.1 (n8n only, optional): the MCP access token of n8n's instance-level MCP server (Settings -> Instance-level
    # MCP), a separate key from the API key. n8n-mcp needs it for native version history, data table column actions,
    # n8n_test_workflow prepare/pinned/direct, n8n_explore_node_resources and n8n_manage_agents (NOT_CONFIGURED
    # without it). A schema 4 state written by 0.2.0 has no such key and gets None (ProductStore._decode).
    mcp_access_token: str | None = Field(default=None, repr=False)
    # Owner decision 2026-10-27: present only on a state the one-time legacy migration wrote. Omitted from the stored
    # JSON while None. An old binary can read a state only until a newer optional field is explicitly saved;
    # rollback after that requires restoring a backup made before the new field was written.
    owner_defaults_20261025: OwnerDefaults | None = Field(default=None, exclude_if=lambda value: value is None)
    # Optional on schema 4. Absent retains the exact prior child behavior (all four on), without changing any
    # outer grant, disabled tool or operation deny. A saved object is Odoo-only and must carry all four booleans.
    odoo_write_switches: OdooWriteSwitches | None = Field(default=None, exclude_if=lambda value: value is None)
    # Absent means an empty exact method allowlist; reading old state never writes this key.
    odoo_allowed_methods: AllowedMethods | None = Field(default=None, exclude_if=lambda value: value is None)
    # Additive schema 4 field, absent in pre-history states. Once a transition writes it, an older binary requires a
    # pre-update backup to read the state; merely starting this binary does not rewrite an existing schema 4 state.
    token_history: list[TokenHistoryEntry] | None = Field(default=None, exclude_if=lambda value: value is None)
    n8n_session: N8nSession | None = Field(default=None, exclude_if=lambda value: value is None)

    @field_validator('schema_version')
    @classmethod
    def version(cls, value):
        if value != 4:
            raise ValueError('unsupported schema')
        return value

    @field_validator('mcp_access_token')
    @classmethod
    def access_token(cls, value):
        if value is not None and (not value or len(value) > 8192 or any(not 32 <= ord(c) <= 126 for c in value)):
            raise ValueError('invalid credential')
        return value

    @field_validator('denied_operations')
    @classmethod
    def operation_denies(cls, value):
        if (len(value) > 256 or any(
                not re.fullmatch(r'[A-Za-z0-9_]{1,128}', name)
                or not 1 <= len(operations) <= 128 or len(set(operations)) != len(operations)
                or any(not re.fullmatch(r'[A-Za-z0-9_.-]{1,128}', op) for op in operations)
                for name, operations in value.items())
                or len(json.dumps(value, separators=(',', ':'))) > 16384):
            raise ValueError('invalid operation denies')
        return value

    @field_validator('token_history')
    @classmethod
    def bounded_history(cls, value):
        if value is not None and len(value) > 5:
            raise ValueError('too many token changes')
        return value

    @model_validator(mode='before')
    @classmethod
    def typed_connection(cls, value):
        if not isinstance(value, dict):
            return value
        product = value.get('product')
        connection = value.get('connection')
        if product == 'n8n':
            if connection is not None:
                raise ValueError('n8n retains v1 backend fields')
        elif product in CONNECTIONS:
            if value.get('backend_url') is not None or value.get('backend_key') is not None:
                raise ValueError('product uses typed connection only')
            if connection is not None:
                value = {**value, 'connection': CONNECTIONS[product].model_validate(connection)}
        return value

    @model_validator(mode='after')
    def reviewed_grants(self):
        allowed = write_grants(self.product)
        if self.product == 'odoo-manage' and self.enabled_write_tools and (self.connection is None or self.connection.mode != 'module'):
            raise ValueError('Manage writers require existing MCP module mode; never full YOLO')
        if len(set(self.enabled_write_tools)) != len(self.enabled_write_tools) or set(self.enabled_write_tools) - set(allowed):
            raise ValueError('unknown or wrong-product write grant')
        if self.mcp_access_token is not None and self.product != 'n8n':
            raise ValueError('only n8n has an MCP access token')
        if self.odoo_write_switches is not None and self.product != 'odoo':
            raise ValueError('only Odoo has child write switches')
        if self.n8n_session is not None and self.product != 'n8n':
            raise ValueError('only n8n has native session settings')
        if self.odoo_allowed_methods is not None and self.product != 'odoo':
            raise ValueError('only Odoo has allowed methods')
        return self

    @property
    def effective_n8n_session(self):
        if self.product != 'n8n':
            raise ValueError('only n8n has native session settings')
        return self.n8n_session or N8nSession(timeout_seconds=600, max_sessions=20)

    @property
    def effective_odoo_write_switches(self):
        if self.product != 'odoo':
            raise ValueError('only Odoo has child write switches')
        return self.odoo_write_switches or OdooWriteSwitches(enable_writes=True, allow_direct_writes=True,
                                                            allow_unknown_methods=True, chatter_direct=True)

    @property
    def configured(self):
        return bool(self.backend_url and self.backend_key) if self.product == 'n8n' else self.connection is not None


# The keys every stored product state carries; optional fields exist only on schema 4.
STORED_FIELDS = frozenset(ProductState.model_fields) - {OWNER_DEFAULTS, ODOO_WRITE_SWITCHES, TOKEN_HISTORY, N8N_SESSION, ODOO_ALLOWED_METHODS}


def write_grants(product):
    """Every write grant of a product: each write Tool's name and each name:operation of a mixed Tool's write
    operations (Hermes tool:action, n8n manage/versions actions, EMQX authn/authz operations). n8n's Tools are the
    same full surface apps/n8n serves (surface.full_tools('n8n'))."""
    tools = full_tools('n8n') if product == 'n8n' else TOOLS[product]
    return frozenset(g for name, tool in tools.items() for g in tool.grants(name))


def fresh_write_grants(product):
    """The exact grants a NEW state, and every state migrated to schema 4, holds (owner decision 2026-10-15: the full
    add-on, every write on; each can be revoked in the panel). Odoo Manage (retired) keeps none: its writers need an
    existing MCP module connection (mode 'module'), which a new state does not have."""
    if product == 'odoo-manage' or not FRESH_WRITES_ENABLED:
        return []
    return sorted(write_grants(product))


# DQ-28 (2026-11-14): OpenDesign and Odoo Manage get no additional profiles (profiles.EXTRA_PROFILE_LIMITS gives them
# 0; tests/test_profile_store.py keeps the two in step).
NO_PROFILE_PRODUCTS = frozenset({'opendesign', 'odoo-manage'})


class ProductStore(Store):
    """Explicit v1 n8n / v2 product -> v3 grants -> v4 full-surface migration; never downgrade.

    Construction-only migration under the exclusive writer lock. All legacy
    fields are validated and preserved. 0.2.0 (owner decisions 2026-10-15, the
    full add-on): a NEW state and every state migrated to 4 (from 3, or from
    1/2 through 3) hold every write grant and writes_enabled true
    (fresh_write_grants) and no disabled tool; the token, connection and
    endpoint are kept. The migration runs once: a 4 state is loaded as stored,
    so a grant revoked or a tool disabled in the panel stays so across restarts
    and later upgrades.
    Odoo Manage (retired) keeps its grants. Restore a protected compatible
    backup to roll back (a 0.1.x add-on refuses schema 4), never rewrite the
    version in place.

    Owner decision 2026-10-27: the runtimes call owner_defaults.apply_legacy_upgrade
    before constructing this store, which writes the same all-on policy together with
    the owner-defaults marker and a faithful recovery record; this construction-time
    migration therefore only ever sees schema 4 there (it remains for the offline tools).

    An additional profile (existing_only / create, config.Store) is born complete at
    schema 4 (profile_initial_state) and is never migrated: any other state is refused
    as it is, never rewritten. A product without additional profiles (NO_PROFILE_PRODUCTS)
    cannot create one; opening an existing one stays possible, for HM-13b to revoke what a
    restore may have left.
    """
    def __init__(self, directory, product, *, existing_only=False, create=None):
        if product not in (*PRODUCTS, 'n8n'):
            raise ValueError('unknown product')
        if create is not None and product in NO_PROFILE_PRODUCTS:
            raise ValueError('product has no additional profiles')
        self.product = product
        self._migrate = not (existing_only or create is not None)
        self._migrated = False
        super().__init__(directory, existing_only=existing_only, create=create)
        try:
            if self._migrated:
                self._write(self.load())
        except Exception:
            self.close()
            raise
        finally:
            self._migrate = False

    def _initial_state(self):
        # Only when no state exists yet: Store writes it on the first boot of a new data directory, never over an
        # existing state (a 4 state is never re-seeded, so a revoked grant stays revoked).
        return ProductState(product=self.product, token=secrets.token_urlsafe(32), child_token=secrets.token_urlsafe(32),
                            writes_enabled=FRESH_WRITES_ENABLED, enabled_write_tools=fresh_write_grants(self.product))

    def change_token(self, token, *, action):
        """One durable token + masked-history transition under this store's exclusive writer lock."""
        if action not in ('rotate', 'revoke') or (action == 'revoke') != (token is None):
            raise ValueError('invalid token transition')
        before = self.load()
        if token == before.token:
            return before, False
        previous = before.token
        entry = TokenHistoryEntry(action=action, rotated_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                                  previous_token_masked=masked_token(previous))
        updated = self.update(token=token, token_history=[entry, *(before.token_history or [])][:5])
        return updated, True

    def rebind(self, changes, token):
        """HM-12 (plan 9 Odoo row; DQ-05; contract 3.1, section 9 #59 and HM-12's row on a failed identity change): one
        durable write of a changed backend identity (identity_rebound) under this store's writer lock: changes (the new
        connection), the new MCP token and its masked history entry, action rotate (the history keeps rotate and revoke
        only: no new action name, no schema change; PaaS writes backend_identity_change). Returns the state written.

        ConfigError, nothing written, when the store refuses it (an invalid update, the state unreadable) or the new
        state file cannot be written: the store stays usable then, so the old token is still served (PaaS
        test_failed_account_rebind_restores_old_child_and_url). A failure once the state file is being replaced poisons
        the store as every such failure does (config.Store._write: its outcome is unknown). gateway's rebind_identity
        reads the token on disk after any failure to decide whether the old child may run again."""
        before = self.load()
        if before.token is None or not isinstance(token, str) or token == before.token:
            raise ValueError('invalid identity rebind')
        entry = TokenHistoryEntry(action='rotate', rotated_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                                  previous_token_masked=masked_token(before.token))
        try:
            updated = self._decode({**before.model_dump(), **changes, 'token': token,
                                    'token_history': [entry, *(before.token_history or [])][:5]})
        except ValueError:
            raise ConfigError('invalid state update') from None
        self._write(updated, poison_before_replace=False)
        return updated

    def _decode(self, value):
        # Headscale first ships at schema 4. A fabricated older record has no
        # historical permission catalog to migrate from, so refuse it.
        if (self.product == 'headscale' and isinstance(value, dict)
                and value.get('schema_version') in (1, 2, 3)):
            raise ValueError('Headscale has no legacy state')
        if isinstance(value, dict) and type(value.get('schema_version')) is int and value['schema_version'] == 1:
            if not self._migrate or self.product != 'n8n':
                raise ValueError('wrong product or unexpected downgrade')
            old = super()._decode(value)
            value = {**old.model_dump(), 'schema_version': 2, 'product': 'n8n', 'connection': None}
            self._migrated = True
        if (isinstance(value, dict) and type(value.get('schema_version')) is int and value['schema_version'] in (2, 3, 4)
                and 'denied_operations' not in value):
            # Only this new field may be absent. All other exact-key validation
            # below still applies before the migrated state is ever written.
            if not self._migrate:
                raise ValueError('incomplete schema')
            value = {**value, 'denied_operations': {}}
            self._migrated = True
        if (isinstance(value, dict) and type(value.get('schema_version')) is int and value['schema_version'] in (2, 3, 4)
                and 'mcp_access_token' not in value):
            # 0.2.1: the field is new (additive, optional); states written before have none.
            if not self._migrate:
                raise ValueError('incomplete schema')
            value = {**value, 'mcp_access_token': None}
            self._migrated = True
        if isinstance(value, dict) and type(value.get('schema_version')) is int and value['schema_version'] == 2:
            if not self._migrate or set(value) != STORED_FIELDS - {'enabled_write_tools'}:
                raise ValueError('incomplete legacy state or unexpected downgrade')
            # Validate every legacy field before any durable replacement.
            value = {**value, 'schema_version': 3, 'enabled_write_tools': []}
            self._migrated = True
        if isinstance(value, dict) and type(value.get('schema_version')) is int and value['schema_version'] == 3:
            if not self._migrate or set(value) != STORED_FIELDS or value.get('product') != self.product:
                raise ValueError('incomplete legacy state or unexpected downgrade')
            # Validate before all_on replaces policy, including a deny map supplied
            # in a legacy record. An explicit migration must not repair corruption.
            ProductState.model_validate({**value, 'schema_version': 4})
            # 0.2.0: the full add-on. Once: every write grant and the legacy switch on, and the 0.1.x disabled list
            # cleared (owner decision 2026-10-15: after the upgrade every tool is on). What an administrator disables
            # in a schema 4 state is kept (a 4 state is never migrated again). Odoo Manage (retired) is unchanged.
            if self.product != 'odoo-manage':
                value = {**value, 'enabled_write_tools': fresh_write_grants(self.product),
                         'writes_enabled': FRESH_WRITES_ENABLED, 'disabled': [], 'denied_operations': {}}
            value = {**value, 'schema_version': 4}
            self._migrated = True
        # No optional field may be stored as null. Legacy states cannot carry the new keys.
        if (not isinstance(value, dict) or set(value) - {OWNER_DEFAULTS, ODOO_WRITE_SWITCHES, TOKEN_HISTORY, N8N_SESSION, ODOO_ALLOWED_METHODS} != STORED_FIELDS
                or (OWNER_DEFAULTS in value and value[OWNER_DEFAULTS] is None)
                or (ODOO_WRITE_SWITCHES in value and value[ODOO_WRITE_SWITCHES] is None)
                or (ODOO_ALLOWED_METHODS in value and value[ODOO_ALLOWED_METHODS] is None)
                or (TOKEN_HISTORY in value and value[TOKEN_HISTORY] is None)
                or (N8N_SESSION in value and value[N8N_SESSION] is None)
                or value.get('product') != self.product):
            raise ValueError('wrong product or incomplete schema')
        return ProductState.model_validate(value)


# Owner decision 2026-11-25 (docs/multi-profile/decisions.md; the one exception to DQ-02, which copies the default
# profile's whole policy): the write operations of these tools are not copied into a NEW profile of the product, which
# starts without them (the reads are copied). A Headscale API key administers the whole server, and headscale_api_keys
# create hands a new one, in clear, to whoever holds the profile's token, out of reach of every tool policy and of
# "Revoke all"; expire and delete stop the other profiles' keys (HM-26 security review M-1). An administrator turns them
# on in the profile's own tool page. Only a creation applies it: the default profile and every profile that exists keep
# their policy, and no other product has an entry.
NEW_PROFILE_WITHHELD = {'headscale': ('headscale_api_keys',)}


def profile_initial_state(default: ProductState, *, taken=()) -> ProductState:
    """The complete first state of a new additional profile, written once by ProductStore(create=...) (multi-profile
    plan §4.3; DQ-02 (a), 2026-11-14). HM-07: nothing calls it yet (HM-10 creates profiles).

    New MCP and child tokens, never the default profile's or one of *taken* (the other profiles' tokens and child
    tokens; I2). No backend connection or credential, no endpoint (I5). The default profile's policy as it is now:
    writes_enabled, disabled, enabled_write_tools, denied_operations, Odoo's allowed methods as stored (absent stays
    absent) and its four child switches as a saved value (the legacy absence means all four on); but for the write grants
    NEW_PROFILE_WITHHELD names (Headscale's headscale_api_keys writes), which are left out. Never the n8n
    session settings, the owner-defaults marker or a token history entry: creating a profile is no token change.
    identity_fields.STATE_FIELDS classifies every field. A product without additional profiles (NO_PROFILE_PRODUCTS,
    DQ-28) is refused here too; HM-10 refuses it first (409 profile_product_unsupported).
    """
    if default.product in NO_PROFILE_PRODUCTS:
        raise ValueError('product has no additional profiles')
    avoid = {*taken, default.token, default.child_token}
    token = _new_token(avoid)
    child_token = _new_token(avoid | {token})
    withheld = {grant for name in NEW_PROFILE_WITHHELD.get(default.product, ())
                for grant in TOOLS[default.product][name].grants(name)}
    return ProductState(
        product=default.product, token=token, child_token=child_token, writes_enabled=default.writes_enabled,
        disabled=list(default.disabled),
        enabled_write_tools=[grant for grant in default.enabled_write_tools if grant not in withheld],
        denied_operations={name: list(operations) for name, operations in default.denied_operations.items()},
        odoo_write_switches=default.effective_odoo_write_switches if default.product == 'odoo' else None,
        odoo_allowed_methods=None if default.odoo_allowed_methods is None else list(default.odoo_allowed_methods))


def _new_token(avoid):
    while (value := secrets.token_urlsafe(32)) in avoid:
        pass
    return value


class Arguments(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')


class Models(Arguments):
    instance: Literal['default'] | None = None
    limit: int = Field(default=20, ge=1, le=100)
    query: str | None = Field(default=None, max_length=128)


class Inspect(Arguments):
    target: Literal['capabilities', 'status']


class SkillList(Arguments):
    action: Literal['list']
    name: None = None


class Toolsets(Arguments):
    action: Literal['list'] = 'list'
    toolset: None = None


class Gateway(Arguments):
    action: Literal['status'] = 'status'


class ModelInfo(Arguments):
    action: Literal['info', 'list_providers'] = 'info'
    model: None = None
    provider: None = None


class Project(Arguments):
    project_id: str = Field(pattern=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')


class FileInfo(Project):
    file_path: str = Field(min_length=1, max_length=256, pattern=r'^[A-Za-z0-9_. /-]+$')

    @field_validator('file_path')
    @classmethod
    def relative(cls, value):
        if any(part in ('', '.', '..') for part in value.split('/')):
            raise ValueError('relative non-traversing path required')
        return value


def nextcloud_path(value):
    """The vendored child's own path rules (nextcloud_mcp_server/paths.normalize_path), checked before dispatch: no
    C0/C1 control or bidirectional override/isolate characters, no backslash, no empty, '.' or '..' segment ("" and
    "/" are the home folder; one leading and one trailing '/' are allowed)."""
    if any(ord(c) < 0x20 or 0x7f <= ord(c) <= 0x9f or 0x202a <= ord(c) <= 0x202e or 0x2066 <= ord(c) <= 0x2069
           for c in value) or '\\' in value:
        raise ValueError('invalid path character')
    inner = value[1:] if value.startswith('/') else value
    inner = inner[:-1] if inner.endswith('/') else inner
    if value not in ('', '/') and any(part in ('', '.', '..') for part in inner.split('/')):
        raise ValueError('empty, . or .. path segment')
    return value


def nextcloud_file(value):
    if value in ('', '/'):
        raise ValueError('a file path is required, not the home folder')
    return nextcloud_path(value)


NextcloudFolder = Annotated[str, Field(max_length=1024, description=(
    "Folder (or file) path relative to the account's home folder; '' or '/' is the home folder itself. "
    "Do not percent-encode it.")), AfterValidator(nextcloud_path)]
NextcloudFile = Annotated[str, Field(min_length=1, max_length=1024, description=(
    "File path relative to the account's home folder, '/' as separator, e.g. 'Documents/notes.md'. A leading '/' "
    "is optional. Do not percent-encode it.")), AfterValidator(nextcloud_file)]
# Visible ASCII as the read tools returned it (quotes optional); the child checks the exact RFC 9110 etag form.
NextcloudEtag = Annotated[str, Field(min_length=1, max_length=258, pattern=r'^[\x21-\x7e]+$', description=(
    "The etag returned by read_text_file or get_file_tree for the version you read. Quotes are optional."))]
# The gateway accepts request bodies up to 256 KiB (gateway.MAX_REQUEST); the child limits text to 1 MiB and
# uploads to 10 MiB, so these bounds only describe what can arrive.
NextcloudText = Annotated[str, Field(max_length=262144, description=(
    "The complete new text of the file (UTF-8). It replaces nothing else."))]


class FileTree(Arguments):
    path: NextcloudFolder = ''
    depth: int = Field(default=1, ge=1, le=3, description=(
        'How many folder levels to list: 1 = direct children only, at most 3.'))


class FilePath(Arguments):
    path: NextcloudFile


class Tasks(Arguments):
    calendar: str | None = Field(default=None, min_length=1, max_length=256, description=(
        'Calendar id from list_calendars to read only that calendar; omit (or null) to read every calendar that '
        'holds tasks.'))
    include_completed: bool = Field(default=False, description='Also return completed and cancelled tasks.')
    limit: int = Field(default=100, ge=1, le=500, description='Maximum number of tasks to return (1-500).')


class CreateText(FilePath):
    content: NextcloudText


class UpdateText(CreateText):
    expected_etag: NextcloudEtag


class Upload(FilePath):
    content_base64: str = Field(min_length=1, max_length=262144, description=(
        "The file's bytes, standard base64 (RFC 4648, with padding)."))
    expected_etag: NextcloudEtag | None = Field(default=None, description=(
        'Omit (or null) to create a new file only. To replace an existing file, give the etag of the version you '
        'read (from get_file_tree or read_text_file).'))


class DeleteChecked(FilePath):
    expected_etag: NextcloudEtag


TOOLS = {
    'odoo': {'health_check': Tool(Arguments), 'list_models': Tool(Models)},
    'odoo-manage': {'list_models': Tool(Arguments)},
    'hermes': {'hermes_inspect': Tool(Inspect), 'hermes_skill': Tool(SkillList),
               'hermes_tools': Tool(Toolsets), 'hermes_gateway': Tool(Gateway), 'hermes_model': Tool(ModelInfo)},
    'opendesign': {**{name: Tool(Arguments) for name in ('health', 'version', 'list_agents', 'list_projects', 'list_plugins', 'list_skills')},
                   'get_project': Tool(Project), 'list_project_files': Tool(Project), 'get_file_info': Tool(FileInfo),
                   'delete_project': Tool(Project, write=True, legacy_write=True)},
    'emqx': {name: Tool(Arguments) for name in ('emqx_cluster_status', 'emqx_broker_stats', 'emqx_metrics_current')},
    'litellm': {name: Tool(Arguments) for name in ('litellm_list_models', 'litellm_health_readiness')},
    # 0.1.7: all nine tools of the pinned child. Every writer needs its own exact grant (a new state starts with all
    # of them, 2026-10-15; each can be revoked in the panel); the child also registers writers only when
    # READONLY=false and delete_file_checked only when ALLOW_DELETE=true.
    'nextcloud': {'get_file_tree': Tool(FileTree), 'get_file_content': Tool(FilePath), 'read_text_file': Tool(FilePath),
                  'list_calendars': Tool(Arguments), 'list_tasks': Tool(Tasks),
                  'create_text_file': Tool(CreateText, write=True), 'update_text_file': Tool(UpdateText, write=True),
                  'upload_file': Tool(Upload, write=True), 'delete_file_checked': Tool(DeleteChecked, write=True)},
}
from .expansion import expand_tools
expand_tools(TOOLS)
from .batch2 import expand_tools as expand_batch2
expand_batch2(TOOLS)
from .odoo_b2 import TOOLS as ODOO_B2_TOOLS
TOOLS['odoo'].update(ODOO_B2_TOOLS)
# The 0.1.x bounded surface (local argument models, reviewed subsets). Since 0.2.0 only Odoo Manage (retired, not
# shipped) still uses it; every shipped product serves its child's complete surface (surface.full_tools).
BOUNDED_TOOLS = TOOLS
TOOLS = {product: (BOUNDED_TOOLS[product] if product not in FULL_PRODUCTS else full_tools(product)) for product in PRODUCTS}

# Each product's representative public read (tests, container acceptance). HealthMonitor uses health_probe(): Odoo
# and Odoo Manage have private authentication-only probes instead (RC review notes, 0.1.3 #6 and 0.1.4 #7).
PROBES = {'odoo': ('list_models', {'limit': 1}), 'odoo-manage': ('list_models', {}),
          'hermes': ('hermes_inspect', {'target': 'capabilities'}), 'opendesign': ('health', {}),
          'emqx': ('emqx_cluster_status', {}), 'litellm': ('litellm_list_models', {}),
          'nextcloud': ('get_file_tree', {'path': '', 'depth': 1}),
          'headscale': ('headscale_health', {})}


def probe_success(product, payload):
    """Source-backed success shapes, never 'HTTP 200 means backend ready'."""
    if not isinstance(payload, dict) or payload.get('error') is not None:
        return False
    if product == 'odoo':
        return payload.get('success') is True and isinstance(payload.get('result'), list)
    if product == 'odoo-manage':
        return isinstance(payload.get('models'), list) and (
            (payload.get('yolo_mode') or {}).get('operations', {}).get('read') is True
            or any(isinstance(m, dict) and m.get('model') == 'res.partner'
                   and m.get('operations', {}).get('read') is True for m in payload['models']))
    if product == 'hermes':
        return isinstance(payload.get('capabilities'), dict) and 'capabilities_error' not in payload
    if product == 'opendesign':
        # 0.1.4: OpenDesign 0.21.1 answers {"ok": true, "version": "0.21.1"} (0.1.3 HA regression); older builds used
        # status. A present status or ok must agree (RC review #8: {"ok": true, "status": "unhealthy"} is not healthy).
        if 'status' in payload and payload['status'] not in ('ok', 'healthy'):
            return False
        if 'ok' in payload:
            version = payload.get('version')
            return (payload['ok'] is True and isinstance(version, str)
                    and re.fullmatch(r'[0-9A-Za-z][0-9A-Za-z.+_-]{0,63}', version) is not None)
        return 'status' in payload
    if product == 'emqx':
        nodes = payload.get('nodes')
        return (type(payload.get('node_count')) is int and isinstance(nodes, list) and bool(nodes)
                and payload['node_count'] == len(nodes)
                and all(isinstance(n, dict) and n.get('error') is None
                        and isinstance(n.get('node'), str) and re.fullmatch(r'[^@\s]+@[^@\s]+', n['node'])
                        and isinstance(n.get('version'), str) and bool(n['version'].strip()) for n in nodes)
                and len({n['node'] for n in nodes}) == len(nodes))
    if product == 'litellm':
        return isinstance(payload.get('data'), list)
    if product == 'nextcloud':
        # nextcloud_mcp_server/tools.py FileTree: the home folder's listing, entries built by webdav.file_entry.
        entries = payload.get('entries')
        return (payload.get('path') == '' and type(payload.get('truncated')) is bool and isinstance(entries, list)
                and all(isinstance(e, dict) and isinstance(e.get('path'), str) and isinstance(e.get('name'), str)
                        and e.get('type') in ('file', 'folder') for e in entries))
    if product == 'headscale':
        return payload.get('databaseConnectivity') is True
    return False


# HealthMonitor's backend probe. Odoo's and (0.1.4) Odoo Manage's are private to the child (apps/odoo*/launch.py,
# not in TOOLS): they run on their own owned thread, never the tool path, and only authenticate (no ir.model access).
# 0.1.7: Nextcloud's is private too (vendored nextcloud_mcp_server/server.py, same name, not in TOOLS): one OCS GET
# cloud/user on a fresh client of its own, never the tools' connections, answering only ok and the user id.
ODOO_HEALTH_PROBE = 'woow_backend_probe'
# 0.1.8 (0.1.6 R1 F6): initialize carries the gateway's own text, never the child's. Only Nextcloud has reviewed text:
# a copy of the instructions of the vendored nextcloud_mcp_server (WOOWTECH's own server); tests/test_initialize_identity
# fails when a re-vendor changes the child's text, so a change is reviewed before it reaches clients. The EMQX and
# LiteLLM children's text describes upstream tools this add-on hides (destructive ones, chat completions, key minting).
INSTRUCTIONS = {'headscale': ('Manage one Headscale control server through its native v1 API. '
                              'Registration and SSH approval are separate. Route replacement replaces the full approved set; '
                              'an empty list revokes all. Policy apply uses observed digests and is not atomic CAS.'),
                'nextcloud': '\n'.join((
    'This server works with ONE Nextcloud account chosen by the administrator; you cannot switch accounts.',
    'Paths are relative to that account\'s home folder ("" or "/" is the home); use \'/\' as separator.',
    'Start with get_file_tree to see folders and files, then read_text_file to read a text file.',
    'Always read a file first: update_text_file, upload_file (replace) and delete_file_checked need its etag.',
    'If a write fails because the file changed (etag mismatch, HTTP 412), never retry blindly: read it again, merge, then retry.',
    'create_text_file and upload_file without expected_etag never overwrite an existing file.',
    'Deleted files go to the Nextcloud trash bin (when the Deleted files app is enabled).',
    'Text tools refuse folders, binary (non UTF-8) files and files over the configured size limit.',
    'list_calendars shows calendar ids; list_tasks reads tasks (VTODO) from them.',
    'Some tools may be absent because the administrator made the server read-only or disabled them.'))}
PRIVATE_PROBES = ('odoo', 'odoo-manage', 'nextcloud', 'litellm')


def health_probe(product):
    return (ODOO_HEALTH_PROBE, {}) if product in PRIVATE_PROBES else PROBES[product]


def health_probe_success(product, payload):
    if product == 'litellm':
        return probe_success(product, payload)
    if product == 'nextcloud':
        # client.py _fetch_user_id: the OCS answer's ocs.data.id, a non-empty string; any failure is a tool error.
        return (isinstance(payload, dict) and set(payload) == {'ok', 'user_id'} and payload['ok'] is True
                and isinstance(payload['user_id'], str) and 0 < len(payload['user_id']) <= 256)
    if product in PRIVATE_PROBES:
        # Odoo's authenticate answer: a positive user id (it answers False for rejected credentials).
        return isinstance(payload, dict) and set(payload) == {'uid'} and type(payload['uid']) is int and payload['uid'] > 0
    return probe_success(product, payload)


def child_spec(state: ProductState, directory: Path, port: int = CHILD_PORT) -> ChildSpec | None:
    """HM-04: port is the child's loopback port (lifecycle.child_url). On CHILD_PORT, the default profile's child, the
    spec is exactly the former one; another port changes only the --port value (Hermes, OpenDesign: --port added)."""
    listen = child_port_text(port)
    if not state.configured:
        return None  # no fabricated runtime / fallback credentials / restart loops
    product = state.product
    if product not in PRODUCTS:
        raise ValueError('use the n8n adapter for n8n')
    app = ROOT / 'apps' / product
    python = app / '.venv/bin/python'
    if not python.is_file():
        raise RuntimeError('pinned child environment not installed')
    # Dedicated empty working directory, not GUI state, source checkout or HOME.
    cwd = directory / 'child'
    cwd.mkdir(mode=0o700, exist_ok=True)
    if cwd.is_symlink() or any(cwd.iterdir()):
        raise RuntimeError('child working directory must be empty and non-symlink')
    env = {'PATH': '/usr/bin:/bin', 'HOME': str(cwd), 'PYTHONDONTWRITEBYTECODE': '1',
           'PYTHONUNBUFFERED': '1', 'PYTHONPATH': str(app / 'vendor') + ':' + str(ROOT / 'apps/runtime')}
    if product != 'odoo-manage':
        # HM-06 (multi-profile plan 8.3; unreleased): the child bearer the gateway, the health check and the catalog
        # probe send. Each of the seven Python children refuses to start without it and serves nothing else
        # (apps/runtime/session_idle.py, install). The retired Odoo Manage (no image since 0.1.5) runs no session_idle
        # and stays as it was.
        env['WOOW_MCP_CHILD_TOKEN'] = state.child_token
    if loopback_refused(product):
        # HM-20 (unreleased, behind the product switch): apps/runtime/backend_policy.py refuses every loopback answer
        # for this child's backend. Only this environment, which the child never inherits, can set it; every port's
        # child gets it, an additional profile's too (tests/test_backend_loopback.py).
        env[DENY_LOOPBACK_ENV] = '1'
    c = state.connection
    if product == 'odoo':
        # The reviewed pure decision module is shared by management's fallback listing and the child overlay.
        env['PYTHONPATH'] += ':' + str(ROOT / 'packages/mcp-admin-core')
        switches = state.effective_odoo_write_switches
        # ODOO_TIMEOUT: unreleased (0.4.12 line) 30 s like the PaaS server (was 5); apps/odoo/launch.py caps the transport at
        # the same 30 and gives the private readiness probe its own 5 s.
        env.update(ODOO_URL=c.url, ODOO_DB=c.database, ODOO_USERNAME=c.username, ODOO_PASSWORD=c.password,
                   ODOO_TRANSPORT='xmlrpc', ODOO_VERIFY_SSL='1', ODOO_TIMEOUT='30',
                   ODOO_MCP_ENABLE_WRITES='1' if switches.enable_writes else '0',
                   ODOO_MCP_ALLOW_DIRECT_WRITES='1' if switches.allow_direct_writes else '0',
                   ODOO_MCP_ALLOW_UNKNOWN_METHODS='1' if switches.allow_unknown_methods else '0',
                   ODOO_MCP_ALLOWED_SIDE_EFFECT_METHODS=','.join(state.odoo_allowed_methods or []),
                   MCP_CHATTER_DIRECT='1' if switches.chatter_direct else '0')
        argv = (str(python), str(app / 'start_switches.py'), '--transport', 'streamable-http', '--host', '127.0.0.1', '--port', listen, '--path', '/mcp')
    elif product == 'odoo-manage':
        env.update(ODOO_URL=c.url, ODOO_DB=c.database, ODOO_USER=c.username, ODOO_API_KEY=c.api_key,
                   ODOO_YOLO='off' if c.mode == 'module' else 'read', ODOO_MCP_ENABLE_METHOD_CALLS='false', ODOO_MCP_TRANSPORT='streamable-http')
        argv = (str(python), str(app / 'launch.py'), '--transport', 'streamable-http', '--host', '127.0.0.1', '--port', listen)
    elif product in ('hermes', 'opendesign'):
        if product == 'hermes':
            env.update(HERMES_GATEWAY_URL=c.gateway_url, HERMES_GATEWAY_API_KEY=c.gateway_api_key)
            if c.dashboard_url:
                env.update(HERMES_DASHBOARD_URL=c.dashboard_url, HERMES_DASHBOARD_USERNAME=c.dashboard_username,
                           HERMES_DASHBOARD_PASSWORD=c.dashboard_password)
        else:
            env['OD_API_BASE'] = c.url
        argv = (str(python), str(app / 'launch.py'))
        if port != CHILD_PORT:
            argv += ('--port', listen)  # the launcher's own default is CHILD_PORT: the default child's argv is unchanged
    else:
        if product == 'headscale':
            env['PYTHONPATH'] += ':' + str(ROOT / 'packages/mcp-admin-core')
            env.update(HEADSCALE_MCP_BASE_URL=c.url, HEADSCALE_MCP_API_KEY=c.api_key,
                       HEADSCALE_MCP_STATE_PATH=str(directory / 'state.json'),
                       FASTMCP_CHECK_FOR_UPDATES='off', FASTMCP_SHOW_SERVER_BANNER='false')
            argv = (str(python), str(app / 'launch.py'), '--host', '127.0.0.1', '--port', listen)
            return ChildSpec(argv, env, cwd)
        if product == 'emqx':
            env['PYTHONPATH'] += ':' + str(ROOT / 'packages/mcp-admin-core')
            env.update(EMQX_MCP_BASE_URL=c.url, EMQX_MCP_API_KEY=c.api_key, EMQX_MCP_API_SECRET=c.api_secret,
                       EMQX_MCP_STATE_PATH=str(directory / 'state.json'), EMQX_MCP_READONLY='true')
            module = 'emqx_mcp_server.server'
        elif product == 'nextcloud':
            # No ALLOWED_HOSTS (the gateway reaches the child as 127.0.0.1, which its Host/Origin guard accepts)
            # and no CA_BUNDLE/VERIFY_TLS: backend_policy's transport always verifies TLS (a private CA needs review).
            # ERROR_CODES: the gateway's error contract (every backend/transport error starts with its public code)
            # is declared here, not left to the child's 'auto' default.
            env.update(NEXTCLOUD_MCP_BASE_URL=c.url, NEXTCLOUD_MCP_USERNAME=c.username,
                       NEXTCLOUD_MCP_APP_PASSWORD=c.app_password, NEXTCLOUD_MCP_READONLY='true',
                       NEXTCLOUD_MCP_ERROR_CODES='true')
            module = 'nextcloud_mcp_server.server'
        else:
            env.update(LITELLM_MCP_BASE_URL=c.url, LITELLM_MCP_MASTER_KEY=c.master_key, LITELLM_MCP_READONLY='true')
            module = 'woow_litellm_mcp_server.server'
        # FastMCP's banner otherwise performs a public PyPI lookup and writes
        # HOME/version-cache state, breaking the intentionally clean restart CWD.
        env.update(FASTMCP_CHECK_FOR_UPDATES='off', FASTMCP_SHOW_SERVER_BANNER='false')
        from .native_inventory import NAMES
        from .policy import enabled
        public_allowed = {name for name in TOOLS[product] if enabled(name, TOOLS[product], state)}
        # Private loopback registration also serves HealthMonitor, independently
        # of public disables. Reserve ONLY the fixed, argument-free read probe:
        # EMQX GET /nodes; LiteLLM and Nextcloud have their own private
        # woow_backend_probe, not in NAMES and never disabled.
        # Parent authorize/filter_list still enforce every public disable; raw
        # child tools/list is intentionally not the public authorization surface.
        native_allowed = public_allowed | {health_probe(product)[0]}  # the probe HealthMonitor actually calls
        prefix = {'emqx': 'EMQX_MCP_', 'litellm': 'LITELLM_MCP_', 'nextcloud': 'NEXTCLOUD_MCP_'}[product]
        # 0.2.0: a mixed tool (EMQX authn/authz users and rules) is registered only with READONLY=false, also for its
        # read operation; the gateway checks each write operation's grant.
        env[prefix + 'READONLY'] = 'false' if any(TOOLS[product][name].write or TOOLS[product][name].write_operations
                                                  for name in public_allowed) else 'true'
        if product == 'nextcloud':
            # The child registers delete_file_checked only with READONLY=false AND ALLOW_DELETE=true.
            env[prefix + 'ALLOW_DELETE'] = 'true' if 'delete_file_checked' in public_allowed else 'false'
        env[prefix + 'DISABLED_TOOLS'] = ','.join(sorted(set(NAMES[product]) - native_allowed))
        # 0.1.8 (GATEWAY-3): run_child installs the session idle limit before the module builds its server.
        argv = (str(python), '-m', 'run_child', module, '--transport', 'http', '--host', '127.0.0.1', '--port', listen,
                '--path', '/mcp')
    return ChildSpec(argv, env, cwd)
