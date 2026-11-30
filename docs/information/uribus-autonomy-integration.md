---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "uribus-autonomy-integration",
  "kind": "information",
  "version": 1,
  "title": "UriBus autonomy integration standard for services, devices, applications, code, permissions, and CQRS telemetry",
  "status": "accepted",
  "owner": "wellmanifest/logs",
  "scope": "repository",
  "created": "2026-11-30",
  "updated": "2026-11-30",
  "review_after": "2026-12-30",
  "source_revision": "535a197852a4a4b023e3f796fa8f7874039a11eb",
  "affected_repositories": [
    "wellmanifest/logs"
  ],
  "evidence": [
    "https://github.com/uritime/urtlog/pull/93",
    "https://github.com/uritime/urtlog/pull/96",
    "https://github.com/uritime/urtlog/pull/101",
    "https://github.com/uritime/urtlog/pull/103",
    "https://github.com/heyasa/heyasa/pull/1248",
    "https://github.com/heyasa/self-healing-sandboxes/pull/37"
  ]
}
---

# UriBus autonomy integration standard for services, devices, applications, code, permissions, and CQRS telemetry

<!-- docs:section purpose -->
## Purpose

Define the closed, machine-verifiable **UriBus Autonomy Integration Standard**
(`wellmanifest.logs/uribus-autonomy-profile/v1`), extending
`wellmanifest.logs/uritime-integration-profile/v1`. This profile specifies how
autonomous control planes (`heyasa/heyasa`, `uritime/uribus`, `uritime/urtlog`,
`heyasa/self-healing-sandboxes`, `heyasa/twinpilot`, `heyasa/willman`,
`heyasa/willmux`, `tellmesh/tellmesh`, `semcod/planfile`) route 100% of
service, device, application, code, permission, delegation, decision, eval, and
telemetry operations through `proc://uribus/...` with strict `PLAN` → `LOG`
lineage, shared host ledger continuity, fail-closed access control, and
read-only CQRS replication.

<!-- docs:section scope -->
## Scope

`HOME wellmanifest`, `SHAPE domain_pack`: **no standalone `wellmanifest/uribus`
repository exists at this time**. Both the `urtlog` / `uritime` profiles
(`contracts/urtlog-bridge.*.v1.json`, `contracts/uritime-integration.*.v1.json`)
and this `UriBus` autonomy profile (`contracts/uribus-autonomy.schema.v1.json`,
`contracts/uribus-autonomy.profile.v1.json`) live additively inside
`wellmanifest/logs` and are validated by `standard/logs_check.py uribus-autonomy`.
Architectural counterparts remain owned by `wellmanifest/autonomy`,
`wellmanifest/poa`, `wellmanifest/uriprocess`, `wellmanifest/data-plane`,
`wellmanifest/data-gateway`, and `wellmanifest/docs`. Conformance certifies
contract shape only; `UriBus` grants zero execution, lease, review, or merge
authority.

<!-- docs:section evidence -->
## Evidence

Production audits on 2026-11-30 across live `urilog.sqlite3` (`31 226` events),
`:18799/v1/uribus/status`, `heyasa.service`, and `shs-router-1` identified five
concrete blockers preventing full `UriBus` autonomy:

1. **Low `UriBus` routing share (`8.4%` vs `91.6%` bypass):** Only `54`
   `intent` + `54` `event` pairs traversed `UriBus` per hour, while `91`
   `intent` + `1 084` `event` rows bypassed the bus directly into SQLite.
   Live `:18799` registered only 3 handlers before `uritime/urtlog#101` and
   `uritime/urtlog#103` unified all 14 `UrtServiceFacade` operations onto `UriBus`
   (reaching 18 routes total).
2. **Split-brain container ledgers & watchdog crash-loops:** `shs-router-1`
   wrote telemetry to an isolated Docker volume (`shs_ledger` at `/data/urtlog`)
   invisible to host `UriBus` and decision slices, while stale startup `TICK`
   initialization triggered watchdog exit loops (`heyasa/self-healing-sandboxes#37`).
