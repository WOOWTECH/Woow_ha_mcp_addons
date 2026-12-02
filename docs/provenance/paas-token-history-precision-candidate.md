# PaaS token history timestamp precision candidate

PaaS token events can contain Python UTC timestamps with six fractional digits. HA 0.5.2 accepts only UTC whole seconds, so importing such history into that runtime must fail rather than truncate it. This candidate accepts the existing whole-second format and the exact six-digit microsecond format, validates the calendar date and UTC offset, and preserves the original text. The management UI also accepts both representations without modifying them. Other history and owner timestamp fields retain their previous rules.

This is not a release or proof of a Supervisor restore. Existing 0.5.2 code rejects state containing fractional timestamps; rollback therefore requires restoring the prior addon and its pre-upgrade backup together. Do not edit or truncate history to force a downgrade. A PaaS conversion must continue to reject fractional timestamps until a trusted candidate image has been built, its exact digest selected and an end-to-end isolated restore verified.

Tested locally: `tests/test_token_history.py`, `tests/test_schema_defaults.py`, and `tests/test_migration_preview.py` (264 passed), including persistence and restart, no startup rewrite, token rotation, UTC and malformed input. Existing addon version and release metadata remain unchanged.
