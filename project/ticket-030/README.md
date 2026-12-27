# Ticket 030: Validate the event streams of an adopting repository

- **ID**: ticket-030
- **Owner**: agent:claude-code (`SESSION_EXECUTION_AUTHORIZATION`)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-27

## Goal and scope

`logs_check.py validate` checks this repository only. It looks for the contract
below the given root, so it always fails in an adopting repository. The new
`streams` command checks `logs/*.jsonl` of an adopter with the contract of this
standard. The rules for streams do not change.

## Acceptance criteria

- [x] AC-01: A valid adopter stream passes. A changed event and a missing stream fail.
- [x] AC-02: The existing tests and the self-test pass.
