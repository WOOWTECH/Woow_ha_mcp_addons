# HA Odoo 20 Accounts Implementation Plan

**Goal:** Support 20 total Odoo accounts (default plus 19 additional) in the HA implementation, preserving other products' quotas and resource/security protections.

**Architecture:** Extend the existing HA index and Odoo policy limits and the strict UI list boundary. Keep HA's request budget, reply reservation, startup staggering, file descriptor admission, token routing and restore guard. No PaaS file replacement.

**Tech Stack:** Python 3.13, pytest, Node test runner, HA packaging validators and runtime provenance ledger.

**Execution:** Implement directly in this session, without subagents, as explicitly requested. Base: `claude-delivery` `ef585ffc288262a32c4276031b23240bc379ecd6`; stable Odoo 0.5.2 tag: `7dbec9ae84ae8ed6bc4b8a60e250ab24d2ef77ec`. Local branch: `release/odoo-0.5.3-20-accounts-20261202`. No push, merge or deployment.

## 1. Boundaries and regression cases

- Change `packages/mcp-admin-core/mcp_admin_core/profiles.py`: `MAX_EXTRA_PROFILES = 19`, Odoo's `EXTRA_PROFILE_LIMITS` value `19`; keep every other value.
- Change `packages/mcp-admin-ui/src/profiles.js`: accept at most 20 rows and retain all row validation.
- Add `tests/test_odoo_twenty_profiles.py` for full creation, refusal of account 21, per-account routing and log isolation, stable tokens after restart, low-memory refusal without deleting saved accounts, restore/revoke-all coverage, and derived resource limits.
- Extend `packages/mcp-admin-ui/tests/profiles.test.mjs`: 20 rows and profile selection; 21 rows, malformed IDs, duplicate/default/port/label errors remain rejected.
- Update existing index, quota and memory tests whose expected policy changes. Find all hard-coded five/six-profile assumptions; retain unrelated limits and intentionally smaller scenarios.
- Run new regressions before the implementation to observe boundary failures, then run them after it. Each pytest invocation uses a unique `evidence/<suite>/tmp` basetemp.

## 2. Resource and restore protections

- Validate 5 GiB simulated memory first. Pin the complete 20-account admission threshold to 4,591 MiB; 4 GiB must fail.
- Keep request/reply, memory/FD admission, startup and response protection formulas intact. Account for twenty profiles in the bounded warning cache and restore-record size. Fix manager shutdown to close panel-created profiles as well as boot-opened ones; update all affected ledger entries.
- Verify derived listener/FD/stream ceilings, shared reply tickets, startup concurrency and unknown-memory fail-closed behavior through regression suites.
- Verify all 20 tokens survive ordinary restart and all 20 are revoked by restore/revoke-all. Test through HA's own stores and runtime harness with synthetic credentials.

## 3. Odoo-only candidate version and documentation

- Check remote refs for conflicts before choosing 0.5.3. Recheck registry/version availability at actual release time; no publication claim from a local check.
- Synchronize `packaging/validate.py`, `packaging/inputs.json`, core `__init__.py`, `addons/odoo/config.yaml`, `apps/odoo/Dockerfile`, and `.github/workflows/{ci,release}.yaml` to Odoo 0.5.3 only.
- Update `addons/odoo/{DOCS,CHANGELOG}.md`, current multi-profile contract and a provenance note. Recalculate `docs/provenance/runtime-patches.json` SHA-256 and change summaries for every modified tracked runtime file.
- Record incomplete release evidence honestly; do not create a fabricated passing release decision or change approval gates.

## 4. Verification and handoff

- Run `.venv/bin/python -m pytest` on the new regressions and the available profile, request budget, restore, redaction, reply and startup suites, with task-owned basetemps and PID manifest.
- Run Node UI tests; run build/closure when compatible dependencies are available after a disk preflight.
- Run the browser profile suite, including a twenty-row menu, twentieth-account creation and twenty-first-account refusal. Extend the existing GitHub candidate OCI entry to run twenty real Odoo children at 5 GiB / 2 CPU, including ordinary restart, watchdog, all-pairs isolation and restore; only unit-test the entry locally, no OCI build/run here.
- Run `python3 packaging/validate.py`, packaging tests, `scripts/ledger_precheck.py`, `scripts/secret_precheck.py` and tool inventory drift checks as dependencies permit. Record exact omissions and failures.
- Review `git diff --check`, changed paths, version maps, ledger hashes and protected code before local commit.
- Handoff the local commit and remaining release route: open `release/*` PR, dispatch Odoo candidate at exact `source_sha`, owner approval in `public-release`, immutable image/evidence, readiness and upgrade comparison, authorized HA acceptance, merge to `claude-delivery`, stable Release and Store sync.
