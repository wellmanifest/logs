# Ticket 027: Extend wellmanifest/logs with uribus autonomy integration profile and guide

- **ID**: ticket-027
- **Owner**: agent:antigravity (`SESSION_EXECUTION_AUTHORIZATION`)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-11-30

## Goal and scope

Extend `wellmanifest/logs` additively (without modifying immutable v0.2–v0.5
contracts, `urtlog-bridge.*.v1.json`, `uritime-integration.*.v1.json`,
`proto/v0.5`, `README.md`, or `CHANGELOG.md`) with a closed machine-readable
profile (`wellmanifest.logs/uribus-autonomy-profile/v1`), dependency-free
conformance checker wired into `logs_check.py` and `logs_selftest.py`,
adversarial unit tests, and a normative information guide defining full
UriBus autonomy integration across services, devices, applications, code,
permissions, delegation, decisions, evals, shared host ledgers, and read-only
CQRS offload.

## Acceptance criteria

- [ ] AC-01: Closed schema `contracts/uribus-autonomy.schema.v1.json` and
      reference profile `contracts/uribus-autonomy.profile.v1.json` validate
      cleanly with `python3 standard/logs_check.py uribus-autonomy --root .`.
- [ ] AC-02: Existing `logs_check.py validate --root .`, `urtlog-bridge --root .`,
      `uritime-integration --root .`, `self-test` (including adversarial
      `uribus-autonomy` mutations), and all unit tests under `standard/` pass
      with zero regressions and zero skipped tests.
- [ ] AC-03: `docs/information/uribus-autonomy-integration.md` passes
      `wellmanifest/docs` checks (`--prepare` and `--deliverable`), is indexed in
      `docs/README.md`, and `./project/governance-check.sh --base origin/main`
      plus `wellman check --root .` pass cleanly.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