3. **Read-poll amplification & SQLite hot contention:** Unbucketed polling
   routes without `idempotency_key` deduplication and unindexed scans spiked
   storage open latency (`uritime/urtlog#93`, `#96`, `#101`).
4. **Negative boundary regressions from eager registration:** Overly broad
   handler registration risked leaking `proc://uribus/brief/get` onto `UriBus`
   or shadowing `proc://uribus/permissions/evaluate` when handlers append in FIFO
   registration order (`uritime/urtlog#103`).
5. **Cryptographic delegation & revocation sync gaps:** Cross-node autonomous
   permissions require explicit fail-closed `AccessContext` checks, cryptographic
   TellMesh grant verification (`uritime/urtlog#99`), revocation synchronization,
   and separation from unbound replay (`heyasa/heyasa#1248`).

<!-- docs:section content -->
## Content

### 1. Canonical placement in `wellmanifest/*`

| Concern | Current standard home | Normative artifact / profile |
| --- | --- | --- |
| URTLog bridge & decision slice | `wellmanifest/logs` | `wellmanifest.logs/urtlog-bridge-profile/v1` |
| Uritime temporal ownership | `wellmanifest/logs` | `wellmanifest.logs/uritime-integration-profile/v1` |
| **UriBus autonomy integration** | **`wellmanifest/logs`** | **`wellmanifest.logs/uribus-autonomy-profile/v1`** |
| Proof of Authority & delegation | `wellmanifest/poa` | `PoA` / TellMesh grant semantics |
| Autonomy loops & manual override | `wellmanifest/autonomy` | Execution/override boundaries |
| Process URI semantics | `wellmanifest/uriprocess` | `proc://...` addressing |
| Hot / Warm / Cold CQRS stores | `wellmanifest/data-plane`, `wellmanifest/data-gateway` | `postgres-es-v2`, ClickHouse, NDJSON |

### 2. Bus architecture & 100% route-family coverage

Every runtime service, device, application, and code-execution bridge operating
in HeyAsa autonomy mode MUST route operations over `proc://uribus/...`:

- **Mandatory `PLAN` → `LOG` pairing (`requirePlanToLogPair: true`):** Every
  `UriBus` dispatch MUST emit a `PLAN` intent before executing a handler and a
  causally linked `LOG` event (`1:1` ratio for bus-handled executions). Direct
  writes to `UrtLogStore` bypassing `UriBus` (`forbidDirectUrtlogBypass: true`)
  are forbidden for bus-managed capabilities.
- **Shared host ledger (`requireSharedHostLedger: true`,
  `forbidIsolatedContainerLedger: true`):** Sandboxes and auxiliary containers
  (such as `shs-router-1`) MUST stream or forward `PLAN`/`LOG` records into the
  host `uritime/urtlog` pipeline rather than anchoring split-brain container
  volumes.
- **Bucketed read-poll idempotency (`minReadPollIdempotencyWindowSec >= 60`):**
  Periodic health, reuse-summary, and status polls MUST derive deterministic
  time-bucketed `idempotency_key` values (window `30..3600` s, recommended `60`
  s) so repeated polls deduplicate instead of bloating `intent`/`event` chains.
- **Twelve mandatory route families (`requiredFamilies`):** Adopters MUST cover
  `system`, `permissions`, `delegation`, `registry`, `task`, `decision`, `eval`,
  `telemetry`, `sandbox`, `device`, `app`, and `code`, including all 12 core
  routes:
  `proc://uribus/system/ping`, `proc://uribus/permissions/check`,
  `proc://uribus/delegation/compile`, `proc://uribus/delegation/authorize`,
  `proc://uribus/task/plan`, `proc://uribus/task/execute`,
  `proc://uribus/task/status`, `proc://uribus/decision/d1`,
  `proc://uribus/eval/record`, `proc://uribus/eval/circuit-breaker`,
  `proc://uribus/telemetry/reuse-summary`, and `proc://uribus/metrics/plan-to-log`.

### 3. Negative security boundaries & delegation

