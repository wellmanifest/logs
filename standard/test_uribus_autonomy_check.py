"""Positive and adversarial tests for wellmanifest.logs/uribus-autonomy-profile/v1."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from standard import logs_check as lc
from standard.uribus_autonomy_check import (
    URIBUS_AUTONOMY_PROFILE_PATH,
    validate_uribus_autonomy_profile,
)


def _load_reference_profile() -> dict[str, Any]:
    return json.loads(
        (_REPO_ROOT / URIBUS_AUTONOMY_PROFILE_PATH).read_text(encoding="utf-8")
    )


class UribusAutonomyProfileTests(unittest.TestCase):
    def test_bundled_schema_and_profile_pass(self) -> None:
        result = validate_uribus_autonomy_profile(_REPO_ROOT)
        self.assertTrue(result["valid"], result)
        self.assertEqual(len(result["schemaSha256"]), 64)
        self.assertEqual(len(result["profileSha256"]), 64)
        self.assertEqual(
            lc.main(
                ["uribus-autonomy", "--root", str(_REPO_ROOT), "--format", "json"]
            ),
            0,
        )

    def _assert_rejected(self, profile: dict[str, Any], expected_rule: str) -> None:
        with tempfile.TemporaryDirectory(prefix="uribus-profile-") as raw_tmp:
            path = Path(raw_tmp) / "profile.json"
            path.write_text(json.dumps(profile), encoding="utf-8")
            result = validate_uribus_autonomy_profile(_REPO_ROOT, path)
            self.assertFalse(result["valid"], result)
            self.assertEqual(result["findings"][0]["rule"], expected_rule, result)

    def test_rejects_bus_architecture_violations(self) -> None:
        mutations = [
            lambda p: p["busArchitecture"].update({"requirePlanToLogPair": False}),
            lambda p: p["busArchitecture"].update({"forbidDirectUrtlogBypass": False}),
            lambda p: p["busArchitecture"].update({"requireSharedHostLedger": False}),
            lambda p: p["busArchitecture"].update({"forbidIsolatedContainerLedger": False}),
            lambda p: p["busArchitecture"].update({"requireBucketedIdempotencyForPolls": False}),
            lambda p: p["busArchitecture"].update({"minReadPollIdempotencyWindowSec": True}),
            lambda p: p["busArchitecture"].update({"minReadPollIdempotencyWindowSec": 10}),
            lambda p: p["busArchitecture"].update({"minReadPollIdempotencyWindowSec": 7200}),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(_load_reference_profile())
            mutate(bad)
            self._assert_rejected(bad, "LOGS-URIBUS-BUS")

    def test_rejects_route_family_and_conflict_violations(self) -> None:
        mutations = [
            lambda p: p["routeFamilies"].update(
                {"requiredFamilies": [f for f in p["routeFamilies"]["requiredFamilies"] if f != "device"]}
            ),
            lambda p: p["routeFamilies"].update(
                {"canonicalCoreRoutes": [r for r in p["routeFamilies"]["canonicalCoreRoutes"] if r != "proc://uribus/decision/d1"]}
            ),
            lambda p: p["routeFamilies"].update(
                {"forbiddenBusRoutes": ["proc://uribus/custom/forbidden"]}
            ),
            lambda p: p["routeFamilies"].update({"forbidHandlerShadowing": False}),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(_load_reference_profile())
            mutate(bad)
            self._assert_rejected(bad, "LOGS-URIBUS-ROUTES")

        overlap = copy.deepcopy(_load_reference_profile())
        overlap["routeFamilies"]["canonicalCoreRoutes"].append("proc://uribus/brief/get")
        self._assert_rejected(overlap, "LOGS-URIBUS-ROUTE-CONFLICT")

    def test_rejects_access_and_delegation_weakening(self) -> None:
        mutations = [
            lambda p: p["accessAndDelegation"].update({"accessContextFailClosed": False}),
            lambda p: p["accessAndDelegation"].update({"forbidWildcardRoles": False}),
            lambda p: p["accessAndDelegation"].update({"requireCryptographicGrantVerification": False}),
            lambda p: p["accessAndDelegation"].update({"requireRevocationSync": False}),
            lambda p: p["accessAndDelegation"].update({"vaultRedactionDefault": False}),
            lambda p: p["accessAndDelegation"].update({"forbidUnboundReplay": False}),
        ]
        for mutate in mutations:
            bad = copy.deepcopy(_load_reference_profile())
            mutate(bad)
            self._assert_rejected(bad, "LOGS-URIBUS-ACCESS")

    def test_rejects_storage_cqrs_and_authority_escalations(self) -> None:
        storage_bad = [
            lambda p: p["storageAndCqrs"].update({"hotStoreMode": "sqlite-delete"}),
            lambda p: p["storageAndCqrs"].update({"cqrsReplicatorReadOnly": False}),
            lambda p: p["storageAndCqrs"].update({"requireHashChainVerificationOnReplicate": False}),
            lambda p: p["storageAndCqrs"].update({"requireAtomicWatermark": False}),
            lambda p: p["storageAndCqrs"].update({"supportedCqrsSinks": ["clickhouse-http"]}),
            lambda p: p["storageAndCqrs"].update({"forbidDirectSqliteMutationByConsumers": False}),
        ]
        for mutate in storage_bad:
            bad = copy.deepcopy(_load_reference_profile())
            mutate(bad)
            self._assert_rejected(bad, "LOGS-URIBUS-STORAGE")

        for auth_key in (
            "busGrantsExecutionAuthority",
            "busGrantsLeaseAuthority",
            "busGrantsMergeAuthority",
        ):
            bad = copy.deepcopy(_load_reference_profile())
            bad["autonomyBoundaries"][auth_key] = True
            self._assert_rejected(bad, "LOGS-URIBUS-AUTHORITY")

    def test_rejects_verification_gaps_extra_fields_and_symlinks(self) -> None:
        bad_verify = _load_reference_profile()
        bad_verify["verification"]["requireNegativeBoundaryTests"] = False
        self._assert_rejected(bad_verify, "LOGS-URIBUS-VERIFY")

        bad_skip = _load_reference_profile()
        bad_skip["verification"]["forbidPytestMarkSkip"] = False
        self._assert_rejected(bad_skip, "LOGS-URIBUS-VERIFY")

        bad_extra = _load_reference_profile()
        bad_extra["unexpectedKey"] = 1
        self._assert_rejected(bad_extra, "LOGS-URIBUS-FIELDS")

        with tempfile.TemporaryDirectory(prefix="uribus-sym-") as raw_tmp:
            tmp = Path(raw_tmp)
            real = tmp / "real.json"
            real.write_text(json.dumps(_load_reference_profile()), encoding="utf-8")
            link = tmp / "link.json"
            link.symlink_to(real)
            res = validate_uribus_autonomy_profile(_REPO_ROOT, link)
            self.assertFalse(res["valid"])
            self.assertEqual(res["findings"][0]["rule"], "LOGS-URIBUS-PROFILE-SYMLINK")
