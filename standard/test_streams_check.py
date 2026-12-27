"""An adopting repository can check its own streams without a copy of the contract."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from standard import logs_check as lc


class AdopterStreamsTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory(prefix="logs-adopter-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copytree(REPO_ROOT / "logs", self.root / "logs")
        # Evidence paths are relative to the adopter, so bring only those files.
        for stream in (self.root / "logs").glob("*.jsonl"):
            for line in stream.read_text(encoding="utf-8").splitlines():
                for item in json.loads(line)["evidence"]:
                    target = self.root / item["path"]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(REPO_ROOT / item["path"], target)

    def run_cli(self) -> tuple[int, dict]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = lc.main(["streams", "--root", str(self.root), "--format", "json"])
        return code, json.loads(output.getvalue())

    def test_valid_streams_need_no_local_catalog(self) -> None:
        self.assertFalse((self.root / "errors").exists())
        code, result = self.run_cli()
        self.assertEqual((code, result["findings"]), (0, []))
        self.assertGreater(result["eventsChecked"], 0)

    def test_changed_event_breaks_the_chain(self) -> None:
        stream = sorted((self.root / "logs").glob("*.jsonl"))[0]
        lc.rewrite_event_at(stream, 0, lambda event: event.update(summary="changed later"))
        code, result = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(len(result["findings"]), 1)

    def test_missing_streams_are_not_a_pass(self) -> None:
        shutil.rmtree(self.root / "logs")
        code, result = self.run_cli()
        self.assertEqual((code, result["findings"][0]["rule"]), (1, "LOGS-STORE-DIRECTORY"))


if __name__ == "__main__":
    unittest.main()
