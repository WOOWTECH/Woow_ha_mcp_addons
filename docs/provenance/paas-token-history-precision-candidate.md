# PaaS token history timestamp precision candidate

PaaS token events can contain Python UTC timestamps with six fractional digits. Published HA 0.5.2 and 0.5.3 accept only UTC whole seconds, so importing such history into those runtimes must fail rather than truncate it. This candidate accepts the existing whole-second format and the exact six-digit microsecond format, validates the calendar date and UTC offset, and preserves the original text, including `.000000`. The management UI also accepts both representations without modifying them. Other history and owner timestamp fields retain their previous rules.

This is not a release or proof of a Supervisor restore. Published binaries reject state containing fractional timestamps; rollback therefore requires restoring the prior addon and its pre-upgrade backup together. Do not edit or truncate history to force a downgrade. A PaaS conversion must continue to reject fractional timestamps until a trusted candidate image has been built, its exact digest selected and an end-to-end isolated restore verified.

On 2026-12-03, `gh` confirmed PR142 is still an open draft at
`b281593dd036f9be2dfc3074a741cd2a4552cd41`; current `claude-delivery` is
`fcc29ce097aca730dbbb78255ded796ee52b1c04` (Odoo 0.5.3, twenty accounts).
This branch ports PR142's three commits (`7c476d5`, `a883d86`, `b281593`) onto
that current base without changing the addon version or publishing an image.
The port keeps the unrelated owner-defaults notice timestamps at whole seconds.
It does not use PR142's older five-additional-profile runtime as the thirteen-account candidate.

`tests/test_token_history_profiles.py` exercises thirteen real ProductStores and
the actual profile dispatcher/admin routes with in-process synthetic children.
It checks exact per-account history on load, no startup rewrite, API revocation,
idempotent repeat revocation, reissue, old-token rejection, new-token routing only
to its profile, unchanged connections and policies, unchanged other profiles,
and persistence across a complete runtime reconstruction. Original microsecond
events survive those transitions under the existing five-entry retention rule.
Memory figures in the test are admission inputs, not allocated child processes.

`packages/mcp-admin-ui/tests/browser/token-history-profiles.spec.mjs` runs the real
UI in Chromium against the existing owned **mock** HTTP fixture. It selects all
thirteen profiles, checks their distinct six-digit timestamp text, and exercises
revoke/reissue buttons with profile, CSRF and conditional-write headers. The
mock does not prove native persistence; the Python test above proves that part.
Existing Node contract tests also preserve exact microseconds and reject shortened
or excess precision. No live HA, production credentials, real Odoo backend,
Supervisor restore or image startup is part of these source tests.

Native token actions remain `rotate`/`revoke`. An unconverted `auto_issue` event
still fails without rewriting its source file. The portability adapter's explicit
initial-issue projection and authenticated original audit must accompany that
conversion; neither dropping an event nor changing its action without that audit
is a timestamp fix.
