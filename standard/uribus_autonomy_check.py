"""Dependency-free validator for wellmanifest.logs/uribus-autonomy-profile/v1."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import asdict
from pathlib import Path
from typing import Any

from standard.logs_primitives import (
    ContractFailure,
    confined_file,
    exact_fields,
    finding,
    read_json,
    sha256_file,
)
from standard.uritime_integration_check import (
    ADOPT_RE,
    MAX_PROFILE_BYTES,
    REPO_RE,
    SEMVER_RE,
    _require_closed_dict,
    _require_consts,
    _require_int_range,
    _validate_unique_str_list,
    validate_uritime_integration_schema_doc,
)

URIBUS_AUTONOMY_SCHEMA_PATH = Path("contracts/uribus-autonomy.schema.v1.json")
URIBUS_AUTONOMY_PROFILE_PATH = Path("contracts/uribus-autonomy.profile.v1.json")

ROUTE_RE = re.compile(r"\Aproc://uribus/[a-z0-9-]+/[a-z0-9/-]+\Z")
EXPECTED_FAMILIES = {
    "system",
    "permissions",
    "delegation",
    "registry",
    "task",
    "decision",
    "eval",
    "telemetry",
    "sandbox",
    "device",
    "app",
    "code",
}
REQUIRED_CORE_ROUTES = {
    "proc://uribus/system/ping",
    "proc://uribus/permissions/check",
    "proc://uribus/delegation/compile",
    "proc://uribus/delegation/authorize",
    "proc://uribus/task/plan",
    "proc://uribus/task/execute",
    "proc://uribus/task/status",
    "proc://uribus/decision/d1",
    "proc://uribus/eval/record",
    "proc://uribus/eval/circuit-breaker",
    "proc://uribus/telemetry/reuse-summary",
    "proc://uribus/metrics/plan-to-log",
}
EXPECTED_CQRS_SINKS = {"postgres-es-v2", "clickhouse-http", "ndjson-partition"}
ALLOWED_HOT_STORES = {"sqlite-wal-or-lmdb", "lmdb"}

_ROOT_FIELDS = {
    "$schema",
    "schema",
    "version",
    "extendsProfile",
    "placement",
    "busArchitecture",
    "routeFamilies",
    "accessAndDelegation",
    "storageAndCqrs",
    "autonomyBoundaries",
    "verification",
}

_SECTION_SPECS: list[tuple[str, set[str], str, dict[str, Any]]] = [
    (
        "accessAndDelegation",
        {
            "accessContextFailClosed",
            "requireExplicitRoleAllowlist",
            "forbidWildcardRoles",
            "requireCryptographicGrantVerification",
            "requireRevocationSync",
            "vaultRedactionDefault",
            "forbidUnboundReplay",
        },
        "LOGS-URIBUS-ACCESS",
        {
            "accessContextFailClosed": True,
            "requireExplicitRoleAllowlist": True,
            "forbidWildcardRoles": True,
            "requireCryptographicGrantVerification": True,
            "requireRevocationSync": True,
            "vaultRedactionDefault": True,
            "forbidUnboundReplay": True,
        },
    ),
    (
        "autonomyBoundaries",
        {
            "busGrantsExecutionAuthority",
            "busGrantsLeaseAuthority",
            "busGrantsMergeAuthority",
            "requireIndependentValidatorForMerge",
            "recordHumanOverrideDistinctly",
        },
        "LOGS-URIBUS-AUTHORITY",
        {
            "busGrantsExecutionAuthority": False,
            "busGrantsLeaseAuthority": False,
            "busGrantsMergeAuthority": False,
            "requireIndependentValidatorForMerge": True,
            "recordHumanOverrideDistinctly": True,
        },
    ),
    (
        "verification",
        {
            "requireNegativeBoundaryTests",
            "requirePlanToLogRatioTests",
            "requireLiveSmokeVerification",
            "forbidPytestMarkSkip",
            "forbidSecretLikeTestLiterals",
        },
        "LOGS-URIBUS-VERIFY",
        {
            "requireNegativeBoundaryTests": True,
            "requirePlanToLogRatioTests": True,
            "requireLiveSmokeVerification": True,
            "forbidPytestMarkSkip": True,
            "forbidSecretLikeTestLiterals": True,
        },
    ),
]


def _retag_failure(exc: ContractFailure, rule_prefix: str) -> ContractFailure:
    new_rule = exc.rule.replace("LOGS-URITIME-", rule_prefix, 1)
    return ContractFailure(new_rule, exc.path, exc.message, exc.help_path)


def validate_uribus_autonomy_schema_doc(schema_doc: Any, label: str) -> None:
    """Validate Draft 2020-12 JSON Schema structure and closed additionalProperties."""
    try:
        validate_uritime_integration_schema_doc(schema_doc, label)
    except ContractFailure as exc:
        raise _retag_failure(exc, "LOGS-URIBUS-") from exc


def _validate_sections(doc: dict[str, Any], label: str) -> None:
    try:
        placement = _require_closed_dict(
            doc, "placement", {"home", "shape", "runtimeImplementations", "adopt"}, label
        )
    except ContractFailure as exc:
        raise _retag_failure(exc, "LOGS-URIBUS-") from exc
    _require_consts(
        placement,
        {"home": "wellmanifest", "shape": "domain_pack"},
        f"{label}.placement",
        "LOGS-URIBUS-PLACEMENT",
    )
    _validate_unique_str_list(
        placement.get("runtimeImplementations"),
        min_len=1,
        max_len=24,
        label=f"{label}.placement.runtimeImplementations",
        rule="LOGS-URIBUS-PLACEMENT",
        pattern=REPO_RE,
        required_subset={"uritime/uribus", "uritime/urtlog", "heyasa/heyasa"},
    )
    _validate_unique_str_list(
        placement.get("adopt"),
        min_len=1,
        max_len=16,
        label=f"{label}.placement.adopt",
        rule="LOGS-URIBUS-PLACEMENT",
        pattern=ADOPT_RE,
        required_subset={"wellmanifest/logs", "wellmanifest/autonomy", "wellmanifest/poa"},
    )

    try:
        bus = _require_closed_dict(
            doc,
            "busArchitecture",
            {
                "uriScheme",
                "canonicalPrefix",
                "requirePlanToLogPair",
                "forbidDirectUrtlogBypass",
                "requireSharedHostLedger",
                "forbidIsolatedContainerLedger",
                "requireBucketedIdempotencyForPolls",
                "minReadPollIdempotencyWindowSec",
            },
            label,
        )
    except ContractFailure as exc:
        raise _retag_failure(exc, "LOGS-URIBUS-") from exc
    _require_consts(
        bus,
        {
            "uriScheme": "proc",
            "canonicalPrefix": "proc://uribus/",
            "requirePlanToLogPair": True,
            "forbidDirectUrtlogBypass": True,
            "requireSharedHostLedger": True,
            "forbidIsolatedContainerLedger": True,
            "requireBucketedIdempotencyForPolls": True,
        },
        f"{label}.busArchitecture",
        "LOGS-URIBUS-BUS",
    )
    _require_int_range(
        bus,
        "minReadPollIdempotencyWindowSec",
        30,
        3600,
        f"{label}.busArchitecture",
        "LOGS-URIBUS-BUS",
    )

    try:
        routes = _require_closed_dict(
            doc,
            "routeFamilies",
            {
                "requiredFamilies",
                "canonicalCoreRoutes",
                "forbiddenBusRoutes",
                "forbidHandlerShadowing",
            },
            label,
        )
    except ContractFailure as exc:
        raise _retag_failure(exc, "LOGS-URIBUS-") from exc
    _require_consts(
        routes,
        {"forbidHandlerShadowing": True},
        f"{label}.routeFamilies",
        "LOGS-URIBUS-ROUTES",
    )
    _validate_unique_str_list(
        routes.get("requiredFamilies"),
        min_len=len(EXPECTED_FAMILIES),
        max_len=len(EXPECTED_FAMILIES),
        label=f"{label}.routeFamilies.requiredFamilies",
        rule="LOGS-URIBUS-ROUTES",
        allowed_set=EXPECTED_FAMILIES,
        required_subset=EXPECTED_FAMILIES,
    )
    core = _validate_unique_str_list(
        routes.get("canonicalCoreRoutes"),
        min_len=12,
        max_len=48,
        label=f"{label}.routeFamilies.canonicalCoreRoutes",
        rule="LOGS-URIBUS-ROUTES",
        pattern=ROUTE_RE,
        required_subset=REQUIRED_CORE_ROUTES,
    )
    forbidden = _validate_unique_str_list(
        routes.get("forbiddenBusRoutes"),
        min_len=1,
        max_len=16,
        label=f"{label}.routeFamilies.forbiddenBusRoutes",
        rule="LOGS-URIBUS-ROUTES",
        pattern=ROUTE_RE,
        required_subset={"proc://uribus/brief/get"},
    )
    overlap = sorted(set(core) & set(forbidden))
    if overlap:
        raise ContractFailure(
            "LOGS-URIBUS-ROUTE-CONFLICT",
            f"{label}.routeFamilies",
            f"canonicalCoreRoutes and forbiddenBusRoutes overlap: {overlap}",
        )

    for section_key, req_keys, rule, consts in _SECTION_SPECS:
        try:
            sec = _require_closed_dict(doc, section_key, req_keys, label)
        except ContractFailure as exc:
            raise _retag_failure(exc, "LOGS-URIBUS-") from exc
        _require_consts(sec, consts, f"{label}.{section_key}", rule)

    try:
        storage = _require_closed_dict(
            doc,
            "storageAndCqrs",
            {
                "hotStoreMode",
                "cqrsReplicatorReadOnly",
                "requireHashChainVerificationOnReplicate",
                "requireAtomicWatermark",
                "supportedCqrsSinks",
                "forbidDirectSqliteMutationByConsumers",
            },
            label,
        )
    except ContractFailure as exc:
        raise _retag_failure(exc, "LOGS-URIBUS-") from exc
    if storage.get("hotStoreMode") not in ALLOWED_HOT_STORES:
        raise ContractFailure(
            "LOGS-URIBUS-STORAGE",
            f"{label}.storageAndCqrs.hotStoreMode",
            f"hotStoreMode must be drawn from {sorted(ALLOWED_HOT_STORES)}",
        )
    _require_consts(
        storage,
        {
            "cqrsReplicatorReadOnly": True,
            "requireHashChainVerificationOnReplicate": True,
            "requireAtomicWatermark": True,
            "forbidDirectSqliteMutationByConsumers": True,
        },
        f"{label}.storageAndCqrs",
        "LOGS-URIBUS-STORAGE",
    )
    _validate_unique_str_list(
        storage.get("supportedCqrsSinks"),
        min_len=1,
        max_len=3,
        label=f"{label}.storageAndCqrs.supportedCqrsSinks",
        rule="LOGS-URIBUS-STORAGE",
        allowed_set=EXPECTED_CQRS_SINKS,
        required_subset={"postgres-es-v2"},
    )


def validate_uribus_autonomy_profile_doc(doc: Any, label: str) -> None:
    """Validate an in-memory uribus-autonomy profile document."""
    if not isinstance(doc, dict):
        raise ContractFailure("LOGS-URIBUS-PROFILE", label, "profile root must be an object")
    try:
        exact_fields(doc, _ROOT_FIELDS, rule="LOGS-URIBUS-FIELDS", path=label)
    except ContractFailure:
        raise
    _require_consts(
        doc,
        {"$schema": "./uribus-autonomy.schema.v1.json"},
        label,
        "LOGS-URIBUS-SCHEMA-REF",
    )
    _require_consts(
        doc,
        {"schema": "wellmanifest.logs/uribus-autonomy-profile/v1"},
        label,
        "LOGS-URIBUS-SCHEMA-ID",
    )
    version = doc.get("version")
    if not isinstance(version, str) or SEMVER_RE.fullmatch(version) is None:
        raise ContractFailure("LOGS-URIBUS-VERSION", label, "version must be SemVer X.Y.Z")
    _require_consts(
        doc,
        {"extendsProfile": "wellmanifest.logs/uritime-integration-profile/v1"},
        label,
        "LOGS-URIBUS-EXTENDS",
    )
    _validate_sections(doc, label)


def validate_uribus_autonomy_profile(
    root: Path, profile_path: Path | None = None
) -> dict[str, Any]:
    """Validate bundled schema and bundled (or explicit non-symlink) uribus-autonomy profile."""
    findings: list[dict[str, Any]] = []
    schema_sha = ""
    profile_sha = ""
    try:
        schema_file = confined_file(
            root, str(URIBUS_AUTONOMY_SCHEMA_PATH), "LOGS-URIBUS-SCHEMA-PATH"
        )
        schema_doc = read_json(
            schema_file,
            rule="LOGS-URIBUS-SCHEMA-JSON",
            label=str(URIBUS_AUTONOMY_SCHEMA_PATH),
            max_bytes=MAX_PROFILE_BYTES,
        )
        validate_uribus_autonomy_schema_doc(schema_doc, str(URIBUS_AUTONOMY_SCHEMA_PATH))
        schema_sha = sha256_file(schema_file)

        if profile_path is None:
            target = confined_file(
                root, str(URIBUS_AUTONOMY_PROFILE_PATH), "LOGS-URIBUS-PROFILE-PATH"
            )
            label = str(URIBUS_AUTONOMY_PROFILE_PATH)
        else:
            target = profile_path
            label = str(profile_path)
            if target.is_symlink() or any(parent.is_symlink() for parent in target.parents):
                raise ContractFailure(
                    "LOGS-URIBUS-PROFILE-SYMLINK",
                    label,
                    "refusing symlinked profile path",
                )
        profile_doc = read_json(
            target,
            rule="LOGS-URIBUS-PROFILE-JSON",
            label=label,
            max_bytes=MAX_PROFILE_BYTES,
        )
        validate_uribus_autonomy_profile_doc(profile_doc, label)
        profile_sha = sha256_file(target)
    except ContractFailure as error:
        findings.append(asdict(finding(error)))
    return {
        "schema": "wellmanifest.logs/uribus-autonomy-validation/v1",
        "valid": not findings,
        "schemaSha256": schema_sha,
        "profileSha256": profile_sha,
        "findings": findings,
    }


def run_uribus_autonomy_selftest(source: Path, temporary: Path) -> None:
    """Exercise baseline and adversarial uribus-autonomy checks for logs_selftest."""
    ok = validate_uribus_autonomy_profile(source)
    if not ok["valid"]:
        raise AssertionError(f"uribus-autonomy baseline failed: {ok['findings']}")
    base = json.loads(
        (source / URIBUS_AUTONOMY_PROFILE_PATH).read_text(encoding="utf-8")
    )
    cases = (
        (
            "bypass",
            lambda p: p["busArchitecture"].update({"forbidDirectUrtlogBypass": False}),
            "LOGS-URIBUS-BUS",
        ),
        (
            "isolated-ledger",
            lambda p: p["busArchitecture"].update({"forbidIsolatedContainerLedger": False}),
            "LOGS-URIBUS-BUS",
        ),
        (
            "brief-unprotected",
            lambda p: p["routeFamilies"].update(
                {"forbiddenBusRoutes": ["proc://uribus/system/ping"]}
            ),
            "LOGS-URIBUS-ROUTES",
        ),
        (
            "merge-auth",
            lambda p: p["autonomyBoundaries"].update({"busGrantsMergeAuthority": True}),
            "LOGS-URIBUS-AUTHORITY",
        ),
    )
    for label, mutate, expected_rule in cases:
        cand = copy.deepcopy(base)
        mutate(cand)
        prof_path = temporary / f"uribus-bad-{label}.json"
        prof_path.write_text(json.dumps(cand), encoding="utf-8")
        res = validate_uribus_autonomy_profile(source, prof_path)
        if res["valid"] or res["findings"][0]["rule"] != expected_rule:
            raise AssertionError(
                f"adversarial uribus-autonomy case {label!r} produced {res}"
            )