- **Protected routes excluded from `UriBus` (`forbiddenBusRoutes`):**
  `proc://uribus/brief/get` MUST remain unregistered (`NO_HANDLER`) on `UriBus`
  and stay confined to authorized direct read surfaces (`canonicalCoreRoutes` and
  `forbiddenBusRoutes` MUST be disjoint; `LOGS-URIBUS-ROUTE-CONFLICT` fails any
  overlap).
- **No handler shadowing (`forbidHandlerShadowing: true`):** Bridge routes
  registered during facade startup (such as `proc://uribus/permissions/check`)
  MUST NOT shadow consumer-registered handlers like
  `proc://uribus/permissions/evaluate`.
- **Fail-closed `AccessContext` & role allowlists:** Every `UriBus` call MUST
  resolve caller credentials explicitly (`accessContextFailClosed: true`,
  `forbidWildcardRoles: true`). Vault redaction applies by default
  (`vaultRedactionDefault: true`), and remote/mesh delegations require
  cryptographic TellMesh/Subactor verification, active revocation checking, and
  rejection of unbound replays (`forbidUnboundReplay: true`).

### 4. Hot-store & read-only CQRS replication

- **Hot ledger & zero direct external SQLite writes:** Runtime nodes run on
  `sqlite-wal-or-lmdb` or `lmdb` (`hotStoreMode`), while external consumers MUST
  NOT mutate `urilog.sqlite3` directly (`forbidDirectSqliteMutationByConsumers`).
- **Read-only CQRS replicator (`cqrsReplicatorReadOnly: true`):** Downstream
  pipelines open SQLite strictly in `mode=ro`, verify hash chains before
  advancing durable atomic watermarks, and sink immutable streams to
  `postgres-es-v2` (mandatory), `clickhouse-http`, or `ndjson-partition`.

### 5. Autonomy authority boundaries & verification

- Passing `UriBus` routing, permission evaluation, or conformance checks NEVER
  grants execution, lease/fencing, or PR merge authority
  (`busGrantsExecutionAuthority: false`, `busGrantsLeaseAuthority: false`,
  `busGrantsMergeAuthority: false`). Code merges require independent exact-head
  Validator verification (`requireIndependentValidatorForMerge: true`), with any
  owner intervention recorded distinctly (`recordHumanOverrideDistinctly: true`).
- Verification suites MUST include negative boundary tests (e.g., keeping
  `proc://uribus/brief/get` absent and failing closed on missing context),
  `PLAN:LOG` ratio assertions, live smoke checks, zero `@pytest.mark.skip`, and
  secret-free test literals.

<!-- docs:section limitations -->
## Limitations

1. Profile validation verifies structural invariants of `UriBus` integration
   declarations; actual runtime bus-coverage share (migrating the remaining
   `91.6%` direct callers) depends on each consumer repo (`heyasa/heyasa`,
   `heyasa/self-healing-sandboxes`, `heyasa/twinpilot`, `tellmesh/*`) adopting
   and wiring the canonical `proc://uribus/...` routes.
2. Splitting `wellmanifest/logs` profiles into a dedicated `wellmanifest/uribus`
   standard pack requires explicit owner repository provisioning and entry in
   `wellmanifest/wellman`.

<!-- docs:section next_actions -->
## Next actions

1. Promote `uritime/urtlog#103` (18-route `UriBus` facade bridge) to live
   runtime and verify `:18799/v1/uribus/status` plus telemetry self-test.
2. Roll out `wellmanifest.logs/uribus-autonomy-profile/v1` adoption in
   `heyasa/heyasa` (bucketed `idempotency_key` polling and
   `proc://uribus/telemetry/reuse-summary` / `permissions/check` routing) and
   `heyasa/self-healing-sandboxes` (eliminate isolated `shs_ledger` volume in
   favor of host `UriBus` / CQRS forwarding).
3. Review thresholds (`minReadPollIdempotencyWindowSec`, core route list) by
   `2026-12-30` once live `UriBus` coverage exceeds `95%`.
