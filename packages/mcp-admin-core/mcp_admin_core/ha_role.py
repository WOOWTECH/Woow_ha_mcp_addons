"""Approved query-only use of a BROAD Core admin capability for n8n and six products.

No URL/command/token configuration surface; no authenticated socket or allow cache.
The private connector seam exists solely for fake/owned-loopback protocol tests.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
from types import MappingProxyType

import anyio
from websockets.asyncio.client import connect

from .config import strict_json

_URL = "ws://supervisor/core/websocket"
# Core releases whose consumed contract was source-reviewed (0.1.6, docs/ha-role-core-contract.md). Supervisor's
# WebSocket proxy sends the auth frames and advertises the Core version it has recorded; the Core side consumed here
# (config/auth/list behind require_admin, its user fields, the result envelope and the system-admin group) is unchanged
# from 2026.7.2 to 2026.9.4 and in 2026.10.0 (its probatio migration changed 13 of the files; reviewed line by line);
# 2026.10.1 (0.1.9) has the same 21 files, byte-identical to 2026.10.0.
# 2026.10.2 (tag commit 8d7fd8b6), 2026.10.3 (1f214b84) and 2026.10.4 (357cae5c), reviewed 2026-10-27: 20 of the 21
# files and the 4 adjacent ones are byte-identical to 2026.10.1; auth/__init__.py changed from blob a5850978 to 0314c4b7
# (the same blob in all three tags), one hunk in AuthManager.async_remove_user that revokes a removed user's refresh
# tokens before deleting the user. config/auth/list, User.is_admin, require_admin and the result envelope are untouched.
# Supervisor 2026.10.2-2026.10.4 ship api/proxy.py blob cab849dc (2026.10.1: 002174e5): the two proxy loops become
# background tasks; the auth_required/auth_ok frames and the message filter are unchanged.
# Core 2026.11.0 and 2026.11.1 were reviewed 2026-11-11 against the 25 contract/adjacent files. The 11.1 files
# are byte-identical to 11.0. config/auth/list, User.is_admin, require_admin, result_message, and the system-admin
# group are unchanged. WebSocket token revocation now closes a revoked connection; this verifier queries on a fresh
# connection and still denies any failed response. Supervisor 2026.10.5 api/proxy.py is byte-identical to 2026.10.4.
# Core 2026.11.2 (tag commit ff5d56b8), reviewed 2026-11-17: all 25 contract/adjacent files are byte-identical to
# 2026.11.1, and the 11.1...11.2 comparison changes no auth, websocket_api, http, hassio, config or onboarding file.
# Supervisor 2026.11.0 api/proxy.py is byte-identical to 2026.10.5 (blob cab849dc).
# Core 2026.11.3 (tag commit 92da9f15), reviewed 2026-11-25: all 25 contract/adjacent files are byte-identical to
# 2026.11.2; the 11.2...11.3 comparison changes one file under a contract path, components/auth/indieauth.py (the login
# flow's client_id page fetch gets header-size limits), which is not on the config/auth/list path; core_config.py only
# reorders the time zone check. Supervisor 2026.11.0, the stable channel's, ships the same api/proxy.py (blob cab849dc).
# Core 2026.12.0 (tag commit 75741423), 2026.12.1 (75c9cebd), 2026.12.2 (9bb855bb) and 2026.12.3 (88cf139e), reviewed
# 2026-12-22 as a new month: 14 of the 25 contract/adjacent files changed between 11.3 and 12.0, every hunk read.
# config/auth.py only catches a ValueError in config/auth/update; websocket_list (require_admin, async_get_users),
# _user_info, decorators.py, messages.py, auth/models.py (User.is_admin), auth/permissions and auth/const.py are
# unchanged. The new long-lived access token usage log (auth/__init__.py, auth_store.py, called from websocket_api/auth.py
# and http/auth.py) returns early for every other token type and changes no frame. The generic supervisor/api command now
# requires an administrator. 12.1 only changes helpers/json.py's unserializable-path finder (json_bytes untouched); 12.2
# and 12.3 change none of the 25 files. Supervisor 2026.12.4, the stable channel's, ships api/proxy.py blob 993deb2b
# (2026.11.1: 0c8dad99): the auth_required/auth_ok frames, the token check on TCP and the message filter are unchanged; an
# app can opt out of the proxy (homeassistant_api_proxy, default true) and the per-app Core session stays off until a
# Core binds per-app sockets (CORE_APP_SOCKET_MIN_VERSION is a placeholder; no 2026.12 Core binds them).
# Any other advertised version, including pre-releases, denies until reviewed and added, except a later patch release of
# a month listed here (_later_patch): the owner's decision of 2026-11-25, docs/ha-role-core-contract.md.
_HA_VERSIONS = frozenset({"2026.7.2", "2026.7.3", "2026.7.4", "2026.8.0", "2026.8.1", "2026.8.2", "2026.8.3",
                          "2026.9.0", "2026.9.1", "2026.9.2", "2026.9.3", "2026.9.4", "2026.10.0",
                          "2026.10.1", "2026.10.2", "2026.10.3", "2026.10.4", "2026.11.0", "2026.11.1",
                          "2026.11.2", "2026.11.3", "2026.12.0", "2026.12.1", "2026.12.2", "2026.12.3"})
_QUERY_SECONDS = 2.25  # plus <= .2s cleanup, below the gateway's 3s guard
_MAX_RESPONSE = 1024 * 1024
_MAX_CONCURRENT = 8
# An unreviewed version is shown to the administrator and written to the add-on log only in the form of a Core release
# or pre-release (2027.1.0, 2026.12.0b1, 2026.12.0.dev0); any other advertised string is reported as unrecognized and
# never echoed. At most this many distinct versions are logged per process (each once).
_SHOWN_VERSION = re.compile(r"[0-9]{4}\.[0-9]{1,2}\.[0-9]{1,3}(?:(?:a|b|rc)[0-9]{1,3}|\.dev[0-9]{1,14})?")
_MAX_REPORTED = 32
# A later patch release of a reviewed month: the string is exactly year.month.patch, in ASCII digits ([0-9], never \d,
# which takes other scripts' digits too) and matched with fullmatch (no trailing newline): a month of 1-12 and a patch
# of up to three digits, neither padded with zeros; no whitespace, v prefix, pre-release suffix or fourth number.
_PATCH_RELEASE = re.compile(r"([0-9]{4})\.([1-9]|1[0-2])\.(0|[1-9][0-9]{0,2})")


def _reviewed_months():
    """{(year, month): (first, last)}: the lowest and the highest reviewed patch of every month in _HA_VERSIONS."""
    months = {}
    for version in _HA_VERSIONS:
        year, month, patch = (int(part) for part in version.split("."))
        first, last = months.get((year, month), (patch, patch))
        months[(year, month)] = (min(first, patch), max(last, patch))
    return MappingProxyType(months)  # read-only: the rule cannot drift from the list


# Both computed when the module loads, never per request.
_REVIEWED_MONTHS = _reviewed_months()
_REVIEWED_ORDER = tuple(sorted(_HA_VERSIONS, key=lambda v: tuple(int(part) for part in v.split("."))))

# A private disabled logger, not a configurable named logger. WS debug logging
# otherwise prints authentication frames and the complete user directory.
_LOGGER = logging.Logger("ha-role-private")
_LOGGER.disabled = True


class _NoRedirectConnect(connect):
    def process_redirect(self, exc):
        return exc


def valid_user_id(value):
    # No whitespace, controls, DEL, non-ASCII or comma-combined identities.
    return (isinstance(value, str) and 1 <= len(value) <= 256
            and all(33 <= ord(char) <= 126 and char != "," for char in value))


def _message(raw):
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > _MAX_RESPONSE:
        raise ValueError()
    value = strict_json(raw)
    if not isinstance(value, dict):
        raise ValueError()
    return value


class Unreviewed:
    """A denial because Supervisor advertised a Core version this release has not reviewed and that is not a later patch
    release of a reviewed month (_later_patch). Falsy like every denial.

    ha_version is the advertised string when it has the form of a Core version (shown_version), else None: safe to
    show to the administrator. The panel shows it instead of a bare 403 (admin_auth.denial_detail)."""
    __slots__ = ("ha_version",)

    def __init__(self, ha_version):
        self.ha_version = ha_version

    def __bool__(self):
        return False

    def __repr__(self):
        return f"Unreviewed({self.ha_version!r})"


class _UnreviewedVersion(ValueError):
    def __init__(self, ha_version):
        super().__init__()
        self.ha_version = ha_version


def shown_version(value):
    """The advertised version as it may be shown or logged, or None when it is not in the form of a Core version."""
    return value if isinstance(value, str) and _SHOWN_VERSION.fullmatch(value) else None


def _later_patch(version):
    """True for a release of a month this list reviewed whose patch is above every reviewed patch of that month
    (2026.12.4 once 2026.12.3 is listed): the owner's rule of 2026-11-25, accepted without a review of its own. False
    for a month that is not listed (the first release of the next month included), a patch that is not above the
    month's last reviewed one (2026.7.0 and 2026.7.1 before the first reviewed 2026.7.2) and every string that is not
    exactly year.month.patch. version is a str (_auth_message checks it first)."""
    found = _PATCH_RELEASE.fullmatch(version)
    if found is None:
        return False
    year, month, patch = (int(part) for part in found.groups())
    reviewed = _REVIEWED_MONTHS.get((year, month))
    return reviewed is not None and patch > reviewed[1]


def _auth_message(raw, expected, version=None):
    """The advertised Core version: a reviewed one or a later patch release of a reviewed month, and the same in
    auth_required and auth_ok.

    A well-formed auth_required frame that advertises any other version raises _UnreviewedVersion, still a ValueError:
    the verifier denies before it sends the machine token, with a reason the panel shows."""
    value = _message(raw)
    if (set(value) != {"type", "ha_version"} or value["type"] != expected
            or not isinstance(value["ha_version"], str)
            or (version is not None and value["ha_version"] != version)):
        raise ValueError()
    if value["ha_version"] not in _HA_VERSIONS and not _later_patch(value["ha_version"]):
        if version is None:
            raise _UnreviewedVersion(shown_version(value["ha_version"]))
        raise ValueError()
    return value["ha_version"]


def _allowed(raw, subject):
    value = _message(raw)
    if (set(value) != {"id", "type", "success", "result"}
            or type(value["id"]) is not int or value["id"] != 1
            or value["type"] != "result" or value["success"] is not True
            or not isinstance(value["result"], list)):
        return False
    seen = set()
    selected = None
    for user in value["result"]:
        # Only consumed role fields are required. Core's unrelated name,
        # username and credential-provider metadata are never used or returned.
        if (not isinstance(user, dict) or not valid_user_id(user.get("id"))
                or any(type(user.get(key)) is not bool for key in
                       ("is_active", "is_owner", "system_generated"))
                or not isinstance(user.get("group_ids"), list)
                or any(not isinstance(group, str) or not 1 <= len(group) <= 256
                       for group in user["group_ids"])
                or ("local_only" in user and type(user["local_only"]) is not bool)
                or user["id"] in seen):
            return False
        seen.add(user["id"])
        if user["id"] == subject:
            selected = user
    return bool(selected is not None and selected["is_active"] is True
                and selected["system_generated"] is False
                and (selected["is_owner"] is True or "system-admin" in selected["group_ids"]))


async def _close(socket):
    # No close handshake with an unresponsive peer; release the authenticated
    # transport immediately and join library tasks before releasing our slot.
    socket.transport.abort()
    async def join():
        try:
            async with asyncio.timeout(.2):
                await socket.wait_closed()
        except Exception:
            pass
    with anyio.CancelScope(shield=True):
        task = asyncio.create_task(join())
        cancelled = False
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                cancelled = True
        task.result()
        if cancelled:
            raise asyncio.CancelledError


class _Verifier:
    def __init__(self, connector):
        self._connector = connector
        self._active = 0
        self._reported = set()
        self._patched = set()

    def _report_unreviewed(self, version):
        """One add-on log line per distinct unreviewed version: the advertised version (or that it was unrecognized),
        never a frame, token or user. An administrator otherwise sees only a refused panel."""
        if version in self._reported or len(self._reported) >= _MAX_REPORTED:
            return
        self._reported.add(version)
        shown = version if version is not None else "(an unrecognized version string)"
        print(f"management: Home Assistant Core {shown} has not been reviewed for this add-on release (reviewed:"
              f" {_REVIEWED_ORDER[0]} to {_REVIEWED_ORDER[-1]}); only a later patch release of a reviewed month is"
              " accepted without a review, so the management panel refuses every request until an add-on release"
              " reviews it. MCP endpoints do not use this check.", file=sys.stderr, flush=True)

    def _report_later_patch(self, version):
        """One add-on log line per later patch release accepted by the rule (_later_patch), so an administrator can tell
        why the panel works on a Core this release did not review. The same bound as _report_unreviewed, counted apart.
        version has the strict year.month.patch form; no frame, token or user is logged."""
        if version in self._patched or len(self._patched) >= _MAX_REPORTED:
            return
        self._patched.add(version)
        year, month, _ = version.split(".")
        first, last = _REVIEWED_MONTHS[(int(year), int(month))]
        print(f"management: Home Assistant Core {version} is accepted as a later patch release of {year}.{month}, which"
              f" this add-on release reviewed ({year}.{month}.{first} to {year}.{month}.{last}); the version itself was"
              " not reviewed. The management panel checks the administrator role as for a reviewed release.",
              file=sys.stderr, flush=True)

    async def __call__(self, subject):
        if not valid_user_id(subject) or self._active >= _MAX_CONCURRENT:
            return False
        # Read anew: never retain even a missing/revoked machine token snapshot.
        token = os.environ.get("SUPERVISOR_TOKEN")
        if not token or len(token) > 8192 or any(not 33 <= ord(c) <= 126 for c in token):
            return False
        # No await between admission and increment: no waiting queue, one loop.
        self._active += 1
        socket = None
        try:
            async with asyncio.timeout(_QUERY_SECONDS):
                socket = await self._connector(
                    _URL, proxy=None, compression=None, max_size=_MAX_RESPONSE,
                    max_queue=1, open_timeout=2, close_timeout=.1,
                    ping_interval=None, logger=_LOGGER, user_agent_header=None,
                )
                version = _auth_message(await socket.recv(), "auth_required")
                if version not in _HA_VERSIONS:
                    self._report_later_patch(version)  # accepted by the rule, not by a review
                await socket.send(json.dumps({"type": "auth", "access_token": token}))
                _auth_message(await socket.recv(), "auth_ok", version)
                await socket.send('{"id":1,"type":"config/auth/list"}')
                return _allowed(await socket.recv(), subject)
        except _UnreviewedVersion as error:
            # Before the machine token is sent. Still a denial, but one the panel can explain (Unreviewed is falsy).
            self._report_unreviewed(error.ha_version)
            return Unreviewed(error.ha_version)
        except Exception:
            # No exception text, frames, directory, token or fallback authority.
            return False
        finally:
            token = None
            try:
                if socket is not None:
                    await _close(socket)
            finally:
                self._active -= 1


def make_ha_admin_verifier():
    """Production factory: fixed Supervisor URL and own runtime machine token."""
    return _Verifier(_NoRedirectConnect)
